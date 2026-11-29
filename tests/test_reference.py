"""
test_reference.py — Reference tests for LIFELINE Phase 2.

Compares Phase 2 engine outputs to known-correct Phase 1 claims
across all 20 tier-S cases. Serves as the gold-standard regression suite.

Run with: python -m pytest tests/test_reference.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import unittest

DATASET = os.path.join(os.path.dirname(__file__), "..", "cases.xlsx")
if not os.path.exists(DATASET):
    DATASET = os.path.join(os.path.dirname(__file__),
                           "..", "..",
                           "24I-2539-B_24I-2542-B_24I-0021-B-main",
                           "cases.xlsx")


def _load_tier_s():
    if not os.path.exists(DATASET):
        return None
    from src.data_loader import load_cases
    cases = load_cases(DATASET)
    return [c for c in cases if c.header.tier == "S"]


class TestReferenceCargoOptima(unittest.TestCase):
    """Every tier-S case: computed knapsack == Phase 1 planted optimum."""

    @classmethod
    def setUpClass(cls):
        cls.tier_s = _load_tier_s()
        if cls.tier_s is None:
            raise unittest.SkipTest("Dataset not found")

    def test_cargo_optima(self):
        from src.decision_modules import module_a_cargo
        failures = []
        for case in self.tier_s:
            if not case.claims or case.claims.cargo_opt is None:
                continue
            m = module_a_cargo(case)
            got = m.result["best_value"]
            exp = case.claims.cargo_opt
            if got != exp:
                failures.append(f"{case.header.case_id}: got={got} expected={exp}")
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceSchedulingOptima(unittest.TestCase):
    """Every tier-S case: computed window count+value == Phase 1 claims."""

    @classmethod
    def setUpClass(cls):
        cls.tier_s = _load_tier_s()
        if cls.tier_s is None:
            raise unittest.SkipTest("Dataset not found")

    def test_window_count_optima(self):
        from src.decision_modules import module_c_scheduling
        failures = []
        for case in self.tier_s:
            if not case.claims or case.claims.window_count_opt is None:
                continue
            m = module_c_scheduling(case)
            got = m.result["max_count"]
            exp = case.claims.window_count_opt
            if got != exp:
                failures.append(f"{case.header.case_id}: count got={got} exp={exp}")
        self.assertEqual(failures, [], "\n".join(failures))

    def test_window_value_optima(self):
        from src.decision_modules import module_c_scheduling
        failures = []
        for case in self.tier_s:
            if not case.claims or case.claims.window_value_opt is None:
                continue
            m = module_c_scheduling(case)
            got = m.result["max_value"]
            exp = case.claims.window_value_opt
            if got != exp:
                failures.append(f"{case.header.case_id}: value got={got} exp={exp}")
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceDrumOptima(unittest.TestCase):
    """Every tier-S case: computed rod-cut value == Phase 1 drum_opt."""

    @classmethod
    def setUpClass(cls):
        cls.tier_s = _load_tier_s()
        if cls.tier_s is None:
            raise unittest.SkipTest("Dataset not found")

    def test_drum_optima(self):
        from src.decision_modules import module_g_pipeline_drum
        failures = []
        for case in self.tier_s:
            if not case.claims or case.claims.drum_opt is None:
                continue
            m = module_g_pipeline_drum(case)
            got = m.result["rod_best_value"]
            exp = case.claims.drum_opt
            if got != exp:
                failures.append(f"{case.header.case_id}: drum got={got} exp={exp}")
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceCoverOptima(unittest.TestCase):
    """Every tier-S case: computed min vertex cover == Phase 1 cover_min."""

    @classmethod
    def setUpClass(cls):
        cls.tier_s = _load_tier_s()
        if cls.tier_s is None:
            raise unittest.SkipTest("Dataset not found")

    def test_cover_min(self):
        from src.decision_modules import module_h_safety_sensors
        failures = []
        for case in self.tier_s:
            if not case.claims or case.claims.cover_min is None:
                continue
            m = module_h_safety_sensors(case)
            got = m.result["sensor_vertex_cover_size"]
            exp = case.claims.cover_min
            if got != exp:
                failures.append(f"{case.header.case_id}: cover got={got} exp={exp}")
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceEditDistance(unittest.TestCase):
    """All 50 cases: computed edit_distance == stored edit_bound."""

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest("Dataset not found")
        from src.data_loader import load_cases
        cls.cases = load_cases(DATASET)

    def test_all_edit_distances(self):
        from src.decision_modules import module_e_radio
        failures = []
        for case in self.cases:
            m = module_e_radio(case)
            if not m.result["edit_match"]:
                failures.append(
                    f"{case.header.case_id}: "
                    f"computed={m.result['edit_distance']} "
                    f"stored={case.header.edit_bound}"
                )
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceSafetyPlanted(unittest.TestCase):
    """All 50 cases: planted 3-SAT assignment satisfies all rules."""

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest("Dataset not found")
        from src.data_loader import load_cases
        cls.cases = load_cases(DATASET)

    def test_all_safety(self):
        from src.decision_modules import module_h_safety_sensors
        failures = []
        for case in self.cases:
            m = module_h_safety_sensors(case)
            if not m.result["safety_satisfied"]:
                failures.append(f"{case.header.case_id}: safety not satisfied")
        self.assertEqual(failures, [], "\n".join(failures))


class TestReferenceRationSum(unittest.TestCase):
    """All 50 cases: planted ration items sum to rations_target."""

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest("Dataset not found")
        from src.data_loader import load_cases
        cls.cases = load_cases(DATASET)

    def test_all_ration_sums(self):
        failures = []
        for case in self.cases:
            planted_sum = sum(r.value for r in case.rations if r.planted == 1)
            if planted_sum != case.header.rations_target:
                failures.append(
                    f"{case.header.case_id}: sum={planted_sum} target={case.header.rations_target}"
                )
        self.assertEqual(failures, [], "\n".join(failures))


if __name__ == "__main__":
    unittest.main()
