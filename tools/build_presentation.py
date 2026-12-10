"""Build the presentation's editable HTML and printable PDF (Python + ReportLab).

Run from any directory with: python tools/build_presentation.py
"""
from html import escape
from pathlib import Path
import re
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "coursework/presentation"
LIVE = "https://tenderlens-cbs-catering.wanderingjive2.chatgpt.site"
REPO = "https://github.com/senavirathne/Intelligent-Procurement-Proposal-Evaluation-System"

# Each body slide has a title, explanatory line, two exhibits and a source.
# Tables, claims and links remain editable in the HTML.
def text(title, value):
    return ("text", title, value)

def table(headers, rows):
    return ("table", headers, rows)

SLIDES = [
    ("Intelligent Procurement Proposal Evaluation System", "MSc in Computer Science / Information Retrieval",
      [], [], "Evaluating competing offers for catering at the Centre for Banking Studies"),
    ("Which obligations are in scope?", "Twelve selected tender obligations form a 100-point coursework rubric.",
      [table(["Category","Points"],[["Eligibility and documents","35"],["Service delivery","29"],["Commercial terms","36"],["Total","100"]])],
      [text("Published invitation","CBSL identifies cost, quality and financial soundness as selection factors."),
       text("Historical contract","Catering at Rajagiriya from 1 April 2024 to 31 March 2025.")],
      "Central Bank of Sri Lanka (2024), invitation §§1–10 and Annex II. The numeric weights belong to the coursework."),
    ("How a clause finds bid passages", "The search runs inside one proposal at a time.",
      [text("Term matching","BM25 rewards distinctive terms and accounts for passage length."),
       text("Concept matching","A catering vocabulary maps related expressions to the same capability.")],
      [text("Evidence review","Ranked passages retain their bid, page and paragraph. Rules check conditions in the retrieved text."),
       text("Committee follow-up","The system uses relevant passages to draft questions about weak or conflicting commitments.")],
      "Robertson and Zaragoza (2009) on BM25. The project supplies the capability vocabulary and evidence rules."),
    ("How a requirement contributes points", "C1 carries 12 points for the commercial price commitment.",
      [table(["Evidence status","Credit","Points"],[["Fully met","1","12"],["Partially met","0.5","6"],["Not addressed","0","0"]])],
      [text("Total across requirements","Add the weight multiplied by the credit for every row."),
       text("What to check","Read the currency, tax treatment, category rate and validity date together. A rider can qualify the price promise.")],
      "Coursework scoring policy. CBSL invitation §3 and Annex II, §1.1(v–vi)."),
    ("The three fictional bids", "Weighted evidence coverage, out of 100 points.",
      [("bars", [["Saffron Table",96],["Palmyra Kitchens",70],["Ember & Grain",28.5]])],
      [text("Saffron’s remaining gap","Delivering clearance papers at the gate leaves advance submission unresolved."),
       text("Why inspect Palmyra?","Its main price schedule and a later fuel provision give different accounts of the possible charge.")],
      "Checked-in evaluation results, three fictional submissions and 12 coursework requirements."),
    ("Palmyra’s price promise has an exception", "The two statements occur in different parts of the same proposal.",
      [text("Page 5, paragraph p5a","The signed rate card quotes fixed, tax-inclusive category prices through 31 March 2025."),
       text("Page 6, paragraph p6a","A signed rider allows an 8% surcharge when the supplier’s diesel cost rises by more than 10%.")],
      [text("Question for the supplier","Can you confirm that the tax-inclusive category rates will remain fixed for the full term, including when diesel costs change?")],
      "Palmyra Kitchens, fictional proposal, pp. 5–6. Example committee clarification for C1."),
    ("Compare the same obligation across bids", "Two partial grades can have different explanations.",
      [table(["Proposal","C1 reference label"],[["Saffron Table","Fully met"],["Palmyra Kitchens","Partially met"],["Ember & Grain","Partially met"]])],
      [text("Palmyra Kitchens","A later fuel surcharge qualifies the initial rate card."),
       text("Ember & Grain","A shorter quotation validity and variable lunch prices leave the full-term commitment open.")],
      "Authored reference judgments for C1. The recorded demonstration uses the live dashboard."),
    ("What a new bid changes", "The same twelve requirements apply when the committee imports another file.",
      [text("Example service statement","“We serve buffet meals in chafing dishes and can provide individually packed meals and refreshments on request.”")],
      [text("Inspect the supported row","Trace the service commitment back to the imported passage."),
       text("Inspect an omission","A meal description provides no evidence of a bank guarantee or audited accounts.")],
      "Fictional example input. In the public demo, the browser processes imported documents locally."),
    ("Testing passage order and compliance", "Retrieval uses 30 pairs with judged evidence. Classification uses all 36 pairs.",
      [table(["Metric","BM25","Hybrid"],[["Precision@3","0.3444","0.3444"],["Recall@3","0.9500","0.9500"],["MAP","0.9605","0.9605"],["nDCG@3","0.9616","0.9616"]])],
      [text("36 of 36 labels agreed","Hybrid compliance statuses matched the authored judgments for all three fictional bids."),
       text("The retrievers tied","Independent assessors and unseen proposals would test whether these results transfer.")],
      "Repository benchmark, evaluation/results.json. MAP uses the full ranked list."),
    ("Where bid data goes", "The public application serves fictional bids and evaluates imported documents on the reader’s device.",
      [text("In the browser","Retrieval and deterministic scoring run locally. An exported report may contain sensitive quotations."),
       text("With a local model","An optional language model drafts from evidence. The numerical decision uses a separate calculation.")],
      [text("Before production use","Protect access by committee role and set a retention period for originals and exports."),
       text("Independent testing","Freeze the rubric before measuring reliability on new bids. Record where reviewers disagree.")],
      "Project architecture and deployment notes. Production controls are proposals."),
    ("Which terms will the supplier stand behind?", "Committee discussion",
      [], [], "Ask for written confirmation of the category rates and keep the two cited passages with the decision."),
]

