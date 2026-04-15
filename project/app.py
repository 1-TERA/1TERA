from core.logger import log
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from flask_wtf.csrf import CSRFProtect
import mysql.connector
from admin import admin_bp
import pytz
import hashlib
import os
from datetime import datetime, timedelta
import json
import random
import secrets
from werkzeug.utils import secure_filename
import bcrypt

# Import core modules

from config import Config
from core.database import get_db_connection
from core.email import init_mail, send_otp_email, send_password_reset_email
from core.otp import OTPManager
from core.utils import calculate_age
from core import limiter
from core.init_check import perform_initialization_checks

app = Flask(__name__)
app.config.from_object(Config)
csrf = CSRFProtect(app)
limiter.init_app(app)

# Register admin blueprint
app.register_blueprint(admin_bp)

# Initialize mail
init_mail(app)

# Initialize System (DB, SMTP, Admin)
with app.app_context():
    perform_initialization_checks()



# Timezone configuration
MANILA_TZ = pytz.timezone('Asia/Manila')

# Database connection configuration
# Note: Connection pooling is now handled in project.core.database

def get_hotline_icon(category):
    icons = {
        'police': 'shield-alt',
        'fire': 'fire',
        'medical': 'truck-medical',
        'rescue': 'life-ring',
        'coast_guard': 'water',
        'disaster': 'house-damage'
    }
    return icons.get(category, 'phone')

# Register the template filter
app.jinja_env.filters['get_hotline_icon'] = get_hotline_icon



def generate_otp():
    """Generate a 6-digit OTP"""
    return str(random.randint(100000, 999999))



def get_device_fingerprint():
    """Generate a persistent device fingerprint based on user agent and IP"""
    user_agent = request.headers.get('User-Agent', '')[:200]  # Limit length
    ip = request.remote_addr
    
    # Create hash of user agent + IP for consistent fingerprinting
    fingerprint_data = f"{user_agent}|{ip}".encode()
    return hashlib.sha256(fingerprint_data).hexdigest()[:32]  

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def save_uploaded_file(file):
    """Save uploaded file and return filename"""
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        # timestamp 
        timestamp = datetime.now(MANILA_TZ).strftime("%Y%m%d_%H%M%S_")
        filename = timestamp + filename
        
        # upload 
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        return filename
    return None

# Routes
@app.route('/admin-access')
def admin_access():
    """Redirect to admin login"""
    return redirect(url_for('admin.admin_login'))

@app.route('/')
def index():
    # Check for admin session first
    if 'admin_id' in session:
        return redirect(url_for('admin.admin_dashboard'))

    # Check for user session
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Check if OTP verification is required for this device
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('index.html', recent_reports=[], alerts=[])
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Get user's recent reports
        cur.execute("""
            SELECT er.*, u.fname, u.lname 
            FROM emergency_reports er 
            LEFT JOIN users u ON er.user_id = u.id 
            WHERE er.user_id = %s
            ORDER BY er.created_at DESC 
            LIMIT 5
        """, (session['user_id'],))
        recent_reports = cur.fetchall()
        
        cur.close()
        conn.close()
        
        # Get recent alerts (only from last 24 hours)
        alerts = get_recent_alerts()
        
        return render_template('index.html', recent_reports=recent_reports, alerts=alerts)
        
    except Exception as e:
        log.error(f"Error fetching data for index: {e}")

        conn.close()
        return render_template('index.html', recent_reports=[], alerts=[])

