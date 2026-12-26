"""Entries stored by earlier versions."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar, device_registry as dr, entity_registry as er
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.test_util.aiohttp import AiohttpClientMocker

from custom_components.cookpal.const import DOMAIN

from .conftest import ACCOUNT_ID, OWN_LIST, URL, mock_server


async def test_migration_keeps_customized_entities_and_devices(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker, config_entry: MockConfigEntry
) -> None:
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, version=1)
    mock_server(aioclient_mock)
    kitchen = ar.async_get(hass).async_create("Kitchen")
    devices = dr.async_get(hass)
    old_device = devices.async_get_or_create(
        config_entry_id=config_entry.entry_id, identifiers={(DOMAIN, f"{URL}#{ACCOUNT_ID}")}
    )
    devices.async_update_device(old_device.id, area_id=kitchen.id, name_by_user="Our shopping")
    entities = er.async_get(hass)
    old_entity = entities.async_get_or_create(
        "todo", DOMAIN, f"{URL}#{ACCOUNT_ID}_{OWN_LIST}", config_entry=config_entry, device_id=old_device.id
    )
    entities.async_update_entity(
        old_entity.entity_id, new_entity_id="todo.groceries", name="Groceries", area_id=kitchen.id
    )

    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()

    assert config_entry.version == 2
    assert config_entry.unique_id == f"{URL}#{ACCOUNT_ID}"
    [entity] = er.async_entries_for_config_entry(entities, config_entry.entry_id)
    assert (entity.id, entity.unique_id) == (old_entity.id, f"{config_entry.entry_id}_{OWN_LIST}")
    assert (entity.entity_id, entity.name, entity.area_id) == ("todo.groceries", "Groceries", kitchen.id)
    [device] = dr.async_entries_for_config_entry(devices, config_entry.entry_id)
    assert (device.id, device.identifiers) == (old_device.id, {(DOMAIN, config_entry.entry_id)})
    assert (device.name_by_user, device.area_id) == ("Our shopping", kitchen.id)

    assert await hass.config_entries.async_reload(config_entry.entry_id)
    await hass.async_block_till_done()

    assert er.async_entries_for_config_entry(entities, config_entry.entry_id) == [entity]
    assert dr.async_entries_for_config_entry(devices, config_entry.entry_id) == [device]


async def test_refuses_an_entry_of_a_newer_version(hass: HomeAssistant, config_entry: MockConfigEntry) -> None:
    config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(config_entry, version=3)

    assert not await hass.config_entries.async_setup(config_entry.entry_id)

    assert config_entry.state is ConfigEntryState.MIGRATION_ERROR
