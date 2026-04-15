from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

# Initialize Limiter
# We don't verify the app here, it will be initialized in app.py
limiter = Limiter(key_func=get_remote_address)
