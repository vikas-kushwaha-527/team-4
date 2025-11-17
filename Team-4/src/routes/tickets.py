from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from typing import List, Optional
from datetime import datetime, timedelta
import uuid

from ..database.database import get_db
from ..database.models import User, Ticket, Comment, TicketStatus, TicketPriority, UserRole
from ..schemas.schemas import (
    TicketCreate, TicketUpdate, TicketResponse, TicketAssign,
    CommentCreate, CommentResponse, TicketListResponse
)
from ..auth.jwt_handler import get_current_user, get_it_team_user
# # from ..llm.claude_client import ClaudeClient
from ..llm.claude_client import OpenAIClient

router = APIRouter()
# llm_client = ClaudeClient()
llm_client = OpenAIClient()

@router.get("/health")
async def tickets_health():
    """Health check for tickets API"""
    return {"status": "ok", "service": "tickets"}

def generate_ticket_number() -> str:
    """Generate unique ticket number"""
    return f"TKT-{datetime.utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

def calculate_sla_deadline(priority: TicketPriority) -> datetime:
    """Calculate SLA deadline based on priority"""
    hours_map = {
        TicketPriority.CRITICAL: 1,
        TicketPriority.HIGH: 4,
        TicketPriority.MEDIUM: 24,
        TicketPriority.LOW: 72
    }
    hours = hours_map.get(priority, 24)
    return datetime.utcnow() + timedelta(hours=hours)

@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket_data: TicketCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new support ticket with AI analysis"""
    
    # Use LLM to analyze ticket
    analysis = llm_client.analyze_ticket(
        description=ticket_data.description,
        title=ticket_data.title
    )
    
    # Use AI suggestions or user input
    category = ticket_data.category or analysis.get('category', 'Other')
    priority = ticket_data.priority or TicketPriority(analysis.get('priority', 'medium'))
    
    # Generate ticket number
    ticket_number = generate_ticket_number()
    
    # Calculate SLA deadline
    sla_deadline = calculate_sla_deadline(priority)
    
    # Convert suggested_solutions to string if it's a list
    suggested_solutions = analysis.get('suggested_solutions')
    if isinstance(suggested_solutions, list):
        suggested_solutions = '\n'.join(f"{i+1}. {sol}" for i, sol in enumerate(suggested_solutions))
    
    # Create ticket
    db_ticket = Ticket(
        ticket_number=ticket_number,
        title=ticket_data.title,
        description=ticket_data.description,
        category=category,
        priority=priority,
        affected_system=ticket_data.affected_system,
        location=ticket_data.location,
        creator_id=current_user.id,
        suggested_solutions=suggested_solutions,
        auto_category=analysis.get('category'),
        confidence_score=analysis.get('confidence_score'),
        sla_deadline=sla_deadline
    )
    
    db.add(db_ticket)
    db.commit()
    db.refresh(db_ticket)
    
    # Auto-assign to IT team member with least tickets
    it_team_members = db.query(User).filter(
        User.role == UserRole.IT_TEAM,
        User.is_active == True
    ).all()
    
    if it_team_members:
        # Find IT member with least assigned tickets
        member_ticket_counts = []
        for member in it_team_members:
            active_tickets = db.query(Ticket).filter(
                Ticket.assigned_to.any(User.id == member.id),
                Ticket.status.in_([TicketStatus.OPEN, TicketStatus.IN_PROGRESS])
            ).count()
            member_ticket_counts.append((member, active_tickets))
        
        # Sort by ticket count and assign to member with least tickets
        member_ticket_counts.sort(key=lambda x: x[1])
        assigned_member = member_ticket_counts[0][0]
        
        db_ticket.assigned_to = [assigned_member]
        db_ticket.status = TicketStatus.IN_PROGRESS
        db.commit()
    
    # Load relationships for response
    from sqlalchemy.orm import joinedload
    ticket = db.query(Ticket).options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_to)
    ).filter(Ticket.id == db_ticket.id).first()
    
    return ticket

@router.get("/", response_model=TicketListResponse)
async def list_tickets(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """List tickets with filtering and pagination"""
    from sqlalchemy.orm import joinedload
    
    query = db.query(Ticket).options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_to)
    )
    
    # Role-based filtering
    if current_user.role == UserRole.USER:
        # Users see only their tickets
        query = query.filter(Ticket.creator_id == current_user.id)
    elif current_user.role == UserRole.IT_TEAM:
        # IT team sees assigned tickets and unassigned tickets
        query = query.filter(
            or_(
                Ticket.assigned_to.any(User.id == current_user.id),
                ~Ticket.assigned_to.any()
            )
        )
    # Admins see all tickets
    
    # Apply filters
    if status:
        try:
            status_enum = TicketStatus(status)
            query = query.filter(Ticket.status == status_enum)
        except ValueError:
            # Invalid status value, ignore filter
            pass
    if priority:
        try:
            priority_enum = TicketPriority(priority)
            query = query.filter(Ticket.priority == priority_enum)
        except ValueError:
            # Invalid priority value, ignore filter
            pass
    if category:
        query = query.filter(Ticket.category == category)
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Ticket.title.ilike(search_term),
                Ticket.description.ilike(search_term),
                Ticket.ticket_number.ilike(search_term)
            )
        )
    
    # Order by priority and created date
    priority_order = {
        TicketPriority.CRITICAL: 0,
        TicketPriority.HIGH: 1,
        TicketPriority.MEDIUM: 2,
        TicketPriority.LOW: 3
    }
    
    total = query.count()
    tickets = query.order_by(
        Ticket.status,
        desc(Ticket.created_at)
    ).offset((page - 1) * page_size).limit(page_size).all()
    
    # Sort by priority in Python (since SQLAlchemy enum ordering is complex)
    tickets.sort(key=lambda t: (
        0 if t.status == TicketStatus.OPEN else 1,
        priority_order.get(t.priority, 4)
    ))
    
    return {
        "tickets": tickets,
        "total": total,
        "page": page,
        "page_size": page_size
    }

@router.get("/{ticket_id}", response_model=TicketResponse)
async def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get ticket by ID"""
    try:
        from sqlalchemy.orm import joinedload
        
        ticket = db.query(Ticket).options(
            joinedload(Ticket.creator),
            joinedload(Ticket.assigned_to)
        ).filter(Ticket.id == ticket_id).first()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Ticket not found"
            )
        
        # Check permissions
        if current_user.role == UserRole.USER and ticket.creator_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not authorized to view this ticket"
            )
        
        return ticket
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@router.patch("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: int,
    ticket_update: TicketUpdate,
    current_user: User = Depends(get_it_team_user),
    db: Session = Depends(get_db)
):
    """Update ticket (IT team and admin only)"""
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Update fields
    update_data = ticket_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(ticket, field, value)
    
    # Update timestamps based on status
    if ticket_update.status == TicketStatus.RESOLVED:
        ticket.resolved_at = datetime.utcnow()
    elif ticket_update.status == TicketStatus.CLOSED:
        ticket.closed_at = datetime.utcnow()
    
    ticket.updated_at = datetime.utcnow()
    
    db.commit()
    
    # Reload with relationships
    from sqlalchemy.orm import joinedload
    ticket = db.query(Ticket).options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_to)
    ).filter(Ticket.id == ticket_id).first()
    
    return ticket

