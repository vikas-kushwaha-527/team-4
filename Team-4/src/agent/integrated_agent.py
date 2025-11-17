from sqlalchemy.orm import Session
from sqlalchemy import or_
from ..database.database import get_db, SessionLocal
from ..database.models import User, Ticket, Comment, KnowledgeBase, TicketStatus, TicketPriority, UserRole
from ..llm.claude_client import OpenAIClient
from .vector_store import MilvusVectorStore
from .agents import ITHelpdeskAgent
from datetime import datetime, timedelta
import uuid
import json

class IntegratedITAgent:
    def __init__(self):
        try:
            self.llm_client = OpenAIClient()
        except Exception as e:
            print(f"Warning: Failed to initialize OpenAI client: {e}")
            self.llm_client = None
        
        try:
            self.vector_store = MilvusVectorStore()
        except Exception as e:
            print(f"Warning: Failed to initialize vector store: {e}")
            self.vector_store = None
        
        try:
            self.base_agent = ITHelpdeskAgent()
        except Exception as e:
            print(f"Warning: Failed to initialize base agent: {e}")
            self.base_agent = None
        
        # Simple session state for ticket creation
        self.user_sessions = {}
        
    def get_db_session(self):
        return SessionLocal()
    
    def process_chat_message(self, message: str, user_id: int = None):
        """Process chat message with database integration"""
        db = self.get_db_session()
        try:
            # Get user context if provided
            user_context = ""
            if user_id:
                user = db.query(User).filter(User.id == user_id).first()
                if user:
                    user_context = f"User: {user.full_name} ({user.role}), Department: {user.department}"
            
            # Classify intent and get response
            intent = self._classify_intent(message)
            
            if intent == "query_tickets":
                return self._handle_ticket_query(message, user_id, db)
            elif intent == "create_ticket":
                return self._handle_ticket_creation_flow(message, user_id, db)
            else:
                # Default to knowledge search with auto-resolution for low/medium priority
                return self._handle_knowledge_search_with_auto_resolve(message, user_id, db)
                
        finally:
            db.close()
    
    def _classify_intent(self, message: str):
        """Classify user intent"""
        message_lower = message.lower()
        
        # Check for explicit ticket creation requests - be very specific
        explicit_ticket_keywords = [
            'create ticket', 'new ticket', 'create a ticket', 'submit ticket',
            'file ticket', 'raise ticket', 'submit a ticket', 'want to create ticket',
            'i want to create a ticket', 'need to create ticket'
        ]
        
        # Check for ticket number pattern first
        import re
        if re.search(r'TKT-\d{6}-[A-F0-9]{6}', message.upper()):
            print(f"Intent: query_tickets (ticket number) for message: {message}")
            return "query_tickets"
        
        # Check for ticket query keywords - expanded list
        ticket_query_keywords = [
            'my tickets', 'ticket status', 'check ticket', 'show tickets', 'list tickets',
            'open tickets', 'closed tickets', 'resolved tickets', 'ticket history',
            'recent tickets', 'all tickets', 'ticket list', 'view tickets',
            'how many tickets', 'count tickets', 'number of tickets', 'tickets have',
            'tickets in my profile', 'my open tickets', 'my closed tickets',
            'tickets assigned to me', 'ticket count', 'total tickets',
            'know about how many', 'want to know about', 'profile', 'have in my',
            'my recent ticket', 'recent ticket', 'latest ticket', 'last ticket',
            'about my ticket', 'know about my', 'check my ticket'
        ]
        
        # Check for specific ticket query patterns (but not creation)
        ticket_query_patterns = [
            ('tickets' in message_lower and ('how many' in message_lower or 'count' in message_lower)),
            ('tickets' in message_lower and 'profile' in message_lower),
            ('want to know' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('show' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('list' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('my' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('recent' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('latest' in message_lower and 'ticket' in message_lower and 'create' not in message_lower),
            ('check' in message_lower and 'ticket' in message_lower and 'create' not in message_lower)
        ]
        
        # Classify based on patterns - prioritize explicit ticket creation first
        if any(keyword in message_lower for keyword in explicit_ticket_keywords):
            print(f"Intent: create_ticket for message: {message}")
            return "create_ticket"
        elif any(ticket_query_patterns) or any(keyword in message_lower for keyword in ticket_query_keywords):
            print(f"Intent: query_tickets for message: {message}")
            return "query_tickets"
        else:
            # Default to knowledge search for all other queries
            print(f"Intent: search_knowledge for message: {message}")
            return "search_knowledge"
    
    def _handle_ticket_creation(self, message: str, user_id: int, db: Session):
        """Handle ticket creation with database integration"""
        try:
            if not user_id:
                return "Please log in to create a ticket."
            
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return "User not found. Please log in again."
            
            # Use existing LLM client to analyze the ticket
            if self.llm_client:
                analysis = self.llm_client.analyze_ticket(message, "Ticket Creation Request")
            else:
                # Fallback analysis when LLM is not available
                analysis = {
                    'category': 'Other',
                    'priority': 'medium',
                    'suggested_solutions': 'An IT team member will assist you shortly.',
                    'confidence_score': 0
                }
        except Exception as e:
            print(f"Error in ticket creation setup: {str(e)}")
            return f"Error setting up ticket creation: {str(e)}"
        
        # Extract ticket information - clean up the message if it contains "create ticket"
        clean_message = message.replace('create ticket', '').replace('create a ticket', '').replace('i want to create ticket for that', '').strip()
        
        title = message[:100] if len(message) > 100 else message
        category = analysis.get('category', 'Other')
        priority = TicketPriority(analysis.get('priority', 'medium'))
        
        # Generate ticket number
        ticket_number = f"TKT-{datetime.utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
        
        # Calculate SLA deadline
        hours_map = {
            TicketPriority.CRITICAL: 1,
            TicketPriority.HIGH: 4,
            TicketPriority.MEDIUM: 24,
            TicketPriority.LOW: 72
        }
        sla_hours = hours_map.get(priority, 24)
        sla_deadline = datetime.utcnow() + timedelta(hours=sla_hours)
        
        # Convert suggested_solutions to string if it's a list
        suggested_solutions = analysis.get('suggested_solutions')
        if isinstance(suggested_solutions, list):
            suggested_solutions = '\n'.join(f"{i+1}. {sol}" for i, sol in enumerate(suggested_solutions))
        
        # Create ticket in database
        db_ticket = Ticket(
            ticket_number=ticket_number,
            title=title,
            description=message,
            category=category,
            priority=priority,
            creator_id=user.id,
            suggested_solutions=suggested_solutions,
            auto_category=analysis.get('category'),
            confidence_score=analysis.get('confidence_score'),
            sla_deadline=sla_deadline
        )
        
        try:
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
                db.refresh(db_ticket)
            
            # Get assignment info for response
            assigned_info = ""
            if db_ticket.assigned_to:
                assigned_names = [u.full_name for u in db_ticket.assigned_to]
                assigned_info = f"\nAssigned to: {', '.join(assigned_names)}"
            
            return f"""Ticket created successfully!
            
Ticket Number: {ticket_number}
Title: {title}
Category: {category}
Priority: {priority.value.upper()}
SLA Deadline: {sla_deadline.strftime('%Y-%m-%d %H:%M')}{assigned_info}

{suggested_solutions or 'An IT team member will assist you shortly.'}"""
        except Exception as e:
            db.rollback()
            print(f"Error saving ticket to database: {str(e)}")
            return f"Error creating ticket: {str(e)}"
    
    def _handle_ticket_creation_flow(self, message: str, user_id: int, db: Session):
        """Handle multi-step ticket creation flow"""
        if not user_id:
            return "Please log in to create a ticket."
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return "User not found. Please log in again."
        
        # Clean up the message - remove ticket creation phrases
        clean_message = message.lower()
        ticket_phrases = ['create ticket', 'create a ticket', 'i want to create ticket', 'want to create ticket', 'for that']
        for phrase in ticket_phrases:
            clean_message = clean_message.replace(phrase, '')
        clean_message = clean_message.strip()
        
        # Check if the cleaned message is too short or generic
        generic_phrases = ['that', 'this', 'it', 'the issue', 'the problem', 'help', 'support']
        is_generic = not clean_message or len(clean_message) < 15 or clean_message in generic_phrases
        
        if is_generic:
            return """I'd be happy to help you create a ticket! Please provide the following details:

📝 **Title**: Brief summary of the issue
📋 **Description**: Detailed description of the problem
💻 **Affected System** (optional): Which system/application is affected?
📍 **Location** (optional): Where are you located?

Please provide these details in your next message, and I'll create the ticket for you.

Example: "My computer won't start up. When I press the power button, nothing happens. This is affecting my work laptop in Building A, Floor 2."""
        
        # User provided sufficient details, create the ticket with original message
        return self._handle_ticket_creation(message, user_id, db)
    
    def _handle_knowledge_search(self, message: str, db: Session):
        """Handle knowledge base search"""
        # Search vector store
        vector_results = []
        if self.vector_store:
            try:
                vector_results = self.vector_store.search(message, top_k=3)
            except Exception as e:
                print(f"Vector store search failed: {e}")
                vector_results = []
        
        # Search database knowledge base
        kb_results = db.query(KnowledgeBase).filter(
            KnowledgeBase.content.contains(message) |
            KnowledgeBase.title.contains(message)
        ).limit(3).all()
        
        # Combine results
        all_results = vector_results + [f"{kb.title}: {kb.content}" for kb in kb_results]
        
        if not all_results:
            return "I couldn't find specific information about that. Please create a ticket for personalized assistance."
        
        # Generate response using LLM
        context = "\n".join(all_results[:5])
        if self.llm_client and all_results:
            try:
                response = self.llm_client.suggest_solution(
                    {"title": "Knowledge Search", "description": message, "category": "General"},
                    context
                )
            except Exception as e:
                print(f"LLM solution generation failed: {e}")
                response = context if context else "No specific information found."
        else:
            response = context if context else "No specific information found."
        
        return f"Based on our knowledge base:\n\n{response}"
    
    def _handle_knowledge_search_with_auto_resolve(self, message: str, user_id: int, db: Session):
        """Handle knowledge base search with fallback to ticket creation offer"""
        # Search vector store
        vector_results = []
        if self.vector_store:
            try:
                vector_results = self.vector_store.search(message, top_k=3)
            except Exception as e:
                print(f"Vector store search failed: {e}")
                vector_results = []
        
        # Search database knowledge base
        kb_results = db.query(KnowledgeBase).filter(
            or_(
                KnowledgeBase.content.ilike(f"%{message}%"),
                KnowledgeBase.title.ilike(f"%{message}%")
            )
        ).limit(3).all()
        
        # Combine results
        all_results = vector_results + [f"{kb.title}: {kb.content}" for kb in kb_results]
        
        if not all_results:
            return """I couldn't find specific information about that in our knowledge base. 

If you'd like me to create a support ticket for this issue, please say "create ticket" and I'll help you with that. Otherwise, you can try rephrasing your question or contact our IT team directly."""
        
        # Generate response using LLM
        context = "\n".join(all_results[:5])
        if self.llm_client and all_results:
            try:
                response = self.llm_client.suggest_solution(
                    {"title": "Knowledge Search", "description": message, "category": "General"},
                    context
                )
            except Exception as e:
                print(f"LLM solution generation failed: {e}")
                response = context
        else:
            response = context
        
        # Check if this is a ticket creation request with low/medium priority
        # But don't auto-resolve if it's a ticket query
        message_lower = message.lower()
        is_ticket_query = any([
            'my ticket' in message_lower,
            'recent ticket' in message_lower,
            'ticket status' in message_lower,
            'check ticket' in message_lower,
            'about my' in message_lower and 'ticket' in message_lower
        ])
        
        if self.llm_client and not is_ticket_query:
            try:
                analysis = self.llm_client.analyze_ticket(message, "Knowledge Query")
                priority = analysis.get('priority', 'medium')
                
                # Auto-resolve for low/medium priority if solution found
                if priority in ['low', 'medium'] and all_results and user_id:
                    # Create auto-resolved ticket for tracking
                    ticket_number = self._create_auto_resolved_ticket(message, user_id, priority, response, db)
                    
                    return f"""✅ **Issue Resolved Automatically**

Based on our knowledge base, here's the solution for your {priority} priority issue:

{response}

---
**Status**: This type of issue has been automatically resolved using our knowledge base. Ticket {ticket_number or 'N/A'} has been created and marked as resolved for tracking purposes.

If you need further assistance, you can say "create ticket" to submit a support request."""
            except Exception as e:
                print(f"Priority analysis failed: {e}")
        
        # If it's a ticket query but no specific results, redirect to ticket query handler
        if is_ticket_query:
            return "I couldn't find information about that in the knowledge base. Let me check your tickets instead. Please try asking about your tickets directly, like 'show my recent tickets' or 'what are my open tickets'."
        
        return f"""Based on our knowledge base:

{response}

---
If this doesn't resolve your issue, you can say "create ticket" and I'll help you submit a support request."""
    
    def _handle_ticket_query(self, message: str, user_id: int, db: Session):
        """Handle ticket status queries"""
        if not user_id:
            return "Please log in to view your tickets."
        
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return "User not found."
        
        # Check if message contains a specific ticket number
        ticket_number = self._extract_ticket_number(message)
        if ticket_number:
            return self._get_specific_ticket_details(ticket_number, user_id, db)
        
        # Parse query for specific filters
        message_lower = message.lower()
        status_filter = None
        if "open" in message_lower:
            status_filter = TicketStatus.OPEN
        elif "progress" in message_lower or "in progress" in message_lower:
            status_filter = TicketStatus.IN_PROGRESS
        elif "resolved" in message_lower:
            status_filter = TicketStatus.RESOLVED
        elif "closed" in message_lower:
            status_filter = TicketStatus.CLOSED
        
        # Get user's tickets based on role
        query = db.query(Ticket)
        if user.role == UserRole.USER:
            query = query.filter(Ticket.creator_id == user.id)
        elif user.role == UserRole.IT_TEAM:
            # IT team sees assigned tickets and unassigned tickets
            query = query.filter(
                or_(
                    Ticket.assigned_to.any(User.id == user.id),
                    ~Ticket.assigned_to.any()
                )
            )
        
        # Apply status filter if specified
        if status_filter:
            query = query.filter(Ticket.status == status_filter)
        
        tickets = query.order_by(Ticket.created_at.desc()).limit(10).all()
        
        if not tickets:
            status_text = f" {status_filter.value}" if status_filter else ""
            return f"No{status_text} tickets found."
        
        # Check if user is asking for count/summary
        if any(word in message_lower for word in ['how many', 'count', 'number of', 'total']):
            # Provide count summary
            total_count = len(tickets)
            status_counts = {}
            priority_counts = {}
            
            for ticket in tickets:
                status = ticket.status.value
                priority = ticket.priority.value
                status_counts[status] = status_counts.get(status, 0) + 1
                priority_counts[priority] = priority_counts.get(priority, 0) + 1
            
            summary = f"You have **{total_count}** tickets total:\n\n"
            summary += "**By Status:**\n"
            for status, count in status_counts.items():
                emoji = {"open": "🟡", "in_progress": "🔵", "resolved": "🟢", "closed": "⚫"}.get(status, "⚪")
                summary += f"  {emoji} {status.replace('_', ' ').title()}: {count}\n"
            
            summary += "\n**By Priority:**\n"
            for priority, count in priority_counts.items():
                emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}.get(priority, "⚪")
                summary += f"  {emoji} {priority.title()}: {count}\n"
            
            return summary
        
        # Format ticket information
        ticket_list = []
        for ticket in tickets:
            status_emoji = {
                TicketStatus.OPEN: "🟡", 
                TicketStatus.IN_PROGRESS: "🔵", 
                TicketStatus.RESOLVED: "🟢", 
                TicketStatus.CLOSED: "⚫"
            }.get(ticket.status, "⚪")
            
            priority_emoji = {
                TicketPriority.CRITICAL: "🔴", 
                TicketPriority.HIGH: "🟠", 
                TicketPriority.MEDIUM: "🟡", 
                TicketPriority.LOW: "🟢"
            }.get(ticket.priority, "⚪")
            
            # Include more details
            created_date = ticket.created_at.strftime("%m/%d/%Y")
            assigned_info = ""
            if ticket.assigned_to:
                assigned_names = [u.full_name for u in ticket.assigned_to]
                assigned_info = f" (Assigned: {', '.join(assigned_names)})"
            
            ticket_info = f"{status_emoji} {priority_emoji} **{ticket.ticket_number}**: {ticket.title}"
            ticket_info += f"\n   📅 Created: {created_date} | 📂 {ticket.category}{assigned_info}"
            
            if len(ticket.description) > 100:
                ticket_info += f"\n   📝 {ticket.description[:100]}..."
            else:
                ticket_info += f"\n   📝 {ticket.description}"
            
            ticket_list.append(ticket_info)
        
        header = "Your recent tickets:" if user.role == UserRole.USER else "Recent tickets:"
        if status_filter:
            header = f"Your {status_filter.value} tickets:"
        
        return f"{header}\n\n" + "\n\n".join(ticket_list)
    
    def _extract_ticket_number(self, message: str):
        """Extract ticket number from message"""
        import re
        # Look for pattern TKT-YYYYMM-XXXXXX
        pattern = r'TKT-\d{6}-[A-F0-9]{6}'
        match = re.search(pattern, message.upper())
        return match.group(0) if match else None
    
    def _get_specific_ticket_details(self, ticket_number: str, user_id: int, db: Session):
        """Get details for a specific ticket"""
        from sqlalchemy.orm import joinedload
        
        # Find the ticket
        ticket = db.query(Ticket).options(
            joinedload(Ticket.creator),
            joinedload(Ticket.assigned_to)
        ).filter(Ticket.ticket_number == ticket_number).first()
        
        if not ticket:
            return f"Ticket {ticket_number} not found."
        
        # Check permissions
        user = db.query(User).filter(User.id == user_id).first()
        if user.role == UserRole.USER and ticket.creator_id != user_id:
            return "You don't have permission to view this ticket."
        
        # Format ticket details
        status_emoji = {
            TicketStatus.OPEN: "🟡", 
            TicketStatus.IN_PROGRESS: "🔵", 
            TicketStatus.RESOLVED: "🟢", 
            TicketStatus.CLOSED: "⚫"
        }.get(ticket.status, "⚪")
        
        priority_emoji = {
            TicketPriority.CRITICAL: "🔴", 
            TicketPriority.HIGH: "🟠", 
            TicketPriority.MEDIUM: "🟡", 
            TicketPriority.LOW: "🟢"
        }.get(ticket.priority, "⚪")
        
        # Build detailed response
        details = f"""🎫 **Ticket Details: {ticket.ticket_number}**

**Title**: {ticket.title}
**Status**: {status_emoji} {ticket.status.value.replace('_', ' ').title()}
**Priority**: {priority_emoji} {ticket.priority.value.title()}
**Category**: 📂 {ticket.category}
**Created**: 📅 {ticket.created_at.strftime('%Y-%m-%d %H:%M')}
**Created by**: 👤 {ticket.creator.full_name if ticket.creator else 'Unknown'}"""
        
        if ticket.assigned_to:
            assigned_names = [u.full_name for u in ticket.assigned_to]
            details += f"\n**Assigned to**: 👥 {', '.join(assigned_names)}"
        
        if ticket.sla_deadline:
            sla_status = "⚠️ Overdue" if ticket.sla_deadline < datetime.utcnow() else "✅ On time"
            details += f"\n**SLA Deadline**: ⏰ {ticket.sla_deadline.strftime('%Y-%m-%d %H:%M')} ({sla_status})"
        
        if ticket.affected_system:
            details += f"\n**Affected System**: 💻 {ticket.affected_system}"
        
        if ticket.location:
            details += f"\n**Location**: 📍 {ticket.location}"
        
        details += f"\n\n**Description**:\n{ticket.description}"
        
        if ticket.suggested_solutions:
            details += f"\n\n**Suggested Solutions**:\n{ticket.suggested_solutions}"
        
        if ticket.resolved_at:
            details += f"\n\n**Resolved**: ✅ {ticket.resolved_at.strftime('%Y-%m-%d %H:%M')}"
        
        return details
    

    
    def add_knowledge_from_tickets(self):
        """Add resolved tickets to knowledge base"""
        db = self.get_db_session()
        try:
            resolved_tickets = db.query(Ticket).filter(
                Ticket.status == TicketStatus.RESOLVED,
                Ticket.suggested_solutions.isnot(None)
            ).all()
            
            documents = []
            for ticket in resolved_tickets:
                doc = f"Issue: {ticket.title}\nDescription: {ticket.description}\nSolution: {ticket.suggested_solutions}"
                documents.append(doc)
            
            if documents:
                self.vector_store.add_documents(documents)
                return f"Added {len(documents)} resolved tickets to knowledge base"
            
            return "No resolved tickets with solutions found"
        finally:
            db.close()
    
    def sync_knowledge_base(self):
        """Sync database knowledge base with vector store"""
        db = self.get_db_session()
        try:
            kb_articles = db.query(KnowledgeBase).all()
            documents = [f"{article.title}: {article.content}" for article in kb_articles]
            
            if documents:
                self.vector_store.add_documents(documents)
                return f"Synced {len(documents)} knowledge base articles"
            
            return "No knowledge base articles found"
        finally:
            db.close()
    
    def _create_auto_resolved_ticket(self, message: str, user_id: int, priority: str, solution: str, db: Session):
        """Create an auto-resolved ticket for tracking purposes"""
        try:
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                return None
            
            # Generate ticket details
            title = message[:100] if len(message) > 100 else message
            ticket_number = f"TKT-{datetime.utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"
            
            # Create resolved ticket
            db_ticket = Ticket(
                ticket_number=ticket_number,
                title=f"[AUTO-RESOLVED] {title}",
                description=message,
                category="Other",
                priority=TicketPriority(priority),
                status=TicketStatus.RESOLVED,
                creator_id=user.id,
                suggested_solutions=solution,
                auto_category="Auto-Resolved",
                confidence_score=100,
                sla_deadline=datetime.utcnow() + timedelta(hours=1),
                resolved_at=datetime.utcnow()
            )
            
            db.add(db_ticket)
            db.commit()
            print(f"Auto-resolved ticket created: {ticket_number}")
            return ticket_number
            
        except Exception as e:
            print(f"Error creating auto-resolved ticket: {e}")
            db.rollback()
            return None