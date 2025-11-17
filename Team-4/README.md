# IT Help Desk System

A modern, AI-powered IT help desk system built with FastAPI, featuring intelligent ticket categorization, priority assessment, auto-assignment, AI assistant, and role-based access control.

## 🚀 Features

### Core Functionality
- **AI-Powered Ticket Analysis**: Automatic categorization and priority assessment using OpenAI GPT
- **Intelligent Auto-Assignment**: Load-balanced ticket assignment to IT team members
- **AI Assistant Chat**: Interactive AI agent for knowledge base queries and ticket creation
- **Role-Based Access Control**: Three user roles (Admin, IT Team, User) with JWT authentication
- **Smart Ticket Management**: Create, update, assign, and track support tickets
- **Real-time Dashboard**: Statistics and insights for all user roles
- **Knowledge Base Integration**: RAG-based solution suggestions with vector search
- **Comment System**: Internal and public comments on tickets

### User Roles

#### 👤 User
- Create support tickets with AI assistance
- Chat with AI assistant for instant help
- View own tickets and their status
- Add comments to own tickets
- Receive AI-suggested solutions
- Query ticket status through AI assistant

#### 🔧 IT Team
- Automatically receive assigned tickets (load-balanced)
- View all open and assigned tickets
- Update ticket status and priority
- Add internal/public comments
- Access AI-powered solution suggestions
- Chat with AI assistant for technical queries

#### 👑 Admin
- Full system access
- User management (create, update, delete)
- Reassign tickets between IT team members
- View all tickets and analytics
- Manage knowledge base (upload documents, sync data)
- Configure AI assistant knowledge base

## 📋 Prerequisites

- Python 3.12+
- SQLite (SQLite for development)
- OpenAI API key (for AI features)
- Milvus vector database (for knowledge base search)
- Optional: Document processing libraries for knowledge base

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd generative_ai_project
```

### 2. Create Virtual Environment

```bash
python -m venv venv

# On Windows
venv\Scripts\activate

# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

Create a `.env` file in the root directory:

```bash
cp .env.example .env
```

Edit `.env` with your configuration:

```env
# Application
SECRET_KEY=your-secret-key-generate-with-openssl-rand-hex-32
DEBUG=True

# Database
SQLite (development)
DATABASE_URL=sqlite:///./helpdesk.db

# AI Models
OPENAI_API_KEY=your-openai-api-key-here

# Vector Database (for knowledge base)
MILVUS_URI=your-milvus-uri
MILVUS_TOKEN=your-milvus-token
```

### 5. Initialize Database

```bash
# Create database tables and add demo data
python setup.py
```

### 6. Run the Application

```bash
uvicorn main:app --reload
```

The application will be available at `http://localhost:8000`

## 📁 Project Structure

```
Capstone-project/
├── config/
│   ├── model_config.yaml       # AI model and category configurations
│   └── prompt_templates.yaml   # LLM prompt templates
├── src/
│   ├── agent/
│   │   ├── integrated_agent.py # Main AI agent integration
│   │   ├── vector_store.py     # Milvus vector database
│   │   ├── agents.py           # Base agent classes
│   │   └── models.py           # Agent data models
│   ├── auth/
│   │   └── jwt_handler.py      # JWT authentication logic
│   ├── database/
│   │   ├── database.py         # Database connection
│   │   └── models.py           # SQLAlchemy models
│   ├── llm/
│   │   └── claude_client.py    # OpenAI GPT integration
│   ├── routes/
│   │   ├── auth.py             # Authentication endpoints
│   │   ├── tickets.py          # Ticket management endpoints
│   │   ├── admin.py            # Admin endpoints
│   │   ├── dashboard.py        # Dashboard endpoints
│   │   └── chat.py             # AI assistant chat endpoints
│   ├── schemas/
│   │   └── schemas.py          # Pydantic models
│   └── utils/
│       └── logger.py           # Logging configuration
├── templates/
│   ├── base.html               # Base template
│   ├── login.html              # Login page
│   ├── dashboard.html          # Dashboard
│   ├── tickets.html            # Tickets list
│   ├── create_ticket.html      # Create ticket form
│   ├── ticket_detail.html      # Ticket detail view
│   ├── admin.html              # Admin panel
│   └── chat.html               # AI assistant chat interface
├── static/                      # Static files (CSS, JS, images)
├── data/                        # Data storage
├── .env                         # Environment variables
├── requirements.txt             # Python dependencies
├── setup.py                     # Database initialization script
├── main.py                      # FastAPI application
└── README.md                    # This file
```

## 🔐 Demo Accounts

