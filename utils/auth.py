"""
Authentication utilities for JWT token handling and password hashing
"""
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "your-super-secret-jwt-key-change-this-in-production")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30"))


class AuthUtils:
    """Authentication utility functions"""

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify a plain password against a hashed password"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Hash a password using bcrypt"""
        return pwd_context.hash(password)

    @staticmethod
    def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
        """Create a JWT access token"""
        to_encode = data.copy()

        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    @staticmethod
    def verify_token(token: str) -> Optional[Dict[str, Any]]:
        """Verify and decode a JWT token"""
        try:
            payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
            return payload
        except JWTError:
            return None

    @staticmethod
    def get_current_user_id(token: str) -> Optional[int]:
        """Extract user ID from JWT token"""
        payload = AuthUtils.verify_token(token)
        if payload is None:
            return None

        user_id = payload.get("sub")
        if user_id is None:
            return None

        try:
            return int(user_id)
        except (ValueError, TypeError):
            return None


# Authentication dependencies for FastAPI
def get_token_from_header(authorization: Optional[str] = None) -> Optional[str]:
    """Extract token from Authorization header"""
    if not authorization:
        return None

    try:
        scheme, token = authorization.split()
        if scheme.lower() != "bearer":
            return None
        return token
    except ValueError:
        return None


def authenticate_user(email: str, password: str) -> Optional[Dict[str, Any]]:
    """Authenticate a user with email and password"""
    from database.models import User

    user = User.get_user_by_email(email)
    if not user:
        return None

    if not AuthUtils.verify_password(password, user['password_hash']):
        return None

    return user


# Example usage and testing functions
if __name__ == "__main__":
    # Test password hashing
    password = "test123"
    hashed = AuthUtils.get_password_hash(password)
    print(f"Original password: {password}")
    print(f"Hashed password: {hashed}")
    print(f"Password verification: {AuthUtils.verify_password(password, hashed)}")

    # Test JWT token creation and verification
    token_data = {"sub": "123", "email": "test@example.com"}
    token = AuthUtils.create_access_token(token_data)
    print(f"Generated token: {token}")

    decoded = AuthUtils.verify_token(token)
    print(f"Decoded token: {decoded}")

    user_id = AuthUtils.get_current_user_id(token)
    print(f"User ID from token: {user_id}")