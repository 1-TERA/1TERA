import mysql.connector
from mysql.connector import pooling
from contextlib import contextmanager
from config import Config
from core.logger import log


# Initialize connection pool
db_pool = None

def init_db_pool():
    global db_pool
    try:
        db_pool = mysql.connector.pooling.MySQLConnectionPool(
            pool_name="onetera_pool",
            pool_size=5,  # Adjust pool size as needed
            pool_reset_session=True,
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DB,
            autocommit=False,
            connection_timeout=30
        )
        log.info("Database connection pool created successfully")
    except mysql.connector.Error as e:
        log.error(f"Error creating database connection pool: {e}")
        db_pool = None

def get_db_connection():
    """Get database connection from the pool."""
    global db_pool
    if not db_pool:
        init_db_pool()
    
    if not db_pool:
        return None
        
    try:
        conn = db_pool.get_connection()
        return conn
    except mysql.connector.Error as e:
        log.error(f"Error getting connection from pool: {e}")
        return None

@contextmanager
def get_db_cursor(commit=False):
    """Context manager for database connections and cursors."""
    conn = get_db_connection()
    if conn is None:
        yield None
        return
    
    try:
        cursor = conn.cursor(dictionary=True, buffered=True)
        yield cursor
        if commit:
            conn.commit()
    except mysql.connector.Error as e:
        log.error(f"Database error: {e}")
        if commit:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()
