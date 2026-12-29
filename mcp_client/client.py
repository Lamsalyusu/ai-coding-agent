import asyncio
import os
import threading
from dotenv import load_dotenv

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client, create_mcp_http_client

load_dotenv()

URL = "https://api.githubcopilot.com/mcp/"
CALL_TIMEOUT = 60

class GitHubMCPClient:
    """Keeps one MCP session open so normal (non-async) code can call GitHub's tools.

    MCP is async, but the agent loop isn't. So the session lives in its own event loop
    on a background thread, and list_tools()/call_tool() hand work to that loop and
    wait for the answer.
    """

    def __init__(self, url=URL, token=None):
        self.url = url
        self.token = token or os.environ["GITHUB_TOKEN"]
        self.session = None
        self._loop = asyncio.new_event_loop()
        self._thread = threading.Thread(target=self._loop.run_forever, daemon=True)
        self._ready = threading.Event()
        self._error = None
        self._stop = None
        self._session_task = None

    def start(self):
        self._thread.start()
        self._session_task = asyncio.run_coroutine_threadsafe(self._run(), self._loop)
        if not self._ready.wait(timeout=CALL_TIMEOUT):
            raise TimeoutError("Timed out connecting to the GitHub MCP server")
        if self._error:
            raise self._error
        return self

    async def _run(self):
        # opens the connection and keeps it open until close() is called
        self._stop = asyncio.Event()
        headers = {"Authorization": f"Bearer {self.token}"}
        try:
            async with create_mcp_http_client(headers=headers) as http_client:
                async with streamable_http_client(self.url, http_client=http_client) as (read, write):
                    async with ClientSession(read, write) as session:
                        await session.initialize()
                        self.session = session
                        self._ready.set()
                        await self._stop.wait()
        except Exception as e:
            self._error = e
            self._ready.set()

    def _run_in_loop(self, coro):
        return asyncio.run_coroutine_threadsafe(coro, self._loop).result(timeout=CALL_TIMEOUT)

    def list_tools(self):
        return self._run_in_loop(self.session.list_tools()).tools

    def call_tool(self, name, args):
        result = self._run_in_loop(self.session.call_tool(name, args))
        text = "\n".join(part.text for part in result.content if hasattr(part, "text"))
        if result.is_error:
            return f"Error from GitHub: {text}"
        return text or "(no output)"

    def close(self):
        # 1. tell _run() to leave its "async with" blocks, which closes the session
        if self._stop is not None:
            self._loop.call_soon_threadsafe(self._stop.set)
        if self._session_task is not None:
            try:
                self._session_task.result(timeout=5)
            except Exception:
                pass
        # 2. then stop the event loop, which ends the background thread
        self._loop.call_soon_threadsafe(self._loop.stop)
        self._thread.join(timeout=5)


def main():
    # quick check: connect and print every tool GitHub's MCP server offers
    client = GitHubMCPClient().start()
    for tool in client.list_tools():
        print(tool.name)
    client.close()

if __name__ == "__main__":
    main()
