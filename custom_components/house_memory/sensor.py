"""Sensor platform for House Memory."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTR_STATUS, ATTR_SUMMARY, ATTR_UPDATED, DOMAIN


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the House Memory sensor."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([HouseMemorySensor(coordinator, entry)])


class HouseMemorySensor(CoordinatorEntity, SensorEntity):
    """A sensor containing the current house memory summary."""

    _attr_has_entity_name = True
    _attr_name = "Summary"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_summary"

    @property
    def native_value(self) -> str:
        """Return the memory load status."""
        return self.coordinator.data.get(ATTR_STATUS, "unknown")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return summarized memory as attributes."""
        data = self.coordinator.data or {}
        return {
            ATTR_SUMMARY: data.get(ATTR_SUMMARY, ""),
            "house": data.get("house", ""),
            "people": data.get("people", {}),
            "shared_preferences": data.get("shared_preferences", ""),
            "recent_memories": data.get("recent_memories", ""),
            ATTR_UPDATED: data.get(ATTR_UPDATED, ""),
        }
