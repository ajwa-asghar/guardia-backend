from fastapi import HTTPException
import time
import asyncio

class RateLimiter:
    def __init__(self, calls: int = 10, period: int = 60):
        self.calls = calls
        self.period = period
        self.requests = {}

    async def check(self, key: str):
        now = time.time()
        if key not in self.requests:
            self.requests[key] = []
        
        # Clean old requests
        self.requests[key] = [req for req in self.requests[key] if req > now - self.period]
        
        if len(self.requests[key]) >= self.calls:
            raise HTTPException(
                status_code=429,
                detail="Too many requests"
            )
        
        self.requests[key].append(now)