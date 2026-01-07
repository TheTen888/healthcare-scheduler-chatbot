"""
Protected Chat Routes for Healthcare Provider Scheduling System.

All endpoints in this module require JWT authentication.
Chat messages are persisted to the database for history tracking.
"""

import os
import json
from datetime import datetime
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity

from models.db_models import db, User, ChatHistory

# Initialize Gemini AI
import google.generativeai as genai

GEMINI_API_KEY = os.environ.get('GEMINI_API_KEY')
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)

# Create blueprint
chat_bp = Blueprint('chat', __name__, url_prefix='/api/chat')


# ============================================================================
# PROTECTED CHAT ENDPOINT
# ============================================================================

@chat_bp.route('/message', methods=['POST'])
@jwt_required()
def send_message():
    """
    Process a chat message and save both user input and AI response to history.

    This endpoint is protected - requires valid JWT token.

    Headers:
        Authorization: Bearer <access_token>

    Request Body:
        {
            "message": "User's message text",
            "session_id": "optional-session-id"
        }

    Returns:
        200: Message processed successfully with AI response
        400: Missing message content
        401: Unauthorized (invalid/missing token)
        404: User not found
    """
    current_user_id = int(get_jwt_identity())

    # Verify user exists
    user = User.query.get(current_user_id)
    if not user:
        return jsonify({
            'success': False,
            'error': 'User not found'
        }), 404

    data = request.get_json()
    message = data.get('message', '').strip()
    session_id = data.get('session_id')

    if not message:
        return jsonify({
            'success': False,
            'error': 'Message content is required'
        }), 400

    try:
        # Save user's message to history
        user_message = ChatHistory(
            user_id=current_user_id,
            message_content=message,
            role='user',
            session_id=session_id,
            extra_data={'type': 'chat_message'}
        )
        db.session.add(user_message)

        # Generate AI response (placeholder - integrate with your AI service)
        ai_response = generate_ai_response(message, user)

        # Save AI response to history
        ai_message = ChatHistory(
            user_id=current_user_id,
            message_content=ai_response,
            role='assistant',
            session_id=session_id,
            extra_data={'type': 'chat_response'}
        )
        db.session.add(ai_message)

        db.session.commit()

        return jsonify({
            'success': True,
            'user_message': user_message.to_dict(),
            'ai_response': ai_message.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': f'Failed to process message: {str(e)}'
        }), 500


def generate_ai_response(message: str, user: User) -> str:
    """
    Generate AI response for the user's message.

    This is a placeholder function. In production, this would call
    the Gemini API or other AI service.

    Args:
        message: User's input message
        user: Current user object

    Returns:
        AI-generated response string
    """
    # Simple placeholder responses based on message content
    message_lower = message.lower()

    if 'pto' in message_lower or 'time off' in message_lower or 'vacation' in message_lower:
        return f"I can help you manage your PTO requests, {user.name}. Please specify the dates you'd like to take off (e.g., 'I need PTO from January 15 to January 17')."

    if 'schedule' in message_lower:
        return f"I can help you optimize your schedule. Would you like me to generate a new schedule based on your current constraints?"

    if 'availability' in message_lower:
        return "I can update your weekly availability. Please tell me which days and hours you'd like to work (e.g., 'I want to work Monday through Thursday, 9am to 5pm')."

    if 'patient' in message_lower and 'limit' in message_lower:
        return "I can adjust your daily patient limit. What would you like to set as your maximum patients per day?"

    if 'hello' in message_lower or 'hi' in message_lower:
        return f"Hello {user.name}! I'm your healthcare scheduling assistant. How can I help you today? You can ask me to manage PTO, update your availability, or generate an optimized schedule."

    if 'help' in message_lower:
        return """I can help you with:
• **PTO Requests**: "I need time off on January 15th"
• **Weekly Availability**: "I don't work on Fridays"
• **Patient Limits**: "Set my daily limit to 12 patients"
• **Schedule Generation**: "Generate my schedule for next month"
• **Facility Constraints**: "I must visit Facility F101 every Monday"

What would you like to do?"""

    # Default response
    return f"I received your message: '{message}'. I'm your scheduling assistant - I can help you manage PTO, update availability, set patient limits, or generate optimized schedules. How can I assist you today?"


