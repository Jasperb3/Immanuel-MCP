#!/usr/bin/env python3
"""
Full charts list each aspect once.

immanuel serializes a chart's own aspects under both objects
(aspects[Sun][Moon] and aspects[Moon][Sun] hold the same aspect). With 1.9's
eleven default aspects that doubling took a full natal chart from 68k to
109k characters and the return and progressed charts to about 127k, past
what Claude Desktop accepts. serialize_full_chart keeps each aspect under
its active object only. Charts built with aspects_to already list each pair
once, keyed transiting/return/native object first, and are left alone.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from immanuel import charts

from immanuel_mcp.serializers import serialize_full_chart
from immanuel_mcp.utils.settings import new_config
from immanuel_server import generate_natal_chart

BIRTH = ("1988-03-14 06:20:00", 53.8008, -1.5491)


def _subject(when=BIRTH[0]):
    return charts.Subject(when, BIRTH[1], BIRTH[2], timezone="Europe/London")


def _pairs(aspects):
    return [(int(f), int(t), a) for f, inner in aspects.items() for t, a in inner.items()]


def test_each_aspect_appears_once_under_its_active_object():
    chart = charts.Natal(_subject(), config=new_config())
    pairs = _pairs(serialize_full_chart(chart)["aspects"])
    assert pairs
    for f, t, a in pairs:
        assert a["active"] == f and a["passive"] == t
    unordered = {frozenset((f, t)) for f, t, _ in pairs}
    assert len(unordered) == len(pairs)
    expected = {frozenset((f, t)) for f, inner in chart.aspects.items() for t in inner}
    assert unordered == expected                     # none lost


def test_no_empty_entries_are_left_behind():
    chart = charts.Natal(_subject(), config=new_config())
    assert all(serialize_full_chart(chart)["aspects"].values())


def test_aspects_to_charts_are_unchanged():
    config = new_config()
    natal = charts.Natal(_subject(), config=config)
    transit = charts.Natal(_subject("2026-11-12 12:00:00"), aspects_to=natal, config=config)
    full = serialize_full_chart(transit)["aspects"]
    expected = {(f, t) for f, inner in transit.aspects.items() for t in inner}
    assert {(f, t) for f, t, _ in _pairs(full)} == expected


def test_natal_tool_lists_each_aspect_once():
    result = generate_natal_chart(date_time=BIRTH[0], latitude=str(BIRTH[1]), longitude=str(BIRTH[2]),
                                  timezone="Europe/London", include_lifecycle_events=False)
    pairs = _pairs(result["aspects"])
    assert len({frozenset((f, t)) for f, t, _ in pairs}) == len(pairs)