def get_recent_alerts(limit=5):
    """Get recent alerts from admin_alerts table that are within 24 hours"""
    conn = get_db_connection()
    if not conn:
        return []
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        # Get alerts from the last 24 hours only
        cur.execute("""
            SELECT * FROM admin_alerts 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
            ORDER BY created_at DESC 
            LIMIT %s
        """, (limit,))
        alerts = cur.fetchall()
        cur.close()
        conn.close()
        return alerts
    except Exception as e:
        log.error(f"Error fetching alerts: {e}")

        conn.close()
        return []

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute")
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password'].encode('utf-8')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('login.html')
        
        try:
            cur = conn.cursor(dictionary=True, buffered=True)
            cur.execute("SELECT * FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
            
            if user and bcrypt.checkpw(password, user['password'].encode('utf-8')):
                # Check if this device is trusted
                device_fingerprint = get_device_fingerprint()
                cur.execute("""
                    SELECT * FROM trusted_devices 
                    WHERE user_id = %s AND device_fingerprint = %s
                """, (user['id'], device_fingerprint))
                trusted_device = cur.fetchone()
                
                if trusted_device:
                    # Device is trusted, log in directly
                    session['user_id'] = user['id']
                    session['user_email'] = user['email']
                    session['user_name'] = f"{user['fname']} {user['lname']}"
                    session['otp_verified'] = True
                    flash('Login successful!', 'success')
                    return redirect(url_for('index'))
                else:
                    # New device, require OTP verification
                    otp = generate_otp()
                    otp_expiry = datetime.now(MANILA_TZ) + timedelta(minutes=10)
                    
                    # Store OTP using OTPManager
                    OTPManager.store_otp(f"login_{user['id']}", otp)
                    
                    # Send OTP email
                    if send_otp_email(email, otp):
                        session['pending_user_id'] = user['id']
                        session['pending_email'] = email
                        session['pending_name'] = f"{user['fname']} {user['lname']}"
                        conn.commit()
                        cur.close()

                        return redirect(url_for('verify_otp'))
                    else:
                        flash('Error sending OTP. Please try again.', 'error')
            else:
                flash('Invalid email or password', 'error')
                
        except Exception as e:
            log.error(f"Login error: {e}")

            flash('Login error. Please try again.', 'error')
        finally:
            conn.close()
    
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def signup():
    if request.method == 'POST':
        try:
            fname = request.form['fname']
            lname = request.form['lname']
            phone_num = request.form['phone_num']
            birthday = request.form['birthday']
            email = request.form['email']
            password = request.form['password']
            confirmPassword = request.form['confirmPassword']
            
            # Validate passwords match
            if password != confirmPassword:
                flash('Passwords do not match!', 'error')
                return render_template('signup.html')
            
            # Simple validation for age (must be at least 13)
            try:
                birth_date = datetime.strptime(birthday, '%Y-%m-%d')
                age = calculate_age(birth_date)
                if age < 13:
                    flash('You must be at least 13 years old to sign up.', 'error')
                    return render_template('signup.html')
            except Exception:
                flash('Invalid birthday format.', 'error')
                return render_template('signup.html')
            
            # Enhanced password strength validation
            if len(password) < 8:
                flash('Password must be at least 8 characters long!', 'error')
                return render_template('signup.html')
            
            if not any(char.isupper() for char in password):
                flash('Password must contain at least one uppercase letter!', 'error')
                return render_template('signup.html')
            
            if not any(char.islower() for char in password):
                flash('Password must contain at least one lowercase letter!', 'error')
                return render_template('signup.html')
            
            if not any(char in '!@#$%^&*()_+-=[]{};:\'",.<>?/\\|' for char in password):
                flash('Password must contain at least one special character!', 'error')
                return render_template('signup.html')
            
            # Hash the password
            hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())
            
            conn = get_db_connection()
            if not conn:
                flash('Database connection error', 'error')
                return render_template('signup.html')
            
            cur = conn.cursor(buffered=True)
            
            # Check if email already exists
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            if cur.fetchone():
                flash('Email already registered!', 'error')
                cur.close()
                conn.close()
                return render_template('signup.html')
            
            # Generate OTP for new user verification
            otp = generate_otp()
            otp_expiry = datetime.now(MANILA_TZ) + timedelta(minutes=10)
            
            # Store user data in session for OTP verification
            session['pending_signup'] = {
                'fname': fname,
                'lname': lname,
                'phone_num': phone_num,
                'birthday': birthday,
                'email': email,
                'password': hashed_password.decode('utf-8'),
                'otp': otp,
                'otp_expiry': otp_expiry.isoformat()
            }
            
            # Send OTP email
            if send_otp_email(email, otp):
                conn.close()
                return redirect(url_for('verify_signup_otp'))
            else:
                flash('Error sending OTP. Please try again.', 'error')
                session.pop('pending_signup', None)
            
        except Exception as e:
            log.error(f"Signup error: {e}")

            flash('Error creating account. Please try again.', 'error')
    
    return render_template('signup.html')

@app.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    if 'pending_user_id' not in session:
        return redirect(url_for('login'))
    
    if request.method == 'POST':
        otp = request.form['otp']
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('otp.html', purpose='login')
        
        try:
            cur = conn.cursor(dictionary=True, buffered=True)
            # Verify OTP
            is_valid = OTPManager.verify_otp(f"login_{session['pending_user_id']}", otp)
            
            if is_valid:
                # OTP is valid
                device_fingerprint = get_device_fingerprint()
                
                # Add device to trusted devices
                cur.execute("""
                    INSERT INTO trusted_devices (user_id, device_fingerprint)
                    VALUES (%s, %s)
                """, (session['pending_user_id'], device_fingerprint))
                
                conn.commit()
                cur.close()
                # DO NOT double close conn here
                
                # Set session variables
                session['user_id'] = session['pending_user_id']
                session['user_email'] = session['pending_email']
                session['user_name'] = session['pending_name']
                session['otp_verified'] = True
                
                # Clean up session
                session.pop('pending_user_id', None)
                session.pop('pending_email', None)
                session.pop('pending_name', None)
                
                flash('OTP verified successfully!', 'success')
                return redirect(url_for('index'))
            else:
                flash('Invalid or expired OTP. Please try again.', 'error')
                
        except Exception as e:
            log.error(f"OTP verification error: {e}")

            flash('Error verifying OTP. Please try again.', 'error')
        finally:
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass
    
    return render_template('otp.html', purpose='login')

