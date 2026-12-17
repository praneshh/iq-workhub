from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
for style in doc.styles:
    if style.type == 1:
        style.font.name = "Times New Roman"
        style.font.size = Pt(12)
        style.font.color.rgb = RGBColor.from_string("000000")
        fonts = style.element.get_or_add_rPr().rFonts
        if fonts is not None:
            for attr in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
                fonts.attrib.pop(qn("w:" + attr), None)
doc.styles["Normal"].paragraph_format.line_spacing = 1.1
doc.styles["Normal"].paragraph_format.space_after = Pt(6)
doc.styles["Title"].font.size = Pt(19)
doc.styles["Heading 1"].font.size = Pt(15)
for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
    border.set(qn("w:val"), "nil")

def para(text):
    doc.add_paragraph(text)

def heading(text):
    doc.add_heading(text, 1)

def shade(cell, color):
    sh = OxmlElement("w:shd")
    sh.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(sh)

def flow(steps):
    table = doc.add_table(rows=0, cols=1)
    table.autofit = False
    table.columns[0].width = Inches(6.5)
    for i, (title, detail) in enumerate(steps):
        cell = table.add_row().cells[0]
        cell.width = Inches(6.5)
        shade(cell, "DCEEF9" if i % 2 == 0 else "EEF6FC")
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        p.add_run(title + "  ").bold = True
        p.add_run(detail)
        if i < len(steps) - 1:
            p = table.add_row().cells[0].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.add_run("↓")

def table(headers, rows):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    for cell, text in zip(t.rows[0].cells, headers):
        cell.text = text
        shade(cell, "DCEEF9")
    for row in rows:
        for cell, text in zip(t.add_row().cells, row):
            cell.text = text

doc.add_paragraph("IQ WorkHub proof of concept", "Title")
para("A proposal for the .NET delivery team")
heading("The idea in plain language")
para("WorkHub would give the team one place to ask about a change, find its owner and see related code. It would also show who is working on each project. The goal is to reduce time spent searching and help developers coordinate before copying build files.")
heading("How a change moves today")
flow([
    ("Request", "A change arrives in Jira or CSM."),
    ("Development", "A developer clones GitLab master in Visual Studio, changes the C#/.NET Framework project and pushes a new branch. Master stays unmerged during QA."),
    ("QA", "Build files are copied from development and replaced in UAT. Testers check the change."),
    ("Approval", "After QA approval, the developer records production release instructions in Jira or CSM."),
    ("Production", "The release team follows the instructions and copies the approved build from UAT to production. Some changes also include SQL or Oracle scripts."),
])
para("The team reports three servers and manual script execution where needed. Release owners should confirm the exact database targets and approval steps.")
doc.add_page_break()
heading("How the assistant would help")
para("An AI assistant is a question box that understands ordinary sentences. It can turn a question into a search and explain the records it finds. It needs access to the relevant systems to know the current facts.")
flow([
    ("1. Ask", "“Who is working on PROJ-1842, and is it ready for QA?”"),
    ("2. Find", "WorkHub looks up the ticket and linked GitLab or CSM records that the signed-in user is allowed to see."),
    ("3. Explain", "An approved AI model summarizes the evidence in simple language. The answer shows the source records and flags missing information."),
])
heading("What the answer might look like")
para("“PROJ-1842 is blocked and assigned to Priya. Related GitLab request !934 is in review. CSM-8910 references the change. Check with Priya before changing the same files.”")
para("This is a fictional example. The assistant should say when a source is unavailable and let the user open the original record to check it.")
heading("What AI means here")
para("A language model helps interpret the question and write the summary. Jira, CSM and GitLab remain the sources of truth. The model should receive only the minimum approved information and must not invent a status or owner.")
doc.add_page_break()
heading("The ownership sheet")
para("The sheet gives the team a shared view of who is working on what. Users can filter by project, owner or ticket and export the visible rows for Excel.")
table(["Change", "Project", "Owner", "Stage"], [
    ["PROJ-1842", "Customer Insights", "Priya", "Development blocked"],
    ["!934", "Customer Insights", "Daniel", "Code review"],
    ["CSM-8910", "Customer Insights", "Alex", "QA waiting"],
])
para("These rows are examples. A live sheet would need project, owner and stage fields from approved sources. The team should agree how to represent shared ownership and missing fields.")
heading("Avoiding overlapping changes")
flow([
    ("Before editing", "Search the ticket or project and check active claims and open branches."),
    ("If files overlap", "Contact the other developer. Agree on the order of changes and which branch to update from."),
    ("Before copying", "Compare local build files and complete the manual release checklist. Follow the existing QA and release approvals."),
])
para("WorkHub can flag shared file paths and record reservations. It cannot stop someone copying files outside WorkHub. No UAT or production connection is proposed. It will not run SQL or Oracle scripts.")
doc.add_page_break()
heading("What we need from IQVIA")
table(["Request", "Why it matters"], [
    ["Pilot sponsor and team", "Choose a small group of developers, testers and release owners to review the workflow."],
    ["Jira and CSM sandbox access", "Confirm the CSM product and provide read-only access, example fields and ticket links."],
    ["GitLab sandbox access", "Provide read-only access to selected branches, merge requests and changed files."],
    ["Corporate sign-in", "Identify the sign-in method and rules for checking each user’s access to records."],
    ["Approved AI endpoint", "Choose a model service, confirm whether Cursor SDK is permitted and provide a secure way to manage keys."],
    ["Hosting and security review", "Provide an approved environment and agree on data retention, audit and access rules."],
])
heading("How we would test the benefit")
para("Ask pilot users to answer the same questions with and without WorkHub. Measure time to find the owner and status, check answers against source records, and review whether overlap warnings were useful. Measure the time to prepare the ownership sheet. Agree success thresholds before the pilot.")
heading("Decision requested")
para("Approve a limited read-only pilot using synthetic or approved sandbox data. Review the results and security findings before considering a wider rollout. The current prototype uses sample records and optional model summarization. Live Jira and CSM retrieval and corporate sign-in remain to be built.")
doc.save(Path(__file__).resolve().parents[1] / "WorkHub-POC-Proposal-v3.docx")