# ============================================================================
# CHAT HISTORY ENDPOINTS
# ============================================================================

@chat_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    """
    Get chat history for the current logged-in user.

    Headers:
        Authorization: Bearer <access_token>

    Query Parameters:
        session_id: Optional - filter by session
        limit: Number of messages (default 50, max 200)
        offset: Pagination offset (default 0)
        order: 'asc' or 'desc' (default 'desc' - newest first)

    Returns:
        200: List of chat messages
        401: Unauthorized
    """
    current_user_id = int(get_jwt_identity())

    # Get query parameters
    session_id = request.args.get('session_id')
    limit = min(int(request.args.get('limit', 50)), 200)
    offset = int(request.args.get('offset', 0))
    order = request.args.get('order', 'desc')

    # Build query
    query = ChatHistory.query.filter_by(user_id=current_user_id)

    if session_id:
        query = query.filter_by(session_id=session_id)

    # Apply ordering
    if order == 'asc':
        query = query.order_by(ChatHistory.timestamp.asc())
    else:
        query = query.order_by(ChatHistory.timestamp.desc())

    # Get total count for pagination
    total_count = query.count()

    # Apply pagination
    messages = query.offset(offset).limit(limit).all()

    # If descending order, reverse for chronological display
    if order == 'desc':
        messages = list(reversed(messages))

    return jsonify({
        'success': True,
        'messages': [msg.to_dict() for msg in messages],
        'pagination': {
            'total': total_count,
            'limit': limit,
            'offset': offset,
            'has_more': (offset + limit) < total_count
        }
    }), 200


@chat_bp.route('/history/sessions', methods=['GET'])
@jwt_required()
def get_sessions():
    """
    Get list of unique chat sessions for the current user.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: List of session IDs with message counts
    """
    current_user_id = int(get_jwt_identity())

    # Get unique sessions with message counts
    from sqlalchemy import func

    sessions = db.session.query(
        ChatHistory.session_id,
        func.count(ChatHistory.id).label('message_count'),
        func.min(ChatHistory.timestamp).label('started_at'),
        func.max(ChatHistory.timestamp).label('last_message_at')
    ).filter(
        ChatHistory.user_id == current_user_id,
        ChatHistory.session_id.isnot(None)
    ).group_by(
        ChatHistory.session_id
    ).order_by(
        func.max(ChatHistory.timestamp).desc()
    ).all()

    return jsonify({
        'success': True,
        'sessions': [{
            'session_id': s.session_id,
            'message_count': s.message_count,
            'started_at': s.started_at.isoformat() if s.started_at else None,
            'last_message_at': s.last_message_at.isoformat() if s.last_message_at else None
        } for s in sessions]
    }), 200


@chat_bp.route('/history/<int:message_id>', methods=['DELETE'])
@jwt_required()
def delete_message(message_id):
    """
    Delete a specific chat message.

    Headers:
        Authorization: Bearer <access_token>

    Returns:
        200: Message deleted
        404: Message not found or not owned by user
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
        'message': 'Message deleted successfully'
    }), 200


@chat_bp.route('/history/clear', methods=['DELETE'])
@jwt_required()
def clear_history():
    """
    Clear all chat history for the current user.

    Headers:
        Authorization: Bearer <access_token>

    Query Parameters:
        session_id: Optional - only clear specific session

    Returns:
        200: History cleared with count of deleted messages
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
        'message': f'Cleared {deleted_count} messages'
    }), 200


# ============================================================================
# CONVERSATION CONTEXT ENDPOINT
# ============================================================================