CSS = """
*{box-sizing:border-box}html,body{margin:0;height:100%;font-family:Arial,Helvetica,sans-serif;color:#142e30}body{background:#152b2d}
main{width:1280px;height:720px;position:absolute;top:50%;left:50%;transform:translate(-50%,-50%) scale(var(--scale,1))}
section{display:none;width:1280px;height:720px;padding:58px 76px;position:relative;background:#f9fbf7;overflow:hidden}
section.active{display:block}.cover{background:#103c3c;color:white}h1,h2,h3,p{margin:0}
.rule{width:68px;height:4px;background:#067452;margin:0 0 16px}.cover .rule{background:#8ed7ac}
h1{font-size:72px;line-height:1.04;letter-spacing:-2.6px;max-width:1110px;margin:45px 0 32px}
h2{font-size:49px;line-height:1.12;letter-spacing:-1.7px}h3{font-size:27px;line-height:1.18;margin-bottom:7px}
.sub{font-size:27px;line-height:1.32;color:#435e57;margin-top:13px}
.kicker{font-size:21px;margin-top:29px;color:#b4dfc6}.lead{font-size:36px;line-height:1.29;max-width:1000px;color:#e4f2e7}
.cols{display:grid;grid-template-columns:1.02fr 1fr;gap:62px;margin-top:42px}.block{border-top:2px solid #bdcec4;padding-top:13px;margin-bottom:24px}
.block p{font-size:24px;line-height:1.34;color:#38574e}
footer{position:absolute;bottom:31px;left:76px;right:76px;color:#415e54;font-size:16px;line-height:1.32}.cover footer,.cover a{color:#c4e8d3}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{text-align:right;padding:13px 0;border-bottom:1px solid #bacbc1;font-size:23px}th{color:#435e57;font-size:18px}td:first-child,th:first-child{text-align:left}
.rank{display:flex;justify-content:space-between;gap:12px;font-size:27px;margin:15px 0 9px}.bar{height:7px;background:#dce7dd}.bar i{display:block;background:#087350;height:100%}
.links{margin-top:26px;font-size:24px}.links a{margin-right:30px}
nav{position:fixed;right:9px;bottom:8px;display:flex;align-items:center;gap:4px}
nav button,nav output{background:#f0f6ef;border:1px solid #8ca396;border-radius:4px;padding:7px 11px;color:#183c34;font:14px Arial}
nav button{cursor:pointer}nav button:focus{outline:3px solid #c37535}
@page{size:1280px 720px;margin:0}@media print{body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}main{position:static;transform:none;height:auto}section{display:block;break-after:page}section:last-child{break-after:auto}nav{display:none}}
"""
JS = """
const slides=[...document.querySelectorAll('section')], prev=document.querySelector('#prev'), next=document.querySelector('#next');
let page;
function show(){page=Math.max(1,Math.min(slides.length,parseInt(location.hash.slice(1))||1));slides.forEach((s,i)=>s.classList.toggle('active',i===page-1));prev.disabled=page===1;next.disabled=page===slides.length;document.querySelector('output').value=page+' / '+slides.length;}
function move(d){location.hash=Math.max(1,Math.min(slides.length,page+d))}
prev.onclick=()=>move(-1);next.onclick=()=>move(1);onhashchange=show;
addEventListener('keydown',e=>{if(e.ctrlKey||e.altKey||e.metaKey)return;if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();move(1)}if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();move(-1)}if(e.key==='Home')location.hash='1';if(e.key==='End')location.hash=slides.length});
function size(){document.documentElement.style.setProperty('--scale',Math.min(innerWidth/1280,innerHeight/720))}onresize=size;size();show();
"""

