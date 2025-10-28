"""
Caching utilities for the application
Supports memory, Redis, and file-based caching
"""
import json
import pickle
import time
import hashlib
from typing import Any, Optional, Dict
from datetime import datetime, timedelta
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

class CacheManager:
    """Unified cache manager supporting different backends"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.enabled = config.get('enabled', True)
        self.ttl = config.get('ttl', 3600)  # Default 1 hour
        self.cache_type = config.get('type', 'memory')
        
        # Initialize backend
        if self.cache_type == 'redis':
            self._init_redis()
        elif self.cache_type == 'file':
            self._init_file_cache()
        else:
            self._init_memory_cache()
    
    def _init_memory_cache(self):
        """Initialize in-memory cache"""
        self.memory_cache = {}
        logger.info("Initialized memory cache")
    
    def _init_redis(self):
        """Initialize Redis cache"""
        try:
            import redis
            redis_url = self.config.get('redis_url') or 'redis://localhost:6379/0'
            self.redis_client = redis.from_url(redis_url)
            # Test connection
            self.redis_client.ping()
            logger.info("Initialized Redis cache")
        except Exception as e:
            logger.warning(f"Failed to initialize Redis cache: {e}. Falling back to memory cache.")
            self.cache_type = 'memory'
            self._init_memory_cache()
    
    def _init_file_cache(self):
        """Initialize file-based cache"""
        self.cache_dir = Path(self.config.get('cache_dir', 'data/cache'))
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"Initialized file cache at {self.cache_dir}")
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.enabled:
            return None
        
        try:
            if self.cache_type == 'redis':
                return self._get_redis(key)
            elif self.cache_type == 'file':
                return self._get_file(key)
            else:
                return self._get_memory(key)
        except Exception as e:
            logger.warning(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """Set value in cache"""
        if not self.enabled:
            return False
        
        cache_ttl = ttl or self.ttl
        
        try:
            if self.cache_type == 'redis':
                return self._set_redis(key, value, cache_ttl)
            elif self.cache_type == 'file':
                return self._set_file(key, value, cache_ttl)
            else:
                return self._set_memory(key, value, cache_ttl)
        except Exception as e:
            logger.warning(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete value from cache"""
        if not self.enabled:
            return False
        
        try:
            if self.cache_type == 'redis':
                return self._delete_redis(key)
            elif self.cache_type == 'file':
                return self._delete_file(key)
            else:
                return self._delete_memory(key)
        except Exception as e:
            logger.warning(f"Cache delete error for key {key}: {e}")
            return False
    
    def clear(self) -> bool:
        """Clear all cache"""
        try:
            if self.cache_type == 'redis':
                return self._clear_redis()
            elif self.cache_type == 'file':
                return self._clear_file()
            else:
                return self._clear_memory()
        except Exception as e:
            logger.warning(f"Cache clear error: {e}")
            return False
    
    def _get_memory(self, key: str) -> Optional[Any]:
        """Get from memory cache"""
        if key in self.memory_cache:
            value, expires_at = self.memory_cache[key]
            if datetime.now() < expires_at:
                return value
            else:
                del self.memory_cache[key]
        return None
    
    def _set_memory(self, key: str, value: Any, ttl: int) -> bool:
        """Set in memory cache"""
        expires_at = datetime.now() + timedelta(seconds=ttl)
        self.memory_cache[key] = (value, expires_at)
        return True
    
    def _delete_memory(self, key: str) -> bool:
        """Delete from memory cache"""
        if key in self.memory_cache:
            del self.memory_cache[key]
            return True
        return False
    
    def _clear_memory(self) -> bool:
        """Clear memory cache"""
        self.memory_cache.clear()
        return True
    
    def _get_redis(self, key: str) -> Optional[Any]:
        """Get from Redis cache"""
        value = self.redis_client.get(key)
        if value:
            return pickle.loads(value)
        return None
    
    def _set_redis(self, key: str, value: Any, ttl: int) -> bool:
        """Set in Redis cache"""
        serialized_value = pickle.dumps(value)
        self.redis_client.setex(key, ttl, serialized_value)
        return True
    
    def _delete_redis(self, key: str) -> bool:
        """Delete from Redis cache"""
        return bool(self.redis_client.delete(key))
    
    def _clear_redis(self) -> bool:
        """Clear Redis cache"""
        self.redis_client.flushdb()
        return True
    
    def _get_file(self, key: str) -> Optional[Any]:
        """Get from file cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.cache"
        
        if cache_file.exists():
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                
                if datetime.now() < cached_data['expires_at']:
                    return cached_data['value']
                else:
                    cache_file.unlink()  # Delete expired file
            except Exception as e:
                logger.warning(f"Error reading cache file {cache_file}: {e}")
                cache_file.unlink(missing_ok=True)
        
        return None
    
    def _set_file(self, key: str, value: Any, ttl: int) -> bool:
        """Set in file cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.cache"
        expires_at = datetime.now() + timedelta(seconds=ttl)
        
        cached_data = {
            'value': value,
            'expires_at': expires_at,
            'created_at': datetime.now()
        }
        
        try:
            with open(cache_file, 'wb') as f:
                pickle.dump(cached_data, f)
            return True
        except Exception as e:
            logger.warning(f"Error writing cache file {cache_file}: {e}")
            return False
    
    def _delete_file(self, key: str) -> bool:
        """Delete from file cache"""
        cache_file = self.cache_dir / f"{self._hash_key(key)}.cache"
        if cache_file.exists():
            cache_file.unlink()
            return True
        return False
    
    def _clear_file(self) -> bool:
        """Clear file cache"""
        for cache_file in self.cache_dir.glob("*.cache"):
            cache_file.unlink()
        return True
    
    def _hash_key(self, key: str) -> str:
        """Create a hash for the cache key (for file names)"""
        return hashlib.md5(key.encode()).hexdigest()

class CachedFunction:
    """Decorator for caching function results"""
    
    def __init__(self, cache_manager: CacheManager, ttl: Optional[int] = None, key_prefix: str = ""):
        self.cache_manager = cache_manager
        self.ttl = ttl
        self.key_prefix = key_prefix
    
    def __call__(self, func):
        def wrapper(*args, **kwargs):
            # Create cache key
            key_parts = [self.key_prefix, func.__name__]
            
            # Add args and kwargs to key
            if args:
                key_parts.append(str(hash(str(args))))
            if kwargs:
                key_parts.append(str(hash(str(sorted(kwargs.items())))))
            
            cache_key = ":".join(filter(None, key_parts))
            
            # Try to get from cache
            cached_result = self.cache_manager.get(cache_key)
            if cached_result is not None:
                return cached_result
            
            # Execute function and cache result
            result = func(*args, **kwargs)
            self.cache_manager.set(cache_key, result, self.ttl)
            
            return result
        
        return wrapper

def cached_function(cache_manager: CacheManager, ttl: Optional[int] = None, key_prefix: str = ""):
    """Decorator factory for caching function results"""
    return CachedFunction(cache_manager, ttl, key_prefix)