"""
================================================================================
 puzzle_logic.py — 数码问题核心逻辑
================================================================================
包含与 N 数码问题本身相关的所有业务逻辑：
    - 逆序数计算（判断解的存在性）
    - 有解初始状态生成器
    - 标准目标状态定义
================================================================================
"""

import random
import math
from typing import List, Optional, Tuple


# ==============================================================================
# 逆序数计算与可解性判断
# ==============================================================================

def count_inversions(board: List[int]) -> int:
    """
    计算棋盘状态的逆序数（忽略空格 0）。

    逆序数定义：在一个排列中，所有数字对 (i, j) 满足 i > j
    且 i 出现在 j 前面的对数。

    参数:
        board : 一维棋盘数组

    返回:
        inversions : 逆序数
    """
    inversions = 0
    tiles = [v for v in board if v != 0]  # 移除空格，仅考虑数字
    for i in range(len(tiles)):
        for j in range(i + 1, len(tiles)):
            if tiles[i] > tiles[j]:
                inversions += 1
    return inversions


def is_solvable(board: List[int], goal_board: List[int]) -> bool:
    """
    判断 N 数码问题是否有解。

    规则概述（基于逆序数）：
        - 奇数边长棋盘（如 3×3 八数码）：
          初始状态与目标状态的逆序数奇偶性必须相同。
        - 偶数边长棋盘（如 4×4 十五数码）：
          需要同时考虑逆序数奇偶性和空格行位置（从底部数）的奇偶性。

    参数:
        board      : 初始状态棋盘
        goal_board : 目标状态棋盘

    返回:
        True 表示有解，False 表示无解。
    """
    n = int(math.sqrt(len(board)))  # 棋盘边长
    inv_init = count_inversions(board)
    inv_goal = count_inversions(goal_board)

    if n % 2 == 1:
        # 奇数边长：逆序数奇偶性必须一致
        return (inv_init % 2) == (inv_goal % 2)
    else:
        # 偶数边长：还需考虑空格所在行（从底部数）的奇偶性
        def blank_row_from_bottom(b: List[int]) -> int:
            zero_idx = b.index(0)
            row_from_top = zero_idx // n
            return n - row_from_top  # 从底部数起

        row_init = blank_row_from_bottom(board)
        row_goal = blank_row_from_bottom(goal_board)

        # 逆序数奇偶性相同，或者空格行奇偶性不同，则有解
        return (inv_init % 2) == (inv_goal % 2) or \
               (row_init % 2) != (row_goal % 2)


# ==============================================================================
# 初始状态生成器
# ==============================================================================

def generate_solvable_state(n: int, target_steps: int = 20,
                            goal_board: Optional[List[int]] = None) -> List[int]:
    """
    从目标状态开始，执行 target_steps 次随机反向移动，
    生成一个**保证有解**的初始状态。

    原理：从目标态出发做反向移动，得到的任何状态一定可达目标态。

    参数:
        n             : 棋盘边长（3 或 4）
        target_steps  : 想要的反向移动步数（控制搜索难度）
                        - 8数码 建议值: 20~30
                        - 15数码 建议值: 15~25（避免运行时间过长）
        goal_board    : 目标状态棋盘（None 则使用标准目标状态）

    返回:
        solvable_board : 保证有解的初始棋盘
    """
    if goal_board is None:
        goal_board = get_standard_goal_board(n)

    board = goal_board[:]
    zero_pos = board.index(0)
    last_move: Optional[str] = None  # 避免上一步的撤销移动

    steps = 0
    max_attempts = target_steps * 3
    attempts = 0

    # 可用的移动方向定义
    # 每个方向: (方向名, 空格索引偏移量)
    move_defs = {
        'up':    -n,
        'down':   n,
        'left':  -1,
        'right':  1,
    }
    reverse_map = {
        'up': 'down', 'down': 'up',
        'left': 'right', 'right': 'left',
    }

    while steps < target_steps and attempts < max_attempts:
        attempts += 1
        row, col = divmod(zero_pos, n)

        # 根据空格位置确定合法的物理移动方向
        possible_dirs = []
        if row > 0:       possible_dirs.append('up')
        if row < n - 1:   possible_dirs.append('down')
        if col > 0:       possible_dirs.append('left')
        if col < n - 1:   possible_dirs.append('right')

        # 过滤掉「撤销上一步」的移动
        valid_dirs = [d for d in possible_dirs
                      if last_move is None or d != reverse_map[last_move]]

        if not valid_dirs:
            break  # 所有移动都是反悔移动（极端情况，极少发生）

        chosen_dir = random.choice(valid_dirs)
        delta = move_defs[chosen_dir]
        new_pos = zero_pos + delta

        # 执行交换
        board[zero_pos], board[new_pos] = board[new_pos], board[zero_pos]
        zero_pos = new_pos
        last_move = chosen_dir
        steps += 1

    return board


# ==============================================================================
# 标准目标状态定义
# ==============================================================================

def get_standard_goal_board(n: int) -> List[int]:
    """
    返回标准目标状态：数字 1 ~ (n²-1) 按行排列，最后一个位置为空格 (0)。

    例如 n=3: [1, 2, 3, 4, 5, 6, 7, 8, 0]
         n=4: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 0]

    参数:
        n : 棋盘边长

    返回:
        goal_board : 标准目标棋盘
    """
    return list(range(1, n * n)) + [0]
