#!/usr/bin/env python3
"""
Transit and return charts built against a natal chart hold the natal chart
still, as astro.com does for transits.

immanuel 1.9 freezes the target chart's speeds only for its own `Transits`
and `Progressed` classes. `Transits` always casts the present moment, so the
transit-to-natal tools build `Natal(transit_subject, aspects_to=natal)`,
which 1.9 treats as a synastry: both charts move, the faster object is
"active", and a fast natal Moon decides whether a slow transit applies. The
return tools build the same way. `immanuel_mcp/compat/aspects.py` gives
those charts the frozen-target search.
"""

import datetime as _dt
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from immanuel import charts
from immanuel.const import chart as chart_const
from immanuel.const import names as names_const
from immanuel.reports import aspect as aspect_report

from immanuel_mcp.compat.aspects import SolarReturnAgainstNatal, TransitAgainstNatal
from immanuel_mcp.optimizers.transit_direction import transit_applying
from immanuel_mcp.utils.settings import new_config
from immanuel_server import (
    generate_progressed_chart,
    generate_solar_return_chart,
    generate_transit_to_natal,
)
from immanuel_mcp.charts.lunar_return import generate_lunar_return_chart

LAT, LON, TZ = 53.8008, -1.5491, "Europe/London"
BIRTH = "1988-03-14 06:20:00"
ON = "2026-11-12 12:00:00"
NATAL_KW = dict(date_time=BIRTH, latitude=str(LAT), longitude=str(LON), timezone=TZ)
ANGLE_BY_NAME = {name: angle for angle, name in names_const.ASPECTS.items()}


def _natal(config):
    return charts.Natal(charts.Subject(BIRTH, LAT, LON, timezone=TZ), config=config)


def _pairs(chart):
    for from_index, to_aspects in chart.aspects.items():
        for to_index, aspect in to_aspects.items():
            yield from_index, to_index, aspect


def _check_movement(movement, transit_obj, natal_obj, angle, difference, exact_orb):
    """immanuel's label against transit_applying, which looks at the
    transiting object's motion alone. Within exact_orb immanuel says Exact
    while transit_applying still says True or False, so skip those."""
    if abs(difference) <= exact_orb:
        assert movement == "Exact"
        return False
    expected = "Applicative" if transit_applying(
        transit_obj.longitude.raw, transit_obj.speed, natal_obj.longitude.raw, angle) else "Separative"
    assert movement == expected, (transit_obj.name, natal_obj.name, angle, difference)
    return True


# --- the chart classes ---

def test_transit_objects_are_always_active_and_movement_follows_them():
    config = new_config()
    natal = _natal(config)
    transit = TransitAgainstNatal(charts.Subject(ON, LAT, LON, timezone=TZ), aspects_to=natal, config=config)
    checked = 0
    for from_index, to_index, aspect in _pairs(transit):
        assert aspect.active == from_index
        assert aspect.passive == to_index
        checked += _check_movement(
            aspect.movement.formatted, transit.objects[from_index], natal.objects[to_index],
            aspect.aspect, aspect.difference.raw, config.exact_orb)
    assert checked >= 20


def test_plain_natal_against_natal_is_not_frozen():
    """Guards the premise: without the mixin, a fast natal object can be
    'active' against a slow transit."""
    config = new_config()
    natal = _natal(config)
    plain = charts.Natal(charts.Subject(ON, LAT, LON, timezone=TZ), aspects_to=natal, config=config)
    assert any(a.active != f for f, _, a in _pairs(plain))


def test_solar_return_objects_are_always_active():
    config = new_config()
    natal = _natal(config)
    sr = SolarReturnAgainstNatal(charts.Subject(BIRTH, LAT, LON, timezone=TZ), 2026,
                                 aspects_to=natal, config=config)
    pairs = list(_pairs(sr))
    assert pairs
    for from_index, to_index, aspect in pairs:
        assert aspect.active == from_index


def test_without_aspects_to_the_chart_keeps_its_own_aspects():
    config = new_config()
    own = TransitAgainstNatal(charts.Subject(ON, LAT, LON, timezone=TZ), config=config)
    plain = charts.Natal(charts.Subject(ON, LAT, LON, timezone=TZ), config=config)
    assert own.aspects.keys() == plain.aspects.keys()


