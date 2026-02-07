from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any

import redis.asyncio as redis


@dataclass
class CacheItem:
    value: Any
    expires_at: float


class CacheService:
    def __init__(self, redis_url: str, ttl_seconds: int) -> None:
        self._ttl_seconds = ttl_seconds
        self._memory_cache: dict[str, CacheItem] = {}
        self._memory_lock = asyncio.Lock()

        self._client: redis.Redis | None = None
        try:
            self._client = redis.from_url(redis_url, decode_responses=True)
        except Exception:
            self._client = None

    async def get(self, key: str) -> dict[str, Any] | None:
        if self._client:
            try:
                raw = await self._client.get(key)
                if raw:
                    return json.loads(raw)
            except Exception:
                pass

        async with self._memory_lock:
            item = self._memory_cache.get(key)
            if not item:
                return None
            if item.expires_at < time.time():
                self._memory_cache.pop(key, None)
                return None
            return item.value

    async def set(self, key: str, value: dict[str, Any], ttl_seconds: int | None = None) -> None:
        ttl = ttl_seconds or self._ttl_seconds

        if self._client:
            try:
                await self._client.setex(key, ttl, json.dumps(value))
                return
            except Exception:
                pass

        async with self._memory_lock:
            self._memory_cache[key] = CacheItem(value=value, expires_at=time.time() + ttl)

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()