"""
Tkinter GUI 应用程序模块
负责创建图形界面、启动本地 HTTP 服务并打开浏览器。
"""

import functools
import os
import socketserver
import tempfile
import threading
import webbrowser
import tkinter as tk
from tkinter import messagebox

from config import JS_API_KEY, AMAP_SECURITY_CODE
from utils import find_free_port
from html_generator import generate_html
from map_server import CustomHTTPHandler


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """多线程 HTTP 服务：长耗时规划请求不会阻塞页面静态资源请求。"""

    daemon_threads = True
    allow_reuse_address = True


class MapApp:
    """主应用程序类。"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("高德地图 - 坐标采集 | 多边形障碍物绘制 | 路径规划与仿真")
        self.root.geometry("750x700")
        self.httpd = None
        self.server_thread = None
        self.port = None
        self.html_path = None

        self.setup_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def setup_ui(self):
        """设置用户界面。"""
        title_label = tk.Label(self.root, text="🗺️ 高德地图 - 无人机航迹规划系统",
                               font=('微软雅黑', 22, 'bold'), fg='#1E88E5')
        title_label.pack(pady=15)

        status_frame = tk.Frame(self.root)
        status_frame.pack(pady=5, padx=20, fill='x')

        info_frame = tk.Frame(self.root, bg='#f0f2f5', relief=tk.GROOVE, bd=1)
        info_frame.pack(pady=10, padx=20, fill='x')

        info_text = """📌 功能说明：
• 点击地图采集坐标点（至少2个点作为起点和终点）
• 点击「添加禁飞区」后在地图点击添加顶点，点击「完成添加」结束
• 点击「加载禁飞区文件」：从本地加载保存的多边形障碍物 JSON 文件
• 点击「规划航线 (A*)」：基于禁飞区进行 A* 路径规划
• 点击「开始仿真」按钮：模拟无人机沿路径飞行
• 首次运行请在项目根目录 .env 填写 AMAP_JS_KEY 和 AMAP_SECURITY_CODE（安全密钥）
• 2021-12-02 后申请的 JS API Key 必须同时配置安全密钥"""
        tk.Label(info_frame, text=info_text, font=('微软雅黑', 9), fg='#333',
                 justify='left', bg='#f0f2f5').pack(pady=10, padx=10)

        button_frame = tk.Frame(self.root)
        button_frame.pack(pady=15)

        # 启动服务器按钮
        self.start_btn = tk.Button(button_frame, text="🚀 启动服务器并打开地图",
                                   command=self.start_server_and_open,
                                   font=('微软雅黑', 14), bg='#1E88E5', fg='white',
                                   padx=30, pady=10)
        self.start_btn.pack(side=tk.LEFT, padx=10)

        # 重新打开浏览器按钮（初始禁用）
        self.reopen_btn = tk.Button(button_frame, text="🔄 重新打开浏览器",
                                    command=self.reopen_browser,
                                    font=('微软雅黑', 12), bg='#FF9800', fg='white',
                                    padx=20, pady=10, state=tk.DISABLED)
        self.reopen_btn.pack(side=tk.LEFT, padx=10)

        self.status_label = tk.Label(self.root, text="💡 点击按钮启动服务，支持多边形障碍物路径规划与仿真",
                                     font=('微软雅黑', 9), fg='gray', relief=tk.SUNKEN, anchor='w')
        self.status_label.pack(side=tk.BOTTOM, fill='x', pady=(10, 0))

    def generate_html_file(self):
        """生成 HTML 文件到临时目录。"""
        if self.html_path and os.path.exists(self.html_path):
            try:
                os.unlink(self.html_path)
            except OSError:
                pass
        fd, self.html_path = tempfile.mkstemp(suffix='.html')
        os.close(fd)
        with open(self.html_path, 'w', encoding='utf-8') as f:
            f.write(generate_html())
        return self.html_path

    def start_server_and_open(self):
        """启动 HTTP 服务器并打开浏览器。"""
        if not JS_API_KEY:
            messagebox.showwarning(
                "缺少高德地图 Key",
                "请在项目根目录的 .env 中填写 AMAP_JS_KEY 和 AMAP_SECURITY_CODE，"
                "然后重新启动程序。\n\n"
                "也可以使用环境变量：\n"
                "$env:AMAP_JS_KEY = \"你的JS API Key\"\n"
                "$env:AMAP_SECURITY_CODE = \"你的安全密钥\"\n"
                "python main.py",
            )
            self.status_label.config(
                text="❌ 未设置 AMAP_JS_KEY（请填写项目根目录 .env）", fg='red'
            )
            return

        try:
            self.port = find_free_port()
            temp_dir = tempfile.gettempdir()
            handler = functools.partial(CustomHTTPHandler, directory=temp_dir)
            self.httpd = _ThreadingHTTPServer(("", self.port), handler)

            self.server_thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
            self.server_thread.start()

            self.generate_html_file()
            url = f"http://localhost:{self.port}/{os.path.basename(self.html_path)}"
            webbrowser.open(url)

            if AMAP_SECURITY_CODE:
                self.status_label.config(text=f"✅ 服务器已启动 | 端口: {self.port}", fg='green')
            else:
                self.status_label.config(
                    text=f"⚠️ 服务已启动(端口: {self.port})，但未填写 AMAP_SECURITY_CODE；"
                         f"2021-12-02 后申请的Key可能需要安全密钥",
                    fg='#B26A00',
                )
            self.start_btn.config(text="服务器运行中...", state=tk.DISABLED)
            self.reopen_btn.config(state=tk.NORMAL)

        except Exception as e:
            messagebox.showerror("错误", f"启动服务器失败: {e}")

    def reopen_browser(self):
        """重新打开浏览器。"""
        if self.port and self.html_path:
            url = f"http://localhost:{self.port}/{os.path.basename(self.html_path)}"
            webbrowser.open(url)
            self.status_label.config(text=f"✅ 已重新打开浏览器 | 端口: {self.port}", fg='green')
            self.root.after(3000, lambda: self.status_label.config(
                text=f"✅ 服务器运行中 | 端口: {self.port}", fg='green'))

    def on_close(self):
        """关闭程序时的清理工作。"""
        if self.httpd:
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
        try:
            if self.html_path and os.path.exists(self.html_path):
                os.unlink(self.html_path)
        except OSError:
            pass
        self.root.destroy()

    def run(self):
        """运行应用程序。"""
        self.root.mainloop()
