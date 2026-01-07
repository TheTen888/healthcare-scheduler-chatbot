#!/usr/bin/env python3
"""
Minimal database table creation script.
Creates tables directly using SQLAlchemy without Flask context.
"""

from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Text, Boolean, DateTime, JSON, ForeignKey, CheckConstraint
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

# Create engine with SQLite
DATABASE_URL = 'sqlite:///app.db'
engine = create_engine(DATABASE_URL, echo=True)

# Create base class
Base = declarative_base()


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False)
    provider_id = Column(String(50), unique=True, nullable=True, index=True)
    role = Column(String(50), nullable=False, default='provider')
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class ChatHistory(Base):
    __tablename__ = 'chat_history'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    message_content = Column(Text, nullable=False)
    role = Column(String(20), nullable=False)
    session_id = Column(String(100), nullable=True, index=True)
    extra_data = Column(JSON, nullable=True)
    timestamp = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)

    __table_args__ = (
        CheckConstraint(role.in_(['user', 'assistant']), name='valid_role'),
    )


class UserSession(Base):
    __tablename__ = 'user_sessions'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    refresh_token_jti = Column(String(255), unique=True, nullable=False, index=True)
    user_agent = Column(String(500), nullable=True)
    ip_address = Column(String(50), nullable=True)
    is_valid = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    last_used_at = Column(DateTime, nullable=True)


if __name__ == '__main__':
    print("Creating database tables...")
    Base.metadata.create_all(engine)
    print("Tables created successfully!")

    # List tables
    from sqlalchemy import inspect
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    print(f"Created tables: {tables}")
