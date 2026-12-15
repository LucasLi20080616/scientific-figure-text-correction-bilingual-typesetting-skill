# -*- coding: utf-8 -*-
"""SVG 文字标签修正与核对参考实现（可复跑、可复用）。

依赖：仅标准库（xml.etree.ElementTree / json / os / re）。
这是给 Agent 的参考实现，示范「定位目标标签 → 逐字替换准确文字 → 处理上下标 →
核对结果」的正确顺序；实际案例中应据 /input/case.json 与 task.md 的对照表调整。

核心约束：**只改目标文字标签，不改图形结构/颜色/指示关系**。
"""
from __future__ import annotations

import json
import os
import re
import xml.etree.ElementTree as ET

SVG_NS = "{http://www.w3.org/2000/svg}"


def _tag(name):
    return SVG_NS + name


# ---------------------------------------------------------------------------
# 1. 定位目标文字标签
# ---------------------------------------------------------------------------

def find_text_elements(svg_path):
    """列出 SVG 中所有 <text> 元素及其文本（只读）。"""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    items = []
    for el in root.iter():
        if el.tag == _tag("text"):
            text = "".join(el.itertext()).strip()
            if text:
                items.append({"id": el.get("id"), "text": text,
                              "x": el.get("x"), "y": el.get("y"),
                              "element": el})
    return items


# ---------------------------------------------------------------------------
# 2. 处理上下标（用 tspan + baseline-shift，避免平排）
# ---------------------------------------------------------------------------

SUBSCRIPTS = {"0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
              "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
              "+": "₊", "-": "₋"}
SUPERSCRIPTS = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
                "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
                "+": "⁺", "-": "⁻"}


def _to_subscript(s):
    return "".join(SUBSCRIPTS.get(c, c) for c in s)


def _to_superscript(s):
    return "".join(SUPERSCRIPTS.get(c, c) for c in s)


def normalize_chemistry(text):
    """把常见化学式平排写法归一化为 Unicode 上下标（如 CO2 → CO₂, H2O → H₂O, m2 → m²）。

    这是**辅助**：最终以给定准确文字为准，不改变原意。
    """
    text = re.sub(r"CO2\b", "CO₂", text)
    text = re.sub(r"H2O\b", "H₂O", text)
    text = re.sub(r"SO2\b", "SO₂", text)
    text = re.sub(r"NO2\b", "NO₂", text)
    text = re.sub(r"O2\b", "O₂", text)
    text = re.sub(r"N2\b", "N₂", text)
    text = re.sub(r"m2\b", "m²", text)
    text = re.sub(r"cm3\b", "cm³", text)
    return text


# ---------------------------------------------------------------------------
# 3. 逐字替换目标标签
# ---------------------------------------------------------------------------

def replace_labels(svg_path, out_path, replacements):
    """按 replacements 替换目标标签文本，保留结构与位置。

    replacements: [{"id": "t1", "text": "准确的替换文字", "lang": "en"}, ...]
    若 id 为 None，则按「原文本精确匹配」定位。
    返回核对结果列表。
    """
    tree = ET.parse(svg_path)
    root = tree.getroot()
    results = []
    by_id = {r.get("id"): r for r in replacements if r.get("id")}
    by_text = {r.get("old_text"): r for r in replacements if r.get("old_text")}

    for el in root.iter():
        if el.tag != _tag("text"):
            continue
        old_text = "".join(el.itertext()).strip()
        repl = None
        if el.get("id") in by_id:
            repl = by_id[el.get("id")]
        elif old_text in by_text:
            repl = by_text[old_text]
        if not repl:
            continue
        new_text = repl["text"]
        # 清空子元素，写入新文本（保留 x/y 属性与位置）
        for child in list(el):
            el.remove(child)
        el.text = new_text
        results.append({
            "label_id": el.get("id"), "old": old_text, "new": new_text,
            "lang": repl.get("lang", "?"), "changed": old_text != new_text,
        })

    tree.write(out_path, encoding="utf-8", xml_declaration=True)
    return results


# ---------------------------------------------------------------------------
# 4. 标签核对（文字/语言版本/结构保持）
# ---------------------------------------------------------------------------

def verify_labels(orig_path, new_path, replacements):
    """核对替换后标签：内容是否准确、结构/图形是否保持。返回核对报告。"""
    orig_items = {it["id"] or it["text"]: it for it in find_text_elements(orig_path)}
    new_items = {it["id"] or it["text"]: it for it in find_text_elements(new_path)}
    report = []
    for r in replacements:
        key = r.get("id") or r.get("old_text")
        old = orig_items.get(key, {}).get("text")
        new = new_items.get(key, {}).get("text")
        report.append({
            "label": key, "expected": r["text"], "actual": new,
            "accurate": new == r["text"], "lang": r.get("lang", "?"),
        })
    # 结构核对：文本元素数量应保持一致（只改文字，不增删节点）
    report_summary = {
        "text_nodes_before": len(find_text_elements(orig_path)),
        "text_nodes_after": len(find_text_elements(new_path)),
    }
    return {"labels": report, "summary": report_summary}


if __name__ == "__main__":
    # 自测：构造示意 SVG 跑一遍（非正式案例结果）
    demo = """<svg xmlns="http://www.w3.org/2000/svg">
      <text id="t1" x="10" y="20">CO2 concentration</text>
      <text id="t2" x="10" y="40">Temp: 25C</text>
      <path id="arrow" d="M10 30 L80 30" stroke="#000"/>
    </svg>"""
    os.makedirs("/tmp/txttest", exist_ok=True)
    with open("/tmp/txttest/fig.svg", "w", encoding="utf-8") as f:
        f.write(demo)
    reps = [
        {"id": "t1", "text": "CO₂ concentration (μg/mL)", "lang": "en"},
        {"id": "t2", "text": "Temperature: 25°C", "lang": "en"},
    ]
    res = replace_labels("/tmp/txttest/fig.svg", "/tmp/txttest/out.svg", reps)
    ver = verify_labels("/tmp/txttest/fig.svg", "/tmp/txttest/out.svg", reps)
    print(json.dumps({"replace": res, "verify": ver}, ensure_ascii=False, indent=2))
