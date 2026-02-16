"""
Retry mechanisms with exponential backoff for robust API interactions.

This module provides decorators and utilities for implementing retry logic
with configurable backoff strategies, jitter, and circuit breaking.
"""

import logging
import random
import time
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from typing import Any, Callable, Optional, Tuple, Type

from .logger import get_logger
from .settings import get_processing_config

logger = get_logger(__name__)


class BackoffStrategy(Enum):
    """Available backoff strategies."""

    EXPONENTIAL = "exponential"
    LINEAR = "linear"
    CONSTANT = "constant"


@dataclass
class RetryConfig:
    """Configuration for retry behavior."""

    max_attempts: int = 3
    initial_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    jitter_range: Tuple[float, float] = (0.8, 1.2)
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    exceptions: Tuple[Type[Exception], ...] = (Exception,)
    logger: Optional[logging.Logger] = None

    @classmethod
    def from_settings(cls) -> "RetryConfig":
        """Create retry config from application settings."""
        config = get_processing_config()
        return cls(max_attempts=config.max_retries, initial_delay=config.retry_delay)


class RetryError(Exception):
    """Raised when all retry attempts are exhausted."""

    def __init__(self, message: str, last_exception: Exception):
        super().__init__(message)
        self.last_exception = last_exception


def calculate_delay(attempt: int, config: RetryConfig) -> float:
    """
    Calculate delay for the given attempt number.

    Args:
        attempt: Current attempt number (0-indexed)
        config: Retry configuration

    Returns:
        Delay in seconds
    """
    if config.backoff_strategy == BackoffStrategy.CONSTANT:
        delay = config.initial_delay
    elif config.backoff_strategy == BackoffStrategy.LINEAR:
        delay = config.initial_delay * (attempt + 1)
    else:  # EXPONENTIAL
        delay = config.initial_delay * (config.exponential_base**attempt)

    # Apply maximum delay cap
    delay = min(delay, config.max_delay)

    # Apply jitter if enabled
    if config.jitter:
        jitter_min, jitter_max = config.jitter_range
        delay *= random.uniform(
            jitter_min, jitter_max
        )  # nosec B311 -- not used for security

    return delay


