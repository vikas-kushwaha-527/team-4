"""
Setup script to initialize database with demo data
Run this after first time setup: python setup.py
"""
from src.database.database import SessionLocal, init_db
from src.database.models import User, Ticket, Comment, KnowledgeBase, UserRole, TicketStatus, TicketPriority
from src.auth.jwt_handler import get_password_hash
from datetime import datetime, timedelta
import uuid

def generate_ticket_number():
    return f"TKT-{datetime.utcnow().strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

def create_demo_data():
    """Create demo users and sample tickets"""
    db = SessionLocal()
    
    try:
        # Check if data already exists
        if db.query(User).first():
            print("Demo data already exists!")
            return
        
        print("Creating demo data...")
        
        # Create users
        admin = User(
            email="admin@helpdesk.com",
            username="admin",
            full_name="Admin User",
            hashed_password=get_password_hash("admin123"),
            role=UserRole.ADMIN,
            department="IT Management",
            phone="+1234567890"
        )
        
        it_support1 = User(
            email="support@helpdesk.com",
            username="support",
            full_name="John Support",
            hashed_password=get_password_hash("support123"),
            role=UserRole.IT_TEAM,
            department="IT Support",
            phone="+1234567891"
        )
        
        it_support2 = User(
            email="sarah@helpdesk.com",
            username="sarah",
            full_name="Sarah Tech",
            hashed_password=get_password_hash("sarah123"),
            role=UserRole.IT_TEAM,
            department="IT Support",
            phone="+1234567892"
        )
        
        user1 = User(
            email="user@helpdesk.com",
            username="user",
            full_name="Regular User",
            hashed_password=get_password_hash("user123"),
            role=UserRole.USER,
            department="Sales",
            phone="+1234567893"
        )
        
        user2 = User(
            email="alice@helpdesk.com",
            username="alice",
            full_name="Alice Johnson",
            hashed_password=get_password_hash("alice123"),
            role=UserRole.USER,
            department="Marketing",
            phone="+1234567894"
        )
        
        db.add_all([admin, it_support1, it_support2, user1, user2])
        db.commit()
        print("✓ Created users")
        
        # Create sample tickets
        tickets_data = [
            {
                "title": "Cannot access email account",
                "description": "I'm unable to log into my email account since this morning. Getting 'authentication failed' error.",
                "category": "Email",
                "priority": TicketPriority.HIGH,
                "status": TicketStatus.OPEN,
                "creator": user1,
                "affected_system": "Outlook",
                "location": "Building A, Floor 2"
            },
            {
                "title": "Printer not working",
                "description": "The printer on Floor 3 is showing 'paper jam' error but there's no paper stuck. Tried restarting it.",
                "category": "Printing",
                "priority": TicketPriority.MEDIUM,
                "status": TicketStatus.IN_PROGRESS,
                "creator": user2,
                "affected_system": "HP LaserJet Pro",
                "location": "Building A, Floor 3"
            },
            {
                "title": "VPN connection drops frequently",
                "description": "VPN connection drops every 10-15 minutes when working from home. Have to reconnect multiple times.",
                "category": "VPN",
                "priority": TicketPriority.HIGH,
                "status": TicketStatus.OPEN,
                "creator": user1,
                "affected_system": "Cisco AnyConnect",
                "location": "Remote"
            },
            {
                "title": "Need access to shared drive",
                "description": "Please grant me access to the Marketing shared drive folder for the Q4 campaign materials.",
                "category": "Access & Permissions",
                "priority": TicketPriority.MEDIUM,
                "status": TicketStatus.RESOLVED,
                "creator": user2,
                "affected_system": "Network Drive",
                "location": "N/A"
            },
            {
                "title": "Laptop won't turn on",
                "description": "My laptop is not turning on at all. Tried holding power button, checking battery. No lights, no response.",
                "category": "Hardware",
                "priority": TicketPriority.CRITICAL,
                "status": TicketStatus.OPEN,
                "creator": user1,
                "affected_system": "Dell Latitude 5520",
                "location": "Building B, Floor 1"
            }
        ]
        
        for i, ticket_data in enumerate(tickets_data):
            ticket = Ticket(
                ticket_number=generate_ticket_number(),
                title=ticket_data["title"],
                description=ticket_data["description"],
                category=ticket_data["category"],
                priority=ticket_data["priority"],
                status=ticket_data["status"],
                creator=ticket_data["creator"],
                affected_system=ticket_data["affected_system"],
                location=ticket_data["location"],
                created_at=datetime.utcnow() - timedelta(days=i),
                sla_deadline=datetime.utcnow() + timedelta(hours=4)
            )
            
            # Assign some tickets
            if i % 2 == 0:
                ticket.assigned_to.append(it_support1)
            
            db.add(ticket)
        
        db.commit()
        print("✓ Created sample tickets")
        
        # Create knowledge base articles
        kb_articles = [
            {
                "title": "How to reset your password",
                "content": "1. Go to the login page\n2. Click 'Forgot Password'\n3. Enter your email\n4. Check your email for reset link\n5. Follow the link and create new password",
                "category": "Access & Permissions",
                "tags": "password,reset,login"
            },
            {
                "title": "VPN Setup Guide",
                "content": "To set up VPN:\n1. Download Cisco AnyConnect from IT portal\n2. Install the application\n3. Enter VPN address: vpn.company.com\n4. Use your network credentials\n5. Connect to VPN before accessing internal resources",
                "category": "VPN",
                "tags": "vpn,remote,setup"
            },
            {
                "title": "Printer Troubleshooting",
                "content": "Common printer issues:\n1. Check if printer is online\n2. Verify paper is loaded correctly\n3. Clear any paper jams\n4. Restart printer\n5. Check ink/toner levels\n6. Reinstall printer drivers if needed",
                "category": "Printing",
                "tags": "printer,troubleshoot,paper jam"
            }
        ]
        
        for article in kb_articles:
            kb = KnowledgeBase(**article)
            db.add(kb)
        
        db.commit()
        print("✓ Created knowledge base articles")
        
        print("\n✅ Demo data created successfully!")
        print("\nDemo Accounts:")
        print("─" * 50)
        print("Admin:    username=admin     password=admin123")
        print("IT Team:  username=support   password=support123")
        print("IT Team:  username=sarah     password=sarah123")
        print("User:     username=user      password=user123")
        print("User:     username=alice     password=alice123")
        print("─" * 50)
        
    except Exception as e:
        print(f"Error creating demo data: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    print("Initializing database...")
    init_db()
    print("✓ Database initialized")
    
    create_demo_data()