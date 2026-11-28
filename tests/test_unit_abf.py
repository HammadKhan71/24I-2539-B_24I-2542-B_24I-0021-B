import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import unittest
from src.decision_modules import (
    module_a_cargo,
    module_b_routes,
    module_f_network,
)
from src.data_loader import (
    CaseData, CaseHeader, Crate, Location, Road, Wave,
)
from src.validation_layer import validate_case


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
        case = self._make_case_with_crates([(2, 6), (2, 10), (3, 12)], capacity=5)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 22)

    def test_all_fit(self):
        case = self._make_case_with_crates([(1, 10), (1, 20)], capacity=10)
        m = module_a_cargo(case)
        self.assertEqual(m.result["best_value"], 30)


class TestModuleB(unittest.TestCase):

    def test_simple_dijkstra_and_bfs(self):
        case = _make_case(target_0=1, target_1=2, target_2=3)
        case.locations = [
            Location(loc_id=0, type="D", penalty=0),
            Location(loc_id=1, type="J", penalty=2),
            Location(loc_id=2, type="J", penalty=0),
            Location(loc_id=3, type="J", penalty=0),
        ]
        case.roads = [
            Road(road_no=0, u=0, v=1, minutes=5, cable=1),
            Road(road_no=1, u=0, v=2, minutes=10, cable=2),
        ]
        m = module_b_routes(case)
        self.assertEqual(m.result["routes"][1]["cost"], 7)
        self.assertEqual(m.result["routes"][1]["hops"], 1)
        self.assertEqual(m.result["routes"][2]["cost"], 10)
        self.assertEqual(m.result["routes"][2]["hops"], 1)
        self.assertEqual(m.result["routes"][3]["status"], "UNREACHABLE")

    def test_wave_closure_unreachable(self):
        case = _make_case(target_0=1, target_1=2, target_2=3)
        case.locations = [
            Location(loc_id=0, type="D", penalty=0),
            Location(loc_id=1, type="J", penalty=0),
            Location(loc_id=2, type="J", penalty=0),
            Location(loc_id=3, type="J", penalty=0),
        ]
        case.roads = [
            Road(road_no=0, u=0, v=1, minutes=5, cable=1),
        ]
        case.waves = [
            Wave(wave_no=1, road_no=0)
        ]
        m = module_b_routes(case)
        self.assertEqual(m.result["routes"][1]["status"], "UNREACHABLE")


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
        case = self._make_case_with_roads(3, [
            (0,1,5,1),(1,2,5,2),(0,2,5,3)
        ])
        m = module_f_network(case)
        self.assertEqual(m.result["mst_cable_cost"], 3)
        self.assertTrue(m.result["is_connected"])

    def test_linear_chain(self):
        case = self._make_case_with_roads(4, [
            (0,1,5,10),(1,2,5,20),(2,3,5,30)
        ])
        m = module_f_network(case)
        self.assertEqual(m.result["mst_cable_cost"], 60)


if __name__ == "__main__":
    unittest.main()
