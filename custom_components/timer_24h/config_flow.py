"""Config flow for Timer 24H integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
import homeassistant.helpers.config_validation as cv

from .const import (
    DOMAIN,
    CONF_ENTITIES,
    CONF_HOME_SENSORS,
    CONF_HOME_LOGIC,
    CONF_SLOT_RESOLUTION,
    CONF_CONTROL_MODE,
    CONF_SCHEDULE_MODE,
    CONF_WORKDAYS,
    CONTROL_MODES,
    DEFAULT_NAME,
    DEFAULT_HOME_LOGIC,
    DEFAULT_SLOT_RESOLUTION,
    DEFAULT_CONTROL_MODE,
    DEFAULT_SCHEDULE_MODE,
    DEFAULT_WORKDAYS,
    SCHEDULE_MODES,
    WEEKDAYS,
)

_LOGGER = logging.getLogger(__name__)

SUPPORTED_ENTITY_DOMAINS = [
    "light",
    "switch",
    "fan",
    "climate",
    "media_player",
    "cover",
    "input_boolean",
    "group",
]

SUPPORTED_SENSOR_DOMAINS = [
    "person",
    "device_tracker",
    "binary_sensor",
    "sensor",
    "input_boolean",
]


def _behavior_schema(options: dict[str, Any]) -> dict:
    """Schema fields for entity control and weekday schedules."""
    return {
        vol.Optional(
            CONF_CONTROL_MODE,
            default=options.get(CONF_CONTROL_MODE, DEFAULT_CONTROL_MODE),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(CONTROL_MODES),
                mode=selector.SelectSelectorMode.LIST,
                translation_key=CONF_CONTROL_MODE,
            )
        ),
        vol.Optional(
            CONF_SCHEDULE_MODE,
            default=options.get(CONF_SCHEDULE_MODE, DEFAULT_SCHEDULE_MODE),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(SCHEDULE_MODES),
                mode=selector.SelectSelectorMode.LIST,
                translation_key=CONF_SCHEDULE_MODE,
            )
        ),
        vol.Optional(
            CONF_WORKDAYS,
            default=list(options.get(CONF_WORKDAYS, DEFAULT_WORKDAYS)),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(WEEKDAYS),
                multiple=True,
                mode=selector.SelectSelectorMode.LIST,
                translation_key=CONF_WORKDAYS,
            )
        ),
    }


def _filter_entities(hass: HomeAssistant, domains: list[str]) -> list[str]:
    """Filter entities by domain."""
    entities = []
    for domain in domains:
        entities.extend(
            [
                entity_id
                for entity_id in hass.states.async_entity_ids(domain)
            ]
        )
    return sorted(entities)


class Timer24HConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Timer 24H."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            # Validate name is unique
            await self.async_set_unique_id(user_input[CONF_NAME].lower())
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title=user_input[CONF_NAME],
                data={},
                options=user_input,
            )

        data_schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default=DEFAULT_NAME): cv.string,
                vol.Optional(CONF_ENTITIES, default=[]): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=SUPPORTED_ENTITY_DOMAINS,
                        multiple=True,
                    ),
                ),
                vol.Optional(CONF_HOME_SENSORS, default=[]): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=SUPPORTED_SENSOR_DOMAINS,
                        multiple=True,
                    ),
                ),
                vol.Optional(CONF_HOME_LOGIC, default=DEFAULT_HOME_LOGIC): vol.In(
                    ["OR", "AND"]
                ),
                vol.Optional(
                    CONF_SLOT_RESOLUTION, default=DEFAULT_SLOT_RESOLUTION
                ): vol.In(["15", "30"]),
                **_behavior_schema({}),
            }
        )

        return self.async_show_form(
            step_id="user",
            data_schema=data_schema,
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> Timer24HOptionsFlow:
        """Get the options flow for this handler."""
        return Timer24HOptionsFlow()


class Timer24HOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Timer 24H."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            # Preserve runtime options not shown in this form
            # (time_slots, enabled, entity_settings, etc.)
            new_options = {**self.config_entry.options, **user_input}
            return self.async_create_entry(title="", data=new_options)

        options = self.config_entry.options
        data_schema = vol.Schema(
            {
                vol.Required(
                    CONF_NAME,
                    default=options.get(CONF_NAME, DEFAULT_NAME),
                ): cv.string,
                vol.Optional(
                    CONF_ENTITIES,
                    default=options.get(CONF_ENTITIES, []),
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=SUPPORTED_ENTITY_DOMAINS,
                        multiple=True,
                    ),
                ),
                vol.Optional(
                    CONF_HOME_SENSORS,
                    default=options.get(CONF_HOME_SENSORS, []),
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(
                        domain=SUPPORTED_SENSOR_DOMAINS,
                        multiple=True,
                    ),
                ),
                vol.Optional(
                    CONF_HOME_LOGIC,
                    default=options.get(CONF_HOME_LOGIC, DEFAULT_HOME_LOGIC),
                ): vol.In(["OR", "AND"]),
                vol.Optional(
                    CONF_SLOT_RESOLUTION,
                    default=str(
                        options.get(CONF_SLOT_RESOLUTION, DEFAULT_SLOT_RESOLUTION)
                    ),
                ): vol.In(["15", "30"]),
                **_behavior_schema(options),
            }
        )

        return self.async_show_form(step_id="init", data_schema=data_schema)
