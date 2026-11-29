"""
test_integration.py — Integration tests for LIFELINE Phase 2.

Tests the full pipeline: load → validate → run modules → check results.
Requires cases.xlsx to be present (Phase 1 output).

Run with: python -m pytest tests/test_integration.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import unittest

DATASET = os.path.join(os.path.dirname(__file__), "..", "cases.xlsx")
# If cases.xlsx is not in this folder, check parent Phase 1 folder
if not os.path.exists(DATASET):
    DATASET = os.path.join(os.path.dirname(__file__),
                           "..", "..",
                           "24I-2539-B_24I-2542-B_24I-0021-B-main",
                           "cases.xlsx")


class TestDataLoader(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest(f"Dataset not found: {DATASET}")
        from src.data_loader import load_cases
        cls.cases = load_cases(DATASET)

    def test_case_count(self):
        self.assertEqual(len(self.cases), 50)

    def test_tier_distribution(self):
        tiers = [c.header.tier for c in self.cases]
        self.assertEqual(tiers.count("S"), 20)
        self.assertEqual(tiers.count("M"), 20)
        self.assertEqual(tiers.count("L"), 6)
        self.assertEqual(tiers.count("X"), 4)

    def test_scenarios_1_to_6(self):
        for case in self.cases:
            self.assertIn(case.header.scenario, range(1, 7))

    def test_crates_non_empty(self):
        for case in self.cases:
            self.assertGreater(len(case.crates), 0,
                               f"{case.header.case_id}: no crates")

    def test_locations_non_empty(self):
        for case in self.cases:
            self.assertGreater(len(case.locations), 0,
                               f"{case.header.case_id}: no locations")

    def test_hq_exists(self):
        for case in self.cases:
            hq = [l for l in case.locations if l.type == "D"]
            self.assertEqual(len(hq), 1,
                             f"{case.header.case_id}: must have exactly 1 HQ")

    def test_capacity_positive(self):
        for case in self.cases:
            self.assertGreater(case.header.capacity, 0)

    def test_tier_s_has_claims(self):
        for case in self.cases:
            if case.header.tier == "S":
                self.assertIsNotNone(case.claims,
                                     f"{case.header.case_id}: tier S needs claims")

    def test_radio_log_non_empty(self):
        for case in self.cases:
            self.assertTrue(len(case.radio_text) > 0,
                            f"{case.header.case_id}: empty radio log")

    def test_six_radio_patterns(self):
        for case in self.cases:
            self.assertEqual(len(case.radio_patterns), 6,
                             f"{case.header.case_id}: need 6 patterns")

    def test_rations_target_matches_planted(self):
        for case in self.cases:
            planted_sum = sum(r.value for r in case.rations if r.planted == 1)
            self.assertEqual(planted_sum, case.header.rations_target,
                             f"{case.header.case_id}: planted sum mismatch")

    def test_safety_rules_satisfied(self):
        for case in self.cases:
            assign = {sa.switch: sa.value for sa in case.safety_planted}
            for rule in case.safety_rules:
                sat = any(
                    (lit > 0 and assign.get(abs(lit), 0) == 1) or
                    (lit < 0 and assign.get(abs(lit), 0) == 0)
                    for lit in (rule.lit_1, rule.lit_2, rule.lit_3)
                )
                self.assertTrue(sat,
                    f"{case.header.case_id}: rule {rule.rule_no} not satisfied")

    def test_sensor_cover_valid(self):
        for case in self.cases:
            cover = set(case.sensor_cover)
            for (u, v) in case.sensor_edges:
                self.assertTrue(u in cover or v in cover,
                    f"{case.header.case_id}: edge ({u},{v}) not covered")


class TestValidationLayer(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest(f"Dataset not found: {DATASET}")
        from src.data_loader import load_cases
        from src.validation_layer import validate_all
        cases = load_cases(DATASET)
        cls.results = validate_all(cases, verbose=False)

    def test_all_pass(self):
        for r in self.results:
            self.assertTrue(r.passed,
                            f"{r.case_id} failed: {r.errors}")

    def test_no_critical_errors(self):
        for r in self.results:
            # Only check for critical structural errors
            critical = [e for e in r.errors if "not satisfied" in e or "not covered" in e]
            self.assertEqual(critical, [],
                             f"{r.case_id} has critical errors: {critical}")


class TestDecisionModulesIntegration(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        if not os.path.exists(DATASET):
            raise unittest.SkipTest(f"Dataset not found: {DATASET}")
        from src.data_loader import load_cases
        cls.cases = load_cases(DATASET)
        cls.tier_s = [c for c in cls.cases if c.header.tier == "S"]

    def test_cargo_matches_claims_tier_s(self):
        """Module A must match Phase 1 claims for all tier-S cases."""
        from src.decision_modules import module_a_cargo
        for case in self.tier_s:
            m = module_a_cargo(case)
            if case.claims and case.claims.cargo_opt is not None:
                self.assertEqual(
                    m.result["best_value"], case.claims.cargo_opt,
                    f"{case.header.case_id}: cargo {m.result['best_value']} != {case.claims.cargo_opt}"
                )

    def test_scheduling_matches_claims_tier_s(self):
        """Module C (count and value) must match Phase 1 claims for tier-S."""
        from src.decision_modules import module_c_scheduling
        for case in self.tier_s:
            m = module_c_scheduling(case)
            if case.claims:
                if case.claims.window_count_opt is not None:
                    self.assertEqual(
                        m.result["max_count"], case.claims.window_count_opt,
                        f"{case.header.case_id}: count {m.result['max_count']} != {case.claims.window_count_opt}"
                    )
                if case.claims.window_value_opt is not None:
                    self.assertEqual(
                        m.result["max_value"], case.claims.window_value_opt,
                        f"{case.header.case_id}: value {m.result['max_value']} != {case.claims.window_value_opt}"
                    )

    def test_rod_cut_matches_claims_tier_s(self):
        """Module G (rod cutting) must match Phase 1 claims for tier-S."""
        from src.decision_modules import module_g_pipeline_drum
        for case in self.tier_s:
            m = module_g_pipeline_drum(case)
            if case.claims and case.claims.drum_opt is not None:
                self.assertEqual(
                    m.result["rod_best_value"], case.claims.drum_opt,
                    f"{case.header.case_id}: drum {m.result['rod_best_value']} != {case.claims.drum_opt}"
                )

    def test_vertex_cover_matches_claims_tier_s(self):
        """Module H (VC) must match Phase 1 claims for tier-S."""
        from src.decision_modules import module_h_safety_sensors
        for case in self.tier_s:
            m = module_h_safety_sensors(case)
            if case.claims and case.claims.cover_min is not None:
                self.assertEqual(
                    m.result["sensor_vertex_cover_size"], case.claims.cover_min,
                    f"{case.header.case_id}: cover {m.result['sensor_vertex_cover_size']} != {case.claims.cover_min}"
                )

    def test_edit_distance_matches_stored(self):
        """Module E edit distance must match stored edit_bound for all cases."""
        from src.decision_modules import module_e_radio
        for case in self.cases:
            m = module_e_radio(case)
            self.assertTrue(
                m.result["edit_match"],
                f"{case.header.case_id}: edit {m.result['edit_distance']} != {case.header.edit_bound}"
            )

    def test_safety_always_satisfied(self):
        """Module H must report safety satisfied for all cases (planted assignment)."""
        from src.decision_modules import module_h_safety_sensors
        for case in self.cases:
            m = module_h_safety_sensors(case)
            self.assertTrue(
                m.result["safety_satisfied"],
                f"{case.header.case_id}: safety rules not satisfied"
            )

    def test_subset_sum_always_feasible(self):
        """Rations planted subset sum must always be feasible (target == planted sum)."""
        from src.decision_modules import module_h_safety_sensors
        for case in self.cases:
            m = module_h_safety_sensors(case)
            self.assertTrue(
                m.result["planted_matches_target"],
                f"{case.header.case_id}: planted sum mismatch"
            )

    def test_mst_connected_all_cases(self):
        """Module F MST must report connected for all correctly-generated cases."""
        from src.decision_modules import module_f_network
        for case in self.cases:
            m = module_f_network(case)
            self.assertTrue(
                m.result["is_connected"],
                f"{case.header.case_id}: network not connected"
            )

    def test_all_modules_return_timing(self):
        """Every module must return positive time and memory measurements."""
        from src.decision_modules import (module_a_cargo, module_b_routes,
            module_c_scheduling, module_d_dispatch, module_e_radio,
            module_f_network, module_g_pipeline_drum, module_h_safety_sensors)
        funcs = [module_a_cargo, module_b_routes, module_c_scheduling,
                 module_d_dispatch, module_e_radio, module_f_network,
                 module_g_pipeline_drum, module_h_safety_sensors]
        # Test on first case only for speed
        case = self.cases[0]
        for fn in funcs:
            m = fn(case)
            self.assertGreaterEqual(m.time_ms, 0, f"{fn.__name__} bad time")
            self.assertGreaterEqual(m.memory_kb, 0, f"{fn.__name__} bad memory")


if __name__ == "__main__":
    unittest.main()