@app.route('/verify-signup-otp', methods=['GET', 'POST'])
def verify_signup_otp():
    if 'pending_signup' not in session:
        return redirect(url_for('signup'))
    
    if request.method == 'POST':
        otp = request.form['otp']
        pending_data = session['pending_signup']
        
        # Verify OTP using OTPManager
        is_valid = OTPManager.verify_otp(f"signup_{pending_data['email']}", otp)
        
        if is_valid:
            conn = get_db_connection()
            if not conn:
                flash('Database connection error', 'error')
                return render_template('otp.html', purpose='signup')
            
            try:
                cur = conn.cursor(buffered=True)
                
                # Insert new user
                # Using a variable to avoid indentation issues with multi-line strings
                insert_user_sql = """
                    INSERT INTO users (fname, lname, phone_num, birthday, email, password)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """
                cur.execute(insert_user_sql, (
                    pending_data['fname'], 
                    pending_data['lname'], 
                    pending_data['phone_num'], 
                    pending_data['birthday'], 
                    pending_data['email'], 
                    pending_data['password']
                ))
                
                # Get the new user ID
                user_id = cur.lastrowid
                
                # Add current device to trusted devices
                device_fingerprint = get_device_fingerprint()
                
                insert_device_sql = """
                    INSERT INTO trusted_devices (user_id, device_fingerprint)
                    VALUES (%s, %s)
                """
                cur.execute(insert_device_sql, (user_id, device_fingerprint))
                
                conn.commit()
                cur.close()
                conn.close()
                
                # Set session variables
                session['user_id'] = user_id
                session['user_email'] = pending_data['email']
                session['user_name'] = f"{pending_data['fname']} {pending_data['lname']}"
                session['otp_verified'] = True
                
                # Clean up session
                session.pop('pending_signup', None)
                
                flash('Account created successfully!', 'success')
                return redirect(url_for('index'))
                
            except Exception as e:
                log.error(f"Error creating user: {e}")

                flash('Error creating account. Please try again.', 'error')
                conn.close()
        else:
            flash('Invalid or expired OTP. Please try again.', 'error')
    
    return render_template('otp.html', purpose='signup')

@app.route('/resend-otp')
def resend_otp():
    if 'pending_user_id' in session:
        # Resend OTP for login
        conn = get_db_connection()
        if conn:
            try:
                cur = conn.cursor(dictionary=True, buffered=True)
                cur.execute("SELECT email FROM users WHERE id = %s", (session['pending_user_id'],))
                user = cur.fetchone()
                
                if user:
                    otp = generate_otp()
                    otp_expiry = datetime.now(MANILA_TZ) + timedelta(minutes=10)
                    
                    # Update OTP using OTPManager
                    OTPManager.store_otp(f"login_{session['pending_user_id']}", otp)
                    
                    if send_otp_email(user['email'], otp):
                        conn.commit()
                        flash('New OTP sent to your email!', 'success')
                    else:
                        flash('Error sending OTP. Please try again.', 'error')
            except Exception as e:
                log.error(f"Resend OTP error: {e}")

                flash('Error resending OTP. Please try again.', 'error')
            finally:
                conn.close()
                
    elif 'pending_signup' in session:
        # Resend OTP for signup
        pending_data = session['pending_signup']
        otp = generate_otp()
        otp_expiry = datetime.now(MANILA_TZ) + timedelta(minutes=10)
        
        OTPManager.store_otp(f"signup_{pending_data['email']}", otp)
        
        if send_otp_email(pending_data['email'], otp):
            flash('New OTP sent to your email!', 'success')
        else:
            flash('Error sending OTP. Please try again.', 'error')
    
    return redirect(request.referrer or url_for('login'))

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('login'))

