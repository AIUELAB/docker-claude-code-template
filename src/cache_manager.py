#!/usr/bin/env python3
"""
Cache Manager for Claude Code
統合キャッシュ管理システム
"""

import asyncio
import hashlib
import json
from collections import OrderedDict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import aiofiles
from loguru import logger


class CacheManager:
    """統合キャッシュマネージャー"""

    def __init__(self, cache_dir: Path = Path(".claude_cache")) -> None:
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        # Different cache levels
        self.memory_cache: OrderedDict = OrderedDict()
        self.memory_ttl: dict[str, datetime] = {}
        self.memory_max_size = 100

        # Statistics
        self.stats = {
            "hits": 0,
            "misses": 0,
            "evictions": 0,
            "writes": 0,
        }

        self._lock = asyncio.Lock()

    def _hash_key(self, key: str) -> str:
        """Generate hash for cache key"""
        return hashlib.sha256(key.encode()).hexdigest()

    async def get(self, key: str, cache_level: str = "memory", default: Any = None) -> Any:
        """Get value from cache"""
        async with self._lock:
            if cache_level == "memory":
                return await self._get_memory(key, default)
            elif cache_level == "disk":
                return await self._get_disk(key, default)
            else:
                # Try memory first, then disk
                result = await self._get_memory(key, None)
                if result is None:
                    result = await self._get_disk(key, default)
                    if result is not None:
                        # Promote to memory cache
                        await self._set_memory(key, result)
                return result

    async def _get_memory(self, key: str, default: Any) -> Any:
        """Get from memory cache"""
        if key in self.memory_cache:
            # Check TTL
            if key in self.memory_ttl:
                if datetime.now() > self.memory_ttl[key]:
                    del self.memory_cache[key]
                    del self.memory_ttl[key]
                    self.stats["misses"] += 1
                    return default

            # Move to end (LRU)
            self.memory_cache.move_to_end(key)
            self.stats["hits"] += 1
            return self.memory_cache[key]

        self.stats["misses"] += 1
        return default

    async def _get_disk(self, key: str, default: Any) -> Any:
        """Get from disk cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.json"

        if cache_file.exists():
            try:
                async with aiofiles.open(cache_file, encoding="utf-8") as f:
                    content = await f.read()
                    data = json.loads(content)

                    # Check expiry
                    if "expires" in data:
                        if datetime.fromisoformat(data["expires"]) < datetime.now():
                            cache_file.unlink()
                            self.stats["misses"] += 1
                            return default

                    self.stats["hits"] += 1
                    return data["value"]
            except (json.JSONDecodeError, KeyError) as e:
                logger.warning(f"Failed to load disk cache for {key}: {e}")
                # Remove corrupted cache file
                try:
                    cache_file.unlink()
                except OSError:
                    pass
                self.stats["misses"] += 1
                return default
            except OSError as e:
                logger.debug(f"Cache file read error for {key}: {e}")
                self.stats["misses"] += 1
                return default

        self.stats["misses"] += 1
        return default

    async def set(
        self, key: str, value: Any, ttl: timedelta | None = None, cache_level: str = "memory"
    ) -> None:
        """Set value in cache"""
        async with self._lock:
            self.stats["writes"] += 1

            if cache_level in {"memory", "all"}:
                await self._set_memory(key, value, ttl)

            if cache_level in {"disk", "all"}:
                await self._set_disk(key, value, ttl)

    async def _set_memory(self, key: str, value: Any, ttl: timedelta | None = None) -> None:
        """Set in memory cache"""
        # Evict if at capacity
        if len(self.memory_cache) >= self.memory_max_size:
            if key not in self.memory_cache:
                # Remove oldest
                oldest = next(iter(self.memory_cache))
                del self.memory_cache[oldest]
                if oldest in self.memory_ttl:
                    del self.memory_ttl[oldest]
                self.stats["evictions"] += 1

        self.memory_cache[key] = value
        if ttl:
            self.memory_ttl[key] = datetime.now() + ttl

        # Move to end (LRU)
        self.memory_cache.move_to_end(key)

    async def _set_disk(self, key: str, value: Any, ttl: timedelta | None = None) -> None:
        """Set in disk cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.json"

        data = {"value": value}
        if ttl:
            data["expires"] = (datetime.now() + ttl).isoformat()

        try:
            # Serialize with custom encoder for datetime and other types
            json_str = json.dumps(data, default=str, ensure_ascii=False)
            async with aiofiles.open(cache_file, "w", encoding="utf-8") as f:
                await f.write(json_str)
        except (TypeError, ValueError) as e:
            logger.warning(f"Failed to serialize cache data for {key}: {e}")
        except OSError as e:
            logger.warning(f"Failed to save disk cache for {key}: {e}")

    async def delete(self, key: str) -> None:
        """Delete from all cache levels"""
        async with self._lock:
            # Delete from memory
            if key in self.memory_cache:
                del self.memory_cache[key]
            if key in self.memory_ttl:
                del self.memory_ttl[key]

            # Delete from disk
            cache_file = self.cache_dir / f"{self._hash_key(key)}.json"
            if cache_file.exists():
                try:
                    cache_file.unlink()
                except OSError as e:
                    logger.debug(f"Failed to delete cache file for {key}: {e}")

    async def clear(self, cache_level: str = "all") -> None:
        """Clear cache"""
        async with self._lock:
            if cache_level in ["memory", "all"]:
                self.memory_cache.clear()
                self.memory_ttl.clear()

            if cache_level in ["disk", "all"]:
                for cache_file in self.cache_dir.glob("*.json"):
                    try:
                        cache_file.unlink()
                    except OSError as e:
                        logger.debug(f"Failed to delete cache file: {e}")

    async def cleanup_expired(self) -> int:
        """Remove expired entries"""
        async with self._lock:
            expired_count = 0
            now = datetime.now()

            # Cleanup memory cache
            expired_keys = []
            for key, expiry in self.memory_ttl.items():
                if expiry < now:
                    expired_keys.append(key)

            for key in expired_keys:
                del self.memory_cache[key]
                del self.memory_ttl[key]
                expired_count += 1

            # Cleanup disk cache
            for cache_file in self.cache_dir.glob("*.json"):
                try:
                    async with aiofiles.open(cache_file, encoding="utf-8") as f:
                        content = await f.read()
                        data = json.loads(content)

                        if "expires" in data:
                            if datetime.fromisoformat(data["expires"]) < now:
                                cache_file.unlink()
                                expired_count += 1
                except (json.JSONDecodeError, KeyError, OSError) as e:
                    # Remove corrupted cache files
                    logger.debug(f"Removing corrupted cache file {cache_file}: {e}")
                    try:
                        cache_file.unlink()
                        expired_count += 1
                    except OSError:
                        pass

            return expired_count

    async def get_stats(self) -> dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.stats["hits"] + self.stats["misses"]
        hit_rate = self.stats["hits"] / total_requests * 100 if total_requests > 0 else 0

        return {
            **self.stats,
            "memory_size": len(self.memory_cache),
            "memory_max_size": self.memory_max_size,
            "hit_rate": f"{hit_rate:.2f}%",
            "disk_files": len(list(self.cache_dir.glob("*.json"))),
        }

    async def warmup(
        self, keys: list[tuple[str, Any]], ttl: timedelta = timedelta(hours=1)
    ) -> None:
        """Pre-warm cache with data"""
        for key, value in keys:
            await self.set(key, value, ttl=ttl, cache_level="all")


