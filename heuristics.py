"""
================================================================================
 heuristics.py — 启发函数库
================================================================================
专门存放 N 数码问题的各种启发函数（Heuristic Functions），
方便求解器和 GUI 调用时进行切换。

当前包含的启发函数：
    - h_misplaced(board, goal_board) : 不在位数（错码数）
    - h_manhattan(board, goal_board) : 曼哈顿距离之和
    - h_zero(board, goal_board)      : 恒为 0（退化为广度优先搜索 BFS）
================================================================================
"""

import math
from typing import List, Dict, Tuple


def h_misplaced(board: List[int], goal_board: List[int]) -> int:
    """
    h1(n): 不在位数的节点数（错码数）。

    统计当前状态中，位置与目标状态不同的数字个数。
    空格（0）不计入统计。

    参数:
        board      : 当前棋盘状态（一维数组）
        goal_board : 目标棋盘状态（一维数组）

    返回:
        misplaced_count : 不在正确位置上的数字数量
    """
    return sum(1 for i in range(len(board))
               if board[i] != 0 and board[i] != goal_board[i])


def h_manhattan(board: List[int], goal_board: List[int]) -> int:
    """
    h2(n): 所有节点到目标位置的曼哈顿距离之和（Manhattan Distance）。

    对于每个非空格数字，计算它在当前棋盘位置到目标位置的
    曼哈顿距离（|dx| + |dy|），然后求和。

    参数:
        board      : 当前棋盘状态（一维数组）
        goal_board : 目标棋盘状态（一维数组）

    返回:
        total_distance : 所有数字的曼哈顿距离总和
    """
    n = int(math.sqrt(len(board)))

    # 建立目标位置映射表: {数字: (行, 列)}
    goal_pos: Dict[int, Tuple[int, int]] = {}
    for i, val in enumerate(goal_board):
        if val != 0:  # 空格不参与计算
            goal_pos[val] = divmod(i, n)

    total_distance = 0
    for i, val in enumerate(board):
        if val != 0:
            row, col = divmod(i, n)
            goal_row, goal_col = goal_pos[val]
            total_distance += abs(row - goal_row) + abs(col - goal_col)

    return total_distance


def h_zero(board: List[int], goal_board: List[int]) -> int:
    """
    h3(n) = 0: 退化为广度优先搜索（BFS）。

    估价函数 f(n) = g(n) + 0 = g(n)，
    此时 A* 算法完全丧失启发式信息，
    搜索行为等同于 Dijkstra 算法 / 广度优先搜索。

    参数:
        board      : 当前棋盘状态（一维数组，未使用）
        goal_board : 目标棋盘状态（一维数组，未使用）

    返回:
        0 : 恒为零
    """
    return 0


# ==============================================================================
# 启发函数注册表
# ==============================================================================
# 格式: {策略键: (函数引用, 显示名称)}
# 方便外部模块按需遍历或切换启发函数。
HEURISTICS_REGISTRY = {
    "h3_bfs":       (h_zero,       "BFS (h=0)"),
    "h1_misplaced": (h_misplaced,  "A* (h1: 不在位数)"),
    "h2_manhattan": (h_manhattan,  "A* (h2: 曼哈顿距离)"),
}
