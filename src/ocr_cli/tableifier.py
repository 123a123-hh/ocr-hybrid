"""
表格重构器 — 利用 PaddleOCR 的文字坐标还原表格结构

原理: PaddleOCR 返回每个文字块的检测框坐标 (dt_polys),
用这些坐标推断表格的行列结构, 输出的 Markdown 表格。
"""
import re
from collections import defaultdict

_log = __import__("logging").getLogger(__name__)


def tableify(text_blocks: list[dict]) -> str:
    """将带坐标的文字块还原为 Markdown 表格"""
    if len(text_blocks) < 6:
        return ""

    rows = []
    for tb in text_blocks:
        poly = tb.get("poly")
        if not poly:
            continue
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        rows.append({
            "text": tb["text"],
            "cx": cx, "cy": cy,
            "x_min": min(xs), "x_max": max(xs),
        })

    if len(rows) < 6:
        return ""

    rows.sort(key=lambda r: r["cy"])
    row_groups = _cluster(rows, key="cy", threshold=15)

    if len(row_groups) < 3:
        return ""

    col_positions = _detect_columns(row_groups)
    if len(col_positions) < 2:
        return ""

    grid = []
    for rgroup in row_groups:
        rgroup.sort(key=lambda r: r["cx"])
        row = [""] * len(col_positions)
        for cell in rgroup:
            col_idx = _nearest_col(cell["cx"], col_positions)
            if col_idx >= 0:
                row[col_idx] = cell["text"]
        grid.append(row)

    if not any(sum(1 for c in r if c) >= 2 for r in grid):
        return ""

    return _grid_to_markdown(grid)


def _cluster(items: list, key: str, threshold: float) -> list[list]:
    if not items:
        return []
    sorted_items = sorted(items, key=lambda x: x[key])
    groups = [[sorted_items[0]]]
    for item in sorted_items[1:]:
        if abs(item[key] - groups[-1][-1][key]) <= threshold:
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


def _detect_columns(row_groups: list[list]) -> list[float]:
    all_cx = []
    for rg in row_groups:
        for cell in rg:
            all_cx.append(cell["cx"])
    if len(all_cx) < 3:
        return []
    groups = _cluster([{"cx": c} for c in all_cx], key="cx", threshold=30)
    positions = [sum(g[i]["cx"] for i in range(len(g))) / len(g) for g in groups]
    positions.sort()
    return positions


def _nearest_col(cx: float, col_positions: list[float]) -> int:
    min_dist = float("inf")
    min_idx = -1
    for i, cp in enumerate(col_positions):
        d = abs(cx - cp)
        if d < min_dist:
            min_dist = d
            min_idx = i
    return min_idx


def _grid_to_markdown(grid: list[list]) -> str:
    ncols = len(grid[0])
    lines = []
    lines.append("| " + " | ".join(grid[0]) + " |")
    lines.append("| " + " | ".join(["---"] * ncols) + " |")
    for row in grid[1:]:
        padded = row + [""] * (ncols - len(row))
        lines.append("| " + " | ".join(padded) + " |")
    return "\n".join(lines)
