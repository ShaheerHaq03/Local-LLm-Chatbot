#!/usr/bin/env python3
"""
Database initialization script for Local LLM Chat Application
"""

import os
import sys
from datetime import datetime
from flask import Flask
from sqlalchemy import inspect
from models import db, Chat, Message, UploadedFile, User
from config import DATABASE_URL

def create_app():
    """Create Flask app for database initialization"""
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Initialize database
    db.init_app(app)
    
    return app

def init_database():
    """Initialize the database and create tables"""
    app = create_app()
    
    with app.app_context():
        print("Creating database tables...")
        
        # Create all tables
        db.create_all()
        
        print("✓ Database tables created successfully!")
        
        # Check if tables were created
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"✓ Tables created: {tables}")
        
        # Test database connection
        try:
            # Try to query the database
            chat_count = Chat.query.count()
            print(f"✓ Database connection successful! Current chats: {chat_count}")
        except Exception as e:
            print(f"✗ Database connection failed: {e}")
            return False
    
    return True

def migrate_json_data():
    """Migrate existing JSON data to database (if any)"""
    import json
    
    json_file = "chat_history.json"
    if not os.path.exists(json_file):
        print("No existing JSON data to migrate.")
        return
    
    app = create_app()
    
    with app.app_context():
        try:
            with open(json_file, 'r') as f:
                chat_data = json.load(f)
            
            print(f"Migrating {len(chat_data)} chats from JSON...")
            
            for chat_dict in chat_data:
                # Create chat
                chat = Chat(
                    id=chat_dict.get('id'),
                    title=chat_dict.get('title', 'Migrated Chat'),
                    created_at=datetime.fromisoformat(chat_dict.get('created_at')) if chat_dict.get('created_at') else None,
                    updated_at=datetime.fromisoformat(chat_dict.get('updated_at')) if chat_dict.get('updated_at') else None
                )
                
                db.session.add(chat)
                
                # Create messages
                for msg_dict in chat_dict.get('messages', []):
                    message = Message(
                        id=msg_dict.get('id'),
                        chat_id=chat.id,
                        role=msg_dict.get('role'),
                        content=msg_dict.get('content'),
                        timestamp=datetime.fromisoformat(msg_dict.get('timestamp')) if msg_dict.get('timestamp') else None
                    )
                    db.session.add(message)
            
            db.session.commit()
            print("✓ JSON data migrated successfully!")
            
            # Backup the old JSON file
            backup_file = f"{json_file}.backup"
            os.rename(json_file, backup_file)
            print(f"✓ Original JSON file backed up as {backup_file}")
            
        except Exception as e:
            print(f"✗ Migration failed: {e}")
            db.session.rollback()

if __name__ == "__main__":
    print("Local LLM Chat - Database Initialization")
    print("=" * 50)
    
    # Check if we should use SQLite for development
    if DATABASE_URL.startswith("sqlite"):
        print("Using SQLite database (development mode)")
    else:
        print("Using PostgreSQL database")
        print("Make sure PostgreSQL is running and the database 'local_llm_chat' exists")
    
    # Initialize database
    if init_database():
        print("\n" + "=" * 50)
        print("Database initialization completed successfully!")
        
        # Ask if user wants to migrate existing data
        if os.path.exists("chat_history.json"):
            response = input("\nDo you want to migrate existing JSON data? (y/n): ")
            if response.lower() == 'y':
                migrate_json_data()
        
        print("\nYou can now start the application with: python app.py")
    else:
        print("\nDatabase initialization failed!")
        print("\nTroubleshooting:")
        print("1. For PostgreSQL: Make sure PostgreSQL is running and database exists")
        print("2. For SQLite: Check file permissions")
        print("3. Try using SQLite by changing DATABASE_URL in config.py to:")
        print("   DATABASE_URL = 'sqlite:///local_llm_chat.db'")
        sys.exit(1) 