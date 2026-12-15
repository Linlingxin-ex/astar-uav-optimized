"""
航迹规划服务层

职责：
1. 输入经纬度数据校验
2. 投影到局部米制平面（避免经纬度单位不一致）
3. 自适应网格分辨率（控制最大网格尺寸）
4. 障碍物保守栅格化（带安全缓冲区）
5. A* 搜索 + 共线简化 + Chaikin 平滑
6. 平滑结果安全校验，不通过则自动回退到网格路径

HTTP 处理函数只负责收发 JSON，核心规划逻辑集中在这里，便于单元测试。
"""

import math
import time

from config import (
    BASE_CELL_SIZE_M,
    SAFE_DISTANCE_M,
    MAX_GRID_DIM,
    GRID_MARGIN_MIN_M,
    GRID_MARGIN_RATIO,
    CONNECTOR_SEARCH_RADIUS_CELLS,
)
from path_planner import (
    astar_xqr,
    chaikin_xqr,
    simplify_path_xqr,
    is_point_near_polygon,
    path_is_valid,
    mark_polygon_obstacle,
)
from utils import (
    haversine_m,
    project_to_local,
    unproject_from_local,
    dist_xqr,
)


class PlanningError(Exception):
    """规划失败时抛出，message 可直接返回给前端。"""


def _to_finite_float(value, label):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise PlanningError(f"{label}格式不正确")
    if not math.isfinite(number):
        raise PlanningError(f"{label}格式不正确")
    return number


def _validate_lnglat(lng, lat, label):
    if not (-180.0 <= lng <= 180.0) or not (-90.0 <= lat <= 90.0):
        raise PlanningError(f"{label}超出经纬度范围")


def _clean_polygon(points):
    """去除连续重复点，并把闭合多边形的末尾重复点去掉。"""
    cleaned = []
    for point in points:
        if not cleaned or dist_xqr(cleaned[-1], point) > 1e-9:
            cleaned.append(point)
    if len(cleaned) > 1 and dist_xqr(cleaned[0], cleaned[-1]) <= 1e-9:
        cleaned.pop()
    return cleaned


def _prepare_obstacles(obstacles):
    """把前端 obstacles 结构转换为经纬度多边形列表。"""
    polygons = []
    for index, obstacle in enumerate(obstacles or []):
        raw_points = obstacle.get('points', []) if isinstance(obstacle, dict) else []
        points = []
        for point in raw_points:
            try:
                lng = _to_finite_float(point['lng'], f'禁飞区{index + 1}经度')
                lat = _to_finite_float(point['lat'], f'禁飞区{index + 1}纬度')
            except (KeyError, TypeError):
                raise PlanningError(f"禁飞区{index + 1}顶点格式不正确")
            _validate_lnglat(lng, lat, f'禁飞区{index + 1}顶点')
            points.append((lng, lat))
        points = _clean_polygon(points)
        if len(points) < 3:
            raise PlanningError(f"禁飞区{index + 1}至少需要3个有效顶点")
        polygons.append(points)
    return polygons


def _find_connectable_cell(point, grid, min_x, min_y, cell_size, polygons, safe_distance):
    """找到与起终点可安全连接的最近可行网格。

    起点/终点本身必须位于安全区外；这里进一步保证“精确点到格子中心”
    的接驳段也不会穿过障碍物或安全缓冲区。
    """
    rows = len(grid)
    cols = len(grid[0])

    def index_of(value, origin, limit):
        index = int(math.floor((value - origin) / cell_size))
        return max(0, min(limit - 1, index))

    target_col = index_of(point[0], min_x, cols)
    target_row = index_of(point[1], min_y, rows)

    radius = CONNECTOR_SEARCH_RADIUS_CELLS
    candidates = []
    for dr in range(-radius, radius + 1):
        r = target_row + dr
        if r < 0 or r >= rows:
            continue
        for dc in range(-radius, radius + 1):
            c = target_col + dc
            if c < 0 or c >= cols:
                continue
            if grid[r][c] != 0:
                continue
            center = (min_x + (c + 0.5) * cell_size, min_y + (r + 0.5) * cell_size)
            candidates.append((dist_xqr(point, center), c, r, center))

    candidates.sort(key=lambda item: item[0])

    for _, c, r, center in candidates:
        if path_is_valid([point, center], polygons, safe_distance):
            return c, r, center
    return None