@chat_bp.route('/context', methods=['GET'])
@jwt_required()
def get_conversation_context():
    """
    Get recent conversation context for AI continuity.

    Returns the last N messages to provide context for AI responses.

    Headers:
        Authorization: Bearer <access_token>

    Query Parameters:
        session_id: Optional session filter
        limit: Number of recent messages (default 10, max 50)

    Returns:
        200: Recent messages formatted for AI context
    """
    current_user_id = int(get_jwt_identity())

    session_id = request.args.get('session_id')
    limit = min(int(request.args.get('limit', 10)), 50)

    query = ChatHistory.query.filter_by(user_id=current_user_id)

    if session_id:
        query = query.filter_by(session_id=session_id)

    messages = query.order_by(ChatHistory.timestamp.desc()).limit(limit).all()

    # Reverse to get chronological order
    messages = list(reversed(messages))

    # Format for AI context
    context = [{
        'role': msg.role,
        'content': msg.message_content,
        'timestamp': msg.timestamp.isoformat()
    } for msg in messages]

    return jsonify({
        'success': True,
        'context': context,
        'message_count': len(context)
    }), 200


# ============================================================================
# GEMINI AI PARSING ENDPOINT
# ============================================================================

# Day of week enum values
DAYS_OF_WEEK = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']


def get_schema_for_state(state: str) -> dict:
    """Return the appropriate JSON schema based on conversation state."""
    if state == 'GREETING':
        return {
            "type": "object",
            "properties": {
                "role": {"type": "string", "enum": ["provider", "administrator"]}
            }
        }
    elif state == 'AWAITING_NAME':
        return {
            "type": "object",
            "properties": {
                "name": {"type": "string"}
            }
        }
    elif state == 'AWAITING_ID':
        return {
            "type": "object",
            "properties": {
                "id": {"type": "string"}
            }
        }
    elif state in ['CONFIRMING_IDENTITY', 'AWAITING_SCHEDULE_CONFIRMATION']:
        return {
            "type": "object",
            "properties": {
                "confirmation": {"type": "boolean"}
            }
        }
    else:  # SCHEDULING
        return {
            "type": "object",
            "properties": {
                "selectedStartDate": {"type": "string"},
                "horizon": {"type": "string", "enum": ["month", "quarter"]},
                "startMonth": {"type": "string"},
                "emailRecipient": {"type": "string"},
                "ptoRemovals": {"type": "array", "items": {"type": "string"}},
                "dateConstraintRemovals": {"type": "array", "items": {"type": "string"}},
                "dayOfWeekConstraintRemovals": {"type": "array", "items": {"type": "string"}},
                "censusMonth": {"type": "string"},
                "ptoRequests": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "startDate": {"type": "string"},
                            "endDate": {"type": "string"}
                        }
                    }
                },
                "weeklyAvailability": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "day": {"type": "string", "enum": DAYS_OF_WEEK},
                            "isWorking": {"type": "boolean"},
                            "startTime": {"type": "string"},
                            "endTime": {"type": "string"}
                        }
                    }
                },
                "dailyPatientLimit": {"type": "integer"},
                "dayOfWeekConstraints": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "facilityId": {"type": "string"},
                            "day": {"type": "string", "enum": DAYS_OF_WEEK}
                        }
                    }
                },
                "dateConstraints": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "facilityId": {"type": "string"},
                            "date": {"type": "string"}
                        }
                    }
                },
                "unclearRequest": {"type": "string"}
            }
        }


