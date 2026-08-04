"""Tests for SteamClient's HTTP handling in steam_client.py.

Covers the three response shapes `_get()` is documented to special-case:
a normal 200 with a well-formed body, an HTTP 429 (rate limited), and a
malformed/truncated JSON body -- using a hand-rolled fake aiohttp session
(see tests/conftest.py) rather than a real network call or a real
aiohttp.ClientSession, since SteamClient only ever calls `.get(...)` on it.
"""
from __future__ import annotations

import json

import pytest

pytestmark = pytest.mark.asyncio


@pytest.fixture
def build_client(steam_client_module, rate_limiter_module, fake_aiohttp_session):
    """Factory: build a SteamClient wired to a fake session returning the
    given fake response, with a rate limiter generous enough to never
    itself introduce waiting in these tests."""

    def _build(response):
        limiter = rate_limiter_module.RateLimiter(capacity=10.0, refill_rate_per_sec=1000.0, name="steam-test")
        session = fake_aiohttp_session(response)
        client = steam_client_module.SteamClient(session, "TEST_API_KEY", limiter)
        return client, session

    return _build


async def test_async_get_owned_games_success(build_client, fake_aiohttp_response):
    payload = {
        "response": {
            "games": [
                {"appid": 440, "name": "Team Fortress 2", "playtime_forever": 123},
                {"appid": 570, "name": "Dota 2", "playtime_forever": 456},
            ]
        }
    }
    client, session = build_client(fake_aiohttp_response(status=200, json_data=payload))

    games = await client.async_get_owned_games("76561198000000000")

    assert games == payload["response"]["games"]
    # Sanity-check the request actually went where/how we expect.
    assert len(session.calls) == 1
    assert session.calls[0]["url"].endswith("IPlayerService/GetOwnedGames/v1/")
    assert session.calls[0]["params"]["key"] == "TEST_API_KEY"
    assert session.calls[0]["params"]["steamid"] == "76561198000000000"


async def test_async_get_owned_games_private_game_details_raises(build_client, fake_aiohttp_response, steam_client_module):
    # Steam's "Game details" privacy toggle: 200 OK, but no `games` key.
    client, _ = build_client(fake_aiohttp_response(status=200, json_data={"response": {}}))

    with pytest.raises(steam_client_module.GameDetailsPrivateError):
        await client.async_get_owned_games("76561198000000000")


async def test_get_raises_rate_limited_error_on_http_429(build_client, fake_aiohttp_response, steam_client_module):
    client, _ = build_client(fake_aiohttp_response(status=429))

    with pytest.raises(steam_client_module.RateLimitedError):
        await client.async_get_owned_games("76561198000000000")


async def test_get_raises_malformed_response_error_on_bad_json(build_client, fake_aiohttp_response, steam_client_module):
    truncated_json_error = json.JSONDecodeError("Expecting value", doc="", pos=0)
    client, _ = build_client(fake_aiohttp_response(status=200, json_exc=truncated_json_error))

    with pytest.raises(steam_client_module.MalformedResponseError):
        await client.async_get_owned_games("76561198000000000")


async def test_get_raises_auth_error_on_401(build_client, fake_aiohttp_response, steam_client_module):
    client, _ = build_client(fake_aiohttp_response(status=401))

    with pytest.raises(steam_client_module.AuthError):
        await client.async_get_owned_games("76561198000000000")


async def test_get_player_achievements_treats_401_as_no_data_not_auth_error(
    build_client, fake_aiohttp_response, steam_client_module
):
    """Documented, deliberate behavior: GetPlayerAchievements' 401/403 means
    "no achievement data available for this account" (Steam's per-account
    achievement-data restriction), not a broken API key -- so it must be
    swallowed into an empty list rather than raising AuthError."""
    client, _ = build_client(fake_aiohttp_response(status=401))

    achievements = await client.async_get_player_achievements("76561198000000000", 440)

    assert achievements == []


async def test_async_get_appdetails_never_raises_on_bad_json(build_client, fake_aiohttp_response):
    """Documented contract: a rating lookup failing should never be louder
    than "no native rating available" -- malformed JSON must return None,
    not propagate."""
    client, _ = build_client(fake_aiohttp_response(status=200, json_exc=ValueError("bad json")))

    result = await client.async_get_appdetails(440)

    assert result is None


async def test_async_get_appdetails_success(build_client, fake_aiohttp_response):
    payload = {
        "440": {
            "success": True,
            "data": {
                "ratings": {"esrb": {"rating": "t"}},
                "content_descriptors": {"ids": [1, 2]},
                "required_age": 13,
            },
        }
    }
    client, _ = build_client(fake_aiohttp_response(status=200, json_data=payload))

    result = await client.async_get_appdetails(440)

    assert result == {
        "ratings": {"esrb": {"rating": "t"}},
        "content_descriptors": {"ids": [1, 2]},
        "required_age": 13,
    }
