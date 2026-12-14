"""Independent arithmetic, ordering, and manuscript regressions."""

import math
import statistics
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
try:
    from normal_figures import DATA, PAGES, PAPER, audit, evidence, manifest
    from normal_paper import calculate, resolve_dynamic_fonts
    from normal_reference import integrate, rate_parts
finally:
    sys.path.pop(0)


class TestNormalReference(unittest.TestCase):
    def test_expected_residual(self):
        # m has equal mass at -1 and +3. Evaluate both support points directly.
        ys = [-3, 0, 2]
        plug, extra = rate_parts(ys, 1, 4, 2)
        direct = sum((y - m) ** 2 for y in ys for m in (-1, 3)) / 2
        self.assertEqual(plug + extra, 2 + direct / 2)
        self.assertEqual(extra, 6)
        self.assertEqual(rate_parts(ys, 1, 0, 2), (plug, 0))
        with self.assertRaises(ValueError):
            rate_parts(ys, 1, -1, 2)

    def test_schedule_and_invalid_rows(self):
        p, data, rows = evidence()
        _, mu, v, w, f = rows[1]
        plug, _ = rate_parts(data, rows[0][1], rows[0][2], p["w_prior_rate"])
        shape = p["w_prior_shape"] + len(data) / 2
        wrong = shape / plug
        # Preserve consistency of the mean step to isolate the missing term.
        wrong_v = 1 / (1 / p["m_prior_variance"] + len(data) * wrong)
        wrong_m = wrong_v * (p["m_prior_mean"] / p["m_prior_variance"] + wrong * sum(data))
        with self.assertRaisesRegex(ValueError, "Precision update"):
            audit(p, data, [rows[0], (2, wrong_m, wrong_v, wrong, f), *rows[2:]])
        for bad in [(2, mu, v, w, math.nan), (2, mu, -v, w, f), (3, mu, v, w, f)]:
            with self.assertRaises(ValueError):
                audit(p, data, [rows[0], bad, *rows[2:]])

    def test_reference_symmetry(self):
        p, _, _ = evidence()
        sample = [1, 3, 5]
        ref = integrate(dict(p, m_prior_mean=3), sample)
        self.assertAlmostEqual(ref.mean, statistics.mean(sample), places=11)
        self.assertGreater(ref.variance, 0)
        self.assertLess(ref.variance, p["m_prior_variance"])
        with self.assertRaises(ValueError):
            integrate(p, sample, intervals=3)

    def test_reference_and_reported_values(self):
        p, data, rows = evidence()
        coarse = integrate(p, data, radius=8, intervals=4096)
        fine = integrate(p, data, radius=12, intervals=16384)
        for x, y in zip(coarse, fine):
            self.assertAlmostEqual(x, y, places=10)
        self.assertAlmostEqual(fine.variance, 0.06947823, places=8)
        self.assertAlmostEqual(rows[-1][2], 0.06807830, places=8)
        self.assertAlmostEqual(rows[1][3], 0.02821733, places=8)

    def test_reported_comparisons(self):
        record = calculate()
        abstract = (PAPER / "00_abstract.md").read_text()
        results = (PAPER / "03_results.md").read_text()
        ref = record["numerical_reference"]
        fit = record["iterations"][-1]
        self.assertIn(f"{record['step_two']['relative_excess_percent']:.1f}%", abstract)
        self.assertIn(f"{record['relative_variance_shortfall_percent']:.3f}%", abstract)
        self.assertIn(f"{abs(fit['mean'] - ref['mean']):.6f}", abstract)
        for key, precision in (("mean", 6), ("variance", 8), ("precision", 8)):
            line = f"| ${fit[key]:.{precision}f}$ | ${ref[key]:.{precision}f}$ |"
            self.assertIn(line, results)

    def test_figure_inputs_and_placement(self):
        self.assertEqual(manifest(), (DATA / "SHA256SUMS").read_text())
        config = (PAPER / "config.yaml").read_text()
        self.assertIn("image: figures/cover.png", config)
        pages = [line.strip()[2:] for line in config.splitlines() if line.strip().startswith("- front_")]
        self.assertEqual(pages, [f"front_{name}.md" for name in PAGES[1:]])
        for page, name in zip(pages, PAGES[1:]):
            self.assertIn(f"(figures/{name}.png)", (PAPER / page).read_text())

    def test_dynamic_math_fonts_use_the_page_as_origin(self):
        original = 'dynamicPrefix: "assets/mathjax-4.0.0/newcm/chtml/dynamic"'
        expected = 'dynamicPrefix: new URL("assets/mathjax-4.0.0/newcm/chtml/dynamic", document.baseURI).href'
        self.assertEqual(resolve_dynamic_fonts(original), expected)
        self.assertEqual(resolve_dynamic_fonts(expected), expected)
        for invalid in ("", original + original, original + expected, original.replace("assets/", "https://")):
            with self.assertRaises(ValueError):
                resolve_dynamic_fonts(invalid)
