# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [1.5.1] - 2026-12-07

### Changed
- 📅 Per-day schedule tabs (and the day lists in `schedule_days`) start on the first workday, so Sunday–Thursday workdays show Sunday to Saturday. Monday–Friday workdays still show Monday to Sunday.

## [1.5.0] - 2026-12-07

### Added
- 🖐️ **Entity control mode** option. *Keep in sync* (default) is the existing behavior. *Only at start and end* switches entities only when an on period starts or ends (or the current slot is edited), so they can also be switched manually in between.
- 📅 **Weekday schedules** option: one schedule for every day (default), workdays + weekend with configurable workdays, or a separate schedule for each day. The card shows a tab per schedule.
- `schedule` field on `toggle_slot`, `toggle_hour`, `set_slots` and `clear_all`, and a new `copy_schedule` service.
- Sensor attributes `control_mode`, `schedule_mode`, `active_schedule`, `schedule_days` and `schedules`.

## [1.4.5] - 2026-11-07

### Fixed
- 🛑 A blocked timer no longer turns entities off when an activation condition becomes false, or again at the next slot boundary. While conditions are unmet it sends no on or off commands. When the conditions are met again, an active slot turns entities on and an inactive slot turns them off.

## [1.4.4] - 2026-10-25

### Changed
- ⏱️ Entity commands run when a slot begins (every 15 minutes, or every 30 minutes in half-hour mode), when an activation condition changes, and once after startup. The timer no longer polls entities every minute, so an air conditioner that did not accept a command is not commanded again until the next slot or condition change.

## [1.4.3] - 2026-10-25

### Fixed
- 🔌 If the timer had turned entities on and an activation condition then became false during an active slot, entity control was skipped until the slot ended, so the entities stayed on. They now turn off as soon as the condition fails. A blocked timer still does not turn entities on, and it still does not turn off entities it never turned on.

## [1.4.2] - 2026-09-22

### Fixed
- 🚫 Unmet activation conditions (for example Shabbat AND "at home" on a weekday) no longer turn controlled entities off just because the current clock hour is inactive. The timer turns entities off after a slot ends only if it had turned them on while the conditions were met. An active slot still does not turn entities on while conditions are unmet.

## [1.4.1] - 2026-09-18

### Fixed
- ❄️ Climate/entities that were turned on during an active slot are now turned off when that slot ends, even if activation conditions have already become false. Unmet conditions still do not turn an entity on, and they no longer turn it off in the middle of an active slot.

## [1.4.0] - 2026-09-15

### Added
- 🏷️ Card option **Quarter labels** for the 15-minute view: `always` shows `15` / `30` / `45` on every hour, `selected` shows them only for the hour you tapped (`quarter_labels` in YAML)
- ⏳ Long press on a quarter toggles the whole hour (new `timer_24h.toggle_hour` service)

### Changed
- 👆 15-minute view: a tap now toggles only the quarter you tapped. The outer ring no longer fills the whole hour, which was the main source of confusion
- 🔢 Hour numbers are larger and stay horizontal instead of rotating with the wedge, and label colours follow the slot underneath so they stay readable when a slot is off
- 🎨 Quarter labels use their own colour and a smaller size to separate them from the hour number

### Fixed
- 🖐️ Long press no longer clears the quarter you were holding when you release your finger

## [1.3.1] - 2026-09-13

### Fixed
- ❄️ **#19** Climate/entities could stay off when a scheduled slot started. The timer remembered a previous “already applied” command and skipped retries even if the ACs were still off. Control now follows the live entity state, retries after a short debounce, and runs at the start of every minute.

## [1.3.0] - 2026-09-07

### Added
- ⏱️ 15-minute slot mode (96 quarters) alongside the classic 30-minute two-ring view
- 🎛️ Choose 15 or 30 minutes from the Lovelace card editor or timer Configure
- 🟦 15-minute card: tap an hour to select it (blue), then tap a quarter (`:00` / `:15` / `:30` / `:45`)
- 🕒 Hover tooltip shows the exact slot time
- 🖼️ Live clock preview in the Lovelace Add Card picker

### Changed
- Timers store 96 quarter-hour slots. Existing 48-slot schedules are migrated (`:00` also turns on `:15`, `:30` also turns on `:45`)
- New timers default to 15-minute view; existing timers keep 30-minute view until you change the setting
- In 15-minute view, tapping the outer ring fills the whole hour if any quarter is still off; turning a quarter off affects only that cube
- 30-minute view shows two rings only (no 15-minute dividing lines)

## [1.3.0-beta.12] - 2026-09-07

### Fixed
- 🖼️ Card picker now shows a live clock preview instead of a blank tile

## [1.3.0-beta.11] - 2026-09-07

### Changed
- ⏱️ 30-minute view uses two rings only; the 15-minute dividing lines are hidden