class _FrozenNow(_dt.datetime):
    @classmethod
    def now(cls, tz=None):
        return _dt.datetime(2026, 11, 12, 12, 0, 0)


def test_matches_upstream_transits_chart(monkeypatch):
    """Upstream's own Transits(aspects_to=natal) at a pinned 'now' gives the
    same aspects as our chart cast at that instant."""
    monkeypatch.setattr(charts, "datetime", _FrozenNow)
    config = new_config()
    natal = _natal(config)
    upstream = charts.Transits(LAT, LON, timezone=TZ, aspects_to=natal, config=config)
    ours = TransitAgainstNatal(charts.Subject(ON, LAT, LON, timezone=TZ), aspects_to=natal, config=config)

    def as_dict(chart):
        return {(f, t): (a.aspect, round(a.difference.raw, 9), a.movement.formatted, a.active)
                for f, t, a in _pairs(chart)}

    expected = as_dict(upstream)
    assert expected
    assert as_dict(ours) == expected


# --- version guards: the mixin replaces Chart.set_aspects outright ---

def test_synastry_still_takes_freeze_target_speeds():
    params = inspect.signature(aspect_report.synastry).parameters
    assert params["freeze_target_speeds"].kind is inspect.Parameter.KEYWORD_ONLY


def test_upstream_still_freezes_only_transits_and_progressed():
    """If a release starts freezing SolarReturn (or anything else) itself,
    the mixin may be redundant for it: re-read Chart.set_aspects."""
    source = inspect.getsource(charts.Chart.set_aspects)
    assert "freeze_target_speeds=self._type in (chart.TRANSITS, chart.PROGRESSED)" in source


# --- the tools ---

def test_transit_to_natal_movement_agrees_with_applying():
    result = generate_transit_to_natal(natal_date_time=BIRTH, natal_latitude=str(LAT),
                                       natal_longitude=str(LON), timezone=TZ, transit_date_time=ON,
                                       aspect_priority="all", include_lifecycle_events=False)
    assert result["status"] == "success"
    checked = 0
    for a in result["transit_to_natal_aspects"]:
        if a["movement"] == "Exact":
            continue
        assert a["applying"] == (a["movement"] == "Applicative"), a["planets"]
        checked += 1
    assert checked >= 20


def _cross_checked(result, source_key, moving_chart, natal_chart):
    """Every natal_cross_aspects entry's movement against the moving chart's
    own motion. Returns how many were checked."""
    moving = {o.name: o for o in moving_chart.objects.values()}
    natal = {o.name: o for o in natal_chart.objects.values()}
    checked = 0
    for entry in result["natal_cross_aspects"]:
        if entry["movement"] == "Exact" or abs(entry["orb"]) <= 0.31:
            continue
        m, n = moving[entry[source_key]], natal[entry["natal_object"]]
        checked += _check_movement(entry["movement"], m, n, ANGLE_BY_NAME[entry["type"]],
                                   entry["orb"], 0.3)
    return checked


def test_solar_return_cross_aspects_hold_natal_still():
    result = generate_solar_return_chart(**NATAL_KW, return_year=2026, include_lifecycle_events=False)
    assert result["status"] == "success"
    config = new_config()
    natal = _natal(config)
    sr = charts.SolarReturn(charts.Subject(BIRTH, LAT, LON, timezone=TZ), 2026, config=config)
    assert _cross_checked(result, "return_object", sr, natal) >= 10


def test_lunar_return_cross_aspects_hold_natal_still():
    result = generate_lunar_return_chart(**NATAL_KW, return_year=2026, return_month=11,
                                         include_lifecycle_events=False)
    assert result["status"] == "success"
    config = new_config()
    natal = _natal(config)
    moment = result["lunar_return_info"]["return_date"]
    lr = charts.Natal(charts.Subject(moment, LAT, LON, timezone=TZ), config=config)
    assert _cross_checked(result, "return_object", lr, natal) >= 10


def test_progressed_cross_aspects_hold_natal_still():
    """Upstream freezes Progressed on its own; kept so the three agree."""
    result = generate_progressed_chart(**NATAL_KW, progression_date_time=ON, include_lifecycle_events=False)
    assert result["status"] == "success"
    config = new_config()
    natal = _natal(config)
    prog = charts.Progressed(charts.Subject(BIRTH, LAT, LON, timezone=TZ), ON, config=config)
    assert _cross_checked(result, "progressed_object", prog, natal) >= 5
