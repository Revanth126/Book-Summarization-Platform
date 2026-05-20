"""
Caching Layer Module - Task 27.4
Requirements: NFR-001

Provides caching functionality for improved performance:
- Redis caching (preferred)
- In-memory caching (fallback)
- Cache invalidation
- TTL (Time To Live) support
- Cache statistics
"""

import json
import time
import hashlib
import os
from typing import Any, Optional, Dict, List
from functools import wraps
import logging

# Try to import Redis, fall back to in-memory cache if not available
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False

logger = logging.getLogger(__name__)

class CacheBackend:
    """Abstract base class for cache backends"""
    
    def get(self, key: str) -> Optional[Any]:
        raise NotImplementedError
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        raise NotImplementedError
    
    def delete(self, key: str) -> bool:
        raise NotImplementedError
    
    def clear(self) -> bool:
        raise NotImplementedError
    
    def exists(self, key: str) -> bool:
        raise NotImplementedError
    
    def get_stats(self) -> Dict[str, Any]:
        raise NotImplementedError

class RedisCache(CacheBackend):
    """Redis-based cache backend"""
    
    def __init__(self, redis_url: str = None, **kwargs):
        if not REDIS_AVAILABLE:
            raise ImportError("Redis is not available")
        
        self.redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        
        try:
            self.client = redis.from_url(self.redis_url, **kwargs)
            # Test connection
            self.client.ping()
            logger.info(f"Connected to Redis at {self.redis_url}")
        except Exception as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    def get(self, key: str) -> Optional[Any]:
        try:
            value = self.client.get(key)
            if value is None:
                return None
            return json.loads(value.decode('utf-8'))
        except Exception as e:
            logger.error(f"Redis get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        try:
            serialized = json.dumps(value, default=str)
            return self.client.setex(key, ttl, serialized)
        except Exception as e:
            logger.error(f"Redis set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            logger.error(f"Redis delete error for key {key}: {e}")
            return False
    
    def clear(self) -> bool:
        try:
            return self.client.flushdb()
        except Exception as e:
            logger.error(f"Redis clear error: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            logger.error(f"Redis exists error for key {key}: {e}")
            return False
    
    def get_stats(self) -> Dict[str, Any]:
        try:
            info = self.client.info()
            return {
                'backend': 'redis',
                'connected_clients': info.get('connected_clients', 0),
                'used_memory': info.get('used_memory', 0),
                'used_memory_human': info.get('used_memory_human', '0B'),
                'keyspace_hits': info.get('keyspace_hits', 0),
                'keyspace_misses': info.get('keyspace_misses', 0),
                'total_commands_processed': info.get('total_commands_processed', 0)
            }
        except Exception as e:
            logger.error(f"Redis stats error: {e}")
            return {'backend': 'redis', 'error': str(e)}

class MemoryCache(CacheBackend):
    """In-memory cache backend with TTL support"""
    
    def __init__(self, max_size: int = 1000):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.max_size = max_size
        self.hits = 0
        self.misses = 0
        self.sets = 0
        self.deletes = 0
        logger.info(f"Initialized in-memory cache with max_size={max_size}")
    
    def _cleanup_expired(self):
        """Remove expired entries"""
        current_time = time.time()
        expired_keys = [
            key for key, data in self.cache.items()
            if data['expires_at'] and current_time > data['expires_at']
        ]
        for key in expired_keys:
            del self.cache[key]
    
    def _evict_if_needed(self):
        """Evict oldest entries if cache is full"""
        if len(self.cache) >= self.max_size:
            # Remove oldest entry (simple LRU)
            oldest_key = min(
                self.cache.keys(),
                key=lambda k: self.cache[k]['created_at']
            )
            del self.cache[oldest_key]
    
    def get(self, key: str) -> Optional[Any]:
        self._cleanup_expired()
        
        if key not in self.cache:
            self.misses += 1
            return None
        
        entry = self.cache[key]
        current_time = time.time()
        
        # Check if expired
        if entry['expires_at'] and current_time > entry['expires_at']:
            del self.cache[key]
            self.misses += 1
            return None
        
        # Update access time for LRU
        entry['accessed_at'] = current_time
        self.hits += 1
        return entry['value']
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        try:
            self._cleanup_expired()
            self._evict_if_needed()
            
            current_time = time.time()
            expires_at = current_time + ttl if ttl > 0 else None
            
            self.cache[key] = {
                'value': value,
                'created_at': current_time,
                'accessed_at': current_time,
                'expires_at': expires_at
            }
            
            self.sets += 1
            return True
        except Exception as e:
            logger.error(f"Memory cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        if key in self.cache:
            del self.cache[key]
            self.deletes += 1
            return True
        return False
    
    def clear(self) -> bool:
        self.cache.clear()
        return True
    
    def exists(self, key: str) -> bool:
        self._cleanup_expired()
        return key in self.cache
    
    def get_stats(self) -> Dict[str, Any]:
        self._cleanup_expired()
        
        total_requests = self.hits + self.misses
        hit_rate = (self.hits / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'backend': 'memory',
            'size': len(self.cache),
            'max_size': self.max_size,
            'hits': self.hits,
            'misses': self.misses,
            'sets': self.sets,
            'deletes': self.deletes,
            'hit_rate': round(hit_rate, 2)
        }

class Cache:
    """Main cache interface that automatically selects the best backend"""
    
    def __init__(self, redis_url: str = None, fallback_to_memory: bool = True):
        self.backend = None
        
        # Try Redis first
        if REDIS_AVAILABLE:
            try:
                self.backend = RedisCache(redis_url)
                logger.info("Using Redis cache backend")
            except Exception as e:
                logger.warning(f"Failed to initialize Redis cache: {e}")
                if not fallback_to_memory:
                    raise
        
        # Fall back to memory cache
        if self.backend is None:
            self.backend = MemoryCache()
            logger.info("Using in-memory cache backend")
    
    def get(self, key: str) -> Optional[Any]:
        return self.backend.get(key)
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        return self.backend.set(key, value, ttl)
    
    def delete(self, key: str) -> bool:
        return self.backend.delete(key)
    
    def clear(self) -> bool:
        return self.backend.clear()
    
    def exists(self, key: str) -> bool:
        return self.backend.exists(key)
    
    def get_stats(self) -> Dict[str, Any]:
        return self.backend.get_stats()

# Global cache instance
cache = None

def init_cache(redis_url: str = None, fallback_to_memory: bool = True) -> Cache:
    """Initialize the global cache instance"""
    global cache
    cache = Cache(redis_url, fallback_to_memory)
    return cache

def get_cache() -> Cache:
    """Get the global cache instance"""
    global cache
    if cache is None:
        cache = init_cache()
    return cache

# Cache key generators
def make_cache_key(*args, prefix: str = "app") -> str:
    """Generate a cache key from arguments"""
    key_parts = [str(arg) for arg in args if arg is not None]
    key_string = ":".join([prefix] + key_parts)
    
    # Hash long keys to avoid Redis key length limits
    if len(key_string) > 200:
        key_hash = hashlib.md5(key_string.encode()).hexdigest()
        return f"{prefix}:hash:{key_hash}"
    
    return key_string

def cache_key_for_user(user_id: int, *args) -> str:
    """Generate a cache key for user-specific data"""
    return make_cache_key("user", user_id, *args)

def cache_key_for_book(book_id: int, *args) -> str:
    """Generate a cache key for book-specific data"""
    return make_cache_key("book", book_id, *args)

def cache_key_for_summary(summary_id: int, *args) -> str:
    """Generate a cache key for summary-specific data"""
    return make_cache_key("summary", summary_id, *args)

# Cache decorators
def cached(ttl: int = 3600, key_func: callable = None):
    """
    Decorator to cache function results
    
    Args:
        ttl: Time to live in seconds
        key_func: Function to generate cache key from function args
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Generate cache key
            if key_func:
                cache_key = key_func(*args, **kwargs)
            else:
                # Default key generation
                key_parts = [func.__name__] + [str(arg) for arg in args]
                if kwargs:
                    key_parts.extend([f"{k}={v}" for k, v in sorted(kwargs.items())])
                cache_key = make_cache_key(*key_parts)
            
            # Try to get from cache
            cached_result = get_cache().get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            get_cache().set(cache_key, result, ttl)
            
            return result
        
        return wrapper
    return decorator

def invalidate_cache_pattern(pattern: str):
    """
    Invalidate cache entries matching a pattern
    Note: This is a simple implementation for memory cache.
    For Redis, you'd want to use SCAN with pattern matching.
    """
    cache_instance = get_cache()
    
    if isinstance(cache_instance.backend, MemoryCache):
        # For memory cache, iterate through keys
        keys_to_delete = [
            key for key in cache_instance.backend.cache.keys()
            if pattern in key
        ]
        for key in keys_to_delete:
            cache_instance.delete(key)
    elif isinstance(cache_instance.backend, RedisCache):
        # For Redis, use SCAN (more efficient for large datasets)
        try:
            cursor = 0
            while True:
                cursor, keys = cache_instance.backend.client.scan(
                    cursor=cursor, 
                    match=f"*{pattern}*", 
                    count=100
                )
                if keys:
                    cache_instance.backend.client.delete(*keys)
                if cursor == 0:
                    break
        except Exception as e:
            logger.error(f"Failed to invalidate cache pattern {pattern}: {e}")

# Specific cache functions for the application
def cache_categories(ttl: int = 3600):
    """Cache categories data"""
    cache_key = make_cache_key("categories", "all")
    
    cached_data = get_cache().get(cache_key)
    if cached_data is not None:
        return cached_data
    
    # Import here to avoid circular imports
    from Database import get_all_categories
    categories = get_all_categories()
    
    get_cache().set(cache_key, categories, ttl)
    return categories

def cache_tags(ttl: int = 3600):
    """Cache tags data"""
    cache_key = make_cache_key("tags", "all")
    
    cached_data = get_cache().get(cache_key)
    if cached_data is not None:
        return cached_data
    
    # Import here to avoid circular imports
    from Database import get_all_tags
    tags = get_all_tags()
    
    get_cache().set(cache_key, tags, ttl)
    return tags

def cache_user_books(user_id: int, ttl: int = 1800):
    """Cache user books data"""
    cache_key = cache_key_for_user(user_id, "books")
    
    cached_data = get_cache().get(cache_key)
    if cached_data is not None:
        return cached_data
    
    # Import here to avoid circular imports
    from Database import get_books_with_details
    books = get_books_with_details(user_id)
    
    get_cache().set(cache_key, books, ttl)
    return books

def invalidate_user_cache(user_id: int):
    """Invalidate all cache entries for a specific user"""
    invalidate_cache_pattern(f"user:{user_id}")

def invalidate_book_cache(book_id: int):
    """Invalidate all cache entries for a specific book"""
    invalidate_cache_pattern(f"book:{book_id}")

def invalidate_categories_cache():
    """Invalidate categories cache"""
    get_cache().delete(make_cache_key("categories", "all"))

def invalidate_tags_cache():
    """Invalidate tags cache"""
    get_cache().delete(make_cache_key("tags", "all"))

# Cache warming functions
def warm_cache():
    """Pre-populate cache with frequently accessed data"""
    try:
        logger.info("Starting cache warming...")
        
        # Warm categories and tags
        cache_categories()
        cache_tags()
        
        logger.info("Cache warming completed")
    except Exception as e:
        logger.error(f"Cache warming failed: {e}")

# Cache health check
def cache_health_check() -> Dict[str, Any]:
    """Check cache health and return status"""
    try:
        cache_instance = get_cache()
        
        # Test basic operations
        test_key = "health_check_test"
        test_value = {"timestamp": time.time()}
        
        # Test set
        set_success = cache_instance.set(test_key, test_value, 60)
        
        # Test get
        retrieved_value = cache_instance.get(test_key)
        get_success = retrieved_value == test_value
        
        # Test delete
        delete_success = cache_instance.delete(test_key)
        
        # Get stats
        stats = cache_instance.get_stats()
        
        return {
            "status": "healthy" if (set_success and get_success and delete_success) else "unhealthy",
            "operations": {
                "set": set_success,
                "get": get_success,
                "delete": delete_success
            },
            "stats": stats
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "stats": {}
        }


# ============================================================================
# Summary Result Caching - Task 2 (integrate-technical-parts-fast-summarization)
# Requirements: Requirement 6
# ============================================================================

def make_summary_cache_key(text: str, length_type: str) -> str:
    """Generate a deterministic SHA-256 cache key for a summary request.

    Args:
        text: The input text to summarize
        length_type: One of 'brief', 'standard', 'detailed'

    Returns:
        Cache key string prefixed with 'summary:'
    """
    raw = f"{text}:{length_type}"
    return "summary:" + hashlib.sha256(raw.encode()).hexdigest()


def cache_summary_result(text: str, length_type: str, result: dict, ttl: int = 3600) -> bool:
    """Store a summary result in the cache.

    Args:
        text: The input text that was summarized
        length_type: One of 'brief', 'standard', 'detailed'
        result: The complete result dict (summary, word_count, length_type, mindmap)
        ttl: Time to live in seconds (default 3600)

    Returns:
        True if stored successfully, False otherwise
    """
    key = make_summary_cache_key(text, length_type)
    return get_cache().set(key, result, ttl)


def get_cached_summary(text: str, length_type: str) -> Optional[dict]:
    """Retrieve a cached summary result.

    Args:
        text: The input text to look up
        length_type: One of 'brief', 'standard', 'detailed'

    Returns:
        The cached result dict, or None if not found
    """
    key = make_summary_cache_key(text, length_type)
    return get_cache().get(key)
