from core.logger import log
import os
import bcrypt
import smtplib
import socket
from app import app
# Import dependencies needed for initialization checks
from core.database import get_db_connection

if __name__ == '__main__':
    log.info("\n" + "="*60)

    log.info("🚀 1TERA SYSTEM STARTUP CONFIGURATION")

    log.info("="*60)

    
    log.info("📋 BASIC CONFIGURATION:")

    log.info(f"  SECRET_KEY: {'*' * len(app.config['SECRET_KEY'])} (hidden)")

    log.info(f"  DEBUG: {app.config['DEBUG']}")

    log.info(f"  ENVIRONMENT: {app.config['ENVIRONMENT']}")

    
    log.info("\n🗄️  MYSQL DATABASE CONFIGURATION:")

    log.info(f"  MYSQL_HOST: {app.config['MYSQL_HOST']}")

    log.info(f"  MYSQL_USER: {app.config['MYSQL_USER']}")

    log.info(f"  MYSQL_PASSWORD: {'*' * len(app.config['MYSQL_PASSWORD']) if app.config['MYSQL_PASSWORD'] else 'None'} (hidden)")

    log.info(f"  MYSQL_DB: {app.config['MYSQL_DB']}")

    
    log.info("\n📧 EMAIL CONFIGURATION:")

    log.info(f"  MAIL_SERVER: {app.config['MAIL_SERVER']}")

    log.info(f"  MAIL_PORT: {app.config['MAIL_PORT']}")

    log.info(f"  MAIL_USE_TLS: {app.config['MAIL_USE_TLS']}")

    log.info(f"  MAIL_USERNAME: {app.config['MAIL_USERNAME']}")

    log.info(f"  MAIL_PASSWORD: {'*' * len(app.config['MAIL_PASSWORD']) if app.config['MAIL_PASSWORD'] else 'None'} (hidden)")

    log.info(f"  ADMIN_EMAIL: {app.config['ADMIN_EMAIL']}")

    log.info(f"  MAIL_SUPPRESS_SEND: {app.config['MAIL_SUPPRESS_SEND']}")

    
    log.info("\n📁 FILE UPLOAD CONFIGURATION:")

    log.info(f"  UPLOAD_FOLDER: {app.config['UPLOAD_FOLDER']}")

    log.info(f"  MAX_CONTENT_LENGTH: {app.config['MAX_CONTENT_LENGTH']} bytes ({app.config['MAX_CONTENT_LENGTH']//(1024*1024)}MB)")

    log.info(f"  ALLOWED_EXTENSIONS: {app.config['ALLOWED_EXTENSIONS']}")

    
    log.info("\n🌐 DEPLOYMENT CONFIGURATION:")

    log.info(f"  HOST: {app.config['HOST']}")

    log.info(f"  PORT: {app.config['PORT']}")

    
    
    log.info("="*60)

    log.info("✅ System ready to start!")

    log.info("="*60 + "\n")

    
    # =========================================================================
    # INITIALIZATION CHECKS
    # =========================================================================
    log.info("\n" + "="*60)

    log.info("🔍 RUNNING INITIALIZATION CHECKS")

    log.info("="*60)

    
    init_success = True
    init_warnings = []
    
    # -------------------------------------------------------------------------
    # CHECK 1: Database Connection
    # -------------------------------------------------------------------------
    log.info("\n📊 Checking Database Connection...")

    try:
        conn = get_db_connection()
        if conn:
            # Test the connection with a simple query
            cur = conn.cursor(buffered=True)
            cur.execute("SELECT 1")
            cur.fetchone()
            cur.close()
            conn.close()
            log.info("   ✅ Database connection successful")

            log.info(f"      └─ Connected to: {app.config['MYSQL_HOST']}/{app.config['MYSQL_DB']}")

        else:
            log.error("   ❌ Database connection failed")

            log.info("      └─ Could not establish connection to MySQL")

            init_success = False
    except Exception as e:
        log.error(f"   ❌ Database connection error: {e}")

        init_success = False
    
    # -------------------------------------------------------------------------
    # CHECK 2: Database Schema Verification
    # -------------------------------------------------------------------------
    log.info("\n📋 Checking Database Schema...")

    required_tables = [
        'users', 'admin_users', 'admin_roles', 'emergency_reports',
        'hotlines', 'feedback', 'admin_alerts', 'trusted_devices',
        'user_notifications'
    ]
    
    try:
        conn = get_db_connection()
        if conn:
            cur = conn.cursor(buffered=True)
            cur.execute("SHOW TABLES")
            existing_tables = [table[0] for table in cur.fetchall()]
            
            missing_tables = []
            for table in required_tables:
                if table in existing_tables:
                    log.info(f"   ✅ Table '{table}' exists")

                else:
                    log.info(f"   ⚠️  Table '{table}' is missing")

                    missing_tables.append(table)
            
            cur.close()
            conn.close()
            
            if missing_tables:
                init_warnings.append(f"Missing tables: {', '.join(missing_tables)}")
                log.error(f"\n   ⚠️  Warning: {len(missing_tables)} table(s) missing")

                log.info("      └─ Run 'mysql -u root -p 1tera_system < schema.sql' to initialize")

        else:
            log.info("   ⚠️  Could not verify schema (database not connected)")

            init_warnings.append("Could not verify database schema")
    except Exception as e:
        log.error(f"   ⚠️  Schema check error: {e}")

        init_warnings.append(f"Schema check failed: {e}")
        if conn:
            try:
                conn.close()
            except:
                pass
    
    # -------------------------------------------------------------------------
    # CHECK 3: Admin Account Verification
    # -------------------------------------------------------------------------
    log.info("\n👤 Checking Admin Accounts...")

    try:
        conn = get_db_connection()
        if conn:
            cur = conn.cursor(dictionary=True, buffered=True)
            
            # Check if admin_users table exists first
            cur.execute("SHOW TABLES LIKE 'admin_users'")
            if cur.fetchone():
                # Count total admins
                cur.execute("SELECT COUNT(*) as count FROM admin_users")
                total_admins = cur.fetchone()['count']
                
                # Count active admins
                cur.execute("SELECT COUNT(*) as count FROM admin_users WHERE is_active = TRUE")
                active_admins = cur.fetchone()['count']
                
                # Check for super admin
                cur.execute("""
                    SELECT au.username, ar.role_name 
                    FROM admin_users au 
                    JOIN admin_roles ar ON au.role_id = ar.id 
                    WHERE ar.role_name = 'super_admin' AND au.is_active = TRUE
                """)
                super_admins = cur.fetchall()
                
                log.info(f"   ✅ Total admin accounts: {total_admins}")

                log.info(f"   ✅ Active admin accounts: {active_admins}")

                
                if super_admins:
                    log.info(f"   ✅ Super admin(s) found: {len(super_admins)}")

                    for admin in super_admins:
                        log.info(f"      └─ {admin['username']}")

                else:
                    log.info("   ⚠️  No active super admin found!")

                    
                    # Try to create default admin from environment variables
                    admin_username = os.environ.get('ADMIN_DEFAULT_USERNAME', 'superadmin')
                    admin_email = os.environ.get('ADMIN_DEFAULT_EMAIL', 'admin@1tera.gov.ph')
                    admin_password = os.environ.get('ADMIN_DEFAULT_PASSWORD', 'Admin@123')
                    admin_fullname = os.environ.get('ADMIN_DEFAULT_FULLNAME', 'System Administrator')
                    admin_phone = os.environ.get('ADMIN_DEFAULT_PHONE', '')
                    
                    log.info("   🔄 Attempting to create default super admin...")

                    try:
                        # Get super_admin role id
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

                        if role:
                            # Check if username or email already exists
                            cur.execute("SELECT id FROM admin_users WHERE username = %s OR email = %s", 
                                       (admin_username, admin_email))
                            existing = cur.fetchone()
                            
                            if not existing:
                                # Hash the password
                                hashed_password = bcrypt.hashpw(
                                    admin_password.encode('utf-8'), 
                                    bcrypt.gensalt()
                                ).decode('utf-8')
                                
                                # Insert default admin
                                cur.execute("""
                                    INSERT INTO admin_users 
                                    (username, email, password, role_id, full_name, phone_number, is_active)
                                    VALUES (%s, %s, %s, %s, %s, %s, TRUE)
                                """, (admin_username, admin_email, hashed_password, 
                                      role['id'], admin_fullname, admin_phone))
                                
                                conn.commit()
                                log.info(f"   ✅ Default super admin created successfully!")

                                log.info(f"      └─ Username: {admin_username}")

                                log.info(f"      └─ Email: {admin_email}")

                                log.info(f"      └─ Password: {'*' * len(admin_password)} (from ADMIN_DEFAULT_PASSWORD)")

                            else:
                                log.info(f"   ⚠️  Admin with username '{admin_username}' or email already exists")

                                init_warnings.append("Could not create default admin - already exists")
                        else:
                            log.info("   ⚠️  super_admin role not found and could not be re-seeded")

                            log.info("      └─ Run schema.sql to create roles")

                            init_warnings.append("super_admin role not found")
                    except Exception as e:
                        log.info(f"   ⚠️  Could not create default admin: {e}")

                        init_warnings.append(f"Failed to create default admin: {e}")
                
                if total_admins == 0:
                    # Re-check after potential creation
                    cur.execute("SELECT COUNT(*) as count FROM admin_users")
                    total_admins = cur.fetchone()['count']
                    if total_admins == 0:
                        log.error("   ⚠️  Warning: No admin accounts exist")

                        log.info("      └─ Configure ADMIN_DEFAULT_* in .env and restart")

                        init_warnings.append("No admin accounts exist")
            else:
                log.info("   ⚠️  admin_users table not found")

                init_warnings.append("admin_users table missing")
            
            cur.close()
            conn.close()
            
            # Run the robust check and create function
            from core.init_check import perform_initialization_checks
            with app.app_context():
                perform_initialization_checks()
                
        else:
            log.info("   ⚠️  Could not check admins (database not connected)")

    except Exception as e:
        log.error(f"   ⚠️  Admin check error: {e}")

        init_warnings.append(f"Admin check failed: {e}")
        if conn:
            try:
                conn.close()
            except:
                pass
    
    # -------------------------------------------------------------------------
    # CHECK 4: Email Service Verification
    # -------------------------------------------------------------------------
    log.info("\n📧 Checking Email Service...")

    email_configured = True
    
    # Check if email credentials are set
    mail_username = app.config.get('MAIL_USERNAME', '')
    mail_password = app.config.get('MAIL_PASSWORD', '')
    
    if not mail_username or mail_username == 'default@example.com':
        log.info("   ⚠️  MAIL_USERNAME not configured")

        email_configured = False
        init_warnings.append("Email username not configured")
    else:
        log.info(f"   ✅ MAIL_USERNAME: {mail_username}")

    
    if not mail_password:
        log.info("   ⚠️  MAIL_PASSWORD not configured")

        email_configured = False
        init_warnings.append("Email password not configured")
    else:
        log.info(f"   ✅ MAIL_PASSWORD: {'*' * 8} (configured)")

    
    # Test SMTP connection if credentials are configured
    if email_configured:
        log.info("   🔄 Testing SMTP connection...")

        try:
            import smtplib
            import socket
            
            # Set a timeout for the connection test
            socket.setdefaulttimeout(10)
            
            smtp_server = app.config.get('MAIL_SERVER', 'smtp.gmail.com')
            smtp_port = app.config.get('MAIL_PORT', 587)
            
            # Try to connect to SMTP server
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            
            # Try to authenticate
            try:
                server.login(mail_username, mail_password)
                log.info(f"   ✅ SMTP connection successful")

                log.info(f"      └─ Connected to: {smtp_server}:{smtp_port}")

                server.quit()
            except smtplib.SMTPAuthenticationError:
                log.error("   ⚠️  SMTP authentication failed")

                log.info("      └─ Check your email credentials")

                log.info("      └─ For Gmail, use an App Password (not regular password)")

                init_warnings.append("SMTP authentication failed")
                server.quit()
                
        except socket.timeout:
            log.info("   ⚠️  SMTP connection timeout")

            log.info("      └─ Could not reach mail server")

            init_warnings.append("SMTP connection timeout")
        except socket.gaierror:
            log.info("   ⚠️  SMTP server not reachable")

            log.info("      └─ Check your internet connection")

            init_warnings.append("SMTP server unreachable")
        except Exception as e:
            log.error(f"   ⚠️  SMTP test error: {e}")

            init_warnings.append(f"SMTP test failed: {e}")
        finally:
            socket.setdefaulttimeout(None)
    else:
        log.info("   ⚠️  Skipping SMTP test (credentials not configured)")

        log.info("      └─ OTP verification will not work without email")

    
    # -------------------------------------------------------------------------
    # CHECK 5: File Upload Directory
    # -------------------------------------------------------------------------
    log.info("\n📁 Checking File Upload Directory...")

    upload_folder = app.config.get('UPLOAD_FOLDER', 'static/uploads')
    try:
        if not os.path.exists(upload_folder):
            os.makedirs(upload_folder, exist_ok=True)
            log.info(f"   ✅ Created upload directory: {upload_folder}")

        else:
            log.info(f"   ✅ Upload directory exists: {upload_folder}")

        
        # Check if directory is writable
        test_file = os.path.join(upload_folder, '.write_test')
        try:
            with open(test_file, 'w') as f:
                f.write('test')
            os.remove(test_file)
            log.info("   ✅ Upload directory is writable")

        except Exception as e:
            log.info(f"   ⚠️  Upload directory not writable: {e}")

            init_warnings.append("Upload directory not writable")
    except Exception as e:
        log.error(f"   ⚠️  Upload directory error: {e}")

        init_warnings.append(f"Upload directory error: {e}")
    
    # =========================================================================
    # INITIALIZATION SUMMARY
    # =========================================================================
    log.info("\n" + "="*60)

    log.info("📊 INITIALIZATION SUMMARY")

    log.info("="*60)

    
    if init_success and not init_warnings:
        log.info("\n   ✅ All checks passed successfully!")

        log.info("   ✅ System is ready to accept requests")

    elif init_success and init_warnings:
        log.error(f"\n   ⚠️  System starting with {len(init_warnings)} warning(s):")

        for i, warning in enumerate(init_warnings, 1):
            log.error(f"      {i}. {warning}")

        log.info("\n   The system will start, but some features may not work properly.")

    else:
        log.error("\n   ❌ Critical initialization errors occurred!")

        log.info("   ❌ Please fix the issues above before proceeding.")

        if init_warnings:
            log.error(f"\n   Additional warnings ({len(init_warnings)}):")

            for i, warning in enumerate(init_warnings, 1):
                log.error(f"      {i}. {warning}")

    
    log.info("\n" + "="*60)

    log.info(f"🚀 Starting 1TERA on http://{app.config['HOST']}:{app.config['PORT']}")

    log.info("="*60 + "\n")

    
    app.run(host=app.config['HOST'], port=app.config['PORT'], debug=app.config['DEBUG'])
