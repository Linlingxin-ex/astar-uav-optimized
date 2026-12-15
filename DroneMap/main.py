"""
无人机航迹规划系统 - 主入口文件

使用方法：
    python main.py

功能说明：
    1. 基于高德地图的坐标采集
    2. 多边形障碍物绘制
    3. A*路径规划算法
    4. 无人机路径仿真
"""

from map_app import MapApp


def main():
    """主函数"""
    print("=" * 50)
    print("🗺️  无人机航迹规划系统")
    print("=" * 50)
    print("正在启动应用程序...")

    app = MapApp()
    app.run()


if __name__ == "__main__":
    main()