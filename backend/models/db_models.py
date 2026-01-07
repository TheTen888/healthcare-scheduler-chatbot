"""
Database Models for Healthcare Provider Scheduling System.

This module defines SQLAlchemy models for user authentication and chat history persistence.
Passwords are stored as bcrypt hashes - NEVER as plain text.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt

# Initialize extensions (will be bound to app in app.py)
db = SQLAlchemy()
bcrypt = Bcrypt()


class User(db.Model):
    """
    User model for authentication and profile management.

    Attributes:
        id: Primary key
        email: Unique email address for login
        password_hash: Bcrypt hash of the user's password (NEVER store plain text!)
        name: User's display name
        provider_id: Healthcare provider identifier (e.g., 'P79')
        role: User role ('provider' or 'administrator')
        is_active: Whether the account is active
        created_at: Account creation timestamp
        updated_at: Last update timestamp
    """

    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    name = db.Column(db.String(255), nullable=False)
    provider_id = db.Column(db.String(50), unique=True, nullable=True, index=True)
    role = db.Column(db.String(50), nullable=False, default='provider')
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship to chat history
    chat_messages = db.relationship('ChatHistory', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def __init__(self, email: str, password: str, name: str, provider_id: str = None, role: str = 'provider'):
        """
        Initialize a new user with a hashed password.

        Args:
            email: User's email address
            password: Plain text password (will be hashed)
            name: User's display name
            provider_id: Optional healthcare provider ID
            role: User role (default: 'provider')
        """
        self.email = email.lower().strip()
        self.set_password(password)
        self.name = name.strip()
        self.provider_id = provider_id.upper().strip() if provider_id else None
        self.role = role

    def set_password(self, password: str) -> None:
        """
        Hash and set the user's password.

        SECURITY: Uses bcrypt with automatic salt generation.
        The password is NEVER stored in plain text.

        Args:
            password: Plain text password to hash
        """
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password: str) -> bool:
        """
        Verify a password against the stored hash.

        Args:
            password: Plain text password to verify

        Returns:
            True if password matches, False otherwise
        """
        return bcrypt.check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        """
        Convert user to dictionary for JSON serialization.

        NOTE: password_hash is intentionally excluded for security.
        """
        return {
            'id': self.id,
            'email': self.email,
            'name': self.name,
            'provider_id': self.provider_id,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }

    def __repr__(self):
        return f'<User {self.email}>'


class ChatHistory(db.Model):
    """
    Chat history model for persisting conversation messages.

    Stores both user messages and AI responses for conversation continuity
    and analytics purposes.

    Attributes:
        id: Primary key
        user_id: Foreign key to User
        message_content: The actual message text
        role: Message sender role ('user' or 'assistant')
        session_id: Optional session identifier for grouping conversations
        metadata: JSON field for additional context (constraints, parsed data, etc.)
        timestamp: When the message was created
    """

    __tablename__ = 'chat_history'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    message_content = db.Column(db.Text, nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'user' or 'assistant'
    session_id = db.Column(db.String(100), nullable=True, index=True)  # For grouping conversations
    extra_data = db.Column(db.JSON, nullable=True)  # Store parsed constraints, etc.
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)

    # Validation constraint for role
    __table_args__ = (
        db.CheckConstraint(role.in_(['user', 'assistant']), name='valid_role'),
    )

    def __init__(self, user_id: int, message_content: str, role: str, session_id: str = None, extra_data: dict = None):
        """
        Initialize a new chat message.

        Args:
            user_id: ID of the user who sent/received the message
            message_content: The message text
            role: 'user' for user messages, 'assistant' for AI responses
            session_id: Optional session identifier
            extra_data: Optional additional data (parsed constraints, etc.)
        """
        if role not in ('user', 'assistant'):
            raise ValueError(f"Invalid role: {role}. Must be 'user' or 'assistant'")

        self.user_id = user_id
        self.message_content = message_content
        self.role = role
        self.session_id = session_id
        self.extra_data = extra_data

    def to_dict(self) -> dict:
        """Convert chat message to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'message_content': self.message_content,
            'role': self.role,
            'session_id': self.session_id,
            'extra_data': self.extra_data,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
        }

    def __repr__(self):
        return f'<ChatHistory {self.id} - {self.role}>'


class UserSession(db.Model):
    """
    User session model for tracking active sessions and refresh tokens.

    Enables secure token refresh and session management.
    """

    __tablename__ = 'user_sessions'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    refresh_token_jti = db.Column(db.String(255), unique=True, nullable=False, index=True)
    user_agent = db.Column(db.String(500), nullable=True)
    ip_address = db.Column(db.String(50), nullable=True)
    is_valid = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    last_used_at = db.Column(db.DateTime, nullable=True)

    # Relationship to user
    user = db.relationship('User', backref=db.backref('sessions', lazy='dynamic'))

    def __init__(self, user_id: int, refresh_token_jti: str, expires_at: datetime,
                 user_agent: str = None, ip_address: str = None):
        self.user_id = user_id
        self.refresh_token_jti = refresh_token_jti
        self.expires_at = expires_at
        self.user_agent = user_agent
        self.ip_address = ip_address

    def invalidate(self):
        """Invalidate this session (for logout)."""
        self.is_valid = False

    def touch(self):
        """Update last used timestamp."""
        self.last_used_at = datetime.utcnow()

    def to_dict(self) -> dict:
        """Convert session to dictionary for JSON serialization."""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'is_valid': self.is_valid,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'last_used_at': self.last_used_at.isoformat() if self.last_used_at else None,
        }

    def __repr__(self):
        return f'<UserSession {self.id} - User {self.user_id}>'
