"""Config flow for House Memory."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME

from .const import CONF_MEMORY_FILE, DEFAULT_MEMORY_FILE, DOMAIN


class HouseMemoryConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for House Memory."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        """Create the integration from the UI."""
        errors: dict[str, str] = {}

        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=user_input[CONF_NAME],
                data={CONF_MEMORY_FILE: user_input[CONF_MEMORY_FILE]},
            )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="House Memory"): str,
                vol.Required(CONF_MEMORY_FILE, default=DEFAULT_MEMORY_FILE): str,
            }
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    async def async_step_import(self, import_config: dict[str, Any]):
        """Import configuration from YAML."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=import_config.get(CONF_NAME, "House Memory"),
            data={CONF_MEMORY_FILE: import_config.get(CONF_MEMORY_FILE, DEFAULT_MEMORY_FILE)},
        )
