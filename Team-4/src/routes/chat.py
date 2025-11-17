from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile
from sqlalchemy.orm import Session
from typing import List
import json
import markdown
from docx import Document

from ..database.database import get_db
from ..database.models import User
from ..auth.jwt_handler import get_current_user
from ..agent.integrated_agent import IntegratedITAgent
from ..agent.models import ChatMessage, KnowledgeDocument
from pydantic import BaseModel

router = APIRouter()
agent = IntegratedITAgent()

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str
    user_id: int

@router.post("/chat", response_model=ChatResponse)
async def chat_with_agent(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Chat with the IT helpdesk agent"""
    try:
        print(f"Processing chat message: {request.message}")
        print(f"User ID: {current_user.id}")
        response = agent.process_chat_message(request.message, current_user.id)
        print(f"Agent response: {response}")
        return ChatResponse(response=response, user_id=current_user.id)
    except Exception as e:
        print(f"Chat error details: {str(e)}")
        import traceback
        print(f"Full traceback: {traceback.format_exc()}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing chat message: {str(e)}"
        )

@router.post("/knowledge/add")
async def add_knowledge_documents(
    documents: List[str],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add documents to knowledge base (Admin only)"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        agent.vector_store.add_documents(documents)
        return {"message": f"Added {len(documents)} documents to knowledge base"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error adding documents: {str(e)}"
        )

@router.post("/knowledge/add-structured")
async def add_structured_knowledge(
    documents: List[KnowledgeDocument],
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add structured documents to knowledge base (Admin only)"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        texts = [f"{doc.title}: {doc.content}" if doc.title else doc.content for doc in documents]
        agent.vector_store.add_documents(texts)
        return {"message": f"Added {len(documents)} structured documents to knowledge base"}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error adding structured documents: {str(e)}"
        )

@router.post("/knowledge/sync")
async def sync_knowledge_base(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Sync database knowledge base with vector store (Admin only)"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        result = agent.sync_knowledge_base()
        return {"message": result}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error syncing knowledge base: {str(e)}"
        )

@router.post("/knowledge/sync-tickets")
async def sync_resolved_tickets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add resolved tickets to knowledge base (Admin only)"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        result = agent.add_knowledge_from_tickets()
        return {"message": result}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error syncing tickets: {str(e)}"
        )

@router.get("/knowledge/search")
async def search_knowledge(
    query: str,
    top_k: int = 5,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Search knowledge base"""
    try:
        results = agent.vector_store.search(query, top_k)
        return {"query": query, "results": results}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error searching knowledge base: {str(e)}"
        )

@router.post("/knowledge/upload")
async def upload_knowledge_file(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Upload file to knowledge base (Admin only)"""
    if current_user.role.value != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    try:
        content = await file.read()
        text_content = content.decode('utf-8')
        
        documents = []
        filename_lower = file.filename.lower()
        
        if filename_lower.endswith('.json'):
            data = json.loads(text_content)
            if isinstance(data, list):
                documents = [str(item) for item in data]
            else:
                documents = [str(data)]
        elif filename_lower.endswith('.csv'):
            lines = text_content.split('\n')
            documents = [line.strip() for line in lines if line.strip()]
        elif filename_lower.endswith('.md'):
            # Process Markdown file
            html_content = markdown.markdown(text_content)
            # Split by headers or paragraphs
            sections = text_content.split('\n\n')
            documents = [section.strip() for section in sections if section.strip()]
        elif filename_lower.endswith('.docx'):
            # Process Word document
            try:
                # Reset file pointer for docx processing
                await file.seek(0)
                doc = Document(file.file)
                paragraphs = []
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        paragraphs.append(paragraph.text.strip())
                documents = paragraphs
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Error processing Word document: {str(e)}. Note: Only .docx format is supported."
                )
        else:
            # Text file
            documents = [line.strip() for line in text_content.split('\n') if line.strip()]
        
        if documents:
            agent.vector_store.add_documents(documents)
            return {"message": f"Successfully uploaded and processed {file.filename} with {len(documents)} documents"}
        else:
            return {"message": "No valid documents found in file"}
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading file: {str(e)}"
        )