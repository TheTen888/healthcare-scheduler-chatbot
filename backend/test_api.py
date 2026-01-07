#!/usr/bin/env python3
"""
Test script for API endpoints.
"""

import os
import sys

os.environ['FLASK_APP'] = 'app.py'
os.environ['FLASK_ENV'] = 'development'

print("Testing app creation...")

try:
    from app import create_app
    app = create_app()
    print("App created successfully!")

    # List routes
    print("\nRegistered routes:")
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: r.rule):
        if 'auth' in rule.rule or 'chat' in rule.rule or 'health' in rule.rule:
            methods = ','.join(sorted(m for m in rule.methods if m not in ('HEAD', 'OPTIONS')))
            print(f"  [{methods:6}] {rule.rule}")

    # Test with client
    print("\n" + "="*50)
    print("Testing endpoints with test client...")
    print("="*50)

    with app.test_client() as client:
        # Test health
        print("\n1. Testing /api/health...")
        resp = client.get('/api/health')
        print(f"   Status: {resp.status_code}")
        print(f"   Response: {resp.get_json()}")

        # Test signup
        print("\n2. Testing /api/auth/signup...")
        resp = client.post('/api/auth/signup', json={
            'email': 'testuser@example.com',
            'password': 'password123',
            'name': 'Test User',
            'provider_id': 'P999'
        })
        print(f"   Status: {resp.status_code}")
        data = resp.get_json()
        print(f"   Response: {data}")

        # Test login
        print("\n3. Testing /api/auth/login...")
        resp = client.post('/api/auth/login', json={
            'email': 'testuser@example.com',
            'password': 'password123'
        })
        print(f"   Status: {resp.status_code}")
        data = resp.get_json()
        if data.get('success'):
            access_token = data.get('access_token')
            print(f"   Login successful! Token: {access_token[:50]}...")

            # Test protected endpoint
            print("\n4. Testing /api/chat/message (protected)...")
            resp = client.post('/api/chat/message',
                headers={'Authorization': f'Bearer {access_token}'},
                json={'message': 'Hello, I need help with my schedule'}
            )
            print(f"   Status: {resp.status_code}")
            print(f"   Response: {resp.get_json()}")

            # Test history
            print("\n5. Testing /api/chat/history (protected)...")
            resp = client.get('/api/chat/history',
                headers={'Authorization': f'Bearer {access_token}'}
            )
            print(f"   Status: {resp.status_code}")
            history_data = resp.get_json()
            print(f"   Messages count: {len(history_data.get('messages', []))}")

        else:
            print(f"   Login failed: {data.get('error')}")

    print("\n" + "="*50)
    print("All tests completed!")
    print("="*50)

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
