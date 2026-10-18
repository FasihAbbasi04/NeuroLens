"""Builds the PDF versions of the team documents with Microsoft Edge (headless):
  docs/SETUP_GUIDE.md                  -> docs/SETUP_GUIDE.pdf
  docs/codebase_guide/guide.html       -> docs/CODEBASE_GUIDE.pdf
  docs/supervisor_report/report.html   -> docs/supervisor_report/NeuroLens_Progress_Report.pdf
  docs/ethics/study_protocol.html      -> docs/ethics/NeuroLens_Study_Protocol.pdf
  docs/ethics/consent_form.html        -> docs/ethics/NeuroLens_Consent_Form.pdf
  docs/paper/paper.html                -> docs/paper/NeuroLens_Paper_Draft.pdf

Usage: python docs/make_pdfs.py [setup|codebase|report|ethics|paper ...]   (default: all)
"""
import subprocess
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
EDGE = next(p for p in [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
                        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe")] if p.exists())

STYLE = """<style>
@page { size: A4; margin: 16mm 16mm 16mm 16mm; }
body { font: 10.5pt/1.5 "Segoe UI", Calibri, Arial, sans-serif; color: #15222B; margin: 0; }
h1 { font-size: 22pt; color: #0E6B66; margin: 0 0 6pt; }
h2 { font-size: 14pt; color: #0E6B66; border-bottom: 1.5pt solid #0E6B66; padding-bottom: 3pt; margin: 16pt 0 6pt; break-after: avoid; }
h3 { font-size: 11.5pt; margin: 10pt 0 4pt; }
table { border-collapse: collapse; width: 100%; font-size: 9.3pt; margin: 4pt 0 8pt; }
th, td { border: 0.6pt solid #CDD6DA; padding: 4pt 6pt; text-align: left; vertical-align: top; }
th { background: #E1F1EF; }
tr { break-inside: avoid; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #F1F4F5; padding: 0 2pt; }
pre { background: #F4F7F7; border: 0.6pt solid #CDD6DA; border-radius: 4pt; padding: 6pt 8pt; break-inside: avoid; }
pre code { background: none; }
blockquote { margin: 6pt 0; padding: 6pt 10pt; background: #E1F1EF; border-left: 4pt solid #0E6B66; }
hr { border: none; border-top: 0.6pt solid #CDD6DA; margin: 10pt 0; }
a { color: #1F4E9C; }
.head { display: flex; justify-content: space-between; align-items: center; border-left: 5pt solid #0E6B66; padding: 4pt 0 4pt 12pt; margin-bottom: 8pt; }
.meta { color: #44525C; font-size: 9.5pt; }
</style>"""


def edge_pdf(html: Path, pdf: Path):
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", html.resolve().as_uri()], check=True, capture_output=True)
    print("wrote", pdf, f"{pdf.stat().st_size // 1024} KB")


def setup():
    import markdown

    md = (DOCS / "SETUP_GUIDE.md").read_text(encoding="utf-8")
    title, body = md.split("\n", 1)
    html = markdown.markdown(body, extensions=["tables", "fenced_code"])
    page = f"""<!doctype html><html><head><meta charset="utf-8"><title>NeuroLens Setup Guide</title>{STYLE}</head><body>
<div class="head"><div><h1>{title.lstrip('# ')}</h1>
<div class="meta">FYP S26-022-R · FAST School of Computing, NUCES Islamabad<br>
Team: Fasih Shahid Abbasi (22I-2235), Hamza Ijaz (22I-2330), Ifrah Naseem (22I-2354)</div></div>
<img src="brand/nuces_logo.png" style="width:60pt;height:60pt"></div>
{html}</body></html>"""
    tmp = DOCS / "_setup_guide.html"
    tmp.write_text(page, encoding="utf-8")
    try:
        edge_pdf(tmp, DOCS / "SETUP_GUIDE.pdf")
    finally:
        tmp.unlink()


def codebase():
    edge_pdf(DOCS / "codebase_guide" / "guide.html", DOCS / "CODEBASE_GUIDE.pdf")


def report():
    edge_pdf(DOCS / "supervisor_report" / "report.html", DOCS / "supervisor_report" / "NeuroLens_Progress_Report.pdf")


def ethics():
    edge_pdf(DOCS / "ethics" / "study_protocol.html", DOCS / "ethics" / "NeuroLens_Study_Protocol.pdf")
    edge_pdf(DOCS / "ethics" / "consent_form.html", DOCS / "ethics" / "NeuroLens_Consent_Form.pdf")


def paper():
    edge_pdf(DOCS / "paper" / "paper.html", DOCS / "paper" / "NeuroLens_Paper_Draft.pdf")


if __name__ == "__main__":
    jobs = {"setup": setup, "codebase": codebase, "report": report, "ethics": ethics, "paper": paper}
    for name in sys.argv[1:] or jobs:
        jobs[name]()
