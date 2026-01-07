#!/usr/bin/env python3
"""
Production server runner script.
Runs Flask in production mode, serving the built React frontend.

Usage:
    python run_production.py

Before running:
    1. Build the frontend: cd frontend && npm run build
    2. Set environment variables (or use defaults for local testing)
"""

import os
import sys

# Set production environment
os.environ['FLASK_ENV'] = 'production'

# For local testing, use simple defaults (override in real production)
if not os.environ.get('SECRET_KEY'):
    os.environ['SECRET_KEY'] = 'local-production-test-secret-key'
if not os.environ.get('JWT_SECRET_KEY'):
    os.environ['JWT_SECRET_KEY'] = 'local-production-test-jwt-key'


def main():
    print("=" * 60)
    print("PRODUCTION MODE - Healthcare Scheduling Server")
    print("=" * 60)

    try:
        # Check if frontend build exists
        from pathlib import Path
        build_dir = Path(__file__).parent / 'frontend' / 'dist'

        if not build_dir.exists():
            print("\n[ERROR] Frontend build not found!")
            print(f"Expected at: {build_dir}")
            print("\nRun the following commands first:")
            print("  cd frontend")
            print("  npm run build")
            sys.exit(1)

        print(f"\n[OK] Frontend build found: {build_dir}")

        # Check for index.html
        index_file = build_dir / 'index.html'
        if not index_file.exists():
            print(f"\n[ERROR] index.html not found in {build_dir}")
            sys.exit(1)

        print(f"[OK] index.html found")

        # Import and run the app
        print("\nLoading Flask application...")
        from app import app

        print(f"[OK] App loaded with {len(list(app.url_map.iter_rules()))} routes")

        # List a few key routes
        routes = [r.rule for r in app.url_map.iter_rules() if 'static' not in r.rule]
        print(f"\nSample API routes: {routes[:5]}")

        print("\n" + "=" * 60)
        print(f"Server starting on http://localhost:5001")
        print("Open this URL in your browser to test the full application")
        print("Press Ctrl+C to stop")
        print("=" * 60 + "\n")

        # Run the app (debug=False for production)
        app.run(
            host='0.0.0.0',
            port=5001,
            debug=False,
            use_reloader=False
        )

    except ImportError as e:
        print(f"\n[ERROR] Import failed: {e}")
        print("\nTry reinstalling dependencies:")
        print("  pip install -r requirements.txt")
        sys.exit(1)

    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