@router.post("/{ticket_id}/assign", response_model=TicketResponse)
async def assign_ticket(
    ticket_id: int,
    assignment: TicketAssign,
    current_user: User = Depends(get_it_team_user),
    db: Session = Depends(get_db)
):
    """Assign ticket to IT team members"""
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Get users to assign
    users = db.query(User).filter(
        User.id.in_(assignment.user_ids),
        User.role.in_([UserRole.IT_TEAM, UserRole.ADMIN])
    ).all()
    
    if len(users) != len(assignment.user_ids):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Some users not found or not IT team members"
        )
    
    # Assign users
    ticket.assigned_to = users
    ticket.status = TicketStatus.IN_PROGRESS
    ticket.updated_at = datetime.utcnow()
    
    db.commit()
    
    # Reload with relationships
    from sqlalchemy.orm import joinedload
    ticket = db.query(Ticket).options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_to)
    ).filter(Ticket.id == ticket_id).first()
    
    return ticket

@router.delete("/{ticket_id}")
async def delete_ticket(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Delete ticket (creator or admin only)"""
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Check permissions
    if current_user.role != UserRole.ADMIN and ticket.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this ticket"
        )
    
    db.delete(ticket)
    db.commit()
    
    return {"message": "Ticket deleted successfully"}

# Comment endpoints
@router.post("/{ticket_id}/comments", response_model=CommentResponse)
async def add_comment(
    ticket_id: int,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Add comment to ticket"""
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Check if user can view ticket
    if current_user.role == UserRole.USER and ticket.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to comment on this ticket"
        )
    
    comment = Comment(
        ticket_id=ticket_id,
        author_id=current_user.id,
        content=comment_data.content,
        is_internal=comment_data.is_internal
    )
    
    db.add(comment)
    ticket.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(comment)
    
    return comment

@router.get("/{ticket_id}/comments", response_model=List[CommentResponse])
async def get_comments(
    ticket_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all comments for a ticket"""
    
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )
    
    # Check permissions
    if current_user.role == UserRole.USER and ticket.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view comments"
        )
    
    # Filter internal comments for regular users
    if current_user.role == UserRole.USER:
        comments = db.query(Comment).filter(
            Comment.ticket_id == ticket_id,
            Comment.is_internal == False
        ).order_by(Comment.created_at).all()
    else:
        comments = db.query(Comment).filter(
            Comment.ticket_id == ticket_id
        ).order_by(Comment.created_at).all()
    
    return comments