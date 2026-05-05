import os
from langchain_pinecone import PineconeVectorStore
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_core.documents import Document

def initialize_vector_db():
    print("---(RAG) INITIALIZING PINECONE VECTOR SEC-OPS DB---")
    # Ensure api keys are set in the environment or .env
    pinecone_index = os.environ.get("PINECONE_INDEX_NAME", "secops-runbooks")
    
    embeddings = GoogleGenerativeAIEmbeddings(
        model="models/text-embedding-004", 
        project="agentic-interview-prep-493006"
    )

    try:
        vectorstore = PineconeVectorStore(index_name=pinecone_index, embedding=embeddings)
        print(f"---(RAG) CONNECTED TO PINECONE INDEX: {pinecone_index}---")
    except Exception as e:
        print(f"⚠️ Pinecone Connection Failed. Please ensure PINECONE_API_KEY is set. Error: {e}")
        return None

    # For demonstation, if the vector store is empty we can insert our runbooks
    # (In production, these would be embedded overnight via cron)
    runbooks = [
        Document(
            page_content="RUNBOOK 001: Excessive Privilege Detection. If an account is flagged for unauthorized access scaling (e.g. attempting to become 'roles/owner' or 'storage.admin'), immediately audit their currently assigned GCP roles. If they hold a suspicious role, revoke it or notify admin.",
            metadata={"source": "sec_runbook_auth", "severity": "high"}
        ),
        Document(
            page_content="RUNBOOK 002: Unusual login location alerts. Standard procedure is to check JWT token origin and suspend network access if from a known blocked country.",
            metadata={"source": "sec_runbook_network", "severity": "medium"}
        )
    ]
    
    # Enable this if you need to push documents to Pinecone initially:
    # vectorstore.add_documents(runbooks)
    
    return vectorstore.as_retriever(search_kwargs={"k": 1})