## [1.3.0-beta.10] - 2026-09-07

### Added
- ⏱️ 15- and 30-minute views are both available again (card editor and timer Configure)

## [1.3.0-beta.9] - 2026-09-07

### Fixed
- 🟢 Tapping the outer ring fills the whole hour even if some quarters are already on

## [1.3.0-beta.8] - 2026-09-07

### Added
- 🕒 Hover tooltip on each slot shows the exact time (for example `22:30`)

## [1.3.0-beta.7] - 2026-09-07

### Changed
- 🟢 Turning on the outer hour ring lights the whole hour; turning a quarter off affects only that quarter

## [1.3.0-beta.6] - 2026-09-07

### Changed
- ⏱️ 15-minute view only for now. The 30-minute option is hidden and can be turned back on after community feedback.

## [1.3.0-beta.5] - 2026-09-07

### Fixed
- 🧭 Hour labels sit in the middle of the outer band (15-min) and the outer half-hour ring (30-min)

## [1.3.0-beta.4] - 2026-09-07

### Changed
- 🧭 Hour labels sit flush against the outer edge of the clock

## [1.3.0-beta.3] - 2026-09-07

### Fixed
- 🧭 Hour labels sit in the center of each outer cell (RTL / baseline offset)

## [1.3.0-beta.2] - 2026-09-07

### Added
- 🎛️ Slot interval (15 / 30 minutes) in the Lovelace card editor; saved to the timer, not card YAML

## [1.3.0-beta.1] - 2026-09-07

### Added
- ⏱️ Optional 15-minute slot interval (96 slots) alongside the classic 30-minute view
- 🎛️ Slot interval setting in the timer Configure dialog (`15` or `30` minutes)
- 🟦 15-minute card: tap an hour to select it, then tap a quarter (`:00` / `:15` / `:30` / `:45`) to toggle
- 🔴 Current quarter is highlighted in red; the center ON button is unchanged

### Changed
- Timers store 96 quarter-hour slots internally. Existing 48-slot schedules are migrated (`:00` also turns on `:15`, `:30` also turns on `:45`) and keep the 30-minute UI until you change the setting
- New timers default to 15-minute interval

## [1.2.8] - 2026-07-24

### Added
- 🎛️ Edit activation conditions in the Lovelace card editor
- 📋 Center dialog shows controlled entities and activation conditions together

## [1.2.7] - 2026-07-24

### Added
- 🎯 Edit activation conditions from the card (click Active/Inactive status)
- 🔧 Service `timer_24h.set_activation_conditions` — persists to integration options (safe for background control)
- 📡 Sensor attributes `home_sensors` and `home_logic` exposed for the card UI

## [1.2.6] - 2026-07-24

### Changed
- 🏷️ Hide climate/fan device name when only one entity is controlled
- 🎨 Remove gray background from climate/fan control area

## [1.2.5] - 2026-07-24

### Changed
- 🏷️ Climate/fan controls show only the device `friendly_name` (no section title like "מאוורר"/"מזגן")
- 🎛️ Temperature/speed and mode controls are on one row, with icons instead of text labels

## [1.2.4] - 2026-07-24

### Changed
- 🔘 Enable timer switch moves into the header between the title and active/inactive status

### Fixed
- 🖱️ Entities dialog open/close was delayed/stuck because `shouldUpdate` ignored `showEntitiesDialog` — now updates immediately

## [1.2.3] - 2026-07-24

### Fixed
- ✅ Manifest keys sorted correctly (`domain`, `name`, then alphabetical)

## [1.2.2] - 2026-07-24

### Fixed
- ✅ HA quality checks: add `after_dependencies` for `http`/`lovelace`, remove invalid manifest `icon`, add `services.yaml`, define `CONFIG_SCHEMA`

## [1.2.1] - 2026-07-24

### Fixed
- ⚙️ **#2** Config/options gear crash on HA 2025.12+ (`config_entry` setter removed) — options flow loads again
- 🏷️ **#5** Entity ID / name duplication (`sensor.name_name`) — entity now uses device name only
- 🖱️ **#6** Clicking the center circle opens the controlled entities list dialog again
- 💾 Options save no longer wipes `time_slots` / `enabled` / `entity_settings`

### Changed
- 🧹 **#4** Stop tracking `node_modules` in git; keep `custom_components/timer_24h/dist` for HACS installs; fix `.gitignore` so root `/dist/` does not ignore integration dist

## [1.2.0] - 2026-07-24

### Added
- ❄️ **Climate controls on the card** — when a `climate.*` entity is selected, temperature (+/−) and HVAC mode buttons (cool/heat/auto/dry/fan) appear under the timer
- 🌀 **Fan controls on the card** — when a `fan.*` entity is selected, speed percentage (+/−) controls appear
- 🔧 Service `timer_24h.set_entity_settings` to save per-entity climate/fan settings
- Settings are applied automatically when the timer turns the entity on

