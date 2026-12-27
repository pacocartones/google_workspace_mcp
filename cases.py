import asyncio, json, os, subprocess, sys
if not os.environ.get("PC_UV"):
    sys.exit(subprocess.call(["uv", "run", "python", __file__], env={**os.environ, "PC_UV": "1"}))
sys.path.insert(0, os.getcwd())
import logging
logging.disable(logging.CRITICAL)
from unittest.mock import Mock
from pydantic import TypeAdapter
from gdocs import docs_tools
from gdocs.operation_schemas import BatchDocOperations

def unwrap(t):
    fn = getattr(t, "fn", t)
    while hasattr(fn, "__wrapped__"):
        fn = fn.__wrapped__
    return fn

def call(tool, svc, **kw):
    svc.documents.return_value.batchUpdate.reset_mock()
    try:
        out = asyncio.run(unwrap(tool)(service=svc, user_google_email="user@example.com", document_id="d" * 25, **kw))
    except Exception as e:
        out = f"{type(e).__name__}: {e}"
    c = svc.documents.return_value.batchUpdate.call_args
    if c:
        return "sent " + json.dumps(c.kwargs["body"]["requests"], sort_keys=True)
    return "not sent: " + str(out).split("Runtime")[0][:150].replace("\n", " ")

def batch(svc, *ops):
    try:
        ops = TypeAdapter(BatchDocOperations).validate_python(list(ops))
    except Exception as e:
        return "schema refuses: " + type(e).__name__
    return call(docs_tools.batch_update_doc, svc, operations=ops)

def show(name, result):
    print(f"{name}\t{result}", flush=True)

def mutant(name, path, old, new, test):
    src = open(path, encoding="utf8").read()
    if src.count(old) != 1:
        show(f"mutant: {name}", "this code is not here")
        return
    open(path, "w", encoding="utf8").write(src.replace(old, new))
    try:
        r = subprocess.run(["uv", "run", "pytest", "-q", "-p", "no:cacheprovider", test], capture_output=True, text=True)
        failed = sorted(l.split("::")[1].split(" ")[0] for l in r.stdout.splitlines() if l.startswith("FAILED"))
        show(f"mutant: {name}", f"{len(failed)} failed: {', '.join(failed)}")
    finally:
        open(path, "w", encoding="utf8").write(src)

def para(start, text, style="NORMAL_TEXT"):
    return {"startIndex": start, "endIndex": start + len(text), "paragraph": {"paragraphStyle": {"namedStyleType": style},
            "elements": [{"startIndex": start, "endIndex": start + len(text), "textRun": {"content": text}}]}}
svc = Mock()
svc.documents.return_value.get.return_value.execute.return_value = {"body": {"content": [{"endIndex": 1, "sectionBreak": {}}, para(1, "Status\n", "HEADING_1"), para(8, "Old body\n")]}}
svc.documents.return_value.batchUpdate.return_value.execute.return_value = {"replies": [{}]}
R = {"start_index": 5, "end_index": 9}
B = {"type": "format_text", **R}
modify = lambda **kw: call(docs_tools.modify_doc_text, svc, **kw)
for name, kw in {
    "bold true": {"bold": True}, "bold false": {"bold": False}, "link_url": {"link_url": "https://example.com"},
    "clear_link true": {"clear_link": True}, "clear_link true, bold true": {"clear_link": True, "bold": True},
    "clear_link false": {"clear_link": False}, "clear_link false, bold true": {"clear_link": False, "bold": True},
    "clear_link false, link_url": {"clear_link": False, "link_url": "https://example.com"},
    "clear_link true, link_url": {"clear_link": True, "link_url": "https://example.com"}, "nothing": {}}.items():
    show(f"batch, {name}", batch(svc, {**B, **kw}))
    show(f"range, {name}", modify(**R, **kw))
    show(f"range and text, {name}", modify(**R, text="new", **kw))
    show(f"insert text, {name}", modify(start_index=5, text="new", **kw))
    show(f"append text, {name}", modify(start_index=0, text="new", end_of_segment=True, **kw))
    show(f"heading, {name}", modify(heading="Status", **kw))
    show(f"heading and text, {name}", modify(heading="Status", text="new", **kw))
show("batch, clear_link true, tab and header", batch(svc, {**B, "clear_link": True, "tab_id": "t.1", "segment_id": "kix.h"}))
show("batch, clear_link true beside an insert", batch(svc, {"type": "insert_text", "index": 1, "text": "x"}, {**B, "clear_link": True}))
show("range, clear_link true, SUGGEST", modify(**R, clear_link=True, write_mode="SUGGEST"))
TEST = "tests/gdocs/test_clear_link.py"
mutant("style tested, not the mask", "gdocs/docs_helpers.py", "    if not fields:\n        return None\n\n    return {\n        \"updateTextStyle\"", "    if not text_style:\n        return None\n\n    return {\n        \"updateTextStyle\"", TEST)
mutant("False kept", "gdocs/docs_tools.py", "    clear_link = clear_link or None\n", "", TEST)
