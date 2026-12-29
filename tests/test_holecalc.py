"""
Tests for the holecalc.py module

The tests here are designed to unit test the math equations used for hole/pin size calculations
"""


from holecalc import holecalc
from decimal import Decimal
import pytest
import sys


def test_import():
    """Test whether module to be tested was successfully imported"""
    for i in sys.modules:
        print(i)
    assert "holecalc" in sys.modules


class TestHoleSizeCalculation:
    """Unit test the functions that calculate bore diameter from three pin diameters"""
    def test_example_values_1(self):
        test_result = holecalc.calculate_hole_size("1", "2", "3")['result']
        assert str(test_result.quantize(Decimal("0.001"))) == "6.000"

    def test_example_values_2(self):
        test_result = holecalc.calculate_hole_size("5", "2", "8")['result']
        assert str(test_result.quantize(Decimal("0.001"))) == "24.375"

    def test_examples_values_3(self):
        test_result = holecalc.calculate_hole_size("0.113", "0.278", "0.156")['result']
        assert str(test_result.quantize(Decimal("0.001"))) == "0.440"

    def test_zero_input(self):
        assert holecalc.calculate_hole_size("0", "1", "2") == \
               {'result': None, 'error': 'Cannot calculate hole dimension, check pin values'}

    def test_invalid_input(self):
        assert holecalc.calculate_hole_size("50", "1", "0.01") == \
               {'result': None, 'error': 'Cannot calculate hole dimension, check pin values'}

    def test_invalid_input_2(self):
        assert holecalc.calculate_hole_size("1", "1", "0.16") == \
               {'result': None, 'error': 'Cannot calculate hole dimension, check pin values'}

    def test_invalid_input_3(self):
        assert holecalc.calculate_hole_size("1", "1", "0.25") == \
               {'result': None, 'error': 'Cannot calculate hole dimension, check pin values'}

    def test_tolerance_hole_measurement_in(self):
        results = holecalc.calculate_hole_size_limits(
            ("1.000", "ZZ", True),
            ("2.000", "ZZ", True),
            ("3.000", "ZZ", True), "in")
        assert results[0]['error'] is None
        assert results[0]['error'] is None
        assert str(results[0]['result'].quantize(Decimal("0.0001"))) == "6.0000"
        assert str(results[1]['result'].quantize(Decimal("0.0001"))) == "6.0003"

    def test_tolerance_hole_measurement_mm(self):
        results = holecalc.calculate_hole_size_limits(
            ("1.00", "ZZ", True),
            ("2.00", "ZZ", True),
            ("3.00", "ZZ", True), "mm")
        assert results[0]['error'] is None
        assert results[0]['error'] is None
        assert str(results[0]['result'].quantize(Decimal("0.01"))) == "6.00"
        assert str(results[1]['result'].quantize(Decimal("0.01"))) == "6.00"

    def test_tolerance_hole_measurement_mm_2(self):
        results = holecalc.calculate_hole_size_limits(
            ("64.25", "Y", True),
            ("11.10", "Z", True),
            ("25.35", "ZZ", True), "mm")
        assert results[0]['error'] is None
        assert results[0]['error'] is None
        assert str(results[0]['result'].quantize(Decimal("0.001"))) == "240.219"
        assert str(results[1]['result'].quantize(Decimal("0.001"))) == "240.173"


