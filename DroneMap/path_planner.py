"""
路径规划核心算法模块

本模块只处理平面坐标（单位：米），不直接关心经纬度。
经纬度与局部米制坐标的转换由 route_planner.py 负责。

包含：
- 八方向 A* 搜索（对角代价 sqrt(2)，欧氏启发式，防对角穿角）
- 多边形障碍物栅格化（带安全缓冲区）
- 共线简化与 Chaikin 平滑
- 最终航迹的碰撞/缓冲区校验
"""

import math
import heapq

from utils import point_in_polygon


def is_collinear_xqr(p1, p2, p3):
    """判断三点是否共线（网格路径中坐标均为精确值）。"""
    return (p2[0] - p1[0]) * (p3[1] - p1[1]) == (p3[0] - p1[0]) * (p2[1] - p1[1])


def simplify_path_xqr(grid_path):
    """简化路径，去掉直线中多余的点，只保留拐弯点。"""
    if len(grid_path) <= 2:
        return grid_path[:]
    out = [grid_path[0]]
    for i in range(1, len(grid_path) - 1):
        p1 = out[-1]
        p2 = grid_path[i]
        p3 = grid_path[i + 1]
        if is_collinear_xqr(p1, p2, p3):
            continue
        out.append(p2)
    out.append(grid_path[-1])
    return out


def chaikin_xqr(points, iterations=2):
    """Chaikin 折线平滑（角切法）。"""
    if len(points) < 3 or iterations <= 0:
        return points[:]
    pts = points[:]
    for _ in range(iterations):
        new_pts = [pts[0]]
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            qx = 0.75 * p[0] + 0.25 * q[0]
            qy = 0.75 * p[1] + 0.25 * q[1]
            rx = 0.25 * p[0] + 0.75 * q[0]
            ry = 0.25 * p[1] + 0.75 * q[1]
            new_pts.append((qx, qy))
            new_pts.append((rx, ry))
        new_pts.append(pts[-1])
        pts = new_pts
    return pts


def point_to_segment_distance(px, py, x1, y1, x2, y2):
    """计算点到线段的距离。"""
    dx = x2 - x1
    dy = y2 - y1

    if dx == 0 and dy == 0:
        return math.hypot(px - x1, py - y1)

    t = ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)
    t = max(0.0, min(1.0, t))

    proj_x = x1 + t * dx
    proj_y = y1 + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def _cross(a, b, c):
    """向量 AB 与 AC 的叉积。"""
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(a, b, c, d):
    """判断两条线段是否相交（包含端点接触）。"""
    eps = 1e-9
    o1 = _cross(a, b, c)
    o2 = _cross(a, b, d)
    o3 = _cross(c, d, a)
    o4 = _cross(c, d, b)

    if ((o1 > eps and o2 < -eps) or (o1 < -eps and o2 > eps)) and \
       ((o3 > eps and o4 < -eps) or (o3 < -eps and o4 > eps)):
        return True

    def on_segment(p, q, r):
        return (min(p[0], r[0]) - eps <= q[0] <= max(p[0], r[0]) + eps and
                min(p[1], r[1]) - eps <= q[1] <= max(p[1], r[1]) + eps)

    if abs(o1) <= eps and on_segment(a, c, b):
        return True
    if abs(o2) <= eps and on_segment(a, d, b):
        return True
    if abs(o3) <= eps and on_segment(c, a, d):
        return True
    if abs(o4) <= eps and on_segment(c, b, d):
        return True
    return False


def segment_to_segment_distance(a, b, c, d):
    """计算两条线段之间的最短距离。"""
    if segments_intersect(a, b, c, d):
        return 0.0
    return min(
        point_to_segment_distance(a[0], a[1], c[0], c[1], d[0], d[1]),
        point_to_segment_distance(b[0], b[1], c[0], c[1], d[0], d[1]),
        point_to_segment_distance(c[0], c[1], a[0], a[1], b[0], b[1]),
        point_to_segment_distance(d[0], d[1], a[0], a[1], b[0], b[1]),
    )


def point_to_polygon_distance(point, polygon):
    """点到多边形的最短距离；点在多边形内部时返回 0。"""
    if len(polygon) < 3:
        return math.inf
    if point_in_polygon(point, polygon):
        return 0.0
    n = len(polygon)
    best = math.inf
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        best = min(best, point_to_segment_distance(point[0], point[1], x1, y1, x2, y2))
    return best


def is_point_near_polygon(point, polygon, safe_distance):
    """判断点是否位于多边形内，或距离多边形边界不超过安全距离。"""
    if point_in_polygon(point, polygon):
        return True
    return point_to_polygon_distance(point, polygon) <= safe_distance


def segment_near_polygon(a, b, polygon, safe_distance):
    """判断线段是否穿入多边形，或进入安全缓冲区。

    采用“线段-边相交 + 线段-边最短距离”的精确几何判断，
    不是只对线段采样几个点。
    """
    if point_in_polygon(a, polygon) or point_in_polygon(b, polygon):
        return True
    n = len(polygon)
    for i in range(n):
        c = polygon[i]
        d = polygon[(i + 1) % n]
        if segment_to_segment_distance(a, b, c, d) <= safe_distance:
            return True
    return False


def path_is_valid(points, polygons, safe_distance):
    """检查一条折线路径的所有线段是否都避开障碍物及缓冲区。"""
    if len(points) < 2:
        return True
    for i in range(len(points) - 1):
        a = points[i]
        b = points[i + 1]
        for polygon in polygons:
            if len(polygon) < 3:
                continue
            if segment_near_polygon(a, b, polygon, safe_distance):
                return False
    return True


