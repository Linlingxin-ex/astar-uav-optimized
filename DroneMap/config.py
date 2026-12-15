"""
配置文件：密钥通过项目根目录的 .env 或环境变量注入，规划参数集中管理。

高德地图 JS API 2.0 需要两项配套信息：
    AMAP_JS_KEY         Web端（JS API）Key
    AMAP_SECURITY_CODE  与该 Key 对应的安全密钥（securityJsCode）

2021-12-02 之后申请的 Key 必须配合安全密钥使用。
环境变量优先级高于 .env；.env 不应提交到版本库。
"""

import os
from pathlib import Path


def _load_dotenv(path=None):
    """用标准库读取 .env（不覆盖已经存在的环境变量）。"""
    if path is None:
        path = Path(__file__).resolve().parent.parent / ".env"
    path = Path(path)
    if not path.is_file():
        return
    try:
        lines = path.read_text(encoding='utf-8-sig').splitlines()
    except OSError:
        return

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('export '):
            line = line[len('export '):].strip()
        if '=' not in line:
            continue
        key, value = line.split('=', 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
            value = value[1:-1]
        if key and key not in os.environ:
            os.environ[key] = value


_load_dotenv()

# Web端（JS API）Key
JS_API_KEY = os.getenv("AMAP_JS_KEY", "").strip()

# JS API 安全密钥（securityJsCode）
AMAP_SECURITY_CODE = os.getenv("AMAP_SECURITY_CODE", "").strip()

# 高德 Web服务 Key：当前版本未调用任何 Web 服务 REST API，保留备用
WEB_SERVICE_KEY = os.getenv("AMAP_WEB_SERVICE_KEY", "").strip()

# 规划分辨率（米）。起终点跨度较大时会按最大网格尺寸自动放粗分辨率。
BASE_CELL_SIZE_M = 1.0

# 障碍物安全缓冲区（米）
SAFE_DISTANCE_M = 1.0

# 单边最大网格数，用于控制内存占用（约 2000×2000 = 400 万格）
MAX_GRID_DIM = 2000

# 规划区域外扩边距：至少 20 米，或场景跨度的 2%
GRID_MARGIN_MIN_M = 20.0
GRID_MARGIN_RATIO = 0.02

# 起终点所在格子不可用时，最多在多少格半径内寻找可安全连接的格子
CONNECTOR_SEARCH_RADIUS_CELLS = 20

DEFAULT_CENTER = [116.397428, 39.90923]
DEFAULT_ZOOM = 12