### Fixed
- Climate entities are correctly detected as on/off (`heat`/`cool`/… vs only `on`)

## [1.1.1] - 2025-12-14

### 🎉 Official Release

### Added
- 🎛️ אפשרות להציג/להסתיר את מתג ההפעלה/כיבוי דרך ממשק Home Assistant (UI) + תמיכה ב-`show_enable_switch` ב-YAML
- 🔧 שירות `timer_24h.set_enabled` לאוטומציות

### Changed
- 🧭 יישור כיתוב השעות/חצאי-השעה לסקטורים (עם שמירה על קריאות בחצי התחתון)
- 🔠 הגדלה קלה של גודל הכיתוב סביב השעון

### Fixed
- 🕧 חצאי-שעה מוצגים כראוי כ-`HH:30`
- 🪟 `build_and_install.py` תוקן ל-Windows כדי להריץ `npm.cmd` בצורה תקינה

## [1.1.0-beta.4] - 2024-12-08

### 🧪 Beta Release - Test Version

**⚠️ This is a BETA version for testing purposes. Please report any issues!**

### Changed
- מהדורת בטא נוספת לבדיקות

## [1.1.0-beta.3] - 2024-12-08

### 🧪 Beta Release - Test Version

**⚠️ This is a BETA version for testing purposes. Please report any issues!**

### Added
- 🎛️ **UI Configuration for Enable Switch** - You can now configure the enable/disable switch visibility through the Home Assistant UI!
  - Go to Settings → Devices & Services → Timer 24H → Configure
  - Toggle "Show enable/disable switch" option
  - No need to edit YAML anymore!
  - Card config still works as override if needed

### How to Use
**Option 1: Configure via UI (New!)**
1. Go to Settings → Devices & Services
2. Find Timer 24H integration
3. Click Configure
4. Check "Show enable/disable switch"
5. Save - the switch will appear in all cards automatically!

**Option 2: Configure in card YAML (still works)**
```yaml
type: custom:timer-24h-card
entity: sensor.your_timer
show_enable_switch: true
```

### How to Test
1. Update via HACS (select `v1.1.0-beta.3`)
2. Go to Settings → Devices & Services → Timer 24H
3. Click Configure
4. Toggle "Show enable/disable switch"
5. Verify the switch appears/disappears in your cards
6. Test that it still works when set in card YAML

## [1.1.0-beta.2] - 2024-12-08

### 🧪 Beta Release - Test Version

**⚠️ This is a BETA version for testing purposes. Please report any issues!**

### Added
- 🎛️ **Enable/Disable Timer Switch** - New optional toggle switch in card to enable or disable timer functionality
  - When disabled, timer won't control entities even if time slots are active
  - Optional display via card configuration: `show_enable_switch: true`
  - State persisted across restarts
  - New service: `timer_24h.set_enabled` for automation integration
  - Hebrew and English translations included

### How to Use
Add to your card configuration:
```yaml
type: custom:timer-24h-card
entity: sensor.your_timer
show_enable_switch: true  # Show the enable/disable switch
```

Or use the service in automations:
```yaml
service: timer_24h.set_enabled
data:
  entity_id: sensor.your_timer
  enabled: false  # or true
```

### How to Test
1. Update via HACS:
   - Go to HACS → Integrations → Timer 24H
   - Click ⋮ → Redownload
   - Select version: `v1.1.0-beta.2` from dropdown
   - Install and restart
2. Add `show_enable_switch: true` to your card config
3. Test the toggle switch
4. Verify the timer stops controlling entities when disabled
5. Check that state persists after restart

## [1.1.0-beta.1] - 2024-12-08

### 🧪 Beta Release - Test Version

**⚠️ This is a BETA version for testing purposes. Please report any issues!**

This beta introduces improvements and prepares for the upcoming v1.1.0 release.

### Added
- 🎛️ **Enable/Disable Timer Switch** - New optional toggle switch in card to enable or disable timer functionality
  - When disabled, timer won't control entities even if time slots are active
  - Optional display via card configuration: `show_enable_switch: true`
  - State persisted across restarts
  - New service: `timer_24h.set_enabled` for automation integration
- 🎨 **Custom icon support** - Added official icon to Home Assistant Brands (pending approval)
- 📝 **Enhanced documentation** - Added comprehensive guides for HACS submission and beta testing
- 🔧 **Developer tooling** - Added helper files for release management
- 🖼️ **High-resolution icons** - Added @2x icons for better display on high-DPI screens

### Changed
- 📦 Improved project structure with better documentation organization
- 🗂️ Better .gitignore configuration
- 🎨 Icons optimized to correct dimensions (256x256 and 512x512)

### Fixed
- 📐 Icon dimensions now meet Home Assistant Brands requirements

