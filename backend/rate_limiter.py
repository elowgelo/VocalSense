from slowapi import Limiter
from slowapi.util import get_remote_address
from config import REDIS_URL

# Use Redis storage when REDIS_URL is configured (multi-worker production safe),
# falling back to in-memory storage for local dev and unit tests.
limiter = Limiter(
    key_func=get_remote_address,
    storage_uri=REDIS_URL if REDIS_URL else None,
)
