"""Compact JSON serializer for chart output.

Runtime dependency of every compact_* tool. Lived in the gitignored scripts/
directory until it was removed from disk by 03c1809, which left the package
unimportable from a clean checkout; it belongs inside the package.
"""

import json
from typing import Any, Dict, List, Optional
from immanuel import charts
from immanuel.charts import ToJSON
from immanuel.const import calc as calc_const
from immanuel.const import chart as chart_const

from .compat.polar import reported_house_system
from .constants import KEY_ASPECTS, KEY_HOUSES, KEY_OBJECTS

def serialize_full_chart(chart) -> Dict[str, Any]:
    """
    The full ToJSON serialization of a chart.

    aspect_patterns come from immanuel itself; every Config the server builds
    limits them to PATTERN_OBJECTS (constants.py) via aspect_pattern_objects.
    A chart built against another chart (aspects_to: transits to a natal
    chart, synastry, a return's cross aspects) gets aspect_patterns None:
    immanuel 1.8 skips the search there and reports every pattern type
    empty, and None keeps saying "not searched" rather than "none found".

    house_system names the system the cusps actually use: "Porphyrius" for a
    chart inside a polar circle that fell back (reported_house_system).

    A chart's own aspects are listed once, under the active object.
    immanuel lists each under both objects, which with 1.9's eleven default
    aspects took the return and progressed charts past what Claude Desktop
    accepts. aspects_to charts already list each pair once (own object
    first) and are left alone.
    """
    chart_json = json.loads(json.dumps(chart, cls=ToJSON))
    if getattr(chart, "_aspects_to", None) is None and KEY_ASPECTS in chart_json:
        chart_json[KEY_ASPECTS] = _aspects_once(chart_json[KEY_ASPECTS])
    if "house_system" in chart_json:
        # Inside a polar circle the cusps are Porphyry, whatever was asked for
        chart_json["house_system"] = reported_house_system(chart)
    if "aspect_patterns" in chart_json:
        # _aspects_to is private, but checking here guards every caller,
        # where a flag at each call site could be forgotten.
        if getattr(chart, "_aspects_to", None) is not None:
            chart_json["aspect_patterns"] = None
    return chart_json


def _aspects_once(aspects: Dict[str, Any]) -> Dict[str, Any]:
    """Keep aspects[from][to] only where `from` is the aspect's active
    object, dropping objects left with none."""
    once = {}
    for from_key, inner in aspects.items():
        kept = {to_key: aspect for to_key, aspect in inner.items()
                if str(aspect.get("active")) == str(from_key)}
        if kept:
            once[from_key] = kept
    return once


# immanuel's default object list. A customised list is kept whole in compact output.
_DEFAULT_OBJECTS = frozenset(charts.Config().objects)