@app.route('/emergency_report', methods=['GET', 'POST'])
def emergency_report():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    if request.method == 'POST':
        emergency_type = request.form.get('emergency_type', '')
        description = request.form.get('description', '')
        location = request.form.get('location', 'Unknown Location')
        latitude = request.form.get('latitude', 0)
        longitude = request.form.get('longitude', 0)
        accept_terms = request.form.get('accept_terms', False)
        
        if not emergency_type:
            flash('Please select an emergency type', 'error')
            return render_template('emergency_report.html')
        
        # Validate terms and conditions
        if not accept_terms:
            flash('You must accept the Terms and Conditions to submit an emergency report', 'error')
            return render_template('emergency_report.html')
        
        # Handle file upload
        image_filename = None
        if 'emergency_image' in request.files:
            file = request.files['emergency_image']
            if file and file.filename != '':
                image_filename = save_uploaded_file(file)
                if not image_filename:
                    flash('Invalid file type. Please upload PNG, JPG, or GIF images only.', 'error')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('emergency_report.html')
        
        try:
            cur = conn.cursor(buffered=True)
            cur.execute("""
                INSERT INTO emergency_reports (user_id, emergency_type, description, location, latitude, longitude, status, e_img, response_type, estimated_arrival)
                VALUES (%s, %s, %s, %s, %s, %s, 'pending', %s, '', '')
            """, (session['user_id'], emergency_type, description, location, latitude, longitude, image_filename))
            
            conn.commit()
            cur.close()
            conn.close()
            
            flash('Emergency report submitted successfully! Help is on the way.', 'success')
            return redirect(url_for('index'))
        
        except Exception as e:
            log.error(f"Emergency report error: {e}")

            conn.close()
            flash('Error submitting emergency report. Please try again.', 'error')
    
    return render_template('emergency_report.html')

@app.route('/heatmaps')
def heatmaps():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('heatmaps.html', heatmap_data=[])
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        # Show ALL reports from ALL users within Tigbauan area
        cur.execute("""
            SELECT 
                er.*, 
                u.fname, 
                u.lname,
                CASE 
                    WHEN er.user_id = %s THEN 'my_report'
                    ELSE 'other_report'
                END as report_ownership
            FROM emergency_reports er 
            LEFT JOIN users u ON er.user_id = u.id 
            WHERE latitude IS NOT NULL 
            AND longitude IS NOT NULL
            AND latitude BETWEEN 10.60 AND 10.80  -- Tigbauan area latitude range
            AND longitude BETWEEN 122.30 AND 122.50  -- Tigbauan area longitude range
            ORDER BY er.created_at DESC
        """, (session['user_id'],))
        reports = cur.fetchall()
        cur.close()
        conn.close()
        
        heatmap_data = []
        for report in reports:
            heatmap_data.append({
                'id': report['id'],
                'type': report.get('emergency_type', 'unknown'),
                'lat': float(report.get('latitude', 0)),
                'lng': float(report.get('longitude', 0)),
                'description': report.get('description', ''),
                'status': report.get('status', 'pending'),
                'location': report.get('location', 'Unknown location'),
                'user_name': f"{report.get('fname', '')} {report.get('lname', '')}".strip(),
                'image': report.get('e_img', None),
                'ownership': report.get('report_ownership', 'other_report'),
                'time': report.get('created_at', datetime.now(MANILA_TZ)).strftime('%Y-%m-%d %H:%M') if isinstance(report.get('created_at'), datetime) else 'Unknown'
            })
        
        return render_template('heatmaps.html', heatmap_data=json.dumps(heatmap_data))
    
    except Exception as e:
        log.error(f"Heatmaps error: {e}")

        conn.close()
        return render_template('heatmaps.html', heatmap_data=[])
    
@app.route('/hotlines')
def hotlines():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('hotlines.html', hotlines=[])
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        cur.execute("SELECT * FROM hotlines WHERE is_active = 1 ORDER BY category")
        hotlines_data = cur.fetchall()
        cur.close()
        conn.close()
        
        return render_template('hotlines.html', hotlines=hotlines_data)
    
    except Exception as e:
        log.error(f"Hotlines error: {e}")

        conn.close()
        return render_template('hotlines.html', hotlines=[])

