"""
================================================================================
 gui_app.py — N 数码难题求解器 GUI 界面
================================================================================
基于 Tkinter 构建的图形界面，提供：
    1. 参数设置：8数码/15数码选择，启发函数选择，随机生成/手动输入
    2. 求解运算（异步线程，界面不卡死）
    3. 结果显示：最优步数、扩展结点数、生成结点数、运行时间
    4. 动态演示：上一步/下一步查看求解路径

使用方法：
    python gui_app.py
================================================================================
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import random
import math
from typing import List, Optional

from state import State
from heuristics import HEURISTICS_REGISTRY
from puzzle_logic import generate_solvable_state, is_solvable, get_standard_goal_board
from solver import PuzzleSolver


# ==============================================================================
# 颜色与样式常量
# ==============================================================================
COLOR_TILE_NORMAL   = "#FFF3E0"   # 数字方块底色（暖橙色）
COLOR_TILE_EMPTY    = "#ECEFF1"   # 空格方块颜色（冷灰）
COLOR_TILE_BORDER   = "#BF8F4B"   # 方块边框（古铜色）
COLOR_BG            = "#F5F5F5"   # 窗口背景色
COLOR_ACCENT        = "#FF8F00"   # 强调色
COLOR_TEXT_DARK     = "#37474F"   # 深色文字
COLOR_TEXT_LIGHT    = "#FFFFFF"   # 浅色文字
COLOR_GOAL_HIGHLIGHT= "#C8E6C9"   # 目标状态高亮（淡绿）

FONT_TITLE    = ("Microsoft YaHei", 16, "bold")
FONT_LABEL    = ("Microsoft YaHei", 11)
FONT_TILE     = ("Microsoft YaHei", 20, "bold")
FONT_TILE_SM  = ("Microsoft YaHei", 16, "bold")
FONT_STAT     = ("Consolas", 12)
FONT_BUTTON   = ("Microsoft YaHei", 11)


# ==============================================================================
# N 数码 GUI 主应用类
# ==============================================================================

class NPuzzleGUI:
    """
    N 数码难题求解器 GUI 主窗口。
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("N 数码难题求解器 — A* 搜索算法")
        self.root.geometry("820x780")
        self.root.resizable(False, False)
        self.root.configure(bg=COLOR_BG)

        # ---- 内部状态变量 ----------------------------------------------------
        self.n: int = 3                     # 当前棋盘边长（默认8数码）
        self.current_board: List[int] = []  # 当前显示的棋盘
        self.goal_board: List[int] = []     # 目标棋盘
        self.solution_path: List[State] = []    # 求解路径
        self.current_step: int = 0          # 当前展示到路径的哪一步
        self.solving: bool = False          # 是否正在求解
        self.result_data: Optional[dict] = None  # 求解结果

        # ---- 构建界面 --------------------------------------------------------
        self._build_widgets()

        # ---- 初始化默认状态 --------------------------------------------------
        self._generate_initial_state()

    # ==========================================================================
    # 界面构建
    # ==========================================================================

    def _build_widgets(self):
        """构建所有界面组件。"""
        self._build_header()
        self._build_control_panel()
        self._build_board_area()
        self._build_stats_area()
        self._build_nav_area()

    def _build_header(self):
        """标题栏。"""
        header = tk.Frame(self.root, bg=COLOR_ACCENT, height=60)
        header.pack(fill=tk.X, side=tk.TOP)
        header.pack_propagate(False)

        tk.Label(header, text="N 数码难题求解器",
                 font=FONT_TITLE, fg=COLOR_TEXT_LIGHT,
                 bg=COLOR_ACCENT).pack(expand=True, pady=10)

    def _build_control_panel(self):
        """参数设置面板（模式选择、启发函数、随机/输入、求解按钮）。"""
        panel = tk.Frame(self.root, bg=COLOR_BG, padx=20, pady=12)
        panel.pack(fill=tk.X, side=tk.TOP)

        # ---- 第1行：模式 + 启发函数 ------------------------------------------
        row1 = tk.Frame(panel, bg=COLOR_BG)
        row1.pack(fill=tk.X, pady=4)

        # 数码模式
        tk.Label(row1, text="数码模式:", font=FONT_LABEL,
                 bg=COLOR_BG).pack(side=tk.LEFT, padx=(0, 8))
        self.mode_var = tk.StringVar(value="8数码")
        mode_menu = ttk.Combobox(row1, textvariable=self.mode_var,
                                 values=["8数码", "15数码"],
                                 state="readonly", width=10, font=FONT_LABEL)
        mode_menu.pack(side=tk.LEFT, padx=(0, 20))
        mode_menu.bind("<<ComboboxSelected>>", self._on_mode_change)

        # 启发函数
        tk.Label(row1, text="启发函数:", font=FONT_LABEL,
                 bg=COLOR_BG).pack(side=tk.LEFT, padx=(0, 8))
        self.heuristic_var = tk.StringVar(value="A* (h2: 曼哈顿距离)")
        heur_values = [v[1] for v in HEURISTICS_REGISTRY.values()]
        heur_menu = ttk.Combobox(row1, textvariable=self.heuristic_var,
                                 values=heur_values,
                                 state="readonly", width=24, font=FONT_LABEL)
        heur_menu.pack(side=tk.LEFT)

        # ---- 第2行：随机生成 + 手动输入 + 求解按钮 ----------------------------
        row2 = tk.Frame(panel, bg=COLOR_BG)
        row2.pack(fill=tk.X, pady=6)

        # 随机生成
        self.btn_random = tk.Button(row2, text="🎲 随机生成",
                                    font=FONT_BUTTON,
                                    bg="#FFF8E1", fg=COLOR_TEXT_DARK,
                                    relief=tk.RAISED, padx=12, pady=4,
                                    command=self._generate_initial_state)
        self.btn_random.pack(side=tk.LEFT, padx=(0, 10))

        # 手动输入
        tk.Label(row2, text="手动输入(逗号分隔):", font=FONT_LABEL,
                 bg=COLOR_BG).pack(side=tk.LEFT, padx=(0, 6))
        self.input_var = tk.StringVar()
        self.input_entry = tk.Entry(row2, textvariable=self.input_var,
                                    font=("Consolas", 10), width=30)
        self.input_entry.pack(side=tk.LEFT, padx=(0, 6))
        self.btn_apply = tk.Button(row2, text="应用",
                                   font=FONT_BUTTON,
                                   bg="#E3F2FD", fg=COLOR_TEXT_DARK,
                                   relief=tk.RAISED, padx=8, pady=2,
                                   command=self._apply_manual_input)
        self.btn_apply.pack(side=tk.LEFT, padx=(0, 10))

        # 求解按钮
        self.btn_solve = tk.Button(row2, text="🚀 开始求解",
                                   font=("Microsoft YaHei", 12, "bold"),
                                   bg="#FF8F00", fg="white",
                                   relief=tk.RAISED, padx=20, pady=6,
                                   command=self._start_solve)
        self.btn_solve.pack(side=tk.RIGHT, padx=(0, 0))

    def _build_board_area(self):
        """棋盘展示区（3×3 或 4×4 网格）。"""
        board_frame = tk.Frame(self.root, bg=COLOR_TILE_BORDER, padx=4, pady=4)
        board_frame.pack(pady=12)

        # 容器的内容由 _refresh_board 动态填充
        self.board_container = tk.Frame(board_frame, bg=COLOR_BG)
        self.board_container.pack()

        # 初始占位
        self.tile_frames: List[List[tk.Frame]] = []
        self.tile_labels: List[List[tk.Label]] = []

    def _build_stats_area(self):
        """统计信息展示区。"""
        stats_frame = tk.Frame(self.root, bg=COLOR_BG, padx=20, pady=8)
        stats_frame.pack(fill=tk.X, side=tk.TOP)

        # 四个统计卡片
        self.stats = {}
        cards = [
            ("steps",  "最优步数",  "—"),
            ("expanded", "扩展结点数", "—"),
            ("generated","生成结点数", "—"),
            ("time",    "运行时间(秒)", "—"),
        ]

        cards_frame = tk.Frame(stats_frame, bg=COLOR_BG)
        cards_frame.pack()

        for idx, (key, label, default) in enumerate(cards):
            card = tk.Frame(cards_frame, bg="white", relief=tk.RIDGE,
                            bd=1, padx=16, pady=6, highlightbackground=COLOR_TILE_BORDER)
            card.pack(side=tk.LEFT, padx=8, fill=tk.X, expand=True)

            tk.Label(card, text=label, font=("Microsoft YaHei", 9),
                     fg="#888888", bg="white").pack()
            value_label = tk.Label(card, text=default,
                                   font=("Consolas", 14, "bold"),
                                   fg=COLOR_TEXT_DARK, bg="white")
            value_label.pack(pady=(0, 2))
            self.stats[key] = value_label

    def _build_nav_area(self):
        """路径导航按钮区（上一步 / 下一步）。"""
        nav_frame = tk.Frame(self.root, bg=COLOR_BG, pady=6)
        nav_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.btn_prev = tk.Button(nav_frame, text="◀ 上一步",
                                  font=FONT_BUTTON,
                                  bg="#E0E0E0", fg=COLOR_TEXT_DARK,
                                  padx=20, pady=6, state=tk.DISABLED,
                                  command=self._prev_step)
        self.btn_prev.pack(side=tk.LEFT, padx=(20, 10))

        self.step_label = tk.Label(nav_frame, text="",
                                   font=("Microsoft YaHei", 11),
                                   bg=COLOR_BG, fg=COLOR_TEXT_DARK,
                                   width=20)
        self.step_label.pack(side=tk.LEFT, padx=10)

        self.btn_next = tk.Button(nav_frame, text="下一步 ▶",
                                  font=FONT_BUTTON,
                                  bg="#E0E0E0", fg=COLOR_TEXT_DARK,
                                  padx=20, pady=6, state=tk.DISABLED,
                                  command=self._next_step)
        self.btn_next.pack(side=tk.LEFT, padx=(10, 20))

        # 进度条（求解时显示进度）
        self.progress = ttk.Progressbar(nav_frame, mode='indeterminate',
                                        length=200)
        self.progress.pack(side=tk.RIGHT, padx=(20, 20))

    # ==========================================================================
    # 棋盘渲染
    # ==========================================================================

    def _refresh_board(self, board: Optional[List[int]] = None):
        """
        在 GUI 上渲染棋盘网格。

        参数:
            board : 要显示的棋盘（None 则重绘当前棋盘）
        """
        if board is not None:
            self.current_board = board[:]

        n = self.n
        tile_size = 100 if n == 3 else 75
        font = FONT_TILE if n == 3 else FONT_TILE_SM

        # 清空容器
        for widget in self.board_container.winfo_children():
            widget.destroy()

        self.tile_frames = []
        self.tile_labels = []

        # 计算容器总大小，确保中心对齐
        total_size = n * tile_size + (n - 1) * 4
        container = tk.Frame(self.board_container, width=total_size,
                             height=total_size, bg=COLOR_BG)
        container.pack()
        container.pack_propagate(False)

        for r in range(n):
            row_frames = []
            row_labels = []
            for c in range(n):
                idx = r * n + c
                value = self.current_board[idx]

                # 方块框架
                cell = tk.Frame(container, width=tile_size, height=tile_size,
                                bg=COLOR_TILE_EMPTY if value == 0 else COLOR_TILE_NORMAL,
                                relief=tk.RAISED, bd=2,
                                highlightbackground=COLOR_TILE_BORDER,
                                highlightthickness=1)
                cell.place(x=c * (tile_size + 4), y=r * (tile_size + 4))
                cell.pack_propagate(False)

                # 数字标签
                text = "" if value == 0 else str(value)
                label = tk.Label(cell, text=text, font=font,
                                 fg=COLOR_TEXT_DARK,
                                 bg=COLOR_TILE_EMPTY if value == 0 else COLOR_TILE_NORMAL)
                label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

                row_frames.append(cell)
                row_labels.append(label)

            self.tile_frames.append(row_frames)
            self.tile_labels.append(row_labels)

    def _update_stats(self, result: dict):
        """
        更新统计信息显示。

        参数:
            result : solve() 返回的字典
        """
        if result['solved']:
            self.stats['steps'].config(text=str(result['steps']))
            self.stats['expanded'].config(text=str(result['expanded']))
            self.stats['generated'].config(text=str(result['generated']))
            self.stats['time'].config(text=f"{result['time']:.4f}")
        else:
            self.stats['steps'].config(text="无解")
            self.stats['expanded'].config(text="—")
            self.stats['generated'].config(text="—")
            self.stats['time'].config(text="—")

    # ==========================================================================
    # 事件处理
    # ==========================================================================

    def _on_mode_change(self, event=None):
        """切换 8数码 / 15数码 模式。"""
        mode = self.mode_var.get()
        self.n = 4 if mode == "15数码" else 3
        self._generate_initial_state()
        self._clear_result()
        self._disable_nav()

    def _generate_initial_state(self):
        """随机生成一个有解的初始状态。"""
        n = self.n

        # 对于 8 数码使用指定目标，15 数码使用标准目标
        if n == 3:
            self.goal_board = [1, 2, 3, 8, 0, 4, 7, 6, 5]
        else:
            self.goal_board = get_standard_goal_board(4)

        # 生成有解初始状态
        target_steps = 25 if n == 3 else 22
        board = generate_solvable_state(n, target_steps=target_steps,
                                        goal_board=self.goal_board)
        while not is_solvable(board, self.goal_board):
            board = generate_solvable_state(n, target_steps=target_steps,
                                            goal_board=self.goal_board)

        self.current_board = board[:]
        self.solution_path = []
        self.current_step = 0
        self.result_data = None

        self._refresh_board()
        self._clear_result()
        self._disable_nav()

    def _apply_manual_input(self):
        """
        应用手动输入的初始状态。
        输入格式示例：1,2,3,4,0,5,6,7,8 或 1 2 3 4 0 5 6 7 8
        """
        raw = self.input_var.get().strip()
        if not raw:
            messagebox.showwarning("提示", "请输入棋盘初始状态，数字用逗号或空格分隔。")
            return

        # 解析输入
        try:
            # 支持逗号、空格、混合分隔
            import re
            numbers = [int(x) for x in re.split(r'[,\s]+', raw) if x.strip() != '']
        except ValueError:
            messagebox.showerror("输入错误", "输入包含非数字字符，请检查。")
            return

        n = self.n
        expected_len = n * n
        if len(numbers) != expected_len:
            messagebox.showerror("输入错误",
                                 f"当前模式需要 {expected_len} 个数字（{n}x{n} 棋盘），"
                                 f"但收到了 {len(numbers)} 个。")
            return

        if set(numbers) != set(range(n * n)):
            messagebox.showerror("输入错误",
                                 f"数字必须包含 0~{n*n-1} 各恰好一次。")
            return

        # 构建目标状态
        if n == 3:
            goal = [1, 2, 3, 8, 0, 4, 7, 6, 5]
        else:
            goal = get_standard_goal_board(4)

        if not is_solvable(numbers, goal):
            messagebox.showerror("无解", "输入的初始状态无解，请换一个初始状态。")
            return

        self.goal_board = goal
        self.current_board = numbers[:]
        self.solution_path = []
        self.current_step = 0
        self.result_data = None

        self._refresh_board()
        self._clear_result()
        self._disable_nav()

    def _start_solve(self):
        """启动求解（异步线程）。"""
        if self.solving:
            return

        if not self.current_board:
            messagebox.showwarning("提示", "请先设置初始状态。")
            return

        # 获取选中的启发函数
        heur_name = self.heuristic_var.get()
        # 从注册表中查找对应的函数
        h_func = None
        h_display_name = ""
        for key, (func, display_name) in HEURISTICS_REGISTRY.items():
            if display_name == heur_name:
                h_func = func
                h_display_name = display_name
                break

        if h_func is None:
            messagebox.showerror("错误", f"未找到启发函数: {heur_name}")
            return

        # 禁用按钮，显示进度
        self.solving = True
        self.btn_solve.config(state=tk.DISABLED, text="⏳ 求解中...")
        self.btn_random.config(state=tk.DISABLED)
        self.btn_apply.config(state=tk.DISABLED)
        self.progress.start(15)

        # 在后台线程中执行求解
        threading.Thread(target=self._solve_worker,
                         args=(h_func, h_display_name),
                         daemon=True).start()

    def _solve_worker(self, heuristic_func, display_name: str):
        """
        在后台线程中执行 A* 搜索。

        参数:
            heuristic_func : 启发函数
            display_name   : 显示名称（用于回调）
        """
        try:
            solver = PuzzleSolver(self.current_board, self.goal_board)
            result = solver.solve(heuristic_func)
            result['heuristic_name'] = display_name

            # 完成后回到主线程更新界面
            self.root.after(0, self._on_solve_complete, result)

        except Exception as e:
            self.root.after(0, self._on_solve_error, str(e))

    def _on_solve_complete(self, result: dict):
        """求解完成后在主线程中更新界面。"""
        self.solving = False
        self.progress.stop()
        self.btn_solve.config(state=tk.NORMAL, text="🚀 开始求解")
        self.btn_random.config(state=tk.NORMAL)
        self.btn_apply.config(state=tk.NORMAL)

        self.result_data = result
        self._update_stats(result)

        if result['solved']:
            self.solution_path = result['path']
            self.current_step = 0
            self._refresh_board(self.solution_path[0].board)
            self._enable_nav()
            # 更新步数标签
            total = len(self.solution_path) - 1
            self.step_label.config(text=f"步骤 0 / {total} (初始态)")
        else:
            self.solution_path = []
            self._disable_nav()
            messagebox.showinfo("求解结果", "该状态无解。")

        # 提示完成
        messagebox.showinfo("求解完成",
                            f"使用 {result['heuristic_name']} 求解完成！\n\n"
                            f"最优步数: {result['steps']}\n"
                            f"扩展结点: {result['expanded']}\n"
                            f"生成结点: {result['generated']}\n"
                            f"运行时间: {result['time']:.4f} 秒")

    def _on_solve_error(self, error_msg: str):
        """求解出错时处理。"""
        self.solving = False
        self.progress.stop()
        self.btn_solve.config(state=tk.NORMAL, text="🚀 开始求解")
        self.btn_random.config(state=tk.NORMAL)
        self.btn_apply.config(state=tk.NORMAL)
        messagebox.showerror("求解错误", f"求解过程中出现错误:\n{error_msg}")

    # ==========================================================================
    # 路径导航
    # ==========================================================================

    def _enable_nav(self):
        """启用导航按钮。"""
        self.btn_prev.config(state=tk.NORMAL)
        self.btn_next.config(state=tk.NORMAL)
        self._update_nav_buttons()

    def _disable_nav(self):
        """禁用导航按钮。"""
        self.btn_prev.config(state=tk.DISABLED)
        self.btn_next.config(state=tk.DISABLED)
        self.step_label.config(text="")

    def _prev_step(self):
        """上一步。"""
        if self.current_step > 0 and self.solution_path:
            self.current_step -= 1
            board = self.solution_path[self.current_step].board
            self._refresh_board(board)
            self._update_nav_buttons()

    def _next_step(self):
        """下一步。"""
        if self.current_step < len(self.solution_path) - 1 and self.solution_path:
            self.current_step += 1
            board = self.solution_path[self.current_step].board
            self._refresh_board(board)
            self._update_nav_buttons()

    def _update_nav_buttons(self):
        """更新导航按钮的启用/禁用状态。"""
        total = len(self.solution_path) - 1
        self.btn_prev.config(state=tk.NORMAL if self.current_step > 0 else tk.DISABLED)
        self.btn_next.config(state=tk.NORMAL if self.current_step < total else tk.DISABLED)

        if self.current_step == 0:
            self.step_label.config(text=f"步骤 0 / {total} (初始态)")
        elif self.current_step == total:
            self.step_label.config(text=f"步骤 {total} / {total} (目标态 ✓)")
        else:
            self.step_label.config(text=f"步骤 {self.current_step} / {total}")

    def _clear_result(self):
        """清空统计结果。"""
        for key in self.stats:
            self.stats[key].config(text="—")


# ==============================================================================
# 程序入口
# ==============================================================================

def main():
    """启动 GUI 应用程序。"""
    root = tk.Tk()
    app = NPuzzleGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
