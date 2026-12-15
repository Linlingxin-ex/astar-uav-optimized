"""
HTML页面生成器模块
生成包含高德地图的前端页面
"""

import json

from config import JS_API_KEY, AMAP_SECURITY_CODE


def generate_html():
    """生成包含地图和交互功能的前端HTML页面"""

    security_config_html = ""
    if AMAP_SECURITY_CODE:
        security_config_html = (
            "<script>window._AMapSecurityConfig = {securityJsCode: "
            + json.dumps(AMAP_SECURITY_CODE)
            + "};</script>"
        )

    return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>高德地图 - 坐标采集 | 多边形禁飞区绘制 | 路径规划与仿真</title>
    <style>
        /* ==================== 全局样式 ==================== */
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        body, html {{
            width: 100%;
            height: 100%;
            overflow: hidden;
            font-family: '微软雅黑', 'Segoe UI', 'PingFang SC', Roboto, sans-serif;
        }}

        #map-container {{ width: 100%; height: 100%; position: relative; }}
        #map {{ width: 100%; height: 100%; cursor: crosshair; }}

        /* ==================== 加载动画 ==================== */
        .loading-overlay {{
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: linear-gradient(135deg, #1a1a2e, #16213e);
            z-index: 9999;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            color: white;
            transition: opacity 0.5s ease;
        }}

        .loading-spinner {{
            width: 50px;
            height: 50px;
            border: 3px solid rgba(255,255,255,0.3);
            border-top-color: #1E88E5;
            border-radius: 50%;
            animation: spin 1s linear infinite;
            margin-bottom: 20px;
        }}

        @keyframes spin {{ to {{ transform: rotate(360deg); }} }}

        /* ==================== 错误提示 ==================== */
        .error-overlay {{
            position: fixed;
            top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.95);
            z-index: 10000;
            display: flex;
            flex-direction: column;
            justify-content: center;
            align-items: center;
            color: white;
            text-align: center;
            padding: 20px;
        }}

        .error-overlay h3 {{ color: #EF5350; margin-bottom: 20px; }}
        .retry-btn {{
            margin-top: 20px;
            padding: 10px 24px;
            background: #1E88E5;
            border: none;
            border-radius: 30px;
            color: white;
            cursor: pointer;
        }}

        /* ==================== 侧边栏 ==================== */
        .sidebar {{
            position: absolute;
            left: 0; top: 0;
            height: 100%;
            width: 280px;
            background: linear-gradient(135deg, rgba(30,30,35,0.95), rgba(20,20,25,0.98));
            backdrop-filter: blur(12px);
            color: white;
            z-index: 1000;
            transform: translateX(0);
            transition: transform 0.3s cubic-bezier(0.4,0,0.2,1);
            box-shadow: 2px 0 20px rgba(0,0,0,0.3);
            display: flex;
            flex-direction: column;
            border-right: 1px solid rgba(255,255,255,0.1);
        }}

        .sidebar.collapsed {{ transform: translateX(-260px); }}

        .sidebar-toggle {{
            position: absolute;
            right: -36px;
            top: 20px;
            width: 36px;
            height: 48px;
            background: linear-gradient(135deg, #1E88E5, #1565C0);
            border: none;
            border-radius: 0 12px 12px 0;
            color: white;
            font-size: 20px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 2px 2px 8px rgba(0,0,0,0.2);
            z-index: 1001;
        }}

        .sidebar-toggle:hover {{ background: linear-gradient(135deg, #42A5F5, #1E88E5); }}
        .sidebar.collapsed .sidebar-toggle span {{ transform: rotate(180deg); }}

        .sidebar-header {{
            padding: 24px 20px;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            background: rgba(0,0,0,0.2);
        }}

        .sidebar-header h1 {{
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 8px;
            background: linear-gradient(135deg, #66BB6A, #42A5F5);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }}

        .sidebar-header p {{ font-size: 11px; color: rgba(255,255,255,0.6); }}

        .sidebar-buttons {{
            flex: 1;
            padding: 20px 16px;
            overflow-y: auto;
        }}

        .sidebar-buttons::-webkit-scrollbar {{ width: 4px; }}
        .sidebar-buttons::-webkit-scrollbar-track {{ background: rgba(255,255,255,0.05); border-radius: 4px; }}
        .sidebar-buttons::-webkit-scrollbar-thumb {{ background: rgba(255,255,255,0.2); border-radius: 4px; }}

        /* ==================== 按钮样式 ==================== */
        .btn-group {{ margin-bottom: 24px; }}
        .btn-group-title {{
            font-size: 11px;
            text-transform: uppercase;
            letter-spacing: 1px;
            color: rgba(255,255,255,0.4);
            margin-bottom: 12px;
            padding-left: 8px;
        }}

        .btn {{
            width: 100%;
            padding: 12px 16px;
            margin-bottom: 10px;
            border: none;
            border-radius: 12px;
            font-size: 13px;
            font-weight: 500;
            cursor: pointer;
            transition: all 0.2s ease;
            display: flex;
            align-items: center;
            gap: 10px;
            background: rgba(255,255,255,0.08);
            color: white;
        }}

        .btn:hover {{ transform: translateX(4px); background: rgba(255,255,255,0.15); }}
        .btn:active {{ transform: translateX(2px); }}

        .btn-primary {{ background: linear-gradient(135deg, #1E88E5, #1565C0); }}
        .btn-danger {{ background: linear-gradient(135deg, #E53935, #C62828); }}
        .btn-warning {{ background: linear-gradient(135deg, #FB8C00, #EF6C00); }}
        .btn-success {{ background: linear-gradient(135deg, #43A047, #2E7D32); }}
        .btn-purple {{ background: linear-gradient(135deg, #8E24AA, #6A1B9A); }}
        .btn-info {{ background: linear-gradient(135deg, #00ACC1, #00838F); }}
        .btn.active {{ background: linear-gradient(135deg, #FF5722, #D84315); box-shadow: 0 0 0 2px rgba(255,87,34,0.5); }}

        .btn-icon {{ font-size: 18px; width: 24px; text-align: center; }}

        .mode-switch {{ display: flex; gap: 10px; margin-bottom: 15px; }}
        .mode-btn {{
            flex: 1;
            padding: 10px;
            border: none;
            border-radius: 10px;
            font-size: 12px;
            font-weight: 500;
            cursor: pointer;
            background: rgba(255,255,255,0.1);
            color: white;
        }}
        .mode-btn.active {{ background: linear-gradient(135deg, #1E88E5, #1565C0); }}
        .mode-btn:hover {{ background: rgba(255,255,255,0.2); }}

        /* ==================== 统计面板 ==================== */
        .stats-panel {{
            padding: 16px;
            margin: 16px;
            background: rgba(0,0,0,0.3);
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,0.08);
        }}

        .stat-item {{
            display: flex;
            justify-content: space-between;
            padding: 8px 0;
            font-size: 12px;
            border-bottom: 1px solid rgba(255,255,255,0.05);
        }}
        .stat-item:last-child {{ border-bottom: none; }}
        .stat-label {{ color: rgba(255,255,255,0.6); }}
        .stat-value {{ font-weight: 600; color: #FFD966; }}

        /* ==================== 右侧面板 ==================== */
        .right-panel {{
            position: absolute;
            right: 16px;
            top: 16px;
            z-index: 900;
            display: flex;
            flex-direction: column;
            gap: 12px;
            max-width: 320px;
        }}

        .info-card {{
            background: rgba(0,0,0,0.8);
            backdrop-filter: blur(12px);
            border-radius: 16px;
            padding: 16px;
            border: 1px solid rgba(255,255,255,0.1);
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }}

        .info-card-title {{
            font-size: 12px;
            font-weight: 600;
            color: rgba(255,255,255,0.7);
            margin-bottom: 12px;
            display: flex;
            align-items: center;
            gap: 8px;
        }}

        .coord-display {{
            font-family: 'Consolas', monospace;
            font-size: 11px;
            color: #FFD966;
            word-break: break-all;
        }}

        /* ==================== 列表面板 ==================== */
        .list-panel {{
            background: rgba(0,0,0,0.8);
            backdrop-filter: blur(12px);
            border-radius: 16px;
            border: 1px solid rgba(255,255,255,0.1);
            max-height: 350px;
            overflow-y: auto;
        }}

        .list-header {{
            padding: 12px 16px;
            background: rgba(0,0,0,0.5);
            border-radius: 16px 16px 0 0;
            font-size: 12px;
            font-weight: 600;
            display: flex;
            justify-content: space-between;
            border-bottom: 1px solid rgba(255,255,255,0.1);
            position: sticky;
            top: 0;
            color: rgba(255,255,255,0.9);
        }}

        .list-content {{ padding: 8px; max-height: 300px; overflow-y: auto; }}

        .list-item {{
            padding: 10px 12px;
            margin-bottom: 6px;
            background: rgba(255,255,255,0.08);
            border-radius: 10px;
            cursor: pointer;
            transition: all 0.2s ease;
            font-size: 11px;
        }}

        .list-item-value {{
            color: rgba(255, 255, 255, 0.7);
            font-size: 11px;
        }}

        .list-item-label {{
            font-weight: 600;
            color: rgba(255, 255, 255, 0.7);
        }}

        .list-item:hover {{ background: rgba(30,136,229,0.3); transform: translateX(-4px); }}
        .list-item-coord {{ display: flex; justify-content: space-between; align-items: center; }}
        .list-item-label {{ font-weight: 600; color: #FFD966; }}
        .list-item-delete {{ color: #ff6b6b; cursor: pointer; padding: 4px 8px; border-radius: 6px; }}
        .list-item-delete:hover {{ background: rgba(255,107,107,0.2); }}

        .small-btn {{
            background: rgba(255,255,255,0.1);
            border: none;
            padding: 4px 12px;
            border-radius: 20px;
            color: white;
            font-size: 10px;
            cursor: pointer;
        }}
        .small-btn:hover {{ background: rgba(255,255,255,0.2); }}

        .info-card-content {{
            color: white;
        }}


        /* ==================== 提示消息 ==================== */
        .toast {{
            position: fixed;
            bottom: 30px;
            left: 50%;
            transform: translateX(-50%);
            background: rgba(0,0,0,0.9);
            backdrop-filter: blur(8px);
            color: white;
            padding: 10px 20px;
            border-radius: 30px;
            font-size: 13px;
            z-index: 2000;
            animation: fadeInOut 2s ease;
        }}

        @keyframes fadeInOut {{
            0%,100% {{ opacity: 0; transform: translateX(-50%) translateY(20px); }}
            10%,90% {{ opacity: 1; transform: translateX(-50%) translateY(0); }}
        }}

        .mode-badge {{
            position: fixed;
            bottom: 20px;
            left: 300px;
            background: rgba(0,0,0,0.8);
            backdrop-filter: blur(8px);
            padding: 6px 16px;
            border-radius: 30px;
            font-size: 12px;
            color: #88D4FF;
            z-index: 900;
            font-weight: 500;
            transition: left 0.3s ease;
        }}

        .sidebar.collapsed ~ .mode-badge {{ left: 40px; }}
    </style>
</head>
<body>
    <div id="map-container"><div id="map"></div></div>

    <!-- 加载动画 -->
    <div id="loadingOverlay" class="loading-overlay">
        <div class="loading-spinner"></div>
        <div class="loading-text">🗺️ 正在加载高德地图...</div>
        <div class="loading-text" style="font-size: 12px; margin-top: 10px;">请确保网络连接正常</div>
    </div>

    <!-- 侧边栏 -->
    <div id="sidebar" class="sidebar">
        <button id="sidebarToggle" class="sidebar-toggle"><span>◀</span></button>

        <div class="sidebar-header">
            <h1>✈️ 无人机航迹规划系统</h1>
            <p>高德地图 | 禁飞区 | A*路径规划</p>
        </div>

        <div class="sidebar-buttons">
            <!-- 绘制工具 -->
            <div class="btn-group">
                <div class="btn-group-title">🎨 绘制工具</div>
                <button id="drawPolygon" class="btn btn-warning"><span class="btn-icon">⬟</span><span>添加禁飞区</span></button>
                <button id="cancelDraw" class="btn" style="display: none;"><span class="btn-icon">❌</span><span>取消添加</span></button>
                <button id="finishDraw" class="btn btn-success" style="display: none;"><span class="btn-icon">✅</span><span>完成添加</span></button>
            </div>

            <!-- 文件操作 -->
            <div class="btn-group">
                <div class="btn-group-title">📁 文件操作</div>
                <button id="loadObstacles" class="btn btn-info"><span class="btn-icon">📂</span><span>加载禁飞区文件</span></button>
                <button id="loadCoords" class="btn btn-info" style="margin-top: 5px;"><span class="btn-icon">📍</span><span>加载坐标文件</span></button>
            </div>

            <!-- 路径规划 -->
            <div class="btn-group">
                <div class="btn-group-title">🎯 路径规划</div>
                <div class="mode-switch">
                    <button id="modeOrder" class="mode-btn active">📋 按顺序规划</button>
                    <button id="modeShortest" class="mode-btn">⚡ 最近邻排序</button>
                </div>
                <button id="planPath" class="btn btn-purple"><span class="btn-icon">🎯</span><span>规划航线 (A*)</span></button>
                <button id="simulate" class="btn btn-primary"><span class="btn-icon">✈️</span><span>开始仿真</span></button>
                <button id="pauseSim" class="btn btn-warning" style="display: none;"><span class="btn-icon">⏸️</span><span>暂停仿真</span></button>
                <button id="resumeSim" class="btn btn-success" style="display: none;"><span class="btn-icon">▶️</span><span>继续仿真</span></button>
                <button id="returnHome" class="btn btn-danger" style="margin-top: 5px;"><span class="btn-icon">🏠</span><span>返航 (返回起点)</span></button>
            </div>

            <!-- 视图控制 -->
            <div class="btn-group">
                <div class="btn-group-title">🗺️ 视图控制</div>
                <button id="toggle3D" class="btn"><span class="btn-icon">🎮</span><span>切换 3D 视图</span></button>
                <button id="resetView" class="btn"><span class="btn-icon">🔄</span><span>重置视图</span></button>
            </div>
        </div>

        <!-- 统计面板 -->
        <div class="stats-panel">
            <div class="stat-item"><span class="stat-label">📍 已采集坐标</span><span id="coordCount" class="stat-value">0</span></div>
            <div class="stat-item"><span class="stat-label">🚧 禁飞区数量</span><span id="obstacleCount" class="stat-value">0</span></div>
            <div class="stat-item"><span class="stat-label">📐 当前模式</span><span id="modeIndicator" class="stat-value">2D</span></div>
        </div>
    </div>
    <!-- 右侧面板 -->
    <div class="right-panel">
        <div class="info-card">
            <div class="info-card-title"><span>📍</span> 坐标</div>
            <div id="coord" class="coord-display">移动鼠标查看</div>
        </div>

        <div id="pathInfo" class="info-card" style="display: none;">
            <div class="info-card-title"><span>📊</span> 路径信息</div>
            <div class="info-card-content">
                <div><span>状态:</span> <span id="pathStatus" style="color:#66BB6A;">未规划</span></div>
                <div><span>节点数:</span> <span id="pathNodes">-</span></div>
                <div><span>路径长度:</span> <span id="pathLength">-</span></div>
                <div><span>预计时间:</span> <span id="pathTime">-</span></div>
            </div>
        </div>

        <div id="coordPanel" class="list-panel" style="display: none;">
            <div class="list-header"><span>📋 采集的坐标</span><div><button id="saveCoordsBtn" class="small-btn">💾 保存</button><button id="clearCoordsBtn" class="small-btn">🗑️ 清空</button></div></div>
            <div id="coordList" class="list-content"></div>
        </div>

        <div id="obstaclePanel" class="list-panel" style="display: none;">
            <div class="list-header"><span>🚧 禁飞区列表</span><div><button id="saveObstaclesBtn" class="small-btn">💾 保存禁飞区</button><button id="clearObstaclesBtn" class="small-btn">🗑️ 清空</button></div></div>
            <div id="obstacleList" class="list-content"></div>
        </div>
    </div>

    <div id="modeBadge" class="mode-badge">📐 坐标采集模式</div>

    <script>
        // ==================== DOM 元素引用 ====================
        var sidebar = document.getElementById('sidebar');
        var sidebarToggle = document.getElementById('sidebarToggle');
        var drawPolygonBtn = document.getElementById('drawPolygon');
        var cancelDrawBtn = document.getElementById('cancelDraw');
        var finishDrawBtn = document.getElementById('finishDraw');
        var loadObstaclesBtn = document.getElementById('loadObstacles');
        var loadCoordsBtn = document.getElementById('loadCoords');
        var planPathBtn = document.getElementById('planPath');
        var simulateBtn = document.getElementById('simulate');
        var pauseSimBtn = document.getElementById('pauseSim');
        var resumeSimBtn = document.getElementById('resumeSim');
        var returnHomeBtn = document.getElementById('returnHome');
        var toggle3DBtn = document.getElementById('toggle3D');
        var resetViewBtn = document.getElementById('resetView');
        var coordPanel = document.getElementById('coordPanel');
        var coordList = document.getElementById('coordList');
        var obstaclePanel = document.getElementById('obstaclePanel');
        var obstacleList = document.getElementById('obstacleList');
        var coordCountSpan = document.getElementById('coordCount');
        var obstacleCountSpan = document.getElementById('obstacleCount');
        var modeIndicator = document.getElementById('modeIndicator');
        var modeBadge = document.getElementById('modeBadge');
        var pathInfo = document.getElementById('pathInfo');
        var loadingOverlay = document.getElementById('loadingOverlay');

        // ==================== 核心变量 ====================
        var planningMode = 'order';
        var is3D = false;
        var map = null;
        var currentCenter = [116.397428, 39.90923];
        var currentZoom = 12;
        var collectedCoords = [];
        var obstacles = [];
        var polygonDrawMode = false;
        var currentPolygonPoints = [];
        var currentPolygonPolyline = null;
        var currentPolygonPolygon = null;
        var smoothedPath = null;
        var simAnimation = null;
        var uavMarker = null;
        var pathPolyline = null;
        var rawPathPolyline = null;
        var rawPathData = [];
        var uavCurrentPosition = null;
        var simSpeed = 60;
        var allowDiag = true;
        var smoothIter = 2;
        var coordMarkers = [];
        var isPaused = false;
        var isReturning = false;
        var returnPath = null;
        var savedDensePath = null;
        var savedCurrentIndex = 0;
        var savedFrameInterval = 20;

        // ==================== 初始化事件 ====================
        sidebarToggle.addEventListener('click', function() {{ sidebar.classList.toggle('collapsed'); }});

        var modeOrderBtn = document.getElementById('modeOrder');
        var modeShortestBtn = document.getElementById('modeShortest');
        modeOrderBtn.addEventListener('click', function() {{
            planningMode = 'order';
            modeOrderBtn.classList.add('active');
            modeShortestBtn.classList.remove('active');
            showToast('📋 已切换到「按顺序规划」模式');
        }});
        modeShortestBtn.addEventListener('click', function() {{
            planningMode = 'nearest';
            modeOrderBtn.classList.remove('active');
            modeShortestBtn.classList.add('active');
            showToast('⚡ 已切换到「最近邻排序」模式（启发式顺序，非最优TSP）');
        }});

        // ==================== UI 辅助函数 ====================
        function showToast(msg) {{
            var toast = document.createElement('div');
            toast.className = 'toast';
            toast.textContent = msg;
            document.body.appendChild(toast);
            setTimeout(function() {{ toast.remove(); }}, 2000);
        }}

        function updatePathInfo(status, nodes, length, estTime) {{
            if (!pathInfo) return;
            if (status) document.getElementById('pathStatus').innerText = status;
            if (nodes !== undefined) document.getElementById('pathNodes').innerText = nodes;
            if (length !== undefined) document.getElementById('pathLength').innerText = length;
            if (estTime !== undefined) document.getElementById('pathTime').innerText = estTime;
            pathInfo.style.display = 'block';
        }}

        function updateModeBadge() {{
            if (!modeBadge) return;
            if (polygonDrawMode) {{
                modeBadge.innerHTML = '✏️ 多边形绘制模式 - 点击添加顶点';
                modeBadge.style.background = 'rgba(255, 87, 34, 0.9)';
            }} else {{
                var hint = collectedCoords.length === 0 ? '点击地图采集起点' : 
                           (collectedCoords.length === 1 ? '点击地图采集终点' : '点击添加途经点');
                modeBadge.innerHTML = '📐 ' + hint;
                modeBadge.style.background = 'rgba(0, 0, 0, 0.8)';
            }}
        }}

        // ==================== 坐标管理 ====================
        function updateCoordList() {{
            if (!coordList) return;
            coordList.innerHTML = '';
            collectedCoords.forEach(function(coord, index) {{
                var item = document.createElement('div');
                item.className = 'list-item';
                var pointNumber = index + 1;
                var label = index === 0 ? '🚩 起点 #' + pointNumber : 
                           (index === collectedCoords.length - 1 ? '🏁 终点 #' + pointNumber : '📍 途经点 #' + pointNumber);
                item.innerHTML = '<div class="list-item-coord"><span class="list-item-label">' + label + '</span><span class="list-item-delete" onclick="deleteCoord(' + index + ')">✖</span></div><div class="list-item-value">' + coord.lng.toFixed(6) + ', ' + coord.lat.toFixed(6) + '</div>';
                item.onclick = function(e) {{
                    if (e.target !== item.querySelector('.list-item-delete') && map) {{
                        map.setCenter([coord.lng, coord.lat]);
                        map.setZoom(15);
                    }}
                }};
                coordList.appendChild(item);
            }});
            if (coordCountSpan) coordCountSpan.innerText = collectedCoords.length;
            if (coordPanel) coordPanel.style.display = collectedCoords.length > 0 ? 'block' : 'none';
            updateModeBadge();
        }}

        function addCoordMarker(lng, lat, index) {{
            if (!map) return;
            var label = (index + 1).toString();
            var color = index === 0 ? '#66BB6A' : (index === collectedCoords.length - 1 ? '#EF5350' : '#FFD966');
            var marker = new AMap.Marker({{
                position: [lng, lat],
                content: '<div style="background:' + color + ';color:white;width:32px;height:32px;border-radius:50%;text-align:center;line-height:32px;font-weight:bold;font-size:14px;border:3px solid white;box-shadow:0 2px 10px rgba(0,0,0,0.3);">' + label + '</div>',
                offset: new AMap.Pixel(-16, -16)
            }});
            map.add(marker);
            coordMarkers.push(marker);
        }}

        function clearCoordMarkers() {{
            if (!map) return;
            coordMarkers.forEach(function(marker) {{ map.remove(marker); }});
            coordMarkers = [];
        }}

        window.deleteCoord = function(index) {{
            collectedCoords.splice(index, 1);
            clearCoordMarkers();
            collectedCoords.forEach(function(coord, i) {{ addCoordMarker(coord.lng, coord.lat, i); }});
            updateCoordList();
        }};

        function clearAllCoords() {{
            if (confirm('确定要清空所有采集的坐标吗？')) {{
                clearCoordMarkers();
                collectedCoords = [];
                updateCoordList();
                showToast('🗑️ 已清空所有坐标');
            }}
        }}

        // ==================== 禁飞区管理 ====================
        function updateObstacleList() {{
            if (!obstacleList) return;
            obstacleList.innerHTML = '';
            obstacles.forEach(function(obstacle, index) {{
                var item = document.createElement('div');
                item.className = 'list-item';
                var pointsStr = obstacle.points.map(function(p) {{ return p.lng.toFixed(4) + ',' + p.lat.toFixed(4); }}).join(' → ');
                item.innerHTML = '<div class="list-item-coord"><span class="list-item-label">⬟ 禁飞区 ' + (index+1) + ' (' + obstacle.points.length + '点)</span><span class="list-item-delete" onclick="deleteObstacle(' + index + ')">✖</span></div><div class="list-item-value" style="font-size: 9px;">' + pointsStr + '</div>';
                item.onclick = function() {{ fitBoundsToObstacle(index); }};
                obstacleList.appendChild(item);
            }});
            if (obstacleCountSpan) obstacleCountSpan.innerText = obstacles.length;
            if (obstaclePanel) obstaclePanel.style.display = obstacles.length > 0 ? 'block' : 'none';
        }}

        function redrawAllObstacles() {{
            if (!map) return;
            obstacles.forEach(function(obstacle) {{
                try {{
                    if (obstacle.polygon) map.remove(obstacle.polygon);
                }} catch (e) {{
                    // 切换地图后旧图层对象可能已失效，忽略即可。
                }}
                var path = obstacle.points.map(function(p) {{ return [p.lng, p.lat]; }});
                path.push(path[0]);
                var polygon = new AMap.Polygon({{
                    path: path,
                    strokeColor: '#FF5722',
                    strokeOpacity: 0.8,
                    strokeWeight: 3,
                    fillColor: '#FF5722',
                    fillOpacity: 0.3,
                    strokeStyle: 'solid'
                }});
                map.add(polygon);
                obstacle.polygon = polygon;
            }});
        }}

        window.deleteObstacle = function(index) {{
            if (confirm('确定要删除这个禁飞区吗？')) {{
                if (obstacles[index].polygon && map) map.remove(obstacles[index].polygon);
                obstacles.splice(index, 1);
                updateObstacleList();
                showToast('🗑️ 已删除禁飞区');
            }}
        }};

        function clearAllObstacles() {{
            console.log('clearAllObstacles 被调用，当前障碍物数量:', obstacles.length);
            
            if (confirm('🚧 确定要清空所有禁飞区吗？')) {{
                // 从地图上移除所有禁飞区
                obstacles.forEach(function(obstacle, idx) {{
                    if (obstacle.polygon && map) {{
                        console.log('移除禁飞区 #' + idx);
                        map.remove(obstacle.polygon);
                    }}
                }});
                // 清空数组
                obstacles = [];
                // 更新列表显示
                updateObstacleList();
                // 显示提示
                showToast('🗑️ 已清空所有禁飞区');
                console.log('清空完成，当前障碍物数量:', obstacles.length);
            }}
        }}

        function fitBoundsToObstacle(index) {{
            if (!map) return;
            var points = obstacles[index].points;
            var lngs = points.map(function(p) {{ return p.lng; }});
            var lats = points.map(function(p) {{ return p.lat; }});
            var bounds = new AMap.Bounds([Math.min.apply(null, lngs), Math.min.apply(null, lats)], 
                                          [Math.max.apply(null, lngs), Math.max.apply(null, lats)]);
            map.setBounds(bounds);
        }}

        // ==================== 多边形绘制 ====================
        function startDrawPolygon() {{
            if (polygonDrawMode) {{ cancelDrawPolygon(); return; }}
            polygonDrawMode = true;
            currentPolygonPoints = [];
            drawPolygonBtn.classList.add('active');
            cancelDrawBtn.style.display = 'flex';
            finishDrawBtn.style.display = 'flex';
            updateModeBadge();
            showToast('✏️ 禁飞区绘制模式，点击地图添加顶点');
        }}

        function cancelDrawPolygon() {{
            polygonDrawMode = false;
            if (currentPolygonPolyline && map) {{ map.remove(currentPolygonPolyline); currentPolygonPolyline = null; }}
            if (currentPolygonPolygon && map) {{ map.remove(currentPolygonPolygon); currentPolygonPolygon = null; }}
            currentPolygonPoints = [];
            drawPolygonBtn.classList.remove('active');
            cancelDrawBtn.style.display = 'none';
            finishDrawBtn.style.display = 'none';
            updateModeBadge();
        }}

        function finishPolygon() {{
            if (!polygonDrawMode) return;
            if (currentPolygonPoints.length < 3) {{ showToast('⚠️ 多边形至少需要3个顶点'); return; }}
            if (!map) return;
            var path = currentPolygonPoints.map(function(p) {{ return [p.lng, p.lat]; }});
            path.push(path[0]);
            var polygon = new AMap.Polygon({{
                path: path,
                strokeColor: '#FF5722',
                strokeOpacity: 0.8,
                strokeWeight: 3,
                fillColor: '#FF5722',
                fillOpacity: 0.3,
                strokeStyle: 'solid'
            }});
            map.add(polygon);
            obstacles.push({{ points: currentPolygonPoints.slice(), polygon: polygon, timestamp: new Date().toISOString() }});
            updateObstacleList();
            showToast('✅ 已添加禁飞区');
            cancelDrawPolygon();
        }}

        function updatePreviewPolyline() {{
            if (!map) return;
            if (currentPolygonPolyline) map.remove(currentPolygonPolyline);
            if (currentPolygonPoints.length >= 2) {{
                currentPolygonPolyline = new AMap.Polyline({{
                    path: currentPolygonPoints.map(function(p) {{ return [p.lng, p.lat]; }}),
                    strokeColor: '#FF9800',
                    strokeWeight: 3,
                    strokeStyle: 'dashed'
                }});
                map.add(currentPolygonPolyline);
            }}
            if (currentPolygonPolygon) map.remove(currentPolygonPolygon);
            if (currentPolygonPoints.length >= 3) {{
                var path = currentPolygonPoints.map(function(p) {{ return [p.lng, p.lat]; }});
                path.push(path[0]);
                currentPolygonPolygon = new AMap.Polygon({{
                    path: path,
                    strokeColor: '#FF9800',
                    strokeOpacity: 0.8,
                    strokeWeight: 2,
                    fillColor: '#FF9800',
                    fillOpacity: 0.2,
                    strokeStyle: 'solid'
                }});
                map.add(currentPolygonPolygon);
            }}
        }}

        // ==================== 文件操作 ====================
        function saveCoordsToFile() {{
            if (collectedCoords.length === 0) {{ alert('还没有采集任何坐标！'); return; }}
            var saveData = {{
                type: 'coordinates',
                coords: collectedCoords.map(function(coord, index) {{
                    return {{ id: index + 1, lng: coord.lng, lat: coord.lat, timestamp: coord.timestamp }};
                }}),
                count: collectedCoords.length,
                created_at: new Date().toISOString()
            }};
            fetch('/save_coords', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify(saveData)
            }})
            .then(function(response) {{ return response.json(); }})
            .then(function(data) {{
                if (data.success) alert('✅ 坐标保存成功！\\n坐标点: ' + collectedCoords.length + ' 个\\n文件路径: ' + data.filepath);
                else alert('保存失败: ' + data.error);
            }})
            .catch(function(error) {{ alert('保存失败: ' + error); }});
        }}

        function loadCoordsFromFile() {{
            var input = document.createElement('input');
            input.type = 'file';
            input.accept = '.json';
            input.onchange = function(e) {{
                var file = e.target.files[0];
                var reader = new FileReader();
                reader.onload = function(event) {{
                    try {{
                        var data = JSON.parse(event.target.result);
                        var coordsToLoad = data.coords || [];
                        if (coordsToLoad.length === 0) {{ alert('文件中没有坐标数据'); return; }}
                        var addedCount = 0;
                        coordsToLoad.forEach(function(coord) {{
                            var lng = coord.lng || coord.longitude;
                            var lat = coord.lat || coord.latitude;
                            if (lng && lat) {{
                                collectedCoords.push({{ lng: lng, lat: lat, timestamp: coord.timestamp || new Date().toISOString() }});
                                addedCount++;
                            }}
                        }});
                        clearCoordMarkers();
                        collectedCoords.forEach(function(coord, i) {{ addCoordMarker(coord.lng, coord.lat, i); }});
                        updateCoordList();
                        showToast('✅ 已追加加载 ' + addedCount + ' 个坐标点');
                    }} catch (err) {{ alert('解析文件失败: ' + err.message); }}
                }};
                reader.readAsText(file);
            }};
            input.click();
        }}

        function saveObstaclesToFile() {{
            if (obstacles.length === 0) {{ alert('还没有绘制任何禁飞区！'); return; }}
            var saveData = {{
                type: 'polygon_obstacles',
                timestamp: new Date().toISOString(),
                saved_at: new Date().toISOString(),
                obstacles: obstacles.map(function(obs, index) {{
                    return {{ id: index + 1, points: obs.points, vertex_count: obs.points.length, created_at: obs.timestamp }};
                }}),
                count: obstacles.length
            }};
            fetch('/save_obstacles', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify(saveData)
            }})
            .then(function(response) {{ return response.json(); }})
            .then(function(data) {{
                if (data.success) alert('✅ 禁飞区保存成功！\\n禁飞区: ' + obstacles.length + ' 个\\n文件路径: ' + data.filepath);
                else alert('保存失败: ' + data.error);
            }})
            .catch(function(error) {{ alert('保存失败: ' + error); }});
        }}

        function loadObstaclesFromFile() {{
            var input = document.createElement('input');
            input.type = 'file';
            input.accept = '.json';
            input.onchange = function(e) {{
                var file = e.target.files[0];
                var reader = new FileReader();
                reader.onload = function(event) {{
                    try {{
                        var data = JSON.parse(event.target.result);
                        var newObstacles = data.obstacles || [];
                        var addedCount = 0;
                        newObstacles.forEach(function(obs) {{
                            var points = obs.points || obs;
                            if (points && points.length >= 3 && map) {{
                                var polygon = new AMap.Polygon({{
                                    path: points.map(function(p) {{ return [p.lng, p.lat]; }}),
                                    strokeColor: '#FF5722',
                                    strokeOpacity: 0.8,
                                    strokeWeight: 3,
                                    fillColor: '#FF5722',
                                    fillOpacity: 0.3
                                }});
                                map.add(polygon);
                                obstacles.push({{ points: points, polygon: polygon, timestamp: obs.created_at || new Date().toISOString() }});
                                addedCount++;
                            }}
                        }});
                        updateObstacleList();
                        showToast('✅ 已追加加载 ' + addedCount + ' 个禁飞区');
                    }} catch (err) {{ alert('解析文件失败: ' + err.message); }}
                }};
                reader.readAsText(file);
            }};
            input.click();
        }}

        // ==================== 路径规划 ====================
        function haversineDistance(lng1, lat1, lng2, lat2) {{
            var R = 6371;
            var dLat = (lat2 - lat1) * Math.PI / 180;
            var dLng = (lng2 - lng1) * Math.PI / 180;
            var a = Math.sin(dLat/2) * Math.sin(dLat/2) +
                    Math.cos(lat1 * Math.PI / 180) * Math.cos(lat2 * Math.PI / 180) *
                    Math.sin(dLng/2) * Math.sin(dLng/2);
            return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
        }}

        function planSegments(segments, modeName) {{
            var allPathPoints = [], allRawPoints = [], totalNodes = 0, totalLength = 0, totalEstTime = 0, completedSegments = 0;
            var fallbackUsed = false;

            function planSegment(index) {{
                if (index >= segments.length) {{
                    if (allPathPoints.length > 0) {{
                        var mergedPath = [], mergedRawPath = [];
                        for (var i = 0; i < allPathPoints.length; i++) {{
                            if (i === 0) mergedPath.push(allPathPoints[i][0]);
                            for (var j = 1; j < allPathPoints[i].length; j++) mergedPath.push(allPathPoints[i][j]);
                        }}
                        for (var i = 0; i < allRawPoints.length; i++) {{
                            if (i === 0) mergedRawPath.push(allRawPoints[i][0]);
                            for (var j = 1; j < allRawPoints[i].length; j++) mergedRawPath.push(allRawPoints[i][j]);
                        }}
                        rawPathData = mergedRawPath.slice();
                        if (pathPolyline) map.remove(pathPolyline);
                        if (rawPathPolyline) map.remove(rawPathPolyline);
                        if (mergedRawPath.length > 1) {{
                            rawPathPolyline = new AMap.Polyline({{
                                path: mergedRawPath.map(function(p) {{ return [p.lng, p.lat]; }}),
                                strokeColor: '#888888',
                                strokeWeight: 2,
                                strokeStyle: 'dashed',
                                strokeDasharray: [10, 5]
                            }});
                            map.add(rawPathPolyline);
                        }}
                        if (mergedPath.length > 1) {{
                            pathPolyline = new AMap.Polyline({{
                                path: mergedPath.map(function(p) {{ return [p.lng, p.lat]; }}),
                                strokeColor: '#9C27B0',
                                strokeWeight: 4
                            }});
                            map.add(pathPolyline);
                            smoothedPath = mergedPath;
                        }}
                        var estTime = totalEstTime.toFixed(1);
                        updatePathInfo('已规划', totalNodes, totalLength.toFixed(2) + ' km', estTime + ' 秒');
                        var doneMsg = '✅ ' + modeName + '规划成功！';
                        if (fallbackUsed) doneMsg += '（部分路段平滑后进入安全缓冲区，已回退为网格路径）';
                        showToast(doneMsg);
                    }}
                    return;
                }}
                var segment = segments[index];
                fetch('/plan_path', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{
                        start: segment.start,
                        end: segment.end,
                        obstacles: obstacles.map(function(obs) {{ return {{ points: obs.points }}; }}),
                        allow_diag: allowDiag,
                        smooth_iter: smoothIter,
                        speed: simSpeed
                    }})
                }})
                .then(function(response) {{ return response.json(); }})
                .then(function(data) {{
                    if (data.success && map) {{
                        allPathPoints.push(data.smoothed_path);
                        allRawPoints.push(data.raw_path);
                        totalNodes += data.nodes;
                        totalLength += data.length;
                        totalEstTime += Number(data.est_time) || 0;
                        if (data.smoothing_used === false) fallbackUsed = true;
                        completedSegments++;
                        updatePathInfo('规划中 (' + completedSegments + '/' + segments.length + '段)', totalNodes, totalLength.toFixed(2) + ' km', '-');
                        planSegment(index + 1);
                    }} else {{
                        alert('路径规划失败: ' + (data.error || '未知错误'));
                    }}
                }})
                .catch(function(error) {{ alert('请求失败: ' + error); }});
            }}
            planSegment(0);
        }}

        function planOrderPath() {{
            if (collectedCoords.length < 2) {{ alert('请至少采集2个坐标点！'); return; }}
            var segments = [];
            for (var i = 0; i < collectedCoords.length - 1; i++) {{
                segments.push({{ start: collectedCoords[i], end: collectedCoords[i + 1] }});
            }}
            planSegments(segments, '📋 按顺序');
        }}

        function planNearestNeighborPath() {{
            if (collectedCoords.length < 2) {{ alert('请至少采集2个坐标点！'); return; }}
            showToast('⚡ 正在按最近邻算法计算访问顺序...');
            var n = collectedCoords.length;
            var visited = new Array(n).fill(false);
            var order = [0];
            visited[0] = true;
            for (var i = 1; i < n; i++) {{
                var last = order[order.length - 1];
                var bestIdx = -1, bestDist = Infinity;
                for (var j = 0; j < n; j++) {{
                    if (!visited[j]) {{
                        var dist = haversineDistance(
                            collectedCoords[last].lng, collectedCoords[last].lat,
                            collectedCoords[j].lng, collectedCoords[j].lat
                        );
                        if (dist < bestDist) {{ bestDist = dist; bestIdx = j; }}
                    }}
                }}
                if (bestIdx !== -1) {{ order.push(bestIdx); visited[bestIdx] = true; }}
            }}
            var segments = [];
            for (var i = 0; i < order.length - 1; i++) {{
                segments.push({{ start: collectedCoords[order[i]], end: collectedCoords[order[i + 1]] }});
            }}
            planSegments(segments, '⚡ 最近邻排序');
        }}

        function planPath() {{
            if (collectedCoords.length < 2) {{ alert('请至少采集2个坐标点作为起点和终点！'); return; }}
            isReturning = false;

            // 新一轮规划后旧仿真的进度不再有效，避免继续播放旧路径。
            if (simAnimation) {{ clearTimeout(simAnimation); simAnimation = null; }}
            isPaused = false;
            savedDensePath = null;
            savedCurrentIndex = 0;
            if (pauseSimBtn) pauseSimBtn.style.display = 'none';
            if (resumeSimBtn) resumeSimBtn.style.display = 'none';
            if (simulateBtn) simulateBtn.style.display = 'flex';

            if (planningMode === 'nearest') planNearestNeighborPath();
            else planOrderPath();
        }}

        // ==================== 仿真功能 ====================
        function startSimulation() {{
            if (!smoothedPath || smoothedPath.length < 2) {{ alert('请先完成路径规划！'); return; }}
            if (isPaused && savedDensePath && savedCurrentIndex > 0 && !isReturning) {{ resumeSimulation(); return; }}
            if (uavMarker) map.remove(uavMarker);
            if (simAnimation) clearTimeout(simAnimation);

            var speedKmph = simSpeed || 60;
            var speedKms = speedKmph / 3600;

            var totalDistanceMeters = 0;
            for (var i = 0; i < smoothedPath.length - 1; i++) {{
                var p1 = smoothedPath[i], p2 = smoothedPath[i + 1];
                var R = 6371000;
                var dLat = (p2.lat - p1.lat) * Math.PI / 180;
                var dLng = (p2.lng - p1.lng) * Math.PI / 180;
                var a = Math.sin(dLat/2) * Math.sin(dLat/2) +
                        Math.cos(p1.lat * Math.PI / 180) * Math.cos(p2.lat * Math.PI / 180) *
                        Math.sin(dLng/2) * Math.sin(dLng/2);
                totalDistanceMeters += R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
            }}
            var totalTimeSeconds = totalDistanceMeters / 1000 / speedKms;
            var totalFrames = Math.max(60, Math.floor(totalTimeSeconds * 30));
            var frameInterval = (totalTimeSeconds * 1000) / totalFrames;

            var cumulativeDistances = [0], segmentDistances = [];
            for (var i = 0; i < smoothedPath.length - 1; i++) {{
                var p1 = smoothedPath[i], p2 = smoothedPath[i + 1];
                var R = 6371000;
                var dLat = (p2.lat - p1.lat) * Math.PI / 180;
                var dLng = (p2.lng - p1.lng) * Math.PI / 180;
                var a = Math.sin(dLat/2) * Math.sin(dLat/2) +
                        Math.cos(p1.lat * Math.PI / 180) * Math.cos(p2.lat * Math.PI / 180) *
                        Math.sin(dLng/2) * Math.sin(dLng/2);
                var distance = R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
                segmentDistances.push(distance);
                cumulativeDistances.push(cumulativeDistances[cumulativeDistances.length - 1] + distance);
            }}

            var densePath = [];
            for (var frame = 0; frame <= totalFrames; frame++) {{
                var targetDist = (frame / totalFrames) * cumulativeDistances[cumulativeDistances.length - 1];
                var segIndex = 0;
                for (var i = 1; i < cumulativeDistances.length; i++) {{
                    if (cumulativeDistances[i] >= targetDist) {{ segIndex = i - 1; break; }}
                }}
                var t = (targetDist - cumulativeDistances[segIndex]) / segmentDistances[segIndex];
                var p1 = smoothedPath[segIndex], p2 = smoothedPath[segIndex + 1];
                densePath.push({{ lat: p1.lat + (p2.lat - p1.lat) * t, lng: p1.lng + (p2.lng - p1.lng) * t }});
            }}

            savedDensePath = densePath;
            savedCurrentIndex = 0;
            savedFrameInterval = frameInterval;

            uavMarker = new AMap.Marker({{
                position: [densePath[0].lng, densePath[0].lat],
                content: '<div style="background:#1565C0;color:white;padding:8px 14px;border-radius:25px;font-size:13px;font-weight:bold;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.3);">✈️ 无人机</div>',
                offset: new AMap.Pixel(-35, -25)
            }});
            map.add(uavMarker);
            uavCurrentPosition = {{ lng: densePath[0].lng, lat: densePath[0].lat }};

            var currentIndex = 0, animating = true;
            function moveNext() {{
                if (!animating || isPaused) return;
                currentIndex++;
                if (currentIndex >= densePath.length) {{
                    if (isReturning) showToast('🏠 返航完成！');
                    else showToast('✅ 仿真完成！');
                    updatePathInfo(isReturning ? '返航完成' : '仿真完成');
                    animating = false;
                    savedDensePath = null;
                    savedCurrentIndex = 0;
                    pauseSimBtn.style.display = 'none';
                    resumeSimBtn.style.display = 'none';
                    simulateBtn.style.display = 'flex';
                    return;
                }}
                uavMarker.setPosition([densePath[currentIndex].lng, densePath[currentIndex].lat]);
                uavCurrentPosition = {{ lng: densePath[currentIndex].lng, lat: densePath[currentIndex].lat }};
                savedCurrentIndex = currentIndex;
                var percent = (currentIndex / (densePath.length - 1) * 100).toFixed(1);
                document.getElementById('pathStatus').innerHTML = (isReturning ? '返航中' : '仿真中') + ' (' + percent + '%)';
                simAnimation = setTimeout(moveNext, frameInterval);
            }}
            updatePathInfo(isReturning ? '返航中' : '仿真中');
            moveNext();
            pauseSimBtn.style.display = 'flex';
            resumeSimBtn.style.display = 'none';
            simulateBtn.style.display = 'none';
        }}

        function pauseSimulation() {{
            if (!simAnimation && !uavMarker) {{ alert('没有正在进行的仿真'); return; }}
            if (isPaused) return;
            isPaused = true;
            if (simAnimation) {{ clearTimeout(simAnimation); simAnimation = null; }}
            if (uavMarker) {{
                uavMarker.setContent('<div style="background:#FF9800;color:white;padding:8px 14px;border-radius:25px;font-size:13px;font-weight:bold;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.3);">⏸️ 已暂停</div>');
            }}
            showToast('⏸️ 仿真已暂停');
            document.getElementById('pathStatus').innerHTML = '已暂停';
            pauseSimBtn.style.display = 'none';
            resumeSimBtn.style.display = 'flex';
            simulateBtn.style.display = 'none';
        }}

        function resumeSimulation() {{
            if (!isPaused) return;
            if (!savedDensePath || savedCurrentIndex >= savedDensePath.length - 1) {{ showToast('没有可恢复的仿真进度'); return; }}
            isPaused = false;
            if (uavMarker) {{
                uavMarker.setContent('<div style="background:#1565C0;color:white;padding:8px 14px;border-radius:25px;font-size:13px;font-weight:bold;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.3);">✈️ 无人机</div>');
            }}
            showToast('▶️ 继续仿真');
            var densePath = savedDensePath, frameInterval = savedFrameInterval, currentIndex = savedCurrentIndex, animating = true;
            function moveNext() {{
                if (!animating || isPaused) return;
                currentIndex++;
                if (currentIndex >= densePath.length) {{
                    if (isReturning) showToast('🏠 返航完成！');
                    else showToast('✅ 仿真完成！');
                    updatePathInfo(isReturning ? '返航完成' : '仿真完成');
                    animating = false;
                    savedDensePath = null;
                    savedCurrentIndex = 0;
                    pauseSimBtn.style.display = 'none';
                    resumeSimBtn.style.display = 'none';
                    simulateBtn.style.display = 'flex';
                    return;
                }}
                uavMarker.setPosition([densePath[currentIndex].lng, densePath[currentIndex].lat]);
                uavCurrentPosition = {{ lng: densePath[currentIndex].lng, lat: densePath[currentIndex].lat }};
                savedCurrentIndex = currentIndex;
                var percent = (currentIndex / (densePath.length - 1) * 100).toFixed(1);
                document.getElementById('pathStatus').innerHTML = (isReturning ? '返航中' : '仿真中') + ' (' + percent + '%)';
                simAnimation = setTimeout(moveNext, frameInterval);
            }}
            pauseSimBtn.style.display = 'flex';
            resumeSimBtn.style.display = 'none';
            moveNext();
        }}

        function returnToStart() {{
            if (!map) {{ alert('地图未初始化'); return; }}
            if (collectedCoords.length === 0) {{ alert('请先采集起点坐标！'); return; }}
            var startPoint = collectedCoords[0];
            var currentPosition = null;
            if (uavMarker) {{
                var currentPos = uavMarker.getPosition();
                if (currentPos) currentPosition = {{ lng: currentPos.getLng(), lat: currentPos.getLat() }};
            }}
            if (!currentPosition && smoothedPath && smoothedPath.length > 0) currentPosition = smoothedPath[0];
            if (!currentPosition) {{ alert('无法获取当前位置'); return; }}
            showToast('🏠 正在规划返航路线...');
            if (simAnimation) {{ clearTimeout(simAnimation); simAnimation = null; }}
            isPaused = false;
            fetch('/plan_path', {{
                method: 'POST',
                headers: {{ 'Content-Type': 'application/json' }},
                body: JSON.stringify({{
                    start: currentPosition,
                    end: startPoint,
                    obstacles: obstacles.map(function(obs) {{ return {{ points: obs.points }}; }}),
                    allow_diag: allowDiag,
                    smooth_iter: smoothIter,
                    speed: simSpeed
                }})
            }})
            .then(function(response) {{ return response.json(); }})
            .then(function(data) {{
                if (data.success && map) {{
                    returnPath = data.smoothed_path;
                    isReturning = true;
                    if (rawPathPolyline) map.remove(rawPathPolyline);
                    if (pathPolyline) map.remove(pathPolyline);
                    rawPathData = [];
                    if (returnPath && returnPath.length > 1) {{
                        pathPolyline = new AMap.Polyline({{
                            path: returnPath.map(function(p) {{ return [p.lng, p.lat]; }}),
                            strokeColor: '#FF5722',
                            strokeWeight: 4
                        }});
                        map.add(pathPolyline);
                        smoothedPath = returnPath;
                    }}
                    savedDensePath = null;
                    savedCurrentIndex = 0;
                    showToast('🏠 返航路线规划成功');
                    updatePathInfo('返航已规划', data.nodes, data.length.toFixed(2) + ' km', (Number(data.est_time) || 0).toFixed(1) + ' 秒');
                    pauseSimBtn.style.display = 'none';
                    resumeSimBtn.style.display = 'none';
                    simulateBtn.style.display = 'flex';
                }} else {{
                    alert('返航路径规划失败: ' + (data.error || '未知错误'));
                }}
            }})
            .catch(function(error) {{ alert('返航路径规划请求失败: ' + error); }});
        }}

        // ==================== 视图控制 ====================
        function restoreRouteOverlay() {{
            // 切换 2D/3D 时高德地图实例会被销毁，旧图层引用已失效，需要重建。
            pathPolyline = null;
            rawPathPolyline = null;
            uavMarker = null;
            if (!map) return;

            if (rawPathData && rawPathData.length > 1) {{
                rawPathPolyline = new AMap.Polyline({{
                    path: rawPathData.map(function(p) {{ return [p.lng, p.lat]; }}),
                    strokeColor: '#888888',
                    strokeWeight: 2,
                    strokeStyle: 'dashed',
                    strokeDasharray: [10, 5]
                }});
                map.add(rawPathPolyline);
            }}

            if (smoothedPath && smoothedPath.length > 1) {{
                pathPolyline = new AMap.Polyline({{
                    path: smoothedPath.map(function(p) {{ return [p.lng, p.lat]; }}),
                    strokeColor: isReturning ? '#FF5722' : '#9C27B0',
                    strokeWeight: 4
                }});
                map.add(pathPolyline);
            }}

            if (uavCurrentPosition) {{
                var content = isPaused
                    ? '<div style="background:#FF9800;color:white;padding:8px 14px;border-radius:25px;font-size:13px;font-weight:bold;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.3);">⏸️ 已暂停</div>'
                    : '<div style="background:#1565C0;color:white;padding:8px 14px;border-radius:25px;font-size:13px;font-weight:bold;white-space:nowrap;box-shadow:0 4px 12px rgba(0,0,0,0.3);">✈️ 无人机</div>';
                uavMarker = new AMap.Marker({{
                    position: [uavCurrentPosition.lng, uavCurrentPosition.lat],
                    content: content,
                    offset: new AMap.Pixel(-35, -25)
                }});
                map.add(uavMarker);
            }}
        }}

        function switchTo3D() {{
            if (!map) return;
            currentCenter = map.getCenter();
            currentZoom = map.getZoom();
            map.destroy();
            map = new AMap.Map('map', {{
                center: currentCenter,
                zoom: currentZoom,
                viewMode: '3D',
                pitch: 60,
                resizeEnable: true
            }});
            is3D = true;
            modeIndicator.innerText = '3D';
            toggle3DBtn.innerHTML = '<span class="btn-icon">📐</span><span>切换 2D 视图</span>';
            bindMapEvents();
            redrawAllObstacles();
            coordMarkers = [];
            collectedCoords.forEach(function(coord, i) {{ addCoordMarker(coord.lng, coord.lat, i); }});
            restoreRouteOverlay();
        }}

        function switchTo2D() {{
            if (!map) return;
            currentCenter = map.getCenter();
            currentZoom = map.getZoom();
            map.destroy();
            map = new AMap.Map('map', {{
                center: currentCenter,
                zoom: currentZoom,
                viewMode: '2D',
                resizeEnable: true
            }});
            is3D = false;
            modeIndicator.innerText = '2D';
            toggle3DBtn.innerHTML = '<span class="btn-icon">🎮</span><span>切换 3D 视图</span>';
            bindMapEvents();
            redrawAllObstacles();
            coordMarkers = [];
            collectedCoords.forEach(function(coord, i) {{ addCoordMarker(coord.lng, coord.lat, i); }});
            restoreRouteOverlay();
        }}

        function toggleView() {{ if (is3D) switchTo2D(); else switchTo3D(); }}

        function resetView() {{
            if (!map) return;
            map.setCenter([116.397428, 39.90923]);
            map.setZoom(12);
            if (is3D) {{ map.setPitch(60); map.setRotation(0); }}
        }}

        // ==================== 地图事件绑定 ====================
        function bindMapEvents() {{
            if (!map) return;
            map.on('mousemove', function(e) {{
                if (e.lnglat) {{
                    document.getElementById('coord').innerHTML = e.lnglat.getLng().toFixed(6) + ' , ' + e.lnglat.getLat().toFixed(6);
                }}
            }});
            map.on('click', function(e) {{
                if (polygonDrawMode && e.lnglat) {{
                    var point = {{ lng: e.lnglat.getLng(), lat: e.lnglat.getLat() }};
                    currentPolygonPoints.push(point);
                    updatePreviewPolyline();
                    showToast('📍 已添加顶点 ' + currentPolygonPoints.length);
                }} else if (!polygonDrawMode && e.lnglat) {{
                    var coord = {{ lng: e.lnglat.getLng(), lat: e.lnglat.getLat(), timestamp: new Date().toISOString() }};
                    collectedCoords.push(coord);
                    addCoordMarker(coord.lng, coord.lat, collectedCoords.length - 1);
                    updateCoordList();
                    var pointNum = collectedCoords.length;
                    var type = collectedCoords.length === 1 ? '起点 #1' : (collectedCoords.length === 2 ? '终点 #2' : '途经点 #' + pointNum);
                    showToast('✅ 已采集' + type);
                }}
            }});
        }}

        // ==================== 地图初始化 ====================
        function initMap() {{
            try {{
                if (typeof AMap === 'undefined') {{ console.error('高德地图 API 未加载'); return; }}
                map = new AMap.Map('map', {{
                    center: [116.397428, 39.90923],
                    zoom: 12,
                    viewMode: '2D',
                    resizeEnable: true
                }});
                bindMapEvents();
                if (loadingOverlay) {{
                    loadingOverlay.style.opacity = '0';
                    setTimeout(function() {{ loadingOverlay.style.display = 'none'; }}, 500);
                }}
                
                // 按钮事件绑定
                drawPolygonBtn.onclick = startDrawPolygon;
                cancelDrawBtn.onclick = cancelDrawPolygon;
                finishDrawBtn.onclick = finishPolygon;
                loadObstaclesBtn.onclick = loadObstaclesFromFile;
                loadCoordsBtn.onclick = loadCoordsFromFile;
                planPathBtn.onclick = planPath;
                simulateBtn.onclick = startSimulation;
                pauseSimBtn.onclick = pauseSimulation;
                resumeSimBtn.onclick = resumeSimulation;
                returnHomeBtn.onclick = returnToStart;
                toggle3DBtn.onclick = toggleView;
                resetViewBtn.onclick = resetView;
                
                // 坐标面板按钮
                var saveCoordsBtn = document.getElementById('saveCoordsBtn');
                var clearCoordsBtn = document.getElementById('clearCoordsBtn');
                if (saveCoordsBtn) saveCoordsBtn.onclick = saveCoordsToFile;
                if (clearCoordsBtn) clearCoordsBtn.onclick = clearAllCoords;
                
                // 禁飞区面板按钮
                var saveObstaclesBtn = document.getElementById('saveObstaclesBtn');
                var clearObstaclesBtn = document.getElementById('clearObstaclesBtn');
                if (saveObstaclesBtn) saveObstaclesBtn.onclick = saveObstaclesToFile;
                if (clearObstaclesBtn) clearObstaclesBtn.onclick = clearAllObstacles;
                
                console.log('地图初始化完成');
                console.log('clearObstaclesBtn 绑定状态:', clearObstaclesBtn ? '已绑定' : '未找到');
            }} catch(e) {{
                console.error('初始化失败:', e);
                if (loadingOverlay) {{
                    loadingOverlay.innerHTML = '<div class="error-overlay"><h3>⚠️ 初始化失败</h3><p>' + e.message + '</p><button class="retry-btn" onclick="location.reload()">🔄 重新加载</button></div>';
                }}
            }}
        }}

        window.initAMap = function() {{ console.log('高德地图API加载成功'); initMap(); }};
        window.onMapError = function() {{
            if (loadingOverlay) {{
                loadingOverlay.innerHTML = '<div class="error-overlay"><h3>⚠️ 地图加载失败</h3><p>可能原因：网络异常 / API Key 或安全密钥无效</p><button class="retry-btn" onclick="location.reload()">🔄 重新加载</button></div>';
            }}
        }};
        setTimeout(function() {{ if (typeof AMap === 'undefined') window.onMapError(); }}, 10000);
    </script>
    {security_config_html}
    <script src="https://webapi.amap.com/maps?v=2.0&key={JS_API_KEY}&callback=initAMap&onerror=onMapError"></script>
</body>
</html>"""