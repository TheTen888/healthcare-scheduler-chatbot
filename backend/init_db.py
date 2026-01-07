#!/usr/bin/env python3
"""
Database initialization script.
Run this to create the migrations directory and initial database.
"""

import os
import sys

# Set up Flask app
os.environ['FLASK_APP'] = 'app.py'
os.environ['FLASK_ENV'] = 'development'

from app import app, db
from models.db_models import User, ChatHistory, UserSession

def init_database():
    """Initialize the database and create all tables."""
    with app.app_context():
        # Create all tables
        db.create_all()
        print("Database tables created successfully!")

        # Print table information
        from sqlalchemy import inspect
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        print(f"\nCreated tables: {tables}")

        # Check if database file was created
        db_path = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        if 'sqlite' in db_path:
            db_file = db_path.replace('sqlite:///', '')
            if os.path.exists(db_file):
                print(f"\nSQLite database file created: {db_file}")
                print(f"File size: {os.path.getsize(db_file)} bytes")

if __name__ == '__main__':
    print("Initializing database...")
    init_database()
    print("\nDatabase initialization complete!")
