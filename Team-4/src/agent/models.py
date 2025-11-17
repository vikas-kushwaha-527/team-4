from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class ChatMessage(BaseModel):
    message: str
    user_id: Optional[str] = None

class KnowledgeDocument(BaseModel):
    title: Optional[str] = None
    content: str
    category: Optional[str] = None

class Ticket(BaseModel):
    id: str
    title: str
    description: str
    priority: str = "medium"
    category: str
    user_email: str
    status: str = "open"
    created_at: datetime
    updated_at: datetime

class TicketRequest(BaseModel):
    title: str
    description: str
    priority: Optional[str] = "medium"
    category: str
    user_email: str