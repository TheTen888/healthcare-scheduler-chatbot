#!/usr/bin/env python3
"""
Simple server runner script.
Run this instead of app.py if you encounter bus errors.
"""

import os
import sys

# Set environment variables
os.environ['FLASK_APP'] = 'app.py'
os.environ['FLASK_ENV'] = 'development'

def main():
    print("Starting Healthcare Scheduling Server...")
    print("=" * 50)

    try:
        # Test critical imports first
        print("Testing imports...")

        import flask
        print(f"  Flask {flask.__version__} - OK")

        import bcrypt
        print(f"  bcrypt {bcrypt.__version__} - OK")

        import flask_jwt_extended
        print("  flask_jwt_extended - OK")

        import flask_sqlalchemy
        print("  flask_sqlalchemy - OK")

        print("\nImports successful. Loading app...")

        # Import the pre-configured app instance (routes are registered on module-level app)
        from app import app

        print("App loaded successfully!")
        print("=" * 50)
        print(f"Server starting on http://localhost:5001")
        print("Press Ctrl+C to stop")
        print("=" * 50)

        # Run the app
        app.run(
            host='0.0.0.0',
            port=5001,
            debug=True,
            use_reloader=False  # Disable reloader to avoid issues
        )

    except ImportError as e:
        print(f"\nImport Error: {e}")
        print("\nTry reinstalling dependencies:")
        print("  pip install --no-cache-dir -r requirements.txt")
        sys.exit(1)

    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
