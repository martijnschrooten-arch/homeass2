"""Een verstelbare deadline-tijd per apparaat.

De integratie maakt zelf per apparaat een time-entiteit aan. Die verschijnt
op het dashboard en in de kaart, onthoudt zijn stand over herstarts, en wordt
door de coordinator gelezen als de uiterste tijd waarop het apparaat klaar
moet zijn.
"""

from __future__ import annotations

from datetime import time as dt_time

from homeassistant.components.time import TimeEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN


def _parse_hhmm(text: str | None) -> dt_time:
    """Zet 'uu:mm' om naar een time. Faalt veilig naar 07:00."""
    if text:
        try:
            hh, mm = (int(x) for x in text.split(":")[:2])
            return dt_time(hour=hh, minute=mm)
        except (ValueError, TypeError):
            pass
    return dt_time(hour=7, minute=0)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for dev in coordinator.devices:
        entities.append(
            SlimLadenDeadlineTime(coordinator, entry, dev.name, dev.deadline)
        )
        # Tweede knop: 'niet eerder dan'. Alleen als het apparaat er een heeft.
        entities.append(
            SlimLadenStartAfterTime(coordinator, entry, dev.name, dev.start_after)
        )
    async_add_entities(entities)


class SlimLadenDeadlineTime(TimeEntity, RestoreEntity):
    """Verstelbare 'klaar vóór'-tijd voor één apparaat."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:clock-end"

    def __init__(self, coordinator, entry, device_name: str, default: str | None) -> None:
        self._coordinator = coordinator
        self._device_name = device_name
        self._attr_unique_id = f"{entry.entry_id}_{device_name}_deadline"
        self._attr_name = f"{device_name} klaar vóór"
        self._attr_native_value = _parse_hhmm(default)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Slim Laden",
            manufacturer="Slim Laden",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in (None, "unknown", "unavailable"):
            self._attr_native_value = _parse_hhmm(last.state)
        # Geef de begintijd meteen door aan de coordinator.
        self._push_to_coordinator()

    def _push_to_coordinator(self) -> None:
        if self._attr_native_value is not None:
            hhmm = self._attr_native_value.strftime("%H:%M")
            self._coordinator.set_device_deadline(self._device_name, hhmm)

    async def async_set_value(self, value: dt_time) -> None:
        self._attr_native_value = value
        self._push_to_coordinator()
        self.async_write_ha_state()
        # Direct herrekenen zodat de nieuwe tijd meteen effect heeft.
        await self._coordinator.async_request_refresh()


class SlimLadenStartAfterTime(TimeEntity, RestoreEntity):
    """Verstelbare 'niet eerder dan'-tijd voor één apparaat.

    Vóór deze tijd draait het apparaat niet, tenzij de deadline al dringt.
    Op 00:00 betekent: geen beperking (mag altijd starten).
    """

    _attr_has_entity_name = True
    _attr_icon = "mdi:clock-start"

    def __init__(self, coordinator, entry, device_name: str, default: str | None) -> None:
        self._coordinator = coordinator
        self._device_name = device_name
        self._attr_unique_id = f"{entry.entry_id}_{device_name}_start_after"
        self._attr_name = f"{device_name} niet eerder dan"
        self._attr_native_value = _parse_hhmm(default) if default else dt_time(0, 0)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Slim Laden",
            manufacturer="Slim Laden",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None and last.state not in (None, "unknown", "unavailable"):
            self._attr_native_value = _parse_hhmm(last.state)
        self._push_to_coordinator()

    def _push_to_coordinator(self) -> None:
        if self._attr_native_value is not None:
            hhmm = self._attr_native_value.strftime("%H:%M")
            # 00:00 = geen beperking.
            self._coordinator.set_device_start_after(
                self._device_name, None if hhmm == "00:00" else hhmm
            )

    async def async_set_value(self, value: dt_time) -> None:
        self._attr_native_value = value
        self._push_to_coordinator()
        self.async_write_ha_state()
        await self._coordinator.async_request_refresh()
