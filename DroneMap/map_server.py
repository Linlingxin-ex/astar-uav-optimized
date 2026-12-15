"""
HTTP 服务模块

只负责 HTTP 收发、参数校验和文件保存；航迹规划核心逻辑在 route_planner.py。
"""

import http.server
import json
import time
import traceback
from pathlib import Path

from route_planner import plan_route, PlanningError

MAX_BODY_BYTES = 2 * 1024 * 1024  # 2 MB，避免异常大的请求体


class CustomHTTPHandler(http.server.SimpleHTTPRequestHandler):
    """自定义 HTTP 处理器：坐标/障碍物保存、路径规划。"""

    def do_GET(self):
        if self.path == '/favicon.ico':
            self.send_response(200)
            self.send_header('Content-type', 'image/x-icon')
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        return http.server.SimpleHTTPRequestHandler.do_GET(self)

    def do_POST(self):
        if self.path == '/save_all':
            self._handle_save_all()
        elif self.path == '/save_coords':
            self._handle_save_coords()
        elif self.path == '/save_obstacles':
            self._handle_save_obstacles()
        elif self.path == '/plan_path':
            self._handle_plan_path()
        else:
            self._send_json_response(404, {'success': False, 'error': '接口不存在'})

    # ------------------------------------------------------------------
    # 请求体与响应
    # ------------------------------------------------------------------
    def _read_json_body(self):
        try:
            content_length = int(self.headers.get('Content-Length', '0'))
        except (TypeError, ValueError):
            raise ValueError('Content-Length 不正确')
        if content_length <= 0:
            raise ValueError('请求体为空')
        if content_length > MAX_BODY_BYTES:
            raise ValueError('请求体过大')
        raw = self.rfile.read(content_length)
        try:
            return json.loads(raw.decode('utf-8'))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ValueError('请求体不是合法的 JSON')

    def _send_json_response(self, status_code, data):
        body = json.dumps(data, ensure_ascii=False).encode('utf-8')
        self.send_response(status_code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # ------------------------------------------------------------------
    # 文件保存
    # ------------------------------------------------------------------
    @staticmethod
    def _save_json_to_desktop(prefix, payload):
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        desktop = Path.home() / "Desktop"
        desktop.mkdir(parents=True, exist_ok=True)
        filepath = desktop / f"{prefix}_{timestamp}.json"
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        return str(filepath)

    def _read_body_or_error(self):
        try:
            return self._read_json_body()
        except ValueError as e:
            self._send_json_response(400, {'success': False, 'error': str(e)})
            return None

    def _handle_save_all(self):
        data = self._read_body_or_error()
        if data is None:
            return
        try:
            save_data = {
                'timestamp': data.get('timestamp'),
                'coords_count': data.get('coords_count'),
                'obstacles_count': data.get('obstacles_count'),
                'coords': data.get('coords', []),
                'obstacles': data.get('obstacles', []),
            }
            filepath = self._save_json_to_desktop('map_all_data', save_data)
            print(f"全部数据已保存到: {filepath}")
            self._send_json_response(200, {'success': True, 'filepath': filepath})
        except Exception as e:
            self._send_json_response(500, {'success': False, 'error': str(e)})

    def _handle_save_coords(self):
        data = self._read_body_or_error()
        if data is None:
            return
        try:
            filepath = self._save_json_to_desktop('coordinates', data)
            print(f"坐标数据已保存到: {filepath}")
            self._send_json_response(200, {'success': True, 'filepath': filepath})
        except Exception as e:
            self._send_json_response(500, {'success': False, 'error': str(e)})

    def _handle_save_obstacles(self):
        data = self._read_body_or_error()
        if data is None:
            return
        try:
            save_data = {
                'timestamp': data.get('timestamp'),
                'count': data.get('count'),
                'obstacles': data.get('obstacles', []),
            }
            filepath = self._save_json_to_desktop('polygon_obstacles', save_data)
            print(f"多边形障碍物数据已保存到: {filepath}")
            self._send_json_response(200, {'success': True, 'filepath': filepath})
        except Exception as e:
            self._send_json_response(500, {'success': False, 'error': str(e)})

    # ------------------------------------------------------------------
    # 路径规划
    # ------------------------------------------------------------------
    def _handle_plan_path(self):
        data = self._read_body_or_error()
        if data is None:
            return
        if not isinstance(data, dict) or 'start' not in data or 'end' not in data:
            self._send_json_response(400, {'success': False, 'error': '缺少起点或终点'})
            return

        try:
            result = plan_route(
                start=data['start'],
                end=data['end'],
                obstacles=data.get('obstacles', []),
                allow_diag=data.get('allow_diag', True),
                smooth_iter=data.get('smooth_iter', 2),
                speed=data.get('speed', 60),
            )
            print(
                f"路径规划成功: {result['nodes']} 个A*节点, "
                f"{result['length']:.3f} km, "
                f"网格 {result['grid']['rows']}x{result['grid']['cols']}, "
                f"耗时 {result['planning_time']} ms"
            )
            self._send_json_response(200, result)
        except PlanningError as e:
            self._send_json_response(200, {'success': False, 'error': str(e)})
        except (KeyError, TypeError, ValueError) as e:
            self._send_json_response(400, {'success': False, 'error': str(e)})
        except Exception as e:
            traceback.print_exc()
            self._send_json_response(500, {'success': False, 'error': str(e)})

    def log_message(self, format, *args):
        """禁用默认访问日志，避免刷屏。"""
        pass
