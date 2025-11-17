"""
Reset database and recreate demo data
Run this to fix database issues: python reset_db.py
"""
import os
from src.database.database import engine
from src.database.models import Base

def reset_database():
    """Drop all tables and recreate them"""
    print("Dropping all tables...")
    Base.metadata.drop_all(bind=engine)
    
    print("Creating all tables...")
    Base.metadata.create_all(bind=engine)
    
    print("Database reset complete!")

if __name__ == "__main__":
    # Remove existing database file if using SQLite
    db_file = "helpdesk.db"
    if os.path.exists(db_file):
        os.remove(db_file)
        print(f"Removed existing database file: {db_file}")
    
    reset_database()
    
    # Now run setup to create demo data
    print("\nCreating demo data...")
    from setup import create_demo_data
    create_demo_data()