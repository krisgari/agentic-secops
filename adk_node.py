import os
import pathlib

# Ensure Vertex is resolving successfully
os.environ["GOOGLE_CLOUD_PROJECT"] = "agentic-interview-prep-493006"
os.environ["GOOGLE_CLOUD_LOCATION"] = "us-central1"

from google.adk import Agent
from google.adk.code_executors.unsafe_local_code_executor import UnsafeLocalCodeExecutor
from google.adk.skills import load_skill_from_dir
from google.adk.tools.skill_toolset import SkillToolset
from google.adk.runners import Runner
from google.adk.sessions.in_memory_session_service import InMemorySessionService
from google.genai import types

# Import live MCP toolkit
from mcp import StdioServerParameters
from google.adk.tools.mcp_tool.mcp_toolset import McpToolset

# 1. LOAD LOCAL SKILLSET (Rbac references)
secops_skill = load_skill_from_dir(
    pathlib.Path(__file__).parent / "skills" / "secops-skill"
)

my_skill_toolset = SkillToolset(
    skills=[secops_skill],
    code_executor=UnsafeLocalCodeExecutor(),
)

import shlex

# 2. LOAD LIVE MCP TOOLSET (Stdio pipeline to GCP-RBAC server)
# NOTE: YOU MUST REPLACE THESE PARAMS WITH YOUR ACTUAL MCP INVOCATION (e.g. npx -y gcp-rbac-agent)
mcp_params = StdioServerParameters(
    command=os.environ.get("MCP_COMMAND", "python3"), 
    args=shlex.split(os.environ.get("MCP_ARGS", "-m src.mcp_servers.gcp_rbac"))
)

# Only initialize if explicitly configured or running in live mode
try:
    live_mcp_toolset = McpToolset(connection_params=mcp_params)
    toolsList = [my_skill_toolset, live_mcp_toolset]
except Exception as e:
    print(f"[WARNING] MCP Toolset failed to initialize. Make sure MCP_COMMAND is set properly. {e}")
    toolsList = [my_skill_toolset]

secops_agent = Agent(
    model="projects/agentic-interview-prep-493006/locations/us-central1/publishers/google/models/gemini-2.5-flash",
    name="zero_trust_secops_agent",
    description="An incident response agent equipped with ADK Skills and live MCP Tools to audit and resolve GCP alerts.",
    tools=toolsList,
)

_session_service = InMemorySessionService()

async def run_secops_adk(state: dict) -> dict:
    """Invoked conditionally by LangGraph when an incident requires active remediation."""
    print("\n---(ADK) SPINNING UP ZERO-TRUST AGENT---")
    
    messages = state.get("messages", [])
    if not messages:
        return state
    
    # Extract the payload explicitly passed by Triage Node
    latest_context = messages[-1].content
    
    app_name = "secops_adk_runner"
    user_id = "langgraph"
    session_id = "incident_session"
    
    session = await _session_service.create_session(app_name=app_name, user_id=user_id, session_id=session_id)
    runner = Runner(agent=secops_agent, session_service=_session_service, app_name=app_name)
    
    final_output = []
    
    print("\n[ADK Executing Internal Tools]")
    try:
        async for event in runner.run_async(
            user_id=user_id,
            session_id=session.id,
            new_message=types.Content(role="user", parts=[types.Part(text=latest_context)])
        ):
            if hasattr(event, "content") and event.content and event.content.parts:
                for p in event.content.parts:
                    if getattr(p, "function_call", None):
                        print(f" -> Invoking: {p.function_call.name}")
                    elif getattr(p, "text", None):
                        final_output.append(p.text)
    except Exception as e:
        print(f" -> Execution Aborted: {e}")
        final_output.append("Security Action Terminated due to error.")

    response_text = "".join(final_output)
    
    from langchain_core.messages import AIMessage
    new_messages = list(messages) + [AIMessage(content=response_text)]
    return {"messages": new_messages}
