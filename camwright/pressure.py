"""Outward bounds for pressure-only sizing of an in-line 3-4-5 motion."""
from fractions import Fraction
import math

from .geometry import I, PI, load_design, sqrt_interval


def segment_threshold(segment, slope):
    """Required zero-lift pitch radius before intersecting with positive radii."""
    height = abs(segment.end_mm - segment.start_mm)
    low = min(segment.start_mm, segment.end_mm)
    if not height:
        return I.exact(-low)
    # Mirror a fall about u = 1/2. In either direction maximize P'(x)/a - P(x)
    # over the rise from the lower endpoint. Its unique interior peak solves
    # 2(1 - 2x) = a*x*(1 - x). The rationalized root avoids cancellation.
    a = PI * (slope * segment.span_deg / 180)
    x = I.exact(4) / (a + 4 + sqrt_interval(a * a + 16))
    square = x * x
    position = square * x * (10 - 15 * x + 6 * square)
    velocity = 30 * square * (1 - x) * (1 - x)
    return height * (velocity / a - position) - low


def decimal(units, places):
    """Format nonnegative integer units, including values below one."""
    whole, part = divmod(units, 10**places)
    return f"{whole}.{part:0{places}d}".rstrip("0").rstrip(".")


def pressure_guide(project):
    base, roller, slope, segments = load_design(project)
    bounds = [segment_threshold(segment, slope) for segment in segments]
    lower = max(Fraction(0), max(v.lo for v in bounds))
    upper = max(Fraction(0), max(v.hi for v in bounds))
    # Grid the base AFTER subtracting the entered roller. A trial can still
    # fail convexity or local roller curvature, or hit a checker work limit.
    units = math.ceil((upper - roller) * 1000)
    trial = decimal(units, 3) if lower > roller and units <= 100_000_000 else None
    return {
        "scope": "pressure_only",
        "current_pitch_mm": decimal(int((base + roller) * 10**12), 12),
        "minimum_pitch_mm": {
            "lower": decimal(math.floor(lower * 10**9), 9),
            "upper": decimal(math.ceil(upper * 10**9), 9),
        },
        "fixed_roller_mm": project["roller_radius"],
        "trial_base_mm": trial,
        "would_change_base": trial is not None and base != Fraction(units, 1000),
    }
