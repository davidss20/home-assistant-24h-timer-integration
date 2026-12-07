"""DataUpdateCoordinator for Timer 24H integration."""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback, Event
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    CONF_ENTITIES,
    CONF_ENTITY_SETTINGS,
    CONF_HOME_LOGIC,
    CONF_HOME_SENSORS,
    DEFAULT_CLIMATE_HVAC_MODE,
    DEFAULT_CLIMATE_TEMPERATURE,
    DEFAULT_FAN_PERCENTAGE,
    DEFAULT_HOME_LOGIC,
    DOMAIN,
    SLOT_MINUTES,
    SLOT_RESOLUTION_15,
    SLOT_RESOLUTION_30,
    CONF_SLOT_RESOLUTION,
    CONF_CONTROL_MODE,
    CONF_SCHEDULE_MODE,
    CONF_SCHEDULES,
    CONF_WORKDAYS,
    CONTROL_MODE_TRANSITIONS,
    CONTROL_MODES,
    DEFAULT_CONTROL_MODE,
    DEFAULT_SCHEDULE_MODE,
    DEFAULT_WORKDAYS,
    SCHEDULE_ALL,
    SCHEDULE_MODE_PER_DAY,
    SCHEDULE_MODE_WORKWEEK,
    SCHEDULE_MODES,
    SCHEDULE_WEEKEND,
    SCHEDULE_WORKDAYS,
    WEEKDAYS,
)

_LOGGER = logging.getLogger(__name__)

# Do not re-send the same command while the entity state is still catching up.
_CONTROL_DEBOUNCE_SECONDS = 15

# Why entity control is being evaluated. In "enforce" mode every reason
# applies the schedule. In "transitions" mode only a schedule period starting
# or ending (at a slot boundary, or because the current slot was edited)
# sends commands, so entities can be operated manually in between.
REASON_STARTUP = "startup"
REASON_BOUNDARY = "boundary"
REASON_SCHEDULE_EDIT = "schedule_edit"
REASON_CONDITIONS = "conditions"
REASON_ENABLED = "enabled"
REASON_SETTINGS = "settings"


