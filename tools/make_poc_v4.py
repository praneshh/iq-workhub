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

def p(text):
    doc.add_paragraph(text)

def h(text):
    doc.add_heading(text, 1)

def shade(cell, color):
    sh = OxmlElement("w:shd")
    sh.set(qn("w:fill"), color)
    cell._tc.get_or_add_tcPr().append(sh)

def flow(steps):
    t = doc.add_table(rows=0, cols=1)
    t.autofit = False
    t.columns[0].width = Inches(6.5)
    for i, (label, detail) in enumerate(steps):
        cell = t.add_row().cells[0]
        cell.width = Inches(6.5)
        shade(cell, "DCEEF9" if i % 2 == 0 else "EEF6FC")
        para = cell.paragraphs[0]
        para.paragraph_format.space_after = Pt(3)
        para.add_run(label + "  ").bold = True
        para.add_run(detail)
        if i < len(steps) - 1:
            para = t.add_row().cells[0].paragraphs[0]
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            para.paragraph_format.space_after = Pt(0)
            para.add_run("↓")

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
p("Proposal for the IQVIA .NET delivery team")
h("The demonstration")
p("We propose a local demonstration of a shared workspace for finding change status and ownership. The presenter already has access credentials for the systems. The team would continue its existing manual release process.")
h("Why this matters")
p("A developer may need to check Jira or CSM for a request, GitLab for a branch, and a shared sheet for the person working on a portal. Two developers can copy overlapping build files and overwrite one another. WorkHub would bring the available information together so people can coordinate earlier.")
h("How a change moves today")
flow([
    ("Request", "Jira or CSM records the change."),
    ("Development", "A developer clones master in Visual Studio, edits the C#/.NET Framework project and pushes a new GitLab branch. Master remains unmerged during QA."),
    ("QA", "The team manually copies build files to UAT. Testers validate the change."),
    ("Release", "After QA approval, the developer adds production instructions to the case. The release team copies the approved build to production and follows any required database script instructions."),
])
p("The team reports three servers. Confirm the exact SQL or Oracle execution targets and approval steps with the release owners.")
doc.add_page_break()
h("What the assistant does")
p("An assistant lets a person ask a question in everyday language. The current demonstration does not require an LLM. It uses ticket IDs and search terms to retrieve records, then formats a clear answer with source links. A language model is an optional future enhancement.")
flow([
    ("1. Ask", "“What is happening with PROJ-1842, and who owns it?”"),
    ("2. Find", "WorkHub searches the approved Jira, CSM and GitLab sources for matching records."),
    ("3. Explain", "WorkHub shows a summary and source links. Open the source to verify it."),
])
h("An example answer")
p("“PROJ-1842 is blocked and assigned to Priya. Related GitLab request !934 is in review.” These are fictional records for illustration. If a source is unavailable, the assistant should show a warning.")
h("What works in the pilot")
p("Demo mode uses fictional records. Live mode reads selected Jira projects, a scoped ServiceNow CSM table and configured GitLab projects. The current assistant works without an LLM and answers using retrieved records. An approved model could improve conversational understanding later. Cross-system links need verification and the assistant cannot infer missing facts.")
doc.add_page_break()
h("Who is working on each portal")
p("The ownership matrix follows the team’s spreadsheet pattern. Each row represents a client and each component has a name and status. The team can edit sample cells and export a CSV for Excel.")
table(["Client", "SP name", "SP status", "Admin status"], [
    ["Client A", "Developer A", "In Dev", "Unassigned"],
    ["Client B", "Developer B", "In UAT", "QA Completed"],
    ["Client C", "Unassigned", "Waiting for CAB Approval", "CAB Approved"],
])
p("These are examples. Matrix edits are saved in the current browser. Shared editing and automatic synchronization with the corporate sheet are future work.")
h("Release status")
flow([
    ("Development and QA", "In Dev → In UAT → QA Completed"),
    ("Approval", "Waiting for CAB Approval → CAB Approved"),
    ("Production", "Prod in Progress → Released to Prod"),
])
p("The team sets these statuses. WorkHub does not approve releases or run scripts. A blocked item can be marked separately.")
doc.add_page_break()
h("How this could reduce overwrites")
p("Before changing a portal, a developer checks the ownership matrix and open merge requests. Shared file paths can indicate overlapping work. The developers agree who changes the files first and which branch to update from.")
flow([
    ("Check ownership", "Find the client, component and current developer."),
    ("Review overlap", "Compare changed file paths across open requests in the same repository and target branch."),
    ("Coordinate", "Contact the owner and agree on the branch and sequence before copying files."),
])
p("A shared claim is a coordination signal. Direct manual copying can still overwrite files. WorkHub does not connect to UAT or production, inspect remote folders, or run SQL or Oracle scripts.")
h("Expected benefits")
for text in [
    "Developers can find an owner and related work faster.",
    "QA can see the reported stage and locate the source record.",
    "Release coordinators can review ownership and outstanding approvals.",
]:
    doc.add_paragraph(text, "List Bullet")
p("These are expected benefits. The pilot will measure whether they occur.")
doc.add_page_break()
h("Using existing access")
p("The presenter can configure existing authorized credentials on the corporate laptop. No credentials need to be shared with the team or included in this proposal.")
table(["Connection", "Local configuration"], [
    ["Jira", "Enter the base URL, allowed project keys, API path and supported token type in .env."],
    ["CSM", "For ServiceNow, enter the instance URL, case table, field mapping, scoped query and supported credential."],
    ["GitLab", "Enter the API root, selected project IDs and a read-only personal access token if permitted."],
    ["AI", "Not required for the demonstration. An approved model endpoint is optional for a future conversational enhancement."],
])
p("A personal access token (PAT) acts with the permissions granted to its owner. Use a read-only, limited-scope token where supported. Keep tokens in the corporate secret store or local ignored .env file as permitted. Never paste them into chat, commit them or display them in a demo.")
p("The local demo has no sign-in. Keep the services bound to localhost on the authorized laptop. Shared deployment would require corporate authentication and per-user authorization.")
doc.add_page_break()
h("How to run the demonstration")
p("Install the approved Node.js and Python versions. Follow the README to install dependencies, copy the environment template and start the API and interface on localhost.")
flow([
    ("First", "Demonstrate the fictional example in demo mode."),
    ("Then", "Configure the approved endpoints and switch to live mode. Restart the API. No model key is needed."),
    ("Verify", "Ask a known ticket question, open its source links and compare the status with the original record."),
])
h("How to judge the pilot")
p("Time the same status and ownership questions with and without WorkHub. Ask users to verify each answer against the source. Record useful overlap warnings and false positives. Agree success thresholds before the pilot.")
h("Next step")
p("Run the local read-only demonstration with existing authorized access. Review answer accuracy and team feedback before considering wider deployment.")
doc.save(Path(__file__).resolve().parents[1] / "WorkHub-POC-Proposal-v6.docx")
