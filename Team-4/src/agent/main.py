# This file is now integrated into the main application
# The agent functionality is available through the integrated_agent.py module
# and exposed via the chat routes in the main application

from .models import ChatMessage, KnowledgeDocument
from .agents import ITHelpdeskAgent
from .vector_store import MilvusVectorStore
import json

def initialize_knowledge_base():
    """Initialize the knowledge base with sample documents"""
    sample_docs = [
        "To reset password: Go to login page, click 'Forgot Password', enter email, check inbox for reset link",
        "VPN connection issues: Check internet connection, restart VPN client, contact IT if problem persists",
        "Email not working: Check internet connection, verify email settings, restart email client",
        "Printer not working: Check power and connections, restart printer, check print queue",
        "Software installation: Run as administrator, check system requirements, disable antivirus temporarily",
        "Network connectivity: Check cables, restart router, run network troubleshooter",
        "Blue screen errors: Check for driver updates, run memory diagnostic, check hardware connections",
        "Slow computer performance: Clear temporary files, disable startup programs, run disk cleanup"
    ]
    
    try:
        agent = ITHelpdeskAgent()
        agent.vector_store.add_documents(sample_docs)
        print("Knowledge base initialized with sample documents")
        return True
    except Exception as e:
        print(f"Warning: Could not initialize knowledge base: {e}")
        return False

if __name__ == "__main__":
    initialize_knowledge_base()