@app.route('/feedback', methods=['GET', 'POST'])
def feedback():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    if request.method == 'POST':
        rating = request.form.get('rating', 0)
        feedback_type = request.form.get('feedback_type', '')
        message = request.form.get('message', '')
        
        if not rating or not feedback_type or not message:
            flash('Please fill all required fields', 'error')
            return render_template('feedback.html')
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('feedback.html')
        
        try:
            cur = conn.cursor(buffered=True)
            cur.execute("""
                INSERT INTO feedback (user_id, rating, feedback_type, message)
                VALUES (%s, %s, %s, %s)
            """, (session['user_id'], rating, feedback_type, message))
            
            conn.commit()
            cur.close()
            conn.close()
            
            flash('Thank you for your feedback!', 'success')
            return redirect(url_for('index'))
        
        except Exception as e:
            log.error(f"Feedback error: {e}")

            conn.close()
            flash('Error submitting feedback. Please try again.', 'error')
    
    return render_template('feedback.html')

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('index'))
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Get user info
        cur.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
        user = cur.fetchone()
        
        if not user:
            flash('User not found', 'error')
            cur.close()
            conn.close()
            return redirect(url_for('logout'))
            
        # Dynamically calculate age
        user['age'] = calculate_age(user.get('birthday'))
        
        # Get report stats - ONLY FOR CURRENT USER
        cur.execute("SELECT COUNT(*) as count FROM emergency_reports WHERE user_id = %s", (session['user_id'],))
        total_reports = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM emergency_reports WHERE user_id = %s AND status = 'resolved'", (session['user_id'],))
        resolved_reports = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM emergency_reports WHERE user_id = %s AND status = 'pending'", (session['user_id'],))
        pending_reports = cur.fetchone()['count']
        
        cur.close()
        conn.close()
        
        return render_template('profile.html', 
                             user=user,
                             total_reports=total_reports,
                             resolved_reports=resolved_reports,
                             pending_reports=pending_reports)
    
    except Exception as e:
        log.error(f"Profile error: {e}")

        conn.close()
        flash('Error loading profile.', 'error')
        return redirect(url_for('index'))

@app.route('/edit_profile', methods=['GET', 'POST'])
def edit_profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
        
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('profile'))
        
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        if request.method == 'POST':
            fname = request.form['fname']
            lname = request.form['lname']
            phone_num = request.form['phone_num']
            birthday = request.form['birthday']
            
            # Update user info
            cur.execute("""
                UPDATE users 
                SET fname = %s, lname = %s, phone_num = %s, birthday = %s 
                WHERE id = %s
            """, (fname, lname, phone_num, birthday, session['user_id']))
            
            conn.commit()
            flash('Profile updated successfully!', 'success')
            return redirect(url_for('profile'))
            
        # GET request - fetch user data
        cur.execute("SELECT * FROM users WHERE id = %s", (session['user_id'],))
        user = cur.fetchone()
        
        cur.close()
        conn.close()
        
        return render_template('edit_profile.html', user=user)
        
    except Exception as e:
        log.error(f"Edit profile error: {e}")

        if conn:
            conn.close()
        flash('Error updating profile.', 'error')
        return redirect(url_for('profile'))

@app.route('/view_status')
def view_status():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('index'))
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        # Only show reports from the current user with all fields including estimated_arrival
        cur.execute("""
            SELECT er.*
            FROM emergency_reports er 
            WHERE user_id = %s 
            ORDER BY created_at DESC
        """, (session['user_id'],))
        reports = cur.fetchall()
        cur.close()
        conn.close()
        
        return render_template('view_status.html', reports=reports)
    
    except Exception as e:
        log.error(f"View status error: {e}")

        conn.close()
        flash('Error loading report history.', 'error')
        return redirect(url_for('index'))
    