def build_prompt(user_request: str, state: str, current_constraints: dict) -> str:
    """Build the appropriate prompt based on conversation state."""
    if state == 'GREETING':
        return f'The user was asked if they are a provider or an administrator. Their response is: "{user_request}". Extract their role.'
    elif state == 'AWAITING_NAME':
        return f'The user was asked for their full name. Their response is: "{user_request}". Extract their full name.'
    elif state == 'AWAITING_ID':
        return f'The user was asked for their ID. Their response is: "{user_request}". Extract their ID. The ID might be alphanumeric.'
    elif state in ['CONFIRMING_IDENTITY', 'AWAITING_SCHEDULE_CONFIRMATION']:
        return f'The user was asked to confirm with a "yes" or "no". Their response is: "{user_request}". Return a JSON object with a single key "confirmation" set to true if the response is affirmative (yes, yeah, yep, sure, ok, correct, etc.) or false if negative (no, nope, cancel, etc.).'
    else:  # SCHEDULING
        today = datetime.now().strftime('%Y-%m-%d')
        return f'''You are a healthcare scheduling assistant.
Your goal is to translate natural language inputs from a provider into structured scheduling constraints for an optimization model. The current date is {today}.
Parse the provider's request and extract any changes to their constraints, based on the current constraints.

Current Constraints: {json.dumps(current_constraints, indent=2)}
Provider's Request: "{user_request}"

Instructions:
1) **EMAIL REQUESTS (HIGHEST PRIORITY)**: If the user asks to send, email, or share the schedule to someone, extract the email address into the "emailRecipient" field.
   - Examples: "send email to boss@gmail.com", "email this to john@company.com", "send my schedule to test@example.com", "share with manager@work.org"
   - Just extract the email address, e.g., {{"emailRecipient": "boss@gmail.com"}}
   - If this is detected, you can return ONLY the emailRecipient field.

2) Detect if the user prefers a monthly or quarterly planning horizon:
   - If they say "quarter", "quarterly schedule", "plan next quarter", etc., set horizon = "quarter".
   - If they say "month" or "monthly", set horizon = "month".
3) If horizon = "quarter", set startMonth (YYYY-MM) to the FIRST month of the quarter when possible:
   - "Q1 YYYY" -> YYYY-01, "Q2 YYYY" -> YYYY-04, "Q3 YYYY" -> YYYY-07, "Q4 YYYY" -> YYYY-10.
   - "this quarter" -> the first month of the current quarter.
   - "next quarter" -> the first month of the next quarter.
   - If no quarter is implied, omit startMonth.
4) Start Date: If the user specifies a specific start date (e.g., 'start next Monday', 'begin on 2026-07-20'), extract this date into selectedStartDate in YYYY-MM-DD format. You must calculate the date and ensure it is a Monday.
5) PTO:
   - Extract NEW PTO dates into ptoRequests[].
   - If the user wants to CANCEL, REMOVE, or CHANGE a PTO, put the old start date (YYYY-MM-DD) into ptoRemovals[].
   - Example: "Change PTO from Jan 1 to Jan 2" -> ptoRemovals=["2024-01-01"], ptoRequests=[{{startDate:"2024-01-02",...}}].
6) Weekly availability:
   - Update weeklyAvailability[] entries by day (e.g., "I don't work Fridays").
7) Daily patient load:
   - Set dailyPatientLimit to the stated integer (e.g., "max 15 per day").
8) Required visit on a calendar date:
   - Add to dateConstraints[] with {{ facilityId, date }} (YYYY-MM-DD).
   - To remove, add the date (YYYY-MM-DD) to dateConstraintRemovals[].
9) Required visit on a day-of-week:
   - Add to dayOfWeekConstraints[] with {{ facilityId, day }}.
   - To remove, add the day name (e.g., "Monday") to dayOfWeekConstraintRemovals[].
10) If ambiguous, set unclearRequest with a short clarifying question.
11) Output a concise JSON strictly matching the provided schema. Include only fields being updated.'''


