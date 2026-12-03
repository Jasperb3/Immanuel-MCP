# Immanuel MCP Server

A Model Context Protocol (MCP) server that exposes the powerful [Immanuel Python astrology library](https://github.com/theriftlab/immanuel-python) as a set of tools accessible to MCP-compatible clients like Claude Desktop.

**v0.13.2 · 23 tools · 724 tests passing · tropical zodiac, structured data only** (see [Scope and Division of Labour](#scope-and-division-of-labour)). See [`CHANGELOG.md`](CHANGELOG.md) for release history.

## Features

### Chart Generation Tools
- **Natal Charts**: Complete birth charts with houses, planets, and aspects (full and compact variants)
- **Chart Summaries**: Essential information (Sun/Moon/Rising signs, chart shape, moon phase)
- **Planetary Positions**: Simplified planetary positions in signs and houses
- **Solar Returns**: Annual solar return charts, with optional relocation (full and compact variants)
- **Lunar Returns**: Monthly lunar return charts, found by ephemeris search to within 1e-6°, with optional relocation (full and compact variants)
- **Progressions**: Secondary progression charts (full and compact variants)
- **Composite Charts**: Relationship midpoint charts (full and compact variants)
- **Synastry Aspects**: Inter-chart aspects between two people (full and compact variants)
- **Transit Charts**: Current planetary positions for any location (full and compact variants)
- **Transit-to-Natal**: Transiting aspects to a natal chart, with intelligent orb-based pagination (full and compact variants)
- **Lunations and Eclipses**: Upcoming new moons, full moons and solar/lunar eclipses, with the Moon's sign and degree
- **Sign Ingresses**: Dates planets change sign, including retrograde re-entries

Compact variants filter output to major objects (Sun through Pluto, Ascendant, Midheaven) and major aspects (Conjunction, Opposition, Square, Trine, Sextile) for reduced LLM token usage — see [Chart Output Options](#chart-output-options) below.

Every chart-generating tool accepts a per-call `house_system` override and returns a `status`/`applied_settings` response envelope — see [Common parameters and response envelope](#common-parameters-and-response-envelope-v060) in the Tool Reference.

### Chart Output Options
- **Full Charts**: Complete astrological data with all objects, aspects, and detailed properties
- **Compact Charts**: Filtered data focusing on major planets and aspects for LLM optimization

### Lifecycle Events Detection
- **Automatic Detection**: Identifies planetary returns (Saturn Return, Jupiter Return, etc.) and major life transits
- **Life Stage Context**: Shows where you are in your astrological life journey
- **Future Timeline**: Predicts upcoming returns and transits (10-20 years ahead)
- **Significance Levels**: Prioritizes events by astrological importance (CRITICAL, HIGH, MODERATE, LOW)
- **Major Transits Tracked**:
  - Saturn Return (ages 29-30, 58-60, 87-90) - Karmic maturation
  - Uranus Opposition (age 41-42) - Midlife awakening
  - Neptune Square (age 39-40) - Spiritual crisis/awakening
  - Pluto Square (age 36-37) - Deep transformation
  - Chiron Return (age 50+) - Wounded healer emergence
  - Jupiter Returns every ~12 years - Expansion and growth
- **Universal Integration**: Available in Natal, Transit-to-Natal, Solar Return, Lunar Return, and Progressed charts
- **Size Efficient**: Adds only ~3-5 KB to responses while providing rich context
- **Angular Separation**: Shows current distance (0-180°) from exact event occurrence
- **Ephemeris-Searched Exact Dates**: `exact_date` and `exact_dates` come from an ephemeris search, not a linear speed estimate. A retrograde outer-planet transit reports all of its passes. Since v0.10.0 this includes the future timeline, so ages above are typical, not limits. A 1984 chart's Uranus Opposition perfects at 44.5, and the timeline reports when it actually happens. `lifecycle_summary.next_major_event` is the next HIGH/CRITICAL pass still ahead.
- **`exact_date` and `exact_dates` (v0.10.3)**: `exact_dates` is always the whole pass sequence, active or upcoming, and doesn't move with the query date (a 1990 London chart's Pluto Square lists all five passes, 2033-03-25 to 2034-11-29, whichever date you ask on). `exact_date` differs by status. For an **upcoming** event it's the first pass on or after the query date. For an **active** event it's the pass *closest* to the query date, which may be in the past (asked on 2034-10-15, that Pluto Square reads 2034-09-27).
- **Whole sequences, edge cases included (v0.10.4)**: a planet that stations just past its target crosses it twice within days, and both passes are listed (a 1984 San Diego chart's Neptune Square has five, the last two on 2025-12-06 and 12-14 around a station 17.7″ past exact). A future event is listed when its first pass falls within the 20-year horizon, and then carries every pass of its sequence, including those past the horizon.
- **Ages at the event (v0.10.1)**: `age_at_event` is the age on the event's own date: the first pass of the current pass sequence for an active event, the `exact_date` for an upcoming one, and the estimated perfection for the progressed Moon. The 1984 chart's Uranus Opposition reads 44.5, not the textbook 41. Only an arithmetic fallback (`exact_date_estimated: true`, no natal chart) reports the generic `typical_age`.
- **Life stage (v0.10.1)**: `lifecycle_summary.current_stage` comes from the dated events, and `stage_basis` says how:
  - `"ephemeris"`: a HIGH/CRITICAL event is under way (in orb, or between its passes). Example: "Pluto Square", `age_range` [40.2, 41.9] (its five passes, 2024-03-28 to 2025-11-26).
  - `"ephemeris_past"`: none is, but one ended within the last three years. Example: "After Saturn Return Cycle 1".
  - `"age_band"`: neither, so the generic age table is used (e.g. "Post-Saturn Return", [31, 36]).

  `age_range` is the event's `date_range` in years of age.
- **Aspect Patterns**: full single-chart outputs carry `aspect_patterns` (T-square, grand trine, yod, grand cross, kite, mystic rectangle, cradle, grand sextile, grand quintile), built from the ten planets and Chiron only. Charts built against another chart (transit-to-natal, synastry) carry none: cross-chart patterns aren't supported.

### Configuration
- Dynamically configure all Immanuel library settings (house systems, orbs, calculation methods, etc.)
- View current settings and available options

## Installation

### Prerequisites

#### All Platforms
- Python 3.10 or higher
- [uv](https://docs.astral.sh/uv/) package manager

> **Run this server in its own environment.** It requires immanuel 1.9
> (1.6 since v0.9.0, 1.7 since v0.11.0, 1.8 since v0.12.0, 1.9 since v0.13.0), which depends on `pysweph`. `pysweph` and `pyswisseph`
> (required by kerykeion below 6, and by `kerykeion[swiss]`) install the same
> `swisseph` module, so only one can be present, and with `pysweph` installed
> kerykeion silently returns `house = None` for some planets. Never co-install
> this server with kerykeion <6; keep the kerykeion MCP server in a separate
> project directory and venv.

### Platform-Specific Installation

#### Windows

1. **Install Python** (if not already installed):
   - Download from [python.org](https://www.python.org/downloads/)
   - During installation, check "Add Python to PATH"

2. **Install uv**:
   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

3. **Clone or download this repository**:
   ```powershell
   git clone https://github.com/Jasperb3/Immanuel-MCP.git
   cd Immanuel-MCP
   ```

#### Linux/macOS

1. **Install Python** (if not already installed):
   - macOS: `brew install python@3.10` (using Homebrew)
   - Linux: `sudo apt install python3.10` (Ubuntu/Debian) or use your distribution's package manager

2. **Install uv**:
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. **Clone or download this repository**:
   ```bash
   git clone https://github.com/Jasperb3/Immanuel-MCP.git
   cd Immanuel-MCP
   ```

#### Windows Subsystem for Linux (WSL)

Follow the Linux instructions above within your WSL environment.

### Server Setup

1. **Navigate to the project directory**:
   ```bash
   cd Immanuel-MCP
   ```

2. **Install dependencies**:
   ```bash
   uv sync
   ```

3. **Test the server**:
   ```bash
   uv run immanuel_server.py
   # or, equivalently, the modular package entry point:
   uv run python -m immanuel_mcp
   ```

   Both commands register the identical set of 21 tools against the same server. You should see the server start without errors. Press `Ctrl+C` to stop it.

## Claude Desktop Configuration

### Prerequisites

Before configuring Claude Desktop, ensure you have:

1. **Installed dependencies**: Run `uv sync` in the project directory
2. **Verified installation**: Check `uv pip list` shows `immanuel`, `mcp[cli]` and `tzdata`
3. **Tested the server**: Run `uv run immanuel_server.py` to verify it starts without errors

### Windows

1. **Locate the configuration file**:
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **Add the server configuration**:
   ```json
   {
     "mcpServers": {
       "immanuel-astrology": {
         "command": "C:\\Users\\[USERNAME]\\.local\\bin\\uv.exe",
         "args": ["--directory", "C:\\Users\\[USERNAME]\\Documents\\MCP\\astro-mcp", "run", "python", "immanuel_server.py"]
       }
     }
   }
   ```

   **Replace `[USERNAME]` with your actual Windows username.**

### macOS and Linux

1. **Locate the configuration file**:
   ```
   ~/.config/Claude/claude_desktop_config.json
   ```

2. **Add the server configuration**:
   ```json
   {
     "mcpServers": {
       "immanuel-astrology": {
         "command": "/home/[USERNAME]/.local/bin/uv",
         "args": ["--directory", "/home/[USERNAME]/astro-mcp", "run", "python", "immanuel_server.py"]
       }
     }
   }
   ```

   **On macOS, use `/Users/[USERNAME]/.local/bin/uv` for the command path.**

3. **Save and restart**: Save the file and restart Claude Desktop.

### Configuration Notes

- **Use full paths**: Always specify the complete path to the `uv` executable
- **`--directory` flag**: This replaces the `cwd` parameter and ensures proper project context
- **No `cwd` needed**: The `--directory` flag handles working directory specification
- **Restart required**: Always restart Claude Desktop after configuration changes

## Usage Examples

Once configured, you can use the Immanuel tools in Claude Desktop by asking Claude to generate astrological charts. Here are some examples:

### Generate a Natal Chart

#### Full Natal Chart
```
"Generate a natal chart for someone born on January 1, 1990 at 3:30 PM in 
San Diego, California (coordinates: 32n43, 117w09)"
```

#### Compact Natal Chart (Optimized for LLM Processing)
```
"Generate a compact natal chart for someone born on January 1, 1990 at 3:30 PM in 
San Diego, California (coordinates: 32n43, 117w09)"
```

**Compact Chart Benefits:**
- Faster processing and reduced token usage
- Focuses on major planets only (Sun through Pluto, Ascendant, Midheaven)
- Includes only major aspects (Conjunction, Opposition, Square, Trine, Sextile)
- Flattens house cusps to `number`, `sign`, `sign_longitude` and raw `longitude` (v0.8.0 — ~84% smaller houses block)
- Excludes minor asteroids, detailed weightings, and chart shape analysis

The server accepts coordinates in multiple formats:
- Traditional: `32n43` (32°43'N), `117w09` (117°09'W)
- Decimal: `32.71`, `-117.15`

### Generate a Solar Return Chart

```
"Create a solar return chart for 2024 for someone born on March 15, 1985 
at 10:00 AM in New York City (40n42, 74w00)"
```

### Calculate Synastry Aspects

```
"Calculate the synastry aspects between:
Person 1: Born June 10, 1988 at 2:15 PM in London (51n30, 0w07)
Person 2: Born November 22, 1990 at 9:45 AM in Paris (48n52, 2e20)"
```

### Generate Current Transits

```
"Show me the current planetary positions for Los Angeles (34n03, 118w15)"
```

### Configure Settings

```
"Change the house system to Whole Sign houses"
"Only calculate conjunctions, oppositions, squares and trines"
"Include Chiron and Lilith in all charts"
```

## Tool Reference

### Common parameters and response envelope (v0.6.0)

Every chart tool accepts, in addition to the parameters listed per tool:
- `timezone`: Optional IANA timezone name (e.g., "Europe/London"). Inferred from coordinates when omitted.
- `house_system`: Optional house system **for that call only** (e.g., "CAMPANUS", "WHOLE_SIGN"). Applied to every chart built within the call without touching the session-global settings; an invalid name returns an error listing all 23 valid values. Per-call overrides start from library defaults and deliberately ignore session-level `configure_immanuel_settings` changes.
- `include_lifecycle_events` (v0.12.2 on natal, solar return, progressed and lunar return; earlier on transit-to-natal): `false` leaves out the lifecycle section (`lifecycle_events` and `lifecycle_summary` are `null`). Default `true`.
- `time_status` (v0.11.0): how well the birth time is known, `"known"` (default), `"approximate"` or `"unknown"`, on every tool that takes a birth time. Composite and synastry take `native_time_status` and `partner_time_status`; transit-to-natal applies it to the natal chart only. See [Untimed charts](#untimed-charts-v0110).

Every response carries:
- `status`: `"success"` or `"error"` (error responses keep the existing `error`/`message`/`type`/`suggestion` keys).
- `applied_settings`: `{"house_system": "<display name>", "source": "per-call" | "session-global"}` on chart responses — lets the consuming LLM verify which settings produced the chart instead of assuming.
- `warnings` (v0.10.2): a list of strings, present only when there is something to say. Today:
  - **Polar fallback.** A chart inside a polar circle can't have Placidus, Koch or other polar-sensitive houses, so the Swiss Ephemeris uses Porphyry cusps. `applied_settings.house_system` then reads `"Porphyry (polar fallback from Placidus)"`, and the full chart tools' top-level `house_system` reads `"Porphyrius"` (immanuel's name for Porphyry, and the value `house_system=` accepts) since v0.10.5. The Ascendant and MC are unaffected. Pass `house_system="WHOLE_SIGN"` (or another non-polar system) to get that system with no warning. Before v0.10.2 every chart tool failed inside the polar circles, Whole Sign included.
  - **Reversed cusps.** At some moments inside a polar circle (a quarter to a third of them for Regiomontanus and Campanus at Tromsø and beyond, more for Polich Page), the Swiss Ephemeris returns these systems' cusps in reverse order with the MC and IC swapped. Since v0.12.1 that is an error, `type: "PolarHouseError"`, suggesting Porphyry, Equal or Whole Sign; before, it was the message `'index'`, or for Polich Page a chart with scrambled houses. Porphyry, Equal, Whole Sign, Vehlow, Morinus, Meridian, Azimuthal and Alcabitus are never affected.
  - **The poles.** At exactly 90°N or 90°S the horizon is the celestial equator, so the Ascendant, MC and house cusps are undefined. Since v0.12.2 a chart with a known time there (birth, partner, transit or relocated return) is an error, `type: "PoleError"`, suggesting `time_status="unknown"` (planets only) or 89.99°. Before, the Swiss Ephemeris returned an Ascendant of 0° Aries, or one tied to the Sun, which made spurious exact aspects.
  - **Clock changes.** A local time that never happened (spring forward) or happened twice (fall back) is accepted, and the warning says which reading was used, e.g. "01:30 occurred twice on 1990-10-28 in Europe/London (the clocks went back); using 01:30 BST (UTC+1), the first of the two. Write the UTC offset to choose: 1990-10-28T01:30:00+01:00 (BST) or 1990-10-28T01:30:00+00:00 (GMT)".
  - **UTC offsets in `date_time`.** A time can carry its offset (`1990-10-28T01:30:00+00:00`, `...Z`). It must be an offset the location's zone has at that local time: on a clock-change night it picks which reading is meant, and any other offset is an error naming the offsets that would fit (`12:00+05:00` in London used to be cast at 12:00 BST without a word). To give a time in UTC for a place elsewhere, pass `timezone="UTC"` with it.

#### Untimed charts (v0.11.0)

immanuel 1.7's `time_status`. Without a known time a chart has no houses and no angles, so these are omitted: house cusps and every object's house, the Ascendant, Descendant, MC and IC, the Vertex, the Parts of Fortune, Spirit and Eros, sect (`in_sect`, `diurnal`), day/night triplicity rulers, and quadrant weightings. Planets, signs, aspects between planets, the other dignities and the chart shape stay.

| | `"approximate"` | `"unknown"` |
|---|---|---|
| Chart cast at | the given time | local noon on the birth date |
| Moon | about right | up to ~7° off; natal tools add `moon_range` |

The response says what happened: `applied_settings.house_system` is `null` with `applied_settings.time_status` (transit-to-natal keeps the transit chart's house system and adds `natal_time_status`), and a warning lists what is missing. `get_chart_summary` returns `rising_sign`, `house_system` and `diurnal` as `null`.

- **`moon_range`** (natal tools, `"unknown"` only): `{start, end, sign_change}`, the Moon at 00:00 and 23:59 local time on the birth date (`time`, `longitude`, `sign`, `sign_longitude`). When `sign_change` is true the warning says the Moon's sign is uncertain.
- **Returns.** The return instant is found from the natal Sun or Moon, so it inherits the uncertainty: up to ~12 hours either way for `"unknown"` (the warning cites the day's Moon span for lunar returns), and about as much as the birth time is off for `"approximate"`. Return charts are cast at the computed instant without houses or angles.
- **Progressions.** The progressed angles are omitted; for `"unknown"` the progressed Moon can be ~7° off, so its timing can be ~7 months out.

#### Aspects (v0.13.0)

immanuel 1.9 calculates astro.com's eleven aspects by default: conjunction, opposition, square, trine, sextile, quincunx, quintile, biquintile, semisextile, semisquare and sesquisquare (1.8 had the first six). The Ascendant, MC, Vertex, nodes and Parts now form every aspect, not only conjunctions. Within one chart the Descendant, IC and South Nodes have no aspects (they only mirror the Ascendant, MC and North Node), and the angles don't aspect each other, nor do the nodes. Against another chart (transits, synastry, return and progressed cross aspects) the Descendant, IC and South Nodes keep their aspects: "transit Neptune square natal IC" is listed.

- **A full chart lists each of its own aspects once**, under the faster (active) object: `aspects[Moon][Sun]`, not also `aspects[Sun][Moon]`. To find every aspect of one object, look in its own entry and in the other objects' entries for it. Charts built against another chart always listed each pair once, with that chart's object first.
- **Applying and separating (`movement`)** for transits, returns and progressions hold the natal chart still, as astro.com does: only the transiting, return or progressed object's motion decides. Synastry lets both charts move. An aspect within `exact_orb` (0.3°) is "Exact".
- Compact tools still list the five major aspects only.
- **`movement` and `applying`** come together wherever either appears (transit-to-natal and `natal_cross_aspects`, full and compact; compact since v0.13.2):

  | `movement` | `applying` | Meaning |
  |---|---|---|
  | Applicative | `true` | closing on exact |
  | Separative | `false` | moving away from exact |
  | Exact | `true` | within 0.3° and still closing: perfecting |
  | Exact | `false` | within 0.3° and just past exact |

  `movement` is immanuel's label (translated with the locale); `applying` is always a boolean.
- **`orb` is always the absolute deviation from exact** (since v0.13.1; compact tools gave a signed value before). Whether an aspect is applying comes from `applying` or `movement`, not from a sign.

Invalid input is rejected rather than guessed at (v0.10.2): an unknown `aspect_priority` (valid: `tight`, `moderate`, `loose`, `all`), a `progression_date_time` before birth, and an unknown timezone ("Unknown IANA timezone 'Mars/Olympus'"; tzdata is suggested only when no zone database is installed), and an unknown `time_status` (v0.11.0).

### `generate_natal_chart`
Generates a complete birth chart with full astrological data.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")

### `generate_compact_natal_chart`
Generates a streamlined natal chart optimized for LLM processing and reduced token usage.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")

**Output Differences from Full Chart:**
- Only major celestial objects (Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto, Ascendant, Midheaven)
- Only major aspects (Conjunction, Opposition, Square, Trine, Sextile)
- Simplified object data (name, sign, degree, house, retrograde status)
- Excludes weightings, chart shape, moon phase details, and minor asteroids

### `get_chart_summary`
Gets essential chart information in a simplified format.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")

### `get_planetary_positions`
Gets planetary positions in a simplified format.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")

### `generate_solar_return_chart`
Calculates a solar return chart for a specific year.

**Parameters:**
- `date_time`: Birth date and time
- `latitude`: Birth location latitude
- `longitude`: Birth location longitude
- `return_year`: Year for the solar return
- `include_natal_aspects`: Include return-planet-to-natal aspects under `natal_cross_aspects` (default: true). Each entry carries explicit `return_object`/`natal_object` keys, an absolute `orb`, and `applying` (since v0.13.1, `true` when the return object's motion is closing the orb to the fixed natal point; on every return and progressed tool, full and compact).
- `return_latitude` / `return_longitude`: Optional coordinates to relocate the return chart to where the person is at the return moment (the astrological convention). The return *moment* is unchanged; only houses/angles move. The response echoes `return_location: {latitude, longitude, relocated}`.

Both solar return tools report the return moment in `solar_return_info.return_date` (v0.10.2), in the birth timezone, e.g. `"2026-05-15T05:04:25+01:00"` for a 1990-05-15 London chart.

**Timestamps (v0.10.3):** every return and calendar timestamp (`solar_return_info.return_date`, `lunar_return_info.return_date` and `returns_in_month`, and the lunation and ingress `date_time_utc`/`date_time_local`) is ISO 8601 with whole seconds and an explicit offset. Seconds are truncated, so a shown time is never later than the moment.

### `generate_compact_solar_return_chart`
Generates a streamlined solar return chart optimized for LLM processing.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")
- `return_year`: Year for the solar return
- `include_natal_aspects`: As on the full tool (default: true)
- `aspect_priority`: Priority tier for the natal cross-aspects — "tight" (default, 0–2° actual orb), "moderate" (>2–5°), "loose" (>5°), or "all". A `natal_cross_aspect_summary` reports the per-tier counts.
- `return_latitude` / `return_longitude`: As on the full tool

**Output:** Same filtering as compact natal charts - major objects and aspects only

### `generate_lunar_return_chart`
Calculates the monthly lunar return chart (the moment the Moon returns to its natal position, found by ephemeris search to sub-minute precision).

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")
- `return_year`: Year for the lunar return (e.g., 2025)
- `return_month`: Month for the lunar return (1–12)
- `include_natal_aspects`: Include return-to-natal aspects under `natal_cross_aspects` (default: true)
- `return_latitude` / `return_longitude`: Optional relocation coordinates; the return instant is preserved and reported in the return location's zone
- `occurrence` (v0.10.2): which return in the month, default 1. The sidereal month is ~27.3 days, so about one month in three has two returns, and the second is reachable only with `occurrence=2` (for a 1990-05-15 London chart, July 2026 has 1 July and 28 July). `lunar_return_info.returns_in_month` always lists every return in the month, and asking for one that doesn't exist returns an error naming those that do. Since v0.10.3 every month is reliable: the old search skipped a return in about 1 month in 100, and is replaced.

### `generate_compact_lunar_return_chart`
Streamlined lunar return chart optimized for LLM processing. Same parameters as the full tool, plus `aspect_priority` for the natal cross-aspects (see compact solar return).

### `generate_progressed_chart`
Creates a secondary progression chart.

**Parameters:**
- `date_time`: Birth date and time
- `latitude`: Birth location latitude
- `longitude`: Birth location longitude
- `progression_date_time`: Date to progress the chart to
- `include_natal_aspects`: Include progressed-to-natal aspects — the core technique of secondary progressions — under `natal_cross_aspects` (default: true). Each entry carries explicit `progressed_object`/`natal_object` keys.

### `generate_compact_progressed_chart`
Generates a streamlined progressed chart optimized for LLM processing.

**Parameters:**
- `date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `latitude`: Birth location latitude (e.g., "32n43" or "32.71")
- `longitude`: Birth location longitude (e.g., "117w09" or "-117.15")
- `progression_date_time`: Date to progress the chart to (ISO format)
- `include_natal_aspects`: As on the full tool (default: true)
- `aspect_priority`: Priority tier for the natal cross-aspects — "tight" (default), "moderate", "loose", or "all"

**Output:** Same filtering as compact natal charts - major objects and aspects only

### `generate_composite_chart`
Generates a composite chart for two people.

**Parameters:**
- `native_date_time`: First person's birth date/time
- `native_latitude`: First person's birth latitude
- `native_longitude`: First person's birth longitude
- `partner_date_time`: Second person's birth date/time
- `partner_latitude`: Second person's birth latitude
- `partner_longitude`: Second person's birth longitude

### `generate_compact_composite_chart`
Generates a streamlined composite chart optimized for LLM processing.

**Parameters:**
- `native_date_time`: First person's birth date/time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `native_latitude`: First person's birth latitude (e.g., "32n43" or "32.71")
- `native_longitude`: First person's birth longitude (e.g., "117w09" or "-117.15")
- `partner_date_time`: Second person's birth date/time (ISO format)
- `partner_latitude`: Second person's birth latitude
- `partner_longitude`: Second person's birth longitude

**Output:** Same filtering as compact natal charts - major objects and aspects only

### `generate_synastry_aspects`
Calculates aspects between two charts.

**Parameters:**
- `native_*`: First person's birth data (will receive the aspects)
- `partner_*`: Second person's birth data (planets being aspected)

**Breaking change (v0.6.0):** the payload is now wrapped under an `aspects` key (previously the raw aspects dict was the top level) to make room for the response envelope.

### `generate_compact_synastry_aspects`
Calculates filtered synastry aspects optimized for LLM processing.

**Parameters:**
- `native_date_time`: First person's birth date/time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `native_latitude`: First person's birth latitude (e.g., "32n43" or "32.71")
- `native_longitude`: First person's birth longitude (e.g., "117w09" or "-117.15")
- `partner_date_time`: Second person's birth date/time (ISO format)
- `partner_latitude`: Second person's birth latitude
- `partner_longitude`: Second person's birth longitude

**Output:** Only major aspects between major objects (filtered synastry)

### `generate_transit_chart`
Shows current planetary positions.

**Parameters:**
- `latitude`: Location latitude
- `longitude`: Location longitude

### `generate_compact_transit_chart`
Shows current planetary positions with filtering for major objects only.

**Parameters:**
- `latitude`: Location latitude (e.g., "32n43" or "32.71")
- `longitude`: Location longitude (e.g., "117w09" or "-117.15")

**Output:** Only major planetary positions (Sun through Pluto, Ascendant, Midheaven)

### `generate_transit_to_natal`
Calculates transiting planet aspects to a natal chart with intelligent pagination and optimized response structure.

**✨ Optimized**: 87% size reduction (74 KB → 10 KB) through streamlined data structure.

**Parameters:**
- `natal_date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `natal_latitude`: Birth location latitude (e.g., "51n23" or "51.38")
- `natal_longitude`: Birth location longitude (e.g., "0w05" or "-0.08")
- `transit_date_time`: Date/time for transits (ISO format)
- `transit_latitude`: Optional transit location latitude (defaults to natal location)
- `transit_longitude`: Optional transit location longitude (defaults to natal location)
- `timezone`: Optional IANA timezone name (e.g., "Europe/London", "America/New_York")
- `aspect_priority`: Priority tier to return - "tight" (default), "moderate", "loose", or "all"
- `include_all_aspects`: Deprecated - treated as `aspect_priority="all"` (kept for compatibility)

**Pagination System:**
- **Tight** (0-2° orb, default): Most critical transits only (~4 KB)
- **Moderate** (2-5° orb): Secondary priority, building/waning influence
- **Loose** (5-8° orb): Background influences, subtle themes
- **All**: Every aspect on one page (`pagination` reports page 1 of 1 since v0.13.1); auto-adjusts to "tight" when lifecycle events are enabled, to stay under MCP size limits

**Optimized Response Structure:**
- `natal_summary`: Simplified Sun/Moon/Rising (no redundant date_time)
- `transit_positions`: Named keys (`"Sun"` not `4000001`), consolidated position strings
- `dignities`: Consolidated section (not scattered in each position)
- `transit_to_natal_aspects`: Streamlined aspects with `planets` field (`"Venus → Chiron"`)
- `applying` on each aspect (both transit-to-natal tools): `true` when the transiting object's present motion is closing the orb to the natal point, `false` when it is widening it. The natal point is fixed, so this follows from the transiting object alone. Since v0.13.0 the full tool's `movement` agrees with it, except within `exact_orb` (0.3°), where `movement` says "Exact"; since v0.13.2 the compact tool carries `movement` too (see the table under Aspects). Before, `movement` treated the faster of the two objects as the mover and called any retrograde one "Applicative" (on 2026-11-12, Saturn retrograde at 8°39' Aries backing away from a square to a natal Neptune at 9°58' Capricorn read `movement: "Applicative"`, `applying: false`). A retrograde planet that has just passed exact is `applying: false` now and may return after it stations.
- `natal_house` on each transit position (both tools): the house of the natal chart the transiting object falls in. `house` is a house of the transit moment's own chart, cast for the transit location, and says nothing about the natal chart. `null` when the natal chart is untimed.
- `aspect_summary`: Counts for tight/moderate/loose/total aspects
- `pagination`: Current page, total pages, next page instructions

**Example:**
```
"Calculate transit-to-natal aspects for natal chart 1984-01-11 18:45:00 at 51n23, 0w05,
with transits for 2025-12-20 12:00:00 at 51n34, 0w09 in Europe/London timezone"
```

### `generate_compact_transit_to_natal`
Calculates compact transit-to-natal aspects with optional interpretations.

**Parameters:**
- `natal_date_time`: Birth date and time (ISO format: "YYYY-MM-DD HH:MM:SS")
- `natal_latitude`: Birth location latitude (e.g., "51n23" or "51.38")
- `natal_longitude`: Birth location longitude (e.g., "0w05" or "-0.08")
- `transit_date_time`: Date/time for transits (ISO format)
- `transit_latitude`: Optional transit location latitude (defaults to natal location)
- `transit_longitude`: Optional transit location longitude (defaults to natal location)
- `timezone`: Optional IANA timezone name
- `include_interpretations`: Include aspect interpretation keywords (default: True)

**Output:** Streamlined aspects between major objects only with context-aware interpretations

### `get_lunations_and_eclipses`
Lists upcoming new moons, full moons and eclipses from a given moment. Needs no birth data.

**Parameters:**
- `start_date_time` (required): Date and time to search forward from, ISO format
- `count`: How many of each event type to return (1-24, default 6)
- `include_eclipses`: Include solar and lunar eclipses (default `true`)
- `latitude`, `longitude`: Optional, for the local-time column
- `timezone`: Optional IANA timezone for the local-time column

**Returns:** `new_moons`, `full_moons` and (when requested) `solar_eclipses`, `lunar_eclipses`. Each entry carries `date_time_utc`, `date_time_local`, the Moon's `sign` and `degree`, and for eclipses an `eclipse_type` ("Total", "Annular", "Partial", "Annular total", "Penumbral").

### `get_sign_ingresses`
Lists the dates planets change zodiac sign. Needs no birth data.

**Parameters:**
- `start_date_time` (required): Date and time to search forward from, ISO format
- `planets`: Planet names to track, e.g. `["Saturn", "Pluto"]`. Defaults to Jupiter, Saturn, Uranus, Neptune, Pluto and Chiron
- `count`: How many ingresses per planet (1-24, default 5)
- `timezone`: Optional IANA timezone for the local-time column

**Returns:** `ingresses`, keyed by planet name. Each entry carries `from_sign`, `into_sign`, `retrograde_re_entry`, `date_time_utc` and `date_time_local`. Retrograde re-entries are included, so a boundary a planet crosses three times appears three times, in date order.

### `configure_immanuel_settings`
Modifies the session-level chart configuration. **This changes the settings for every subsequent chart in the session** (the response carries `scope: "session-global"`); for a one-off setting, prefer the per-call parameters (e.g. `house_system`) on the chart tools.

**Parameters:**
- `setting_key`: Name of the setting (e.g., "house_system", "objects")
- `setting_value`: Value to set (e.g., "WHOLE_SIGN", "4000001,4000002,Chiron")

#### Common Settings:
- **House Systems**: accepted as the numeric code (`108`, `"108"`), the constant name (`PLACIDUS`, `WHOLE_SIGN`, `EQUAL`) or the display name (`"Placidus"`, `"Equal House"`). Every value shown by `list_available_settings` is a valid input; invalid ones return an error listing all valid values as `CODE — CONSTANT_NAME — Display Name`
- **Objects**: comma-separated object names or codes, replacing the whole list (e.g., "SUN,MOON,MERCURY,VENUS,MARS,JUPITER,SATURN,URANUS,NEPTUNE,PLUTO,CHIRON,TRUE_NORTH_NODE" or "4000001,4000002"). Names are immanuel's constant names in any case. Anything else is accepted only if the Swiss Ephemeris resolves it: an asteroid's official number whose ephemeris file you have installed (`433`), or a fixed-star name. The bundled ephemeris has no star catalogue (`sefstars.txt`), so in practice star names are rejected. Unknown values return an error listing the valid names and leave the session unchanged
- **Aspects**: comma-separated aspect names or angles from 0 to 180 (e.g., "CONJUNCTION,OPPOSITION,SQUARE,TRINE", "Semi-sextile" or "0,180,90,120"). Case, hyphens and spaces are ignored. The order is a priority: when two aspects' orbs overlap, the earlier one is reported; `list_available_settings` shows every accepted name under `aspects.available`
- **Orbs**: `default_orb`, `exact_orb`, `chart_shape_orb` (numeric values)
- **Locale**: `pt_BR`, `es_ES` or `de_DE` translate sign, object and aspect names; `en_US` (or a reset) means English. Anything else is rejected. No OS locale is needed. Interpretive text (aspect keywords and interpretations, lifecycle descriptions) stays English by design, so a localized response mixes translated chart data with English prose
- **MC progression method**: `NAIBOD`, `SOLAR_ARC`, `DAILY_HOUSES`
- **Orb calculation**: `MEAN`, `MAX` (key: `orb_calculation`)

Note (v0.6.0): the `lunar_phase_method` and `solar_arc_method` keys were removed — they do not exist in the immanuel library and configuring them was a silent no-op. v0.9.0 removed `angles` for the same reason, and limits `*_orb` keys to the three real ones above.

### `reset_immanuel_settings`
Restores the session chart configuration to the server's **startup configuration** — immanuel's library defaults (Placidus, no locale) unless the server was configured at launch.

⚠️ This is **not** an undo of your own changes. The server keeps no per-change history, so if the session had already been reconfigured before you inspected it, a reset *changes* the effective settings rather than preserving them. Since `house_system` is global state affecting every subsequent chart's cusps, check the returned `changed` list.

**Parameters:** None

**Returns:** `previous_settings` (in effect before the reset), `restored_settings` (in effect now), and `changed` (setting names that differ — empty when the reset was a no-op). `restored_defaults` is retained as an alias of `restored_settings` for one release.

### `list_available_settings`
Lists all available Immanuel settings and their current values. Each entry in `available_systems` is `{code, name, accepts}`, where every value in `accepts` is something `configure_immanuel_settings` will take.

**Parameters:** None

**Returns:** Dictionary of current settings with descriptions

## Scope and Division of Labour

This server is **tropical-zodiac only** (the underlying immanuel settings expose no zodiac/ayanamsha option) and produces **structured chart data, not chart images**. For sidereal zodiacs, rendered chart wheels/SVG, synastry scoring, or electional/event charts, use the companion kerykeion MCP server instead — reaching for this server for those jobs will not work.

## Roadmap

- **Per-call extra chart objects on `generate_natal_chart`** (asteroids, points, fixed stars): deferred. Probed 2026-07-06 — asteroid/point constants (e.g. `CERES`) work via per-call settings, but named fixed stars (e.g. `'Antares'`) raise `ValueError: Invalid object index` because immanuel's bundled ephemeris ships no `sefstars.txt` star catalogue. Revisit if a star catalogue is bundled or an ephemeris-path option is exposed.

## Troubleshooting

### Installation Issues

#### Server won't start
- **Check Python version**: `python --version` (requires 3.10+)
- **Verify uv installation**: `uv --version`
- **Install dependencies**: Run `uv sync` in the project directory
- **Verify dependencies**: Check `uv pip list` shows `immanuel` and `mcp[cli]`
- **Test manually**: Run `uv run immanuel_server.py` from the project directory

#### "Failed to spawn" errors
- **Use full path to uv**: `C:\Users\[USERNAME]\.local\bin\uv.exe` (Windows)
- **Check executable exists**: Verify the uv executable path is correct
- **Use `--directory` flag**: Don't rely on `cwd` parameter alone

#### "ModuleNotFoundError: No module named 'immanuel'"
- **Install dependencies**: Run `uv sync` in the project directory
- **Check virtual environment**: Ensure uv is using the project's `.venv`
- **Verify installation**: Run `uv pip list` to see installed packages

### Claude Desktop Configuration Issues

#### Server not recognized
- **Restart Claude Desktop**: Always restart after configuration changes
- **Check file path**: Verify the configuration file path is correct
- **Validate JSON syntax**: Use a JSON validator to check for syntax errors
- **Check paths**: Ensure all paths in the configuration exist

#### Configuration file locations
- **Windows**: `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS/Linux**: `~/.config/Claude/claude_desktop_config.json`

### Runtime Errors

#### Coordinate parsing errors
- **Supported formats**: `32n43` or `32.71` for latitude
- **Southern latitudes**: `33s45` or `-33.75`
- **Western longitudes**: `117w09` or `-117.15`
- **Eastern longitudes**: `2e20` or `2.33`

#### Slow first call after restarting Claude Desktop
Measured on Windows (v0.10.1) with Desktop's exact launch command (`uv.exe --directory … run python immanuel_server.py`) and a stdio client: the server answers `initialize` in 1.3–2.4 s, and the first `generate_compact_transit_to_natal` with lifecycle events takes 0.06–0.07 s. That holds with nothing changed and right after `uv sync --reinstall-package immanuel`. (`initialize` takes about 3 s right after a `git pull` that changes `pyproject.toml`, while `uv run` rebuilds the project.)

So a first call that times out after a (re)connect is not this server. The same goes for `Device '<name>' did not respond within 140s` (seen once on `generate_progressed_chart` on 2026-12-03, fine on retry): with v0.13.0 that tool takes 0.22 s cold and 0.07 s warm under the Windows interpreter, for a ~106k-character response. The 60 s timeouts seen on 2026-11-08 came from the remote bridge (cloud to device) or Desktop's reconnect, which also launches every configured server. Retry the call. If it's consistently slow, run `uv run python immanuel_server.py` by hand to check the startup time.

#### Chart generation errors
- **Date format**: Use "YYYY-MM-DD HH:MM:SS" (24-hour time)
- **Coordinate ranges**: Latitude (-90 to 90), Longitude (-180 to 180)
- **Year values**: Use reasonable ranges (e.g., 1900-2100)

### Testing Commands

#### Manual testing (from project directory)
```bash
# Basic server test
uv run immanuel_server.py

# Test with full directory specification
uv --directory /path/to/astro-mcp run immanuel_server.py

# Check dependencies
uv pip list

# Run the test suite
uv run pytest tests/
```

#### Verify Claude Desktop can find the server
1. **Check configuration**: Ensure JSON is valid
2. **Restart Claude Desktop**: Required after any config changes
3. **Check Claude Desktop logs**: Look for error messages in the application
4. **Test the exact command**: Run the command from the configuration manually

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## License

This MCP server is released under the MIT License. The Immanuel library itself has its own licensing terms.

## Acknowledgments

This server is built on top of the excellent [Immanuel Python library](https://github.com/theriftlab/immanuel-python) by The Rift Lab.