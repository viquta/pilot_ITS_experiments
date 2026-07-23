# calculus_mcp_server_mvp.py
from math import isfinite, sin, cos, exp
from typing import Literal
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Secure-Calculus-Engine")
EPS = 1e-12
MAX_INTERVALS = 100_000
MAX_COEFFICIENTS = 10_000


def _validate_coefficients(coefficients: list[float]) -> None:
    if not coefficients:
        raise ValueError("coefficients must not be empty")
    if len(coefficients) > MAX_COEFFICIENTS:
        raise ValueError(f"at most {MAX_COEFFICIENTS} coefficients are supported")
    if not all(isfinite(c) for c in coefficients):
        raise ValueError("coefficients must be finite numbers")


def _format_polynomial(coefficients: list[float]) -> str:
    terms = []
    power = len(coefficients) - 1

    for coef in coefficients:
        if abs(coef) < EPS:
            power -= 1
            continue
        if power == 0:
            term = f"{coef:g}"
        elif power == 1:
            if abs(coef) == 1:
                term = "x" if coef > 0 else "-x"
            else:
                term = f"{coef:g}x"
        else:
            if abs(coef) == 1:
                term = f"x^{power}" if coef > 0 else f"-x^{power}"
            else:
                term = f"{coef:g}x^{power}"
        terms.append(term)
        power -= 1

    return " + ".join(terms).replace(" + -", " - ") or "0"


@mcp.tool()
def polynomial_derivative(coefficients: list[float]) -> str:
    """Return the symbolic derivative of a polynomial written from highest power to lowest."""
    _validate_coefficients(coefficients)

    derived = []
    power = len(coefficients) - 1
    for coef in coefficients[:-1]:
        derived_coef = coef * power
        if not isfinite(derived_coef):
            raise ValueError("derivative coefficient overflowed")
        derived.append(derived_coef)
        power -= 1

    return _format_polynomial(derived)


@mcp.tool()
def numerical_integral(
    expression_type: Literal["sin", "cos", "exp", "quadratic_demo"],
    a: float,
    b: float,
    n: int = 1000,
) -> float:
    """Numerically integrate a supported function over [a, b] using the trapezoidal rule."""
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n <= 0:
        raise ValueError("n must be positive")
    if n > MAX_INTERVALS:
        raise ValueError(f"n must not exceed {MAX_INTERVALS}")
    if not isfinite(a) or not isfinite(b):
        raise ValueError("a and b must be finite numbers")

    funcs = {
        "sin": sin,
        "cos": cos,
        "exp": exp,
        "quadratic_demo": lambda x: x**2,
    }
    if expression_type not in funcs:
        raise ValueError(f"Unsupported function type. Choose from: {', '.join(funcs)}")

    f = funcs[expression_type]
    try:
        fa = f(a)
        fb = f(b)
    except (OverflowError, ValueError) as exc:
        raise ValueError("Function could not be evaluated over the requested interval") from exc

    if not isfinite(fa) or not isfinite(fb):
        raise ValueError("Function produced a non-finite value")

    h = (b - a) / n
    total = 0.5 * (fa + fb)
    for i in range(1, n):
        total += f(a + i * h)
    return total * h

@mcp.tool()
def polynomial_integral(
    coefficients: list[float],
    a: float,
    b: float,
    n: int = 1000,
) -> float:
    """Numerically integrate a polynomial over [a, b] using the trapezoidal rule."""
    _validate_coefficients(coefficients)
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n <= 0:
        raise ValueError("n must be positive")
    if n > MAX_INTERVALS:
        raise ValueError(f"n must not exceed {MAX_INTERVALS}")
    if not isfinite(a) or not isfinite(b):
        raise ValueError("a and b must be finite numbers")

    def poly(x: float) -> float:
        return sum(
            coef * (x**power)
            for power, coef in zip(range(len(coefficients) - 1, -1, -1), coefficients)
        )

    fa = poly(a)
    fb = poly(b)
    if not isfinite(fa) or not isfinite(fb):
        raise ValueError("Polynomial produced a non-finite value")

    h = (b - a) / n
    total = 0.5 * (fa + fb)
    for i in range(1, n):
        total += poly(a + i * h)
    return total * h

@mcp.tool()
def polynomial_antiderivative(coefficients: list[float]) -> str:
    """Return the symbolic antiderivative of a polynomial."""
    _validate_coefficients(coefficients)

    integrated = []
    degree = len(coefficients) - 1

    for index, coef in enumerate(coefficients):
        new_power = degree - index + 1
        integrated_coef = coef / new_power

        if not isfinite(integrated_coef):
            raise ValueError("antiderivative coefficient overflowed")

        integrated.append(integrated_coef)

    # Add the constant-term position so formatting preserves the new degree.
    integrated.append(0.0)

    expression = _format_polynomial(integrated)

    if expression == "0":
        return "C"

    return f"{expression} + C"

if __name__ == "__main__":
    mcp.run()

