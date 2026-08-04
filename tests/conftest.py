"""Shared pytest fixtures for the gaming_status test suite.

Loading strategy
-----------------
custom_components/gaming_status/__init__.py (the real package init) imports
`homeassistant` and `voluptuous`, neither of which is a dependency of the
handful of modules this initial test slice covers (rate_limiter.py,
steam_client.py, platform_exceptions.py, const.py -- verified by reading
their imports). Rather than pull in the full `homeassistant` package (and
pytest-homeassistant-custom-component) just to satisfy an __init__.py that
these tests never touch, `load_gaming_status_module()` below loads each
target module directly from its file, registered under a *stub* parent
package (`custom_components.gaming_status`) whose __path__ points at the
real directory -- so the modules' own `from .foo import bar` relative
imports still resolve to the real sibling files on disk, without ever
executing the real, homeassistant-dependent __init__.py.

If a future test needs to exercise something that genuinely requires a
real `hass` instance (config_flow.py, sensor.py, __init__.py, ...), add
pytest-homeassistant-custom-component then and use its `hass` fixture --
don't retrofit that weight onto this slice.
"""
from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

import pytest

COMPONENT_DIR = Path(__file__).parent.parent / "custom_components" / "gaming_status"
PACKAGE_ROOT = COMPONENT_DIR.parent  # .../custom_components


def _ensure_stub_package(name: str, path: Path) -> types.ModuleType:
    if name in sys.modules:
        return sys.modules[name]
    stub = types.ModuleType(name)
    stub.__path__ = [str(path)]
    sys.modules[name] = stub
    return stub


def load_gaming_status_module(module_name: str) -> types.ModuleType:
    """Import custom_components/gaming_status/<module_name>.py in isolation,
    without executing the real (homeassistant-dependent) package __init__.py.

    Safe to call multiple times / from multiple test modules -- subsequent
    calls for a given module_name return the already-loaded module.
    """
    full_name = f"custom_components.gaming_status.{module_name}"
    if full_name in sys.modules:
        return sys.modules[full_name]

    _ensure_stub_package("custom_components", PACKAGE_ROOT)
    _ensure_stub_package("custom_components.gaming_status", COMPONENT_DIR)

    file_path = COMPONENT_DIR / f"{module_name}.py"
    spec = importlib.util.spec_from_file_location(full_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[full_name] = module
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def rate_limiter_module():
    return load_gaming_status_module("rate_limiter")


@pytest.fixture
def platform_exceptions_module():
    return load_gaming_status_module("platform_exceptions")


@pytest.fixture
def const_module():
    return load_gaming_status_module("const")


@pytest.fixture
def steam_client_module():
    return load_gaming_status_module("steam_client")


@pytest.fixture
def make_rate_limiter(rate_limiter_module):
    """Factory for a RateLimiter with test-friendly defaults."""

    def _make(capacity: float = 5.0, refill_rate_per_sec: float = 1.0, *, name: str = "test"):
        return rate_limiter_module.RateLimiter(capacity, refill_rate_per_sec, name=name)

    return _make


class FakeAiohttpResponse:
    """Minimal stand-in for aiohttp.ClientResponse -- just enough surface
    for steam_client.py's `_get()` (status + async json()), usable as the
    `async with session.get(...) as resp:` context manager directly.
    """

    def __init__(self, *, status: int = 200, json_data=None, json_exc: Exception | None = None):
        self.status = status
        self._json_data = json_data
        self._json_exc = json_exc

    async def json(self, content_type=None):  # noqa: ARG002 - mirrors aiohttp's signature
        if self._json_exc is not None:
            raise self._json_exc
        return self._json_data

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeAiohttpSession:
    """Minimal stand-in for aiohttp.ClientSession -- records every `.get()`
    call and always hands back the single canned response it was built
    with. `.get()` returns the response directly (not a coroutine), mirroring
    aiohttp's real `_RequestContextManager` which is itself directly usable
    with `async with`.
    """

    def __init__(self, response: FakeAiohttpResponse):
        self._response = response
        self.calls: list[dict] = []

    def get(self, url, *, params=None, timeout=None):
        self.calls.append({"url": url, "params": params, "timeout": timeout})
        return self._response


@pytest.fixture
def fake_aiohttp_response():
    return FakeAiohttpResponse


@pytest.fixture
def fake_aiohttp_session():
    return FakeAiohttpSession
