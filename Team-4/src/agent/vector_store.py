from pymilvus import MilvusClient
from langchain_openai import OpenAIEmbeddings
import os
from dotenv import load_dotenv

load_dotenv()

class MilvusVectorStore:
    def __init__(self):
        self.embeddings = OpenAIEmbeddings(openai_api_key=os.getenv("OPENAI_API_KEY"))
        self.collection_name = "IT_HELP_DESK_knowledge"
        self.client = MilvusClient(
            uri=os.getenv("MILVUS_URI"),
            token=os.getenv("MILVUS_TOKEN")
        )
        self._create_collection()
    
    def _create_collection(self):
        if self.client.has_collection(self.collection_name):
            return
        
        # Check if we've hit the collection limit
        try:
            self.client.create_collection(
                collection_name=self.collection_name,
                dimension=1536
            )
        except Exception as e:
            if "exceeded the limit number of collections" in str(e):
                # Use existing collection or drop an old one
                collections = self.client.list_collections()
                if len(collections) >= 5:
                    # Drop the first collection to make space
                    self.client.drop_collection(collections[0])
                    self.client.create_collection(
                        collection_name=self.collection_name,
                        dimension=1536
                    )
            else:
                raise e
    
    def add_documents(self, texts):
        embeddings = self.embeddings.embed_documents(texts)
        
        data = [
            {"id": i, "vector": embedding, "text": text}
            for i, (text, embedding) in enumerate(zip(texts, embeddings))
        ]
        
        self.client.insert(
            collection_name=self.collection_name,
            data=data
        )
    
    def search(self, query, top_k=3):
        query_embedding = self.embeddings.embed_query(query)
        
        results = self.client.search(
            collection_name=self.collection_name,
            data=[query_embedding],
            limit=top_k,
            output_fields=["text"]
        )
        
        return [hit["entity"]["text"] for hit in results[0]]