# doc-forge 文档锻造算子包

收编自《文档锻造引擎 DOC-FORGE 技术白皮书》（V1.0），纯标准库实现。

四段工作流：**templates**（模板清单）→ **generate**（模板 + JSON 内容注入）→ **多格式导出**（Markdown / HTML / JSON）→ **自动确权**（DID + Ω溯源 + SHA256 内容哈希）。

## 6 种内置模板

| 模板 | 用途 |
| --- | --- |
| whitepaper | 技术白皮书 |
| report | 分析报告 |
| resume | 一页纸简历 |
| contract | 协议文档 |
| decision_memo | 决策备忘录 |
| truth_card | 真值卡 |

## 快速上手

```bash
pip install doc-forge

# 列出模板
doc-forge templates

# 生成 + 导出三格式 + 自动确权
doc-forge generate --template truth_card --content content.json --out out/

# 复验 JSON 产物确权块
doc-forge verify --file out/<doc_id>.json

# 示例与自检
doc-forge demo
doc-forge selftest
```

Python API：

```python
from docforge import generate, attest, export_markdown, verify

doc = generate("truth_card", {
    "core_truth": "...", "derivation": "...",
    "boundary": "...", "hash": "...",
})
body = export_markdown(doc)
att = attest(doc, body)
assert verify(att, body)
```

## 铁律

1. 文档必须真实生成验证，禁止空模板冒充（缺 section 内容直接报错，不产出占位文档）；
2. 每份产出自动确权：DID + Ω溯源（Ω₀⊂⊙∞⊂Ω）+ 内容哈希；
3. 三层固化：本地落盘已实现；云端与 Git 双仓层为占位（如实抛 `NotImplementedError`）。

## 边界

- 本包只覆盖文档锻造域，不覆盖数据锻造域（DATA-FORGE）；
- 自定义模板注册、DOCX/PDF 导出不在 0.1 范围。

署名：元极恒一 · 火斗云智AIOS ｜ 锚定 Ω₀⊂⊙∞⊂Ω ｜ License: Apache-2.0
