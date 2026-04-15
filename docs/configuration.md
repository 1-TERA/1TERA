# Configuration Guide

The project uses a centralized configuration system defined in `project/config.py`. This ensures consistency across the application and simplifies environment management.

## The `Config` Class

The `Config` class in `project/config.py` loads environment variables (via `python-dotenv`) and defines default values.

```python
class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'default_key')
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    # ...
```

## How to Use Configuration

### 1. In Flask Routes & Templates (`app.py`, blueprints)
The configuration is loaded into the Flask app instance. Access it via `app.config` or inside templates.

**In Code:**
```python
from flask import current_app

def some_function():
    secret = current_app.config['SECRET_KEY']
```

**In `app.py` initialization:**
```python
app.config.from_object(Config)
```

### 2. In Core Modules (`core/`)
Core modules (like `database.py` or `email.py`) should **not** depend on the Flask `app` instance if possible, to keep them decoupled and testable. Import the `Config` class directly.

**Example:**
```python
from config import Config

def get_connection():
    host = Config.MYSQL_HOST
```

## Adding New Configurations
1.  Add the key to `.env` (and `.env.template`):
    ```
    NEW_FEATURE_ENABLED=true
    ```
2.  Add the mapping to `project/config.py`:
    ```python
    class Config:
        # ...
        NEW_FEATURE_ENABLED = os.environ.get('NEW_FEATURE_ENABLED', 'false').lower() == 'true'
    ```
