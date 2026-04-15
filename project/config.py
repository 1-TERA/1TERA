import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Basic configuration
    SECRET_KEY = os.environ.get('SECRET_KEY', 'fallback_secret_key')
    
    # MySQL Configuration 
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')  
    MYSQL_DB = os.environ.get('MYSQL_DB', '1tera_system')
    
    # File upload configuration
    UPLOAD_FOLDER = 'static/uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    
    # Mail Configuration
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME', 'default@example.com')
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD', '')
    ADMIN_EMAIL = os.environ.get('MAIL_USERNAME', 'default@example.com')
    MAIL_SUPPRESS_SEND = False
    
    # Deployment configuration
    HOST = os.environ.get('HOST', '0.0.0.0')
    PORT = int(os.environ.get('PORT', 5000))
    ENVIRONMENT = os.environ.get('ENVIRONMENT', 'production').lower()
    ENVIRONMENT = os.environ.get('ENVIRONMENT', 'production').lower()
    DEBUG = ENVIRONMENT == 'development'

    # Security Configuration
    SESSION_COOKIE_SECURE = ENVIRONMENT == 'production'
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    
    # Redis Configuration
    REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
    
    # Rate Limiting
    # Use memory for development, Redis for production
    if ENVIRONMENT == 'development':
        RATELIMIT_STORAGE_URI = 'memory://'
    else:
        RATELIMIT_STORAGE_URI = REDIS_URL
    RATELIMIT_STRATEGY = 'fixed-window'

    
    # OTP Configuration
    OTP_EXPIRATION_MINUTES = 5
