from google.genai import types
from config import MAX_CHARS
from mcp_client.client import GitHubMCPClient

GITHUB_TOOLS = ["issue_read", "list_issues", "create_pull_request", "add_issue_comment"]


PREFIX = "github_"

def make_caller(client, tool_name):

    def call(working_directory, **args):
        result = client.call_tool(tool_name, args)
        if len(result) > MAX_CHARS:
            result = result[:MAX_CHARS] + f"\n[...result cut off at {MAX_CHARS} characters]"
        return result
    return call

def load_github_tools(allowed=GITHUB_TOOLS):
    """Connects to GitHub's MCP server and returns (funcs, declarations, client).

    funcs and declarations have the same shape as the local tools, so the agent
    loop can merge them in. Call client.close() when the run is finished.
    """
    client = GitHubMCPClient().start()

    funcs = {}
    declarations = []
    tools = client.list_tools()
    for tool in tools:
        if tool.name not in allowed:
            continue
        name = PREFIX + tool.name
        funcs[name] = make_caller(client, tool.name)
        declarations.append(types.FunctionDeclaration(
            name=name,
            description=tool.description,
            parameters_json_schema=tool.input_schema,
        ))

    missing = set(allowed) - {tool.name for tool in tools}
    if missing:
        print(f" -Warning: GitHub MCP server has no tools named {sorted(missing)}")

    return funcs, declarations, client
