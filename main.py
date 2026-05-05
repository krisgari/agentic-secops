import os
import asyncio
from dotenv import load_dotenv
load_dotenv()

from langchain_core.messages import HumanMessage
from graph import build_secops_graph

async def simulate_live_incident():
    print("="*60)
    print("🚀 BOOTING ZERO-TRUST CLOUD SECOPS PLATFORM")
    print("="*60)
    print("Note: Ensure you have populated your .env with PINECONE_API_KEY")
    print("and correctly configured MCP_COMMAND/MCP_ARGS if spinning up MCP natively.\n")
    
    app = build_secops_graph()
    
    # Real-World Incident Payload
    incident_alert = (
        "HIGH SEVERITY ALERT: PagerDuty-12A\n"
        "User 'john.doe@company.com' mapped to Tier-1 Helpdesk group has "
        "been flagged by Security Command Center analyzing anomalous GCP behavior. "
        "Please investigate their exact role assignments to determine if an escalation "
        "has occurred and execute the required runbook."
    )
    
    print(incident_alert)
    
    state = {"messages": [HumanMessage(content=incident_alert)]}
    
    try:
        async for output in app.astream(state, stream_mode="updates"):
            for node_name, node_state in output.items():
                if node_name == "adk_remediation_node":
                    messages = node_state.get("messages", [])
                    if messages:
                        print(f"\n---(END OF LOOP) FINAL REMEDIATION REPORT---\n{messages[-1].content}\n")
    except Exception as e:
        print(f"\nFATAL GRAPH ERROR: {e}")

if __name__ == "__main__":
    asyncio.run(simulate_live_incident())