class CompactJSONSerializer(ToJSON):
    """
    Custom JSON serializer to create a compact, optimized representation of astrological charts.

    This serializer is specifically designed to reduce token usage when working with Large Language Models (LLMs)
    by filtering and simplifying astrological chart data while retaining the most essential information.

    Objects Included:
        - Major planets: Sun, Moon, Mercury, Venus, Mars, Jupiter, Saturn, Uranus, Neptune, Pluto
        - Key angles: Ascendant (ASC), Midheaven (MC)

    When the session object list is customised, every object in it is kept too.

    Objects Excluded:
        - Minor asteroids (e.g., Chiron, Ceres, Pallas, Juno, Vesta) unless listed
        - Fixed stars
        - Arabic parts
        - Other minor celestial bodies

    Aspects Included:
        - Major aspects only: Conjunction, Opposition, Square, Trine, Sextile

    Aspects Excluded:
        - Minor aspects (e.g., semisextile, quincunx, sesquisquare)
        - Aspect patterns

    Data Included:
        - Simplified dignity information: primary dignity, secondary dignity (if applicable), and strength score
        - Essential object positions and placements
        - Retrograde status for all celestial bodies
        - House placement (1-12)
        - Declination (distance north/south of celestial equator)
        - Speed/daily motion (negative values indicate retrograde motion)
        - Out-of-bounds status (when declination exceeds ±23°27')

    Data Excluded:
        - Detailed dignity weightings and mutual receptions
        - Chart shape analysis
        - Moon phase details (beyond basic phase type)
        - Parallels and contra-parallels
        - House cusp detail beyond number, sign, sign longitude and raw longitude

    Purpose:
        This compact format optimizes for LLM token usage while maintaining all critical astrological
        information needed for chart interpretation, including essential position details for transit analysis.
        Typical token reduction: 60-70% compared to full charts.

    Returns:
        A dictionary containing:
        - objects: Simplified planetary data with name, sign, degree, house, retrograde status, dignity,
                  declination, speed, and out-of-bounds status
        - houses: House cusps flattened to number, sign, sign longitude and raw longitude
        - aspects: Filtered list of major aspects between major objects only
    """

    # Define included objects and aspects at class level
    INCLUDED_OBJECTS = [
        chart_const.SUN, chart_const.MOON, chart_const.MERCURY, chart_const.VENUS,
        chart_const.MARS, chart_const.JUPITER, chart_const.SATURN, chart_const.URANUS,
        chart_const.NEPTUNE, chart_const.PLUTO, chart_const.ASC, chart_const.MC
    ]
    # Matched on the aspect angle, not its name: 'type' is translated when a
    # locale is set ('Konjunktion', 'Trígono'), so a name match silently
    # dropped most major aspects from every non-English compact chart.
    INCLUDED_ASPECTS = {
        calc_const.CONJUNCTION, calc_const.OPPOSITION, calc_const.SQUARE,
        calc_const.TRINE, calc_const.SEXTILE,
    }

    def _is_chart_object(self, obj: Any) -> bool:
        """Check if object is an Immanuel chart type (subclasses included,
        e.g. compat.composite.CoherentComposite)."""
        return isinstance(obj, charts.Chart)

    def _included_objects(self, chart: Any) -> set:
        """The major objects, plus every object a customised object list
        names (configure_immanuel_settings objects=[..., 'CHIRON', 'CERES']):
        the caller asked for those, so dropping them was silent data loss.
        Comparing against immanuel's defaults isn't enough: Chiron, the nodes
        and Lilith are in them, so an explicit request for one was dropped.
        With the default list, output is the major set as before."""
        configured = set(chart._config.objects)
        if configured == _DEFAULT_OBJECTS:
            return set(self.INCLUDED_OBJECTS)
        return set(self.INCLUDED_OBJECTS) | configured

    def _convert_to_dict(self, obj: Any) -> Any:
        """
        Recursively convert an Immanuel object to a dict using ToJSON logic.
        """
        # Use base ToJSON serializer to get proper dict representation
        return json.loads(json.dumps(obj, cls=ToJSON))

    def _extract_dignity_info(self, obj_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Extract simplified dignity information from full object data.

        Args:
            obj_data: Full object dictionary from chart

        Returns:
            Simplified dignity dict with primary, secondary (optional), and strength_score
        """
        # Check if object has dignity/dignities data
        dignities = obj_data.get('dignities')
        score = obj_data.get('score')

        # If no dignities data, return None
        if not dignities:
            return None

        # Determine primary dignity (highest precedence)
        primary = None
        strength_score = score if score is not None else 0
        secondary = None

        # Check for primary dignities
        if dignities.get('ruler'):
            primary = 'Ruler'
        elif dignities.get('exalted'):
            primary = 'Exalted'
        elif dignities.get('detriment'):
            primary = 'Detriment'
        elif dignities.get('fall'):
            primary = 'Fall'
        elif dignities.get('peregrine'):
            primary = 'Peregrine'

        # Check for secondary dignities (if no primary found, or can be added)
        if dignities.get('triplicity_ruler') and not secondary:
            secondary = 'Triplicity Ruler'
        elif dignities.get('term_ruler') and not secondary:
            secondary = 'Term Ruler'
        elif dignities.get('face_ruler') and not secondary:
            secondary = 'Face Ruler'

        # If we found any dignity info or have a non-zero score, return it
        if primary or secondary or strength_score != 0:
            result = {
                'primary': primary,
                'strength_score': strength_score
            }
            if secondary:
                result['secondary'] = secondary
            return result

        return None

    def _extract_position_details(self, v: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract comprehensive position details for compact mode.

        Includes core data (name, sign, longitude, house, retrograde, dignity) plus
        extended positional details (declination, speed, out-of-bounds status) when available.

        Args:
            v: Full object dictionary from chart

        Returns:
            Comprehensive position dict optimized for compact mode
        """
        # Extract basic position data
        obj_data = {
            'name': v.get('name'),
            'sign': v.get('sign', {}).get('name'),
            'sign_longitude': v.get('sign_longitude', {}).get('formatted'),
            'house': v.get('house', {}).get('number'),
            'retrograde': v.get('movement', {}).get('retrograde', False)
        }

        # Add simplified dignity information
        dignity_data = self._extract_dignity_info(v)
        if dignity_data:
            obj_data['dignity'] = dignity_data

        # Add declination if available (distance north/south of celestial equator)
        if 'declination' in v:
            decl = v['declination']
            if isinstance(decl, dict) and 'formatted' in decl:
                obj_data['declination'] = decl['formatted']
            elif isinstance(decl, dict) and 'raw' in decl:
                obj_data['declination'] = decl['raw']
            else:
                obj_data['declination'] = str(decl)

        # Add speed/daily motion if available (negative = retrograde)
        if 'speed' in v:
            obj_data['speed'] = v['speed']
        elif 'daily_motion' in v:
            motion = v['daily_motion']
            if isinstance(motion, dict) and 'raw' in motion:
                obj_data['speed'] = motion['raw']

        # Add out-of-bounds status if available (declination exceeds ±23°27')
        if 'out_of_bounds' in v:
            obj_data['out_of_bounds'] = v['out_of_bounds']

        return obj_data

    def _extract_house_details(self, v: Dict[str, Any]) -> Dict[str, Any]:
        """
        Flatten a house cusp to the fields a reading actually needs.

        Houses used to be copied verbatim from the full ToJSON output, which
        left the compact charts carrying immanuel's whole nested wrapper for
        all twelve cusps - direction, degrees/minutes/seconds, decan, speed,
        declination, size - while objects and aspects beside them were
        flattened. This mirrors _extract_position_details.

        Args:
            v: Full house dictionary from chart

        Returns:
            Flat house dict with number, sign, sign_longitude and longitude
        """
        return {
            'number': v.get('number'),
            'sign': v.get('sign', {}).get('name'),
            'sign_longitude': v.get('sign_longitude', {}).get('formatted'),
            'longitude': v.get('longitude', {}).get('raw'),
        }

    def default(self, obj: Any) -> Dict[str, Any]:
        # Check if this is a chart object (Natal, SolarReturn, etc.)
        if self._is_chart_object(obj):
            # First convert to dict using the base ToJSON serializer
            chart_dict = self._convert_to_dict(obj)

            # Build the simplified output dictionary
            compact_chart = {}

            included = self._included_objects(obj)

            # Simplify and filter objects
            if KEY_OBJECTS in chart_dict:
                simplified_objects = {}
                for k, v in chart_dict[KEY_OBJECTS].items():
                    if v.get('index') in included:
                        # Use consolidated position extraction method
                        obj_data = self._extract_position_details(v)
                        simplified_objects[k] = obj_data
                compact_chart['objects'] = simplified_objects

            # Simplify houses
            if KEY_HOUSES in chart_dict:
                compact_chart['houses'] = {
                    k: self._extract_house_details(v)
                    for k, v in chart_dict[KEY_HOUSES].items()
                }

            # Simplify and filter aspects - always returns a list
            if KEY_ASPECTS in chart_dict:
                simplified_aspects = []
                # Resolve object names for aspects
                object_names = {obj['index']: obj['name'] for obj in chart_dict.get(KEY_OBJECTS, {}).values()}

                aspects_data = chart_dict[KEY_ASPECTS]

                # Handle nested dict format: {from_object_id: {to_object_id: aspect_dict}}.
                # The nesting keys carry direction: in an aspects_to chart
                # (synastry, transit-to-natal), from = this chart's object and
                # to = the aspected chart's object. active/passive cannot
                # recover this (immanuel assigns those by speed), so the
                # direction is captured here as from_object/to_object.
                for from_key, aspects_for_object in aspects_data.items():
                    if isinstance(aspects_for_object, dict):
                        for to_key, aspect in aspects_for_object.items():
                            if isinstance(aspect, dict) and aspect.get('aspect') in self.INCLUDED_ASPECTS:
                                # Only include aspects between major objects
                                active_index = aspect.get('active')
                                passive_index = aspect.get('passive')

                                # Filter to only major objects
                                if active_index in included and passive_index in included:
                                    active_name = object_names.get(active_index)
                                    passive_name = object_names.get(passive_index)
                                    if active_name and passive_name:
                                        try:
                                            from_index = int(from_key)
                                            to_index = int(to_key)
                                        except (TypeError, ValueError):
                                            from_index = to_index = None
                                        simplified_aspects.append({
                                            'type': aspect.get('type'),
                                            # The angle is locale-proof where 'type'
                                            # is translated; interpretations key on it.
                                            'angle': aspect.get('aspect'),
                                            'object1': active_name,
                                            'object2': passive_name,
                                            # Signed deviation from exact; made
                                            # absolute below, after dedupe.
                                            'orb': aspect.get('difference', {}).get('raw'),
                                            'active': active_index,
                                            'passive': passive_index,
                                            'from_object': object_names.get(from_index),
                                            'to_object': object_names.get(to_index)
                                        })

                # Deduplicate mirrored duplicates: in a single chart, each
                # aspect appears under both objects with identical content.
                # The key must include the orb so that genuinely distinct
                # cross-chart aspects survive - in synastry, "A's Sun square
                # B's Moon" and "A's Moon square B's Sun" share planets and
                # type but differ in orb, and both are astrologically real.
                seen_aspects = set()
                deduplicated_aspects = []
                for aspect in simplified_aspects:
                    orb = aspect.get('orb')
                    aspect_key = (
                        aspect['active'],
                        aspect['passive'],
                        aspect['type'],
                        round(orb, 4) if isinstance(orb, float) else orb
                    )

                    if aspect_key not in seen_aspects:
                        seen_aspects.add(aspect_key)
                        deduplicated_aspects.append(aspect)

                # Report the orb as an absolute deviation from exact, like the
                # full tools. Its sign is only the side of exact, not whether
                # the aspect applies. The dedupe key above keeps the sign, so
                # two synastry aspects with equal, opposite orbs both survive.
                for aspect in deduplicated_aspects:
                    if isinstance(aspect.get('orb'), (int, float)):
                        aspect['orb'] = abs(aspect['orb'])

                compact_chart['aspects'] = deduplicated_aspects

            return compact_chart

        # Fallback for other types
        return super().default(obj)
