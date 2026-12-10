"""Constants for the Timer 24H integration."""
from typing import Final

DOMAIN: Final = "timer_24h"
PLATFORMS: Final = ["sensor"]

# Configuration and options
CONF_NAME: Final = "name"
CONF_ENTITIES: Final = "entities"
CONF_HOME_SENSORS: Final = "home_sensors"
CONF_HOME_LOGIC: Final = "home_logic"
CONF_ENTITY_SETTINGS: Final = "entity_settings"
CONF_SLOT_RESOLUTION: Final = "slot_resolution"
CONF_CONTROL_MODE: Final = "control_mode"
CONF_SCHEDULE_MODE: Final = "schedule_mode"
CONF_WORKDAYS: Final = "workdays"
CONF_SCHEDULES: Final = "schedules"

# Control modes
# enforce: at every slot boundary (and at startup / on changes) entities are
#          set to match the schedule, so manual changes are reverted.
# transitions: entities are only commanded when a schedule period starts or
#          ends, so they can be switched manually in between.
CONTROL_MODE_ENFORCE: Final = "enforce"
CONTROL_MODE_TRANSITIONS: Final = "transitions"
CONTROL_MODES: Final = [CONTROL_MODE_ENFORCE, CONTROL_MODE_TRANSITIONS]

# Schedule modes
SCHEDULE_MODE_DAILY: Final = "daily"
SCHEDULE_MODE_WORKWEEK: Final = "workweek"
SCHEDULE_MODE_PER_DAY: Final = "per_day"
SCHEDULE_MODES: Final = [
    SCHEDULE_MODE_DAILY,
    SCHEDULE_MODE_WORKWEEK,
    SCHEDULE_MODE_PER_DAY,
]

# Weekday keys, index == datetime.weekday() (Monday == 0)
WEEKDAYS: Final = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

# Schedule keys
SCHEDULE_ALL: Final = "all"
SCHEDULE_WORKDAYS: Final = "workdays"
SCHEDULE_WEEKEND: Final = "weekend"

# Defaults
DEFAULT_NAME: Final = "Timer 24H"
DEFAULT_HOME_LOGIC: Final = "OR"
DEFAULT_SLOT_RESOLUTION: Final = "15"
DEFAULT_CONTROL_MODE: Final = CONTROL_MODE_ENFORCE
DEFAULT_SCHEDULE_MODE: Final = SCHEDULE_MODE_DAILY
DEFAULT_WORKDAYS: Final = ["mon", "tue", "wed", "thu", "fri"]
SLOT_MINUTES: Final = (0, 15, 30, 45)
SLOT_RESOLUTION_15: Final = 15
SLOT_RESOLUTION_30: Final = 30
DEFAULT_CLIMATE_TEMPERATURE: Final = 24
DEFAULT_CLIMATE_HVAC_MODE: Final = "cool"
DEFAULT_FAN_PERCENTAGE: Final = 50

# Services
SERVICE_TOGGLE_SLOT: Final = "toggle_slot"
SERVICE_TOGGLE_HOUR: Final = "toggle_hour"
SERVICE_SET_SLOTS: Final = "set_slots"
SERVICE_CLEAR_ALL: Final = "clear_all"
SERVICE_COPY_SCHEDULE: Final = "copy_schedule"
SERVICE_SET_ENABLED: Final = "set_enabled"
SERVICE_SET_ENTITY_SETTINGS: Final = "set_entity_settings"
SERVICE_SET_ACTIVATION_CONDITIONS: Final = "set_activation_conditions"
SERVICE_SET_SLOT_RESOLUTION: Final = "set_slot_resolution"

# Attributes
ATTR_TIME_SLOTS: Final = "time_slots"
ATTR_CURRENT_SLOT: Final = "current_slot"
ATTR_HOME_STATUS: Final = "home_status"
ATTR_HOME_SENSORS: Final = "home_sensors"
ATTR_HOME_LOGIC: Final = "home_logic"
ATTR_CONTROLLED_ENTITIES: Final = "controlled_entities"
ATTR_ENTITY_SETTINGS: Final = "entity_settings"
ATTR_LAST_UPDATE: Final = "last_update"
ATTR_HOUR: Final = "hour"
ATTR_MINUTE: Final = "minute"
ATTR_SLOTS: Final = "slots"
ATTR_SLOT_RESOLUTION: Final = "slot_resolution"
ATTR_TARGET_ENTITY_ID: Final = "target_entity_id"
ATTR_TEMPERATURE: Final = "temperature"
ATTR_HVAC_MODE: Final = "hvac_mode"
ATTR_PERCENTAGE: Final = "percentage"
ATTR_SCHEDULE: Final = "schedule"
ATTR_SCHEDULES: Final = "schedules"
ATTR_SCHEDULE_MODE: Final = "schedule_mode"
ATTR_SCHEDULE_DAYS: Final = "schedule_days"
ATTR_ACTIVE_SCHEDULE: Final = "active_schedule"
ATTR_CONTROL_MODE: Final = "control_mode"

# States
STATE_ACTIVE: Final = "active"
STATE_BLOCKED: Final = "blocked"
STATE_IDLE: Final = "idle"


