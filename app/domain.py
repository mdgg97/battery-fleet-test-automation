"""Domain logic of the system under test: battery State of Health (SoH)."""

from __future__ import annotations

SOH_WARNING_THRESHOLD = 80.0   # below this value the battery needs attention
SOH_CRITICAL_THRESHOLD = 70.0  # below this value the battery must be replaced
MAX_CAPACITY_FACTOR = 1.2      # a measurement above 120 % of nominal is implausible


class ValidationError(ValueError):
    """Raised when a measurement is not plausible."""


def calculate_soh(measured_capacity_ah: float, nominal_capacity_ah: float) -> float:
    """Return SoH in percent, rounded to one decimal place."""
    if nominal_capacity_ah <= 0:
        raise ValidationError("nominal capacity must be greater than 0")
    if measured_capacity_ah <= 0:
        raise ValidationError("measured capacity must be greater than 0")
    # compare the rounded ratio: 3.0 * 1.2 == 3.5999999999999996 in floating point,
    # which wrongly rejected the boundary value 3.6 Ah (found by a boundary value test)
    if round(measured_capacity_ah / nominal_capacity_ah, 9) > MAX_CAPACITY_FACTOR:
        raise ValidationError("measured capacity is above 120 % of nominal capacity")
    return round(measured_capacity_ah / nominal_capacity_ah * 100, 1)


def classify_soh(soh_percent: float) -> str:
    """Map a SoH value to a status: OK, WARNING or CRITICAL."""
    if soh_percent < SOH_CRITICAL_THRESHOLD:
        return "CRITICAL"
    if soh_percent < SOH_WARNING_THRESHOLD:
        return "WARNING"
    return "OK"
