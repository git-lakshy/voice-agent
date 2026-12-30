"""Turn integration_design.md into a one-page PDF. Needs: pip install markdown weasyprint"""

from pathlib import Path

import markdown
from weasyprint import HTML

DOCS = Path(__file__).parent
STYLE = """@page{size:A4;margin:9mm 11mm} body{font:9pt/1.33 Arial,'Liberation Sans',sans-serif;color:#111}
h1{font-size:13pt;margin:0 0 3pt} p{margin:3.5pt 0} table{border-collapse:collapse;width:100%;margin:2pt 0 4pt}
td,th{border:.5pt solid #999;padding:1.7pt 4pt;text-align:left;vertical-align:top} th{background:#eee}
code{font-size:8.2pt} img{display:block;margin:0 auto;max-height:58mm;max-width:100%}"""
body = markdown.markdown((DOCS / "integration_design.md").read_text(encoding="utf-8"), extensions=["tables"])
HTML(string=f"<style>{STYLE}</style>{body}", base_url=str(DOCS)).write_pdf(DOCS / "integration_design.pdf")
