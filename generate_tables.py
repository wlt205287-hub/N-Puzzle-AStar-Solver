"""
================================================================================
 generate_tables.py — 自动化实验报告表格生成脚本
================================================================================
调用已有的模块（solver.py, heuristics.py, puzzle_logic.py），
自动运行 8数码 和 15数码 两个实验，三种启发式策略，
直接在终端输出 Markdown 格式的实验报告表格。

【安全限制】
    - 15 数码的 BFS 搜索设置最大扩展节点数 50 万，
      超出限制则视为"内存溢出/超时"，避免程序崩溃。

使用方法：
    python generate_tables.py
================================================================================
"""

import sys
import io
import random
import math
import time
from typing import List, Optional, Callable
from heapq import heappush, heappop

# ---- 导入已有模块 -----------------------------------------------------------
from state import State
from heuristics import HEURISTICS_REGISTRY
from puzzle_logic import generate_solvable_state, is_solvable


# ==============================================================================
# 带限界的安全求解器（对 BFS 场景增加最大扩展结点限制）
# ==============================================================================

def solve_with_limit(
    initial_board: List[int],
    goal_board: List[int],
    heuristic_func: Callable[[List[int], List[int]], int],
    max_expanded: Optional[int] = None
) -> dict:
    """
    带扩展结点数上限的 A* 搜索。

    参数:
        initial_board  : 初始状态
        goal_board     : 目标状态
        heuristic_func : 启发函数
        max_expanded   : 最大允许扩展结点数（None 表示不限）

    返回:
        result : dict（同 PuzzleSolver.solve，额外增加 'limited' 字段）
    """
    n = int(len(initial_board) ** 0.5)

    result = {
        'solved': False,
        'steps': -1,
        'path': [],
        'expanded': 0,
        'generated': 0,
        'time': 0.0,
        'max_f': 0,
        'limited': False,   # 是否因超出限制而终止
        'timeout': False,   # 是否超时
    }

    start_time = time.perf_counter()

    # 可解性检查
    if not is_solvable(initial_board, goal_board):
        result['time'] = time.perf_counter() - start_time
        return result

    init_h = heuristic_func(initial_board, goal_board)
    init_state = State(initial_board, g=0, h=init_h)

    open_heap = []
    heappush(open_heap, (init_state.f, id(init_state), init_state))
    open_set = {init_state}
    closed_set = set()

    generated = 1
    expanded = 0
    max_f_val = init_state.f

    while open_heap:
        _, _, current_state = heappop(open_heap)
        open_set.discard(current_state)

        if current_state in closed_set:
            continue

        # 目标测试
        if current_state.is_goal(goal_board):
            elapsed = time.perf_counter() - start_time
            result.update({
                'solved': True,
                'steps': current_state.g,
                'path': current_state.get_path(),
                'expanded': expanded,
                'generated': generated,
                'time': elapsed,
                'max_f': max_f_val,
            })
            return result

        # 扩展结点数限制检查
        if max_expanded is not None and expanded >= max_expanded:
            elapsed = time.perf_counter() - start_time
            result.update({
                'solved': False,
                'steps': -1,
                'path': [],
                'expanded': expanded,
                'generated': generated,
                'time': elapsed,
                'max_f': max_f_val,
                'limited': True,
            })
            return result

        closed_set.add(current_state)
        expanded += 1

        for neighbor in current_state.get_neighbors():
            neighbor.h = heuristic_func(neighbor.board, goal_board)
            neighbor.f = neighbor.g + neighbor.h
            if neighbor in closed_set:
                continue
            if neighbor in open_set:
                continue
            heappush(open_heap, (neighbor.f, id(neighbor), neighbor))
            open_set.add(neighbor)
            generated += 1
            max_f_val = max(max_f_val, neighbor.f)

    # OPEN 表已空
    elapsed = time.perf_counter() - start_time
    result.update({
        'time': elapsed,
        'expanded': expanded,
        'generated': generated,
        'max_f': max_f_val,
    })
    return result


# ==============================================================================
# 固定初始状态定义（确保可复现）
# ==============================================================================

