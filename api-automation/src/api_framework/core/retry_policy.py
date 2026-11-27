
import random
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import math


class RetryPolicy:

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1,
        max_delay: float = 30
    ):
        if max_retries<0:
            raise ValueError("max reteies can not be negative")
        if not math.isfinite(base_delay) or base_delay <= 0:
            raise ValueError("base_delay must be a positive finite number")
        
        if not math.isfinite(max_delay) or max_delay < base_delay:
            raise ValueError("max_delay must be finite and >= base_delay")
        
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    
    def get_retry_after(self, retry_after: str | None) -> float | None:

        if not retry_after:
            return None

        # Format 1: Retry-After contains seconds
        try:
            delay = float(retry_after)

            if delay >= 0:
                return delay

            return None

        except ValueError:
            pass

        # Format 2: Retry-After contains an HTTP date
        try:
            retry_time = parsedate_to_datetime(retry_after)

            if retry_time.tzinfo is None:
                retry_time = retry_time.replace(tzinfo=timezone.utc)

            current_time = datetime.now(timezone.utc)

            delay = (retry_time - current_time).total_seconds()

            return max(0.0, delay)

        except (TypeError, ValueError, OverflowError):
            return None
    
    
    def get_backoff_delay(self, retry_attempt: int) -> float:

        if retry_attempt < 1:
            raise ValueError("Retry attempt must be at least 1")

        exponential_delay = min(
            self.base_delay * (2 ** (retry_attempt - 1)),
            self.max_delay
        )

        half_delay = exponential_delay / 2

        jitter = random.uniform(0, half_delay)

        return half_delay + jitter

