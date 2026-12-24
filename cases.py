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

def tab(tid, style, brk, first_section=None):
    return {"tabProperties": {"tabId": tid}, "documentTab": {"documentStyle": style, "body": {"content": [
        {"endIndex": 1, "sectionBreak": {"sectionStyle": first_section or {}}},
        {"startIndex": brk, "endIndex": brk + 1, "sectionBreak": {"sectionStyle": {}}}]}}}

def service(single=False):
    first = tab("t.first", {} if single else {"defaultHeaderId": "h1"}, 25)
    if not single:
        first["childTabs"] = [tab("t.child", {"defaultFooterId": "f2"}, 40)]
    m = Mock()
    m.documents.return_value.get.side_effect = lambda **k: Mock(execute=Mock(return_value={"tabs": [first]} if k.get("includeTabsContent") else first["documentTab"]))
    m.documents.return_value.batchUpdate.return_value.execute.return_value = {"replies": [{}]}
    return m

H = {"type": "create_header_footer", "section_type": "header"}
F = {"type": "create_header_footer", "section_type": "footer"}
S = {"type": "update_section_style", "start_index": 1, "end_index": 20, "margin_left": 72}
svc, one = service(), service(True)
show("section, no tab_id", batch(svc, S))
show("section, first tab", batch(svc, {**S, "tab_id": "t.first"}))
show("section, child tab", batch(svc, {**S, "tab_id": "t.child"}))
show("section, tab_id empty", batch(svc, {**S, "tab_id": ""}))
show("section, tab_id null", batch(svc, {**S, "tab_id": None}))
show("section, unknown tab", batch(svc, {**S, "tab_id": "t.none"}))
for n, o in (("header", H), ("footer", F)):
    show(f"{n}, no tab_id, two tabs", batch(svc, o))
    show(f"{n}, no tab_id, one tab", batch(one, o))
    show(f"{n}, one tab named", batch(one, {**o, "tab_id": "t.first"}))
    show(f"{n}, first tab named", batch(svc, {**o, "tab_id": "t.first"}))
    show(f"{n}, child tab", batch(svc, {**o, "tab_id": "t.child"}))
    show(f"{n}, child tab, break 0", batch(svc, {**o, "tab_id": "t.child", "section_break_index": 0}))
    show(f"{n}, child tab, its break 40", batch(svc, {**o, "tab_id": "t.child", "section_break_index": 40}))
    show(f"{n}, child tab, break 25 of first", batch(svc, {**o, "tab_id": "t.child", "section_break_index": 25}))
    show(f"{n}, no tab_id, break 25", batch(svc, {**o, "section_break_index": 25}))
    show(f"{n}, no tab_id, break 0", batch(svc, {**o, "section_break_index": 0}))
    show(f"{n}, unknown tab", batch(svc, {**o, "tab_id": "t.none"}))
    show(f"{n}, tab_id empty", batch(svc, {**o, "tab_id": ""}))
show("header, child tab, FIRST_PAGE_ONLY", batch(svc, {**H, "tab_id": "t.child", "header_footer_type": "FIRST_PAGE_ONLY"}))
show("header in child and footer in first, one batch", batch(svc, {**H, "tab_id": "t.child"}, F))

show("footer in first, then footer in child, one batch", batch(svc, F, {**F, "tab_id": "t.child"}))
show("header in child, then header without tab_id, one batch", batch(svc, {**H, "tab_id": "t.child"}, H))

# Which operations that accept tab_id carry it to the API?
R = {"start_index": 1, "end_index": 5}
T = {"table_start_index": 2}
C = {"row_index": 0, "column_index": 0}
ops = [{"type": "insert_text", "index": 1, "text": "x"}, {"type": "delete_text", **R}, {"type": "replace_text", **R, "text": "x"},
 {"type": "format_text", **R, "bold": True}, {"type": "update_paragraph_style", **R, "alignment": "CENTER"},
 {"type": "update_table_cell_style", **T, "background_color": "#ffffff"}, {"type": "insert_table", "index": 1, "rows": 1, "columns": 1},
 {"type": "insert_table_row", **T, "row_index": 0}, {"type": "delete_table_row", **T, "row_index": 0},
 {"type": "insert_table_column", **T, "column_index": 0}, {"type": "delete_table_column", **T, "column_index": 0},
 {"type": "merge_table_cells", **T, **C, "row_span": 1, "column_span": 2}, {"type": "unmerge_table_cells", **T, **C, "row_span": 1, "column_span": 2},
 {"type": "update_table_column_properties", **T, "column_indices": [0], "width": 50}, {"type": "update_table_row_style", **T, "row_indices": [0], "min_row_height": 5},
 {"type": "pin_table_header_rows", **T, "pinned_header_rows_count": 1}, {"type": "insert_page_break", "index": 1}, {"type": "insert_section_break", "index": 1},
 {"type": "find_replace", "find_text": "a", "replace_text": "b"}, {"type": "create_bullet_list", **R}, {"type": "create_bullet_list", **R, "list_type": "NONE"},
 {"type": "create_named_range", **R, "name": "n"}, {"type": "replace_named_range_content", "text": "x", "named_range_name": "n"},
 {"type": "delete_named_range", "named_range_name": "n"}, {"type": "update_document_style", "margin_top": 1}, S, H,
 {"type": "insert_image", "index": 1, "image_uri": "https://example.com/a.png"}, {"type": "insert_person", "index": 1, "email": "user@example.com"},
 {"type": "insert_date", "index": 1, "date": "2026-01-02"},
 {"type": "create_dropdown_definition", "title": "t", "options": [{"display_value": "a"}, {"display_value": "b"}]},
 {"type": "insert_dropdown", "index": 1, "dropdown_definition_id": "kix.abcd"}]
show("operation types tried with tab_id", str(len({o["type"] for o in ops})))
lost = [o["type"] for o in ops if batch(svc, {**o, "tab_id": "t.child"}).count("t.child") == 0]
show("operations that lose tab_id", ", ".join(lost) or "none")

M, HP, TEST = "gdocs/managers/batch_operation_manager.py", "gdocs/docs_helpers.py", "tests/gdocs/test_batch_tab_targeting.py"
mutant("section style without the tab", HP, '_build_range(start_index, end_index, tab_id),\n            "sectionStyle"', '_build_range(start_index, end_index),\n            "sectionStyle"', TEST)
mutant("no default break for a tab", HP, "    if tab_id and section_break_index is None:\n        section_break_index = 0\n", "", TEST)
mutant("break without the tab", HP, '            request["sectionBreakLocation"]["tabId"] = tab_id\n', "            pass\n", TEST)
mutant("check reads the first tab", M, 'tab = _target_document_tab(doc, op.get("tab_id"))', "tab = _target_document_tab(doc, None)", TEST)
mutant("no tabs in the read", M, "            .get(documentId=document_id, includeTabsContent=True)\n            .execute\n        )\n\n        style_field_map", "            .get(documentId=document_id)\n            .execute\n        )\n\n        style_field_map", TEST)
mutant("no tab_id reads the document, not the first tab", M, "    return _first_document_tab(tabs) if tabs else doc\n", "    return doc\n", TEST)
mutant("every operation uses the tab of the first", M, 'tab = _target_document_tab(doc, op.get("tab_id"))', 'tab = _target_document_tab(doc, create_ops[0].get("tab_id"))', TEST)
mutant("unknown tab not reported", M, """                return f"Tab '{op.get('tab_id')}' not found in document {document_id}."
            section_breaks""", """                tab = _first_document_tab(doc.get("tabs", []))
            section_breaks""", TEST)
