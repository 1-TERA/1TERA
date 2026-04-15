from flask_mail import Mail, Message
from config import Config
from core.logger import log

mail = Mail()

def init_mail(app):
    """Initialize mail with app configuration"""
    mail.init_app(app)

def send_otp_email(email, otp):
    """Send OTP to user's email"""
    try:
        msg = Message(
            subject='1TERA - OTP Verification',
            sender=Config.MAIL_USERNAME,
            recipients=[email]
        )
        msg.body = f'''
        Your OTP for 1TERA verification is: {otp}
        
        This OTP will expire in 10 minutes.
        
        If you didn't request this, please ignore this email.
        
        Stay safe,
        1TERA Team
        '''
        mail.send(msg)
        return True
    except Exception as e:
        log.error(f"Error sending OTP email: {e}")
        return False

def send_password_reset_email(email, otp, user_name=""):
    """Send password reset OTP to user's email"""
    try:
        msg = Message(
            subject='1TERA - Password Reset OTP',
            sender=Config.MAIL_USERNAME,
            recipients=[email]
        )
        msg.body = f'''
        Hello {user_name},
        
        Your OTP for password reset is: {otp}
        
        This OTP will expire in 10 minutes.
        
        If you didn't request a password reset, please ignore this email and your account will remain secure.
        
        Stay safe,
        1TERA Team
        '''
        mail.send(msg)
        return True
    except Exception as e:
        log.error(f"Error sending password reset email: {e}")
        return False

def send_admin_credentials_email(email, username, password, role_name, full_name):
    """Send admin credentials to email"""
    try:
        msg = Message(
            subject='1TERA - Admin Account Created',
            sender=Config.MAIL_USERNAME,
            recipients=[email]
        )
        
        msg.body = f'''
Your 1TERA Admin Account Has Been Created

Account Details:
- Full Name: {full_name}
- Username: {username}
- Password: {password}
- Role: {role_name.replace('_', ' ').title()}

Security Notice:
- Keep your credentials secure
- Do not share your password
- Log out after each session

If you didn't request this account, please contact the system administrator immediately.

Stay safe,
1TERA Admin Team
        '''
        mail.send(msg)
        return True
    except Exception as e:
        log.error(f"Error sending admin credentials email: {e}")
        return False
