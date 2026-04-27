"""
================================================================================
 main_console.py — 控制台实验入口
================================================================================
作为程序的测试入口，执行两个实验：

实验一：8数码问题
    - 目标状态: [1, 2, 3, 8, 0, 4, 7, 6, 5]
    - 随机生成有解初始状态
    - 分别运行 BFS (h=0)、A* (h1 不在位数)、A* (h2 曼哈顿距离)

实验二：15数码问题
    - 目标状态: [1, 2, 3, ..., 15, 0]（标准目标态）
    - 随机生成有解初始状态（控制深度 15~25 步）
    - 同上三种策略

输出 Markdown 格式的对比表格。
================================================================================
"""

import sys
import io
import random
import math
from typing import List

from state import State, print_board_as_grid
from heuristics import HEURISTICS_REGISTRY
from puzzle_logic import generate_solvable_state, is_solvable
from solver import PuzzleSolver


# 尝试设置标准输出为 UTF-8 编码，避免 Windows GBK 编码问题
try:
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
except Exception:
    pass


# ==============================================================================
# 实验运行函数
# ==============================================================================

def run_experiment(n: int, initial_board: List[int], goal_board: List[int],
                   experiment_name: str) -> List[dict]:
    """
    对给定的初始状态和目标状态，运行三种启发式策略并收集结果。

    参数:
        n               : 棋盘边长
        initial_board   : 初始状态棋盘
        goal_board      : 目标状态棋盘
        experiment_name : 实验名称（用于打印标题）

    返回:
        results_list : 包含每种策略结果的字典列表
    """
    solver = PuzzleSolver(initial_board, goal_board)
    results = []

    print(f"\n{'=' * 70}")
    print(f"  {experiment_name}")
    print(f"  棋盘大小: {n}x{n} (N = {n * n - 1} 数码)")
    print(f"  初始状态:")
    print_board_as_grid(initial_board, n)
    print(f"  目标状态:")
    print_board_as_grid(goal_board, n)
    print(f"{'=' * 70}\n")

    # 按固定顺序运行三种策略
    strategy_order = ["h3_bfs", "h1_misplaced", "h2_manhattan"]

    for key in strategy_order:
        h_func, h_name = HEURISTICS_REGISTRY[key]
        print(f"  [*] 正在运行: {h_name} ...", end=" ", flush=True)

        result = solver.solve(h_func)
        result['heuristic_name'] = h_name
        result['heuristic_key'] = key
        results.append(result)

        status = "OK (有解)" if result['solved'] else "FAIL (无解)"
        print(f"{status} | 步数={result['steps']} | "
              f"扩展={result['expanded']} | "
              f"生成={result['generated']} | "
              f"耗时={result['time']:.4f}s")

    return results


# ==============================================================================
# Markdown 表格输出
# ==============================================================================

def print_markdown_table(results_8: List[dict], results_15: List[dict],
                         initial_8: List[int], goal_8: List[int],
                         initial_15: List[int], goal_15: List[int]) -> None:
    """
    以 Markdown 表格格式打印实验结果对比。

    参数:
        results_8  : 8 数码实验结果列表
        results_15 : 15 数码实验结果列表
        initial_8  : 8 数码初始状态
        goal_8     : 8 数码目标状态
        initial_15 : 15 数码初始状态
        goal_15    : 15 数码目标状态
    """
    n_8 = int(math.sqrt(len(initial_8)))
    n_15 = int(math.sqrt(len(initial_15)))

    print("\n\n" + "=" * 70)
    print("  实验结果总结对比")
    print("=" * 70)

    # ---- 8 数码表格 ---------------------------------------------------------
    print(f"\n### 实验一：8数码问题（{n_8}x{n_8}）\n")

    init_str_8 = "[" + ",".join(str(v) for v in initial_8) + "]"
    goal_str_8 = "[" + ",".join(str(v) for v in goal_8) + "]"

    print(f"| 初始状态 | 目标状态 | 启发函数 | 最优解步数 | "
          f"扩展结点数 | 生成结点数 | 运行时间(秒) |")
    print(f"|:--------:|:--------:|:--------:|:----------:|"
          f":----------:|:----------:|:-----------:|")

    for r in results_8:
        steps = r['steps'] if r['solved'] else "无解"
        print(f"| {init_str_8} | {goal_str_8} | {r['heuristic_name']} | "
              f"{steps} | {r['expanded']} | {r['generated']} | "
              f"{r['time']:.4f} |")

    # ---- 15 数码表格 --------------------------------------------------------
    print(f"\n### 实验二：15数码问题（{n_15}x{n_15}）\n")

    init_str_15 = "[" + ",".join(str(v) for v in initial_15) + "]"
    goal_str_15 = "[" + ",".join(str(v) for v in goal_15) + "]"

    print(f"| 初始状态 | 目标状态 | 启发函数 | 最优解步数 | "
          f"扩展结点数 | 生成结点数 | 运行时间(秒) |")
    print(f"|:--------:|:--------:|:--------:|:----------:|"
          f":----------:|:----------:|:-----------:|")

    for r in results_15:
        steps = r['steps'] if r['solved'] else "无解"
        print(f"| {init_str_15} | {goal_str_15} | {r['heuristic_name']} | "
              f"{steps} | {r['expanded']} | {r['generated']} | "
              f"{r['time']:.4f} |")