def as_html(items):
    out=[]
    for kind,*args in items:
        if kind=="text":
            title,body=map(escape,args); out.append(f'<div class="block"><h3>{title}</h3><p>{body}</p></div>')
        elif kind=="bars":
            for name,n in args[0]:
                out.append(f'<div class="rank"><span>{escape(name)}</span><strong>{n:g}</strong></div><div class="bar"><i style="width:{n}%"></i></div>')
        else:
            header,rows=args
            cells=lambda values,tag:"".join(f"<{tag}>{escape(v)}</{tag}>" for v in values)
            out.append("<table><thead><tr>"+cells(header,"th")+"</tr></thead><tbody>"+"".join("<tr>"+cells(row,"td")+"</tr>" for row in rows)+"</tbody></table>")
    return "".join(out)

def build_html():
    parts=[]
    for idx,(title,sub,left,right,note) in enumerate(SLIDES):
        if left:
            markup=f'<h2>{escape(title)}</h2><p class="sub">{escape(sub)}</p><div class="cols"><div>{as_html(left)}</div><div>{as_html(right)}</div></div><footer>{escape(note)}</footer>'
        else:
            links=f'<p class="links"><a href="{LIVE}">Open the public dashboard</a><a href="{REPO}">Source and evaluation</a></p>' if idx else ''
            foot="Historical tender, February 2024. All bidders used in the demonstration are fictional." if not idx else "MSc Information Retrieval / Five minutes for questions"
            markup=f'<p class="kicker">{escape(sub)}</p><h1>{escape(title)}</h1><p class="lead">{escape(note)}</p>{links}<footer>{foot}</footer>'
        parts.append(f'<section class="{"" if left else "cover"}"><div class="rule"></div>{markup}</section>')
    nav='<nav aria-label="Slide navigation"><button id="prev">Previous</button><output aria-live="polite"></output><button id="next">Next</button></nav>'
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Catering proposal evaluation</title><style>'+CSS+
            '</style></head><body><main>'+''.join(parts)+'</main>'+nav+'<script>'+JS+'</script></body></html>')

