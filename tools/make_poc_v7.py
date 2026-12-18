"""Build the current proposal from the reviewed Markdown source."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt

root = Path(__file__).resolve().parents[1]
doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
for name in ['Normal','Title','Heading 1','Heading 2']:
    doc.styles[name].font.name='Times New Roman'
doc.styles['Normal'].font.size=Pt(12)
doc.styles['Normal'].paragraph_format.space_after=Pt(6)
doc.styles['Normal'].paragraph_format.line_spacing=1.1
doc.styles['Title'].font.size=Pt(19)
doc.styles['Heading 1'].font.size=Pt(15)
diagram=False
diagram_index=0
flows=[['Ticket → Check ownership → Reserve component','Develop branch → Compare overlaps → Coordinate','Register commit + package + manifest → In UAT','QA Completed → Waiting for CAB Approval → CAB Approved','Prod in Progress → Confirm servers 1, 2 and 3 → Released to Prod'],['Fixed base commit → Branch A changed paths','Same base commit → Branch B changed paths','Intersect both path lists → Shared paths need coordination']]
for line in (root/'POC.md').read_text(encoding='utf-8').splitlines():
    if line.startswith('```'):
        if not diagram:
            table=doc.add_table(rows=0,cols=1)
            table.style='Table Grid'
            for step in flows[diagram_index]: table.add_row().cells[0].text=step
            diagram_index+=1
        diagram=not diagram
        continue
    if diagram or not line.strip(): continue
    if line.startswith('# '): doc.add_paragraph(line[2:],style='Title')
    elif line.startswith('## '): doc.add_heading(line[3:],level=1)
    else: doc.add_paragraph(line)
doc.core_properties.author='WorkHub'
doc.core_properties.title='IQ WorkHub coordinated manual delivery POC'
doc.save(root/'WorkHub-POC-Proposal-v7.docx')
