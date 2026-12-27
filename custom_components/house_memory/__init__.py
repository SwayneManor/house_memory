"""The House Memory integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME, Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_MEMORY_FILE,
    DEFAULT_MEMORY_FILE,
    DEFAULT_SCAN_INTERVAL_SECONDS,
    DOMAIN,
)
from .memory import HouseMemoryError, HouseMemoryStore

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]

ADD_MEMORY_SCHEMA = vol.Schema(
    {
        vol.Required("text"): cv.string,
        vol.Optional("category"): cv.string,
        vol.Optional("subject"): cv.string,
        vol.Optional("source", default="home_assistant"): cv.string,
        vol.Optional("confidence"): vol.Coerce(float),
    }
)

INITIALIZE_SCHEMA = vol.Schema(
    {
        vol.Optional("house_name"): cv.string,
        vol.Optional("assistant_name"): cv.string,
        vol.Optional("people"): cv.string,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up House Memory from a config entry."""
    memory_file = entry.options.get(
        CONF_MEMORY_FILE,
        entry.data.get(CONF_MEMORY_FILE, DEFAULT_MEMORY_FILE),
    )
    store = HouseMemoryStore(memory_file)

    async def _async_load_memory() -> dict[str, Any]:
        try:
            snapshot = await hass.async_add_executor_job(store.load)
        except HouseMemoryError as err:
            raise UpdateFailed(str(err)) from err
        return snapshot.output

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=_async_load_memory,
        update_interval=timedelta(seconds=DEFAULT_SCAN_INTERVAL_SECONDS),
    )
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator,
        "store": store,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        if not hass.data[DOMAIN]:
            hass.services.async_remove(DOMAIN, "reload")
            hass.services.async_remove(DOMAIN, "read")
            hass.services.async_remove(DOMAIN, "initialize")
            hass.services.async_remove(DOMAIN, "add_memory")
    return unload_ok


def _first_runtime(hass: HomeAssistant) -> dict[str, Any]:
    entries = hass.data.get(DOMAIN, {})
    if not entries:
        raise HouseMemoryError("House Memory is not loaded")
    return next(iter(entries.values()))


def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, "read"):
        return

    async def async_reload(call: ServiceCall) -> None:
        runtime = _first_runtime(hass)
        await runtime["coordinator"].async_request_refresh()

    async def async_read(call: ServiceCall) -> dict[str, Any]:
        runtime = _first_runtime(hass)
        await runtime["coordinator"].async_request_refresh()
        return runtime["coordinator"].data

    async def async_add_memory(call: ServiceCall) -> dict[str, Any]:
        runtime = _first_runtime(hass)
        store: HouseMemoryStore = runtime["store"]
        entry = await hass.async_add_executor_job(
            store.add_memory,
            call.data["text"],
            call.data.get("category"),
            call.data.get("subject"),
            call.data.get("source"),
            call.data.get("confidence"),
        )
        await runtime["coordinator"].async_request_refresh()
        status = "duplicate" if entry.get("duplicate") else "stored"
        return {"status": status, "entry": entry}

    async def async_initialize(call: ServiceCall) -> dict[str, Any]:
        runtime = _first_runtime(hass)
        store: HouseMemoryStore = runtime["store"]
        result = await hass.async_add_executor_job(
            store.initialize_profile,
            call.data.get("house_name"),
            call.data.get("assistant_name"),
            call.data.get("people"),
        )
        await runtime["coordinator"].async_request_refresh()
        return {"status": "initialized", **result}

    hass.services.async_register(DOMAIN, "reload", async_reload)
    hass.services.async_register(
        DOMAIN,
        "read",
        async_read,
        supports_response=SupportsResponse.ONLY,
    )
    hass.services.async_register(
        DOMAIN,
        "initialize",
        async_initialize,
        schema=INITIALIZE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(
        DOMAIN,
        "add_memory",
        async_add_memory,
        schema=ADD_MEMORY_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Set up YAML import for early local use."""
    if DOMAIN not in config:
        return True

    hass.async_create_task(
        hass.config_entries.flow.async_init(
            DOMAIN,
            context={"source": "import"},
            data={
                CONF_NAME: config[DOMAIN].get(CONF_NAME, "House Memory"),
                CONF_MEMORY_FILE: config[DOMAIN].get(CONF_MEMORY_FILE, DEFAULT_MEMORY_FILE),
            },
        )
    )
    return True
