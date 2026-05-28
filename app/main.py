from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings

import time
import logging

class JSONFormatter(logging.Formatter):
    def format(self, record):
        import json
        log_entry = {
            "timestamp": self.formatTime(record, self.datefmt),
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "filename": record.filename,
            "line": record.lineno
        }
        if hasattr(record, "request_info"):
            log_entry["request_info"] = record.request_info
        return json.dumps(log_entry)

# Setup audit logger for production observability
audit_logger = logging.getLogger("app_audit")
audit_logger.setLevel(logging.INFO)
if not audit_logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    audit_logger.addHandler(handler)



import asyncio
import json
from contextlib import asynccontextmanager
from arq import create_pool
from arq.connections import RedisSettings
from redis.asyncio import Redis
from app.core.websocket import manager

async def redis_pubsub_listener(app: FastAPI):
    print("Initializing Redis Pub/Sub listener background task...")
    # Create a separate Redis connection dedicated to blocking Pub/Sub operations
    pubsub_redis = Redis.from_url(settings.redis_url, decode_responses=True)
    pubsub = pubsub_redis.pubsub()
    
    try:
        await pubsub.psubscribe("org:*:observations")
        await pubsub.psubscribe("org:*:alerts")
        print("Redis Pub/Sub subscription active for 'org:*:observations' and 'org:*:alerts'")
        
        async for message in pubsub.listen():
            if message["type"] == "pmessage":
                channel = message["channel"]
                data_str = message["data"]
                
                # Channel format: "org:{org_id}:{event_type}"
                parts = channel.split(":")
                if len(parts) >= 2:
                    org_id = parts[1]
                    try:
                        data = json.loads(data_str)
                        await manager.broadcast_to_org(org_id, data)
                    except Exception as e:
                        print(f"Error parsing Pub/Sub JSON message: {e}")
    except asyncio.CancelledError:
        print("Redis Pub/Sub listener task was cancelled.")
    except Exception as e:
        print(f"Error in Redis Pub/Sub listener loop: {e}")
    finally:
        try:
            await pubsub.close()
            await pubsub_redis.close()
            print("Redis Pub/Sub connections closed.")
        except Exception:
            pass

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.redis = await create_pool(RedisSettings.from_dsn(settings.redis_url))
    # Dedicated Redis connection for JWT blacklisting (separate from ARQ pool)
    app.state.blacklist_redis = Redis.from_url(settings.redis_url, decode_responses=True)
    # Start Redis Pub/Sub background listener task
    app.state.pubsub_task = asyncio.create_task(redis_pubsub_listener(app))
    yield
    # Cancel background task during shutdown
    app.state.pubsub_task.cancel()
    try:
        await app.state.pubsub_task
    except asyncio.CancelledError:
        pass
    await app.state.blacklist_redis.close()
    await app.state.redis.close()

def create_application() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        openapi_url=f"{settings.api_v1_prefix}/openapi.json",
        lifespan=lifespan,
    )

    # ── CORS (restricted to frontend origin — never wildcard in prod) ──
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    # ── Security headers middleware ─────────────────────────────────────
    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains; preload"
        )
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' data: https://fonts.gstatic.com; "
            "img-src 'self' data: blob:; "
            "connect-src 'self' ws: wss: http://localhost:8000 http://127.0.0.1:8000; "
            "frame-ancestors 'self' http://localhost:3000 http://127.0.0.1:3000;"
        )
        return response

    @app.middleware("http")
    async def audit_middleware(request: Request, call_next):
        start_time = time.time()
        
        org_id = "unknown"
        token = None
        
        # Check authorization header
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
        
        # Check cookies
        if not token:
            token = request.cookies.get("access_token")
            
        if token:
            try:
                from app.core.security import decode_token
                claims = decode_token(token)
                org_id = claims.get("organization_id", "unknown")
            except Exception:
                pass
                
        response = await call_next(request)
        
        process_time = time.time() - start_time
        
        # Structure request information for production observability
        request_info = {
            "method": request.method,
            "url": str(request.url),
            "status_code": response.status_code,
            "latency_ms": round(process_time * 1000, 2),
            "organization_id": str(org_id)
        }
        
        audit_logger.info(
            f"API request: {request.method} {request.url.path} -> {response.status_code}",
            extra={"request_info": request_info}
        )
        
        return response

    @app.get("/health", tags=["health"])
    async def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_application()