# notitfications
@app.route('/get_user_notifications')
def get_user_notifications():
    """Get notifications for the current user including admin alerts"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection error'})
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Get unread notifications (both report updates and admin alerts)
        cur.execute("""
            (SELECT 
                un.id,
                un.user_id,
                un.report_id,
                un.notification_type,
                un.title,
                un.message,
                un.is_read,

                un.created_at,
                er.emergency_type,
                er.status as report_status,
                'user_notification' as source
            FROM user_notifications un
            LEFT JOIN emergency_reports er ON un.report_id = er.id
            WHERE un.user_id = %s)
            
            UNION ALL
            
            (SELECT 
                aa.id + 1000000 as id,  -- Add offset to avoid ID conflicts
                %s as user_id,
                NULL as report_id,
                aa.alert_type as notification_type,
                CASE 
                    WHEN aa.alert_type = 'danger' THEN '🚨 EMERGENCY ALERT'
                    WHEN aa.alert_type = 'warning' THEN '⚠️ IMPORTANT NOTICE' 
                    ELSE 'ℹ️ ADMIN ALERT'
                END as title,
                aa.message,
                IF(ua.id IS NULL, FALSE, TRUE) as is_read,

                aa.created_at,
                NULL as emergency_type,
                NULL as report_status,
                'admin_alert' as source
            FROM admin_alerts aa
            LEFT JOIN user_alert_views ua ON aa.id = ua.alert_id AND ua.user_id = %s
            WHERE aa.created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
            ORDER BY aa.created_at DESC)
            
            ORDER BY created_at DESC
            LIMIT 50
        """, (session['user_id'], session['user_id'], session['user_id']))
        
        notifications = cur.fetchall()
        
        # Format notifications
        formatted_notifications = []
        for notification in notifications:
            # Determine icon based on notification type
            icon = get_notification_icon(notification['notification_type'])
            
            formatted_notifications.append({
                'id': notification['id'],
                'title': notification['title'],
                'message': notification['message'],
                'type': notification['notification_type'],
                'icon': icon,
                'report_id': notification['report_id'],
                'emergency_type': notification['emergency_type'],
                'created_at': notification['created_at'].strftime('%Y-%m-%d %H:%M:%S'),
                'is_read': notification['is_read'],
                'source': notification['source']
            })
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'notifications': formatted_notifications
        })
        
    except Exception as e:
        log.error(f"Get user notifications error: {e}")

        conn.close()
        return jsonify({'success': False, 'message': 'Error fetching notifications'})

# helper function notification icons
def get_notification_icon(notification_type):
    icons = {
        'pending': 'clock',
        'in_progress': 'spinner',
        'resolved': 'check-circle',
        'dispatched': 'paper-plane',
        'alert_info': 'info-circle',
        'alert_warning': 'exclamation-triangle',
        'alert_danger': 'exclamation-circle',
        'info': 'info-circle',
        'warning': 'exclamation-triangle',
        'danger': 'exclamation-circle'
    }
    return icons.get(notification_type, 'bell')


@app.route('/mark_notification_read/<int:notification_id>')
def mark_notification_read(notification_id):
    """Mark a notification as read (handles both user notifications and admin alerts)"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection error'})
    
    try:
        cur = conn.cursor(buffered=True)
        
        # Check if it's an admin alert (ID > 1000000)
        if notification_id > 1000000:
            alert_id = notification_id - 1000000
            # Mark admin alert as read by inserting into user_alert_views
            cur.execute("""
                INSERT IGNORE INTO user_alert_views (user_id, alert_id, viewed_at)
                VALUES (%s, %s, %s)
            """, (session['user_id'], alert_id, datetime.now(MANILA_TZ)))
        else:
            # Mark user notification as read
            cur.execute("""
                UPDATE user_notifications 
                SET is_read = TRUE 
                WHERE id = %s AND user_id = %s
            """, (notification_id, session['user_id']))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Notification marked as read'})
        
    except Exception as e:
        log.error(f"Mark notification read error: {e}")

        conn.close()
        return jsonify({'success': False, 'message': 'Error updating notification'})

# mark notif
@app.route('/mark_all_notifications_read', methods=['POST'])
def mark_all_notifications_read():
    """Mark all notifications as read for the current user"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection error'})
    
    try:
        cur = conn.cursor(buffered=True)
        
        # Mark all user notifications as read
        cur.execute("""
            UPDATE user_notifications 
            SET is_read = TRUE 
            WHERE user_id = %s AND is_read = FALSE
        """, (session['user_id'],))
        
        # Mark all admin alerts as read
        cur.execute("""
            INSERT IGNORE INTO user_alert_views (user_id, alert_id, viewed_at)
            SELECT %s, aa.id, %s
            FROM admin_alerts aa
            WHERE aa.created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
            AND aa.id NOT IN (
                SELECT alert_id FROM user_alert_views WHERE user_id = %s
            )
        """, (session['user_id'], datetime.now(MANILA_TZ), session['user_id']))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'All notifications marked as read'})
        
    except Exception as e:
        import traceback
        log.error(f"Mark all notifications read error: {e}\n{traceback.format_exc()}")

        conn.close()
        return jsonify({'success': False, 'message': 'Error updating notifications'})

# unread
@app.route('/get_unread_notification_count')
def get_unread_notification_count():
    """Get count of unread notifications for the current user (including admin alerts)"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'count': 0})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'count': 0})
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Count unread user notifications
        cur.execute("""
            SELECT COUNT(*) as count 
            FROM user_notifications 
            WHERE user_id = %s AND is_read = FALSE
        """, (session['user_id'],))
        user_notifications_count = cur.fetchone()['count']
        
        # Count unread admin alerts (from last 24 hours)
        cur.execute("""
            SELECT COUNT(*) as count
            FROM admin_alerts aa
            WHERE aa.created_at >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
            AND aa.id NOT IN (
                SELECT alert_id FROM user_alert_views WHERE user_id = %s
            )
        """, (session['user_id'],))
        admin_alerts_count = cur.fetchone()['count']
        
        total_count = user_notifications_count + admin_alerts_count
        
        cur.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'count': total_count,
            'user_notifications': user_notifications_count,
            'admin_alerts': admin_alerts_count
        })
        
    except Exception as e:
        log.error(f"Get unread notification count error: {e}")

        conn.close()
        return jsonify({'success': False, 'count': 0})
    
