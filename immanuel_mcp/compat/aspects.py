"""Transit and return charts that hold the natal chart still.

immanuel 1.9 decides applying/separating from both objects' speeds, and when
a chart built with ``aspects_to`` is a ``Transits`` or ``Progressed`` chart it
freezes the other chart's speeds, so its own objects are always the active
ones (as astro.com treats transits). Every other class is treated as a
synastry, with both charts moving.

``charts.Transits`` only casts the present moment, so the transit-to-natal
tools build ``Natal(transit_subject, aspects_to=natal)``, and the return
tools build ``SolarReturn``/``Natal`` against the natal chart. Those get the
synastry treatment: a fast natal Moon can be "active" against a slow transit
and decide whether it applies. These classes run the same aspect search with
the natal chart frozen. Synastry (two natal charts) keeps both moving.
"""

from immanuel import charts
from immanuel.reports import aspect


class _HoldsTargetStill:
    def set_aspects(self) -> None:
        if self._aspects_to is None:
            super().set_aspects()
            return
        self._aspects = aspect.synastry(
            self._objects,
            self._aspects_to._objects,
            freeze_target_speeds=True,
            config=self._config,
        )


class TransitAgainstNatal(_HoldsTargetStill, charts.Natal):
    """A chart of a transit moment (or a lunar return) whose aspects_to
    chart stands still."""


class SolarReturnAgainstNatal(_HoldsTargetStill, charts.SolarReturn):
    """A solar return whose aspects_to chart stands still."""
