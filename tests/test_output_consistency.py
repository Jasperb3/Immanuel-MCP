#!/usr/bin/env python3
"""
Consistency fixes from the v0.13.0 Claude Desktop test run.

- The full lunar return said `"type": "Natal"` (it is cast as a Natal chart).
- aspect_priority="all" reported `current_page: null, total_pages: 3`
  although everything came on one page.
- Compact tools gave signed orbs (immanuel's `difference`, -5.34) where the
  full tools and every cross-aspect list gave the absolute value (5.34). The
  sign is the side of exact, not the direction; `applying` gives that.
- natal_cross_aspects (returns, progressions) had `movement` but no
  `applying`, unlike transit-to-natal.
"""

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from immanuel import charts
from immanuel.const import names as names_const

from immanuel_mcp.charts.lunar_return import (
    generate_compact_lunar_return_chart,
    generate_lunar_return_chart,
)
from immanuel_mcp.optimizers.transit_direction import transit_applying
from immanuel_mcp.pagination.helpers import build_pagination_object
from immanuel_mcp.utils.settings import new_config
import immanuel_server as s

LAT, LON, TZ = 53.8008, -1.5491, "Europe/London"
BIRTH = "1988-03-14 06:20:00"
ON = "2026-11-12 12:00:00"
KW = dict(date_time=BIRTH, latitude=str(LAT), longitude=str(LON), timezone=TZ)
PAIR = dict(native_date_time=BIRTH, native_latitude=str(LAT), native_longitude=str(LON),
            native_timezone=TZ, partner_date_time="1987-10-02 08:15:00",
            partner_latitude="40.71", partner_longitude="-74.00",
            partner_timezone="America/New_York")
ANGLE_BY_NAME = {name: angle for angle, name in names_const.ASPECTS.items()}
QUIET = dict(include_lifecycle_events=False)


# --- lunar return type ---

def test_full_lunar_return_says_lunar_return():
    result = generate_lunar_return_chart(**KW, return_year=2026, return_month=12, **QUIET)
    assert result["status"] == "success"
    assert result["type"] == "Lunar Return"


# --- pagination for "all" ---

def test_pagination_for_all_is_one_page():
    page = build_pagination_object("all", True, True, True)
    assert page["current_page"] == 1
    assert page["total_pages"] == 1
    assert page["has_more_aspects"] is False
    assert "next_page" not in page


def test_pagination_tiers_unchanged():
    page = build_pagination_object("tight", True, True, True)
    assert (page["current_page"], page["total_pages"], page["next_page"]) == (1, 3, "moderate")


def test_transit_to_natal_all_pagination():
    result = s.generate_transit_to_natal(natal_date_time=BIRTH, natal_latitude=str(LAT),
                                         natal_longitude=str(LON), timezone=TZ,
                                         transit_date_time=ON, aspect_priority="all", **QUIET)
    assert result["pagination"]["current_page"] == 1
    assert result["pagination"]["total_pages"] == 1
    assert result["pagination"]["has_more_aspects"] is False


# --- absolute compact orbs ---

def _compact_results():
    return {
        "natal": s.generate_compact_natal_chart(**KW, **QUIET),
        "solar": s.generate_compact_solar_return_chart(**KW, return_year=2026, **QUIET),
        "lunar": generate_compact_lunar_return_chart(**KW, return_year=2026, return_month=12, **QUIET),
        "progressed": s.generate_compact_progressed_chart(**KW, progression_date_time=ON, **QUIET),
        "composite": s.generate_compact_composite_chart(**PAIR),
        "synastry": s.generate_compact_synastry_aspects(**PAIR, include_interpretations=False),
        "transit": s.generate_compact_transit_chart(latitude=str(LAT), longitude=str(LON)),
        "t2n": s.generate_compact_transit_to_natal(natal_date_time=BIRTH, natal_latitude=str(LAT),
                                                   natal_longitude=str(LON), timezone=TZ,
                                                   transit_date_time=ON, include_interpretations=False,
                                                   **QUIET),
    }


def test_compact_orbs_are_absolute():
    seen_negative_before = 0
    for name, result in _compact_results().items():
        assert result["status"] == "success", name
        for key in ("aspects", "natal_cross_aspects", "transit_to_natal_aspects"):
            for aspect in result.get(key) or []:
                assert aspect["orb"] >= 0, (name, key, aspect)
                seen_negative_before += 1
    assert seen_negative_before > 100


def test_compact_synastry_keeps_every_aspect():
    """The dedupe key still uses the signed orb, so two cross-chart aspects
    with equal and opposite orbs are not merged. 63 aspects before the
    change for this pair."""
    result = s.generate_compact_synastry_aspects(**PAIR, include_interpretations=False)
    assert len(result["aspects"]) == 63


# --- applying on natal_cross_aspects ---

