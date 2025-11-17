import requests
import json

class KnowledgeManager:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
    
    def add_documents(self, documents):
        """Add simple text documents to knowledge base"""
        response = requests.post(f"{self.base_url}/add_knowledge", json=documents)
        return response.json()
    
    def add_structured_documents(self, documents):
        """Add structured documents with titles and categories"""
        response = requests.post(f"{self.base_url}/add_knowledge_structured", json=documents)
        return response.json()
    
    def upload_file(self, file_path):
        """Upload a file to knowledge base"""
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(f"{self.base_url}/upload_knowledge_file", files=files)
        return response.json()
    
    def search_knowledge(self, query, top_k=5):
        """Search knowledge base"""
        response = requests.post(f"{self.base_url}/search_knowledge", params={"query": query, "top_k": top_k})
        return response.json()

# Usage examples
if __name__ == "__main__":
    km = KnowledgeManager()
    
    # Example 1: Add simple documents
    simple_docs = [
        "Windows update troubleshooting: Run Windows Update troubleshooter, restart computer",
        "Software installation issues: Run as administrator, check system requirements"
    ]
    print(km.add_documents(simple_docs))
    
    # Example 2: Add structured documents
    structured_docs = [
        {
            "title": "Password Reset Procedure",
            "content": "Step 1: Navigate to company portal. Step 2: Click forgot password. Step 3: Enter email address.",
            "category": "Authentication"
        },
        {
            "title": "VPN Setup Guide", 
            "content": "Download VPN client from IT portal. Install with admin rights. Use company credentials to connect.",
            "category": "Network"
        }
    ]
    print(km.add_structured_documents(structured_docs))
    
    # Example 3: Search knowledge base
    print(km.search_knowledge("password reset"))