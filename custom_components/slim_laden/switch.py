"""Een hoofdschakelaar om Slim Laden in zijn geheel aan of uit te zetten."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([SlimLadenMasterSwitch(coordinator, entry)])


class SlimLadenMasterSwitch(SwitchEntity, RestoreEntity):
    """Aan = Slim Laden stuurt apparaten. Uit = handmatige controle."""

    _attr_has_entity_name = True
    _attr_name = "Actief"
    _attr_icon = "mdi:home-lightning-bolt"

    def __init__(self, coordinator, entry) -> None:
        self._coordinator = coordinator
        self._attr_unique_id = f"{entry.entry_id}_master"
        self._attr_is_on = True
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Slim Laden",
            manufacturer="Slim Laden",
        )

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            self._attr_is_on = last.state == "on"
        # Koppel de stand aan de coordinator zodat die weet of hij mag sturen.
        self._coordinator.active = self._attr_is_on

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self._coordinator.active = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self._coordinator.active = False
        self.async_write_ha_state()