class QueryCache:
    """Query-specific cache for MCP operations"""

    def __init__(self) -> None:
        self.cache_manager = CacheManager(Path(".claude_cache/queries"))
        self.query_patterns: dict[str, timedelta] = {
            "list_": timedelta(minutes=10),  # List operations
            "get_": timedelta(minutes=5),  # Get operations
            "search_": timedelta(minutes=2),  # Search operations
            "fetch_": timedelta(minutes=1),  # Fetch operations
        }

    def _get_ttl_for_query(self, query: str) -> timedelta:
        """Determine TTL based on query type"""
        for pattern, ttl in self.query_patterns.items():
            if query.startswith(pattern):
                return ttl
        return timedelta(minutes=1)  # Default TTL

    async def get_query_result(self, query: str, params: dict[str, Any] | None = None) -> Any:
        """Get cached query result"""
        cache_key = self._make_cache_key(query, params)
        return await self.cache_manager.get(cache_key)

    async def cache_query_result(
        self, query: str, params: dict[str, Any] | None, result: Any
    ) -> None:
        """Cache query result"""
        cache_key = self._make_cache_key(query, params)
        ttl = self._get_ttl_for_query(query)
        await self.cache_manager.set(cache_key, result, ttl=ttl, cache_level="all")

    def _make_cache_key(self, query: str, params: dict[str, Any] | None) -> str:
        """Create cache key from query and params"""
        key_parts = [query]
        if params:
            # Sort params for consistent keys
            sorted_params = json.dumps(params, sort_keys=True)
            key_parts.append(sorted_params)
        return ":".join(key_parts)

    async def invalidate_pattern(self, pattern: str) -> None:
        """Invalidate all cache entries matching pattern"""
        # This would need to track keys or use a more sophisticated cache
        # For now, clear all if pattern matches critical operations
        if pattern in ["write", "update", "delete", "create"]:
            await self.cache_manager.clear()