def retry(
    max_attempts: Optional[int] = None,
    initial_delay: Optional[float] = None,
    max_delay: Optional[float] = None,
    exponential_base: Optional[float] = None,
    jitter: Optional[bool] = None,
    backoff_strategy: Optional[BackoffStrategy] = None,
    exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    on_retry: Optional[Callable[[Exception, int], None]] = None,
) -> Callable:
    """
    Decorator for adding retry logic to functions.

    Args:
        max_attempts: Maximum number of attempts
        initial_delay: Initial delay between retries in seconds
        max_delay: Maximum delay between retries
        exponential_base: Base for exponential backoff
        jitter: Whether to add random jitter to delays
        backoff_strategy: Strategy for calculating delays
        exceptions: Tuple of exceptions to catch and retry
        on_retry: Callback function called on each retry

    Returns:
        Decorated function with retry logic

    Example:
        @retry(max_attempts=3, initial_delay=1.0)
        def fetch_data():
            return requests.get('https://api.example.com/data')
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            # Build configuration
            config = RetryConfig.from_settings()

            # Override with decorator arguments
            if max_attempts is not None:
                config.max_attempts = max_attempts
            if initial_delay is not None:
                config.initial_delay = initial_delay
            if max_delay is not None:
                config.max_delay = max_delay
            if exponential_base is not None:
                config.exponential_base = exponential_base
            if jitter is not None:
                config.jitter = jitter
            if backoff_strategy is not None:
                config.backoff_strategy = backoff_strategy
            if exceptions is not None:
                config.exceptions = exceptions

            config.logger = config.logger or get_logger(func.__module__)

            last_exception = None

            for attempt in range(config.max_attempts):
                try:
                    return func(*args, **kwargs)

                except config.exceptions as e:
                    last_exception = e

                    if attempt == config.max_attempts - 1:
                        # Last attempt failed
                        config.logger.error(
                            f"{func.__name__} failed after {config.max_attempts} attempts: {str(e)}"
                        )
                        break

                    # Calculate delay
                    delay = calculate_delay(attempt, config)

                    config.logger.warning(
                        f"{func.__name__} failed (attempt {attempt + 1}/{config.max_attempts}): {str(e)}. "
                        f"Retrying in {delay:.2f}s..."
                    )

                    # Call retry callback if provided
                    if on_retry:
                        on_retry(e, attempt)

                    # Wait before retry
                    time.sleep(delay)

            # All attempts exhausted
            raise RetryError(
                f"{func.__name__} failed after {config.max_attempts} attempts",
                last_exception,
            )

        return wrapper

    return decorator


class CircuitBreaker:
    """
    Circuit breaker pattern implementation for preventing cascading failures.

    The circuit breaker has three states:
    - CLOSED: Normal operation, requests pass through
    - OPEN: Requests fail immediately without calling the function
    - HALF_OPEN: Allow limited requests to test if service recovered
    """

    class State(Enum):
        CLOSED = "closed"
        OPEN = "open"
        HALF_OPEN = "half_open"

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exception: Type[Exception] = Exception,
        name: Optional[str] = None,
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Time in seconds before attempting recovery
            expected_exception: Exception type to count as failure
            name: Name for logging purposes
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exception = expected_exception
        self.name = name or "CircuitBreaker"

        self._state = self.State.CLOSED
        self._failure_count = 0
        self._last_failure_time = None
        self._logger = get_logger(__name__)

    @property
    def state(self) -> State:
        """Get current circuit breaker state."""
        if self._state == self.State.OPEN:
            if self._should_attempt_reset():
                self._state = self.State.HALF_OPEN
                self._logger.info(f"{self.name}: Entering HALF_OPEN state")
        return self._state

    def _should_attempt_reset(self) -> bool:
        """Check if enough time has passed to attempt reset."""
        return (
            self._last_failure_time
            and time.time() - self._last_failure_time >= self.recovery_timeout
        )

    def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        Call function through circuit breaker.

        Args:
            func: Function to call
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Function result

        Raises:
            Exception: If circuit is open or function fails
        """
        if self.state == self.State.OPEN:
            raise Exception(f"{self.name}: Circuit breaker is OPEN")

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result

        except self.expected_exception:
            self._on_failure()
            raise

    def _on_success(self):
        """Handle successful call."""
        if self._state == self.State.HALF_OPEN:
            self._state = self.State.CLOSED
            self._logger.info(f"{self.name}: Circuit breaker CLOSED")
        self._failure_count = 0
        self._last_failure_time = None

    def _on_failure(self):
        """Handle failed call."""
        self._failure_count += 1
        self._last_failure_time = time.time()

        if self._failure_count >= self.failure_threshold:
            self._state = self.State.OPEN
            self._logger.error(
                f"{self.name}: Circuit breaker OPEN after {self._failure_count} failures"
            )

    def __call__(self, func: Callable) -> Callable:
        """Use as decorator."""

        @wraps(func)
        def wrapper(*args, **kwargs):
            return self.call(func, *args, **kwargs)

        return wrapper


def retry_with_circuit_breaker(
    circuit_breaker: CircuitBreaker, retry_config: Optional[RetryConfig] = None
) -> Callable:
    """
    Combine retry logic with circuit breaker pattern.

    Args:
        circuit_breaker: Circuit breaker instance
        retry_config: Retry configuration (uses defaults if None)

    Returns:
        Decorator function
    """

    def decorator(func: Callable) -> Callable:
        # Apply retry decorator
        retry_func = retry(
            max_attempts=retry_config.max_attempts if retry_config else None,
            initial_delay=retry_config.initial_delay if retry_config else None,
            max_delay=retry_config.max_delay if retry_config else None,
            exponential_base=retry_config.exponential_base if retry_config else None,
            jitter=retry_config.jitter if retry_config else None,
            backoff_strategy=retry_config.backoff_strategy if retry_config else None,
            exceptions=retry_config.exceptions if retry_config else None,
        )(func)

        @wraps(func)
        def wrapper(*args, **kwargs):
            return circuit_breaker.call(retry_func, *args, **kwargs)

        return wrapper

    return decorator
