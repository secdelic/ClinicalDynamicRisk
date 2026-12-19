import itertools
import unittest
import tempfile
from pathlib import Path
from docx import Document
import numpy as np
from clinical_dynamic_risk import validation as v, metrics as m
from clinical_dynamic_risk.graphics.render import draw
from clinical_dynamic_risk.reporting import add_table, journal_value


class Checks(unittest.TestCase):
    def test_ties(self):
        d = m.metrics([0, 1, 0, 1], [.5]*4)
        self.assertEqual((d["auc"], d["ap"], d["brier"], d["slope"]), (.5, .5, .25, None))
        self.assertIsNone(m.metrics([0, 0], [.2, .3])["auc"])
        self.assertAlmostEqual(d["offset"], 0)

    def test_free_intercept(self):
        # Two nonseparated groups. Observed risks are 1/4 and 3/4.
        y = [1, 0, 0, 0, 1, 1, 1, 0]
        p = [.1]*4+[.5]*4
        self.assertAlmostEqual(m.metrics(y, p)["slope"], 1., places=10)
        self.assertAlmostEqual(m.metrics(y[::-1], p)["slope"], -1., places=10)
        self.assertIsNone(m.metrics([0, 1], [.2, .7])["slope"])

    def test_synthetic_slopes(self):
        import runpy
        from scipy.optimize import root
        from scipy.special import expit, logit
        from unittest.mock import patch
        run = runpy.run_path(str(Path(__file__).resolve().parents[1]/"examples"/"synthetic.py"))
        original = m.metrics
        slopes = []

        def checked(y, p):
            result = original(y, p)
            x = np.column_stack([np.ones(len(p)), logit(p)])
            ref = root(lambda b: x.T@(expit(x@b)-y), [0., 1.])
            self.assertTrue(ref.success)
            self.assertAlmostEqual(result["slope"], ref.x[1], places=8)
            slopes.append(result["slope"])
            return result

        with tempfile.TemporaryDirectory() as folder, patch.object(m, "metrics", checked):
            run["demo"](folder)
        self.assertEqual(len(slopes), 2)

    def test_missing(self):
        with self.assertRaises(ValueError):
            m.metrics([0, np.nan], [.2, .4])
        with self.assertRaises(ValueError):
            m.metrics([0, 1], [2, .4])

    def test_bins(self):
        rows = list(m.reliability([1, 0, 1], [0, .5, 1], [0, .5, .6, 1]))
        self.assertEqual([r["n"] for r in rows], [1, 1, 1])

    def test_bounds(self):
        x = np.array([[.2, .4, .8], [.7, .6, .3], [.4, .9, .1]])
        w = np.array([1, -2, 1])
        brute = [np.mean(((x-np.array([1, a, b])[:, None])**2)@w)
                 for a, b in itertools.product([0, 1], repeat=2)]
        np.testing.assert_allclose(m.logical_bounds([1, np.nan, np.nan], x, w), [min(brute), max(brute)])

    def test_switch(self):
        a, b = np.array([.4, .2]), np.array([.1, .9])
        old, new = np.array([0, 1]), np.array([1, 1])
        np.testing.assert_allclose(m.switch_contributions(a, b, old, new),
                                   (a-new)**2-(b-new)**2-(a-old)**2+(b-old)**2, atol=1e-15)

    def test_pairing(self):
        d = m.paired_bootstrap([1, 0], [.1, .8], [.1, .8], [1, 2], draws=60, seed=2, metric="auc")
        self.assertEqual((d["lower"], d["upper"]), (0, 0))
        self.assertGreater(d["invalid"], 0)
        self.assertEqual(d["valid"]+d["invalid"], 60)

    def test_groups(self):
        d = m.cluster_mean([1, 1, 3, 3], [0, 0, 1, 1], [0, 1, 2, 3])
        self.assertAlmostEqual(d["se"], 1)
        self.assertEqual(d["df"], 1)

    def test_exchange(self):
        np.testing.assert_allclose(m.select([.7, .7, .2], 1), [.5, .5, 0])
        d = m.exchange([0, 1], [.8, .1], [.1, .9], 1)
        self.assertEqual(d["gained"], 1)

    def test_purge(self):
        for a, b in v.held_out_folds([1, 1, 2, 2], ["a", "b", "b", "c"], [7, 7, 8, 8]):
            self.assertEqual((len(a), len(b)), (1, 2))
        with self.assertRaises(ValueError):
            list(v.held_out_folds([1, 2], ["a", "b"], [2, 2]))

    def test_clocks(self):
        self.assertEqual(v.available([1, 1, 4], [1, 2, 1], [1, 1, 1]).tolist(), [True, False, False])

    def test_design(self):
        rule = v.transformation([[1], [3]])
        self.assertEqual(v.apply([[5]], rule).item(), 3)
        self.assertEqual(v.probability([[0]], dict(status="ESTIMATED", coef=[1], intercept=0)).item(), .5)

    def test_formats(self):
        with tempfile.TemporaryDirectory() as root:
            p = dict(kind="forest", labels=["Synthetic"], xlabel="Level", series=[dict(data=[[1, 2, 3]])])
            self.assertFalse(draw(dict(id="test", mm=85, rows=[dict(mm=60, panels=[p])]), root))
            self.assertEqual(len(list(Path(root).glob("test.*"))), 4)
            p["series"][0]["data"] = [[3, 2, 1]]
            with self.assertRaises(ValueError):
                draw(dict(id="test", rows=[dict(mm=60, panels=[p])]), root)

    def test_tables(self):
        self.assertEqual(journal_value("9,876,543.00"), "9876543.00")
        for mode in ["report", "journal"]:
            table = add_table(Document(), "Sample", [["Count"], ["2,301"]], "Example", mode=mode)
            self.assertEqual("w:shd" in table._tbl.xml, mode == "report")
            self.assertEqual("," in table.cell(1, 0).text, mode == "report")
