"""Check pressure sizing against an independent search in cam coordinates."""
from decimal import Decimal as D, localcontext
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys
import unittest

from camwright import geometry
from camwright.evaluation import calculate
from camwright.pressure import pressure_guide
from camwright.project import identity
from .test_project import example


def independent_maximum(project):
    """Search the actual signed motion, with no reflection or stationary formula."""
    with localcontext() as ctx:
        ctx.prec = 85
        pi = D("3.141592653589793238462643383279502884197169399375105820974944592307816406")
        limit = D(project["maximum_pressure_slope"])
        best = start = D(0)
        for row in project["segments"]:
            end = D(row["end_mm"])
            height = end - start
            span = D(row["span_deg"]) * pi / 180

            def required(u):
                lift = start + height * (10*u**3 - 15*u**4 + 6*u**5)
                speed = height * (30*u**2 - 60*u**3 + 30*u**4) / span
                return abs(speed) / limit - lift

            lo, hi = D(0), D(1)
            for _ in range(150):
                left, right = (2*lo + hi) / 3, (lo + 2*hi) / 3
                if required(left) < required(right):
                    lo = left
                else:
                    hi = right
            best = max(best, required((lo + hi) / 2))
            start = end
        return best


class PressureGuideTests(unittest.TestCase):
    def test_required_pitch_encloses_independent_maximum(self):
        cases = [
            ("0.5", [("120", "20"), ("60", "20"), ("120", "0"), ("60", "0")]),
            (".17", [("90", "5"), ("36", "42"), ("140", "8"), ("94", "0")]),
            ("1", [("180", "7.5"), ("28", "5"), ("20", "5"), ("132", "0")]),
            (".000000000001", [(".000000000001", "100000"), ("359.999999999999", "0")]),
            ("1", [("360", "0")]),
        ]
        for slope, cycle in cases:
            with self.subTest(slope=slope, cycle=cycle):
                project = dict(example(), maximum_pressure_slope=slope, roller_radius="+004.012345678901",
                               segments=[dict(span_deg=s, end_mm=h) for s, h in cycle])
                guide = pressure_guide(project)
                bound = guide["minimum_pitch_mm"]
                best = independent_maximum(project)
                self.assertLessEqual(D(bound["lower"]), best)
                self.assertGreaterEqual(D(bound["upper"]), best)
                self.assertEqual(guide["current_pitch_mm"], "29.012345678901")
                self.assertEqual(guide["fixed_roller_mm"], "+004.012345678901")
                base = best - D(project["roller_radius"])
                if 0 < base <= 100000:
                    self.assertTrue(base <= D(guide["trial_base_mm"]) < base + D(".001"))
                else:
                    self.assertIsNone(guide["trial_base_mm"])
                    self.assertFalse(guide["would_change_base"])

    def test_trial_at_fixed_roller_and_adjacent_rejected_base(self):
        rejected = dict(example(), base_radius="20")
        guide = pressure_guide(rejected)
        self.assertEqual(guide["scope"], "pressure_only")
        self.assertEqual(guide["minimum_pitch_mm"], {"lower": "27.020010569", "upper": "27.02001057"})
        self.assertEqual(guide["trial_base_mm"], "22.021")
        self.assertTrue(guide["would_change_base"])
        below = geometry.check_design(dict(rejected, base_radius="22.020"))
        self.assertEqual(below["segments"][0]["checks"]["pressure"]["status"], "fail")
        trial = dict(rejected, base_radius=guide["trial_base_mm"])
        self.assertEqual(geometry.check_design(trial)["status"], "pass")
        self.assertFalse(pressure_guide(dict(trial, base_radius="+022.02100"))["would_change_base"])
        self.assertEqual(rejected["base_radius"], "20")

    def test_pressure_success_alone_never_releases_geometry(self):
        project = dict(example(), maximum_pressure_slope="1")
        project["base_radius"] = pressure_guide(project)["trial_base_mm"]
        self.assertEqual(project["base_radius"], "5.234")
        checked = calculate("check", project)
        first = checked["result"]["segments"][0]["checks"]
        self.assertEqual(first["pressure"]["status"], "pass")
        self.assertEqual(first["convex_pitch"]["status"], "fail")
        exported = calculate("export", project, identity(project))
        self.assertIn("error", exported)
        self.assertNotIn("zip_base64", exported)

    def test_cli_summary_preserves_the_result_without_visual_samples(self):
        path = Path(__file__).parents[1] / "camwright/examples/rejected.json"
        run = subprocess.run([sys.executable, "-m", "camwright", "check", path, "--summary"],
                             capture_output=True, check=True, timeout=35)
        summary = json.loads(run.stdout)
        self.assertLess(len(run.stdout), 5000)
        checked = calculate("check", json.loads(path.read_bytes()))
        for field in ("project_id", "implementation_version", "check_limits", "result", "pressure_guide"):
            self.assertEqual(checked[field], summary[field])
        self.assertNotIn("preview", summary)
        self.assertNotIn("inspection_id", summary)


class BudgetTests(unittest.TestCase):
    def test_every_box_including_the_last_sibling_consumes_work(self):
        # (u - 1/2)^2 + 1/64. Both children prove positive after one split.
        p = list(map(geometry.I.exact, [Fraction(17, 64), -1, 1]))
        for budget, expected in [(1, "unknown"), (2, "unknown"), (3, "pass")]:
            result = geometry.certify(p, budget=budget)
            self.assertEqual(result["boxes"], budget)
            self.assertEqual(result["status"], expected)
        self.assertEqual(geometry.certify(p, budget=2)["interval"], ["1/2", "1"])