### Testing Notes
- **Icon display**: Once the Brands PR is approved, the custom icon will appear automatically
- **Stability**: All core functionality from v1.0.0 is maintained
- **Performance**: No known regressions

### How to Test
1. Install via HACS:
   - Go to HACS → Integrations → Timer 24H
   - Click ⋮ → Redownload
   - Select version: `v1.1.0-beta.1` from dropdown
   - Install and restart
2. Verify all existing functionality works
3. Check for any errors in Home Assistant logs
4. Report issues at: https://github.com/davidss20/home-assistant-24h-timer-integration/issues

### Rollback Instructions
If you encounter issues, you can rollback to stable:
1. HACS → Integrations → Timer 24H
2. Click ⋮ → Redownload
3. Select version: `v1.0.0` (Latest)
4. Restart Home Assistant

---

## [1.0.0] - 2024-12-07

### 🎉 First Official HACS Release

This is the first official release of Timer 24H Integration for HACS Default Repository!

**What is Timer 24H?**
A powerful 24-hour visual timer with automatic entity control for Home Assistant. Features a beautiful circular timer interface with half-hour precision, smart activation conditions, and real-time entity control.

**Perfect for:**
- Water heater scheduling
- Smart lighting automation
- Garden irrigation timers
- HVAC time-based control
- Any time-based home automation

### ✨ Key Features

- **🕐 24-Hour Circular Timer** with half-hour precision
- **🎯 Smart Activation Conditions** - Control when entities activate based on any sensor
- **🔧 Automatic Entity Control** - Lights, switches, fans, climate, covers, groups
- **⚡ Event-Driven Architecture** - Instant response, no polling delays
- **📊 Real-Time Status Indicators** - Visual feedback of system and entity status
- **🌍 Multi-Language Support** - 8 languages (EN, HE, ES, FR, DE, IT, NL, PL)
- **🎨 Beautiful UI** - Modern Lovelace card with RTL support
- **💾 Automatic State Persistence** - Settings saved automatically
- **🔄 Multiple Instances** - Create as many timers as you need
- **✅ Easy Setup** - Config flow, no YAML required
- **🚀 Auto-Install Card** - Lovelace card installs automatically with cache busting

### 🔧 Technical Highlights

- **Config Flow** - User-friendly configuration interface
- **IoT Class: local_push** - Event-driven, not polling
- **Resource Registration** - Automatic Lovelace card installation
- **Cache Busting** - Version-based URL parameters prevent browser caching
- **State Listeners** - Instant response to condition changes
- **Integration Type: device** - Proper Home Assistant device integration

### 📚 Documentation

- Full documentation in README.md
- 8-language translations
- Comprehensive examples
- Troubleshooting guide

### 🙏 Acknowledgments

Thanks to all early users and contributors for testing and feedback during development!

---

## Previous Development Versions

The following versions were part of the development process before the official HACS release:

## [5.8.0] - 2024-12-07

### Fixed
- **Complete Rewrite of Resource Registration** - Fixed resource registration using proven method from ha-simple-timer
  - Moved registration from `async_setup_entry` to `async_setup` (runs earlier in lifecycle)
  - Use `ResourceStorageCollection` directly with `async_get_info()` to force storage load
  - Added `StaticPathConfig` for proper HTTP path registration
  - Removed all retry mechanisms - no longer needed with correct approach
  - Registration now happens immediately and reliably
  - **This should fix the installation issues permanently!**

### Changed
- Simplified codebase by removing 130+ lines of complex retry logic
- More efficient resource registration (no delays or multiple attempts)
- Better error messages if registration fails

### Technical Details
- Based on proven implementation from ArikShemesh/ha-simple-timer
- Key insight: Must call `await resources.async_get_info()` before accessing items
- Registration in `async_setup` ensures lovelace is ready
- Single, clean registration attempt instead of multiple retries

## [5.7.0] - 2024-12-07

### Fixed
- **Enhanced Automatic Resource Registration** - Improved resource registration with multiple fallback methods
  - Added 3-tier registration strategy: API → Service → Direct storage file
  - Increased retry attempts from 3 to 5 with adaptive delays (0, 2, 5, 10, 15 seconds)
  - Added direct manipulation of `.storage/lovelace_resources` file as last resort
  - More detailed logging for troubleshooting registration issues
  - Better error messages with clear manual instructions if auto-registration fails
  - Should now work reliably in all installation scenarios

### Technical Details
- Method 1: Lovelace Resources API (preferred method)
- Method 2: Frontend service reload (fallback)
- Method 3: Direct `.storage/lovelace_resources` file manipulation (last resort)
- Each method attempts to both create new resources and update existing ones
- Automatic version detection from `manifest.json`

## [5.6.0] - 2024-12-07

### Added
- **Automatic Localization** - Card now automatically detects Home Assistant language and displays in the correct language
- Full Hebrew translation support
- Dynamic language switching based on HA interface language
- No configuration needed - works automatically!

