"""
工具函数模块
"""

import socket
import math

EARTH_RADIUS_M = 6371000.0


def find_free_port():
    """查找可用的空闲端口"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('', 0))
        s.listen(1)
        port = s.getsockname()[1]
        return port


def dist_xqr(a, b):
    """计算两点欧式距离（平面坐标）"""
    return math.hypot(a[0] - b[0], a[1] - b[1])


def point_in_polygon(point, polygon):
    """射线法判断点是否在多边形内部"""
    if len(polygon) < 3:
        return False
    x, y = point
    inside = False
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if ((y1 > y) != (y2 > y)) and (x < (x2 - x1) * (y - y1) / (y2 - y1) + x1):
            inside = not inside
    return inside


def haversine_m(a, b):
    """计算两个经纬度点之间的球面距离（米）。

    a、b 均为 (lng, lat) 元组。
    """
    lng1, lat1 = a
    lng2, lat2 = b
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lng2 - lng1)
    h = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2) ** 2
    h = min(1.0, max(0.0, h))
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


def project_to_local(lng, lat, origin_lng, origin_lat, ref_lat):
    """将经纬度投影到局部等距平面坐标系（米）。

    采用以 ref_lat 为基准的 equirectangular 近似，适合城市尺度的规划场景。
    """
    x = math.radians(lng - origin_lng) * math.cos(math.radians(ref_lat)) * EARTH_RADIUS_M
    y = math.radians(lat - origin_lat) * EARTH_RADIUS_M
    return x, y


def unproject_from_local(x, y, origin_lng, origin_lat, ref_lat):
    """把局部平面坐标（米）还原为经纬度。"""
    cos_lat = math.cos(math.radians(ref_lat))
    if abs(cos_lat) < 1e-12:
        cos_lat = 1e-12
    lng = origin_lng + math.degrees(x / (EARTH_RADIUS_M * cos_lat))
    lat = origin_lat + math.degrees(y / EARTH_RADIUS_M)
    return lng, lat
