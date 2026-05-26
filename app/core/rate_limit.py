import time
import logging
from fastapi import HTTPException, Request, status
from app.core.config import settings

logger = logging.getLogger("app_audit")


class RateLimiter:
    """Sliding window Rate Limiter utilizing Redis sorted sets (ZSET)."""

    def __init__(self, requests_limit: int = 100, window_seconds: int = 60) -> None:
        self.requests_limit = requests_limit
        self.window_seconds = window_seconds

    async def __call__(self, request: Request) -> None:
        # Get unique identifier (prefer authenticated user_id, fall back to client IP)
        identifier = "127.0.0.1"
        if request.client:
            identifier = request.client.host

        # If user claims exist in request.state (e.g. from custom middleware or authentication)
        user = getattr(request.state, "user", None)
        if user and hasattr(user, "id"):
            identifier = str(user.id)

        redis = getattr(request.app.state, "blacklist_redis", None)
        if not redis:
            # Fallback when Redis is unavailable (dev or transient error) — fail open but log warning
            logger.warning("Redis client not available on app.state for rate limiting — failing open.")
            return

        key = f"rate_limit:{identifier}"
        now = time.time()
        cutoff = now - self.window_seconds

        try:
            async with redis.pipeline(transaction=True) as pipe:
                # 1. Clean up old request records
                pipe.zremrangebyscore(key, 0, cutoff)
                # 2. Count active requests in current sliding window
                pipe.zcard(key)
                # 3. Register current request
                pipe.zadd(key, {str(now): now})
                # 4. Set sliding window expire TTL on key to auto-reclaim memory
                pipe.expire(key, self.window_seconds)

                results = await pipe.execute()
                current_requests = results[1]
        except Exception as exc:
            # Fallback on Redis connection failure — fail open to avoid service denial
            logger.error(f"Redis rate limiter failed: {exc} — failing open.")
            return

        if current_requests > self.requests_limit:
            logger.warning(
                "Rate limit exceeded",
                extra={
                    "request_info": {
                        "action": "security.rate_limit_exceeded",
                        "identifier": identifier,
                        "limit": self.requests_limit,
                        "window_seconds": self.window_seconds,
                        "current_requests": current_requests,
                    }
                },
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
            )