@app.route('/report_details/<int:report_id>')
def report_details(report_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('otp_verified') != True:
        return redirect(url_for('verify_otp'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('view_status'))
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        
        # Get detailed report information
        cur.execute("""
            SELECT 
                er.*,
                u.fname,
                u.lname,
                u.phone_num,
                u.email,
                COALESCE(er.admin_notes, 'No updates yet') as admin_notes,
                er.dispatched_at,
                er.resolved_at,
                er.updated_at
            FROM emergency_reports er 
            LEFT JOIN users u ON er.user_id = u.id 
            WHERE er.id = %s AND er.user_id = %s
        """, (report_id, session['user_id']))
        
        report = cur.fetchone()
        
        if not report:
            flash('Report not found or access denied', 'error')
            cur.close()
            conn.close()
            return redirect(url_for('view_status'))
        
        # Calculate time differences
        report_data = dict(report)
        
        # Format timestamps
        if report.get('created_at'):
            report_data['created_at_formatted'] = report['created_at'].strftime('%B %d, %Y at %I:%M %p')
        else:
            report_data['created_at_formatted'] = 'Unknown'
            
        if report.get('dispatched_at'):
            report_data['response_time_formatted'] = report['dispatched_at'].strftime('%B %d, %Y at %I:%M %p')
            # Calculate response time (using dispatch time as proxy)
            if report.get('created_at'):
                response_delay = (report['dispatched_at'] - report['created_at']).total_seconds() / 60
                report_data['response_delay_minutes'] = round(response_delay, 1)
        else:
            report_data['response_time_formatted'] = 'Not dispatched yet'
            report_data['response_delay_minutes'] = None
            
        if report['updated_at']:
            report_data['updated_at_formatted'] = report['updated_at'].strftime('%B %d, %Y at %I:%M %p')
        else:
            report_data['updated_at_formatted'] = 'Never updated'
        
        cur.close()
        conn.close()
        
        return render_template('report_details.html', report=report_data)
    
    except Exception as e:
        log.error(f"Report details error: {e}")

        conn.close()
        flash('Error loading report details.', 'error')
        return redirect(url_for('view_status'))
    
@app.route('/delete_notification/<int:notification_id>', methods=['POST'])
def delete_notification(notification_id):
    """Permanently delete a notification from the database"""
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not logged in'})
    
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database connection error'})
    
    try:
        cur = conn.cursor(buffered=True)
        
        # Check if it's a regular notification or admin alert
        if notification_id > 1000000:
            # It's an admin alert - mark it as read in user_alert_views
            alert_id = notification_id - 1000000
            cur.execute("""
                INSERT IGNORE INTO user_alert_views (user_id, alert_id, viewed_at)
                VALUES (%s, %s, %s)
            """, (session['user_id'], alert_id, datetime.now(MANILA_TZ)))
        else:
            # It's a regular user notification - delete it permanently
            cur.execute("""
                DELETE FROM user_notifications 
                WHERE id = %s AND user_id = %s
            """, (notification_id, session['user_id']))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({'success': True, 'message': 'Notification deleted successfully'})
        
    except Exception as e:
        log.error(f"Delete notification error: {e}")

        conn.close()
        return jsonify({'success': False, 'message': 'Error deleting notification'})

# Forgot Password Routes
@app.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form['email']
        
        conn = get_db_connection()
        if not conn:
            flash('Database connection error', 'error')
            return render_template('forgot_password.html', step='email')
        
        try:
            cur = conn.cursor(dictionary=True, buffered=True)
            cur.execute("SELECT id, fname, lname FROM users WHERE email = %s", (email,))
            user = cur.fetchone()
            
            if user:
                # Generate OTP for password reset
                otp = generate_otp()
                otp_expiry = datetime.now(MANILA_TZ) + timedelta(minutes=10)
                
                # Store OTP using OTPManager
                OTPManager.store_otp(f"reset_{email}", otp)
                
                # Store OTP in session for verification context
                session['reset_email'] = email
                session['reset_user_id'] = user['id']
                
                # Send OTP email
                if send_password_reset_email(email, otp, f"{user['fname']} {user['lname']}"):
                    flash('OTP sent to your email!', 'success')
                    cur.close()

                    return render_template('forgot_password.html', step='verify_otp', email=email)
                else:
                    flash('Error sending OTP. Please try again.', 'error')
            else:
                flash('No account found with this email address.', 'error')
                
        except Exception as e:
            log.error(f"Forgot password error: {e}")

            flash('Error processing request. Please try again.', 'error')
        finally:
            conn.close()
    
    return render_template('forgot_password.html', step='email')

@app.route('/verify-forgot-password-otp', methods=['POST'])
def verify_forgot_password_otp():
    email = request.form['email']
    otp = request.form['otp']
    
    # Verify OTP from session
    # Verify OTP using OTPManager
    is_valid = OTPManager.verify_otp(f"reset_{email}", otp)
    
    if (session.get('reset_email') == email and is_valid):
        
        # OTP is valid, proceed to password reset
        session['reset_verified'] = True
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    else:
        flash('Invalid or expired OTP. Please try again.', 'error')
    
    return render_template('forgot_password.html', step='verify_otp', email=email)

@app.route('/reset-password', methods=['POST'])
def reset_password():
    email = request.form['email']
    otp = request.form['otp']
    new_password = request.form['new_password']
    confirm_password = request.form['confirm_password']
    
    # Verify session is still valid
    if not (session.get('reset_verified') and session.get('reset_email') == email):
        flash('Session expired. Please start the password reset process again.', 'error')
        return redirect(url_for('forgot_password'))
    
    # Validate passwords match
    if new_password != confirm_password:
        flash('Passwords do not match!', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    # Enhanced password strength validation
    if len(new_password) < 8:
        flash('Password must be at least 8 characters long!', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    if not any(char.isupper() for char in new_password):
        flash('Password must contain at least one uppercase letter!', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    if not any(char.islower() for char in new_password):
        flash('Password must contain at least one lowercase letter!', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    if not any(char in '!@#$%^&*()_+-=[]{};:\'",.<>?/\\|' for char in new_password):
        flash('Password must contain at least one special character!', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)
    
    try:
        cur = conn.cursor(buffered=True)
        
        # Hash the new password
        hashed_password = bcrypt.hashpw(new_password.encode('utf-8'), bcrypt.gensalt())
        
        # Update user's password in the existing users table
        cur.execute("UPDATE users SET password = %s WHERE email = %s", 
                   (hashed_password.decode('utf-8'), email))
        
        conn.commit()
        cur.close()
        conn.close()
        
        # Clear session variables
        session.pop('reset_email', None)
        session.pop('reset_user_id', None)
        session.pop('reset_verified', None)
        
        flash('Password reset successfully! You can now login with your new password.', 'success')
        return redirect(url_for('login'))
        
    except Exception as e:
        log.error(f"Reset password error: {e}")

        flash('Error resetting password. Please try again.', 'error')
        conn.close()
    
    return render_template('forgot_password.html', step='reset_password', email=email, otp=otp)

@app.route('/resend-forgot-password-otp')
def resend_forgot_password_otp():
    email = request.args.get('email')
    
    if not email or session.get('reset_email') != email:
        flash('Invalid request. Please start the password reset process again.', 'error')
        return redirect(url_for('forgot_password'))
    
    conn = get_db_connection()
    if not conn:
        flash('Database connection error', 'error')
        return redirect(url_for('forgot_password'))
    
    try:
        cur = conn.cursor(dictionary=True, buffered=True)
        cur.execute("SELECT id, fname, lname FROM users WHERE email = %s", (email,))
        user = cur.fetchone()
        
        if user:
            # Generate and store new OTP
            otp = generate_otp()
            OTPManager.store_otp(f"reset_{email}", otp)
            
            if send_password_reset_email(email, otp, f"{user['fname']} {user['lname']}"):
                flash('New OTP sent to your email!', 'success')
            else:
                flash('Error sending OTP. Please try again.', 'error')
        else:
            flash('No account found with this email address.', 'error')
            
    except Exception as e:
        log.error(f"Resend forgot password OTP error: {e}")

        flash('Error resending OTP. Please try again.', 'error')
    finally:
        conn.close()
    
    return render_template('forgot_password.html', step='verify_otp', email=email)


    
#error handlers 
@app.errorhandler(404)
def not_found_error(error):
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Page Not Found - 1TERA</title>
        <style>
            body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
            h1 { color: #2563eb; }
            a { color: #2563eb; text-decoration: none; }
        </style>
    </head>
    <body>
        <h1>404 - Page Not Found</h1>
        <p>The page you're looking for doesn't exist.</p>
        <a href="/">Go back to Home</a>
    </body>
    </html>
    """, 404

@app.errorhandler(500)
def internal_error(error):
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Server Error - 1TERA</title>
        <style>
            body { font-family: Arial, sans-serif; text-align: center; padding: 50px; }
            h1 { color: #ef4444; }
            a { color: #2563eb; text-decoration: none; }
        </style>
    </head>
    <body>
        <h1>500 - Server Error</h1>
        <p>Something went wrong on our server.</p>
        <a href="/">Go back to Home</a>
    </body>
    </html>
    """, 500

# Production Entry Point: Use 'gunicorn project.app:app'