"""
================================================================================
 state.py — 状态结点类 State
================================================================================
表示 N 数码问题中的一个搜索状态结点，负责存储：
    - 棋盘数据（一维数组）
    - 搜索代价（g, h, f）
    - 父节点指针（用于回溯最优解路径）
    - 空格位置缓存
并提供邻居生成、路径回溯、判重等基础功能。
================================================================================
"""

import math
from typing import List, Optional, Set


class State:
    """
    N 数码问题的状态结点。

    属性:
        board    : List[int]       — 一维数组表示棋盘，0 代表空格
        n        : int             — 棋盘边长（3 或 4）
        g        : int             — 从起始状态到当前状态的实际代价（步数）
        h        : int             — 启发式估计值
        f        : int             — 估价函数值 f = g + h
        parent   : Optional[State] — 父状态指针，用于回溯解路径
        zero_pos : int             — 空格（0）所在的索引位置（缓存提升性能）
    """

    def __init__(self, board: List[int], g: int = 0, h: int = 0,
                 parent: Optional['State'] = None):
        """
        初始化一个状态结点。

        参数:
            board  : 棋盘一维数组
            g      : 已走步数
            h      : 启发式估计值
            parent : 父状态结点
        """
        self.board = board[:]                     # 深拷贝，避免共享引用
        self.n = int(math.sqrt(len(board)))       # 计算边长
        self.g = g
        self.h = h
        self.f = g + h
        self.parent = parent
        self.zero_pos = board.index(0)            # 缓存空格位置

    # ------------------------------------------------------------------
    # 比较与哈希（用于优先队列和集合判重）
    # ------------------------------------------------------------------

    def __lt__(self, other: 'State') -> bool:
        """
        比较两个状态的优先级（用于优先队列排序）。
        优先比较 f 值，f 相同时比较 h 值（提高搜索稳定性）。
        """
        if self.f != other.f:
            return self.f < other.f
        return self.h < other.h

    def __eq__(self, other: object) -> bool:
        """两个状态相等当且仅当棋盘数据完全相同。"""
        if not isinstance(other, State):
            return False
        return self.board == other.board

    def __hash__(self) -> int:
        """以棋盘元组作为哈希值，用于集合 O(1) 判重。"""
        return hash(tuple(self.board))

    # ------------------------------------------------------------------
    # 可视化
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        """以二维矩阵文本形式输出当前棋盘。"""
        lines = []
        for i in range(self.n):
            row = self.board[i * self.n:(i + 1) * self.n]
            lines.append("  ".join(f"{v:2d}" if v != 0 else "  " for v in row))
        return "\n".join(lines)

    # ------------------------------------------------------------------
    # 核心功能方法
    # ------------------------------------------------------------------

    def is_goal(self, goal_board: List[int]) -> bool:
        """
        判断当前状态是否为目标状态。

        参数:
            goal_board : 目标棋盘

        返回:
            True 表示已达目标，False 表示未达目标。
        """
        return self.board == goal_board

    def get_neighbors(self) -> List['State']:
        """
        根据空格位置生成所有合法邻居状态。
        移动方向：上、下、左、右（各方向合法时）。

        返回:
            neighbors : 邻居 State 对象列表（g 值已自动 +1）
        """
        n = self.n
        row, col = divmod(self.zero_pos, n)
        neighbors = []

        # 四个方向: (行偏移, 列偏移)
        directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]

        for dr, dc in directions:
            new_row, new_col = row + dr, col + dc
            if 0 <= new_row < n and 0 <= new_col < n:
                new_pos = new_row * n + new_col
                new_board = self.board[:]
                # 交换空格与相邻数字
                new_board[self.zero_pos], new_board[new_pos] = \
                    new_board[new_pos], new_board[self.zero_pos]
                neighbors.append(State(new_board, g=self.g + 1, parent=self))

        return neighbors

    def get_path(self) -> List['State']:
        """
        回溯父指针链，获取从初始状态到当前状态的完整路径。

        返回:
            path : 按时间顺序排列的 State 列表（第 0 项为初始状态）
        """
        path = []
        current = self
        while current is not None:
            path.append(current)
            current = current.parent
        path.reverse()
        return path


# ==============================================================================
# 工具函数：将棋盘以网格形式打印到终端
# ==============================================================================

def print_board_as_grid(board: List[int], n: int) -> None:
    """
    将一维棋盘以 n×n 网格形式打印到终端（空格显示为空白）。

    参数:
        board : 一维棋盘数组
        n     : 棋盘边长
    """
    for i in range(n):
        row = board[i * n:(i + 1) * n]
        print("    " + "  ".join(f"{v:2d}" if v != 0 else "  " for v in row))