class ResponseCache:
    """Cache for API responses"""

    def __init__(self) -> None:
        self.cache_manager = CacheManager(Path(".claude_cache/responses"))
        self.max_response_size = 1024 * 1024  # 1MB

    async def cache_response(
        self,
        url: str,
        method: str,
        headers: dict[str, str],
        response: Any,
        ttl: timedelta = timedelta(minutes=5),
    ) -> None:
        """Cache API response"""
        # Check size limit
        response_str = json.dumps(response) if not isinstance(response, str) else response
        if len(response_str) > self.max_response_size:
            logger.debug(f"Response too large to cache: {len(response_str)} bytes")
            return

        cache_key = self._make_cache_key(url, method, headers)
        await self.cache_manager.set(
            cache_key,
            response,
            ttl=ttl,
            cache_level="disk",  # API responses go to disk
        )

    async def get_cached_response(self, url: str, method: str, headers: dict[str, str]) -> Any:
        """Get cached API response"""
        cache_key = self._make_cache_key(url, method, headers)
        return await self.cache_manager.get(cache_key, cache_level="disk")

    def _make_cache_key(self, url: str, method: str, headers: dict[str, str]) -> str:
        """Create cache key from request details"""
        # Include only relevant headers
        relevant_headers = {
            k: v
            for k, v in headers.items()
            if k.lower() in ["authorization", "content-type", "accept"]
        }

        key_parts = [method.upper(), url, json.dumps(relevant_headers, sort_keys=True)]
        return ":".join(key_parts)


# Singleton instances
_cache_manager = CacheManager()
_query_cache = QueryCache()
_response_cache = ResponseCache()


def get_cache_manager() -> CacheManager:
    """Get singleton cache manager"""
    return _cache_manager


def get_query_cache() -> QueryCache:
    """Get singleton query cache"""
    return _query_cache


def get_response_cache() -> ResponseCache:
    """Get singleton response cache"""
    return _response_cache


# Example usage
async def example_usage() -> None:
    """Example cache usage"""

    # Basic cache operations
    cache = get_cache_manager()

    # Set value with TTL
    await cache.set("user:123", {"name": "Alice"}, ttl=timedelta(minutes=10))

    # Get value
    user = await cache.get("user:123")
    print(f"User: {user}")

    # Query cache
    query_cache = get_query_cache()

    # Cache query result
    await query_cache.cache_query_result("list_users", {"limit": 10}, [{"id": 1, "name": "Bob"}])

    # Get cached query
    users = await query_cache.get_query_result("list_users", {"limit": 10})
    print(f"Cached users: {users}")

    # Response cache
    response_cache = get_response_cache()

    # Cache API response
    await response_cache.cache_response(
        "https://api.example.com/data",
        "GET",
        {"Authorization": "Bearer token"},
        {"data": "example"},
        ttl=timedelta(minutes=5),
    )

    # Get stats
    stats = cache.get_stats()
    print(f"Cache stats: {stats}")

    # Cleanup
    expired = await cache.cleanup_expired()
    print(f"Cleaned up {expired} expired entries")


if __name__ == "__main__":
    asyncio.run(example_usage())
