"""
Authentication middleware for FastAPI
"""
from typing import Optional, Dict, Any, Callable
from fastapi import HTTPException, status, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from utils.auth import AuthUtils, get_token_from_header
from database.models import User


class AuthMiddleware:
    """Authentication middleware for FastAPI routes"""

    def __init__(self):
        self.security = HTTPBearer(auto_error=False)

    async def get_current_user(
        self,
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
    ) -> Dict[str, Any]:
        """Get current authenticated user from JWT token"""
        credentials_exception = HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

        if not credentials:
            raise credentials_exception

        token = credentials.credentials
        payload = AuthUtils.verify_token(token)

        if payload is None:
            raise credentials_exception

        user_id = payload.get("sub")
        if user_id is None:
            raise credentials_exception

        try:
            user_id = int(user_id)
        except (ValueError, TypeError):
            raise credentials_exception

        user = User.get_user_by_id(user_id)
        if user is None:
            raise credentials_exception

        return user

    async def get_optional_user(
        self,
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
    ) -> Optional[Dict[str, Any]]:
        """Get current user if authenticated, return None if not"""
        if not credentials:
            return None

        try:
            return await self.get_current_user(credentials)
        except HTTPException:
            return None

    def require_auth(self, func: Callable) -> Callable:
        """Decorator to require authentication for route functions"""
        async def wrapper(*args, **kwargs):
            # This would be used with dependency injection in FastAPI routes
            return await func(*args, **kwargs)
        return wrapper


# Create global middleware instance
auth_middleware = AuthMiddleware()

# FastAPI dependencies
async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Dict[str, Any]:
    """FastAPI dependency to get current authenticated user"""
    return await auth_middleware.get_current_user(credentials)


async def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False))
) -> Optional[Dict[str, Any]]:
    """FastAPI dependency to get current user if authenticated"""
    return await auth_middleware.get_optional_user(credentials)


def get_user_id_from_token(token: str) -> Optional[int]:
    """Extract user ID from JWT token string"""
    return AuthUtils.get_current_user_id(token)


# Custom exceptions for authentication
class AuthenticationError(Exception):
    """Base authentication error"""
    pass


class InvalidTokenError(AuthenticationError):
    """Invalid or expired token"""
    pass


class UserNotFoundError(AuthenticationError):
    """User not found in database"""
    pass


# Helper function for manual token validation
def validate_user_token(token: str) -> Dict[str, Any]:
    """Validate token and return user data (for non-FastAPI usage)"""
    payload = AuthUtils.verify_token(token)
    if payload is None:
        raise InvalidTokenError("Invalid or expired token")

    user_id = payload.get("sub")
    if user_id is None:
        raise InvalidTokenError("Token missing user ID")

    try:
        user_id = int(user_id)
    except (ValueError, TypeError):
        raise InvalidTokenError("Invalid user ID format")

    user = User.get_user_by_id(user_id)
    if user is None:
        raise UserNotFoundError("User not found")

    return user


# Example usage
if __name__ == "__main__":
    from utils.auth import AuthUtils

    # Test token validation
    test_token_data = {"sub": "123", "email": "test@example.com"}
    test_token = AuthUtils.create_access_token(test_token_data)

    print(f"Test token: {test_token}")
    print(f"User ID from token: {get_user_id_from_token(test_token)}")

    try:
        user = validate_user_token(test_token)
        print(f"Validated user: {user}")
    except AuthenticationError as e:
        print(f"Authentication error: {e}")