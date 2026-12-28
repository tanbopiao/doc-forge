"""doc-forge -- 文档锻造算子包（收编自 DOC-FORGE 技术白皮书 V1.0）。

四段工作流：templates（模板清单）→ generate（模板+JSON内容注入）
→ 多格式导出（Markdown/HTML/JSON）→ 自动确权（DID + Ω溯源 + SHA256 内容哈希）。

铁律（白皮书原文）：
1. 文档必须真实生成验证，禁止空模板冒充；
2. 每份产出自动确权：DID + Ω溯源 + 内容哈希；
3. 三层固化：本地 + 云端 + Git 双仓（云端与 Git 层为占位，如实抛 NotImplementedError）。

锚定 Ω₀⊂⊙∞⊂Ω ｜ 开源 Apache-2.0 ｜ 署名 元极恒一 · 火斗云智AIOS
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import sys
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

__version__ = "0.1.0"

ANCHOR = "Ω₀⊂⊙∞⊂Ω"
ATTEST_PREFIX = "Ω"


# ---------------------------------------------------------------- 模板注册表

TEMPLATES: Dict[str, Dict[str, Any]] = {
    "whitepaper": {
        "purpose": "技术白皮书",
        "sections": [
            "title", "abstract", "background", "architecture",
            "implementation", "conclusion", "references",
        ],
    },
    "report": {
        "purpose": "分析报告",
        "sections": [
            "title", "executive_summary", "methodology", "findings",
            "analysis", "recommendations", "appendix",
        ],
    },
    "resume": {
        "purpose": "一页纸简历",
        "sections": [
            "header", "summary", "experience", "skills",
            "education", "projects",
        ],
    },
    "contract": {
        "purpose": "协议文档",
        "sections": [
            "title", "parties", "recitals", "terms", "signatures",
        ],
    },
    "decision_memo": {
        "purpose": "决策备忘录",
        "sections": [
            "title", "decision", "context", "options",
            "rationale", "next_steps",
        ],
    },
    "truth_card": {
        "purpose": "真值卡",
        "sections": ["core_truth", "derivation", "boundary", "hash"],
    },
}

SECTION_TITLES: Dict[str, str] = {
    "title": "标题",
    "abstract": "摘要",
    "background": "背景",
    "architecture": "架构",
    "implementation": "实现",
    "conclusion": "结论",
    "references": "参考",
    "executive_summary": "执行摘要",
    "methodology": "方法",
    "findings": "发现",
    "analysis": "分析",
    "recommendations": "建议",
    "appendix": "附录",
    "header": "抬头",
    "summary": "概要",
    "experience": "经历",
    "skills": "技能",
    "education": "教育",
    "projects": "项目",
    "parties": "当事方",
    "recitals": "订立缘由",
    "terms": "条款",
    "signatures": "签署",
    "decision": "决策",
    "context": "上下文",
    "options": "备选方案",
    "rationale": "理由",
    "next_steps": "下一步",
    "core_truth": "核心真值",
    "derivation": "推导",
    "boundary": "边界",
    "hash": "哈希",
}


class DocForgeError(Exception):
    """域异常基类。"""


class UnknownTemplateError(DocForgeError):
    """模板不存在。"""


class MissingSectionError(DocForgeError):
    """必填 section 缺内容——白皮书铁律①：禁止空模板冒充。"""


def list_templates() -> List[Dict[str, Any]]:
    """返回 6 种内置模板清单。"""
    return [
        {"name": name, "purpose": meta["purpose"], "sections": list(meta["sections"])}
        for name, meta in TEMPLATES.items()
    ]


# ---------------------------------------------------------------- 文档模型

def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class ForgedDocument:
    """锻造文档：模板结构 + 注入内容 + 元数据。"""

    def __init__(self, template: str, content: Dict[str, Any],
                 doc_id: str, did: str, created_at: str) -> None:
        self.template = template
        self.content = dict(content)
        self.doc_id = doc_id
        self.did = did
        self.anchor = ANCHOR
        self.created_at = created_at

    def to_dict(self) -> Dict[str, Any]:
        return {
            "template": self.template,
            "content": dict(self.content),
            "doc_id": self.doc_id,
            "did": self.did,
            "anchor": ANCHOR,
            "created_at": self.created_at,
            "generator": "doc-forge/" + __version__,
        }


def generate(template: str, content: Dict[str, Any]) -> ForgedDocument:
    """模板 + JSON 内容注入 → 文档模型。

    铁律①：任一必填 section 缺内容（缺失、None 或空串）即拒绝，
    不产出占位文档、不冒充。
    """
    if template not in TEMPLATES:
        raise UnknownTemplateError(
            "unknown template: %s (available: %s)"
            % (template, ", ".join(sorted(TEMPLATES)))
        )
    if not isinstance(content, dict):
        raise DocForgeError("content must be a dict of section -> text")

    missing = []
    for section in TEMPLATES[template]["sections"]:
        value = content.get(section)
        if value is None or (isinstance(value, str) and not value.strip()):
            missing.append(section)
    if missing:
        raise MissingSectionError(
            "template %s missing sections: %s"
            % (template, ", ".join(missing))
        )

    doc_id = str(uuid.uuid4())
    did = "did:zrcode:" + doc_id.replace("-", "")[:16]
    return ForgedDocument(
        template=template,
        content=content,
        doc_id=doc_id,
        did=did,
        created_at=_utc_now_iso(),
    )


# ---------------------------------------------------------------- 自动确权

def attest(document: ForgedDocument, body: str) -> Dict[str, Any]:
    """自动确权：DID + Ω溯源 + SHA256 内容哈希（对导出正文计算）。"""
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return {
        "doc_id": document.doc_id,
        "did": document.did,
        "anchor": ANCHOR,
        "algorithm": "sha256",
        "content_hash": digest,
        "attested_at": _utc_now_iso(),
    }


def verify(attestation: Dict[str, Any], body: str) -> bool:
    """复验：正文 SHA256 是否与确权记录一致。"""
    if not isinstance(attestation, dict):
        return False
    if attestation.get("algorithm") != "sha256":
        return False
    digest = hashlib.sha256(body.encode("utf-8")).hexdigest()
    return attestation.get("content_hash") == digest


# ---------------------------------------------------------------- 三格式导出

def export_markdown(document: ForgedDocument,
                    attestation: Optional[Dict[str, Any]] = None) -> str:
    meta = document.to_dict()
    lines: List[str] = ["# " + str(meta["content"].get("title", document.template))]
    lines.append("")
    lines.append("> %s ｜ DID `%s` ｜ %s" % (ANCHOR, document.did, document.created_at))
    lines.append("")
    for section in TEMPLATES[document.template]["sections"]:
        lines.append("## " + SECTION_TITLES.get(section, section))
        lines.append("")
        lines.append(str(document.content[section]).strip())
        lines.append("")
    if attestation is not None:
        lines.append("## 确权")
        lines.append("")
        lines.append("- 溯源锚定：%s" % attestation["anchor"])
        lines.append("- DID：`%s`" % attestation["did"])
        lines.append("- 内容哈希（sha256）：`%s`" % attestation["content_hash"])
        lines.append("- 确权时间：%s" % attestation["attested_at"])
        lines.append("")
    return "\n".join(lines)


def export_html(document: ForgedDocument,
                attestation: Optional[Dict[str, Any]] = None) -> str:
    meta = document.to_dict()
    esc = html.escape

    def block(text: str) -> str:
        return "\n".join("<p>%s</p>" % esc(p.strip()) for p in text.split("\n") if p.strip())

    parts: List[str] = [
        "<!DOCTYPE html>",
        '<html lang="zh-CN">',
        "<head>",
        '<meta charset="utf-8">',
        "<title>%s</title>" % esc(str(meta["content"].get("title", document.template))),
        "</head>",
        "<body>",
        "<h1>%s</h1>" % esc(str(meta["content"].get("title", document.template))),
        "<p><em>%s ｜ DID <code>%s</code> ｜ %s</em></p>"
        % (esc(ANCHOR), esc(document.did), esc(document.created_at)),
    ]
    for section in TEMPLATES[document.template]["sections"]:
        parts.append("<h2>%s</h2>" % esc(SECTION_TITLES.get(section, section)))
        parts.append(block(str(document.content[section])))
    if attestation is not None:
        parts.append("<h2>确权</h2>")
        parts.append("<ul>")
        parts.append("<li>溯源锚定：%s</li>" % esc(attestation["anchor"]))
        parts.append("<li>DID：<code>%s</code></li>" % esc(attestation["did"]))
        parts.append("<li>内容哈希（sha256）：<code>%s</code></li>"
                     % esc(attestation["content_hash"]))
        parts.append("<li>确权时间：%s</li>" % esc(attestation["attested_at"]))
        parts.append("</ul>")
    parts.extend(["</body>", "</html>", ""])
    return "\n".join(parts)


def export_json(document: ForgedDocument,
                attestation: Optional[Dict[str, Any]] = None) -> str:
    payload: Dict[str, Any] = document.to_dict()
    if attestation is not None:
        payload["attestation"] = attestation
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


EXPORTERS = {
    "md": export_markdown,
    "html": export_html,
    "json": export_json,
}


def save(document: ForgedDocument, fmt: str, out_dir: str,
         attestation: Optional[Dict[str, Any]] = None) -> str:
    """本地固化层：按格式落盘并返回路径。"""
    if fmt not in EXPORTERS:
        raise DocForgeError("unsupported format: %s (md/html/json)" % fmt)
    body = EXPORTERS[fmt](document, attestation)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "%s.%s" % (document.doc_id, fmt))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(body)
    return path


# ---------------------------------------------------------------- 占位层

def sync_cloud(document: ForgedDocument) -> None:
    """云端固化（白皮书三层固化之二）——基础设施层，本算子包不实现。"""
    raise NotImplementedError("sync_cloud requires cloud infrastructure; not in doc-forge scope")


def sync_git(document: ForgedDocument) -> None:
    """Git 双仓固化（白皮书三层固化之三）——基础设施层，本算子包不实现。"""
    raise NotImplementedError("sync_git requires git infrastructure; not in doc-forge scope")


# ---------------------------------------------------------------- CLI

def _cmd_templates(_args: argparse.Namespace) -> int:
    for tpl in list_templates():
        print("%-14s %-10s sections: %s"
              % (tpl["name"], tpl["purpose"], ", ".join(tpl["sections"])))
    return 0


def _cmd_generate(args: argparse.Namespace) -> int:
    with open(args.content, "r", encoding="utf-8") as fh:
        content = json.load(fh)
    document = generate(args.template, content)
    attestation: Optional[Dict[str, Any]] = None
    if not args.no_attest:
        body = export_markdown(document)
        attestation = attest(document, body)
    for fmt in [f.strip() for f in args.fmt.split(",") if f.strip()]:
        print(save(document, fmt, args.out, attestation))
    return 0


def _cmd_verify(args: argparse.Namespace) -> int:
    with open(args.file, "r", encoding="utf-8") as fh:
        payload = json.load(fh)
    att = payload.get("attestation")
    if not isinstance(att, dict):
        print("verify: no attestation block")
        return 1
    body = export_json(ForgedDocument(
        template=payload["template"],
        content=payload["content"],
        doc_id=payload["doc_id"],
        did=payload["did"],
        created_at=payload["created_at"],
    ))
    print("verify: %s" % ("ok" if verify(att, body) else "MISMATCH"))
    return 0 if verify(att, body) else 1


def _cmd_demo(_args: argparse.Namespace) -> int:
    content = {
        "core_truth": "文档必须真实生成验证，禁止空模板冒充",
        "derivation": "由 DOC-FORGE 白皮书铁律一推导：无内容注入的模板不构成文档",
        "boundary": "本卡只覆盖文档锻造域，不覆盖数据锻造域",
        "hash": "见确权块 content_hash 字段",
    }
    document = generate("truth_card", content)
    body = export_markdown(document)
    attestation = attest(document, body)
    print(export_json(document, attestation))
    print("verify: %s" % ("ok" if verify(attestation, body) else "MISMATCH"))
    return 0


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    checks = 0

    def ok(cond: bool, label: str) -> None:
        nonlocal checks
        assert cond, "selftest failed: " + label
        checks += 1

    templates = list_templates()
    ok(len(templates) == 6, "six templates")
    ok({t["name"] for t in templates} == {
        "whitepaper", "report", "resume", "contract", "decision_memo", "truth_card",
    }, "template names")
    ok(TEMPLATES["truth_card"]["sections"] == ["core_truth", "derivation", "boundary", "hash"],
       "truth_card sections")

    content = {
        "core_truth": "真值内容", "derivation": "推导内容",
        "boundary": "边界内容", "hash": "哈希说明",
    }
    doc = generate("truth_card", content)
    ok(doc.did.startswith("did:zrcode:"), "did prefix")
    ok(doc.anchor == ANCHOR, "anchor")

    try:
        generate("truth_card", {"core_truth": "x"})
        ok(False, "missing sections must raise")
    except MissingSectionError:
        ok(True, "missing sections raise")
    try:
        generate("no-such", content)
        ok(False, "unknown template must raise")
    except UnknownTemplateError:
        ok(True, "unknown template raises")
    try:
        generate("truth_card", ["not", "a", "dict"])
        ok(False, "non-dict content must raise")
    except DocForgeError:
        ok(True, "non-dict content raises")

    body_md = export_markdown(doc)
    att = attest(doc, body_md)
    ok(verify(att, body_md), "attest verify ok")
    ok(not verify(att, body_md + "tampered"), "attest verify mismatch")

    body_html = export_html(doc, att)
    ok("<h1>" in body_html and "</html>" in body_html, "html export shape")
    ok("&lt;" in export_html(generate("truth_card", {
        "core_truth": "<script>", "derivation": "d", "boundary": "b", "hash": "h"})),
       "html escapes")
    body_json = export_json(doc, att)
    ok(json.loads(body_json)["attestation"]["content_hash"] == att["content_hash"],
       "json attestation roundtrip")

    ok(verify({}, "x") is False, "empty attestation rejected")
    ok(verify({"algorithm": "md5", "content_hash": "x"}, "x") is False,
       "wrong algorithm rejected")

    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        p_md = save(doc, "md", tmp, att)
        p_html = save(doc, "html", tmp, att)
        p_json = save(doc, "json", tmp, att)
        ok(os.path.exists(p_md) and os.path.exists(p_html) and os.path.exists(p_json),
           "three formats saved")
    for fn, label in ((sync_cloud, "sync_cloud"), (sync_git, "sync_git")):
        try:
            fn(doc)
            ok(False, label + " must be placeholder")
        except NotImplementedError:
            ok(True, label + " placeholder")

    print("selftest ok: %d checks" % checks)
    return 0


def _cmd_selftest(_args: argparse.Namespace) -> int:
    return selftest()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="doc-forge",
        description="doc-forge 文档锻造算子包：模板→注入→多格式导出→自动确权",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_templates = sub.add_parser("templates", help="列出 6 种内置模板")
    p_templates.set_defaults(func=_cmd_templates)

    p_gen = sub.add_parser("generate", help="模板+JSON内容注入→多格式导出")
    p_gen.add_argument("--template", required=True, help="模板名")
    p_gen.add_argument("--content", required=True, help="JSON 内容文件")
    p_gen.add_argument("--out", default=".", help="输出目录")
    p_gen.add_argument("--fmt", default="md,html,json", help="导出格式，逗号分隔")
    p_gen.add_argument("--no-attest", action="store_true", help="跳过自动确权")
    p_gen.set_defaults(func=_cmd_generate)

    p_ver = sub.add_parser("verify", help="复验 JSON 产物确权块")
    p_ver.add_argument("--file", required=True, help="导出的 JSON 文件")
    p_ver.set_defaults(func=_cmd_verify)

    p_demo = sub.add_parser("demo", help="真值卡示例：生成→确权→复验")
    p_demo.set_defaults(func=_cmd_demo)

    p_self = sub.add_parser("selftest", help="运行自检")
    p_self.set_defaults(func=_cmd_selftest)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