def generate_fixed_initial(n: int, goal_board: List[int],
                           target_steps: int, seed: int) -> List[int]:
    """
    用固定随机种子生成有解的初始状态，确保结果可复现。

    参数:
        n             : 棋盘边长
        goal_board    : 目标棋盘
        target_steps  : 目标反向步数
        seed          : 随机种子

    返回:
        board : 保证有解的初始棋盘
    """
    rng = random.Random(seed)
    old_state = random.getstate()
    random.setstate(rng.getstate())

    board = generate_solvable_state(n, target_steps=target_steps,
                                    goal_board=goal_board)
    while not is_solvable(board, goal_board):
        board = generate_solvable_state(n, target_steps=target_steps,
                                        goal_board=goal_board)

    random.setstate(old_state)
    return board


# ==============================================================================
# 运行单个策略并返回结果
# ==============================================================================

def run_single_strategy(
    initial_board: List[int],
    goal_board: List[int],
    heuristic_func: Callable,
    strategy_key: str,
    is_bfs_15: bool = False
) -> dict:
    """
    运行单个启发式策略。

    参数:
        initial_board  : 初始状态
        goal_board     : 目标状态
        heuristic_func : 启发函数
        strategy_key   : 策略键名
        is_bfs_15      : 是否为 15 数码的 BFS（需加限界）

    返回:
        result : 包含求解结果和显示名称的字典
    """
    h_name = HEURISTICS_REGISTRY[strategy_key][1]

    if is_bfs_15:
        result = solve_with_limit(initial_board, goal_board,
                                  heuristic_func, max_expanded=500000)
    else:
        result = solve_with_limit(initial_board, goal_board,
                                  heuristic_func, max_expanded=None)

    result['heuristic_name'] = h_name
    result['heuristic_key'] = strategy_key
    return result


# ==============================================================================
# 格式化输出
# ==============================================================================

def format_board_compact(board: List[int]) -> str:
    """将一维棋盘格式化为紧凑无分隔符字符串（如 123804765）。"""
    return "".join(str(v) for v in board)


# ==============================================================================
# 主函数
# ==============================================================================