def print_path_summary(results_8: List[dict], results_15: List[dict],
                       initial_8: List[int], initial_15: List[int]) -> None:
    """
    打印最优解路径摘要。

    参数:
        results_8  : 8 数码结果
        results_15 : 15 数码结果
        initial_8  : 8 数码初始状态
        initial_15 : 15 数码初始状态
    """
    n_8 = int(math.sqrt(len(initial_8)))
    n_15 = int(math.sqrt(len(initial_15)))

    print("\n\n" + "-" * 70)
    print("  最优解路径展示")
    print("-" * 70)

    for label, results, n in [
            ("实验一：8数码问题", results_8, n_8),
            ("实验二：15数码问题", results_15, n_15)]:
        print(f"\n### {label}\n")
        for r in results:
            if not r['solved']:
                print(f"**{r['heuristic_name']}** -- 无解\n")
                continue

            print(f"**{r['heuristic_name']}** -- 最优解步数: {r['steps']}")
            path = r['path']
            show_all = len(path) <= 12

            if not show_all:
                print("  (路径较长，展示开始3步和最后3步)")

            for i, state in enumerate(path):
                if show_all or i < 3 or i >= len(path) - 3:
                    print(f"\n  第 {i} 步:")
                    print_board_as_grid(state.board, n)
                elif i == 3:
                    print(f"\n  ...（中间省略 {len(path) - 6} 步）...")
            print()


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """
    主函数：执行 8 数码和 15 数码两个实验，输出对比结果。
    """
    print("=" * 70)
    print("  N 数码难题求解器 -- A* 搜索算法实验 (模块化版本)")
    print("  支持: BFS (h=0) / A* (h1: 不在位数) / A* (h2: 曼哈顿距离)")
    print("=" * 70)

    # ==========================================================================
    # 实验一：8 数码问题
    # ==========================================================================
    print("\n" + "#" * 70)
    print("  【实验一】8数码问题")
    print("#" * 70)

    # 目标状态（题目指定）
    goal_8 = [1, 2, 3, 8, 0, 4, 7, 6, 5]

    # 生成随机有解初始状态
    random.seed(42)  # 固定种子保证可复现
    print("\n  [*] 生成随机有解初始状态...")
    initial_8 = generate_solvable_state(3, target_steps=25, goal_board=goal_8)

    # 安全校验（理论上 generate_solvable_state 应保证有解）
    while not is_solvable(initial_8, goal_8):
        initial_8 = generate_solvable_state(3, target_steps=25, goal_board=goal_8)

    print(f"  初始状态已生成: {initial_8}")

    # 运行实验
    results_8 = run_experiment(3, initial_8, goal_8, "实验一：8数码问题")

    # ==========================================================================
    # 实验二：15 数码问题
    # ==========================================================================
    print("\n" + "#" * 70)
    print("  【实验二】15数码问题")
    print("#" * 70)

    # 目标状态（标准排列）
    goal_15 = [1, 2, 3, 4, 5, 6, 7, 8,
               9, 10, 11, 12, 13, 14, 15, 0]

    # 生成有解初始状态（建议深度 15~25 步）
    print("\n  [*] 生成随机有解初始状态（控制深度在15~25步）...")
    initial_15 = generate_solvable_state(4, target_steps=22, goal_board=goal_15)

    while not is_solvable(initial_15, goal_15):
        initial_15 = generate_solvable_state(4, target_steps=22, goal_board=goal_15)

    print(f"  初始状态已生成: {initial_15}")

    # 运行实验
    results_15 = run_experiment(4, initial_15, goal_15, "实验二：15数码问题")

    # ==========================================================================
    # 输出结果
    # ==========================================================================
    print_markdown_table(results_8, results_15,
                         initial_8, goal_8,
                         initial_15, goal_15)

    print_path_summary(results_8, results_15, initial_8, initial_15)

    # ==========================================================================
    # 结论分析
    # ==========================================================================
    print("\n" + "=" * 70)
    print("  实验结论分析")
    print("=" * 70)

    print("""
【结论分析】

1. BFS (h=0)  -- 盲目搜索，扩展和生成结点数最多，效率最低。
2. A* (h1: 不在位数) -- 简单的启发式，有一定剪枝效果。
3. A* (h2: 曼哈顿距离) -- 更精确的启发式，扩展和生成结点数最少，效率最高。
4. 对于 15 数码，BFS 可能因状态空间过大而运行时间较长，
   而 A* 配合曼哈顿距离可以高效求解。
5. 曼哈顿距离满足可采纳性（Admissible）和一致性（Consistent），
   保证 A* 能找到最优解。
""")


if __name__ == "__main__":
    main()
