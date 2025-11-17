"""
Initialize the AI agent with knowledge base data
Run this script to set up the agent: python init_agent.py
"""
from src.agent.integrated_agent import IntegratedITAgent
from src.database.database import SessionLocal
from src.database.models import KnowledgeBase

def setup_agent():
    """Set up the AI agent with initial knowledge base"""
    print("Initializing AI Agent...")
    
    try:
        agent = IntegratedITAgent()
        
        # Sync existing knowledge base
        result = agent.sync_knowledge_base()
        print(f"✓ {result}")
        
        # Add resolved tickets to knowledge base
        result = agent.add_knowledge_from_tickets()
        print(f"✓ {result}")
        
        # Add additional IT knowledge
        additional_docs = [
            "Windows Update Issues: Run Windows Update Troubleshooter from Settings > Update & Security > Troubleshoot",
            "Microsoft Office Problems: Repair Office installation via Control Panel > Programs > Microsoft Office > Change > Quick Repair",
            "Browser Issues: Clear cache and cookies, disable extensions, reset browser settings if needed",
            "WiFi Connection Problems: Forget and reconnect to network, update network drivers, restart network adapter",
            "File Access Denied: Check file permissions, run as administrator, take ownership of file/folder",
            "Outlook Email Sync Issues: Rebuild Outlook profile, check account settings, repair PST file if corrupted",
            "Printer Offline Status: Set printer as default, restart print spooler service, check printer connection",
            "Blue Screen of Death (BSOD): Note error code, check for driver updates, run memory diagnostic test",
            "Computer Won't Start: Check power connections, try different power outlet, remove external devices",
            "Software Installation Errors: Run installer as administrator, check system requirements, disable antivirus temporarily"
        ]
        
        agent.vector_store.add_documents(additional_docs)
        print(f"✓ Added {len(additional_docs)} additional knowledge documents")
        
        print("\n🎉 AI Agent initialization completed successfully!")
        print("\nThe agent can now:")
        print("- Create tickets from natural language")
        print("- Search knowledge base for solutions")
        print("- Query ticket status")
        print("- Provide general IT assistance")
        
    except Exception as e:
        print(f"❌ Error initializing agent: {e}")
        print("Make sure the database is set up and environment variables are configured")

if __name__ == "__main__":
    setup_agent()