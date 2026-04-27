"""
================================================================================
 solver.py — A* 搜索求解器
================================================================================
提供通用的 A* 搜索算法框架，能够接受不同的初始状态和启发函数，
并返回搜索结果（最优解路径、扩展结点数、生成结点数、运行时间）。

核心类：
    - PuzzleSolver : N 数码问题求解器
================================================================================
"""

import time
from heapq import heappush, heappop
from typing import Callable, List, Optional, Set

from state import State
from puzzle_logic import is_solvable


class PuzzleSolver:
    """
    N 数码问题的 A* 搜索求解器。

    封装了 A* 算法的完整搜索流程，支持：
        1. 传入任意启发函数
        2. 严格统计扩展结点数、生成结点数、运行时间
        3. 返回最优解路径
    """

    def __init__(self, initial_board: List[int], goal_board: List[int]):
        """
        初始化求解器。

        参数:
            initial_board : 初始状态棋盘（一维数组）
            goal_board    : 目标状态棋盘（一维数组）
        """
        self.initial_board = initial_board[:]
        self.goal_board = goal_board[:]
        self.n = int(len(initial_board) ** 0.5)  # 棋盘边长
        self.size = len(initial_board)

    def solve(self, heuristic_func: Callable[[List[int], List[int]], int]) -> dict:
        """
        使用指定的启发函数执行 A* 搜索。

        参数:
            heuristic_func : 启发函数
                签名为 func(board: List[int], goal_board: List[int]) -> int

        返回:
            result : dict，包含以下字段：

            ============== ========= ==========================================
            字段名          类型       说明
            ============== ========= ==========================================
            solved          bool      是否找到解
            steps           int       最优解步数（-1 表示无解）
            path            list      状态路径（State 对象列表）
            expanded        int       扩展结点数
            generated       int       生成结点数
            time            float     运行时间（秒）
            max_f           int       搜索中最大的 f 值（诊断用）
            ============== ========= ==========================================

        使用说明：
            - expanded  : 从 OPEN 表取出并扩展（生成子节点）的结点数
            - generated : 所有被创建并加入 OPEN 或 CLOSED 的结点总数
            - 无解时 steps = -1，path 为空列表
        """
        start_time = time.perf_counter()

        # --- 无解快速返回 ------------------------------------------------
        if not is_solvable(self.initial_board, self.goal_board):
            elapsed = time.perf_counter() - start_time
            return {
                'solved': False,
                'steps': -1,
                'path': [],
                'expanded': 0,
                'generated': 0,
                'time': elapsed,
                'max_f': 0,
            }

        # --- 初始化 -------------------------------------------------------
        init_h = heuristic_func(self.initial_board, self.goal_board)
        init_state = State(self.initial_board, g=0, h=init_h)

        # 优先队列（最小堆），按 f 值排序
        open_heap: List = []
        heappush(open_heap, (init_state.f, id(init_state), init_state))

        # OPEN 表和 CLOSED 表（用 Set 实现 O(1) 判重）
        open_set: Set[State] = {init_state}
        closed_set: Set[State] = set()

        generated = 1   # 初始状态已生成
        expanded = 0
        max_f = init_state.f

        # --- A* 主循环 ---------------------------------------------------
        while open_heap:
            # 从 OPEN 表取出 f 值最小的结点
            _, _, current_state = heappop(open_heap)
            open_set.discard(current_state)

            # 如果已被扩展过，则跳过（懒惰删除策略）
            if current_state in closed_set:
                continue

            # 目标测试
            if current_state.is_goal(self.goal_board):
                elapsed = time.perf_counter() - start_time
                path = current_state.get_path()
                return {
                    'solved': True,
                    'steps': current_state.g,
                    'path': path,
                    'expanded': expanded,
                    'generated': generated,
                    'time': elapsed,
                    'max_f': max_f,
                }

            # 加入 CLOSED 表并计数扩展
            closed_set.add(current_state)
            expanded += 1

            # 扩展当前结点：生成所有合法邻居
            for neighbor in current_state.get_neighbors():
                # 计算启发值
                neighbor.h = heuristic_func(neighbor.board, self.goal_board)
                neighbor.f = neighbor.g + neighbor.h

                # CLOSED 表跳过
                if neighbor in closed_set:
                    continue

                # OPEN 表跳过（新状态的 g >= 旧状态的 g，无需更新）
                if neighbor in open_set:
                    continue

                # 加入 OPEN 表
                heappush(open_heap, (neighbor.f, id(neighbor), neighbor))
                open_set.add(neighbor)
                generated += 1
                max_f = max(max_f, neighbor.f)

        # --- OPEN 表已空，搜索失败 ----------------------------------------
        elapsed = time.perf_counter() - start_time
        return {
            'solved': False,
            'steps': -1,
            'path': [],
            'expanded': expanded,
            'generated': generated,
            'time': elapsed,
            'max_f': max_f,
        }
