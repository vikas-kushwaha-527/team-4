from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Dict

from ..database.database import get_db
from ..database.models import User, Ticket, TicketStatus, TicketPriority, UserRole
from ..schemas.schemas import DashboardStats
from ..auth.jwt_handler import get_current_user

router = APIRouter()

@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get dashboard statistics"""
    from ..utils.logger import setup_logger
    logger = setup_logger()
    
    # Base query depends on role
    base_query = db.query(Ticket)
    
    # Debug: Check total tickets in database
    all_tickets_count = db.query(Ticket).count()
    logger.info(f"Total tickets in DB: {all_tickets_count}, User: {current_user.username}, Role: {current_user.role}")
    
    if current_user.role == UserRole.USER:
        # Users see only their tickets
        base_query = base_query.filter(Ticket.creator_id == current_user.id)
        my_tickets = base_query.count()
        logger.info(f"USER role - filtered tickets: {my_tickets}")
    elif current_user.role == UserRole.IT_TEAM:
        # IT team sees all unassigned tickets and their assigned tickets
        my_tickets = base_query.filter(
            Ticket.assigned_to.any(User.id == current_user.id)
        ).count()
        logger.info(f"IT_TEAM role - assigned tickets: {my_tickets}")
    else:
        # Admin sees all
        my_tickets = 0
        logger.info(f"ADMIN role - all tickets visible")
    
    # Total tickets
    total_tickets = base_query.count()
    
    # By status
    open_tickets = base_query.filter(Ticket.status == TicketStatus.OPEN).count()
    in_progress_tickets = base_query.filter(Ticket.status == TicketStatus.IN_PROGRESS).count()
    resolved_tickets = base_query.filter(Ticket.status == TicketStatus.RESOLVED).count()
    
    # By priority
    critical_tickets = base_query.filter(Ticket.priority == TicketPriority.CRITICAL).count()
    high_priority_tickets = base_query.filter(Ticket.priority == TicketPriority.HIGH).count()
    
    # By category (using filtered base_query)
    category_query = db.query(
        Ticket.category,
        func.count(Ticket.id)
    )
    
    # Apply same role-based filtering
    if current_user.role == UserRole.USER:
        category_query = category_query.filter(Ticket.creator_id == current_user.id)
    
    category_counts = category_query.group_by(Ticket.category).all()
    tickets_by_category = {cat: count for cat, count in category_counts}
    
    # Recent tickets
    from sqlalchemy.orm import joinedload
    recent_tickets_query = base_query.options(
        joinedload(Ticket.creator),
        joinedload(Ticket.assigned_to)
    ).order_by(Ticket.created_at.desc()).limit(5)
    recent_tickets = recent_tickets_query.all()
    
    return {
        "total_tickets": total_tickets,
        "open_tickets": open_tickets,
        "in_progress_tickets": in_progress_tickets,
        "resolved_tickets": resolved_tickets,
        "my_tickets": my_tickets,
        "critical_tickets": critical_tickets,
        "high_priority_tickets": high_priority_tickets,
        "tickets_by_category": tickets_by_category,
        "recent_tickets": recent_tickets
    }