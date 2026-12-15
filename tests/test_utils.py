"""坐标投影与距离工具测试。"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DroneMap"))

from utils import (  # noqa: E402
    haversine_m,
    project_to_local,
    unproject_from_local,
)


class ProjectionTests(unittest.TestCase):
    def test_haversine_meridian_degree(self):
        # 纬度 1° 约 111.2km
        distance = haversine_m((116.0, 39.0), (116.0, 40.0))
        self.assertAlmostEqual(distance / 1000.0, 111.195, delta=0.5)

    def test_projection_round_trip(self):
        origin_lng, origin_lat, ref_lat = 116.3, 39.9, 39.95
        lng, lat = 116.4, 39.97
        x, y = project_to_local(lng, lat, origin_lng, origin_lat, ref_lat)
        back_lng, back_lat = unproject_from_local(
            x, y, origin_lng, origin_lat, ref_lat
        )
        self.assertAlmostEqual(back_lng, lng, places=9)
        self.assertAlmostEqual(back_lat, lat, places=9)


if __name__ == "__main__":
    unittest.main()
