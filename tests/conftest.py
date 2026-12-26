"""A CookPal server as far as the integration talks to it."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.cookpal.const import CONF_LISTS, DOMAIN

URL = "https://cookpal.test"
API = f"{URL}/api/v1"
KEY = "cpk_secret"
ACCOUNT_ID = 7
OWN_LIST = 11
HOUSEHOLD_LIST = 12

LISTS = [
    {"id": OWN_LIST, "name": None, "defaultList": True, "householdId": None, "householdName": None, "version": 2},
    {
        "id": HOUSEHOLD_LIST,
        "name": None,
        "defaultList": True,
        "householdId": "h1",
        "householdName": "Familie",
        "version": 0,
    },
]


def item(item_id: str, name: str, **fields: Any) -> dict[str, Any]:
    """An item as the server sends it."""
    return {
        "id": item_id,
        "name": name,
        "spec": None,
        "aisle": "OTHER",
        "status": "ACTIVE",
        "boughtAt": None,
        "addedAt": "2026-09-29T10:00:00Z",
        "deleted": False,
        "version": 1,
        **fields,
    }


def mock_server(
    aioclient_mock: AiohttpClientMocker,
    *,
    url: str = URL,
    account_id: int = ACCOUNT_ID,
    scopes: tuple[str, ...] = ("shopping:read", "shopping:write"),
    items: list[dict[str, Any]] | None = None,
    api_keys_enabled: bool = True,
) -> None:
    """Answers every call the integration makes, with the own list holding the given items."""
    api = f"{url}/api/v1"
    aioclient_mock.get(f"{api}/instance", json={"apiKeysEnabled": api_keys_enabled})
    aioclient_mock.get(
        f"{api}/api-keys/current",
        json={"id": 1, "name": "Home Assistant", "scopes": list(scopes), "accountId": account_id, "owner": "Anna"},
    )
    aioclient_mock.get(f"{api}/shopping/lists", json=LISTS)
    aioclient_mock.get(f"{api}/shopping/vocabulary", json={"tiles": [], "unitWords": ["kg", "l", "g"]})
    changes = {"version": 2, "full": True, "items": items or []}
    aioclient_mock.get(f"{api}/shopping/lists/{OWN_LIST}/changes", json=changes)
    aioclient_mock.get(f"{api}/shopping/lists/{HOUSEHOLD_LIST}/changes", json={"version": 0, "full": True, "items": []})
    aioclient_mock.post(f"{api}/shopping/lists/{OWN_LIST}/ops", json={"version": 3, "full": False, "items": []})


@pytest.fixture
def config_entry() -> MockConfigEntry:
    """An entry showing the own list."""
    return MockConfigEntry(
        domain=DOMAIN,
        version=2,
        title="CookPal (Anna)",
        unique_id=f"{URL}#{ACCOUNT_ID}",
        data={"url": URL, "api_key": KEY},
        options={CONF_LISTS: [str(OWN_LIST)]},
    )