class Timer24HCoordinator(DataUpdateCoordinator):
    """Class to manage fetching Timer 24H data."""

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize."""
        self.config_entry = config_entry
        self.hass = hass
        # Schedules keyed by schedule key ("all", "workdays", "weekend",
        # "mon".."sun"). Each value is a list of 96 quarter-hour slot dicts.
        self._schedules: dict[str, list[dict[str, Any]]] = {}
        self._home_status: bool = True
        self._enabled: bool = True
        self._slot_resolution: int = SLOT_RESOLUTION_15
        self._needs_persist: bool = False
        self._last_controlled_states: dict[str, Any] = {}
        self._last_command_times: dict[str, float] = {}
        self._state_change_unsubscribe = None
        self._time_change_unsubscribe = None

        options = config_entry.options

        control_mode = options.get(CONF_CONTROL_MODE, DEFAULT_CONTROL_MODE)
        self._control_mode: str = (
            control_mode if control_mode in CONTROL_MODES else DEFAULT_CONTROL_MODE
        )

        schedule_mode = options.get(CONF_SCHEDULE_MODE, DEFAULT_SCHEDULE_MODE)
        self._schedule_mode: str = (
            schedule_mode if schedule_mode in SCHEDULE_MODES else DEFAULT_SCHEDULE_MODE
        )

        workdays = options.get(CONF_WORKDAYS, DEFAULT_WORKDAYS)
        if not isinstance(workdays, (list, tuple)):
            workdays = DEFAULT_WORKDAYS
        self._workdays: list[str] = [day for day in WEEKDAYS if day in workdays]

        saved_slots = options.get("time_slots")
        all_slots, was_legacy = self._normalize_time_slots(saved_slots)
        self._schedules[SCHEDULE_ALL] = all_slots

        saved_schedules = options.get(CONF_SCHEDULES)
        if isinstance(saved_schedules, dict):
            for key, value in saved_schedules.items():
                if key in self._all_schedule_keys() and key != SCHEDULE_ALL:
                    decoded = self._decode_slots(value)
                    if decoded is not None:
                        self._schedules[key] = decoded

        # Schedules the current mode needs but that were never saved start as
        # a copy of the schedule that used to cover the same days.
        for key in self.schedule_keys():
            self._ensure_schedule(key)

        saved_resolution = config_entry.options.get(CONF_SLOT_RESOLUTION)
        if saved_resolution in ("15", "30", 15, 30):
            self._slot_resolution = int(saved_resolution)
        elif was_legacy:
            self._slot_resolution = SLOT_RESOLUTION_30
        else:
            self._slot_resolution = SLOT_RESOLUTION_15

        self._needs_persist = bool(
            was_legacy
            or saved_slots is None
            or len(saved_slots) != 96
            or CONF_SLOT_RESOLUTION not in config_entry.options
        )

        if "enabled" in config_entry.options:
            self._enabled = config_entry.options["enabled"]

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=None,
        )

    def get_entity_settings(self, entity_id: str | None = None) -> dict[str, Any]:
        """Return entity settings for all entities or a specific one."""
        all_settings = self.config_entry.options.get(CONF_ENTITY_SETTINGS, {})
        if entity_id is None:
            return dict(all_settings)
        return dict(all_settings.get(entity_id, {}))

    def _is_entity_on(self, entity_id: str, entity: Any) -> bool:
        """Return True if the entity is considered on."""
        domain = entity_id.split(".", 1)[0]
        state = (entity.state or "").lower()

        if state in ("unavailable", "unknown"):
            return False

        if domain == "climate":
            return state not in ("off",)

        return state == "on"

    def _build_desired_control(
        self, entity_id: str, should_be_on: bool
    ) -> dict[str, Any]:
        """Build a comparable desired control payload for an entity."""
        settings = self.get_entity_settings(entity_id)
        domain = entity_id.split(".", 1)[0]
        desired: dict[str, Any] = {"on": should_be_on}

        if not should_be_on:
            return desired

        if domain == "climate":
            desired["hvac_mode"] = settings.get(
                "hvac_mode", DEFAULT_CLIMATE_HVAC_MODE
            )
            desired["temperature"] = settings.get(
                "temperature", DEFAULT_CLIMATE_TEMPERATURE
            )
        elif domain == "fan":
            desired["percentage"] = settings.get(
                "percentage", DEFAULT_FAN_PERCENTAGE
            )

        return desired

    async def _async_turn_on_entity(self, entity_id: str, desired: dict[str, Any]) -> None:
        """Turn on an entity with domain-specific settings."""
        domain = entity_id.split(".", 1)[0]

        if domain == "climate":
            hvac_mode = desired.get("hvac_mode", DEFAULT_CLIMATE_HVAC_MODE)
            temperature = desired.get("temperature", DEFAULT_CLIMATE_TEMPERATURE)

            if hvac_mode:
                await self.hass.services.async_call(
                    "climate",
                    "set_hvac_mode",
                    {"entity_id": entity_id, "hvac_mode": hvac_mode},
                    blocking=False,
                )

            if temperature is not None and hvac_mode not in (None, "off", "fan_only"):
                await self.hass.services.async_call(
                    "climate",
                    "set_temperature",
                    {"entity_id": entity_id, "temperature": temperature},
                    blocking=False,
                )
            return

        if domain == "fan":
            percentage = desired.get("percentage", DEFAULT_FAN_PERCENTAGE)
            if percentage is not None:
                try:
                    await self.hass.services.async_call(
                        "fan",
                        "set_percentage",
                        {"entity_id": entity_id, "percentage": int(percentage)},
                        blocking=False,
                    )
                    return
                except Exception as err:
                    _LOGGER.warning(
                        "fan.set_percentage failed for %s (%s), falling back to turn_on",
                        entity_id,
                        err,
                    )

            await self.hass.services.async_call(
                "homeassistant",
                "turn_on",
                {"entity_id": entity_id},
                blocking=False,
            )
            return

        await self.hass.services.async_call(
            "homeassistant",
            "turn_on",
            {"entity_id": entity_id},
            blocking=False,
        )

    async def _async_turn_off_entity(self, entity_id: str) -> None:
        """Turn off an entity with domain-aware service calls."""
        domain = entity_id.split(".", 1)[0]

        if domain == "climate":
            await self.hass.services.async_call(
                "climate",
                "set_hvac_mode",
                {"entity_id": entity_id, "hvac_mode": "off"},
                blocking=False,
            )
            return

        await self.hass.services.async_call(
            "homeassistant",
            "turn_off",
            {"entity_id": entity_id},
            blocking=False,
        )

    def _empty_slots(self) -> list[dict[str, Any]]:
        """Create 96 quarter-hour slots."""
        return [
            {"hour": hour, "minute": minute, "isActive": False}
            for hour in range(24)
            for minute in SLOT_MINUTES
        ]

    def _normalize_time_slots(
        self, saved: list[dict[str, Any]] | None
    ) -> tuple[list[dict[str, Any]], bool]:
        """Expand stored slots to 96 quarters. Copy :00→:15 and :30→:45 for legacy 30-min data."""
        if not saved:
            slots = self._empty_slots()
            _LOGGER.info("Initialized %d unique time slots", len(slots))
            return slots, False

        lookup: dict[tuple[int, int], bool] = {}
        minutes_seen: set[int] = set()
        for slot in saved:
            hour = slot.get("hour")
            minute = slot.get("minute")
            if hour is None or minute is None:
                continue
            hour_i = int(hour)
            minute_i = int(minute)
            lookup[(hour_i, minute_i)] = bool(slot.get("isActive", False))
            minutes_seen.add(minute_i)

        was_legacy = (
            15 not in minutes_seen
            and 45 not in minutes_seen
            and (0 in minutes_seen or 30 in minutes_seen)
        )

        slots: list[dict[str, Any]] = []
        for hour in range(24):
            for minute in SLOT_MINUTES:
                if (hour, minute) in lookup:
                    active = lookup[(hour, minute)]
                elif was_legacy and minute == 15:
                    active = lookup.get((hour, 0), False)
                elif was_legacy and minute == 45:
                    active = lookup.get((hour, 30), False)
                else:
                    active = False
                slots.append({"hour": hour, "minute": minute, "isActive": active})

        _LOGGER.info(
            "Normalized %d time slots (legacy 30-min migrate: %s)",
            len(slots),
            was_legacy,
        )
        return slots, was_legacy

    async def async_persist_migration_if_needed(self) -> None:
        """Write migrated 15-minute slots and resolution back to the config entry."""
        if not self._needs_persist:
            return
        time_slots_copy = [dict(slot) for slot in self._schedules[SCHEDULE_ALL]]
        new_options = {
            **self.config_entry.options,
            "time_slots": time_slots_copy,
            CONF_SLOT_RESOLUTION: str(self._slot_resolution),
        }
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )
        self._needs_persist = False
        _LOGGER.info(
            "Persisted migrated slots (resolution=%s min)", self._slot_resolution
        )

    # ------------------------------------------------------------------
    # Schedules (one per day group)
    # ------------------------------------------------------------------

    @staticmethod
    def _all_schedule_keys() -> list[str]:
        """Every schedule key used by any schedule mode."""
        return [SCHEDULE_ALL, SCHEDULE_WORKDAYS, SCHEDULE_WEEKEND, *WEEKDAYS]

    def _decode_slots(self, value: Any) -> list[dict[str, Any]] | None:
        """Decode a stored schedule ("0"/"1" string or list of slot dicts)."""
        if isinstance(value, str):
            if len(value) != 96 or any(char not in "01" for char in value):
                return None
            return [
                {"hour": index // 4, "minute": SLOT_MINUTES[index % 4], "isActive": char == "1"}
                for index, char in enumerate(value)
            ]
        if isinstance(value, list):
            slots, _legacy = self._normalize_time_slots(value)
            return slots
        return None

    @staticmethod
    def _encode_slots(slots: list[dict[str, Any]]) -> str:
        """Encode 96 slots as a compact "0"/"1" string (index = hour*4 + quarter)."""
        return "".join("1" if slot.get("isActive") else "0" for slot in slots)

    def _ensure_schedule(self, key: str) -> list[dict[str, Any]]:
        """Return a schedule, creating it from the closest existing one."""
        if key in self._schedules:
            return self._schedules[key]

        source_key = SCHEDULE_ALL
        if key in WEEKDAYS:
            group = SCHEDULE_WORKDAYS if key in self._workdays else SCHEDULE_WEEKEND
            if group in self._schedules:
                source_key = group
        source = self._schedules.get(source_key) or self._empty_slots()
        self._schedules[key] = [dict(slot) for slot in source]
        _LOGGER.info("Created schedule %s from %s", key, source_key)
        return self._schedules[key]

    @property
    def control_mode(self) -> str:
        """Return the entity control mode (enforce or transitions)."""
        return self._control_mode

    @property
    def schedule_mode(self) -> str:
        """Return the schedule mode (daily, workweek or per_day)."""
        return self._schedule_mode

    @property
    def workdays(self) -> list[str]:
        """Return the weekday keys that use the workdays schedule."""
        return list(self._workdays)

    def week_order(self) -> list[str]:
        """Weekday keys in display order, starting on the first workday.

        The week starts on the workday that follows a non-workday, so
        Monday-Friday workdays give Mon..Sun and Sunday-Thursday workdays
        give Sun..Sat. Without a weekend the week starts on Monday.
        """
        workdays = set(self._workdays)
        if workdays and len(workdays) < len(WEEKDAYS):
            for index, day in enumerate(WEEKDAYS):
                if day in workdays and WEEKDAYS[index - 1] not in workdays:
                    return WEEKDAYS[index:] + WEEKDAYS[:index]
        return list(WEEKDAYS)

    def schedule_keys(self) -> list[str]:
        """Schedule keys used by the current schedule mode, in display order."""
        if self._schedule_mode == SCHEDULE_MODE_WORKWEEK:
            return [SCHEDULE_WORKDAYS, SCHEDULE_WEEKEND]
        if self._schedule_mode == SCHEDULE_MODE_PER_DAY:
            return self.week_order()
        return [SCHEDULE_ALL]

    def schedule_days(self) -> dict[str, list[str]]:
        """Weekday keys covered by each schedule of the current mode."""
        week = self.week_order()
        if self._schedule_mode == SCHEDULE_MODE_WORKWEEK:
            return {
                SCHEDULE_WORKDAYS: [day for day in week if day in self._workdays],
                SCHEDULE_WEEKEND: [day for day in week if day not in self._workdays],
            }
        if self._schedule_mode == SCHEDULE_MODE_PER_DAY:
            return {day: [day] for day in week}
        return {SCHEDULE_ALL: week}

    def schedule_key_for(self, when: datetime) -> str:
        """Return the schedule key that applies on the date of ``when``."""
        if self._schedule_mode == SCHEDULE_MODE_WORKWEEK:
            day = WEEKDAYS[when.weekday()]
            return SCHEDULE_WORKDAYS if day in self._workdays else SCHEDULE_WEEKEND
        if self._schedule_mode == SCHEDULE_MODE_PER_DAY:
            return WEEKDAYS[when.weekday()]
        return SCHEDULE_ALL

    @property
    def active_schedule(self) -> str:
        """Return the schedule key that applies today."""
        return self.schedule_key_for(dt_util.now())

    def get_schedule(self, key: str | None = None) -> list[dict[str, Any]]:
        """Return the slots of a schedule (today's schedule by default)."""
        return self._ensure_schedule(key or self.active_schedule)

    def encoded_schedules(self) -> dict[str, str]:
        """Return the current mode's schedules as compact "0"/"1" strings."""
        return {key: self._encode_slots(self.get_schedule(key)) for key in self.schedule_keys()}

    def resolve_schedule_key(self, schedule: str | None) -> str:
        """Validate a schedule key from a service call (None = today's)."""
        if schedule in (None, ""):
            return self.active_schedule
        if schedule not in self.schedule_keys():
            raise ServiceValidationError(
                f"Schedule '{schedule}' is not used in schedule mode "
                f"'{self._schedule_mode}'. Valid schedules: "
                f"{', '.join(self.schedule_keys())}"
            )
        return schedule

    def is_on_at(self, when: datetime) -> bool:
        """Return whether the schedule has ``when``'s quarter-hour switched on."""
        when = dt_util.as_local(when)
        slots = self.get_schedule(self.schedule_key_for(when))
        index = when.hour * 4 + when.minute // 15
        try:
            return bool(slots[index].get("isActive", False))
        except IndexError:
            return False

    @property
    def time_slots(self) -> list[dict[str, Any]]:
        """Return today's time slots."""
        return self.get_schedule()

    @property
    def _time_slots(self) -> list[dict[str, Any]]:
        """Backward-compatible alias for today's schedule."""
        return self.get_schedule()

    @property
    def home_status(self) -> bool:
        """Return home status."""
        return self._home_status
    
    @property
    def enabled(self) -> bool:
        """Return enabled status."""
        return self._enabled

    @property
    def slot_resolution(self) -> int:
        """Return slot resolution in minutes (15 or 30)."""
        return self._slot_resolution

    def get_current_slot(self) -> dict[str, Any] | None:
        """Get the current time slot in Home Assistant's local timezone."""
        now = dt_util.now()
        hour = now.hour
        minute = (now.minute // 15) * 15

        for slot in self.get_schedule(self.schedule_key_for(now)):
            try:
                slot_hour = int(slot["hour"])
                slot_minute = int(slot["minute"])
            except (KeyError, TypeError, ValueError):
                continue
            if slot_hour == hour and slot_minute == minute:
                return slot
        return None

    def control_minutes(self) -> list[int]:
        """Minutes of each hour at which entity control runs.

        15-minute timers act on the quarter hour. 30-minute timers act on
        the half hour. There is no per-minute retry between those boundaries.
        """
        if self._slot_resolution == SLOT_RESOLUTION_30:
            return [0, 30]
        return [0, 15, 30, 45]

    async def _async_update_data(self) -> dict[str, Any]:
        """Apply the current slot once.

        The coordinator has no polling interval. This runs at startup so a
        restart still applies the slot that is already in progress.
        """
        try:
            # Check home status
            self._check_home_status()
            
            # Control entities based on current time and home status
            await self._control_entities(REASON_STARTUP)
            
            return {
                "time_slots": self._time_slots,
                "home_status": self._home_status,
                "enabled": self._enabled,
            }
        except Exception as err:
            raise UpdateFailed(f"Error communicating with API: {err}")

    def _check_home_status(self) -> None:
        """Check activation conditions based on configured sensors."""
        condition_sensors = self.config_entry.options.get(CONF_HOME_SENSORS, [])
        
        if not condition_sensors:
            self._home_status = True
            return

        logic = self.config_entry.options.get(CONF_HOME_LOGIC, DEFAULT_HOME_LOGIC)
        system_status = logic == "AND"

        for sensor_id in condition_sensors:
            sensor = self.hass.states.get(sensor_id)
            if not sensor:
                continue

            # Check if sensor/condition is active/true
            is_true = sensor.state.lower() in ["on", "home", "true", "1", "yes"]

            if logic == "OR":
                if is_true:
                    system_status = True
                    break
            else:  # AND
                if not is_true:
                    system_status = False
                    break

        self._home_status = system_status

    def _entity_matches_desired(
        self, entity_id: str, entity: Any, desired: dict[str, Any]
    ) -> bool:
        """Return True if the entity already matches the desired control state."""
        is_on = self._is_entity_on(entity_id, entity)
        should_be_on = bool(desired.get("on"))

        if is_on != should_be_on:
            return False

        if not should_be_on:
            return True

        domain = entity_id.split(".", 1)[0]
        if domain == "climate":
            desired_mode = desired.get("hvac_mode")
            if desired_mode and entity.state != desired_mode:
                return False
            desired_temp = desired.get("temperature")
            current_temp = entity.attributes.get("temperature")
            if desired_temp is not None and current_temp is not None:
                try:
                    if abs(float(current_temp) - float(desired_temp)) > 0.4:
                        return False
                except (TypeError, ValueError):
                    return False
            return True

        if domain == "fan":
            desired_pct = desired.get("percentage")
            current_pct = entity.attributes.get("percentage")
            if desired_pct is not None and current_pct is not None:
                try:
                    if abs(int(current_pct) - int(desired_pct)) > 1:
                        return False
                except (TypeError, ValueError):
                    return False
            return True

        return True

    def _should_command(
        self,
        reason: str,
        should_be_on: bool,
        previous_on: bool | None,
    ) -> bool:
        """Decide whether this evaluation may send commands to entities."""
        if self._control_mode != CONTROL_MODE_TRANSITIONS:
            # enforce: always make entities match the schedule
            return True

        now = dt_util.now()
        if reason == REASON_BOUNDARY:
            # The slot that just ended (handles midnight and day schedules)
            previous_on = self.is_on_at(
                now - timedelta(minutes=self._slot_resolution)
            )
        elif reason != REASON_SCHEDULE_EDIT:
            _LOGGER.debug(
                "Transitions mode: not commanding entities on %s", reason
            )
            return False

        if previous_on is None or previous_on == should_be_on:
            _LOGGER.debug(
                "Transitions mode: no period start/end at %s (%s), leaving entities as they are",
                now.strftime("%a %H:%M"),
                reason,
            )
            return False

        _LOGGER.info(
            "Transitions mode: schedule period %s at %s",
            "started" if should_be_on else "ended",
            now.strftime("%a %H:%M"),
        )
        return True

    async def _control_entities(
        self,
        reason: str = REASON_STARTUP,
        *,
        previous_on: bool | None = None,
    ) -> None:
        """Control entities based on time slots and activation conditions.

        ``previous_on`` is the schedule state of the current slot before a
        schedule edit (used by transitions mode for REASON_SCHEDULE_EDIT).
        """
        if not self._enabled:
            _LOGGER.debug("Timer is disabled, skipping entity control")
            return

        entities = self.config_entry.options.get(CONF_ENTITIES, [])
        if not entities:
            return

        # Unmet conditions block the schedule completely. Do not turn
        # entities on or off, including at the next slot boundary.
        if not self._home_status:
            _LOGGER.debug("Activation conditions not met, skipping entity control")
            return

        current_slot = self.get_current_slot()
        should_be_on = current_slot.get("isActive", False) if current_slot else False

        if not self._should_command(reason, should_be_on, previous_on):
            return

        now_mono = time.monotonic()

        for entity_id in entities:
            entity = self.hass.states.get(entity_id)
            if not entity:
                continue

            desired = self._build_desired_control(entity_id, should_be_on)

            # Always trust the live entity state. Remembering a previous command
            # must not skip retries when climate/IR devices stayed off.
            if self._entity_matches_desired(entity_id, entity, desired):
                self._last_controlled_states[entity_id] = desired
                continue

            last_controlled_state = self._last_controlled_states.get(entity_id)
            last_command_at = self._last_command_times.get(entity_id, 0.0)
            if (
                last_controlled_state == desired
                and (now_mono - last_command_at) < _CONTROL_DEBOUNCE_SECONDS
            ):
                continue

            try:
                if should_be_on:
                    await self._async_turn_on_entity(entity_id, desired)
                else:
                    await self._async_turn_off_entity(entity_id)

                _LOGGER.info(
                    "%s %s based on timer schedule (desired=%s, state=%s)",
                    "Turned on" if should_be_on else "Turned off",
                    entity_id,
                    desired,
                    entity.state,
                )

                self._last_controlled_states[entity_id] = desired
                self._last_command_times[entity_id] = now_mono

            except Exception as err:
                _LOGGER.error("Failed to control %s: %s", entity_id, err)
                self._clear_control_memory(entity_id)

    def _clear_control_memory(self, entity_id: str | None = None) -> None:
        """Forget last commanded state so the next tick can retry."""
        if entity_id is None:
            self._last_controlled_states.clear()
            self._last_command_times.clear()
            return
        self._last_controlled_states.pop(entity_id, None)
        self._last_command_times.pop(entity_id, None)

    def _coordinator_snapshot(self) -> dict[str, Any]:
        """Return the coordinator payload used to refresh listeners."""
        return {
            "time_slots": self._time_slots,
            "home_status": self._home_status,
            "enabled": self._enabled,
        }

    async def _async_on_schedule_tick(self, _now: datetime) -> None:
        """Apply entity control when a schedule slot begins."""
        self._check_home_status()
        await self._control_entities(REASON_BOUNDARY)
        self.async_set_updated_data(self._coordinator_snapshot())

    async def async_set_entity_settings(
        self,
        target_entity_id: str,
        temperature: float | None = None,
        hvac_mode: str | None = None,
        percentage: int | None = None,
    ) -> None:
        """Update per-entity climate/fan settings used when the timer turns entities on."""
        entities = self.config_entry.options.get(CONF_ENTITIES, [])
        if target_entity_id not in entities:
            _LOGGER.warning(
                "Cannot set settings for %s - not in controlled entities",
                target_entity_id,
            )
            return

        all_settings = dict(
            self.config_entry.options.get(CONF_ENTITY_SETTINGS, {})
        )
        entity_settings = dict(all_settings.get(target_entity_id, {}))

        domain = target_entity_id.split(".", 1)[0]
        if domain == "climate":
            if temperature is not None:
                entity_settings["temperature"] = float(temperature)
            if hvac_mode is not None:
                entity_settings["hvac_mode"] = hvac_mode
        elif domain == "fan":
            if percentage is not None:
                entity_settings["percentage"] = int(percentage)
        else:
            _LOGGER.warning(
                "Entity settings are only supported for climate/fan, got %s",
                domain,
            )
            return

        all_settings[target_entity_id] = entity_settings
        new_options = {
            **self.config_entry.options,
            CONF_ENTITY_SETTINGS: all_settings,
        }
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )

        self._clear_control_memory(target_entity_id)
        await self._control_entities(REASON_SETTINGS)

        self.async_set_updated_data(
            {
                "time_slots": self._time_slots,
                "home_status": self._home_status,
                "enabled": self._enabled,
                "entity_settings": all_settings,
            }
        )
        _LOGGER.info(
            "✅ Updated entity settings for %s: %s",
            target_entity_id,
            entity_settings,
        )

    async def async_set_activation_conditions(
        self,
        home_sensors: list[str] | None = None,
        home_logic: str | None = None,
    ) -> None:
        """Update activation conditions persisted in config entry options.

        Source of truth remains the integration options (not Lovelace card YAML),
        so entity control continues to work when the card is closed.
        """
        allowed_domains = {
            "person",
            "device_tracker",
            "binary_sensor",
            "sensor",
            "input_boolean",
        }

        if home_sensors is None:
            validated = list(self.config_entry.options.get(CONF_HOME_SENSORS, []))
        else:
            validated = []
            for entity_id in home_sensors:
                if not isinstance(entity_id, str) or "." not in entity_id:
                    _LOGGER.warning("Skipping invalid condition entity_id: %s", entity_id)
                    continue
                domain = entity_id.split(".", 1)[0]
                if domain not in allowed_domains:
                    _LOGGER.warning(
                        "Skipping unsupported condition entity domain: %s", entity_id
                    )
                    continue
                if entity_id not in validated:
                    validated.append(entity_id)

        if home_logic is None:
            logic = self.config_entry.options.get(CONF_HOME_LOGIC, DEFAULT_HOME_LOGIC)
        else:
            logic = home_logic.upper() if isinstance(home_logic, str) else DEFAULT_HOME_LOGIC
            if logic not in ("OR", "AND"):
                _LOGGER.warning("Invalid home_logic %s, using %s", home_logic, DEFAULT_HOME_LOGIC)
                logic = DEFAULT_HOME_LOGIC

        new_options = {
            **self.config_entry.options,
            CONF_HOME_SENSORS: validated,
            CONF_HOME_LOGIC: logic,
        }
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )

        # Refresh listeners immediately; entry reload will also reconfigure them
        self.cleanup_state_listeners()
        self.setup_state_listeners()

        self._check_home_status()
        self._clear_control_memory()
        await self._control_entities(REASON_CONDITIONS)

        self.async_set_updated_data(
            {
                "time_slots": self._time_slots,
                "home_status": self._home_status,
                "enabled": self._enabled,
                CONF_HOME_SENSORS: validated,
                CONF_HOME_LOGIC: logic,
            }
        )
        _LOGGER.info(
            "✅ Updated activation conditions: sensors=%s logic=%s home_status=%s",
            validated,
            logic,
            self._home_status,
        )

    async def async_set_slot_resolution(self, resolution: int) -> None:
        """Switch 15/30-minute view. Same 96-slot store; pairing only changes."""
        if resolution not in (SLOT_RESOLUTION_15, SLOT_RESOLUTION_30):
            _LOGGER.warning("Invalid slot_resolution %s", resolution)
            return

        self._slot_resolution = resolution
        new_options = {
            **self.config_entry.options,
            CONF_SLOT_RESOLUTION: str(resolution),
        }
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )
        self.setup_time_listener()
        self.async_set_updated_data(
            {
                "time_slots": self._time_slots,
                "home_status": self._home_status,
                "enabled": self._enabled,
                CONF_SLOT_RESOLUTION: resolution,
            }
        )
        _LOGGER.info("✅ Slot resolution updated to %s minutes", resolution)

    def _toggle_target(
        self, hour: int, minute: int, slots: list[dict[str, Any]] | None = None
    ) -> tuple[list[int], bool]:
        """Return minutes and new state for a slot click.

        In 15-minute mode every tap affects only the tapped quarter, including
        the outer ring (:00). Use async_toggle_hour for a whole hour.
        In 30-minute mode a tap still affects the tapped half-hour pair.
        """
        if minute in SLOT_MINUTES and self.slot_resolution == SLOT_RESOLUTION_30:
            minutes = [0, 15] if minute in (0, 15) else [30, 45]
        else:
            minutes = [minute]

        if slots is None:
            slots = self._time_slots
        matching = [
            slot
            for slot in slots
            if slot["hour"] == hour and slot["minute"] in minutes
        ]
        all_on = bool(matching) and all(slot["isActive"] for slot in matching)
        return minutes, not all_on

    async def _async_apply_schedule_edit(
        self, key: str, new_slots: list[dict[str, Any]]
    ) -> None:
        """Store an edited schedule, persist it and react to the change."""
        previous_on = self.is_on_at(dt_util.now())

        self._schedules[key] = new_slots

        await self._save_time_slots()
        self._clear_control_memory()
        await self._control_entities(REASON_SCHEDULE_EDIT, previous_on=previous_on)
        self.async_set_updated_data(self._coordinator_snapshot())

    async def async_toggle_slot(
        self, hour: int, minute: int, schedule: str | None = None
    ) -> None:
        """Toggle a time slot."""
        key = self.resolve_schedule_key(schedule)
        slots = self.get_schedule(key)
        _LOGGER.info(
            "🎯 Toggle slot called: schedule=%s hour=%s, minute=%s", key, hour, minute
        )

        minutes, new_state = self._toggle_target(hour, minute, slots)

        slot_found = False
        new_slots = []
        for slot in slots:
            if slot["hour"] == hour and slot["minute"] in minutes:
                new_slots.append({**slot, "isActive": new_state})
                slot_found = True
            else:
                new_slots.append({**slot})

        if not slot_found:
            _LOGGER.error("❌ Slot %s:%02d NOT FOUND in schedule %s!", hour, minute, key)
            return

        await self._async_apply_schedule_edit(key, new_slots)
        _LOGGER.info(
            "✅ Toggle slot completed for %s %s:%02d → %s", key, hour, minute, new_state
        )

    async def async_toggle_hour(self, hour: int, schedule: str | None = None) -> None:
        """Toggle every quarter of a whole hour (long press in the card).

        Turns the full hour on unless all quarters are already on, in which
        case the whole hour is turned off.
        """
        key = self.resolve_schedule_key(schedule)
        slots = self.get_schedule(key)
        _LOGGER.info("🎯 Toggle hour called: schedule=%s hour=%s", key, hour)

        hour_slots = [slot for slot in slots if slot["hour"] == hour]
        if not hour_slots:
            _LOGGER.error("❌ Hour %s NOT FOUND in schedule %s!", hour, key)
            return

        new_state = not all(slot["isActive"] for slot in hour_slots)
        new_slots = [
            {**slot, "isActive": new_state} if slot["hour"] == hour else {**slot}
            for slot in slots
        ]

        await self._async_apply_schedule_edit(key, new_slots)
        _LOGGER.info(
            "✅ Toggle hour completed for %s %02d:00-%02d:45 → %s",
            key,
            hour,
            hour,
            new_state,
        )

    async def async_set_slots(
        self, slots: list[dict[str, Any]], schedule: str | None = None
    ) -> None:
        """Set multiple time slots."""
        key = self.resolve_schedule_key(schedule)
        updates: dict[tuple[int, int], bool] = {}
        for new_slot in slots:
            try:
                hour = int(new_slot.get("hour"))
                minute = int(new_slot.get("minute"))
            except (TypeError, ValueError):
                continue
            updates[(hour, minute)] = bool(new_slot.get("isActive", False))

        new_slots = [
            {**slot, "isActive": updates.get((slot["hour"], slot["minute"]), slot["isActive"])}
            for slot in self.get_schedule(key)
        ]
        await self._async_apply_schedule_edit(key, new_slots)

    async def async_clear_all(self, schedule: str | None = None) -> None:
        """Clear all time slots of a schedule."""
        key = self.resolve_schedule_key(schedule)
        new_slots = [{**slot, "isActive": False} for slot in self.get_schedule(key)]
        await self._async_apply_schedule_edit(key, new_slots)

    async def async_copy_schedule(self, source: str, targets: list[str]) -> None:
        """Copy one schedule onto other schedules of the current mode."""
        source_key = self.resolve_schedule_key(source)
        target_keys = [self.resolve_schedule_key(target) for target in targets]
        previous_on = self.is_on_at(dt_util.now())

        source_slots = self.get_schedule(source_key)
        for key in target_keys:
            if key != source_key:
                self._schedules[key] = [dict(slot) for slot in source_slots]

        await self._save_time_slots()
        self._clear_control_memory()
        await self._control_entities(REASON_SCHEDULE_EDIT, previous_on=previous_on)
        self.async_set_updated_data(self._coordinator_snapshot())
        _LOGGER.info("✅ Copied schedule %s to %s", source_key, target_keys)

    async def _save_time_slots(self) -> None:
        """Save all schedules to config entry options.

        The "all" schedule stays in ``time_slots`` (unchanged format) so a
        timer that only uses one daily schedule is stored exactly as before.
        """
        new_options = {
            **self.config_entry.options,
            "time_slots": [dict(slot) for slot in self._schedules[SCHEDULE_ALL]],
        }
        extra = {
            key: self._encode_slots(slots)
            for key, slots in self._schedules.items()
            if key != SCHEDULE_ALL
        }
        if extra:
            new_options[CONF_SCHEDULES] = extra
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )

    async def async_set_enabled(self, enabled: bool) -> None:
        """Set timer enabled state."""
        _LOGGER.info("Setting timer enabled state: %s → %s", self._enabled, enabled)
        self._enabled = enabled
        
        # Save to config entry options
        new_options = {**self.config_entry.options, "enabled": enabled}
        self.hass.config_entries.async_update_entry(
            self.config_entry, options=new_options
        )
        
        self._clear_control_memory()
        await self._control_entities(REASON_ENABLED)
        
        # Update the entity
        self.async_set_updated_data(
            {
                "time_slots": self._time_slots,
                "home_status": self._home_status,
                "enabled": self._enabled,
            }
        )
        
        _LOGGER.info("✅ Timer enabled state updated to: %s", enabled)

    def setup_time_listener(self) -> None:
        """Run entity control at each slot boundary, not every minute."""
        self.cleanup_time_listener()
        minutes = self.control_minutes()
        self._time_change_unsubscribe = async_track_time_change(
            self.hass,
            self._async_on_schedule_tick,
            minute=minutes,
            second=0,
        )
        _LOGGER.info(
            "Schedule tick listener configured (minutes %s)",
            ", ".join(f":{minute:02d}" for minute in minutes),
        )

    def cleanup_time_listener(self) -> None:
        """Cleanup slot-boundary listener."""
        if self._time_change_unsubscribe:
            self._time_change_unsubscribe()
            self._time_change_unsubscribe = None
            _LOGGER.debug("Schedule tick listener cleaned up")

    def setup_state_listeners(self) -> None:
        """Setup state change listeners for home sensors."""
        condition_sensors = self.config_entry.options.get(CONF_HOME_SENSORS, [])
        
        if not condition_sensors:
            _LOGGER.debug("No condition sensors configured, skipping state listeners")
            return
        
        @callback
        def sensor_state_changed(event: Event) -> None:
            """Handle sensor state change."""
            entity_id = event.data.get("entity_id")
            new_state = event.data.get("new_state")
            old_state = event.data.get("old_state")
            
            if new_state is None:
                return
            
            _LOGGER.debug(
                "Condition sensor changed: %s (%s → %s)",
                entity_id,
                old_state.state if old_state else "unknown",
                new_state.state
            )
            
            # Check home status immediately
            old_home_status = self._home_status
            self._check_home_status()
            
            # If status changed, control entities immediately and update UI
            if old_home_status != self._home_status:
                _LOGGER.info(
                    "🏠 Home status changed: %s → %s (triggered by %s)", 
                    "Active" if old_home_status else "Inactive",
                    "Active" if self._home_status else "Inactive",
                    entity_id
                )
                
                self._clear_control_memory()
                self.hass.async_create_task(
                    self._control_entities(REASON_CONDITIONS)
                )
                
                # Update the data to refresh UI
                self.async_set_updated_data({
                    "time_slots": self._time_slots,
                    "home_status": self._home_status,
                    "enabled": self._enabled,
                })
        
        # Unsubscribe from previous listeners if any
        if self._state_change_unsubscribe:
            self._state_change_unsubscribe()
        
        # Subscribe to state changes of all condition sensors
        self._state_change_unsubscribe = async_track_state_change_event(
            self.hass,
            condition_sensors,
            sensor_state_changed
        )
        
        _LOGGER.info(
            "✅ State listeners configured for %d condition sensor(s): %s",
            len(condition_sensors),
            ", ".join(condition_sensors)
        )

    def cleanup_state_listeners(self) -> None:
        """Cleanup state change listeners."""
        if self._state_change_unsubscribe:
            self._state_change_unsubscribe()
            self._state_change_unsubscribe = None
            _LOGGER.debug("State listeners cleaned up")

