"""Zero-dependency local web app for the Boston Census Data Entry Agent."""

from __future__ import annotations

import base64
import html
import json
import os
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote

from agent import CensusEntryAgent
from batch import add_cross_file_checks, master_csv, process_file
from llm_agent import LLMToolLoopAgent
from tools import STATUS_INFO

FORMS = json.loads((Path(__file__).parent / "sample_data" / "forms.json").read_text())


def page(message: str = "") -> str:
    options = "".join(f'<option value="{html.escape(form["id"])}">{html.escape(form["id"])}</option>' for form in FORMS)
    default_text = html.escape(FORMS[0]["text"])
    form_map = json.dumps({form["id"]: form["text"] for form in FORMS}).replace("</", "<\\/")
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Boston Census Data Entry Agent</title>
<style>
body{{font-family:Arial,sans-serif;max-width:1080px;margin:0 auto;padding:0 20px 42px;color:#202938;background:#f4f7f8}}.topbar{{margin:0 -20px 28px;padding:22px 40px;background:linear-gradient(135deg,#0b1f3a,#154734);color:white;display:flex;justify-content:space-between;align-items:center;box-shadow:0 4px 14px #102a4326}}.brand{{display:flex;gap:14px;align-items:center}}.seal{{width:44px;height:44px;border:2px solid #dcecff;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:12px}}.brand h1{{font-size:21px;margin:0}}.brand p{{font-size:12px;margin:4px 0 0;color:#c9d8eb}}.top-badge{{padding:8px 12px;border:1px solid #7fb7a0;border-radius:18px;color:#d9f2e4;font-size:12px;font-weight:700}}h2{{color:#0b1f3a;margin-top:4px}}h3{{color:#154734}}
textarea{{width:100%;height:180px;font-family:monospace;border:1px solid #cfd6df;border-radius:6px;padding:10px;box-sizing:border-box}}
button{{background:#154734;color:white;border:0;padding:12px 18px;border-radius:5px;cursor:pointer;font-weight:700}}button.secondary{{background:#eef3f5;color:#154734;border:1px solid #cfd6df}}
select{{padding:8px}}.card{{border:1px solid #d5d9df;border-radius:8px;padding:18px;margin:18px 0;background:white;box-shadow:0 2px 8px #102a4310}}
.ok{{color:#176b3a}}.warn{{color:#9a5b00}}.bad{{color:#a32626}}pre{{white-space:pre-wrap;background:#f5f6f8;padding:14px;border-radius:5px;overflow:auto}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:8px;text-align:left;vertical-align:top}}th{{background:#f5f6f8}}
.legend{{display:flex;gap:12px;flex-wrap:wrap;margin:10px 0 0}}.legend span{{padding:6px 9px;border-radius:14px;font-size:12px;font-weight:700}}.legend .approved{{background:#e8f7f0;color:#176b3a}}.legend .ready{{background:#fff4dc;color:#9a5b00}}.legend .blocked{{background:#fff0f1;color:#a32626}}
.status-card{{border-left:6px solid #627d98}}.status-card.approved{{border-left-color:#176b3a}}.status-card.ready_for_review{{border-left-color:#d99a00}}.status-card.needs_review{{border-left-color:#b52b3b}}
.status-explainer{{background:#f5f8fa;border-radius:6px;padding:10px;margin:8px 0 16px;color:#3f5368}}.field-table{{margin:10px 0 16px}}.field-table td:first-child{{font-weight:700;width:250px}}.upload-row{{display:flex;gap:12px;align-items:center;flex-wrap:wrap;margin:10px 0}}.upload-label{{display:inline-block;background:#eef3f5;color:#154734;border:1px solid #cfd6df;padding:10px 14px;border-radius:5px;font-weight:700;cursor:pointer}}.upload-label input{{display:none}}.hero-copy{{font-size:15px;color:#536173;margin-top:-8px}}
.field-row.issue-error{{background:#fff0f1}}.field-row.issue-review,.field-row.issue-warning{{background:#fff8ea}}.field-row.issue-error td:first-child,.field-row.issue-review td:first-child,.field-row.issue-warning td:first-child{{border-left:5px solid #b52b3b}}.field-row.issue-review td:first-child,.field-row.issue-warning td:first-child{{border-left-color:#d99a00}}
.issue-badge{{display:inline-block;margin-left:8px;padding:3px 7px;border-radius:10px;font-size:11px;background:#fff0f1;color:#a32626}}.sample-actions{{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}}.sample-note{{font-size:13px;color:#627d98;margin-top:8px}}
.field-table th[scope="row"]{{width:35%;background:transparent;font-weight:600}}.field-table .field-group th{{background:#eaf0f3;color:#0b1f3a}}.field-row:target{{outline:2px solid #536173;outline-offset:-2px}}.field-note{{display:block;margin-top:4px;font-size:13px;color:#653700}}.issue-error .field-note{{color:#a32626}}details{{margin-top:12px}}summary{{cursor:pointer;color:#154734;font-weight:600}}
</style>
<script>
const forms={form_map};
function loadForm(){{document.getElementById('formtext').value=forms[document.getElementById('formid').value];}}
function readFile(){{const f=document.getElementById('upload').files[0];if(f&&!f.type.startsWith('image/')&&f.type!=='application/pdf'){{const r=new FileReader();r.onload=()=>document.getElementById('formtext').value=r.result;r.readAsText(f);}}else if(f){{document.getElementById('formtext').value='Binary file selected: '+f.name+'. Check live OpenAI mode to process it.';}}}}
async function submitJSON(payload){{const response=await fetch('/process',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify(payload)}});document.open();document.write(await response.text());document.close();}}
async function runSample(id){{await submitJSON({{text:forms[id],live_llm:false}});}}
async function runSampleBatch(){{const files=Object.entries(forms).map(([id,text])=>({{filename:id+'.txt',mime_type:'text/plain',text:text}}));await submitJSON({{files:files,live_llm:false}});}}
async function submitEntry(event){{const files=[...document.getElementById('upload').files];if(!files.length)return;event.preventDefault();const live=document.querySelector('input[name=live_llm]').checked;const items=await Promise.all(files.map(f=>new Promise(resolve=>{{const reader=new FileReader();reader.onload=()=>resolve({{filename:f.name,mime_type:f.type,data_url:reader.result}});reader.readAsDataURL(f);}})));await submitJSON({{files:items,live_llm:live}});}}
</script></head><body>
<header class="topbar"><div class="brand"><div class="seal">BOS</div><div><h1>Boston Census Data Entry Agent</h1><p>AI-assisted intake · human-reviewed export</p></div></div><div class="top-badge">FICTIONAL DATA DEMO</div></header>
<p class="hero-copy">A supervised workflow that extracts fields, validates records, and keeps uncertain information visible for staff review.</p>
<div class="card"><label for="formid">Choose a sample form:</label> <select id="formid" onchange="loadForm()">{options}</select>
<p>Upload one or many <strong>.txt</strong>, <strong>.csv</strong>, <strong>.json</strong>, <strong>.pdf</strong>, <strong>.png</strong>, or <strong>.jpg</strong> files:</p><input type="file" id="upload" multiple accept=".txt,.csv,.json,.pdf,.png,.jpg,.jpeg" onchange="readFile()">
<form id="entryform" method="post" action="/process" onsubmit="submitEntry(event)"><textarea id="formtext" name="formtext">{default_text}</textarea><br><label><input type="checkbox" name="live_llm" value="yes"> Use live OpenAI agent (required for PDF/image files)</label><br><br><button>Run census entry agent</button></form></div>
<div class="card"><h2>Try the fictional samples</h2><p>Test the workflow immediately without installing Python or preparing files.</p><div class="sample-actions"><button class="secondary" onclick="runSample('FORM-001')">Run FORM-001 · approved</button><button class="secondary" onclick="runSample('FORM-002')">Run FORM-002 · review</button><button class="secondary" onclick="runSample('FORM-003')">Run FORM-003 · blocked</button><button onclick="runSampleBatch()">Run sample batch</button></div><p class="sample-note">All sample records are fictional. The batch button produces one consolidated review table and master CSV export.</p></div>
{message}<div class="card"><h2>What this prototype demonstrates</h2><p>The agent extracts fields, validates the result, shows the exact field requiring attention, records its tool calls, and routes uncertain or invalid records to human review.</p><div class="legend"><span class="approved">Approved for export</span><span class="ready">Ready for human review</span><span class="blocked">Blocked — needs human review</span></div></div>
</body></html>"""


def field_anchor(field: str) -> str:
    return "".join(char if char.isalnum() else "-" for char in field.lower())


FIELD_LABELS = {
    "address": "Household address",
    "household_address": "Household address",
    "date_completed": "Date completed",
    "resident_count": "Number of residents",
    "residents": "Resident list",
    "name": "Name",
    "date_of_birth": "Date of birth",
    "eligible_voter": "Eligible voter",
    "document": "Source document",
    "file": "Source file",
    "agent": "Processing",
    "record": "Record",
}


def field_label(field: str) -> str:
    resident_field = re.fullmatch(r"resident_(\d+)\.(.+)", field)
    if resident_field:
        number, label = resident_field.groups()
        return f"Resident {number} · {field_label(label)}"
    return FIELD_LABELS.get(field, field.replace("_", " ").capitalize())


def render_result(result: dict) -> str:
    status = result["status"]
    css = "ok" if status == "approved" else "warn" if status == "ready_for_review" else "bad"
    info = STATUS_INFO.get(status, {"label": status, "description": "Review the record before continuing."})
    audit = "<table><tr><th>Step</th><th>Tool</th><th>Result</th></tr>" + "".join(
        f"<tr><td>{a['step']}</td><td>{html.escape(a['tool'])}</td><td>{html.escape(a['result'])}</td></tr>" for a in result["audit"]
    ) + "</table>"
    record_json = html.escape(json.dumps(result["record"], indent=2))
    issue_by_field = {}
    for issue in result["issues"]:
        field = issue.get("field", "record")
        if field == "address":
            field = "household_address"
        issue_by_field.setdefault(field, []).append(issue)

    visible_fields = set()

    def field_row(field: str, value: object, label: str) -> str:
        visible_fields.add(field)
        field_issues = issue_by_field.get(field, [])
        issue_class = ""
        if field_issues:
            issue_class = " issue-error" if any(i["severity"] == "error" for i in field_issues) else " issue-review"
        notes = "".join(f"<span class='field-note'>{html.escape(i['message'])}</span>" for i in field_issues)
        if isinstance(value, bool):
            value = "Yes" if value else "No"
        elif value is None or value == "":
            value = "Not provided"
        elif isinstance(value, str) and value.strip().upper() in {"UNKNOWN", "NA", "N/A"}:
            value = "Unknown"
        return (
            f"<tr id='field-{field_anchor(field)}' class='field-row{issue_class}'>"
            f"<th scope='row'>{html.escape(label)}</th><td>{html.escape(str(value))}{notes}</td></tr>"
        )

    record = result["record"]
    rows = [
        field_row(field, record.get(field, fallback), field_label(field))
        for field, fallback in (
            ("household_address", record.get("address")),
            ("date_completed", None),
            ("resident_count", None),
        )
    ]
    for index, resident in enumerate(record.get("residents", []), start=1):
        rows.append(f"<tr class='field-group'><th colspan='2'>Resident {index}</th></tr>")
        for field in ("name", "date_of_birth", "eligible_voter"):
            rows.append(field_row(f"resident_{index}.{field}", resident.get(field), field_label(field)))

    review_items = []
    for field, field_issues in issue_by_field.items():
        label = html.escape(field_label(field))
        if field in visible_fields:
            label = f"<a href='#field-{field_anchor(field)}'>{label}</a>"
        for issue in field_issues:
            review_items.append(f"<li><strong>{label}</strong> — {html.escape(issue['message'])}</li>")
    review = f"<h3>Fields requiring attention</h3><ul>{''.join(review_items)}</ul>" if review_items else ""
    return (
        f"<div class='card status-card {html.escape(status)}'><h2 class='{css}'>{html.escape(info['label'])}</h2>"
        f"<div class='status-explainer'>{html.escape(info['description'])}</div>{review}"
        f"<h3>Extracted fields</h3><table class='field-table'>{''.join(rows)}</table>"
        f"<details><summary>View structured data</summary><pre>{record_json}</pre></details>"
        f"<details><summary>View agent audit trail</summary>{audit}</details></div>"
    )


def render_batch(results: list[dict]) -> str:
    rows = []
    for item in results:
        result = item["result"]
        status = result["status"]
        label = STATUS_INFO.get(status, {}).get("label", status)
        fields = dict.fromkeys(field_label(issue.get("field", "record")) for issue in result.get("issues", []))
        rows.append(
            f"<tr><td>{html.escape(item['filename'])}</td><td>{html.escape(label)}</td>"
            f"<td>{html.escape(', '.join(fields) or '—')}</td><td>{len(result.get('issues', []))}</td></tr>"
        )
    csv_data = quote(master_csv(results))
    return f"<div class='card'><h2>Batch complete</h2><p>Processed {len(results)} file(s). Use the review focus column to find the exact field requiring attention before using the export.</p><table><tr><th>Source file</th><th>Status</th><th>Review focus</th><th>Issue count</th></tr>{''.join(rows)}</table><p><a download='boston_census_master.csv' href='data:text/csv;charset=utf-8,{csv_data}'>Download master CSV</a></p><div class='legend'><span class='approved'>Approved for export</span><span class='ready'>Ready for human review</span><span class='blocked'>Blocked — needs human review</span></div></div>"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page().encode())

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length)
        if self.headers.get("Content-Type", "").startswith("application/json"):
            payload = json.loads(raw_body.decode())
            if "files" in payload:
                results = []
                for file_item in payload["files"]:
                    try:
                        result = process_file(file_item, bool(payload.get("live_llm")))
                    except Exception as error:
                        result = {"status": "needs_review", "record": {}, "issues": [{"field": "agent", "severity": "error", "message": str(error)}], "audit": [], "exported": False}
                    results.append({"filename": file_item.get("filename", "upload"), "result": result})
                add_cross_file_checks(results)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(page(render_batch(results)).encode())
                return
            mime_type = payload.get("mime_type", "")
            live_llm = payload.get("live_llm", False)
            if mime_type == "application/pdf" or mime_type.startswith("image/"):
                try:
                    result = LLMToolLoopAgent().run_uploaded(payload.get("filename", "upload"), mime_type, payload.get("data_url", "")) if live_llm else {"status": "needs_review", "record": {}, "issues": [{"field": "file", "severity": "error", "message": "PDF and image files require live OpenAI mode."}], "audit": [], "exported": False}
                except Exception as error:
                    result = {"status": "needs_review", "record": {}, "issues": [{"field": "agent", "severity": "error", "message": str(error)}], "audit": [{"step": 1, "tool": "live_llm", "result": "The live agent could not run"}], "exported": False}
            else:
                encoded = payload.get("data_url", "")
                form_text = base64.b64decode(encoded.split(",", 1)[-1]).decode(errors="replace") if encoded else payload.get("text", "")
                result = LLMToolLoopAgent().run(form_text) if live_llm else CensusEntryAgent().run(form_text)
        else:
            parsed = parse_qs(raw_body.decode())
            form_text = parsed.get("formtext", [""])[0]
            if "live_llm" in parsed:
                try:
                    result = LLMToolLoopAgent().run(form_text)
                except Exception as error:
                    result = {"status": "needs_review", "record": {}, "issues": [{"field": "agent", "severity": "error", "message": str(error)}], "audit": [{"step": 1, "tool": "live_llm", "result": "The live agent could not run"}], "exported": False}
            else:
                result = CensusEntryAgent().run(form_text)
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page(render_result(result)).encode())

    def log_message(self, *_args):
        return


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    print(f"Boston Census Agent running at http://{host}:{port}")
    HTTPServer((host, port), Handler).serve_forever()
