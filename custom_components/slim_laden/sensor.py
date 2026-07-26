"""Sensoren die per apparaat tonen wat Slim Laden beslist en waarom."""

from __future__ import annotations

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    entities = [
        SlimLadenStatusSensor(coordinator, entry, dev.name)
        for dev in coordinator.devices
    ]
    async_add_entities(entities)


class SlimLadenStatusSensor(CoordinatorEntity, SensorEntity):
    """Toont voor één apparaat de huidige beslissing (zon/goedkoop/wachten...)."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, device_name: str) -> None:
        super().__init__(coordinator)
        self._device_name = device_name
        self._attr_unique_id = f"{entry.entry_id}_{device_name}_status"
        self._attr_name = f"{device_name} status"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Slim Laden",
            manufacturer="Slim Laden",
        )

    @property
    def native_value(self):
        dec = (self.coordinator.data or {}).get(self._device_name)
        return dec.reason if dec else None

    @property
    def extra_state_attributes(self):
        dec = (self.coordinator.data or {}).get(self._device_name)
        if not dec:
            return {}
        attrs = {
            "moet_draaien": dec.should_run,
            "uren_nodig": dec.hours_needed,
            "toelichting": dec.detail,
        }
        if dec.assigned_power is not None:
            attrs["toegewezen_vermogen_w"] = round(dec.assigned_power)
        if dec.set_current is not None:
            attrs["laadstroom_a"] = dec.set_current
        # Deadline-info zodat de kaart een tijdkiezer kan tonen.
        dev = next(
            (d for d in self.coordinator.devices if d.name == self._device_name),
            None,
        )
        if dev is not None:
            if dev.deadline_entity:
                attrs["deadline_helper"] = dev.deadline_entity
            if dev.deadline:
                attrs["deadline"] = dev.deadline
        return attrs

    @property
    def icon(self):
        dec = (self.coordinator.data or {}).get(self._device_name)
        if not dec:
            return "mdi:help-circle-outline"
        return {
            "zon": "mdi:solar-power",
            "goedkoop_net": "mdi:cash-clock",
            "deadline_nadert": "mdi:alarm",
            "wachten": "mdi:pause-circle-outline",
            "klaar": "mdi:check-circle-outline",
            "geen_vraag": "mdi:sleep",
            "aansluiting_vol": "mdi:transmission-tower-off",
        }.get(dec.reason, "mdi:flash")