class VectorSlides:
    def __init__(self,path):
        self.c=canvas.Canvas(str(path),pagesize=(1280,720),pageCompression=True,invariant=True)
        self.c.setTitle("Intelligent Procurement Proposal Evaluation System");self.c.setAuthor("Coursework demonstration")
    def rect(self,x,y,w,h,color):
        self.c.setFillColor(HexColor(color));self.c.rect(x,720-y-h,w,h,stroke=0,fill=1)
    def write(self,s,x,y,w,size=24,color="#142e30",weight=False,align=False):
        f="Helvetica-Bold" if weight else "Helvetica";self.c.setFont(f,size);self.c.setFillColor(HexColor(color))
        for line in simpleSplit(s,f,size,w):
            if align:self.c.drawRightString(x+w,720-y-size,line)
            else:self.c.drawString(x,720-y-size,line)
            y+=size*1.26
        return y
    def column(self,items,x,y,w):
        for kind,*args in items:
            if kind=="text":
                title,body=args;self.rect(x,y,w,2,"#bdcec4")
                y=self.write(title,x,y+14,w,27,weight=True)+4
                y=self.write(body,x,y,w,23,"#38574e")+23
            elif kind=="bars":
                for name,n in args[0]:
                    self.write(name,x,y,w-82,27);self.write(f"{n:g}",x+w-82,y,82,27,weight=True,align=True)
                    self.rect(x,y+43,w,7,"#dce7dd");self.rect(x,y+43,w*n/100,7,"#087350");y+=74
            else:
                header,rows=args
                widths=[w*.56,w*.44] if len(header)==2 else [w*.50,w*.25,w*.25]
                for i,row in enumerate([header,*rows]):
                    dx=x
                    for j,v in enumerate(row):
                        self.write(v,dx,y+5,widths[j]-4,18 if i==0 else 23,weight=i==0,align=j>0);dx+=widths[j]
                    y+=46 if i==0 else 54;self.rect(x,y,w,1,"#bacbc1")
        return y
    def render(self):
        for i,(title,sub,left,right,note) in enumerate(SLIDES):
            dark=not left
            self.rect(0,0,1280,720,"#103c3c" if dark else "#f9fbf7")
            self.rect(76,58,68,4,"#8ed7ac" if dark else "#067452")
            if dark:
                self.write(sub,76,96,1128,21,"#b4dfc6")
                y=self.write(title,76,175,1110,67,"#ffffff",True)+31
                y=self.write(note,76,y,1010,36,"#e4f2e7")+23
                if i:
                    self.write("Open the public dashboard",76,y,475,25,"#c4e8d3")
                    self.write("Source and evaluation",545,y,465,25,"#c4e8d3")
                    self.c.linkURL(LIVE,(76,720-y-38,508,720-y+4),thickness=0)
                    self.c.linkURL(REPO,(545,720-y-38,985,720-y+4),thickness=0)
                foot="Historical tender, February 2024. All bidders used in the demonstration are fictional." if not i else "MSc Information Retrieval / Five minutes for questions"
                self.write(foot,76,665,1124,16,"#c4e8d3")
            else:
                y=self.write(title,76,84,1128,48,weight=True)+8
                y=self.write(sub,76,y,1128,27,"#435e57")+35
                bottom=max(self.column(left,76,y,540),self.column(right,678,y,525))
                if bottom>655:raise ValueError(f"Slide content extends to footer: {title}")
                self.write(note,76,665,1128,16,"#415e54")
            self.c.bookmarkPage(f"s{i}");self.c.addOutlineEntry(title,f"s{i}");self.c.showPage()
        self.c.save()

if __name__=="__main__":
    DEST.mkdir(parents=True,exist_ok=True)
    (DEST/"slides.html").write_text(build_html(),encoding="utf-8")
    VectorSlides(DEST/"slides.pdf").render()
