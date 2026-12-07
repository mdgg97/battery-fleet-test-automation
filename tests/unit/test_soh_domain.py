"""Unit tests for SoH logic - designed with ISTQB techniques:
equivalence partitioning + boundary value analysis around 70 % and 80 %."""

import pytest

from app.domain import ValidationError, calculate_soh, classify_soh

pytestmark = pytest.mark.unit


@pytest.mark.req("REQ-001")
@pytest.mark.parametrize("measured, nominal, expected", [
    (3.0, 3.0, 100.0),
    (2.85, 3.0, 95.0),
    (4.5, 6.0, 75.0),
    (1.0, 3.0, 33.3),    # rounding to one decimal
    (3.6, 3.0, 120.0),   # upper plausibility limit is still valid
])
def test_soh_calculation(measured, nominal, expected):
    assert calculate_soh(measured, nominal) == expected


@pytest.mark.req("REQ-002")
@pytest.mark.parametrize("soh, status", [
    # boundary values around the CRITICAL/WARNING threshold (70 %)
    (69.9, "CRITICAL"), (70.0, "WARNING"), (70.1, "WARNING"),
    # boundary values around the WARNING/OK threshold (80 %)
    (79.9, "WARNING"), (80.0, "OK"), (80.1, "OK"),
    # one representative per equivalence class
    (35.0, "CRITICAL"), (75.0, "WARNING"), (95.0, "OK"),
])
def test_soh_classification_boundaries(soh, status):
    assert classify_soh(soh) == status


@pytest.mark.req("REQ-003")
@pytest.mark.parametrize("measured, nominal", [
    (0, 3.0),        # zero
    (-1.0, 3.0),     # negative
    (3.61, 3.0),     # just above 120 %
    (2.0, 0),        # invalid nominal value
])
def test_implausible_measurements_are_rejected(measured, nominal):
    with pytest.raises(ValidationError):
        calculate_soh(measured, nominal)
