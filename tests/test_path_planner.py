"""路径规划基础算法测试。"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DroneMap"))

from path_planner import (  # noqa: E402
    astar_xqr,
    chaikin_xqr,
    mark_polygon_obstacle,
    path_is_valid,
    point_to_polygon_distance,
    point_to_segment_distance,
    segment_near_polygon,
    segments_intersect,
    simplify_path_xqr,
)
from utils import point_in_polygon  # noqa: E402


class GeometryTests(unittest.TestCase):
    def test_point_in_polygon(self):
        polygon = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertTrue(point_in_polygon((2, 2), polygon))
        self.assertFalse(point_in_polygon((5, 2), polygon))

    def test_point_to_segment_distance(self):
        self.assertAlmostEqual(point_to_segment_distance(0, 2, 0, 0, 4, 0), 2.0)
        self.assertAlmostEqual(point_to_segment_distance(5, 0, 0, 0, 4, 0), 1.0)

    def test_segments_intersect(self):
        self.assertTrue(segments_intersect((0, 0), (4, 4), (0, 4), (4, 0)))
        self.assertFalse(segments_intersect((0, 0), (1, 0), (2, 0), (3, 0)))
        self.assertTrue(segments_intersect((0, 0), (2, 0), (1, 0), (3, 0)))

    def test_point_to_polygon_distance(self):
        polygon = [(0, 0), (4, 0), (4, 4), (0, 4)]
        self.assertEqual(point_to_polygon_distance((2, 2), polygon), 0.0)
        self.assertAlmostEqual(point_to_polygon_distance((6, 2), polygon), 2.0)

    def test_segment_near_polygon(self):
        polygon = [(5, 5), (10, 5), (10, 10), (5, 10)]
        self.assertTrue(segment_near_polygon((0, 7), (12, 7), polygon, 1.0))
        self.assertTrue(segment_near_polygon((4, 7), (4.5, 7), polygon, 1.0))
        self.assertFalse(segment_near_polygon((0, 0), (3, 3), polygon, 1.0))

    def test_path_is_valid(self):
        polygon = [(5, 5), (10, 5), (10, 10), (5, 10)]
        self.assertFalse(path_is_valid([(0, 7), (12, 7)], [polygon], 1.0))
        self.assertTrue(path_is_valid([(0, 0), (3, 3)], [polygon], 1.0))


class RasterizationTests(unittest.TestCase):
    def test_polygon_is_marked_with_safety_buffer(self):
        grid = [bytearray(20) for _ in range(20)]
        polygon = [(5, 5), (10, 5), (10, 10), (5, 10)]
        marked = mark_polygon_obstacle(polygon, grid, 0, 0, 1.0, 1.0, 20, 20)
        self.assertGreater(marked, 0)
        self.assertEqual(grid[7][7], 1)      # 多边形内部
        self.assertEqual(grid[4][4], 1)      # 缓冲区（中心 4.5,4.5，距边界 0.5m）
        self.assertEqual(grid[0][0], 0)      # 远处
        self.assertEqual(grid[12][12], 0)    # 距离边界 2.5m，缓冲区之外


class PathPostprocessTests(unittest.TestCase):
    def test_simplify_collinear_points(self):
        path = [(0, 0), (1, 0), (2, 0), (2, 1), (3, 1)]
        self.assertEqual(
            simplify_path_xqr(path),
            [(0, 0), (2, 0), (2, 1), (3, 1)],
        )

    def test_chaikin_keeps_endpoints(self):
        path = [(0, 0), (2, 0), (2, 2)]
        smoothed = chaikin_xqr(path, iterations=2)
        self.assertEqual(smoothed[0], path[0])
        self.assertEqual(smoothed[-1], path[-1])
        self.assertGreater(len(smoothed), len(path))


class AStarTests(unittest.TestCase):
    @staticmethod
    def _open_grid(rows=6, cols=6):
        return [bytearray(cols) for _ in range(rows)]

    def test_open_grid_diagonal_path(self):
        grid = self._open_grid()
        path = astar_xqr(grid, (0, 0), (5, 5), allow_diag=True)
        self.assertIsNotNone(path)
        self.assertEqual(len(path), 6)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (5, 5))

    def test_astar_stats(self):
        grid = self._open_grid(10, 10)
        stats = {}
        path = astar_xqr(grid, (0, 0), (9, 9), allow_diag=True, stats=stats)
        self.assertIsNotNone(path)
        self.assertGreater(stats["expanded"], 0)
        self.assertGreaterEqual(stats["generated"], stats["expanded"])

    def test_diagonal_corner_cut_is_forbidden(self):
        grid = self._open_grid(3, 3)
        grid[0][1] = 1  # 阻塞 (1,0)
        grid[1][0] = 1  # 阻塞 (0,1)
        self.assertIsNone(astar_xqr(grid, (0, 0), (1, 1), allow_diag=True))

    def test_can_go_around_blocked_corner(self):
        grid = self._open_grid(3, 3)
        grid[0][1] = 1  # 只阻塞 (1,0)
        path = astar_xqr(grid, (0, 0), (1, 1), allow_diag=True)
        self.assertIsNotNone(path)
        self.assertEqual(len(path), 3)

    def test_no_path_when_wall_blocks(self):
        grid = self._open_grid(5, 5)
        for row in range(5):
            grid[row][2] = 1
        self.assertIsNone(astar_xqr(grid, (0, 2), (4, 2)))

    def test_open_grid_expansion_is_bounded(self):
        # 用整数代价 + octile 启发式 + 大g优先，不应在空白大网格中盲目扩散。
        grid = self._open_grid(101, 101)
        stats = {}
        path = astar_xqr(grid, (0, 0), (100, 100), allow_diag=True, stats=stats)
        self.assertIsNotNone(path)
        self.assertLess(stats["expanded"], 1000)


if __name__ == "__main__":
    unittest.main()
