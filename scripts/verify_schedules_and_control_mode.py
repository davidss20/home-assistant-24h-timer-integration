"""Check weekday schedules and the "transitions" control mode without Home Assistant.

Verifies:
  1. Existing (daily) timers load unchanged and keep using ``time_slots``
  2. Workdays + weekend and per-day schedules are created, edited and saved
     independently, and survive a reload from the saved options
  3. Transitions mode only commands entities when an on period starts or
     ends, so manual changes in between are left alone
  4. Enforce mode (the default) still keeps entities in sync at every slot
  5. Period edges are detected across midnight between different day schedules

Run: python scripts/verify_schedules_and_control_mode.py
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import importlib.util
import sys
import types
from pathlib import Path
from unittest.mock import MagicMock

REPO_ROOT = Path(__file__).resolve().parent.parent
STUB_ROOTS = ("homeassistant", "voluptuous")


class _StubFinder:
    """Fabricate Home Assistant modules on demand."""

    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".", 1)[0] not in STUB_ROOTS:
            return None
        return importlib.util.spec_from_loader(fullname, self)

    def create_module(self, spec):
        module = types.ModuleType(spec.name)
        module.__path__ = []
        module.__getattr__ = lambda attr: MagicMock()  # type: ignore[attr-defined]
        return module

    def exec_module(self, module) -> None:
        if module.__name__ == "homeassistant.helpers.update_coordinator":
            module.DataUpdateCoordinator = type(
                "DataUpdateCoordinator", (), {"__init__": lambda self, *a, **k: None}
            )
            module.UpdateFailed = type("UpdateFailed", (Exception,), {})
        if module.__name__ == "homeassistant.exceptions":
            module.ServiceValidationError = type(
                "ServiceValidationError", (Exception,), {}
            )


sys.meta_path.insert(0, _StubFinder())
sys.path.insert(0, str(REPO_ROOT / "custom_components"))

from timer_24h import coordinator as coordinator_module  # noqa: E402
from timer_24h.coordinator import Timer24HCoordinator  # noqa: E402

TZ = timezone(timedelta(hours=2))


class FakeClock:
    """Replacement for homeassistant.util.dt with a settable time."""

    def __init__(self) -> None:
        self.current = datetime(2026, 12, 7, 12, 0, tzinfo=TZ)  # a Monday

    def now(self) -> datetime:
        return self.current

    @staticmethod
    def as_local(value: datetime) -> datetime:
        return value.astimezone(TZ)


CLOCK = FakeClock()
coordinator_module.dt_util = CLOCK  # type: ignore[assignment]

SWITCH = "switch.gaggiuino"
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok), detail))


class FakeState:
    def __init__(self, state: str) -> None:
        self.state = state
        self.attributes: dict = {}


class FakeServices:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, dict]] = []

    async def async_call(self, domain, service, data=None, blocking=False):
        self.calls.append((domain, service, dict(data or {})))


class FakeStates(dict):
    def set(self, entity_id: str, state: str) -> None:
        self[entity_id] = FakeState(state)


class FakeConfigEntries:
    def async_update_entry(self, entry, options=None, **_kw):
        if options is not None:
            entry.options = options


class FakeHass:
    def __init__(self) -> None:
        self.states = FakeStates()
        self.services = FakeServices()
        self.config_entries = FakeConfigEntries()


class FakeEntry:
    def __init__(self, options: dict) -> None:
        self.options = options
        self.entry_id = "test"


def slots_from(active: set[tuple[int, int]]) -> list[dict]:
    return [
        {"hour": h, "minute": m, "isActive": (h, m) in active}
        for h in range(24)
        for m in (0, 15, 30, 45)
    ]


MORNING = {(6, 0), (6, 15), (6, 30)}  # 06:00-06:45 on, like the reported setup


def make(options: dict, switch_state: str = "off") -> Timer24HCoordinator:
    hass = FakeHass()
    hass.states.set(SWITCH, switch_state)
    base = {"entities": [SWITCH], "slot_resolution": "15", "time_slots": slots_from(MORNING)}
    coord = Timer24HCoordinator(hass, FakeEntry({**base, **options}))  # type: ignore[arg-type]
    coord.async_set_updated_data = lambda *a, **k: None  # type: ignore[method-assign]
    return coord


def calls(coord) -> list[str]:
    return [f"{c[1]}:{c[2].get('entity_id')}" for c in coord.hass.services.calls]


def at(day: int, hour: int, minute: int) -> None:
    """Set the clock: day 0 = Monday 2026-12-07 ... day 6 = Sunday."""
    CLOCK.current = datetime(2026, 12, 7 + day, hour, minute, tzinfo=TZ)


async def boundary(coord, day, hour, minute, switch_state):
    at(day, hour, minute)
    coord.hass.states.set(SWITCH, switch_state)
    coord.hass.services.calls.clear()
    coord._clear_control_memory()  # the 15 s command debounce is wall-clock based
    await coord._async_on_schedule_tick(CLOCK.current)
    return calls(coord)


async def run() -> None:
    # --- 1. existing timers keep working -----------------------------------
    coord = make({})
    check("default control mode is enforce", coord.control_mode == "enforce")
    check("default schedule mode is daily", coord.schedule_mode == "daily")
    check("daily mode has one schedule", coord.schedule_keys() == ["all"])
    at(0, 6, 10)
    check("today's slot comes from time_slots", coord.get_current_slot()["isActive"] is True)
    check("is_on_at agrees with get_current_slot", coord.is_on_at(CLOCK.current) is True)

    # --- enforce mode: unchanged behaviour ---------------------------------
    got = await boundary(coord, 0, 10, 0, "on")
    check("enforce: manual ON is turned off at the next slot", got == [f"turn_off:{SWITCH}"], str(got))
    got = await boundary(coord, 0, 6, 15, "off")
    check("enforce: manual OFF during on-period is turned back on", got == [f"turn_on:{SWITCH}"], str(got))

    # --- 3. transitions mode ------------------------------------------------
    coord = make({"control_mode": "transitions"})
    got = await boundary(coord, 0, 6, 0, "off")
    check("transitions: period start turns entity on", got == [f"turn_on:{SWITCH}"], str(got))
    got = await boundary(coord, 0, 6, 15, "off")
    check("transitions: manual OFF inside period is left alone", got == [], str(got))
    got = await boundary(coord, 0, 6, 45, "on")
    check("transitions: period end turns entity off", got == [f"turn_off:{SWITCH}"], str(got))
    got = await boundary(coord, 0, 10, 0, "on")
    check("transitions: manual ON outside period is left alone", got == [], str(got))
    got = await boundary(coord, 0, 11, 0, "on")
    check("transitions: ...and stays on at later slots", got == [], str(got))

    at(0, 6, 20)
    coord.hass.states.set(SWITCH, "off")
    coord.hass.services.calls.clear()
    await coord._control_entities("startup")
    check("transitions: startup/reload mid-period sends nothing", calls(coord) == [], str(calls(coord)))
    for reason in ("conditions", "enabled", "settings"):
        await coord._control_entities(reason)
    check("transitions: condition/enable/settings changes send nothing", calls(coord) == [], str(calls(coord)))

    enforce = make({})
    at(0, 6, 20)
    await enforce._control_entities("startup")
    check("enforce: startup mid-period turns entity on", calls(enforce) == [f"turn_on:{SWITCH}"], str(calls(enforce)))

    # editing the current slot counts as a period start/end
    at(0, 9, 5)
    coord.hass.states.set(SWITCH, "off")
    coord.hass.services.calls.clear()
    await coord.async_toggle_slot(9, 0)
    check("transitions: switching the current slot on turns entity on", calls(coord) == [f"turn_on:{SWITCH}"], str(calls(coord)))
    coord.hass.services.calls.clear()
    await coord.async_toggle_slot(14, 0)
    check("transitions: editing another slot sends nothing", calls(coord) == [], str(calls(coord)))
    coord.hass.states.set(SWITCH, "on")
    await coord.async_toggle_slot(9, 0)
    check("transitions: switching the current slot off turns entity off", calls(coord) == [f"turn_off:{SWITCH}"], str(calls(coord)))

    # unmet activation conditions still block everything
    blocked = make({"control_mode": "transitions", "home_sensors": ["binary_sensor.home"]})
    blocked.hass.states.set("binary_sensor.home", "off")
    got = await boundary(blocked, 0, 6, 0, "off")
    check("transitions: unmet conditions block the period start", got == [], str(got))

    # 30-minute resolution compares with the previous half hour
    half = make({"control_mode": "transitions", "slot_resolution": "30",
                 "time_slots": slots_from({(6, 0), (6, 15)})})
    got = await boundary(half, 0, 6, 0, "off")
    check("transitions 30-min: start at :00", got == [f"turn_on:{SWITCH}"], str(got))
    got = await boundary(half, 0, 6, 30, "on")
    check("transitions 30-min: end at :30", got == [f"turn_off:{SWITCH}"], str(got))

    # --- 2. weekday schedules ----------------------------------------------
    israel_week = ["sun", "mon", "tue", "wed", "thu"]
    ww = make({"schedule_mode": "workweek", "workdays": israel_week, "control_mode": "transitions"})
    check("workweek keys", ww.schedule_keys() == ["workdays", "weekend"], str(ww.schedule_keys()))
    check("new schedules start as copies of the daily one",
          ww.encoded_schedules()["workdays"] == ww.encoded_schedules()["weekend"]
          == Timer24HCoordinator._encode_slots(slots_from(MORNING)))
    at(4, 12, 0)  # Friday
    check("Friday uses weekend schedule (Sun-Thu workweek)", ww.active_schedule == "weekend")
    at(6, 12, 0)  # Sunday
    check("Sunday uses workdays schedule (Sun-Thu workweek)", ww.active_schedule == "workdays")
    check("schedule_days", ww.schedule_days() == {"workdays": ["sun", "mon", "tue", "wed", "thu"], "weekend": ["fri", "sat"]},
          str(ww.schedule_days()))

    # weekend: 08:00-09:00 instead of 06:00-06:45
    await ww.async_clear_all("weekend")
    await ww.async_toggle_hour(8, "weekend")
    enc = ww.encoded_schedules()
    check("editing weekend leaves workdays untouched",
          enc["workdays"] == Timer24HCoordinator._encode_slots(slots_from(MORNING)))
    check("weekend schedule has only 08:00-09:00", enc["weekend"] == "0" * 32 + "1111" + "0" * 60, enc["weekend"])
    check("daily time_slots option is unchanged",
          ww.config_entry.options["time_slots"] == slots_from(MORNING))
    check("schedules saved compactly in options",
          ww.config_entry.options["schedules"]["weekend"] == enc["weekend"])

    got = await boundary(ww, 4, 6, 0, "off")  # Friday 06:00
    check("Friday 06:00 (weekend) does not turn on", got == [], str(got))
    got = await boundary(ww, 4, 8, 0, "off")  # Friday 08:00
    check("Friday 08:00 (weekend) turns on", got == [f"turn_on:{SWITCH}"], str(got))
    got = await boundary(ww, 6, 6, 0, "off")  # Sunday 06:00
    check("Sunday 06:00 (workday) turns on", got == [f"turn_on:{SWITCH}"], str(got))

    try:
        ww.resolve_schedule_key("mon")
        raised = False
    except Exception:  # ServiceValidationError
        raised = True
    check("schedule key not used by the mode is rejected", raised)
    check("no schedule given = today's schedule", ww.resolve_schedule_key(None) == ww.active_schedule)

    # reload from saved options
    reloaded = Timer24HCoordinator(ww.hass, FakeEntry(dict(ww.config_entry.options)))  # type: ignore[arg-type]
    check("schedules survive a reload", reloaded.encoded_schedules() == ww.encoded_schedules())

    # switch to per-day: each day starts from its workweek group
    per_day = Timer24HCoordinator(ww.hass, FakeEntry({**ww.config_entry.options, "schedule_mode": "per_day"}))  # type: ignore[arg-type]
    pd = per_day.encoded_schedules()
    check("per_day with Sun-Thu workdays lists Sunday first", list(pd) == ["sun", "mon", "tue", "wed", "thu", "fri", "sat"], str(list(pd)))
    check("per_day Friday seeded from weekend", pd["fri"] == enc["weekend"])
    check("per_day Sunday seeded from workdays", pd["sun"] == enc["workdays"])
    back = Timer24HCoordinator(ww.hass, FakeEntry({**ww.config_entry.options, "schedule_mode": "daily"}))  # type: ignore[arg-type]
    check("switching back to daily restores the original schedule",
          back.encoded_schedules()["all"] == Timer24HCoordinator._encode_slots(slots_from(MORNING)))

    # copy_schedule
    per_day.async_set_updated_data = lambda *a, **k: None  # type: ignore[method-assign]
    await per_day.async_copy_schedule("fri", ["mon", "tue"])
    pd = per_day.encoded_schedules()
    check("copy_schedule copies onto targets", pd["mon"] == pd["tue"] == pd["fri"] and pd["wed"] != pd["fri"])

    default_week = make({"schedule_mode": "per_day"})
    check("per_day with Mon-Fri workdays lists Monday first",
          default_week.schedule_keys() == ["mon", "tue", "wed", "thu", "fri", "sat", "sun"])
    no_weekend = make({"schedule_mode": "per_day", "workdays": list(coordinator_module.WEEKDAYS)})
    check("per_day without a weekend lists Monday first", no_weekend.schedule_keys()[0] == "mon")

    # --- 5. midnight between different day schedules -----------------------
    late = make({"schedule_mode": "per_day", "control_mode": "transitions"})
    late.async_set_updated_data = lambda *a, **k: None  # type: ignore[method-assign]
    await late.async_clear_all("mon")
    await late.async_clear_all("tue")
    await late.async_set_slots([{"hour": 23, "minute": 45, "isActive": True}], "mon")
    await late.async_set_slots([{"hour": 0, "minute": 0, "isActive": True}], "tue")
    got = await boundary(late, 1, 0, 0, "on")  # Tue 00:00, Mon 23:45 was on
    check("period continuing past midnight is not an edge", got == [], str(got))
    got = await boundary(late, 1, 0, 15, "on")
    check("period ending after midnight turns off", got == [f"turn_off:{SWITCH}"], str(got))
    got = await boundary(late, 0, 23, 45, "off")  # Mon 23:45 start (Mon 23:30 off)
    check("period starting late Monday turns on", got == [f"turn_on:{SWITCH}"], str(got))


asyncio.run(run())

failed = 0
for name, ok, detail in results:
    failed += not ok
    print(f"{'PASS' if ok else 'FAIL'}  {name}" + ("" if ok else f" — {detail}"))
print(f"\n{len(results) - failed}/{len(results)} checks passed")
sys.exit(1 if failed else 0)