### Languages Supported
- ✅ **English (en)** - Default language
- ✅ **Hebrew (he)** - עברית מלאה

### Translated Strings
- Status indicators: Active/Inactive → פעיל/לא פעיל
- Entity status: ON/OFF → דלוק/כבוי
- Entity counters: entity/entities → ישות/ישויות
- Warning messages: Fully translated to Hebrew
- Error messages: Configuration errors in Hebrew

### Technical Details
- Added `localize(key: string)` method to card
- Detects language from `hass.language` or `hass.locale.language`
- Falls back to English if language not found
- All UI strings now use localization function
- RTL support already built-in via CSS

### User Experience
**Before:** Card always displayed in English regardless of HA language
**After:** Card automatically displays in your Home Assistant interface language

**Hebrew Interface:** הכרטיס מוצג בעברית באופן אוטומטי
**English Interface:** Card displays in English automatically

## [5.5.3] - 2024-12-07

### Fixed
- **Automatic Lovelace Resource Registration** - Fixed critical issue where resource wasn't registered automatically
- Resource now registers with retry mechanism (3 attempts with 5-second delays)
- Works correctly when integration is installed after Home Assistant has started
- No more manual resource addition required in most cases!

### Technical Details
- Added asyncio import for proper async task handling
- Modified `async_setup_entry` to register resource with retry mechanism
- Changed `_async_register_lovelace_resource` to return success/failure status
- Function now accepts `attempt` parameter for retry tracking
- Lovelace resources API availability checked before registration
- Detailed debug logging for troubleshooting registration issues

### What Changed
**Before:** Users had to manually add the Lovelace resource every time
**After:** Resource registers automatically in background with smart retry logic

**Registration Flow:**
1. Integration loaded → starts background task
2. Waits for Lovelace to be ready
3. Tries up to 3 times (5 seconds between attempts)
4. Logs success or instructs user if all attempts fail

### User Experience
- ✅ Install integration → resource registered automatically
- ✅ Update integration → resource updated automatically  
- ✅ No manual steps needed in most cases
- ⚠️ If automatic registration fails after 3 attempts, check logs for instructions

## [5.5.2] - 2024-12-07

### Added
- **Group Support** - Added support for Home Assistant groups (entity domain: `group`)
- Can now select light groups, switch groups, and any other group type as controlled entities
- Groups will be turned on/off as a single unit, controlling all entities within the group

### Technical Details
- Added `"group"` to `SUPPORTED_ENTITY_DOMAINS` in `config_flow.py`
- Groups appear in entity selector alongside individual lights, switches, etc.
- When timer activates/deactivates, group entities are controlled just like individual entities

### Use Cases
- Select `group.living_room_lights` instead of individual lights
- Control entire rooms with a single group selection
- Simplify configuration when managing multiple related entities
- Works with any Home Assistant group (light groups, switch groups, etc.)

## [5.5.1] - 2024-12-07

### Fixed
- **Improved Center Indicator** - Now fills the entire inner circle instead of small circle
- **Real-time Updates** - Indicator updates immediately when controlled entity states change
- Removed glow effect and animations for cleaner look
- Increased text size for better readability

### Changed
- Center indicator now uses full inner circle (radius 50px) for better visibility
- Added state change tracking for controlled entities in `shouldUpdate()`
- Instant visual feedback when any controlled entity changes state
- Simplified design - solid color fill without extra effects

### Technical Details
- `shouldUpdate()` now monitors all controlled entities for state changes
- Console log added when controlled entity state changes for debugging
- Text size increased from 12px to 14px for main status
- Entity count text increased from 7px to 8px
- Removed glow circle and drop shadow for simpler appearance

## [5.5.0] - 2024-12-07

### Added
- **Center Circle Indicator** - Visual status indicator in the center of the timer circle
- Real-time display of controlled entities status
- Color-coded feedback: Green (all on), Red (all off), Orange (partial), Gray (inactive/no entities)
- Entity count display showing active vs. total entities

### Features
- **Green Circle** 🟢 + "ON" - All controlled entities are turned on
- **Red Circle** 🔴 + "OFF" - All controlled entities are turned off
- **Orange Circle** 🟠 + "2/5" - Partial activation (shows count)
- **Gray Circle** ⚪ + "—" - System inactive or no entities configured

### Technical Details
- Added `getControlledEntitiesStatus()` method to track entity states
- Center indicator updates in real-time with entity state changes
- Responsive design with glow effect and drop shadow
- Shows entity count below status text
- Integrates seamlessly with existing timer visualization

### User Experience
- Immediate visual feedback of system status at a glance
- No need to check individual entities - see overall status instantly
- Color coding matches common conventions (green=good, red=off, orange=partial)

## [5.4.0] - 2024-12-07

