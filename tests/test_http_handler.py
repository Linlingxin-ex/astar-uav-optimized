"""HTTP 接口集成测试（启动本地随机端口，不访问高德网络）。"""

import functools
import http.client
import json
import shutil
import socketserver
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DroneMap"))

from map_server import CustomHTTPHandler  # noqa: E402


class HttpHandlerTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.mkdtemp(prefix="dronemap-test-")
        handler = functools.partial(CustomHTTPHandler, directory=self.tempdir)
        self.server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.server.server_address[1]

        def cleanup():
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=5)
            shutil.rmtree(self.tempdir, ignore_errors=True)

        self.addCleanup(cleanup)

    def _post(self, path, body):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            payload = body if isinstance(body, bytes) else json.dumps(body).encode("utf-8")
            connection.request(
                "POST",
                path,
                body=payload,
                headers={"Content-Type": "application/json"},
            )
            response = connection.getresponse()
            raw = response.read()
            return response.status, json.loads(raw.decode("utf-8"))
        finally:
            connection.close()

    def test_plan_path_endpoint(self):
        status, data = self._post("/plan_path", {
            "start": {"lng": 116.397428, "lat": 39.90923},
            "end": {"lng": 116.401428, "lat": 39.90923},
            "obstacles": [],
            "allow_diag": True,
            "smooth_iter": 2,
            "speed": 60,
        })
        self.assertEqual(status, 200)
        self.assertTrue(data["success"])
        self.assertIn("path", data)
        self.assertIn("raw_path", data)
        self.assertIn("smoothed_path", data)
        self.assertIn("grid", data)
        self.assertEqual(data["speed"], 60)

    def test_invalid_json_returns_400(self):
        status, data = self._post("/plan_path", b"{")
        self.assertEqual(status, 400)
        self.assertFalse(data["success"])

    def test_unknown_route_returns_404(self):
        status, data = self._post("/does-not-exist", {"a": 1})
        self.assertEqual(status, 404)
        self.assertFalse(data["success"])


if __name__ == "__main__":
    unittest.main()