def main():
    """执行实验并输出 Markdown 表格。"""

    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8',
                                      errors='replace')
    except Exception:
        pass

    # ======================================================================
    # 实验一：8数码问题
    # ======================================================================

    print("正在生成 8数码 初始状态... ", end="", flush=True)
    goal_8 = [1, 2, 3, 8, 0, 4, 7, 6, 5]
    initial_8 = generate_fixed_initial(3, goal_8, target_steps=22, seed=88)
    while not is_solvable(initial_8, goal_8):
        initial_8 = generate_fixed_initial(3, goal_8, target_steps=22, seed=88)
    init_str_8 = format_board_compact(initial_8)
    goal_str_8 = format_board_compact(goal_8)
    print(f"初始 = {init_str_8}")

    strategy_order = ["h3_bfs", "h1_misplaced", "h2_manhattan"]
    results_8 = {}
    for key in strategy_order:
        h_func, h_name = HEURISTICS_REGISTRY[key]
        print(f"  求解中: {h_name} ... ", end="", flush=True)
        res = run_single_strategy(initial_8, goal_8, h_func, key)
        results_8[key] = res
        status = "OK" if res['solved'] else ("LIMIT" if res.get('limited') else "FAIL")
        print(f"{status} | 步数={res['steps']} | 扩展={res['expanded']}")

    # ======================================================================
    # 实验二：15数码问题
    # ======================================================================

    print("\n正在生成 15数码 初始状态... ", end="", flush=True)
    goal_15 = [1, 2, 3, 4, 5, 6, 7, 8,
               9, 10, 11, 12, 13, 14, 15, 0]
    initial_15 = generate_fixed_initial(4, goal_15, target_steps=14, seed=42)
    while not is_solvable(initial_15, goal_15):
        initial_15 = generate_fixed_initial(4, goal_15, target_steps=14, seed=42)
    init_str_15 = format_board_compact(initial_15)
    goal_str_15 = format_board_compact(goal_15)
    print(f"初始 = {init_str_15}")

    results_15 = {}
    for idx, key in enumerate(strategy_order):
        h_func, h_name = HEURISTICS_REGISTRY[key]
        is_bfs = (key == "h3_bfs")
        label = h_name + (" (限界50万)" if is_bfs else "")
        print(f"  求解中: {label} ... ", end="", flush=True)
        res = run_single_strategy(initial_15, goal_15, h_func, key,
                                  is_bfs_15=is_bfs)
        results_15[key] = res
        if res['solved']:
            status = f"OK | 步数={res['steps']}"
        elif res.get('limited'):
            status = f"LIMIT(扩展={res['expanded']})"
        else:
            status = "FAIL"
        print(f"{status} | 扩展={res['expanded']}")

    # ======================================================================
    # 输出 Markdown 表格
    # ======================================================================

    # ---------- 表1：8数码 ----------
    print("\n\n" + "=" * 70)
    print("表1：不同启发函数 h(n) 求解八数码问题的结果比较")
    print("=" * 70)

    r_bfs = results_8["h3_bfs"]
    r_mis = results_8["h1_misplaced"]
    r_man = results_8["h2_manhattan"]

    headers = ["对比项", "广度优先搜索 (h=0)",
               "不在位数 (h1)", "曼哈顿距离 (h2)"]

    rows = [
        ["初始状态", init_str_8, init_str_8, init_str_8],
        ["目标状态", goal_str_8, goal_str_8, goal_str_8],
    ]

    steps_bfs = str(r_bfs['steps']) if r_bfs['solved'] else "无解"
    steps_mis = str(r_mis['steps']) if r_mis['solved'] else "无解"
    steps_man = str(r_man['steps']) if r_man['solved'] else "无解"
    rows.append(["最优解(步数)", steps_bfs, steps_mis, steps_man])

    rows.append(["扩展结点数",
                 str(r_bfs['expanded']),
                 str(r_mis['expanded']),
                 str(r_man['expanded'])])

    rows.append(["生成结点数",
                 str(r_bfs['generated']),
                 str(r_mis['generated']),
                 str(r_man['generated'])])

    rows.append(["运行时间(秒)",
                 f"{r_bfs['time']:.4f}",
                 f"{r_mis['time']:.4f}",
                 f"{r_man['time']:.4f}"])

    print(f"\n| {' | '.join(headers)} |")
    print(f"| {' | '.join([':---'] * len(headers))} |")
    for row in rows:
        print(f"| {' | '.join(row)} |")

    # ---------- 表2：15数码 ----------
    print("\n\n" + "=" * 70)
    print("表2：不同启发函数 h(n) 求解十五数码问题的结果比较")
    print("=" * 70)

    r_bfs15 = results_15["h3_bfs"]
    r_mis15 = results_15["h1_misplaced"]
    r_man15 = results_15["h2_manhattan"]

    rows2 = [
        ["初始状态", init_str_15, init_str_15, init_str_15],
        ["目标状态", goal_str_15, goal_str_15, goal_str_15],
    ]

    if r_bfs15['solved']:
        steps_bfs15 = str(r_bfs15['steps'])
    elif r_bfs15.get('limited'):
        steps_bfs15 = "内存溢出/超时"
    else:
        steps_bfs15 = "无解"

    steps_mis15 = str(r_mis15['steps']) if r_mis15['solved'] else "无解"
    steps_man15 = str(r_man15['steps']) if r_man15['solved'] else "无解"
    rows2.append(["最优解(步数)", steps_bfs15, steps_mis15, steps_man15])

    exp_bfs15 = str(r_bfs15['expanded'])
    if r_bfs15.get('limited'):
        exp_bfs15 += " (超限)"
    rows2.append(["扩展结点数", exp_bfs15,
                  str(r_mis15['expanded']),
                  str(r_man15['expanded'])])

    gen_bfs15 = str(r_bfs15['generated'])
    if r_bfs15.get('limited'):
        gen_bfs15 += " (超限)"
    rows2.append(["生成结点数", gen_bfs15,
                  str(r_mis15['generated']),
                  str(r_man15['generated'])])

    time_bfs15 = f"{r_bfs15['time']:.4f}"
    if r_bfs15.get('limited'):
        time_bfs15 += " (超限中断)"
    rows2.append(["运行时间(秒)", time_bfs15,
                  f"{r_mis15['time']:.4f}",
                  f"{r_man15['time']:.4f}"])

    print(f"\n| {' | '.join(headers)} |")
    print(f"| {' | '.join([':---'] * len(headers))} |")
    for row in rows2:
        print(f"| {' | '.join(row)} |")

    # ======================================================================
    # 附加说明
    # ======================================================================
    print("\n\n" + "-" * 70)
    print("说明：")
    print("  1. 15数码的 BFS 搜索设置最大扩展节点数为 50 万，超过则中断并标记为")
    print('     "内存溢出/超时"，避免程序因状态空间爆炸而崩溃。')
    print("  2. 初始状态由固定随机种子生成，确保可复现。")
    print("  3. 所有测试使用同一初始状态和目标状态，保证对比公平。")
    print("-" * 70)


if __name__ == "__main__":
    main()
