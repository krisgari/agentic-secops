# Zero-Trust Cloud SecOps Platform 🛡️

An enterprise-grade, autonomous security operations orchestrator. This project demonstrates how to securely combine deterministic state machines, semantic vector retrieval (RAG), and agentic tool use into a highly capable incident response platform.

## 🚀 Architectural Overview

This platform is built on three core pillars, specifically designed to isolate responsibilities, mitigate LLM hallucinations, and ensure secure execution of cloud permissions:

### 1. The Brain: LangGraph (Macro Orchestration)
We use **LangGraph** to act as a deterministic state machine that receives inbound incident alerts (e.g., from PagerDuty or Security Command Center). 
- It guarantees that an alert must first pass through a strict RAG Triage phase before any execution takes place.
- It provides a structured loop where Human-in-the-Loop (HITL) approval gates can be securely inserted before dangerous API calls are made.

### 2. The Memory: Pinecone Vector DB (RAG)
Rather than relying on the LLM's pre-trained knowledge to resolve cloud issues, the Triage Node reaches out to **Pinecone**.
- Using **Google Vertex AI Embeddings** (`text-embedding-004`), it performs a semantic search over our internal repository of incident post-mortems and security runbooks.
- The retrieved "tribal knowledge" is immediately injected into the agent's context window.

### 3. The Hands: Google ADK & FastMCP (Micro Execution)
Once triaged, the incident is routed to the **Google Agentic Development Kit (ADK)** Agent for resolution.
- The agent is equipped with isolated, encapsulated **Skills** tailored strictly for GCP Security.
- Through the **Model Context Protocol (MCP)** via `FastMCP`, the agent securely negotiates with a live background server (`RBACMcpServer.py`) that actually interfaces with Google Cloud Identity and Access Management (IAM). 
- The agent does not hardcode Python IAM logic; it dynamically queries the live MCP server to discover tools like `audit_gcp_user_access` and safely invokes them over a Stdio pipe.

## ⚙️ How an Incident Flows

1. **Alert Received**: `main.py` is executed with a simulated high-severity alert regarding a suspicious user privilege escalation.
2. **LangGraph Triage**: The orchestrator receives the alert and immediately pauses.
3. **Pinecone Search**: The system queries Pinecone for the phrase "Excessive Privilege Detection" and loads Runbook #001 into state.
4. **ADK Bootup**: LangGraph forwards the augmented context to the Google ADK Agent.
5. **FastMCP Audit**: The ADK Agent parses the Runbook, detects it must audit the user, dynamically discovers the `audit_gcp_user_access` tool over the MCP pipe, and executes the audit.
6. **Remediation Report**: The Agent synthesizes the database response and returns a final remediation plan to LangGraph.

## 🛠️ Setup & Installation

### 1. Environment Preparation
Ensure you are using a Python virtual environment:
```bash
# Create the environment
python3 -m venv .venv

# Activate it (Mac/Linux)
source .venv/bin/activate
```

### 2. Install Dependencies
Install the required packages, including the Pinecone and MCP clients:
```bash
pip install langchain-pinecone pinecone-client python-dotenv fastmcp
```

### 3. Configuration (`.env`)
Create a `.env` file in the root of your project workspace with the following configuration:
```env
# Vertex / Gemini Configuration
GOOGLE_API_KEY="your_api_key_here"
GOOGLE_PROJECT_ID="your_project_id"
GOOGLE_CLOUD_LOCATION="us-central1"

# Pinecone Vector DB Setup
PINECONE_API_KEY="your_pinecone_key"
PINECONE_INDEX_NAME="secops-runbooks"

# MCP Server Configuration
MCP_COMMAND="./.venv/bin/python"
MCP_ARGS="/absolute/path/to/mcp_servers/RBACMcpServer.py"
```

## 📊 Running the Simulation

Execute the main orchestrator script:

```bash
python src/agents/secops_agent/main.py
```

**Expected Output:**
You will see the LangGraph orchestrator initialize, authenticate with Pinecone to fetch the relevant Runbooks, and seamlessly spin up the FastMCP server in the background. The ADK agent will then begin invoking internal tools and streaming its thought process as it evaluates the GCP IAM policies.