"""Render the committed assessment sources into consistent PDF reports."""
from pathlib import Path
import csv, json, re, xml.sax.saxutils as xml
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, Preformatted, KeepTogether
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from PIL import Image as PILImage

ROOT=Path(__file__).resolve().parents[1]; D=ROOT/'docs'
F=Path('/usr/share/fonts/truetype/dejavu')
for name,file in [('DV','DejaVuSans.ttf'),('DV-Bold','DejaVuSans-Bold.ttf'),('DV-Oblique','DejaVuSans-Oblique.ttf'),('DVM','DejaVuSansMono.ttf')]:
    pdfmetrics.registerFont(TTFont(name,str(F/file)))
pdfmetrics.registerFontFamily('DV',normal='DV',bold='DV-Bold',italic='DV-Oblique',boldItalic='DV-Bold')
ink=colors.HexColor('#19364b'); teal=colors.HexColor('#087d84'); grey=colors.HexColor('#526875')
sty={
    'title':ParagraphStyle('title',fontName='DV-Bold',fontSize=23,leading=28,textColor=ink,spaceAfter=10),
    'h2':ParagraphStyle('h2',fontName='DV-Bold',fontSize=13,leading=17,textColor=teal,spaceBefore=12,spaceAfter=5,keepWithNext=True),
    'h3':ParagraphStyle('h3',fontName='DV-Bold',fontSize=10.5,leading=14,textColor=ink,spaceBefore=8,spaceAfter=4,keepWithNext=True),
    'body':ParagraphStyle('body',fontName='DV',fontSize=10,leading=14.3,textColor=ink,spaceAfter=6,splitLongWords=True),
    'small':ParagraphStyle('small',fontName='DV',fontSize=8.4,leading=11.5,textColor=ink,spaceAfter=4,splitLongWords=True),
    'head':ParagraphStyle('head',fontName='DV-Bold',fontSize=8.4,leading=11,textColor=colors.white,splitLongWords=True),
    'cell':ParagraphStyle('cell',fontName='DV',fontSize=8.4,leading=11.5,textColor=ink,splitLongWords=True),
    'sub':ParagraphStyle('sub',fontName='DV',fontSize=10,leading=14,textColor=grey,spaceAfter=10),
    'mono':ParagraphStyle('mono',fontName='DVM',fontSize=8.1,leading=10.6,textColor=ink,spaceAfter=8),
}
def p(s,k='body'):
    s=xml.escape(str(s))
    s=re.sub(r'\*\*(.*?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'\*(.*?)\*',r'<i>\1</i>',s)
    return Paragraph(s,sty[k])

def table(rows,width,weights=None):
    n=len(rows[0]); weights=weights or ([.23,.77] if n==2 else [1]*n)
    vals=[[p(x,'head' if i==0 else 'cell') for x in r] for i,r in enumerate(rows)]
    t=Table(vals,colWidths=[width*w/sum(weights) for w in weights],repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),ink),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#eef5f6')]),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,0),(-1,0),.6,teal),('LINEBELOW',(0,1),(-1,-1),.25,colors.HexColor('#d8e4e6'))]))
    return t

def md(path,width,omit_title=True):
    out=[]; lines=path.read_text().splitlines(); i=0
    while i<len(lines):
        s=lines[i].strip(); i+=1
        if not s: continue
        if s.startswith('# '):
            if not omit_title: out.append(p(s[2:],'title'))
        elif s.startswith('## '):out.append(p(s[3:],'h2'))
        elif s.startswith('### '):out.append(p(s[4:],'h3'))
        elif s.startswith('|'):
            rs=[]
            while True:
                cells=[x.strip() for x in s.strip('|').split('|')]
                if not all(re.fullmatch(r'[: -]+',x) for x in cells):rs.append(cells)
                if i>=len(lines) or not lines[i].startswith('|'):break
                s=lines[i].strip();i+=1
            n=len(rs[0])
            wg=None
            if rs[0][0]=='ID' and n==4:wg=[.09,.10,.34,.47]
            elif rs[0][0]=='ID' and n==3:wg=[.12,.13,.75] if rs[0][1]=='MoSCoW' else [.1,.28,.62] if rs[0][1]=='Model' else [.13,.65,.22]
            elif n==5:wg=[.10,.10,.32,.31,.17]
            elif n==6:wg=[.12,.18,.11,.15,.17,.27]
            elif rs[0][0]=='Item':wg=[.44,.19,.37]
            
            if out and isinstance(out[-1],Paragraph): out[-1].keepWithNext=False
            out.extend([table(rs,width,wg),Spacer(1,8)])
        else:out.append(p(('• '+s[2:]) if s.startswith('- ') else s))
    return out

