"""航迹规划服务层测试（不依赖网络、不依赖高德 API）。"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DroneMap"))

from config import SAFE_DISTANCE_M  # noqa: E402
from path_planner import path_is_valid  # noqa: E402
from route_planner import PlanningError, plan_route  # noqa: E402
from utils import haversine_m, project_to_local  # noqa: E402

START = {"lng": 116.397428, "lat": 39.90923}
END = {"lng": 116.401428, "lat": 39.90923}

OBSTACLE_RECT = [{
    "points": [
        {"lng": 116.3990, "lat": 39.9088},
        {"lng": 116.3998, "lat": 39.9088},
        {"lng": 116.3998, "lat": 39.9096},
        {"lng": 116.3990, "lat": 39.9096},
    ]
}]


def path_is_safe_in_lnglat(path, obstacles):
    """独立把结果投影回局部米制坐标，检查起终点返回路径确实避障。"""
    all_lng = [START["lng"], END["lng"]]
    all_lat = [START["lat"], END["lat"]]
    for obstacle in obstacles:
        for point in obstacle["points"]:
            all_lng.append(point["lng"])
            all_lat.append(point["lat"])
    origin_lng, origin_lat = min(all_lng), min(all_lat)
    ref_lat = (min(all_lat) + max(all_lat)) / 2.0

    obstacles_xy = [
        [
            project_to_local(p["lng"], p["lat"], origin_lng, origin_lat, ref_lat)
            for p in obstacle["points"]
        ]
        for obstacle in obstacles
    ]
    path_xy = [
        project_to_local(p["lng"], p["lat"], origin_lng, origin_lat, ref_lat)
        for p in path
    ]
    # 允许 1cm 的经纬度四舍五入误差
    return path_is_valid(path_xy, obstacles_xy, SAFE_DISTANCE_M - 0.02)


class RoutePlannerTests(unittest.TestCase):
    def test_open_space_route(self):
        result = plan_route(START, END, [], allow_diag=True, smooth_iter=2, speed=60)
        self.assertTrue(result["success"])
        self.assertEqual(result["path"][0], {"lng": 116.397428, "lat": 39.90923})
        self.assertEqual(result["path"][-1], {"lng": 116.401428, "lat": 39.90923})
        self.assertEqual(result["raw_path"][0], result["path"][0])
        self.assertEqual(result["raw_path"][-1], result["path"][-1])
        self.assertGreater(result["nodes"], 0)
        self.assertIn("grid", result)
        self.assertLessEqual(result["grid"]["rows"], 2001)
        self.assertLessEqual(result["grid"]["cols"], 2001)
        self.assertIsNotNone(result["smoothing_used"])

    def test_distance_uses_haversine_not_degree_times_111(self):
        result = plan_route(START, END, [], speed=60)
        direct_km = haversine_m(
            (START["lng"], START["lat"]), (END["lng"], END["lat"])
        ) / 1000.0
        # 0.004° 经度在北纬 40° 约 340m；旧算法按 1°=111km 会报 444m。
        self.assertLess(result["length"], direct_km * 1.10)
        self.assertGreater(result["length"], direct_km * 0.95)

    def test_obstacle_detour_and_safety(self):
        result = plan_route(START, END, OBSTACLE_RECT, allow_diag=True, smooth_iter=2)
        self.assertTrue(result["success"])
        self.assertGreater(result["length"], 0.343)
        self.assertTrue(path_is_safe_in_lnglat(result["path"], OBSTACLE_RECT))
        self.assertTrue(path_is_safe_in_lnglat(result["raw_path"], OBSTACLE_RECT))

    def test_start_inside_obstacle_is_rejected(self):
        inside = {"lng": 116.3994, "lat": 39.9092}
        with self.assertRaises(PlanningError):
            plan_route(inside, END, OBSTACLE_RECT)

    def test_invalid_obstacle_is_rejected(self):
        bad = [{"points": [
            {"lng": 116.399, "lat": 39.909},
            {"lng": 116.400, "lat": 39.909},
        ]}]
        with self.assertRaises(PlanningError):
            plan_route(START, END, bad)

    def test_grid_size_is_bounded_for_long_scenarios(self):
        start = {"lng": 116.30, "lat": 39.90}
        end = {"lng": 116.40, "lat": 39.95}
        result = plan_route(start, end, [], allow_diag=True, smooth_iter=0)
        self.assertTrue(result["success"])
        self.assertLessEqual(result["grid"]["rows"], 2001)
        self.assertLessEqual(result["grid"]["cols"], 2001)
        self.assertGreater(result["grid"]["cell_size_m"], 1.0)
        self.assertGreater(result["grid"]["margin_m"], 20.0)

    def test_missing_endpoint_raises(self):
        with self.assertRaises(PlanningError):
            plan_route(None, END, [])


if __name__ == "__main__":
    unittest.main()
