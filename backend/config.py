"""
Application Configuration for Healthcare Provider Scheduling System.

This module provides configuration classes for different environments:
- Development: SQLite for local development
- Production: Cloud SQL (PostgreSQL) for GCP deployment

Environment variables can override default settings for production deployment.

Cloud SQL Connection (GCP Cloud Run):
    Set these environment variables:
    - CLOUDSQL_CONNECTION_NAME: project:region:instance
    - DB_USER: database username
    - DB_PASS: database password
    - DB_NAME: database name
"""

import os
from datetime import timedelta
from pathlib import Path

# Base directory of the application
BASE_DIR = Path(__file__).parent.absolute()


def get_cloud_sql_uri():
    """
    Build the Cloud SQL connection URI for Google Cloud Run.

    Cloud Run connects to Cloud SQL via Unix socket at:
    /cloudsql/<CLOUDSQL_CONNECTION_NAME>

    Returns:
        str: PostgreSQL connection URI or None if not configured
    """
    connection_name = os.environ.get('CLOUDSQL_CONNECTION_NAME')

    if not connection_name:
        return None

    db_user = os.environ.get('DB_USER', 'postgres')
    db_pass = os.environ.get('DB_PASS', '')
    db_name = os.environ.get('DB_NAME', 'healthcare_scheduling')

    # PostgreSQL connection via Unix socket (standard for Cloud Run)
    # Format: postgresql+pg8000://user:password@/dbname?unix_sock=/cloudsql/connection_name/.s.PGSQL.5432
    socket_path = f'/cloudsql/{connection_name}/.s.PGSQL.5432'

    return f'postgresql+pg8000://{db_user}:{db_pass}@/{db_name}?unix_sock={socket_path}'


def get_database_uri():
    """
    Get the appropriate database URI based on environment.

    Priority:
    1. DATABASE_URL environment variable (explicit override)
    2. Cloud SQL connection (if CLOUDSQL_CONNECTION_NAME is set)
    3. SQLite local database (development fallback)

    Returns:
        str: Database connection URI
    """
    # Priority 1: Explicit DATABASE_URL
    if os.environ.get('DATABASE_URL'):
        return os.environ.get('DATABASE_URL')

    # Priority 2: Cloud SQL (GCP deployment)
    cloud_sql_uri = get_cloud_sql_uri()
    if cloud_sql_uri:
        return cloud_sql_uri

    # Priority 3: Local SQLite (development)
    return f'sqlite:///{BASE_DIR}/app.db'


class Config:
    """Base configuration with default settings."""

    # Flask Settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'dev-secret-key-change-in-production'

    # SQLAlchemy Settings
    SQLALCHEMY_DATABASE_URI = get_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,  # Enable connection health checks
        'pool_recycle': 300,    # Recycle connections every 5 minutes
    }

    # JWT Settings
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY') or 'jwt-secret-key-change-in-production'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=int(os.environ.get('JWT_ACCESS_TOKEN_HOURS', 1)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.environ.get('JWT_REFRESH_TOKEN_DAYS', 30)))
    JWT_TOKEN_LOCATION = ['headers']
    JWT_HEADER_NAME = 'Authorization'
    JWT_HEADER_TYPE = 'Bearer'

    # CORS Settings
    CORS_ORIGINS = os.environ.get('CORS_ORIGINS', 'http://localhost:3000,http://localhost:3001').split(',')

    # Email Settings (for password reset, notifications)
    MAIL_SERVER = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.environ.get('MAIL_PORT', 587))
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() == 'true'
    MAIL_USERNAME = os.environ.get('SENDER_EMAIL')
    MAIL_PASSWORD = os.environ.get('SENDER_PASSWORD')


class DevelopmentConfig(Config):
    """Development configuration with debug enabled."""

    DEBUG = True
    SQLALCHEMY_ECHO = True  # Log SQL queries for debugging

    # More permissive JWT settings for development
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)


class ProductionConfig(Config):
    """Production configuration for GCP deployment."""

    DEBUG = False
    SQLALCHEMY_ECHO = False

    # Production-optimized connection pool settings
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_pre_ping': True,
        'pool_recycle': 300,
        'pool_size': 5,
        'max_overflow': 10,
    }

    # Stricter security settings
    JWT_COOKIE_SECURE = True
    JWT_COOKIE_CSRF_PROTECT = True

    @classmethod
    def init_app(cls, app):
        """Production-specific initialization."""
        # Check for required secrets
        if os.environ.get('SECRET_KEY') == 'dev-secret-key-change-in-production':
            app.logger.warning('WARNING: Using default SECRET_KEY in production!')

        if os.environ.get('JWT_SECRET_KEY') == 'jwt-secret-key-change-in-production':
            app.logger.warning('WARNING: Using default JWT_SECRET_KEY in production!')

        # Log database connection type (without credentials)
        db_uri = cls.SQLALCHEMY_DATABASE_URI
        if 'cloudsql' in db_uri:
            app.logger.info('Database: Cloud SQL (PostgreSQL)')
        elif 'postgresql' in db_uri:
            app.logger.info('Database: PostgreSQL')
        elif 'sqlite' in db_uri:
            app.logger.warning('WARNING: Using SQLite in production!')
        else:
            app.logger.info(f'Database: {db_uri.split("://")[0]}')


class TestingConfig(Config):
    """Testing configuration with in-memory database."""

    TESTING = True
    SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(seconds=5)  # Short expiry for tests
    WTF_CSRF_ENABLED = False


# Configuration dictionary for easy access
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config():
    """Get configuration based on FLASK_ENV environment variable."""
    env = os.environ.get('FLASK_ENV', 'development')
    return config.get(env, config['default'])