def make(filename,section,title,body,wide=False):
    size=landscape(A4) if wide else A4; w,h=size; width=w-84
    def decorate(c,doc):
        c.setFillColor(teal); c.rect(0,h-8,w,8,fill=1,stroke=0)
        c.setFont('DV-Bold',8); c.setFillColor(ink); c.drawString(42,h-29,'CRRS  /  SOFTWARE ENGINEERING PROJECT 1')
        c.setFont('DV',8); c.drawRightString(w-42,h-29,'AYSEL YUSIFOVA  |  M666i5')
        c.setStrokeColor(colors.HexColor('#ccdadd')); c.line(42,35,w-42,35)
        c.setFillColor(grey); c.drawString(42,21,section+'  |  Individual project · AI-assisted draft')
        c.drawRightString(w-42,21,f'Page {doc.page}')
    path=D/filename
    doc=SimpleDocTemplate(str(path),pagesize=size,leftMargin=42,rightMargin=42,topMargin=47,bottomMargin=47,title=title,author='Aysel Yusifova (AI-assisted study draft)',allowSplitting=True)
    story=[p(title,'title'),p('Campus Resource Reservation System  |  Aysel Yusifova  |  Group M666i5','sub')]+body(width,h-94)
    doc.build(story,onFirstPage=decorate,onLaterPages=decorate)
    return path

def csv_table(name,width,weights): 
    with (D/name).open(newline='') as f: return table(list(csv.reader(f)),width,weights)

make('Requirements_Specification.pdf','A · Requirements','A. Requirements Specification',lambda w,h:md(D/'requirements.md',w))

diagrams=[
('M01','Use case diagram','use_cases.png','Actor permissions are separated: borrowers request and cancel; coordinators register resources and review decisions. Authentication is required for ordinary actions.'),
('M02','Conceptual domain model','domain.png','Each reservation is associated with exactly one borrower and one resource. Time and status are lifecycle attributes of the reservation.'),
('M03','Reservation state machine','state_machine.png','Approval, rejection and cancellation are guarded; rejected and cancelled records are terminal. CR-01 requires a reason for rejection.'),
('M04','Conceptual entity-relationship diagram','erd_concept.png','User and resource are independent entities with one-to-many relationships to reservation.'),
('M05','Logical entity-relationship diagram (3NF)','erd_logical.png','Single-column keys, foreign keys, unique candidates and controlled values enforce identity and integrity. The nullable note supports the additive migration.'),
('M06','Design class diagram','design_classes.png','The Service Layer applies policy, Database Gateway manages transactions, and the CLI is the boundary. Principal is an identity value object.'),
('M07','System architecture','architecture.png','The local three-layer application isolates interaction, business rules and SQLite persistence.'),
('M08','Sequence: UC-01 Authenticate','seq01.png','The service verifies the stored digest and returns Principal; failed credentials exit without dispatching the command. The alt fragment shows failure.'),
('M09','Sequence: UC-02 Register resource','seq02.png','The coordinator submits resource fields; the service validates them and the gateway commits the new row.'),
('M10','Sequence: UC-03 Search availability','seq03.png','A read-only query excludes overlapping approved reservations after validating the UTC interval.'),
('M11','Sequence: UC-04 Request reservation','seq04.png','The write transaction verifies resource existence and availability before creating a pending request.'),
('M12','Sequence: UC-05 Review request','seq05.png','Serialized review checks conflict and reason guards; the alternative error path rolls back and leaves the reservation pending.'),
('M13','Sequence: UC-06 Cancel reservation','seq06.png','Ownership, future start and cancellable state are validated before writing CANCELLED.'),
('M14','Sequence: UC-07 List reservations','seq07.png','The query joins related records and filters results by borrower unless the actor is the coordinator.')]
def model_body(w,h):
    out=md(D/'models.md',w)
    for mid,title,file,caption in diagrams:
        path=D/'diagrams'/file
        iw,ih=PILImage.open(path).size
        ratio=min((w-12)/iw,(h-135)/ih)
        source='sequence_spec.json + scripts/render_diagrams.py' if file.startswith('seq') else file.replace('.png','.dot')
        out.extend([PageBreak(),p(mid+'  |  '+title,'h2'),p(caption),Spacer(1,5),Image(str(path),width=iw*ratio,height=ih*ratio),Spacer(1,8),p('Figure '+mid+' — '+title+'. Editable source: '+source,'small')])
    return out
