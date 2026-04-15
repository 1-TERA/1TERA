import redis
import time
from config import Config
from core.logger import log

class OTPManager:
    _memory_cache = {}
    _redis_client = None

    @classmethod
    def _get_redis(cls):
        if cls._redis_client is None and Config.REDIS_URL:
            try:
                cls._redis_client = redis.from_url(Config.REDIS_URL)
            except Exception as e:
                log.error(f"Error connecting to Redis: {e}")
        return cls._redis_client

    @classmethod
    def store_otp(cls, key, otp):
        """Store OTP with expiration"""
        expiration_seconds = Config.OTP_EXPIRATION_MINUTES * 60
        
        if Config.ENVIRONMENT == 'production':
            r = cls._get_redis()
            if r:
                r.setex(f"otp:{key}", expiration_seconds, otp)
                return True
            else:
                # Fallback to memory if Redis fails in prod (or log error)
                log.warning("Warning: Redis unavailable, handling OTP in memory")
        
        # In-memory storage (Development or fallback)
        expiry_time = time.time() + expiration_seconds
        cls._memory_cache[key] = {
            'otp': otp,
            'expiry': expiry_time
        }
        
        # Cleanup expired keys in memory (basic implementation)
        cls._cleanup_memory()
        return True

    @classmethod
    def verify_otp(cls, key, otp):
        """Verify OTP and delete if valid"""
        if not key or not otp:
            return False

        if Config.ENVIRONMENT == 'production':
            r = cls._get_redis()
            if r:
                stored = r.get(f"otp:{key}")
                if stored and stored.decode('utf-8') == otp:
                    r.delete(f"otp:{key}")
                    return True
                return False

        # In-memory verification
        data = cls._memory_cache.get(key)
        if data:
            if time.time() > data['expiry']:
                del cls._memory_cache[key]
                return False
            
            if data['otp'] == otp:
                del cls._memory_cache[key]
                return True
        
        return False

    @classmethod
    def _cleanup_memory(cls):
        """Remove expired keys from memory"""
        now = time.time()
        keys_to_remove = [k for k, v in cls._memory_cache.items() if now > v['expiry']]
        for k in keys_to_remove:
            del cls._memory_cache[k]