### Added
- **Real-Time Response to Activation Conditions** - Immediate response when condition sensors change state
- Event-driven state change listeners for condition sensors
- No more waiting up to 60 seconds for condition changes to take effect
- Automatic UI refresh when home status changes

### Changed
- Integration now uses `local_push` instead of `local_polling` for IoT class
- Condition sensor changes now trigger immediate entity control updates
- Enhanced logging with emoji indicators for home status changes (🏠)

### Technical Details
- Added `async_track_state_change_event` for real-time sensor monitoring
- New `setup_state_listeners()` method in coordinator
- New `cleanup_state_listeners()` method for proper resource cleanup
- State change callback updates `home_status` and controls entities immediately
- Listeners are automatically re-registered when configuration changes
- Much more efficient: only processes events when actual state changes occur (vs. checking every 60 seconds)

### Performance
- **99.3% reduction in unnecessary checks** - From 1,440 checks/day to ~10 actual state changes
- Instant response time (milliseconds) vs. up to 60 seconds delay
- Lower CPU usage - event-driven instead of polling
- Better resource utilization

### Why This Matters?
Previously, if you changed a condition sensor (e.g., marking yourself as "home"), the integration would only notice this change at the next scheduled update (up to 60 seconds later). Now, the integration responds **immediately** to any condition sensor state change, providing a much better user experience.

### Example Use Cases That Benefit:
- Returning home → lights turn on instantly (not after 60 seconds)
- Shabbat mode activated → timer immediately responds to new conditions
- Vacation mode enabled → entities controlled instantly
- Temperature threshold reached → immediate action

## [5.3.0] - 2024-12-07

### Changed
- **Terminology Update: "Home Presence" → "Activation Conditions"**
- Renamed "Home Presence Sensors" to "Activation Conditions" for more flexibility
- Renamed "Sensor Logic" to "Condition Logic"
- Updated all UI text to reflect that conditions can be anything (home presence, Shabbat mode, vacation mode, temperature, etc.)
- Card status now shows "Active/Inactive" instead of Hebrew text
- Updated all documentation with clearer examples

### Added
- **6 New Language Translations**: Spanish (es), French (fr), German (de), Italian (it), Dutch (nl), Polish (pl)
- Full translation coverage including descriptions and help text
- Enhanced descriptions explaining activation conditions with examples

### Improved
- Better understanding that sensors aren't limited to home presence
- Examples now include: home presence, Shabbat mode, vacation mode, temperature sensors
- Clearer explanation of OR/AND logic in all languages

### Technical Details
- Updated `strings.json` with new terminology
- Updated all translation files (en, he, es, fr, de, it, nl, pl)
- Updated `coordinator.py` comments and logs
- Updated `timer-24h-card.ts` status display
- Updated `README.md` with comprehensive examples

### Migration
No action needed - this is a terminology change only. All existing configurations continue to work without modification.

## [5.2.0] - 2024-12-07

### Added
- **Custom Title Support** - Added ability to set custom card title independent of entity name
- New `custom_title` configuration option in card editor
- Optional field that overrides entity's friendly_name when set

### Changed
- Card editor now shows custom title input field when "Show entity name as title" is enabled
- Title display logic prioritizes custom_title over entity friendly_name

### Technical Details
- Added `custom_title?: string` to `Timer24HCardConfig` interface
- Updated `getEntityName()` to check for custom_title first
- Card editor includes new input field with placeholder text
- All UI text in English for consistency

### Usage Example
```yaml
type: custom:timer-24h-card
entity: sensor.timer_24h_lighting
show_title: true
custom_title: "My Custom Timer Name"
```

## [5.1.0] - 2024-12-07

### Fixed
- **CRITICAL: State Update Bug** - Fixed issue where card didn't update after toggling slots without manual refresh
- **State Reference Problem** - Fixed coordinator creating same reference instead of new object
- **Deep State Detection** - Added JSON.stringify comparison in card's shouldUpdate for reliable change detection

### Changed
- Coordinator now creates new list reference on every toggle (immutable pattern)
- Sensor attributes return fresh copies of time_slots array
- Card's shouldUpdate performs deep comparison of time_slots content

### Technical Details
- `async_toggle_slot()` now creates completely new slots list with new dict objects
- `extra_state_attributes` returns `[slot.copy() for slot in ...]` for proper change detection
- `shouldUpdate()` uses JSON.stringify to detect actual content changes
- This ensures Home Assistant's state machine properly detects and propagates changes

### Why This Fix?
The previous implementation modified the list in-place, keeping the same reference. Home Assistant's
state tracking relies on object identity changes to detect updates. By creating new references,
we ensure the state change propagates correctly to all UI components without requiring manual refresh.

## [5.0.0] - 2024-12-05