make('Analysis_and_Design_Models.pdf','B · Analysis and design','B. Analysis and Design Models',model_body,True)

def test_body(w,h):
    d=json.loads((D/'evidence/coverage.json').read_text())['totals']
    perf=json.loads((D/'evidence/performance.json').read_text())
    return [
        p('Execution summary','h2'),
        table([['Metric','Actual observed result','Exit criterion'],['Test cases','30 passed / 0 failed','All expected tests pass'],['Statement coverage',f"{d['covered_lines']}/{d['num_statements']} · {100*d['covered_lines']/d['num_statements']:.1f}%",'Reported'],['Branch coverage',f"{d['covered_branches']}/{d['num_branches']} · {100*d['covered_branches']/d['num_branches']:.1f}%",'Reported'],['Combined coverage',f"{d['percent_covered']:.1f}%",'≥85%'],['Availability benchmark',f"{perf['elapsed_seconds']:.6f} s · 500 resources / 1,000 approved bookings",'<1 second'],['Defects','1 low-severity defect fixed and regression-tested','No known unresolved critical/high defects']],w,[.25,.48,.27]),Spacer(1,8),
        p('Coverage is measured for in-process execution of src. The separate CLI subprocess test passed, but its child process is not included in the coverage numbers. Covered lines and branches alone do not prove correctness.')
    ]+md(D/'test_plan.md',w)+[PageBreak(),p('Executed test cases','h2'),p('Actual outcomes below were recorded from successful assertions. EP = equivalence partitioning; BVA = boundary value analysis; DT = decision table; ST = state transition.'),csv_table('test_cases.csv',w,[.06,.12,.13,.20,.20,.23,.06]),PageBreak(),p('Actual coverage report','h2'),Preformatted((D/'evidence/coverage.txt').read_text(),sty['mono']),p('Evidence of resolved defect DEF-01','h2'),p('Before fix'),Preformatted((D/'evidence/DEF-01-before.txt').read_text(),sty['mono']),p('After fix'),Preformatted((D/'evidence/DEF-01-after.txt').read_text(),sty['mono'])]
make('Test_Plan_and_Report.pdf','C · Verification','C. Test Plan and Test Report',test_body,True)

def trace_body(w,h):
    return [p('Coverage of requirements','h2'),p('14 of 14 Must requirements (8 functional and 6 non-functional) have a mapped use case, model/design artifact, implementation module and at least one passing test. FR-09, FR-10 and FR-11 are explicitly deferred or out of scope. All 30 tests have a requirement mapping; there are no orphan tests.'),csv_table('traceability.csv',w,[.075,.075,.105,.13,.18,.16,.19,.085]),Spacer(1,10),p('Maintenance and gaps','h2'),p('CR-01 introduced FR-08 and changed FR-05/07, M03/M05/M06/M12/M14 and regression tests. Open institutional decisions and future integration remain outside the validated core. This is functional traceability for the prototype, not external acceptance.'),p('Source: traceability.csv and test_cases.csv; the CSV can be filtered and regenerated with scripts/build_trace.py.')]
make('Traceability_Matrix.pdf','D · Traceability','D. Requirements Traceability Matrix',trace_body,True)
def process_body(w,h):
    return md(D/'change_request.md',w)+[p('Task board','h2')]+md(D/'task_board.md',w)+[p('Self-review checklist','h2')]+md(D/'code_review.md',w)+[PageBreak(),p('Git history snapshot','h2'),p('Actual log before final report packaging; final packaging commits are visible in the repository. Commit authorship reflects the AI-assisted draft.'),Preformatted((D/'evidence/git_history.txt').read_text(),sty['mono']),p('Single-command test runner: python scripts/run_tests.py'),p('Repository delivery includes .git and feature branches; GitHub upload is still the student’s submission step.')]
make('Change_and_Process_Evidence.pdf','F · Change and process','F. Change and Process Evidence',process_body)
sty['body'].fontSize=9.5; sty['body'].leading=13; sty['body'].spaceAfter=5
make('Reflection.pdf','G · Reflection','G. Reflection',lambda w,h:md(D/'reflection.md',w))
