import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import unittest
from src.decision_modules import module_c_scheduling, module_d_dispatch, module_e_radio, _kmp_count, _levenshtein
from src.data_loader import CaseData, CaseHeader, Window, Incident

def _make_case(**kwargs):
    header = CaseHeader(case_id="20-00", group_seed=20, case_no=0, tier="S", scenario=1,
                        capacity=50, target_0=1, target_1=2, target_2=3,
                        edit_bound=2, tour_length=10, sensor_nodes=4, sensor_k=2,
                        safety_vars=3, rations_target=100)
    return CaseData(header=header)

class TestModulesCDE(unittest.TestCase):
    def test_interval_scheduling(self):
        case = _make_case()
        case.windows = [
            Window(1, 0, 10, 5),
            Window(2, 5, 15, 10),
            Window(3, 10, 20, 8),
        ]
        m = module_c_scheduling(case)
        self.assertEqual(m.result["max_value"], 13)
        self.assertEqual(m.result["max_count"], 2)

    def test_emergency_dispatch(self):
        case = _make_case()
        case.incidents = [
            Incident(alarm_id=1, tick=0, priority=5),
            Incident(alarm_id=2, tick=0, priority=9),
        ]
        m = module_d_dispatch(case)
        self.assertEqual(len(m.result["dispatch_order"]), 2)
        self.assertEqual(m.result["dispatch_order"][0], 2)

    def test_kmp_and_levenshtein(self):
        self.assertEqual(_kmp_count("ABABDABACDABABCABAB", "ABABCABAB"), 1)
        self.assertEqual(_levenshtein("kitten", "sitting"), 3)

if __name__ == "__main__":
    unittest.main()
