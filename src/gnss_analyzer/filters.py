"""Composable predicates. Each failed predicate contributes its own reason."""
from functools import partial
from .parsing import number


def valid_coordinates(row):
    return all(number(row.get(k), low, high) is not None
               for k, low, high in (("latitude", -90, 90), ("longitude", -180, 180)))


def min_satellites(row, minimum=8):
    n = number(row.get("satellites"), 0, integer=True)
    return n is not None and n >= minimum


def max_accuracy(row, maximum=5.0):
    return number(row.get("accuracy_m"), 0, maximum) is not None


def speed_in_range(row, maximum=60.0):
    return number(row.get("speed_kmh"), 0, maximum) is not None


def make_max_accuracy_filter(limit):
    def accuracy_within_limit(row):
        return max_accuracy(row, limit)
    return accuracy_within_limit


def predicate_name(rule):
    if isinstance(rule, partial):
        return predicate_name(rule.func)
    return getattr(rule, "__name__", type(rule).__name__)


def rejection_reasons(row, rules):
    return [predicate_name(rule) for rule in rules if not rule(row)]


def apply_filters(rows, *filters):
    accepted, rejected = [], []
    for row in rows:
        reasons = rejection_reasons(row, filters)
        if reasons:
            rejected.append((row, reasons))
        else:
            accepted.append(row)
    return accepted, rejected


from abc import ABC, abstractmethod
from dataclasses import dataclass
from .models import GNSSPoint


class BaseFilter(ABC):
    reason: str

    @abstractmethod
    def accepts(self, point: GNSSPoint) -> bool:
        """Return whether the typed measurement satisfies this rule."""


@dataclass(frozen=True)
class AccuracyFilter(BaseFilter):
    maximum: float = 5.0
    reason = "accuracy_within_limit"

    def accepts(self, point):
        return point.accuracy_m is not None and point.accuracy_m <= self.maximum


@dataclass(frozen=True)
class SatelliteFilter(BaseFilter):
    minimum: int = 8
    reason = "min_satellites"

    def accepts(self, point):
        return point.satellites is not None and point.satellites >= self.minimum