def _moving_and_natal(kind):
    config = new_config()
    subject = charts.Subject(BIRTH, LAT, LON, timezone=TZ)
    natal = charts.Natal(subject, config=config)
    if kind == "solar":
        moving = charts.SolarReturn(subject, 2026, config=config)
    elif kind == "progressed":
        moving = charts.Progressed(subject, ON, config=config)
    else:
        raise ValueError(kind)
    return moving, natal


def _check_applying(entries, source_key, moving, natal, full):
    by_name = lambda chart: {o.name: o for o in chart.objects.values()}
    m_objs, n_objs = by_name(moving), by_name(natal)
    assert entries
    for e in entries:
        assert isinstance(e["applying"], bool), e
        m, n = m_objs[e[source_key]], n_objs[e["natal_object"]]
        expected = transit_applying(m.longitude.raw, m.speed, n.longitude.raw, ANGLE_BY_NAME[e["type"]])
        assert e["applying"] is expected, e
        if full and e["movement"] != "Exact":
            assert e["applying"] == (e["movement"] == "Applicative"), e


@pytest.mark.parametrize("compact", [False, True])
def test_solar_return_cross_aspects_carry_applying(compact):
    fn = s.generate_compact_solar_return_chart if compact else s.generate_solar_return_chart
    result = fn(**KW, return_year=2026, **QUIET)
    moving, natal = _moving_and_natal("solar")
    _check_applying(result["natal_cross_aspects"], "return_object", moving, natal, full=not compact)


@pytest.mark.parametrize("compact", [False, True])
def test_progressed_cross_aspects_carry_applying(compact):
    fn = s.generate_compact_progressed_chart if compact else s.generate_progressed_chart
    result = fn(**KW, progression_date_time=ON, **QUIET)
    moving, natal = _moving_and_natal("progressed")
    _check_applying(result["natal_cross_aspects"], "progressed_object", moving, natal, full=not compact)


@pytest.mark.parametrize("compact", [False, True])
def test_lunar_return_cross_aspects_carry_applying(compact):
    fn = generate_compact_lunar_return_chart if compact else generate_lunar_return_chart
    result = fn(**KW, return_year=2026, return_month=11, **QUIET)
    config = new_config()
    natal = charts.Natal(charts.Subject(BIRTH, LAT, LON, timezone=TZ), config=config)
    moment = result["lunar_return_info"]["return_date"]
    moving = charts.Natal(charts.Subject(moment, LAT, LON, timezone=TZ), config=config)
    _check_applying(result["natal_cross_aspects"], "return_object", moving, natal, full=not compact)


# --- movement beside applying, and what Exact means for applying ---

MOVEMENTS = {"Applicative", "Separative", "Exact"}


def _direction_outputs():
    t2n_kw = dict(natal_date_time=BIRTH, natal_latitude=str(LAT), natal_longitude=str(LON),
                  timezone=TZ, transit_date_time=ON, **QUIET)
    full_t2n = s.generate_transit_to_natal(**t2n_kw, aspect_priority="all")
    return {
        "compact solar": s.generate_compact_solar_return_chart(**KW, return_year=2026, **QUIET)["natal_cross_aspects"],
        "compact lunar": generate_compact_lunar_return_chart(**KW, return_year=2026, return_month=11, **QUIET)["natal_cross_aspects"],
        "compact progressed": s.generate_compact_progressed_chart(**KW, progression_date_time=ON, **QUIET)["natal_cross_aspects"],
        "compact t2n": s.generate_compact_transit_to_natal(**t2n_kw, include_interpretations=False)["transit_to_natal_aspects"],
        "full solar": s.generate_solar_return_chart(**KW, return_year=2026, **QUIET)["natal_cross_aspects"],
        "full lunar": generate_lunar_return_chart(**KW, return_year=2026, return_month=11, **QUIET)["natal_cross_aspects"],
        "full progressed": s.generate_progressed_chart(**KW, progression_date_time=ON, **QUIET)["natal_cross_aspects"],
        "full t2n": full_t2n["transit_to_natal_aspects"],
    }


def test_every_output_with_applying_has_movement():
    exact_seen = 0
    for name, entries in _direction_outputs().items():
        assert entries, name
        for e in entries:
            assert e["movement"] in MOVEMENTS, (name, e)
            assert isinstance(e["applying"], bool), (name, e)
            if e["movement"] == "Exact":
                exact_seen += 1
            else:
                assert e["applying"] == (e["movement"] == "Applicative"), (name, e)
    assert exact_seen


def test_exact_means_within_exact_orb_and_applying_says_which_side():
    """Within the 0.3° exact orb movement is "Exact"; applying stays a bool:
    true while the aspect is still closing (perfecting), false just past."""
    sides = set()
    for name, entries in _direction_outputs().items():
        for e in entries:
            if e["movement"] == "Exact":
                assert abs(e["orb"]) <= 0.3 + 1e-9, (name, e)
                sides.add(e["applying"])
    assert sides == {True, False}
