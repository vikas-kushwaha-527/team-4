from pydantic import BaseModel, EmailStr, validator
from typing import Optional, List
from datetime import datetime
from ..database.models import UserRole, TicketStatus, TicketPriority

# User Schemas
class UserBase(BaseModel):
    email: EmailStr
    username: str
    full_name: str
    department: Optional[str] = None
    phone: Optional[str] = None

class UserCreate(UserBase):
    password: str
    role: UserRole = UserRole.USER

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Auth Schemas
class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserResponse

class LoginRequest(BaseModel):
    username: str
    password: str

# Ticket Schemas
class TicketCreate(BaseModel):
    title: str
    description: str
    affected_system: Optional[str] = None
    location: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[TicketPriority] = None
    
    @validator('title')
    def title_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Title cannot be empty')
        return v.strip()
    
    @validator('description')
    def description_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Description cannot be empty')
        return v.strip()

class TicketUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[TicketPriority] = None
    status: Optional[TicketStatus] = None
    affected_system: Optional[str] = None
    location: Optional[str] = None

class TicketAssign(BaseModel):
    user_ids: List[int]

class TicketResponse(BaseModel):
    id: int
    ticket_number: str
    title: str
    description: str
    category: str
    priority: TicketPriority
    status: TicketStatus
    affected_system: Optional[str]
    location: Optional[str]
    suggested_solutions: Optional[str]
    confidence_score: Optional[int]
    creator_id: int
    creator: UserResponse
    assigned_to: List[UserResponse]
    created_at: datetime
    updated_at: datetime
    sla_deadline: Optional[datetime]
    
    class Config:
        from_attributes = True

# Comment Schemas
class CommentCreate(BaseModel):
    content: str
    is_internal: bool = False
    
    @validator('content')
    def content_not_empty(cls, v):
        if not v or not v.strip():
            raise ValueError('Comment cannot be empty')
        return v.strip()

class CommentResponse(BaseModel):
    id: int
    ticket_id: int
    author: UserResponse
    content: str
    is_internal: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

# Knowledge Base Schemas
class KnowledgeBaseCreate(BaseModel):
    title: str
    content: str
    category: str
    tags: Optional[str] = None

class KnowledgeBaseResponse(BaseModel):
    id: int
    title: str
    content: str
    category: str
    tags: Optional[str]
    views: int
    helpful_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

# Dashboard Schemas
class DashboardStats(BaseModel):
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    my_tickets: int
    critical_tickets: int
    high_priority_tickets: int
    tickets_by_category: dict
    recent_tickets: List[TicketResponse]

class TicketListResponse(BaseModel):
    tickets: List[TicketResponse]
    total: int
    page: int
    page_size: int