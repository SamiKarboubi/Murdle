import os

import redis
import redis.asyncio as aredis

REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")

# Sync client for regular Django views.
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

# Async client for the WebSocket consumer, so Redis calls never block the
# event loop that serves every other connected player.
async_redis_client = aredis.from_url(REDIS_URL, decode_responses=True)
