"""Model providers: each one hides its own message format behind the same small interface.

    provider.add_user(text)             add a user message
    provider.step() -> (text, calls)    ask the model; calls is a list of ToolCall
    provider.add_tool_results(results)  send back [(ToolCall, result), ...]

So the agent loop doesn't care whether it's talking to Gemini or to an
OpenAI-compatible API like NVIDIA's.
"""
import json
import os
import time
from dataclasses import dataclass

import httpx2  # the HTTP library google-genai uses
from google import genai
from google.genai import errors, types
from openai import OpenAI, APIStatusError, APIConnectionError

from config import GEMINI_MODEL, NVIDIA_MODEL, NVIDIA_BASE_URL, MAX_RATE_LIMIT_WAIT

class ProviderError(Exception):
    """The model can't be reached right now (quota used up, request too large...)."""

@dataclass
class ToolCall:
    id: str | None        # OpenAI-style APIs match each result to its call by id
    name: str
    args: dict | None     # None if the model sent arguments that aren't valid JSON

def create_client(provider):
    if provider == "gemini":
        # timeout is in milliseconds: a stuck request fails after 2 minutes instead of hanging forever
        return genai.Client(api_key=os.getenv("GEMINI_API_KEY"),
                            http_options=types.HttpOptions(timeout=120_000))
    if provider == "nvidia":
        api_key = (os.getenv("NVIDIA_API_KEY") or "").strip()
        if not api_key:
            raise ProviderError("NVIDIA_API_KEY is not set; add it to .env")
        # the SDK retries rate limits and server errors itself, waiting as the API asks
        return OpenAI(api_key=api_key, base_url=NVIDIA_BASE_URL,
                      timeout=120, max_retries=5)
    raise ValueError(f"unknown provider: {provider}")

def create_provider(provider, client, model, system_prompt, declarations):
    if provider == "gemini":
        return GeminiProvider(client, model or GEMINI_MODEL, system_prompt, declarations)
    if provider == "nvidia":
        return OpenAIProvider(client, model or NVIDIA_MODEL, system_prompt, declarations)
    raise ValueError(f"unknown provider: {provider}")


class GeminiProvider:
    def __init__(self, client, model, system_prompt, declarations):
        self.client = client
        self.model = model
        self.messages = []
        self.config = types.GenerateContentConfig(
            tools=[types.Tool(function_declarations=declarations)],
            system_instruction=system_prompt,
        )
        self.usage = None

    def add_user(self, text):
        self.messages.append(types.Content(role="user", parts=[types.Part(text=text)]))

    def step(self):
        response = self._generate_with_retry()
        if response is None or response.usage_metadata is None:
            raise ProviderError("response is malformed")
        self.usage = (response.usage_metadata.prompt_token_count,
                      response.usage_metadata.candidates_token_count)

        for candidate in response.candidates or []:
            if candidate is not None and candidate.content is not None:
                self.messages.append(candidate.content)

        calls = [ToolCall(None, fc.name, fc.args or {}) for fc in response.function_calls or []]
        return (None if calls else response.text), calls

    def add_tool_results(self, results):
        for call, result in results:
            self.messages.append(types.Content(
                role="user",
                parts=[types.Part.from_function_response(name=call.name, response={"result": result})],
            ))

    def _generate_with_retry(self, max_retries=5):
        for attempt in range(max_retries):
            try:
                return self.client.models.generate_content(
                    model=self.model, contents=self.messages, config=self.config)
            except (errors.ServerError, httpx2.TimeoutException) as e:
                # 503 "high demand", other server errors and timeouts are usually temporary
                if attempt == max_retries - 1:
                    raise ProviderError(f"Gemini keeps failing: {e}")
                delay = 10 * (attempt + 1)
                print(f" -{type(e).__name__}, waiting {delay}s before retrying...")
                time.sleep(delay)
            except errors.ClientError as e:
                if e.code != 429:
                    raise
                delay = 15
                for detail in (e.details or {}).get("error", {}).get("details", []):
                    if detail.get("@type", "").endswith("RetryInfo"):
                        delay = float(detail["retryDelay"].rstrip("s")) + 1
                # a per-minute limit clears in seconds; a long wait means the daily quota is used up
                if delay > MAX_RATE_LIMIT_WAIT or attempt == max_retries - 1:
                    raise ProviderError(
                        f"Gemini quota for {self.model} is used up (it resets in about {delay / 3600:.1f}h). "
                        "Try another --model or --provider nvidia.")
                print(f" -Rate limited, waiting {delay:.0f}s before retrying...")
                time.sleep(delay)


def to_json_schema(declaration):
    # MCP tools already come as JSON schema; local tools are converted from Gemini's Schema
    if declaration.parameters_json_schema is not None:
        return declaration.parameters_json_schema
    if declaration.parameters is not None:
        return declaration.parameters.json_schema.model_dump(exclude_none=True, mode="json")
    return {"type": "object", "properties": {}}

TOOLS_REMINDER = """
Only call the tools you were given. There are no other tools (no browser, repo_browser or python tool).
"""

class OpenAIProvider:
    """Any OpenAI-compatible chat API (NVIDIA, OpenRouter, a local Ollama...)."""

    def __init__(self, client, model, system_prompt, declarations):
        self.client = client
        self.model = model
        self.messages = [{"role": "system", "content": system_prompt + TOOLS_REMINDER}]
        self.tools = [
            {"type": "function", "function": {
                "name": d.name,
                "description": d.description or "",
                "parameters": to_json_schema(d),
            }}
            for d in declarations
        ]
        self.tool_names = [d.name for d in declarations]
        self.usage = None

    def add_user(self, text):
        self.messages.append({"role": "user", "content": text})

    def step(self, max_bad_tool_calls=3):
        for attempt in range(max_bad_tool_calls + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=self.messages, tools=self.tools, tool_choice="auto")
                break
            except APIStatusError as e:
                # some models invent tools they were trained with (e.g. "repo_browser.open_file");
                # APIs that check tool calls reject them with a 400. Tell the model which
                # tools exist and let it try again instead of stopping the run.
                if (e.status_code == 400 and "tool call validation failed" in str(e.message).lower()
                        and attempt < max_bad_tool_calls):
                    print(" -Model called a tool that doesn't exist, reminding it of the real tools")
                    self.add_user(
                        f"Your last tool call failed: {e.message}\n"
                        f"Only these tools exist: {', '.join(self.tool_names)}. "
                        "For example, use get_file_contents to read a file. Call one of them instead.")
                    continue
                # the SDK has already retried; e.g. daily quota used up, or the request is too large
                raise ProviderError(f"{self.model} returned {e.status_code}: {e.message}")
            except APIConnectionError as e:
                raise ProviderError(f"could not reach the API: {e}")

        if response.usage:
            self.usage = (response.usage.prompt_tokens, response.usage.completion_tokens)
        message = response.choices[0].message

        entry = {"role": "assistant", "content": message.content or ""}
        calls = []
        if message.tool_calls:
            entry["tool_calls"] = [
                {"id": tc.id, "type": "function",
                 "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in message.tool_calls
            ]
            for tc in message.tool_calls:
                try:
                    args = json.loads(tc.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = None
                calls.append(ToolCall(tc.id, tc.function.name, args))
        self.messages.append(entry)

        return (None if calls else message.content or ""), calls

    def add_tool_results(self, results):
        for call, result in results:
            self.messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": result if isinstance(result, str) else json.dumps(result),
            })
