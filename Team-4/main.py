from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import os

from src.database.database import init_db
from src.routes import auth, tickets, admin, dashboard, chat
from src.utils.logger import setup_logger

# Initialize logger
logger = setup_logger()

# Rate limiter
limiter = Limiter(key_func=get_remote_address)

# Create FastAPI app
app = FastAPI(
    title="IT Help Desk System",
    description="Automated IT support ticket management with AI-powered categorization",
    version="1.0.0"
)

# Add rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Static files and templates
os.makedirs("static", exist_ok=True)
os.makedirs("templates", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(tickets.router, prefix="/api/tickets", tags=["Tickets"])
app.include_router(admin.router, prefix="/api/admin", tags=["Admin"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat"])

@app.on_event("startup")
async def startup_event():
    """Initialize database and AI agent on startup"""
    logger.info("Starting IT Help Desk application...")
    try:
        init_db()
        logger.info("Database initialized")
    except Exception as e:
        logger.error(f"Database initialization failed: {e}")
        logger.warning("Application starting without database connection")
    
    # Initialize AI agent knowledge base
    try:
        from src.agent.main import initialize_knowledge_base
        if initialize_knowledge_base():
            logger.info("AI agent knowledge base initialized")
        else:
            logger.warning("AI agent knowledge base initialization failed")
    except Exception as e:
        logger.error(f"AI agent initialization failed: {e}")
        logger.warning("Application starting without AI agent")

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Home page - Login"""
    return templates.TemplateResponse("login.html", {"request": request})

@app.get("/dashboard", response_class=HTMLResponse)
async def dashboard_page(request: Request):
    """Dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@app.get("/tickets", response_class=HTMLResponse)
async def tickets_page(request: Request):
    """Tickets page"""
    return templates.TemplateResponse("tickets.html", {"request": request})

@app.get("/ticket/create", response_class=HTMLResponse)
async def create_ticket_page(request: Request):
    """Create ticket page"""
    return templates.TemplateResponse("create_ticket.html", {"request": request})

@app.get("/ticket/{ticket_id}", response_class=HTMLResponse)
async def ticket_detail_page(request: Request, ticket_id: int):
    """Ticket detail page"""
    return templates.TemplateResponse("ticket_detail.html", {
        "request": request,
        "ticket_id": ticket_id
    })

@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    """Admin page"""
    return templates.TemplateResponse("admin.html", {"request": request})

@app.get("/chat", response_class=HTMLResponse)
async def chat_page(request: Request):
    """AI Assistant Chat page"""
    return templates.TemplateResponse("chat.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    from src.database.database import SessionLocal
    db_status = "unknown"
    try:
        db = SessionLocal()
        db.execute("SELECT 1")
        db.close()
        db_status = "connected"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "disconnected"
    
    return {
        "status": "healthy",
        "service": "IT Help Desk",
        "database": db_status
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)