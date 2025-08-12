from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from typing import Dict, Any
import logging
import time
from .utils.rate_limiter import RateLimiter
from cachetools import TTLCache

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add cache for tokens with 1 hour TTL
token_cache = TTLCache(maxsize=100, ttl=3600)

# Initialize rate limiter
rate_limiter = RateLimiter(calls=10, period=60)

security = HTTPBearer(auto_error=True)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    if not credentials or not credentials.credentials:
        logger.warning("Authentication attempt with missing token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    token = credentials.credentials
    
    # Check rate limit
    await rate_limiter.check(token)
    
    # Check cache first
    if token in token_cache:
        return token_cache[token]
    
    try:
        decoded = firebase_auth.verify_id_token(token)
        if not decoded:
            raise ValueError("Token decoded to None")
        
        if "uid" not in decoded:
            logger.error(f"Token missing UID field: {decoded}")
            raise ValueError("Token missing required fields")
            
        # Add token expiration check
        if "exp" in decoded and decoded["exp"] < time.time():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Cache the decoded token
        token_cache[token] = decoded
        logger.info(f"Successful authentication for user {decoded['uid']}")
        return decoded
        
    except ValueError as ve:
        logger.error(f"Token validation error: {str(ve)}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(ve),
            headers={"WWW-Authenticate": "Bearer"},
        )
    except firebase_auth.InvalidIdTokenError:
        logger.error("Invalid Firebase token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except firebase_auth.ExpiredIdTokenError:
        logger.error("Expired Firebase token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except Exception as e:
        logger.error(f"Unexpected authentication error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Authentication system error",
        )