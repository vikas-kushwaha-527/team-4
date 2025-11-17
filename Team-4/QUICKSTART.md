# Quick Start Guide

Get your IT Help Desk up and running in 5 minutes!

## 🚀 Fast Setup

### 1. Install Python Packages
```bash
pip install -r requirements.txt
```

### 2. Set Up Environment
```bash
# Copy example env file
cp .env.example .env

# Edit .env and add your Anthropic API key
# For quick start, you can use SQLite (already configured in .env.example)
```

### 3. Initialize Database with Demo Data
```bash
python setup.py
```

### 4. Run the Application
```bash
uvicorn main:app --reload
```

### 5. Access the Application
Open your browser to: **http://localhost:8000**

## 🔑 Demo Accounts

| Username | Password | Role |
|----------|----------|------|
| admin | admin@123 | Admin |
| support | support@123 | IT Team |
| user | user@123 | End User |

## 🎯 Quick Test Flow

### As a User:
1. Login with: `user` / `user@123`
2. Click "New Ticket"
3. Enter issue details
4. Submit and see AI categorization!

### As IT Support:
1. Login with: `support` / `suppor@t123`
2. View all open tickets
3. Click a ticket to manage it
4. Update status and add comments

### As Admin:
1. Login with: `admin` / `admin@123`
2. Go to Admin panel
3. Create new users
4. Assign IT team members to tickets

## 🐳 Docker Quick Start

```bash
# Start with Docker Compose
docker-compose up -d

# Initialize database
docker-compose exec web python setup.py

# Access at http://localhost:8000
```

## 🔧 Troubleshooting

### Database Issues
```bash
# Delete existing database and recreate
rm helpdesk.db  # if using SQLite
python setup.py
```

### Missing Dependencies
```bash
pip install -r requirements.txt --upgrade
```

### Port Already in Use
```bash
# Run on different port
uvicorn main:app --port 8001 --reload
```

## 📚 Next Steps

1. ✅ Complete setup above
2. 📖 Read full [README.md](README.md)
3. 🎨 Customize templates in `templates/`
4. ⚙️ Configure AI models in `config/model_config.yaml`
5. 🚀 Deploy to production!

## 💡 Key Features to Try

- **AI Ticket Categorization**: Create a ticket and watch AI categorize it
- **Priority Assessment**: AI automatically assigns priority based on urgency
- **Role-Based Access**: Different views for User, IT Team, and Admin
- **Real-time Dashboard**: Live statistics and ticket overview
- **Comment System**: Internal notes and user-facing updates
- **Ticket Assignment**: Assign multiple IT team members

## 🆘 Need Help?

- Check the [full documentation](README.md)
- Review API endpoints at `http://localhost:8000/docs`
- Check logs for error messages

---

**Happy Ticketing! 🎫**