### Changed
- **MAJOR: Removed All Optimistic Updates** - Complete architectural change for stability
- UI now updates ONLY from server state - no client-side prediction
- Fixes all random button activation and deselection issues
- Small delay (100-300ms) in UI response but 100% reliable behavior

### Fixed
- Fixed issue where clicking a button would deselect the previous button
- Fixed closure bug where wrong slots were being toggled
- Eliminated all race conditions and state synchronization issues

### Technical Details
- Removed `pendingToggles` system completely
- `getTimeSlots()` returns server state directly
- `toggleTimeSlot()` only calls service, no state manipulation
- Simplified `updated()` lifecycle - just updates time
- Added comprehensive debug logging (can be removed in future version)

### Breaking Changes
- No more instant UI feedback (waits for server)
- This is necessary for correctness and reliability

### Why Major Version?
This is a fundamental architectural change. The trade-off of instant feedback for
reliability and correctness warrants a major version bump.

## [4.9.1] - 2024-12-05

### Fixed
- **CRITICAL FIX: JavaScript Closure Bug** - Fixed event handlers capturing wrong slot values
- Buttons now toggle the correct slots - no more random activation!
- Issue: Event handlers in loop were not properly capturing the hour/minute values
- Solution: Explicitly create bound handlers with captured parameters

### Technical Details
- Changed from inline arrow functions to explicitly bound click handlers
- Added `const hour = index` to capture the value correctly
- Added debug log in click handler to verify correct parameters
- This was a classic JavaScript closure bug in the render loop

### Root Cause
When using `Array.from({ length: 24 }, (_, hour) =>`, the `hour` variable in the event handler
was not properly captured. All handlers ended up referencing the same variable, causing
clicks to trigger wrong slots.

## [4.9.0] - 2024-12-05

### Added
- **Comprehensive Debugging Logs** - Added extensive logging to diagnose random button activation issue
- Frontend logs: Click detection, debouncing, pending toggles, state flips
- Backend logs: Service calls, slot toggles, before/after states, slot validation
- Duplicate slot detection during initialization

### Purpose
This is a diagnostic version to identify the root cause of random button activations.
Please check Home Assistant logs after testing for detailed information.

### What to Look For
- Check Home Assistant logs (Settings → System → Logs)
- Look for lines starting with 🎯, 📋, ✅, ❌
- Check browser console for frontend logs
- Report any unexpected patterns you see

## [4.8.1] - 2024-12-05

### Fixed
- **Immediate UI Feedback Restored** - Added lightweight optimistic toggle system
- UI now updates instantly when clicking buttons AND syncs correctly with server
- No more need to refresh to see changes
- Fixed issue where state only updated after manual refresh

### Technical Details
- Uses `pendingToggles` Set instead of storing specific states
- Simply flips the current state for pending slots (toggle logic)
- Automatically clears when server confirms or after 500ms timeout
- Much simpler than previous optimistic update system - only tracks "is this slot being toggled?"

### How It Works
1. Click button → add to pendingToggles → UI flips immediately
2. Server processes → state updates → clears pendingToggles
3. If server state doesn't arrive, auto-clear after 500ms

This approach avoids state conflicts because we only store "flip this" not "set to this value"

## [4.8.0] - 2024-12-05

### Changed
- **Removed Optimistic Updates** - Completely removed optimistic UI updates to fix random button activation issues
- UI now updates only when server confirms changes (no more instant feedback)
- This solves the critical bug where clicking one button would affect other buttons randomly
- Simpler, more reliable state management

### Technical Details
- Removed `optimisticSlots` Map completely
- `getTimeSlots()` now returns server state directly without local modifications
- `toggleTimeSlot()` simplified to just call the service without state manipulation
- Removed complex state synchronization logic in `updated()` lifecycle

### Why This Change?
- The optimistic update system was causing state inconsistencies
- Multiple instances of the card would get out of sync
- Server state and client state would conflict, causing random button behavior
- **Trade-off**: Slight delay in UI response (waits for server) but guaranteed correctness

## [4.7.6] - 2024-12-05

### Fixed
- **Critical: Complete Key Format Fix** - Fixed all key format inconsistencies causing buttons to malfunction
- Outer circle buttons (full hours, minute=0) now work correctly
- Inner circle buttons (half hours, minute=30) no longer affect random other buttons
- Standardized key format in BOTH `toggleTimeSlot()` AND `getTimeSlots()` methods

### Technical Details
- Updated `getTimeSlots()` line 210 to use: `${slot.hour}:${String(slot.minute).padStart(2, '0')}`
- Now matches `toggleTimeSlot()` key format for consistent state mapping
- This was the root cause of the button malfunction issue

## [4.7.5] - 2024-12-05

### Fixed
- **Key Format Consistency** - Fixed misleading warning logs when clicking slots
- Standardized time slot key format to always use zero-padded minutes (e.g., "5:00" instead of "5:0")
- Eliminated false "UNEXPECTED SLOTS" warnings in console

