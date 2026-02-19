# auth_service.py
import os
import bcrypt
import jwt
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from flask import request
import psycopg2
from psycopg2.extras import RealDictCursor
import logging

logger = logging.getLogger(__name__)

class AuthService:
    def __init__(self, db_config: Dict):
        self.db_config = db_config
        self.jwt_secret = os.getenv('JWT_SECRET', 'your-super-secret-jwt-key-change-this')
        self.session_expiry_days = 7
        self.salt_rounds = 12

    def get_db_connection(self):
        """Create a new database connection"""
        return psycopg2.connect(
            host=self.db_config.get('host', 'localhost'),
            port=self.db_config.get('port', 5432),
            database=self.db_config.get('database'),
            user=self.db_config.get('user'),
            password=self.db_config.get('password')
        )

    def hash_password(self, password: str) -> str:
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt(rounds=self.salt_rounds)
        return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

    def verify_password(self, password: str, hashed_password: str) -> bool:
        """Verify a password against its hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed_password.encode('utf-8'))
        except Exception as e:
            logger.error(f"Password verification error: {e}")
            return False

    def create_jwt_token(self, user_id: str, email: str) -> str:
        """Create a JWT token"""
        payload = {
            'user_id': user_id,
            'email': email,
            'exp': datetime.utcnow() + timedelta(days=self.session_expiry_days),
            'iat': datetime.utcnow(),
            'jti': str(uuid.uuid4())
        }
        return jwt.encode(payload, self.jwt_secret, algorithm='HS256')

    def verify_jwt_token(self, token: str) -> Optional[Dict]:
        """Verify a JWT token and return payload if valid"""
        try:
            payload = jwt.decode(token, self.jwt_secret, algorithms=['HS256'])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("JWT token expired")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid JWT token: {e}")
            return None

    def sign_up(self, email: str, password: str) -> Tuple[Optional[Dict], Optional[str]]:
        """Register a new user"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Check if user already exists
                    cursor.execute(
                        "SELECT id FROM users WHERE email = %s",
                        (email.lower().strip(),)
                    )
                    if cursor.fetchone():
                        return None, "User already exists"

                    # Create new user
                    user_id = str(uuid.uuid4())
                    password_hash = self.hash_password(password)
                    
                    cursor.execute("""
                        INSERT INTO users (id, email, password_hash)
                        VALUES (%s, %s, %s)
                        RETURNING id, email, created_at, updated_at
                    """, (user_id, email.lower().strip(), password_hash))
                    
                    user = cursor.fetchone()
                    conn.commit()
                    
                    # Log the signup
                    self.log_auth_action(user_id, 'signup')
                    
                    return dict(user), None
                    
        except Exception as e:
            logger.error(f"Signup error: {e}")
            return None, f"Signup failed: {str(e)}"

    def sign_in(self, email: str, password: str) -> Tuple[Optional[Dict], Optional[str]]:
        """Authenticate a user and create a session"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Get user
                    cursor.execute("""
                        SELECT id, email, password_hash 
                        FROM users 
                        WHERE email = %s
                    """, (email.lower().strip(),))
                    
                    user = cursor.fetchone()
                    if not user:
                        return None, "Invalid credentials"
                    
                    # Verify password
                    if not self.verify_password(password, user['password_hash']):
                        self.log_auth_action(user['id'], 'failed_login')
                        return None, "Invalid credentials"
                    
                    # Create token
                    token = self.create_jwt_token(user['id'], user['email'])
                    expires_at = datetime.utcnow() + timedelta(days=self.session_expiry_days)
                    
                    # Create session
                    session_id = str(uuid.uuid4())
                    cursor.execute("""
                        INSERT INTO sessions (id, user_id, token, expires_at)
                        VALUES (%s, %s, %s, %s)
                        RETURNING id, token, expires_at
                    """, (session_id, user['id'], token, expires_at))
                    
                    session = cursor.fetchone()
                    conn.commit()
                    
                    # Log successful login
                    self.log_auth_action(user['id'], 'login')
                    
                    # Return user info without password
                    user_info = {
                        'id': user['id'],
                        'email': user['email'],
                        'token': token,
                        'session_id': session['id']
                    }
                    
                    return user_info, None
                    
        except Exception as e:
            logger.error(f"Signin error: {e}")
            return None, f"Signin failed: {str(e)}"

    def sign_out(self, token: str) -> Tuple[bool, Optional[str]]:
        """Invalidate a session"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    cursor.execute(
                        "DELETE FROM sessions WHERE token = %s",
                        (token,)
                    )
                    conn.commit()
                    return True, None
        except Exception as e:
            logger.error(f"Signout error: {e}")
            return False, str(e)

    def get_current_user(self, token: str) -> Tuple[Optional[Dict], Optional[str]]:
        """Get current user from token"""
        try:
            # Verify token
            payload = self.verify_jwt_token(token)
            if not payload:
                return None, "Invalid or expired token"
            
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Check session in database
                    cursor.execute("""
                        SELECT s.*, u.email, u.created_at, u.updated_at
                        FROM sessions s
                        JOIN users u ON s.user_id = u.id
                        WHERE s.token = %s AND s.expires_at > NOW()
                    """, (token,))
                    
                    session = cursor.fetchone()
                    if not session:
                        return None, "Session expired"
                    
                    # Update session expiry (optional - refresh on activity)
                    new_expires_at = datetime.utcnow() + timedelta(days=self.session_expiry_days)
                    cursor.execute("""
                        UPDATE sessions 
                        SET expires_at = %s 
                        WHERE id = %s
                    """, (new_expires_at, session['id']))
                    conn.commit()
                    
                    user = {
                        'id': session['user_id'],
                        'email': session['email'],
                        'created_at': session['created_at'].isoformat() if session['created_at'] else None,
                        'updated_at': session['updated_at'].isoformat() if session['updated_at'] else None
                    }
                    
                    return user, None
                    
        except Exception as e:
            logger.error(f"Get current user error: {e}")
            return None, f"Authentication failed: {str(e)}"

    def update_password(self, user_id: str, current_password: str, new_password: str) -> Tuple[bool, Optional[str]]:
        """Update user password"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                    # Get current password hash
                    cursor.execute(
                        "SELECT password_hash FROM users WHERE id = %s",
                        (user_id,)
                    )
                    
                    user = cursor.fetchone()
                    if not user:
                        return False, "User not found"
                    
                    # Verify current password
                    if not self.verify_password(current_password, user['password_hash']):
                        return False, "Current password is incorrect"
                    
                    # Update to new password
                    new_password_hash = self.hash_password(new_password)
                    
                    cursor.execute("""
                        UPDATE users 
                        SET password_hash = %s, updated_at = NOW()
                        WHERE id = %s
                    """, (new_password_hash, user_id))
                    
                    conn.commit()
                    
                    # Log password change
                    self.log_auth_action(user_id, 'password_change')
                    
                    return True, None
                    
        except Exception as e:
            logger.error(f"Update password error: {e}")
            return False, f"Password update failed: {str(e)}"

    def log_auth_action(self, user_id: str, action: str):
        """Log authentication actions for security auditing"""
        try:
            with self.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    ip_address = request.remote_addr if request else None
                    user_agent = request.user_agent.string if request and request.user_agent else None
                    
                    cursor.execute("""
                        INSERT INTO auth_logs (user_id, action, ip_address, user_agent)
                        VALUES (%s, %s, %s, %s)
                    """, (user_id, action, ip_address, user_agent))
                    
                    conn.commit()
        except Exception as e:
            logger.error(f"Failed to log auth action: {e}")

    def validate_token_from_request(self) -> Tuple[Optional[Dict], Optional[str]]:
        """Extract and validate token from request headers"""
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return None, "No token provided"
        
        token = auth_header.split(' ')[1]
        return self.get_current_user(token)

# Initialize auth service with database config
db_config = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'database': os.getenv('DB_NAME', 'test_fix_system'),
    'user': os.getenv('DB_USER', 'postgres'),
    'password': os.getenv('DB_PASSWORD', '')
}

auth_service = AuthService(db_config)