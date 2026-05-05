from typing import Annotated, Sequence, TypedDict
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages

from adk_node import run_secops_adk
from vector_db import initialize_vector_db

class GraphState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    rag_context: str

# 1. Triage Node (RAG Semantic Search)
def triage_incident(state: GraphState) -> dict:
    print("\n---(LANGGRAPH) RECEIVED INCIDENT, BEGINNING TRIAGE---")
    
    messages = state.get("messages", [])
    alert_text = messages[-1].content if messages else ""
    
    # Vector DB Interaction
    retriever = initialize_vector_db()
    if retriever:
        print("---(RAG) QUERYING PINECONE FOR ARCHITECTURAL PRECEDENTS---")
        docs = retriever.invoke(alert_text)
        tribal_knowledge = "\\n".join([doc.page_content for doc in docs])
        print(f"---(RAG) RETRIEVED: {tribal_knowledge[:100]}...---")
    else:
        tribal_knowledge = "No Historical Runbooks Available via Pinecone."
        
    enriched_prompt = f"""
    SECURITY ALERT PAYLOAD:
    {alert_text}
    
    VECTOR DB RUNBOOK KNOWLEDGE:
    {tribal_knowledge}
    
    Please evaluate this user and execute the runbook directives strictly.
    """
    
    # We update the state with the enriched context
    return {
        "rag_context": tribal_knowledge, 
        "messages": [AIMessage(content=enriched_prompt)]
    }

# 2. Compile State Graph
def build_secops_graph():
    builder = StateGraph(GraphState)
    
    builder.add_node("triage_node", triage_incident)
    builder.add_node("adk_remediation_node", run_secops_adk)
    
    builder.add_edge(START, "triage_node")
    # Triage always routes to ADK for execution
    builder.add_edge("triage_node", "adk_remediation_node")
    builder.add_edge("adk_remediation_node", END)
    
    return builder.compile()
