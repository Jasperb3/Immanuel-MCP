"""Direction and natal house of a transit.

In a transit the natal point is fixed, so only the transiting object's motion
matters: the aspect is applying when that motion is closing the orb. Since
immanuel 1.9 the transit chart holds the natal chart still
(`compat/aspects.TransitAgainstNatal`), so immanuel's `movement` agrees,
except within `exact_orb`, where it says Exact. Before, it took the faster
object as "active" (a natal Moon outran transiting Neptune) and called any
retrograde active object applicative, which is why `applying` exists.
"""

from typing import Any, Dict, List, Optional

# A step small enough to stay on one side of exact for any orb worth reporting.
_STEP_DEGREES = 1e-4


def _orb(transit_longitude: float, natal_longitude: float, angle: float) -> float:
    separation = abs((transit_longitude - natal_longitude + 180.0) % 360.0 - 180.0)
    return abs(separation - angle)


def transit_applying(transit_longitude: float, transit_speed: float,
                     natal_longitude: float, angle: float) -> bool:
    """True when the transiting object's present motion is closing the orb of
    its aspect (of `angle` degrees) to a fixed natal point. An object exactly
    on the aspect, or one standing still, is not applying.

    Within immanuel's exact_orb (0.3°), where `movement` says "Exact", this
    still answers: true while the aspect is perfecting, false just past."""
    if not transit_speed:
        return False
    step = _STEP_DEGREES if transit_speed > 0 else -_STEP_DEGREES
    now = _orb(transit_longitude, natal_longitude, angle)
    return _orb(transit_longitude + step, natal_longitude, angle) < now


def applying_by_pair(chart) -> Dict[tuple, bool]:
    """`applying` for every aspect of a chart built against a natal chart
    that it holds still (transits, returns, progressions), keyed by
    (active, passive) index. The active object is the moving one; the natal
    longitude is the active longitude plus the aspect's signed distance."""
    result = {}
    for inner in chart.aspects.values():
        for aspect in inner.values():
            moving = chart.objects[aspect.active]
            natal_longitude = (moving.longitude.raw + aspect.distance.raw) % 360.0
            result[(aspect.active, aspect.passive)] = transit_applying(
                moving.longitude.raw, moving.speed, natal_longitude, aspect.aspect)
    return result


def movement_by_pair(chart) -> Dict[tuple, str]:
    """immanuel's movement label ("Applicative", "Separative" or "Exact",
    translated with the locale) for every aspect of a chart built against a
    natal chart it holds still, keyed by (active, passive) index."""
    return {
        (aspect.active, aspect.passive): aspect.movement.formatted
        for inner in chart.aspects.values()
        for aspect in inner.values()
    }


def natal_house_of(longitude: float, cusps: List[float]) -> Optional[int]:
    """Number (1-12) of the house whose cusp-to-next-cusp arc holds
    `longitude`, given the twelve cusp longitudes in house order."""
    if len(cusps) != 12:
        return None
    for i, cusp in enumerate(cusps):
        span = (cusps[(i + 1) % 12] - cusp) % 360.0
        if (longitude - cusp) % 360.0 < span:
            return i + 1
    return None


def _by_name(chart) -> Dict[str, Any]:
    return {obj.name: obj for obj in chart.objects.values()}


def annotate_transit_aspects(aspects: List[Dict[str, Any]], transit_chart, natal_chart) -> None:
    """Add `applying` to each transit-to-natal aspect dict that names its
    `transiting_object` and `natal_object` and carries its angle (`angle` in
    compact output, `aspect` in full output). Compact aspects, which carry
    `active`/`passive` but no `movement`, get immanuel's `movement` too."""
    transiting, natal = _by_name(transit_chart), _by_name(natal_chart)
    movements = movement_by_pair(transit_chart)
    for aspect in aspects:
        if not isinstance(aspect, dict):
            continue
        if 'movement' not in aspect and (aspect.get('active'), aspect.get('passive')) in movements:
            aspect['movement'] = movements[(aspect['active'], aspect['passive'])]
        t = transiting.get(aspect.get('transiting_object'))
        n = natal.get(aspect.get('natal_object'))
        angle = aspect.get('angle', aspect.get('aspect'))
        if t is None or n is None or angle is None:
            continue
        aspect['applying'] = transit_applying(t.longitude.raw, t.speed, n.longitude.raw, float(angle))


def natal_cusps(natal_chart) -> Optional[List[float]]:
    """The natal chart's twelve cusp longitudes in house order, or None for
    an untimed chart."""
    houses = getattr(natal_chart, 'houses', None)
    if not houses:
        return None
    ordered = sorted(houses.values(), key=lambda h: h.number)
    return [h.longitude.raw for h in ordered] if len(ordered) == 12 else None


def natal_houses_by_name(transit_chart, natal_chart) -> Dict[str, Optional[int]]:
    """Natal house of each transiting object, keyed by object name; every
    value is None when the natal chart has no houses."""
    cusps = natal_cusps(natal_chart)
    return {
        obj.name: natal_house_of(obj.longitude.raw, cusps) if cusps else None
        for obj in transit_chart.objects.values()
    }