After running `setup.py`, use these accounts to test:

| Role | Username | Password | Access Level |
|------|----------|----------|--------------|
| Admin | admin | admin@123 | Full system access |
| IT Team | support | support@123 | Ticket management |
| IT Team | sarah | sarah@123 | Ticket management |
| User | user | user@123 | Create tickets |
| User | alice | alice@123 | Create tickets |

## 🎯 Usage Guide

### Creating a Ticket (User)

#### Method 1: Traditional Form
1. Log in with user credentials
2. Click "New Ticket" in navigation
3. Fill in:
   - **Title**: Brief summary
   - **Description**: Detailed issue description
   - **Affected System**: (Optional) System/application name
   - **Location**: (Optional) Physical location
   - **Category**: (Optional) AI will suggest if blank
   - **Priority**: (Optional) AI will assess if blank
4. Submit ticket
5. System automatically:
   - Categorizes the ticket using AI
   - Assigns priority level
   - Suggests potential solutions
   - Calculates SLA deadline
   - **Auto-assigns to IT team member with least workload**

#### Method 2: AI Assistant Chat
1. Navigate to AI Assistant chat
2. Describe your issue in natural language
3. AI first searches knowledge base for solutions
4. If no solution found, say "create ticket" to submit
5. AI creates ticket with analyzed category and priority

### Managing Tickets (IT Team)

1. Log in with IT team credentials
2. **Automatically receive assigned tickets** (load-balanced)
3. View assigned and unassigned tickets
4. Click ticket to view details
5. Update status (Open → In Progress → Resolved → Closed)
6. Add comments (internal notes or user-visible)
7. View AI-suggested solutions
8. Use AI assistant for technical queries and knowledge base search

### Admin Functions

1. Log in with admin credentials
2. Access Admin panel
3. **User Management**:
   - Create new users with specific roles
   - Edit user details
   - Activate/deactivate accounts
4. **Ticket Management**:
   - Reassign tickets between IT team members
   - View all tickets regardless of assignment
   - Override auto-assignment when needed
5. **Knowledge Base Management**:
   - Upload documents (PDF, DOC, MD, JSON, CSV, TXT)
   - Add structured knowledge articles
   - Sync resolved tickets to knowledge base
   - Manage vector database content
6. **System Overview**:
   - View comprehensive analytics
   - Monitor SLA compliance
   - Track AI assistant usage

## 🔌 API Endpoints

### Authentication
- `POST /api/auth/register` - Register new user
- `POST /api/auth/login` - Login and get JWT token
- `GET /api/auth/me` - Get current user info
- `POST /api/auth/logout` - Logout

### Tickets
- `POST /api/tickets/` - Create ticket (with auto-assignment)
- `GET /api/tickets/` - List tickets (filtered by role)
- `GET /api/tickets/{id}` - Get ticket details
- `PATCH /api/tickets/{id}` - Update ticket
- `DELETE /api/tickets/{id}` - Delete ticket
- `POST /api/tickets/{id}/assign` - Reassign IT team members
- `POST /api/tickets/{id}/comments` - Add comment
- `GET /api/tickets/{id}/comments` - Get comments

### AI Assistant Chat
- `POST /api/chat/chat` - Chat with AI assistant
- `GET /api/chat/knowledge/search` - Search knowledge base
- `POST /api/chat/knowledge/add` - Add documents to knowledge base (Admin)
- `POST /api/chat/knowledge/upload` - Upload files to knowledge base (Admin)
- `POST /api/chat/knowledge/sync` - Sync database with vector store (Admin)
- `POST /api/chat/knowledge/sync-tickets` - Add resolved tickets to knowledge base (Admin)

### Admin
- `GET /api/admin/users` - List all users
- `POST /api/admin/users` - Create user
- `GET /api/admin/users/{id}` - Get user
- `PATCH /api/admin/users/{id}` - Update user
- `DELETE /api/admin/users/{id}` - Delete user
- `GET /api/admin/it-team` - List IT team members

### Dashboard
- `GET /api/dashboard/stats` - Get dashboard statistics

## 🤖 AI Features

### Intelligent AI Assistant
- **Natural Language Processing**: Understands user queries in conversational language
- **Intent Classification**: Automatically determines if user wants to:
  - Search knowledge base for solutions
  - Query existing tickets
  - Create new support tickets
- **Context-Aware Responses**: Provides relevant information based on user role and history

### Ticket Categorization
The system uses OpenAI GPT to automatically categorize tickets into:
- Hardware
- Software
- Network
- Access & Permissions
- Email
- Printing
- VPN
- Database
- Application Error
- Other