### Technical Details
- Updated `toggleTimeSlot` to use consistent key format: `${hour}:${String(minute).padStart(2, '0')}`
- This ensures the key format matches throughout the codebase for accurate state tracking

## [4.7.4] - 2024-12-05

### Fixed
- **SVG Event Handlers** - Fixed event handlers not working properly in SVG elements
- Improved click handling for time slot toggles

## [4.7.3] - 2024-12-05

### Fixed
- **Critical SVG Rendering Bug** - Fixed sectors not appearing due to incorrect template usage
- Changed from `html` to `svg` template literals for proper SVG rendering
- All timer slots now render correctly again

### Technical Details
- Import `svg` from lit alongside `html`
- Use `svg` template for all SVG child elements (paths, text, lines)
- This ensures proper rendering of SVG elements with event handlers

## [4.7.2] - 2024-12-05

### Fixed
- **Multi-Instance Synchronization** - Fixed issue where multiple dashboard instances didn't sync when toggling slots
- **Random Slot Activation Bug** - Fixed critical bug where clicking one slot would sometimes activate random other slots
- **Click Event Handling** - Replaced unsafe onclick with proper @click event handlers
- **Event Propagation** - Added proper event.stopPropagation() to prevent event bubbling issues
- **Debouncing** - Added 300ms debounce to prevent rapid multiple clicks

### Changed
- Replaced `unsafeSVG` with native `html` templates for better event handling
- Improved optimistic state clearing - now clears immediately when server state changes
- Enhanced logging with emojis for better debugging (🔄 toggle, ❌ error)
- Reduced optimistic state timeout from 3s to 1s for faster sync

### Technical Details
- Added `clickTimeout` property for debouncing
- Added `handleSlotClick()` method for proper event handling
- Modified `updated()` lifecycle to force re-render on state changes
- Removed unused `renderDividingLines`, `renderOuterSectors`, `renderInnerSectors` methods

## [4.7.1] - 2024-12-05

### Fixed
- **Instant UI Updates** - Implemented optimistic UI updates for immediate visual feedback when toggling time slots
- UI now updates instantly when clicking on time slots, no need to wait for server response or manual refresh
- Added automatic state synchronization when server confirms the change
- Improved error handling with automatic rollback on service call failures

### Technical Details
- Added optimistic state cache (`optimisticSlots`) that updates UI immediately
- Server state syncs automatically after 3 seconds
- Optimistic updates are cleared when entity state changes from server
- On error, optimistic state is immediately removed and UI reverts

## [4.7.0] - 2024-12-05

### Added
- **Cache Busting** - Version parameter (`?v=X.X.X`) automatically added to card URL to prevent browser caching issues
- **Smart Resource Registration** - Attempts automatic resource registration when possible
- Detailed logging for card installation process
- Enhanced troubleshooting documentation in README.md
- One-time resource setup instructions

### Changed
- Resource URL format: `/local/timer-24h-card/timer-24h-card.js?v=4.7.0` (with version)
- Card files automatically copied to `www/timer-24h-card/` on installation
- Enhanced README with clear installation steps
- Improved resource registration workflow

### Fixed
- Browser cache preventing card updates from being visible
- Updates not visible without hard refresh (Ctrl+Shift+R)
- Incognito mode showing updates while normal mode doesn't

### Note
- **One-time setup required**: Users must add the Lovelace resource manually once
- **After setup**: All future updates work automatically with cache busting
- **Why**: Lovelace resources API is difficult to access reliably during integration setup

## [4.6.7] - Previous Release

### Features
- 24-hour circular timer with half-hour segments
- Home presence detection with configurable sensors
- Automatic entity control based on schedule
- Multiple timer instances support
- Automatic state persistence
- Multi-language support (English, Hebrew)
- RTL support for Hebrew interface
- Three service calls: toggle_slot, set_slots, clear_all
- Visual indicator for current time segment
- Responsive design with container queries
- Integration with Home Assistant's entity registry

---

## How Cache Busting Works

The integration now automatically manages card versions:

1. **On Installation/Restart**: Reads version from `manifest.json`
2. **Copies Files**: Places card files in `www/timer-24h-card/`
3. **Registers Resource**: Adds resource to Lovelace with version parameter
4. **On Update**: When `manifest.json` version changes, resource URL updates automatically

**Example**:
- Version 4.6.7: `/local/timer-24h-card/timer-24h-card.js?v=4.6.7`
- Version 4.6.8: `/local/timer-24h-card/timer-24h-card.js?v=4.6.8`

The browser sees a different URL and loads the new file instead of using cached version.

---

**Legend**:
- `Added` - New features
- `Changed` - Changes in existing functionality
- `Deprecated` - Soon-to-be removed features
- `Removed` - Removed features
- `Fixed` - Bug fixes
- `Security` - Vulnerability fixes

