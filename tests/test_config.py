"""配置、.env 读取与前端安全密钥注入测试。"""

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "DroneMap"))

from config import _load_dotenv  # noqa: E402


class DotenvTests(unittest.TestCase):
    def test_load_dotenv_and_environment_precedence(self):
        content = (
            "# comment\n"
            "FOO=bar\n"
            "QUOTED=\"a b\"\n"
            "export BAZ='qux'\n"
            "EXISTING=fromfile\n"
        )
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", suffix=".env", delete=False
        ) as f:
            f.write(content)
            path = f.name
        self.addCleanup(os.unlink, path)

        with mock.patch.dict(os.environ, {"EXISTING": "fromenv"}, clear=False):
            _load_dotenv(path)
            self.assertEqual(os.environ["FOO"], "bar")
            self.assertEqual(os.environ["QUOTED"], "a b")
            self.assertEqual(os.environ["BAZ"], "qux")
            self.assertEqual(os.environ["EXISTING"], "fromenv")


class HtmlSecurityConfigTests(unittest.TestCase):
    def test_security_code_is_injected_before_amap_script(self):
        import html_generator

        old = html_generator.AMAP_SECURITY_CODE
        try:
            html_generator.AMAP_SECURITY_CODE = "sec_test_123"
            html = html_generator.generate_html()
            self.assertIn("window._AMapSecurityConfig", html)
            self.assertIn('securityJsCode: "sec_test_123"', html)
            self.assertLess(
                html.index("window._AMapSecurityConfig"),
                html.index("webapi.amap.com/maps"),
            )
        finally:
            html_generator.AMAP_SECURITY_CODE = old

    def test_no_security_script_when_code_is_empty(self):
        import html_generator

        old = html_generator.AMAP_SECURITY_CODE
        try:
            html_generator.AMAP_SECURITY_CODE = ""
            html = html_generator.generate_html()
            self.assertNotIn("window._AMapSecurityConfig", html)
        finally:
            html_generator.AMAP_SECURITY_CODE = old


if __name__ == "__main__":
    unittest.main()
