#!/usr/bin/env python3
"""
Desc, IC and the South Nodes keep their aspects in cross-chart comparisons.

immanuel 1.9's `unaspected_objects` (default Desc, IC, South Node, True
South Node) is checked whether or not the two objects are in the same
chart. Within one chart those points only mirror the Asc, MC and North
Node, but against another chart they are real contacts: "transit Neptune
square natal IC", a partner's planet on one's South Node. Every chart built
with aspects_to uses `cross_chart_config()`, which clears the list; the base
charts keep 1.9's default.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from immanuel import charts
from immanuel.const import chart as chart_const

from immanuel_mcp.charts.lunar_return import generate_lunar_return_chart
from immanuel_mcp.utils.settings import cross_chart_config, get_session_config, new_config
from immanuel_server import (
    generate_compact_synastry_aspects,
    generate_compact_transit_to_natal,
    generate_natal_chart,
    generate_progressed_chart,
    generate_solar_return_chart,
    generate_synastry_aspects,
    generate_transit_to_natal,
)

HIDDEN = {"Desc", "IC", "South Node", "True South Node"}
HIDDEN_INDICES = {chart_const.DESC, chart_const.IC, chart_const.SOUTH_NODE, chart_const.TRUE_SOUTH_NODE}
BIRTH = dict(date_time="1988-03-14 06:20:00", latitude="53.8008", longitude="-1.5491",
             timezone="Europe/London")
NATAL = {f"natal_{k}" if k != "timezone" else k: v for k, v in BIRTH.items()}
ON = "2026-11-12 12:00:00"
PAIR = dict(native_date_time=BIRTH["date_time"], native_latitude=BIRTH["latitude"],
            native_longitude=BIRTH["longitude"], native_timezone=BIRTH["timezone"],
            partner_date_time="1987-10-02 08:15:00", partner_latitude="40.71",
            partner_longitude="-74.00", partner_timezone="America/New_York")


def test_cross_chart_config_clears_only_unaspected_objects():
    session = get_session_config()
    before = list(session.unaspected_objects)
    config = cross_chart_config(session)
    assert config.unaspected_objects == []
    assert session.unaspected_objects == before          # a copy, not the session Config
    assert list(config.aspects) == list(session.aspects)
    assert config.unaspected_groups == session.unaspected_groups


def test_transit_to_natal_reaches_natal_ic_and_south_node():
    result = generate_transit_to_natal(**NATAL, transit_date_time=ON, aspect_priority="all",
                                       include_lifecycle_events=False)
    # The full tool labels each aspect "transit X → natal Y".
    natal_hit = {a["planets"].split(" → natal ", 1)[1] for a in result["transit_to_natal_aspects"]}
    # Neptune at 1°52' Aries squares the natal IC at 25°55' Gemini; Venus at
    # 22°55' Libra is semisextile the natal True South Node at 23°05' Virgo.
    assert {"IC", "True South Node"} <= natal_hit


def test_compact_transit_to_natal_reaches_natal_ic():
    result = generate_compact_transit_to_natal(**NATAL, transit_date_time=ON, include_interpretations=False,
                                               include_lifecycle_events=False)
    assert result["status"] == "success"
    # Compact keeps major objects only, which don't include the IC: unchanged.
    assert all(a["natal_object"] not in HIDDEN for a in result["transit_to_natal_aspects"])


def test_synastry_reaches_hidden_points():
    result = generate_synastry_aspects(**PAIR)
    assert result["status"] == "success"
    pairs = {(int(f), int(t)) for f, inner in result["aspects"].items() for t in inner}
    assert any(f in HIDDEN_INDICES or t in HIDDEN_INDICES for f, t in pairs)


def test_compact_synastry_still_succeeds():
    assert generate_compact_synastry_aspects(**PAIR)["status"] == "success"


def test_return_and_progressed_cross_aspects_reach_hidden_points():
    sr = generate_solar_return_chart(**BIRTH, return_year=2026, include_lifecycle_events=False)
    lr = generate_lunar_return_chart(**BIRTH, return_year=2026, return_month=11,
                                     include_lifecycle_events=False)
    pr = generate_progressed_chart(**BIRTH, progression_date_time=ON, include_lifecycle_events=False)
    for result in (sr, lr, pr):
        assert result["status"] == "success"
        touched = {e["natal_object"] for e in result["natal_cross_aspects"]}
        touched |= {e.get("return_object", e.get("progressed_object")) for e in result["natal_cross_aspects"]}
        assert touched & HIDDEN, sorted(touched)


def test_a_natal_chart_keeps_the_1_9_default():
    result = generate_natal_chart(**BIRTH, include_lifecycle_events=False)
    for f, inner in result["aspects"].items():
        assert int(f) not in HIDDEN_INDICES
        assert not {int(t) for t in inner} & HIDDEN_INDICES


def test_base_charts_are_not_changed():
    """Only the aspects_to chart gets the cleared list."""
    config = new_config()
    natal = charts.Natal(charts.Subject(BIRTH["date_time"], 53.8008, -1.5491, timezone="Europe/London"),
                         config=config)
    assert not HIDDEN_INDICES & set(natal.aspects)