### Priority Assessment
AI analyzes ticket descriptions to assign priority:
- **Critical**: System down, security issues (1 hour SLA)
- **High**: Significant impact (4 hours SLA)
- **Medium**: Moderate impact (24 hours SLA)
- **Low**: Minor issues (72 hours SLA)

### Smart Auto-Assignment
- **Load Balancing**: Assigns tickets to IT team members with least active tickets
- **Workload Distribution**: Ensures fair distribution of work among team members
- **Automatic Status Updates**: Sets tickets to "In Progress" when assigned

### Knowledge Base Integration
- **Vector Search**: Uses Milvus for semantic search of knowledge base
- **RAG-based Solutions**: Retrieval-Augmented Generation for contextual answers
- **Multi-format Support**: Processes PDF, DOC, MD, JSON, CSV, TXT files
- **Self-Learning**: Adds resolved tickets to knowledge base automatically

## 🔧 Configuration

### Model Configuration (`config/model_config.yaml`)

```yaml
models:
  ticket_classifier:
    name: "gpt-4o-mini"
    temperature: 0.3
    max_tokens: 500

categories:
  - Hardware
  - Software
  - Network
  # ... more categories

priorities:
  critical:
    level: 1
    sla_hours: 1
  # ... more priorities

vector_store:
  collection_name: "IT_HELP_DESK_knowledge"
  dimension: 1536
  similarity_threshold: 0.7
```

## 🧪 Testing

### Manual Testing
1. Use demo accounts to test different role workflows
2. **Test AI Assistant**:
   - Ask knowledge base questions
   - Query ticket status
   - Create tickets through chat
3. **Test Auto-Assignment**:
   - Create multiple tickets
   - Verify load balancing among IT team members
4. **Test Knowledge Base**:
   - Upload documents as admin
   - Search for solutions as user
   - Verify AI responses
5. Verify AI categorization and priority assignment

### API Testing
```bash
# Login
curl -X POST "http://localhost:8000/api/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"username":"user","password":"user123"}'

# Create ticket (auto-assigned)
curl -X POST "http://localhost:8000/api/tickets/" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test","description":"Test issue"}'

# Chat with AI assistant
curl -X POST "http://localhost:8000/api/chat/chat" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"message":"How do I reset my password?"}'

# Search knowledge base
curl -X GET "http://localhost:8000/api/chat/knowledge/search?query=email+issues" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## 🚀 Deployment

### Production Checklist
1. Set `DEBUG=False` in `.env`
2. Use strong `SECRET_KEY`
3. Use PostgreSQL database
4. Configure Milvus vector database
5. Set up proper CORS configuration
6. Configure HTTPS
7. Set up rate limiting
8. Configure email notifications (optional)
9. Set up monitoring and logging
10. Secure OpenAI API key
11. Configure vector database backups

### Docker Deployment (Optional)
```dockerfile
# Dockerfile example
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

## 🔒 Security Features

- **JWT Authentication**: Secure token-based auth
- **Password Hashing**: bcrypt for password storage
- **Role-Based Access Control**: Granular permissions
- **Rate Limiting**: API endpoint protection
- **Input Validation**: Pydantic schema validation
- **SQL Injection Prevention**: SQLAlchemy ORM
- **XSS Protection**: Template escaping
- **API Key Security**: Secure OpenAI API key handling
- **Vector Database Security**: Milvus authentication
- **Chat Input Sanitization**: AI assistant input validation

## 📊 Database Schema

### Users
- Authentication and profile information
- Role assignment
- Session management
- Workload tracking for auto-assignment

### Tickets
- Issue tracking
- Category and priority
- SLA deadline tracking
- Auto-assignment relationships
- AI analysis metadata

### Comments
- Public and internal notes
- Threaded discussions

### Knowledge Base
- Solution articles
- Document metadata
- Search optimization
- Vector embeddings integration

### Vector Store (Milvus)
- Document embeddings
- Semantic search indices
- Knowledge base content

## 🤝 Contributing

1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Create Pull Request

## 📝 License

This project is licensed under the MIT License.

## 🆘 Support

For issues and questions:
1. Check existing documentation
2. Review knowledge base articles
3. Create a GitHub issue
4. Contact support team

## 🎓 Learning Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [OpenAI API Documentation](https://platform.openai.com/docs/)
- [Milvus Vector Database](https://milvus.io/docs/)
- [LangChain Documentation](https://python.langchain.com/)
- [JWT Authentication](https://jwt.io/)

---

**Built with ❤️ using FastAPI, OpenAI GPT, Milvus Vector Database, and modern web technologies**