class TestPinTolerance:
    """Unit test functions that calculate gage pin tolerances"""

    SMALL_IN = {
        "XX": "0.000020", "X": "0.000040", "Y": "0.000070", "Z": "0.000100", "ZZ": "0.000200"
    }
    SMALL_MM = {
        "XX": "0.00051", "X": "0.00102", "Y": "0.00178", "Z": "0.00254", "ZZ": "0.00508"
    }

    def _check_tolerances(self, diameter, units, tolerances):
        nominal = Decimal(diameter)
        for tol_class, tolerance in tolerances.items():
            delta = Decimal(tolerance)
            plus = holecalc.pin_tolerance_limits(diameter, tol_class, True, units)
            minus = holecalc.pin_tolerance_limits(diameter, tol_class, False, units)
            assert plus == (nominal, nominal + delta)
            assert minus == (nominal - delta, nominal)

    @pytest.mark.parametrize("diameter", ["0.0011", "0.5000", "0.8250"])
    def test_in_small_tolerances(self, diameter):
        self._check_tolerances(diameter, "in", self.SMALL_IN)

    @pytest.mark.parametrize("diameter", ["9.0101", "10.0000", "12.0100"])
    def test_in_large_tolerances(self, diameter):
        self._check_tolerances(diameter, "in", {
            "XX": "0.000100", "X": "0.000200", "Y": "0.000300", "Z": "0.000400", "ZZ": "0.000800"
        })

    @pytest.mark.parametrize("diameter", ["0.255", "10.000", "20.960"])
    def test_mm_small_tolerances(self, diameter):
        self._check_tolerances(diameter, "mm", self.SMALL_MM)

    @pytest.mark.parametrize("diameter", ["228.851", "250.000", "305.050"])
    def test_mm_large_tolerances(self, diameter):
        self._check_tolerances(diameter, "mm", {
            "XX": "0.00254", "X": "0.00508", "Y": "0.00762", "Z": "0.01016", "ZZ": "0.02032"
        })

    def test_invalid_tolerance_units(self):
        with pytest.raises(ValueError, match="Invalid units"):
            holecalc.pin_tolerance_limits("1.0", "X", True, units="garbage")

    def test_invalid_tolerance_class(self):
        with pytest.raises(ValueError, match="Invalid tolerance class"):
            holecalc.pin_tolerance_limits("1.0", "YX", True, units="in")

    # The current lower limits are exclusive and differ between the two unit systems.
    @pytest.mark.parametrize("units, diameter", [
        ("in", "0.0009"), ("in", "0.0010"), ("in", "21.0101"),
        ("mm", "0.253"), ("mm", "0.254"), ("mm", "533.651"),
    ])
    def test_out_of_range_diameters(self, units, diameter):
        assert holecalc.pin_tolerance_limits(diameter, "X", True, units) is None

    @pytest.mark.parametrize("units, diameter, maximum", [
        ("in", "21.010", "21.010500"),
        ("mm", "533.65", "533.66270"),
    ])
    def test_upper_limit_is_inclusive(self, units, diameter, maximum):
        result = holecalc.pin_tolerance_limits(diameter, "X", True, units)
        assert result == (Decimal(diameter), Decimal(maximum))

    @pytest.mark.parametrize("units, diameter, tolerances", [
        ("in", "0.0011", SMALL_IN), ("in", "0.8250", SMALL_IN),
        ("mm", "0.255", SMALL_MM), ("mm", "20.960", SMALL_MM),
    ])
    def test_pin_size_wrapper(self, units, diameter, tolerances):
        nominal = Decimal(diameter)
        for tol_class, tolerance in tolerances.items():
            result = holecalc.pin_size_wrapper(diameter, tol_class, True, units)
            assert result['error'] is None
            assert result['result'] == (nominal, nominal + Decimal(tolerance))


class TestReversePin:
    """Unit tests for the functions that calculate the third pin diameter from two pin diameters
    and a bore diameter."""

    def test_reverse_calculation_1(self):
        precision = Decimal("0.0001")
        test_result = holecalc.calculate_remaining_pin(bore_dia="6", pin1="1", pin2="2")
        assert test_result['result'].quantize(precision) == Decimal("3.0000")

    def test_reverse_calculation_2(self):
        precision = Decimal("0.0001")
        test_result = holecalc.calculate_remaining_pin(bore_dia="240.219",
                                                       pin1="64.25",
                                                       pin2="11.1")
        assert test_result['result'].quantize(precision) == Decimal("25.3500")

    def test_reverse_invalid_bore(self):
        test_result = holecalc.calculate_remaining_pin(bore_dia="2", pin1="3", pin2="1")
        assert test_result['result'] is None
        assert test_result['error'] == "Cannot calculate pin dimension, check pin/bore diameters"

    def test_reverse_invalid_bore_2(self):
        test_result = holecalc.calculate_remaining_pin(bore_dia="1.109", pin1="1", pin2="1")
        assert test_result['result'] is None
        assert test_result['error'] == "Cannot calculate pin dimension, check pin/bore diameters"

    def test_reverse_negative_value(self):
        test_result = holecalc.calculate_remaining_pin(bore_dia="6", pin1="-3", pin2="1")
        assert test_result['result'] is None
        assert test_result['error'] == "Cannot calculate pin dimension, check pin/bore diameters"
