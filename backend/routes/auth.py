"""
Authentication Routes for Healthcare Provider Scheduling System.

Provides endpoints for:
- User registration
- Login (email/password and Google OAuth)
- Token refresh
- Logout
- Password reset
- User profile management
"""

from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
    current_user
)
from sqlalchemy.exc import IntegrityError

from models.db_models import db, User, ChatHistory, UserSession

# Create blueprint
auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


# ============================================================================
# USER REGISTRATION
# ============================================================================

@auth_bp.route('/register', methods=['POST'])
@auth_bp.route('/signup', methods=['POST'])  # Alias for /register
def register():
    """
    Register a new user account.

    Request Body:
        {
            "email": "user@example.com",
            "password": "securepassword",
            "name": "John Doe",
            "provider_id": "P12345"  // optional
        }

    Returns:
        201: User created successfully
        400: Validation error
        409: Email or provider_id already exists
    """
    data = request.get_json()

    # Validate required fields
    required_fields = ['email', 'password', 'name']
    missing = [f for f in required_fields if not data.get(f)]
    if missing:
        return jsonify({
            'success': False,
            'error': f'Missing required fields: {", ".join(missing)}'
        }), 400

    email = data['email'].lower().strip()
    password = data['password']
    name = data['name'].strip()
    provider_id = data.get('provider_id', '').strip() or None

    # Validate password strength
    if len(password) < 6:
        return jsonify({
            'success': False,
            'error': 'Password must be at least 6 characters long'
        }), 400

    # Validate email format (basic check)
    if '@' not in email or '.' not in email:
        return jsonify({
            'success': False,
            'error': 'Invalid email format'
        }), 400

    # Check if email already exists
    if User.query.filter_by(email=email).first():
        return jsonify({
            'success': False,
            'error': 'An account with this email already exists'
        }), 409

    # Check if provider_id already exists (if provided)
    if provider_id:
        provider_id = provider_id.upper()
        if User.query.filter_by(provider_id=provider_id).first():
            return jsonify({
                'success': False,
                'error': f'Provider ID "{provider_id}" is already registered'
            }), 409

    try:
        # Create new user (password is hashed in the constructor)
        user = User(
            email=email,
            password=password,
            name=name,
            provider_id=provider_id,
            role='provider'
        )

        db.session.add(user)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Account created successfully',
            'user': user.to_dict()
        }), 201

    except IntegrityError as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': 'Account creation failed. Please try again.'
        }), 500
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


# ============================================================================
# USER LOGIN
# ============================================================================

