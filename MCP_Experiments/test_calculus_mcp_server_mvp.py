import pytest
'''
to test, first install pytest and run: PYTHONPATH=MCP_Experiments .venv/bin/python -m pytest -q MCP_Experiments/test_calculus_mcp_server_mvp.py
'''
from calculus_mcp_server_mvp import (
    numerical_integral,
    polynomial_derivative,
    polynomial_integral,
)


def test_constant_derivative():
    assert polynomial_derivative([5]) == "0"


def test_zero_polynomial_derivative():
    assert polynomial_derivative([0, 0, 0]) == "0"


def test_sign_formatting():
    assert polynomial_derivative([1, -2, 3]) == "2x - 2"


def test_reversed_integral():
    forward = numerical_integral("sin", 0.0, 1.0)
    backward = numerical_integral("sin", 1.0, 0.0)
    assert abs(forward + backward) < 1e-12


def test_zero_width_interval():
    assert numerical_integral("cos", 2.0, 2.0) == 0.0


def test_bool_n_rejected():
    with pytest.raises(TypeError):
        numerical_integral("sin", 0.0, 1.0, True)


def test_polynomial_integral_matches_expected_trapezoid_value():
    value = polynomial_integral([1.0, 0.0, 0.0], 0.0, 1.0, n=100000)
    assert abs(value - (1.0 / 3.0)) < 1e-6


def test_polynomial_integral_reversed_interval():
    forward = polynomial_integral([1.0, 0.0, 0.0], 0.0, 1.0, n=1000)
    backward = polynomial_integral([1.0, 0.0, 0.0], 1.0, 0.0, n=1000)
    assert abs(forward + backward) < 1e-9


def test_exp_overflow_is_controlled():
    with pytest.raises(ValueError):
        numerical_integral("exp", 0.0, 1000.0)