def plan_route(start, end, obstacles, allow_diag=True, smooth_iter=2, speed=60.0):
    """规划一条从 start 到 end 的二维航迹，返回可直接 JSON 序列化的结果。

    start/end: {"lng": ..., "lat": ...}
    obstacles: [{"points": [{"lng": ..., "lat": ...}, ...]}, ...]

    返回字段与原接口兼容（success、path、raw_path、smoothed_path、nodes、
    length、est_time、speed、planning_time），并增加网格与搜索统计信息。
    """
    t_total_start = time.perf_counter()

    if not isinstance(start, dict) or not isinstance(end, dict):
        raise PlanningError("起点或终点格式不正确")

    start_lng = _to_finite_float(start.get('lng'), '起点经度')
    start_lat = _to_finite_float(start.get('lat'), '起点纬度')
    end_lng = _to_finite_float(end.get('lng'), '终点经度')
    end_lat = _to_finite_float(end.get('lat'), '终点纬度')
    _validate_lnglat(start_lng, start_lat, '起点')
    _validate_lnglat(end_lng, end_lat, '终点')

    try:
        smooth_iter = int(smooth_iter)
    except (TypeError, ValueError):
        smooth_iter = 2
    smooth_iter = max(0, min(5, smooth_iter))
    allow_diag = bool(allow_diag)

    try:
        speed = float(speed)
    except (TypeError, ValueError):
        speed = 60.0
    if not math.isfinite(speed) or speed <= 0:
        speed = 60.0

    obstacle_lnglat = _prepare_obstacles(obstacles)

    # ---------- 局部米制投影 ----------
    all_lng = [start_lng, end_lng]
    all_lat = [start_lat, end_lat]
    for polygon in obstacle_lnglat:
        all_lng.extend(p[0] for p in polygon)
        all_lat.extend(p[1] for p in polygon)

    min_lng, max_lng = min(all_lng), max(all_lng)
    min_lat, max_lat = min(all_lat), max(all_lat)
    origin_lng, origin_lat = min_lng, min_lat
    ref_lat = (min_lat + max_lat) / 2.0

    def to_xy(lng, lat):
        return project_to_local(lng, lat, origin_lng, origin_lat, ref_lat)

    start_xy = to_xy(start_lng, start_lat)
    end_xy = to_xy(end_lng, end_lat)
    obstacles_xy = [
        [to_xy(lng, lat) for (lng, lat) in polygon]
        for polygon in obstacle_lnglat
    ]

    # ---------- 起终点安全检查 ----------
    for index, polygon in enumerate(obstacles_xy):
        if is_point_near_polygon(start_xy, polygon, SAFE_DISTANCE_M):
            raise PlanningError(f"起点位于禁飞区{index + 1}或安全缓冲区内，请重新选择")
        if is_point_near_polygon(end_xy, polygon, SAFE_DISTANCE_M):
            raise PlanningError(f"终点位于禁飞区{index + 1}或安全缓冲区内，请重新选择")

    # ---------- 自适应网格 ----------
    xs = [start_xy[0], end_xy[0]]
    ys = [start_xy[1], end_xy[1]]
    for polygon in obstacles_xy:
        xs.extend(p[0] for p in polygon)
        ys.extend(p[1] for p in polygon)

    raw_min_x, raw_max_x = min(xs), max(xs)
    raw_min_y, raw_max_y = min(ys), max(ys)
    raw_span = max(raw_max_x - raw_min_x, raw_max_y - raw_min_y)
    margin = max(GRID_MARGIN_MIN_M, GRID_MARGIN_RATIO * raw_span)

    min_x = raw_min_x - margin
    max_x = raw_max_x + margin
    min_y = raw_min_y - margin
    max_y = raw_max_y + margin
    span_x = max_x - min_x
    span_y = max_y - min_y

    cell_size = max(BASE_CELL_SIZE_M, max(span_x, span_y) / MAX_GRID_DIM)
    cols = int(math.floor(span_x / cell_size)) + 1
    rows = int(math.floor(span_y / cell_size)) + 1
    cols = max(1, cols)
    rows = max(1, rows)

    # bytearray 比 Python 的 list of lists 省一个数量级内存
    grid = [bytearray(cols) for _ in range(rows)]

    obstacle_cells = 0
    t_grid_start = time.perf_counter()
    for polygon in obstacles_xy:
        obstacle_cells += mark_polygon_obstacle(
            polygon, grid, min_x, min_y, cell_size, SAFE_DISTANCE_M, rows, cols
        )
    t_grid_end = time.perf_counter()

    # ---------- 起终点对应格 ----------
    start_cell = _find_connectable_cell(
        start_xy, grid, min_x, min_y, cell_size, obstacles_xy, SAFE_DISTANCE_M
    )
    end_cell = _find_connectable_cell(
        end_xy, grid, min_x, min_y, cell_size, obstacles_xy, SAFE_DISTANCE_M
    )
    if start_cell is None:
        raise PlanningError("起点附近没有可安全连接的可行区域，请调整位置")
    if end_cell is None:
        raise PlanningError("终点附近没有可安全连接的可行区域，请调整位置")

    start_col, start_row, start_center = start_cell
    end_col, end_row, end_center = end_cell

    # ---------- A* 搜索 ----------
    stats = {}
    t_search_start = time.perf_counter()
    grid_path = astar_xqr(
        grid,
        (start_col, start_row),
        (end_col, end_row),
        allow_diag=allow_diag,
        stats=stats,
    )
    t_search_end = time.perf_counter()

    if not grid_path:
        raise PlanningError("未找到可行路径，请调整障碍物位置或起终点")

    # 网格路径中心点 + 精确起终点
    raw_xy = [start_xy]
    for (c, r) in grid_path:
        center = (min_x + (c + 0.5) * cell_size, min_y + (r + 0.5) * cell_size)
        if dist_xqr(raw_xy[-1], center) > 1e-9:
            raw_xy.append(center)
    if dist_xqr(raw_xy[-1], end_xy) > 1e-9:
        raw_xy.append(end_xy)

    raw_xy = simplify_path_xqr(raw_xy)
    if not path_is_valid(raw_xy, obstacles_xy, SAFE_DISTANCE_M):
        raise PlanningError("网格路径未通过安全校验，请调整障碍物或起终点")

    # ---------- 平滑 + 安全校验（失败自动回退） ----------
    final_xy = raw_xy
    smoothing_used = None
    applied_smooth_iterations = 0
    if smooth_iter > 0 and len(raw_xy) >= 3:
        for iterations in range(smooth_iter, 0, -1):
            candidate = chaikin_xqr(raw_xy, iterations=iterations)
            if path_is_valid(candidate, obstacles_xy, SAFE_DISTANCE_M):
                final_xy = candidate
                smoothing_used = True
                applied_smooth_iterations = iterations
                break
        else:
            smoothing_used = False

    # ---------- 还原经纬度 ----------
    def to_lnglat(point):
        lng, lat = unproject_from_local(
            point[0], point[1], origin_lng, origin_lat, ref_lat
        )
        return {'lng': round(lng, 7), 'lat': round(lat, 7)}

    raw_path = [to_lnglat(point) for point in raw_xy]
    final_path = [to_lnglat(point) for point in final_xy]

    # ---------- 距离与预计时间 ----------
    length_km = 0.0
    for i in range(len(final_path) - 1):
        length_km += haversine_m(
            (final_path[i]['lng'], final_path[i]['lat']),
            (final_path[i + 1]['lng'], final_path[i + 1]['lat']),
        )
    length_km /= 1000.0
    est_time_seconds = round(length_km / speed * 3600.0, 1)

    t_total_end = time.perf_counter()
    return {
        'success': True,
        'path': final_path,
        'raw_path': raw_path,
        'smoothed_path': final_path,
        'nodes': len(grid_path),
        'length': round(length_km, 3),
        'est_time': est_time_seconds,
        'speed': speed,
        'planning_time': round((t_total_end - t_total_start) * 1000.0, 1),
        'search_time': round((t_search_end - t_search_start) * 1000.0, 1),
        'grid_build_time': round((t_grid_end - t_grid_start) * 1000.0, 1),
        'smoothing_used': smoothing_used,
        'smooth_iterations_applied': applied_smooth_iterations,
        'grid': {
            'rows': rows,
            'cols': cols,
            'cell_size_m': round(cell_size, 3),
            'margin_m': round(margin, 2),
            'obstacle_cells': obstacle_cells,
            'expanded_nodes': stats.get('expanded'),
            'generated_nodes': stats.get('generated'),
            'open_peak': stats.get('open_peak'),
        },
    }
