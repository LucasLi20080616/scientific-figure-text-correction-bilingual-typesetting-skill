# 最小调用示例（示意，非正式案例结果）

> 以下输入/输出均为**示意示例**，仅用于说明本 Skill 的接口与完整使用流程，不冒充任何正式案例结果。

## 输入

`/input/case.json`（节选）：

```json
{
  "case_id": "demo-000",
  "task": "修正图中文字标签的拼写与单位，输出英文版本",
  "output_contract": {
    "figure": "修正后的图稿",
    "label_check": "标签核对结果",
    "report": "核对说明"
  }
}
```

`/input/task.md`：对 fig.svg 的标签 `t1`（原 "CO2 concentration" → 准确 "CO₂ concentration (μg/mL)"）、`t2`（原 "Temp: 25C" → 准确 "Temperature: 25°C"），输出英文版本，保留图形与箭头。

## 调用流程

1. S0 读 case.json/task.md，锁定 case_id、output_contract、目标标签与准确文字、语言版本（英文）。
2. S1 核对文字/符号/单位：CO2→CO₂、25C→25°C、补单位 μg/mL。
3. S2 语言版本：英文（不因提问语言改版本）。
4. S3 逐标签替换（只改 <text> 内容，保留 x/y 与箭头）。
5. S4 排版：长标签换行/调字号，不遮挡图形。
6. S5 渲染预览并核对。
7. S6 写 label_check.md 与 result.json。

## 示意输出

`/app/output/result.json`（节选，示意）：

```json
{
  "case_id": "demo-000",
  "status": "success",
  "figure": "figures/fig.svg",
  "label_check": "label_check.md",
  "report": "label_check.md",
  "sources": ["fig.svg", "task.md"],
  "uncertainty": "",
  "change_records": []
}
```

`/app/output/label_check.md`（节选，示意）：

```markdown
| 标签 | 替换前 | 替换后 | 语言版本 | 是否准确 | 是否动非目标图形 |
|---|---|---|---|---|---|
| t1 | CO2 concentration | CO₂ concentration (μg/mL) | en | 是 | 否 |
| t2 | Temp: 25C | Temperature: 25°C | en | 是 | 否 |
```

## 说明

- 本示例输出为示意，不冒充任何正式案例结果；正式结果由平台固定案例运行时按相同流程产生。
- 依赖仅标准库，参考脚本见 `resources/svg_text.py`，排版规则见 `resources/typesetting_rules.md`，核对模板见 `resources/label_check.template.md`。
