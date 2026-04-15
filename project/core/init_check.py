import os
import bcrypt
import time
import socket
import smtplib
from datetime import datetime
import pytz
from core.database import get_db_connection
from flask import current_app
from core.logger import log

def wait_for_service(service_name, check_func, max_retries=5, timeout=20):
    """
    Wait for a service to become available with retries.
    """
    log.info(f"Waiting for {service_name}...")
    
    for attempt in range(1, max_retries + 1):
        try:
            if check_func():
                log.info(f"✅ {service_name} is available!")
                return True
        except Exception as e:
            log.warning(f"   Attempt {attempt}/{max_retries} failed: {e}")
        
        if attempt < max_retries:
            log.info(f"   Retrying in {timeout} seconds...")
            time.sleep(timeout)
            
    log.error(f"❌ {service_name} unavailable after {max_retries} attempts.")
    return False

def check_db_connection_retry():
    """Check database connection."""
    conn = get_db_connection()
    if conn:
        try:
            cur = conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchone()
            cur.close()
            conn.close()
            return True
        except Exception:
            conn.close()
            raise
    raise Exception("Could not establish connection to MySQL")

def check_smtp_connection_retry():
    """Check SMTP connection."""
    mail_username = os.environ.get('MAIL_USERNAME')
    mail_password = os.environ.get('MAIL_PASSWORD')
    smtp_server = os.environ.get('MAIL_SERVER', 'smtp.gmail.com')
    smtp_port = int(os.environ.get('MAIL_PORT', 587))

    if not mail_username or not mail_password:
        log.warning("Email credentials not configured, skipping SMTP check.")
        return True # Skip if not configured

    # Set socket timeout for the connection attempt
    socket.setdefaulttimeout(10) 
    
    try:
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(mail_username, mail_password)
        server.quit()
        return True
    except Exception as e:
        raise e
    finally:
         socket.setdefaulttimeout(None)

def perform_initialization_checks():
    """
    Main initialization function:
    1. Check Database (with retries)
    2. Check SMTP (with retries)
    3. Check/Create Admin
    """
    log.info("Starting Initialization Checks...")
    
    # 1. Database Check
    if not wait_for_service("MySQL Database", check_db_connection_retry, max_retries=5, timeout=20):
        log.critical("Critical: Database check failed. System may not function correctly.")
        # We might want to exit here, but for now we'll proceed or return
        return

    # 2. SMTP Check
    # This is non-critical for startup but good to know
    wait_for_service("SMTP Server", check_smtp_connection_retry, max_retries=5, timeout=20)
    
    # 3. Admin Check
    _perform_admin_check()


def _perform_admin_check():
    """
    Internal function to check/create admin account.
    """
    log.info("Checking for existing admin accounts...")
    
    conn = get_db_connection()
    if not conn:
        log.error("Error: Could not connect to database to check admin accounts.")
        return

    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Check if any admin exists
        cur.execute("SELECT COUNT(*) as count FROM admin_users")
        result = cur.fetchone()
        
        if result and result['count'] > 0:
            log.info(f"Admin check passed. Found {result['count']} admin account(s).")
            return

        log.info("No admin accounts found. Creating default super admin...")
        
        # Get credentials from env or use defaults
        username = os.environ.get('ADMIN_DEFAULT_USERNAME', 'superadmin')
        email = os.environ.get('ADMIN_DEFAULT_EMAIL', 'admin@1tera.gov.ph')
        password = os.environ.get('ADMIN_DEFAULT_PASSWORD', 'Admin@123')
        full_name = os.environ.get('ADMIN_DEFAULT_FULLNAME', 'System Administrator')
        phone = os.environ.get('ADMIN_DEFAULT_PHONE', '')
        
        # Hash password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
        
        # Get super_admin role ID (usually 1 based on schema.sql)
        cur.execute("SELECT id FROM admin_roles WHERE role_name = 'super_admin'")
        role = cur.fetchone()
        
        if not role:
            log.info("   🔄 'super_admin' role missing. Attempting to re-seed admin roles...")
            # Re-seed the default roles
            cur.execute("""
                INSERT IGNORE INTO `admin_roles` (`id`, `role_name`, `description`) VALUES
                    (1, 'super_admin', 'Complete system access with full administrative privileges'),
                    (2, 'radio_operator', 'Emergency response coordination and dispatch management'),
                    (3, 'mdrrmo', 'Municipal Disaster Risk Reduction and Management Office'),
                    (4, 'mayor', 'View-only access for monitoring emergency situations'),
                    (5, 'engineer', 'Technical support and system maintenance access'),
                    (6, 'brgy_admin', 'Barangay-level administration access'),
                    (7, 'mswdo', 'Social welfare and development office access')
            """)
            conn.commit()
            
            # Check again
            cur.execute("SELECT id FROM admin_roles WHERE role_name = 'super_admin'")
            role = cur.fetchone()

        if not role:
            log.error("Error: 'super_admin' role not found and could not be re-seeded.")
            return
            
        role_id = role['id']
        
        # Insert new admin
        insert_sql = """
            INSERT INTO admin_users 
            (username, email, password, full_name, phone_number, role_id, is_active, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, TRUE, %s)
        """
        
        manila_tz = pytz.timezone('Asia/Manila')
        current_time = datetime.now(manila_tz)
        
        cur.execute(insert_sql, (
            username, 
            email, 
            hashed_password.decode('utf-8'), 
            full_name, 
            phone, 
            role_id,
            current_time
        ))
        
        conn.commit()
        log.info(f"Successfully created default admin account: {username} ({email})")
        
    except Exception as e:
        log.error(f"Error checking/creating admin account: {e}")
        if conn:
            conn.rollback()
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