@auth_bp.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return JWT tokens.

    Request Body:
        {
            "email": "user@example.com",
            "password": "securepassword"
        }

    Returns:
        200: Login successful with access and refresh tokens
        400: Missing credentials
        401: Invalid credentials
    """
    data = request.get_json()

    email = data.get('email', '').lower().strip()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({
            'success': False,
            'error': 'Email and password are required'
        }), 400

    # Find user by email
    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        return jsonify({
            'success': False,
            'error': 'Invalid email or password'
        }), 401

    if not user.is_active:
        return jsonify({
            'success': False,
            'error': 'Account is deactivated. Please contact support.'
        }), 401

    # Create tokens with user identity (must be string for JWT)
    access_token = create_access_token(
        identity=str(user.id),
        additional_claims={
            'email': user.email,
            'name': user.name,
            'provider_id': user.provider_id,
            'role': user.role
        }
    )
    refresh_token = create_refresh_token(identity=str(user.id))

    # Store refresh token session
    try:
        from flask_jwt_extended import decode_token
        decoded = decode_token(refresh_token)
        session = UserSession(
            user_id=user.id,
            refresh_token_jti=decoded['jti'],
            expires_at=datetime.fromtimestamp(decoded['exp']),
            user_agent=request.headers.get('User-Agent'),
            ip_address=request.remote_addr
        )
        db.session.add(session)
        db.session.commit()
    except Exception as e:
        print(f"Warning: Could not store session: {e}")

    return jsonify({
        'success': True,
        'message': 'Login successful',
        'access_token': access_token,
        'refresh_token': refresh_token,
        'user': user.to_dict()
    }), 200


@auth_bp.route('/login/google', methods=['POST'])
def google_login():
    """
    Authenticate user via Google OAuth credential.

    Request Body:
        {
            "credential": "google-jwt-token"
        }

    Returns:
        200: Login successful with access and refresh tokens
        400: Invalid credential
        401: Authentication failed
    """
    import base64
    import json

    data = request.get_json()
    credential = data.get('credential')

    if not credential:
        return jsonify({
            'success': False,
            'error': 'Google credential is required'
        }), 400

    try:
        # Decode Google JWT (simplified - in production, verify with Google's public keys)
        parts = credential.split('.')
        if len(parts) != 3:
            raise ValueError('Invalid JWT format')

        # Decode payload (add padding if needed)
        payload_b64 = parts[1]
        padding = 4 - len(payload_b64) % 4
        if padding != 4:
            payload_b64 += '=' * padding

        payload = json.loads(base64.urlsafe_b64decode(payload_b64))

        email = payload.get('email', '').lower().strip()
        name = payload.get('name', '')
        picture = payload.get('picture', '')

        if not email:
            raise ValueError('Email not found in Google credential')

        # Find or create user
        user = User.query.filter_by(email=email).first()

        if not user:
            # Create new user from Google OAuth
            # Generate a random secure password since they'll use Google login
            import secrets
            random_password = secrets.token_urlsafe(32)

            user = User(
                email=email,
                password=random_password,
                name=name or email.split('@')[0],
                provider_id='P79',  # Default provider ID for Google users
                role='provider'
            )
            db.session.add(user)
            db.session.commit()

        if not user.is_active:
            return jsonify({
                'success': False,
                'error': 'Account is deactivated. Please contact support.'
            }), 401

        # Create tokens (identity must be string for JWT)
        access_token = create_access_token(
            identity=str(user.id),
            additional_claims={
                'email': user.email,
                'name': user.name,
                'provider_id': user.provider_id,
                'role': user.role
            }
        )
        refresh_token = create_refresh_token(identity=str(user.id))

        return jsonify({
            'success': True,
            'message': 'Google login successful',
            'access_token': access_token,
            'refresh_token': refresh_token,
            'user': user.to_dict()
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Google authentication failed: {str(e)}'
        }), 401


# ============================================================================
# TOKEN REFRESH
# ============================================================================

@auth_bp.route('/refresh', methods=['POST'])
@jwt_required(refresh=True)
def refresh():
    """
    Refresh access token using refresh token.

    Headers:
        Authorization: Bearer <refresh_token>

    Returns:
        200: New access token
        401: Invalid or expired refresh token
    """
    current_user_id = int(get_jwt_identity())  # Convert string back to int
    jwt_data = get_jwt()

    # Verify session is still valid
    session = UserSession.query.filter_by(
        refresh_token_jti=jwt_data['jti'],
        is_valid=True
    ).first()

    if not session:
        return jsonify({
            'success': False,
            'error': 'Session has been invalidated. Please log in again.'
        }), 401

    # Get user for additional claims
    user = User.query.get(current_user_id)
    if not user or not user.is_active:
        return jsonify({
            'success': False,
            'error': 'User not found or inactive'
        }), 401

    # Update session last used
    session.touch()
    db.session.commit()

    # Create new access token (identity must be string for JWT)
    access_token = create_access_token(
        identity=str(current_user_id),
        additional_claims={
            'email': user.email,
            'name': user.name,
            'provider_id': user.provider_id,
            'role': user.role
        }
    )

    return jsonify({
        'success': True,
        'access_token': access_token
    }), 200


# ============================================================================
# LOGOUT
# ============================================================================

@auth_bp.route('/logout', methods=['POST'])
@jwt_required()
def logout():
    """
    Logout user and invalidate tokens.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Logout successful
    """
    # Note: In a stateless JWT setup, we can't truly invalidate access tokens
    # But we can invalidate refresh tokens stored in the database

    jwt_data = get_jwt()

    # Invalidate all sessions for this user (optional: only current session)
    current_user_id = int(get_jwt_identity())
    sessions = UserSession.query.filter_by(user_id=current_user_id, is_valid=True).all()

    for session in sessions:
        session.invalidate()

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Logout successful'
    }), 200


# ============================================================================
# USER PROFILE
# ============================================================================

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """
    Get current user's profile.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: User profile
        401: Unauthorized
    """
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({
            'success': False,
            'error': 'User not found'
        }), 404

    return jsonify({
        'success': True,
        'user': user.to_dict()
    }), 200


@auth_bp.route('/me', methods=['PUT'])
@jwt_required()
def update_profile():
    """
    Update current user's profile.

    Headers:
        Authorization: Bearer <access_token>

    Request Body:
        {
            "name": "New Name",
            "provider_id": "P12345"
        }

    Returns:
        200: Profile updated
        400: Validation error
    """
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({
            'success': False,
            'error': 'User not found'
        }), 404

    data = request.get_json()

    # Update allowed fields
    if 'name' in data and data['name'].strip():
        user.name = data['name'].strip()

    if 'provider_id' in data:
        new_provider_id = data['provider_id'].strip().upper() if data['provider_id'] else None
        if new_provider_id and new_provider_id != user.provider_id:
            # Check if new provider_id is already taken
            existing = User.query.filter_by(provider_id=new_provider_id).first()
            if existing and existing.id != user.id:
                return jsonify({
                    'success': False,
                    'error': f'Provider ID "{new_provider_id}" is already taken'
                }), 400
            user.provider_id = new_provider_id

    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Profile updated successfully',
        'user': user.to_dict()
    }), 200


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """
    Change current user's password.

    Headers:
        Authorization: Bearer <access_token>

    Request Body:
        {
            "current_password": "oldpassword",
            "new_password": "newpassword"
        }

    Returns:
        200: Password changed
        400: Validation error
        401: Invalid current password
    """
    current_user_id = int(get_jwt_identity())
    user = User.query.get(current_user_id)

    if not user:
        return jsonify({
            'success': False,
            'error': 'User not found'
        }), 404

    data = request.get_json()

    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')

    if not current_password or not new_password:
        return jsonify({
            'success': False,
            'error': 'Current password and new password are required'
        }), 400

    if not user.check_password(current_password):
        return jsonify({
            'success': False,
            'error': 'Current password is incorrect'
        }), 401

    if len(new_password) < 6:
        return jsonify({
            'success': False,
            'error': 'New password must be at least 6 characters long'
        }), 400

    user.set_password(new_password)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Password changed successfully'
    }), 200


# ============================================================================
# CHAT HISTORY
# ============================================================================

@auth_bp.route('/chat/history', methods=['GET'])
@jwt_required()
def get_chat_history():
    """
    Get current user's chat history.

    Headers:
        Authorization: Bearer <access_token>

    Query Parameters:
        session_id: Optional session filter
        limit: Number of messages (default 100)
        offset: Pagination offset (default 0)

    Returns:
        200: List of chat messages
    """
    current_user_id = int(get_jwt_identity())

    session_id = request.args.get('session_id')
    limit = min(int(request.args.get('limit', 100)), 500)
    offset = int(request.args.get('offset', 0))

    query = ChatHistory.query.filter_by(user_id=current_user_id)

    if session_id:
        query = query.filter_by(session_id=session_id)

    messages = query.order_by(ChatHistory.timestamp.desc()) \
        .offset(offset) \
        .limit(limit) \
        .all()

    return jsonify({
        'success': True,
        'messages': [msg.to_dict() for msg in reversed(messages)],
        'count': len(messages)
    }), 200


@auth_bp.route('/chat/history', methods=['POST'])
@jwt_required()
def save_chat_message():
    """
    Save a chat message to history.

    Headers:
        Authorization: Bearer <access_token>

    Request Body:
        {
            "message_content": "User's message",
            "role": "user" | "assistant",
            "session_id": "optional-session-id",
            "extra_data": {}  // optional
        }

    Returns:
        201: Message saved
        400: Validation error
    """
    current_user_id = int(get_jwt_identity())
    data = request.get_json()

    message_content = data.get('message_content', '').strip()
    role = data.get('role', '')
    session_id = data.get('session_id')
    extra_data = data.get('extra_data')

    if not message_content:
        return jsonify({
            'success': False,
            'error': 'Message content is required'
        }), 400

    if role not in ('user', 'assistant'):
        return jsonify({
            'success': False,
            'error': 'Role must be "user" or "assistant"'
        }), 400

    try:
        message = ChatHistory(
            user_id=current_user_id,
            message_content=message_content,
            role=role,
            session_id=session_id,
            extra_data=extra_data
        )

        db.session.add(message)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': message.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@auth_bp.route('/chat/history/<int:message_id>', methods=['DELETE'])
@jwt_required()
def delete_chat_message(message_id):
    """
    Delete a specific chat message.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Message deleted
        404: Message not found
    """
    current_user_id = int(get_jwt_identity())

    message = ChatHistory.query.filter_by(
        id=message_id,
        user_id=current_user_id
    ).first()

    if not message:
        return jsonify({
            'success': False,
            'error': 'Message not found'
        }), 404

    db.session.delete(message)
    db.session.commit()

    return jsonify({
        'success': True,
        'message': 'Message deleted'
    }), 200


@auth_bp.route('/chat/history/clear', methods=['DELETE'])
@jwt_required()
def clear_chat_history():
    """
    Clear all chat history for current user.

    Headers:
        Authorization: Bearer <access_token>

    Query Parameters:
        session_id: Optional - only clear specific session

    Returns:
        200: History cleared
    """
    current_user_id = int(get_jwt_identity())
    session_id = request.args.get('session_id')

    query = ChatHistory.query.filter_by(user_id=current_user_id)

    if session_id:
        query = query.filter_by(session_id=session_id)

    deleted_count = query.delete()
    db.session.commit()

    return jsonify({
        'success': True,
        'message': f'Deleted {deleted_count} messages'
    }), 200
