# -*- coding: utf-8 -*-
"""Renderiza reporte.html a PDF con numeracion de pagina."""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = "file:///" + os.path.join(HERE, "reporte.html").replace("\\", "/")
PDF = os.path.join(HERE, "ENIGMA-Reporte-Tecnico-de-Cierre.pdf")

FOOTER = """
<div style="width:100%; font-family:'Segoe UI',sans-serif; font-size:7pt; color:#8a8982;
            padding:0 15mm; display:flex; justify-content:space-between;">
  <span>ENIGMA: ML Challenge &middot; Hack with DSC &middot; reporte t&eacute;cnico de cierre</span>
  <span><span class="pageNumber"></span> / <span class="totalPages"></span></span>
</div>"""
HEADER = '<div style="display:none"></div>'

with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto(SRC, wait_until="networkidle")
    page.pdf(path=PDF, format="A4", print_background=True,
             display_header_footer=True, header_template=HEADER, footer_template=FOOTER,
             margin={"top": "16mm", "right": "15mm", "bottom": "17mm", "left": "15mm"})
    browser.close()

print("PDF:", PDF, os.path.getsize(PDF), "bytes")
