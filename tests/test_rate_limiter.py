"""Tests for the token-bucket RateLimiter in rate_limiter.py.

Timing-sensitive by nature (this is a rate limiter), so tests pick
capacities/rates that keep real wall-clock waits well under a second while
still exercising the real asyncio.sleep()-based waiting path -- not mocking
time.monotonic()/asyncio.sleep() away, since the whole point is to verify
the real blocking behavior.
"""
from __future__ import annotations

import asyncio
import time

import pytest

pytestmark = pytest.mark.asyncio


async def test_acquire_succeeds_immediately_when_tokens_available(make_rate_limiter):
    limiter = make_rate_limiter(capacity=5.0, refill_rate_per_sec=1.0)

    start = time.monotonic()
    await limiter.async_acquire(cost=1.0)
    elapsed = time.monotonic() - start

    assert elapsed < 0.05


async def test_acquire_deducts_tokens_from_the_shared_budget(make_rate_limiter):
    # Fast refill so any waiting in this test is sub-second, but slow enough
    # that draining the full capacity in one go is observable.
    limiter = make_rate_limiter(capacity=2.0, refill_rate_per_sec=100.0)

    await limiter.async_acquire(cost=2.0)  # drains the bucket to ~0

    start = time.monotonic()
    await limiter.async_acquire(cost=2.0)  # must wait for a fresh refill
    elapsed = time.monotonic() - start

    # Waiting for 2 tokens at 100/sec is ~0.02s -- assert it actually waited
    # (budget wasn't magically still full) without being flaky on shared CI.
    assert elapsed >= 0.015
    assert elapsed < 0.5


async def test_acquire_raises_rate_limiter_timeout_when_budget_cannot_refill_in_time(
    make_rate_limiter, rate_limiter_module
):
    # Capacity is fully drained and refills far too slowly to satisfy the
    # requested cost within the timeout given.
    limiter = make_rate_limiter(capacity=1.0, refill_rate_per_sec=0.001)
    await limiter.async_acquire(cost=1.0)  # empty the bucket

    with pytest.raises(rate_limiter_module.RateLimiterTimeout):
        await limiter.async_acquire(cost=1.0, timeout=0.05)


async def test_rate_limiter_timeout_is_a_rate_limited_error(rate_limiter_module, platform_exceptions_module):
    # Documented contract: RateLimiterTimeout must be a RateLimitedError so
    # existing `except (RateLimitedError, ...)` call sites already catch it.
    assert issubclass(rate_limiter_module.RateLimiterTimeout, platform_exceptions_module.RateLimitedError)


async def test_notify_rate_limited_zeroes_the_local_budget(make_rate_limiter):
    limiter = make_rate_limiter(capacity=5.0, refill_rate_per_sec=1000.0)

    limiter.notify_rate_limited(retry_after=None)

    assert limiter._tokens == 0.0
    assert limiter._blocked_until is None


async def test_notify_rate_limited_blocks_acquire_until_retry_after_elapses(make_rate_limiter):
    # Capacity/rate generous enough that, absent the server-imposed block,
    # tokens would be available immediately -- proves _blocked_until (not
    # the token math) is what's gating the wait here.
    limiter = make_rate_limiter(capacity=5.0, refill_rate_per_sec=1000.0)

    retry_after = 0.08
    limiter.notify_rate_limited(retry_after=retry_after)

    start = time.monotonic()
    await limiter.async_acquire(cost=1.0)
    elapsed = time.monotonic() - start

    assert elapsed >= retry_after * 0.8
    assert elapsed < retry_after + 0.5


async def test_acquire_resumes_normal_refill_accounting_after_block_lapses(make_rate_limiter):
    limiter = make_rate_limiter(capacity=5.0, refill_rate_per_sec=1000.0)
    limiter.notify_rate_limited(retry_after=0.03)

    await limiter.async_acquire(cost=1.0)  # waits out the block, then succeeds

    # The block should be cleared and refill accounting should have resumed
    # from the moment the block lapsed, not been left stuck/negative.
    assert limiter._blocked_until is None
    assert limiter._tokens >= 0.0


async def test_notify_rate_limited_without_retry_after_does_not_set_a_block(make_rate_limiter):
    limiter = make_rate_limiter(capacity=5.0, refill_rate_per_sec=1000.0)

    limiter.notify_rate_limited(retry_after=None)

    start = time.monotonic()
    await limiter.async_acquire(cost=0.001)  # tiny cost, refills near-instantly at this rate
    elapsed = time.monotonic() - start

    assert elapsed < 0.05


async def test_concurrent_acquires_do_not_oversubscribe_the_budget(make_rate_limiter):
    """The lock is only held across the bookkeeping, not the wait -- confirm
    concurrent callers still can't collectively spend more than capacity.

    Refill rate is deliberately slow so the (real, not mocked) refill that
    happens over the microseconds this test takes to run can't meaningfully
    pad the budget and mask oversubscription.
    """
    limiter = make_rate_limiter(capacity=3.0, refill_rate_per_sec=1.0)

    results = await asyncio.gather(
        *(limiter.async_acquire(cost=1.0, timeout=1.0) for _ in range(3))
    )

    assert results == [None, None, None]
    # 3 acquires of cost 1 against a capacity of 3 should exactly drain the
    # bucket, modulo a negligible amount of refill during the gather itself.
    assert limiter._tokens < 0.01
