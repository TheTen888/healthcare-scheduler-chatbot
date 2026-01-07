#!/usr/bin/env python3
"""
Diagnostic script to identify bus error causes.
Run: python diagnose.py
"""

import sys
import platform

print("=" * 60)
print("SYSTEM DIAGNOSTICS")
print("=" * 60)

print(f"\nPython: {sys.version}")
print(f"Platform: {platform.platform()}")
print(f"Machine: {platform.machine()}")
print(f"Executable: {sys.executable}")

print("\n" + "-" * 60)
print("TESTING IMPORTS (one by one)")
print("-" * 60)

modules = [
    ("flask", "Flask"),
    ("flask_cors", "Flask-CORS"),
    ("flask_sqlalchemy", "Flask-SQLAlchemy"),
    ("flask_migrate", "Flask-Migrate"),
    ("flask_jwt_extended", "Flask-JWT-Extended"),
    ("bcrypt", "bcrypt"),
    ("flask_bcrypt", "Flask-Bcrypt"),
    ("pandas", "pandas"),
    ("ortools", "OR-Tools"),
    ("icalendar", "icalendar"),
    ("dotenv", "python-dotenv"),
]

failed = []

for module_name, display_name in modules:
    try:
        module = __import__(module_name)
        version = getattr(module, '__version__', 'unknown')
        print(f"  [OK] {display_name} ({version})")
    except ImportError as e:
        print(f"  [FAIL] {display_name}: {e}")
        failed.append(display_name)
    except Exception as e:
        print(f"  [ERROR] {display_name}: {e}")
        failed.append(display_name)

print("\n" + "-" * 60)
print("TESTING BCRYPT OPERATIONS")
print("-" * 60)

try:
    import bcrypt
    password = b"test_password"
    salt = bcrypt.gensalt()
    print(f"  Salt generation: OK")
    hashed = bcrypt.hashpw(password, salt)
    print(f"  Password hashing: OK")
    check = bcrypt.checkpw(password, hashed)
    print(f"  Password verification: {'OK' if check else 'FAILED'}")
except Exception as e:
    print(f"  [ERROR] bcrypt operations failed: {e}")
    failed.append("bcrypt operations")

print("\n" + "-" * 60)
print("TESTING APP CREATION")
print("-" * 60)

try:
    import os
    os.environ['FLASK_APP'] = 'app.py'
    os.environ['FLASK_ENV'] = 'development'

    from config import get_config
    print("  Config loaded: OK")

    from models.db_models import db, bcrypt as flask_bcrypt, User
    print("  Models imported: OK")

    from flask import Flask
    app = Flask(__name__)
    app.config.from_object(get_config())
    print("  Flask app created: OK")

    db.init_app(app)
    print("  Database initialized: OK")

    flask_bcrypt.init_app(app)
    print("  Bcrypt initialized: OK")

    print("\n  [SUCCESS] App can be created!")

except Exception as e:
    print(f"\n  [ERROR] App creation failed: {e}")
    import traceback
    traceback.print_exc()

print("\n" + "=" * 60)
print("SUMMARY")
print("=" * 60)

if failed:
    print(f"\nFailed components: {', '.join(failed)}")
    print("\nTry these fixes:")
    print("  1. Create fresh virtual environment:")
    print("     python -m venv venv")
    print("     source venv/bin/activate")
    print("     pip install -r requirements.txt")
    print("")
    print("  2. Reinstall problematic packages:")
    print("     pip uninstall bcrypt flask-bcrypt -y")
    print("     pip install --no-cache-dir bcrypt flask-bcrypt")
else:
    print("\nAll components working! Try running:")
    print("  python run_server.py")
