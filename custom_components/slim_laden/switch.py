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
    entities = [SlimLadenMasterSwitch(coordinator, entry)]
    for dev in coordinator.devices:
        entities.append(SlimLadenSearchSwitch(coordinator, entry, dev.name))
    async_add_entities(entities)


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


class SlimLadenSearchSwitch(SwitchEntity, RestoreEntity):
    """Per apparaat: 'mag Slim Laden een goed moment zoeken?'

    Aan  = het apparaat doet mee in de planning.
    Uit  = Slim Laden negeert dit apparaat volledig.
    Met auto_reset springt de knop uit zodra het apparaat klaar is.
    """

    _attr_has_entity_name = True
    _attr_icon = "mdi:magnify-scan"

    def __init__(self, coordinator, entry, device_name: str) -> None:
        self._coordinator = coordinator
        self._device_name = device_name
        self._attr_unique_id = f"{entry.entry_id}_{device_name}_zoeken"
        self._attr_name = f"{device_name} mag zoeken"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Slim Laden",
            manufacturer="Slim Laden",
        )
        self._attr_is_on = True

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        last = await self.async_get_last_state()
        if last is not None:
            self._attr_is_on = last.state == "on"
        # Registreer de stand bij de coordinator.
        self._coordinator.set_device_enabled(self._device_name, self._attr_is_on)
        # Laat de coordinator deze entiteit terugvinden voor auto-reset.
        self._coordinator.register_search_switch(self._device_name, self)

    async def async_turn_on(self, **kwargs) -> None:
        self._attr_is_on = True
        self._coordinator.set_device_enabled(self._device_name, True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        self._attr_is_on = False
        self._coordinator.set_device_enabled(self._device_name, False)
        self.async_write_ha_state()

    def force_off(self) -> None:
        """Door de coordinator aangeroepen bij auto-reset."""
        if self._attr_is_on:
            self._attr_is_on = False
            self._coordinator.set_device_enabled(self._device_name, False)
            self.async_write_ha_state()