def mark_polygon_obstacle(polygon, grid, min_x, min_y, cell_size, safe_distance, rows, cols):
    """把多边形及其安全缓冲区保守地标记到栅格中，返回新标记的格子数。

    做法：对每个格子中心计算到多边形的最短距离。若
        center_distance <= safe_distance + 半对角线长度
    就把该格子标记为障碍。

    这样可以保证：任何未被标记的格子，其内部所有点到多边形的距离
    都严格大于 safe_distance。路径只经过未标记格子的中心，
    因此网格路径本身满足安全距离约束（平滑后的路径仍需单独校验）。
    """
    half_diagonal = cell_size * math.sqrt(2.0) / 2.0
    threshold = safe_distance + half_diagonal

    pmin_x = min(p[0] for p in polygon)
    pmax_x = max(p[0] for p in polygon)
    pmin_y = min(p[1] for p in polygon)
    pmax_y = max(p[1] for p in polygon)

    # 格子中心坐标：min_x + (col + 0.5) * cell_size
    c0 = math.floor((pmin_x - threshold - min_x) / cell_size - 0.5)
    c1 = math.ceil((pmax_x + threshold - min_x) / cell_size - 0.5)
    r0 = math.floor((pmin_y - threshold - min_y) / cell_size - 0.5)
    r1 = math.ceil((pmax_y + threshold - min_y) / cell_size - 0.5)

    c0 = max(0, int(c0))
    c1 = min(cols - 1, int(c1))
    r0 = max(0, int(r0))
    r1 = min(rows - 1, int(r1))

    marked_count = 0
    for r in range(r0, r1 + 1):
        cy = min_y + (r + 0.5) * cell_size
        for c in range(c0, c1 + 1):
            cx = min_x + (c + 0.5) * cell_size
            if point_to_polygon_distance((cx, cy), polygon) <= threshold:
                if grid[r][c] == 0:
                    marked_count += 1
                grid[r][c] = 1

    return marked_count


def astar_xqr(grid, start, goal, allow_diag=True, stats=None):
    """八方向 A* 路径规划。

    stats 可选传入一个 dict，用于返回搜索统计（expanded / generated / open_peak）。
    堆中保存 (f, g, node)，弹出时跳过已经过期的旧记录。
    """
    w = len(grid[0])
    h = len(grid)
    sx, sy = start
    gx, gy = goal

    def in_bounds(x, y):
        return 0 <= x < w and 0 <= y < h

    def passable(x, y):
        return grid[y][x] == 0

    if not in_bounds(sx, sy) or not in_bounds(gx, gy):
        return None
    if not passable(sx, sy) or not passable(gx, gy):
        return None

    # 用整数代价，避免浮点比较时同一 f 层出现 1e-13 级抖动，
    # 从而把大量等价代价节点逐个展开。
    scale = 1000
    diag_cost = 1414

    if allow_diag:
        neighbors = [(-1, 0), (1, 0), (0, -1), (0, 1),
                     (-1, -1), (-1, 1), (1, -1), (1, 1)]

        def heuristic(a, b):
            # 八方向网格上的 octile 距离（与 1000/1414 的步进代价一致）。
            dx = abs(a[0] - b[0])
            dy = abs(a[1] - b[1])
            return max(dx, dy) * scale + min(dx, dy) * (diag_cost - scale)
    else:
        neighbors = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        def heuristic(a, b):
            return (abs(a[0] - b[0]) + abs(a[1] - b[1])) * scale

    def step_cost(dx, dy):
        return diag_cost if dx != 0 and dy != 0 else scale

    # 第二项使用 -g：f 相同时优先扩展更接近终点的节点，减少同代价节点的扩散。
    frontier = [(heuristic(start, goal), 0.0, start)]
    came_from = {start: None}
    cost_so_far = {start: 0.0}

    expanded = 0
    generated = 1
    open_peak = 1

    while frontier:
        _, neg_g, current = heapq.heappop(frontier)
        popped_g = -neg_g

        # 同一个节点可能因为更优路径被重新压栈，旧记录直接跳过。
        if popped_g > cost_so_far.get(current, math.inf) + 1e-9:
            continue

        if current == goal:
            break

        expanded += 1
        cx, cy = current
        for dx, dy in neighbors:
            nx, ny = cx + dx, cy + dy
            if not in_bounds(nx, ny):
                continue
            if not passable(nx, ny):
                continue

            # 对角移动不允许“擦着”两个被阻塞的正交格子的角穿过。
            if allow_diag and dx != 0 and dy != 0:
                if not passable(cx + dx, cy) or not passable(cx, cy + dy):
                    continue

            new_cost = cost_so_far[current] + step_cost(dx, dy)
            nxt = (nx, ny)
            if new_cost < cost_so_far.get(nxt, math.inf):
                cost_so_far[nxt] = new_cost
                came_from[nxt] = current
                generated += 1
                heapq.heappush(frontier, (new_cost + heuristic(nxt, goal), -new_cost, nxt))
                if len(frontier) > open_peak:
                    open_peak = len(frontier)

    if goal not in came_from:
        if stats is not None:
            stats.update({'expanded': expanded, 'generated': generated, 'open_peak': open_peak})
        return None

    path = []
    cur = goal
    while cur is not None:
        path.append(cur)
        cur = came_from[cur]
    path.reverse()

    if stats is not None:
        stats.update({'expanded': expanded, 'generated': generated, 'open_peak': open_peak})
    return path
