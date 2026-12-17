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

def flow(steps):
    table = doc.add_table(rows=0, cols=1)
    table.autofit = False
    table.columns[0].width = Inches(6.5)
    for i, (title, description) in enumerate(steps):
        cell = table.add_row().cells[0]
        cell.width = Inches(6.5)
        shade = OxmlElement("w:shd")
        shade.set(qn("w:fill"), "E5F2FC" if i % 2 == 0 else "F0F7FC")
        cell._tc.get_or_add_tcPr().append(shade)
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(3)
        p.add_run(title + "  ").bold = True
        p.add_run(description)
        if i < len(steps) - 1:
            p = table.add_row().cells[0].paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_after = Pt(0)
            p.add_run("↓")

doc.add_paragraph("IQ WorkHub proof of concept", "Title")
doc.add_paragraph("Proposal for the delivery team")
doc.add_heading("What we propose", 1)
doc.add_paragraph("Build a shared workspace where a developer or tester can ask a question in everyday language and see the change, its owner, related code and available status. Add a team ownership sheet to help people coordinate before manually copying build files.")
doc.add_heading("How work happens today", 1)
flow([
    ("1. Change arrives", "Jira or CSM records the request."),
    ("2. Developer makes the change", "Clone GitLab master into Visual Studio, edit the C#/.NET Framework project and push a new branch. Master remains unmerged during QA."),
    ("3. QA in UAT", "Copy the development build files and replace the files in UAT. Testers validate the change."),
    ("4. Release instructions", "After QA approval, the developer records production release instructions on the Jira or CSM case."),
    ("5. Manual production release", "The release team follows the instructions and copies the approved UAT build to production. SQL or Oracle scripts may also need to run on the three servers as required."),
])
doc.add_paragraph("The exact script execution targets and approval steps need confirmation from the release and database owners.")
doc.add_page_break()
doc.add_heading("The assistant is the main feature", 1)
doc.add_paragraph("A user asks a question such as “Who is working on the customer export change?” The assistant finds records the user may access and explains the answer in plain language. Each answer should show the records that support it and say when information is missing.")
flow([
    ("1. Ask", "Enter a ticket ID or a question in the WorkHub search box."),
    ("2. Find evidence", "WorkHub checks Jira, CSM and GitLab for matching records and linked branches."),
    ("3. Explain", "An approved language model summarizes the retrieved information. WorkHub shows source references for verification."),
])
doc.add_heading("Example answer", 1)
doc.add_paragraph("“PROJ-1842 is blocked and assigned to Priya. Related GitLab request !934 is awaiting review. CSM-8910 references the change.” These are fictional records for demonstration.")
doc.add_heading("What the prototype does today", 1)
doc.add_paragraph("It retrieves linked sample records using local search rules and can summarize them through a configured model endpoint. Live Jira and CSM retrieval, corporate sign-in and permission checks still need implementation. A model cannot know current status without connected sources.")
doc.add_page_break()
doc.add_heading("Ownership sheet and release coordination", 1)
doc.add_paragraph("The ownership sheet lists each change, project, owner, stage and source. Filter by owner or project and export the visible rows as CSV for Excel. The current sheet contains sample records. A live version needs agreed project and ownership fields from the source systems.")
doc.add_heading("Where it helps", 1)
doc.add_paragraph("Before editing or copying a build, a developer can check who is working on the same resource. Source control analysis can flag shared file paths between open requests. The team can coordinate a branch update or agree who goes first. A shared claim helps people coordinate but cannot stop a manual overwrite.")
doc.add_paragraph("WorkHub can fingerprint local build files for comparison. It has no access to UAT or production servers. It does not copy files, run database scripts, verify remote deployments or approve releases.")
doc.add_heading("Expected benefits to measure", 1)
for line in [
    "Time spent finding a change owner and its related code.",
    "Number of overlapping changes identified before manual copying.",
    "Accuracy of assistant answers and whether users can verify each source.",
    "Time needed to prepare a team ownership report.",
]:
    doc.add_paragraph(line, "List Bullet")
doc.add_paragraph("These are proposed measures. Agree a baseline and success thresholds with the pilot team before evaluating results.")
doc.add_page_break()
doc.add_heading("What we need from IQVIA", 1)
for label, detail in [
    ("Team sponsor", "Nominate a pilot team and a point of contact for developers, QA and release coordination."),
    ("Jira and CSM access", "Confirm the CSM product and provide approved read-only sandbox APIs, sample fields and a way to link cases to changes."),
    ("GitLab access", "Provide selected sandbox repositories and read-only access to branches, merge requests and changed files. GitHub is optional if used by the team."),
    ("Identity and permissions", "Provide the corporate sign-in method and rules for checking each user’s access to source records."),
    ("AI access", "Provide an approved model endpoint and secret-management process. Confirm whether Cursor SDK use is permitted or a corporate model service is preferred."),
    ("Hosting and review", "Identify an approved hosting environment. Agree data retention, audit requirements and security review before enabling real data."),
]:
    p = doc.add_paragraph()
    p.add_run(label + ". ").bold = True
    p.add_run(detail)
doc.add_heading("Decision requested", 1)
doc.add_paragraph("Approve a limited read-only pilot using synthetic or approved sandbox data. Review answer accuracy, source access and coordination benefits with the pilot team before deciding on a wider rollout.")
doc.save(Path(__file__).resolve().parents[1] / "WorkHub-POC-Proposal-v2.docx")
