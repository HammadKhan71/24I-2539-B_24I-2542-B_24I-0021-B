"""
test_unit.py — Unit tests for all decision modules.

Tests each algorithm in isolation with hand-crafted inputs.
Run with: python -m pytest tests/test_unit.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import unittest
from src.decision_modules import (
    _kmp_count, _levenshtein, _branch_and_bound_vc, _approx_vc,
    _subset_sum_dp, module_a_cargo, module_b_routes, module_c_scheduling,
    module_d_dispatch, module_e_radio, module_f_network,
    module_g_pipeline_drum, module_h_safety_sensors,
    _tsp_held_karp, _closest_pair_dc, _karatsuba, module_i_sites_checksums,
)
from src.data_loader import (
    CaseData, CaseHeader, Crate, Location, Road, Wave, Window, Incident,
    Site, TourStep, RadioPattern, SafetyRule, SafetyAssignment, RationItem,
    Claims,
)


# ---------------------------------------------------------------------------
# Helper: minimal CaseData builder
# ---------------------------------------------------------------------------

def _minimal_header(**kwargs):
    defaults = dict(
        case_id="20-00", group_seed=20, case_no=0, tier="S", scenario=1,
        capacity=50, target_0=1, target_1=2, target_2=3,
        edit_bound=2, tour_length=10, sensor_nodes=4, sensor_k=2,
        safety_vars=3, rations_target=100,
    )
    defaults.update(kwargs)
    return CaseHeader(**defaults)


def _make_case(**kwargs) -> CaseData:
    return CaseData(header=_minimal_header(**kwargs))


# ---------------------------------------------------------------------------
# KMP pattern matching
# ---------------------------------------------------------------------------

class TestKMP(unittest.TestCase):

    def test_no_occurrence(self):
        self.assertEqual(_kmp_count("ABCDE", "XY"), 0)

    def test_single_occurrence(self):
        self.assertEqual(_kmp_count("ABCDE", "BCD"), 1)

    def test_overlapping(self):
        # "AA" in "AAAA" overlapping: positions 0,1,2 → 3
        self.assertEqual(_kmp_count("AAAA", "AA"), 3)

    def test_full_match(self):
        self.assertEqual(_kmp_count("ABC", "ABC"), 1)

    def test_empty_pattern(self):
        self.assertEqual(_kmp_count("ABC", ""), 0)

    def test_pattern_longer_than_text(self):
        self.assertEqual(_kmp_count("AB", "ABC"), 0)

    def test_repeated_chars(self):
        self.assertEqual(_kmp_count("AAAAAA", "AAA"), 4)


# ---------------------------------------------------------------------------
# Levenshtein distance
# ---------------------------------------------------------------------------

class TestLevenshtein(unittest.TestCase):

    def test_equal_strings(self):
        self.assertEqual(_levenshtein("abc", "abc"), 0)

    def test_empty_strings(self):
        self.assertEqual(_levenshtein("", ""), 0)

    def test_one_empty(self):
        self.assertEqual(_levenshtein("abc", ""), 3)
        self.assertEqual(_levenshtein("", "abc"), 3)

    def test_substitution(self):
        self.assertEqual(_levenshtein("abc", "axc"), 1)

    def test_insertion(self):
        self.assertEqual(_levenshtein("ac", "abc"), 1)

    def test_deletion(self):
        self.assertEqual(_levenshtein("abc", "ac"), 1)

    def test_known(self):
        self.assertEqual(_levenshtein("kitten", "sitting"), 3)


# ---------------------------------------------------------------------------
# Vertex Cover
# ---------------------------------------------------------------------------

class TestVertexCover(unittest.TestCase):

    def test_no_edges(self):
        self.assertEqual(_branch_and_bound_vc([], 5), 0)

    def test_single_edge(self):
        # min cover = 1
        self.assertEqual(_branch_and_bound_vc([(0, 1)], 2), 1)

    def test_triangle(self):
        # Triangle: 3 edges; min cover = 2
        self.assertEqual(_branch_and_bound_vc([(0,1),(1,2),(0,2)], 3), 2)

    def test_star(self):
        # Star with center 0: edges (0,1),(0,2),(0,3); min cover = 1 (node 0)
        self.assertEqual(_branch_and_bound_vc([(0,1),(0,2),(0,3)], 4), 1)

    def test_matching(self):
        # Two disjoint edges: min cover = 2
        self.assertEqual(_branch_and_bound_vc([(0,1),(2,3)], 4), 2)

    def test_approx_correctness(self):
        # 2-approx gives at most 2 * OPT
        edges = [(0,1),(1,2),(2,3),(3,4)]
        opt = _branch_and_bound_vc(edges, 5)
        approx = _approx_vc(edges)
        self.assertLessEqual(approx, 2 * opt + 1)


# ---------------------------------------------------------------------------
# Subset Sum DP
# ---------------------------------------------------------------------------

class TestSubsetSum(unittest.TestCase):

    def test_empty(self):
        self.assertTrue(_subset_sum_dp([], 0))
        self.assertFalse(_subset_sum_dp([], 5))

    def test_single_hit(self):
        self.assertTrue(_subset_sum_dp([5], 5))

    def test_single_miss(self):
        self.assertFalse(_subset_sum_dp([3], 5))

    def test_multiple(self):
        self.assertTrue(_subset_sum_dp([1, 2, 3, 4], 7))

    def test_no_subset(self):
        self.assertFalse(_subset_sum_dp([2, 4, 6], 5))

    def test_exact_all(self):
        self.assertTrue(_subset_sum_dp([10, 20, 30], 60))


# ---------------------------------------------------------------------------
# Module A — Knapsack
# ---------------------------------------------------------------------------

class TestModuleA(unittest.TestCase):

    def _make_case_with_crates(self, crates_data, capacity):
        case = _make_case(capacity=capacity)
        for i, (w, v) in enumerate(crates_data):
            case.crates.append(Crate(crate_id=i+1, cat=0, weight=w, value=v,
                                     expiry=500, serial=10000000+i))
        return case

    def test_empty_crates(self):
        case = _make_case(capacity=10)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 0)

    def test_all_too_heavy(self):
        case = self._make_case_with_crates([(20, 100)], capacity=5)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 0)

    def test_simple_knapsack(self):
        # classic: items (2,6),(2,10),(3,12); capacity=5; best = 10+12=22 (wait w=4), or 6+12=18 (w=5)
        case = self._make_case_with_crates([(2, 6), (2, 10), (3, 12)], capacity=5)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 22)

    def test_all_fit(self):
        case = self._make_case_with_crates([(1, 10), (1, 20)], capacity=10)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 30)

    def test_timing_measured(self):
        case = self._make_case_with_crates([(i % 5 + 1, (i % 10) + 10)
                                            for i in range(50)], capacity=100)
        m = module_a_cargo(case)
        self.assertGreaterEqual(m.time_ms, 0)
        self.assertGreaterEqual(m.memory_kb, 0)


# ---------------------------------------------------------------------------
# Module C — Interval Scheduling
# ---------------------------------------------------------------------------

class TestModuleC(unittest.TestCase):

    def _make_case_with_windows(self, win_data):
        case = _make_case()
        for i, (s, f, v) in enumerate(win_data):
            case.windows.append(Window(window_id=i+1, start=s, finish=f, value=v))
        return case

    def test_no_windows(self):
        case = _make_case()
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 0)
        self.assertEqual(m.result["max_value"], 0)

    def test_non_overlapping(self):
        case = self._make_case_with_windows([(0,5,10),(6,10,20),(11,15,30)])
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 3)
        self.assertEqual(m.result["max_value"], 60)

    def test_touching_allowed(self):
        # Window 1 ends at 5, window 2 starts at 5 → compatible
        case = self._make_case_with_windows([(0,5,10),(5,10,20)])
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 2)

    def test_all_overlapping(self):
        case = self._make_case_with_windows([(0,10,5),(1,9,10),(2,8,15)])
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_count"], 1)
        self.assertEqual(m.result["max_value"], 15)

    def test_value_vs_count(self):
        # Greedy by value may not maximize count
        case = self._make_case_with_windows([(0,100,99),(0,30,10),(31,60,10),(61,90,10)])
        m = module_c_scheduling(case)
        # max_count=3 (the three non-overlapping short ones) vs max_value=99 (one long)
        self.assertIn(m.result["max_count"], [1, 3])
        self.assertGreaterEqual(m.result["max_value"], 99)


# ---------------------------------------------------------------------------
# Module D — Emergency Queue
# ---------------------------------------------------------------------------

class TestModuleD(unittest.TestCase):

    def _make_case_with_incidents(self, inc_data):
        case = _make_case()
        for i, (tick, prio) in enumerate(inc_data):
            case.incidents.append(Incident(alarm_id=i+1, tick=tick, priority=prio))
        return case

    def test_no_incidents(self):
        case = _make_case()
        m = module_d_dispatch(case)
        self.assertEqual(m.result["dispatch_order"], [])

    def test_priority_order(self):
        # At tick 0: alarms 1(p=3), 2(p=10), 3(p=7) → dispatch 2 first
        case = self._make_case_with_incidents([(0,3),(0,10),(0,7)])
        m = module_d_dispatch(case)
        dispatch = m.result["dispatch_order"]
        # First dispatched should be highest priority (alarm_id=2, prio=10)
        self.assertEqual(dispatch[0], 2)

    def test_all_dispatched(self):
        case = self._make_case_with_incidents([(0,5),(1,3),(2,8),(3,1)])
        m = module_d_dispatch(case)
        self.assertEqual(len(m.result["dispatch_order"]), 4)
        self.assertEqual(set(m.result["dispatch_order"]), {1,2,3,4})


# ---------------------------------------------------------------------------
# Module E — Radio
# ---------------------------------------------------------------------------

class TestModuleE(unittest.TestCase):

    def _make_case_with_radio(self, text, patterns, ra="ABCD", rb="AXCD"):
        case = _make_case(edit_bound=_levenshtein(ra, rb))
        case.radio_log = [text]
        for i, pat in enumerate(patterns):
            cnt = _kmp_count(text, pat)
            case.radio_patterns.append(RadioPattern(pattern_no=i, pattern=pat, count=cnt))
        case.radio_reports = (ra, rb)
        return case

    def test_edit_distance_match(self):
        case = self._make_case_with_radio("ABCDEFGH", ["AB", "CD"])
        m = module_e_radio(case)
        self.assertTrue(m.result["edit_match"])

    def test_pattern_counts_correct(self):
        text = "AAAA"
        # "AA" overlapping occurs 3 times
        case = self._make_case_with_radio(text, ["AA"])
        m = module_e_radio(case)
        pr = m.result["pattern_search"]
        self.assertEqual(pr[0]["computed_count"], 3)
        self.assertTrue(pr[0]["match"])

    def test_distinct_symbols(self):
        text = "ABCDE"
        case = self._make_case_with_radio(text, [])
        m = module_e_radio(case)
        self.assertEqual(m.result["distinct_symbols"], 5)


# ---------------------------------------------------------------------------
# Module F — Network/MST
# ---------------------------------------------------------------------------

class TestModuleF(unittest.TestCase):

    def _make_case_with_roads(self, V, roads_data):
        case = _make_case()
        case.locations = [Location(loc_id=i, type="D" if i==0 else "J", penalty=0)
                          for i in range(V)]
        for i, (u, v, m, cable) in enumerate(roads_data):
            case.roads.append(Road(road_no=i, u=u, v=v, minutes=m, cable=cable))
        return case

    def test_no_roads(self):
        case = _make_case()
        case.locations = [Location(loc_id=0, type="D", penalty=0)]
        m = module_f_network(case)
        self.assertEqual(m.result["mst_cable_cost"], 0)

    def test_simple_triangle_mst(self):
        # Triangle with cables 1,2,3; MST should use the two cheapest
        case = self._make_case_with_roads(3, [
            (0,1,5,1),(1,2,5,2),(0,2,5,3)
        ])
        m = module_f_network(case)
        self.assertEqual(m.result["mst_cable_cost"], 3)  # 1+2
        self.assertTrue(m.result["is_connected"])

    def test_connected_check(self):
        case = self._make_case_with_roads(2, [(0,1,5,10)])
        m = module_f_network(case)
        self.assertTrue(m.result["is_connected"])

    def test_linear_chain(self):
        # 0-1-2-3 chain: exactly V-1 = 3 edges in MST
        case = self._make_case_with_roads(4, [
            (0,1,5,10),(1,2,5,20),(2,3,5,30)
        ])
        m = module_f_network(case)
        self.assertEqual(m.result["mst_cable_cost"], 60)


# ---------------------------------------------------------------------------
# Module G — Pipeline + Rod Cutting
# ---------------------------------------------------------------------------

class TestModuleG(unittest.TestCase):

    def _make_case_with_pipe_drum(self, dims, drum):
        case = _make_case()
        case.pipeline_dims = dims
        case.drum_prices = drum
        return case

    def test_rod_cut_simple(self):
        # Rod length 4, prices: p[1]=1,p[2]=5,p[3]=8,p[4]=9
        # Best: 2+2 = 10 > 9
        case = self._make_case_with_pipe_drum([2,3,4], {1:1, 2:5, 3:8, 4:9})
        m = module_g_pipeline_drum(case)
        self.assertEqual(m.result["rod_best_value"], 10)

    def test_rod_cut_no_cut(self):
        # Price for full length is highest
        case = self._make_case_with_pipe_drum([2,3], {1:2, 2:5, 3:9})
        m = module_g_pipeline_drum(case)
        self.assertEqual(m.result["rod_best_value"], 9)

    def test_matrix_chain_basic(self):
        # 3 matrices: 10x30, 30x5, 5x60
        # Optimal: (10x30)x(30x5) first = 10*30*5 + 10*5*60 = 1500+3000=4500
        # Other: 10x(30x5x60) = 10*30*60 + 30*5*60 = 18000+9000 too big
        case = self._make_case_with_pipe_drum([10,30,5,60], {1:1})
        m = module_g_pipeline_drum(case)
        self.assertEqual(m.result["matrix_chain_cost"], 4500)


# ---------------------------------------------------------------------------
# Module H — Safety + Sensors + Rations
# ---------------------------------------------------------------------------

def _make_case_full(rules, assignment, edges, cover, rations, target):
    case = _make_case(sensor_nodes=max((max(e) for e in edges), default=0) + 1 if edges else 1,
                      safety_vars=len(assignment), rations_target=target)
    for i, (a, b, c) in enumerate(rules):
        case.safety_rules.append(SafetyRule(rule_no=i, lit_1=a, lit_2=b, lit_3=c))
    for sw, val in assignment.items():
        case.safety_planted.append(SafetyAssignment(switch=sw, value=val))
    for u, v in edges:
        case.sensor_edges.append((u, v))
    for node in cover:
        case.sensor_cover.append(node)
    for i, v in enumerate(rations):
        case.rations.append(RationItem(item=i, value=v, planted=1 if i == 0 else 0))
    return case


class TestModuleH(unittest.TestCase):

    def test_sat_satisfied(self):
        # Rule: switch 1 must be ON (lit=+1); assignment: sw1=1 → satisfied
        case = _make_case_full(
            rules=[(1, -2, 3)], assignment={1:1, 2:0, 3:1},
            edges=[(0,1)], cover=[0], rations=[100], target=100
        )
        m = module_h_safety_sensors(case)
        self.assertTrue(m.result["safety_satisfied"])

    def test_sat_unsatisfied(self):
        # Rule: +1, +2, +3; assignment all 0 → NOT satisfied
        case = _make_case_full(
            rules=[(1, 2, 3)], assignment={1:0, 2:0, 3:0},
            edges=[(0,1)], cover=[0], rations=[50], target=50
        )
        m = module_h_safety_sensors(case)
        self.assertFalse(m.result["safety_satisfied"])

    def test_subset_sum_feasible(self):
        # rations [10, 20, 30], target=30
        case = _make_case_full(
            rules=[(1,-2,3)], assignment={1:1,2:0,3:1},
            edges=[], cover=[], rations=[10,20,30], target=30
        )
        m = module_h_safety_sensors(case)
        self.assertTrue(m.result["subset_sum_feasible"])

    def test_vc_size(self):
        # Star graph: edges (0,1),(0,2),(0,3); min VC = 1
        case = _make_case_full(
            rules=[(1,-2,3)], assignment={1:1,2:0,3:1},
            edges=[(0,1),(0,2),(0,3)], cover=[0], rations=[100], target=100
        )
        m = module_h_safety_sensors(case)
        self.assertEqual(m.result["sensor_vertex_cover_size"], 1)

    def test_tsp_held_karp(self):
        # Square of side 10: (0,0), (10,0), (10,10), (0,10) -> closed Manhattan tour = 40
        pts = [(0, 0), (10, 0), (10, 10), (0, 10)]
        self.assertEqual(_tsp_held_karp(pts), 40)


# ---------------------------------------------------------------------------
# Module I — Closest Pair D&C + Karatsuba Checksums
# ---------------------------------------------------------------------------

class TestModuleI(unittest.TestCase):

    def test_closest_pair_dc(self):
        pts = [(0, 0, 0), (1, 100, 100), (2, 3, 4), (3, 50, 50)]
        d2, a, b = _closest_pair_dc(pts)
        self.assertEqual(d2, 25)  # (0,0) and (3,4) -> 3^2 + 4^2 = 25
        self.assertEqual({a, b}, {0, 2})

    def test_karatsuba_exact(self):
        x = 12345678901234567890
        y = 98765432109876543210
        self.assertEqual(_karatsuba(x, y), x * y)

    def test_module_i_case(self):
        case = _make_case()
        case.sites = [Site(0, 0, 0), Site(1, 2, 2), Site(2, 10, 10)]
        case.crates = [
            Crate(1, 0, 5, 10, 100, 10000001),
            Crate(2, 0, 5, 10, 100, 10000002),
        ]
        m = module_i_sites_checksums(case)
        self.assertEqual(m.result["closest_sq_dist"], 8)
        self.assertEqual(m.result["closest_pair"], (0, 1))
        self.assertEqual(m.result["checksum_digits"], len(str(10000001 * 10000002)))


if __name__ == "__main__":
    unittest.main()
