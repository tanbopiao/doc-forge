"""doc-forge tests."""
import json
import os
import tempfile

import pytest

from docforge import (
    ANCHOR,
    DocForgeError,
    ForgedDocument,
    MissingSectionError,
    UnknownTemplateError,
    attest,
    export_html,
    export_json,
    export_markdown,
    generate,
    list_templates,
    save,
    selftest,
    sync_cloud,
    sync_git,
    verify,
)

TRUTH_CONTENT = {
    "core_truth": "真值内容",
    "derivation": "推导内容",
    "boundary": "边界内容",
    "hash": "哈希说明",
}


def test_six_templates():
    templates = list_templates()
    assert len(templates) == 6
    names = {t["name"] for t in templates}
    assert names == {
        "whitepaper", "report", "resume", "contract", "decision_memo", "truth_card",
    }


def test_whitepaper_sections():
    tpl = [t for t in list_templates() if t["name"] == "whitepaper"][0]
    assert tpl["sections"] == [
        "title", "abstract", "background", "architecture",
        "implementation", "conclusion", "references",
    ]


def test_generate_basic():
    doc = generate("truth_card", TRUTH_CONTENT)
    assert doc.did.startswith("did:zrcode:")
    assert doc.anchor == ANCHOR
    assert doc.created_at.endswith("Z")


def test_missing_section_rejected():
    with pytest.raises(MissingSectionError):
        generate("truth_card", {"core_truth": "x"})


def test_empty_string_section_rejected():
    with pytest.raises(MissingSectionError):
        generate("truth_card", dict(TRUTH_CONTENT, boundary="   "))


def test_unknown_template():
    with pytest.raises(UnknownTemplateError):
        generate("no-such", TRUTH_CONTENT)


def test_non_dict_content():
    with pytest.raises(DocForgeError):
        generate("truth_card", ["nope"])


def test_attest_verify_roundtrip():
    doc = generate("truth_card", TRUTH_CONTENT)
    body = export_markdown(doc)
    att = attest(doc, body)
    assert verify(att, body)
    assert not verify(att, body + "x")


def test_verify_rejects_bad_attestation():
    assert verify({}, "body") is False
    assert verify({"algorithm": "md5", "content_hash": "x"}, "body") is False
    assert verify("not a dict", "body") is False


def test_markdown_export_shape():
    doc = generate("truth_card", TRUTH_CONTENT)
    att = attest(doc, export_markdown(doc))
    md = export_markdown(doc, att)
    assert md.startswith("# ")
    assert "## 核心真值" in md
    assert att["content_hash"] in md


def test_html_export_escapes():
    doc = generate("truth_card", dict(TRUTH_CONTENT, core_truth="<script>alert(1)</script>"))
    body = export_html(doc)
    assert "<script>" not in body
    assert "&lt;script&gt;" in body


def test_json_export_attestation():
    doc = generate("truth_card", TRUTH_CONTENT)
    att = attest(doc, export_markdown(doc))
    payload = json.loads(export_json(doc, att))
    assert payload["attestation"]["content_hash"] == att["content_hash"]
    assert payload["anchor"] == ANCHOR


def test_save_three_formats():
    doc = generate("truth_card", TRUTH_CONTENT)
    att = attest(doc, export_markdown(doc))
    with tempfile.TemporaryDirectory() as tmp:
        paths = [save(doc, fmt, tmp, att) for fmt in ("md", "html", "json")]
        assert all(os.path.exists(p) for p in paths)


def test_placeholders():
    doc = generate("truth_card", TRUTH_CONTENT)
    with pytest.raises(NotImplementedError):
        sync_cloud(doc)
    with pytest.raises(NotImplementedError):
        sync_git(doc)


def test_selftest_runs():
    assert selftest() == 0


def test_forged_document_roundtrip_for_verify_cli_path():
    doc0 = generate("truth_card", TRUTH_CONTENT)
    att0 = attest(doc0, export_json(doc0))
    payload = json.loads(export_json(doc0, att0))
    doc = ForgedDocument(
        template=payload["template"],
        content=payload["content"],
        doc_id=payload["doc_id"],
        did=payload["did"],
        created_at=payload["created_at"],
    )
    att = payload["attestation"]
    body = export_json(doc)
    # verify CLI re-exports deterministic JSON; hash must match original body
    original_body = export_json(
        ForgedDocument(**{k: payload[k] for k in
                          ("template", "content", "doc_id", "did", "created_at")})
    )
    assert verify(att, original_body)
    assert body == original_body
