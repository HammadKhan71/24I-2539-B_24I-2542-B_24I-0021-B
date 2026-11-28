import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import unittest
from src.decision_modules import (
    module_g_pipeline_drum,
    module_h_safety_sensors,
    _branch_and_bound_vc,
    _approx_vc,
    _subset_sum_dp,
)
from src.data_loader import (
    CaseData, CaseHeader, SafetyRule, SafetyAssignment, RationItem,
)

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


if __name__ == "__main__":
    unittest.main()
