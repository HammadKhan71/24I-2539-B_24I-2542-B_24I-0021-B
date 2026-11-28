import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import unittest
from src.decision_modules import module_g_pipeline_drum
from src.data_loader import CaseData, CaseHeader

def _make_case(**kwargs):
    header = CaseHeader(case_id="20-00", group_seed=20, case_no=0, tier="S", scenario=1,
                        capacity=50, target_0=1, target_1=2, target_2=3,
                        edit_bound=2, tour_length=10, sensor_nodes=4, sensor_k=2,
                        safety_vars=3, rations_target=100)
    return CaseData(header=header)

class TestModuleG(unittest.TestCase):
    def test_rod_cut_simple(self):
        case = _make_case()
        case.pipeline_dims = [2, 3, 4]
        case.drum_prices = {1: 1, 2: 5, 3: 8, 4: 9}
        m = module_g_pipeline_drum(case)
        self.assertEqual(m.result["rod_best_value"], 10)

    def test_matrix_chain_basic(self):
        case = _make_case()
        case.pipeline_dims = [10, 30, 5, 60]
        case.drum_prices = {1: 1}
        m = module_g_pipeline_drum(case)
        self.assertEqual(m.result["matrix_chain_cost"], 4500)

if __name__ == "__main__":
    unittest.main()