def infer_horizon_from_text(request: str) -> dict:
    """Infer horizon and startMonth from text."""
    import re
    t = request.lower()
    now = datetime.now()

    # Explicit "Q# 20xx"
    q_match = re.search(r'\bq([1-4])\s*(\d{4})\b', t)
    if q_match:
        q = int(q_match.group(1))
        yyyy = int(q_match.group(2))
        start_month = {1: "01", 2: "04", 3: "07", 4: "10"}[q]
        return {"horizon": "quarter", "startMonth": f"{yyyy}-{start_month}"}

    # "this quarter" / "next quarter" / "quarterly"
    if "next quarter" in t:
        m = now.month
        q_start = m - (m - 1) % 3
        next_start_month = q_start + 3
        year = now.year + (1 if next_start_month > 12 else 0)
        month = ((next_start_month - 1) % 12) + 1
        return {"horizon": "quarter", "startMonth": f"{year}-{str(month).zfill(2)}"}

    if "this quarter" in t:
        m = now.month
        q_start = m - (m - 1) % 3
        return {"horizon": "quarter", "startMonth": f"{now.year}-{str(q_start).zfill(2)}"}

    if "quarter" in t or "quarterly" in t:
        return {"horizon": "quarter"}

    if "monthly" in t or "month" in t:
        return {"horizon": "month"}

    return {}


@chat_bp.route('/parse', methods=['POST'])
def parse_provider_request():
    """
    Parse a provider's natural language request using Gemini AI.

    This endpoint processes user messages and extracts structured data
    based on the current conversation state.

    Headers:
        Authorization: Bearer <access_token>

    Request Body:
        {
            "message": "User's message text",
            "state": "GREETING|AWAITING_NAME|AWAITING_ID|CONFIRMING_IDENTITY|AWAITING_SCHEDULE_CONFIRMATION|SCHEDULING",
            "currentConstraints": { ... optional current constraints object ... }
        }

    Returns:
        200: Parsed data from AI
        400: Missing required fields
        401: Unauthorized
        500: AI processing error
    """
    if not GEMINI_API_KEY:
        return jsonify({
            'success': False,
            'error': 'Gemini API not configured on server'
        }), 500

    data = request.get_json()
    message = data.get('message', '').strip()
    state = data.get('state', 'SCHEDULING')
    current_constraints = data.get('currentConstraints', {})

    if not message:
        return jsonify({
            'success': False,
            'error': 'Message content is required'
        }), 400

    try:
        # Build prompt and get schema
        prompt = build_prompt(message, state, current_constraints)

        # Call Gemini API
        model = genai.GenerativeModel('gemini-2.0-flash')

        # Configure for JSON output
        generation_config = genai.GenerationConfig(
            response_mime_type="application/json"
        )

        response = model.generate_content(
            prompt,
            generation_config=generation_config
        )

        # Parse the response
        response_text = response.text.strip()
        parsed_data = json.loads(response_text)

        # Handle case where Gemini returns an array instead of object
        if isinstance(parsed_data, list) and len(parsed_data) > 0:
            parsed_data = parsed_data[0]

        # For scheduling state, apply inference
        if state == 'SCHEDULING':
            inferred = infer_horizon_from_text(message)
            if inferred.get('horizon') and not parsed_data.get('horizon'):
                parsed_data['horizon'] = inferred['horizon']
            if inferred.get('startMonth') and not parsed_data.get('startMonth'):
                parsed_data['startMonth'] = inferred['startMonth']

            return jsonify({
                'success': True,
                'parsedData': {
                    'scheduleChanges': parsed_data
                },
                'systemResponse': ''
            }), 200
        else:
            return jsonify({
                'success': True,
                'parsedData': parsed_data,
                'systemResponse': ''
            }), 200

    except json.JSONDecodeError as e:
        return jsonify({
            'success': False,
            'error': f'Failed to parse AI response: {str(e)}',
            'systemResponse': "I'm having trouble understanding that. Could you please rephrase?"
        }), 200

    except Exception as e:
        error_msg = str(e)
        if state != 'SCHEDULING':
            user_msg = "I'm having trouble understanding that. Could you please rephrase?"
        else:
            user_msg = "Sorry, I encountered an error while processing your request. Please try again."

        return jsonify({
            'success': False,
            'error': error_msg,
            'systemResponse': user_msg
        }), 200
