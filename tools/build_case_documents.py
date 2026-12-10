"""Build the seven-page coursework RFP, source map and three six-page bids.

Run python tools/build_case_documents.py from any directory. Requires reportlab.
The vendor PDFs preserve every page, passage ID and quotation from data/bids.json.
"""
import json
from pathlib import Path
from xml.sax.saxutils import escape

import reportlab
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph, Table, TableStyle


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "coursework" / "documents"
DATA = ROOT / "data"
REF = "09/04/017/2024/001"
SOURCE = ("https://www.cbsl.gov.lk/sites/default/files/cbslweb_documents/about/"
          "tender_sec_20240225_providing_of_catering_services_to_centre_for_"
          "banking_studies_central_bank_of_sri_lanka_e.pdf")
W, H = A4
M = 48
WIDTH = W - 2 * M
INK, TEAL, SOFT = "#1D3443", "#145E60", "#435C69"
LINE, PALE = "#BDCCCC", "#EEF5F3"


# Requirements, points and bibliographic anchors are read from the app rubric.
# These original instructions explain the evidence sought in each selected clause.
INSTRUCTIONS = {
    "E1": (
        "Identify the business registered in Sri Lanka that would take responsibility for the contract. Include a copy of the applicable registration or incorporation record. Explain any difference between the legal name and the name on the proposal.",
        "Reference the record beside the bidder's legal identity. A trading history or letterhead alone leaves the underlying registration unresolved."),
    "E2": (
        "Demonstrate catering for at least two institutions across the three-year period ending 31 December 2023. Give the clients, periods, service types, monthly values and reference contacts. Connect each engagement to invoices or equivalent records.",
        "Mark the contract dates and the institution that ordered the service. Several events at the same premises can belong to a single client contract."),
    "E3": (
        "Identify the bidder's own kitchen and its facilities for hygienic preparation of meals and refreshments. Submit a declaration and photographic evidence of the working premises.",
        "Use the same premises identifier on the declaration and photographic record. Describe the preparation, storage and dispatch areas so that a reviewer can trace the service back to the declared kitchen."),
    "E4": (
        "Supply the kitchen's food-safety licence or certificate from the Public Health Inspector responsible for that locality. Show that the document covered the premises on 13 March 2024, the bid closing date.",
        "State the locality, issuing function and effective dates. A staff training course, pending inspection or later renewal leaves the relevant licence period open."),
    "S1": (
        "Describe buffet delivery for breakfast, lunch, dinner and refreshments, with chafing dishes at service. Explain how set-menu meals and refreshments will be packed when the programme asks for them.",
        "Identify both service modes and distinguish how food arrives from how it is served."),
    "S2": (
        "Account for the caterer's own crockery, cutlery, paper goods, warming dishes and table linen. The Centre supplies furniture and a refrigerator.",
        "Make it possible to distinguish the items arriving with the crew from infrastructure provided at the venue."),
    "S3": (
        "Explain how the team can fulfil an authorised order given one day before the event. State any earlier cutoff or restriction on the booking.",
        "Tie the time commitment to delivering the catering. An email acknowledgement may occur well before the order can be fulfilled."),
    "S4": (
        "Obtain police clearance for deployed staff and furnish it in advance to CBSL's Director of Security Services. Describe the process for a last-minute staff substitution.",
        "Identify the clearance issuer, the receiving security function and when the roster is checked."),
    "C1": (
        "Quote a flat per-head rate for the menus in each category in Sri Lankan rupees. Include applicable local taxes and keep the quoted rates fixed through 31 March 2025.",
        "Show the category totals and disclose any proposed fuel or transport rider. A separate variation clause can change the meaning of a fixed-price statement elsewhere in the proposal."),
    "C2": (
        "Furnish a LKR 50,000 bank guarantee substantially following Annex IV or a bank draft. A licensed commercial bank operating in Sri Lanka must issue the instrument in favour of CBSL. It must be available at opening and valid through 30 April 2024.",
        "Identify the issuer, beneficiary, form, amount and expiry. A promise to arrange security after award leaves the bid-stage requirement open."),
    "C3": (
        "Provide three years of audited accounts with a final year ending 31 December 2022 or 31 March 2023. Clearly identify which accounting calendar applies to the bidder.",
        "Index each statement and its audit status. Draft management accounts may explain the figures but leave a missing audited year unresolved."),
    "C4": (
        "Issue an invoice for each programme within one week after the service. Connect the invoice to the relevant programme and state when the billing team issues it.",
        "Use service date, invoice date and programme reference to show the supplier's commitment. The buyer's payment period has a different trigger."),
}


def body(title, text):
    return ("body", title, text)


def note(title, text):
    return ("note", title, text)


def table(*rows):
    return ("table", rows)


PAGES = [
    ("Procurement brief", "Catering for the Centre for Banking Studies",
     "Request for proposals for a fictional evaluation exercise based on a historical Sri Lankan tender. This brief defines the services and evidence that the coursework committee will compare.", [
         table(["Procurement detail", "Historical case setting"], ["Venue", "Centre for Banking Studies, Rajagiriya"],
               ["Source reference", "CBSL 09/04/017/2024/001, issued 25 February 2024"],
               ["Bid closing", "13 March 2024 at 14:30, Sri Lanka time"],
               ["Service period", "1 April 2024 to 31 March 2025"]),
         body("The service", "Training programmes require on-site meals, refreshments and occasional packed service. Programme timings, quantities and formats affect kitchen production, transport and billing. Describe how the team follows an order from confirmation through service, then links it to an invoice."),
         body("Submission for this exercise", "Supply a paginated proposal from a fictional business. Give evidence passages stable identifiers. Identify any reservation that changes a commitment and reference any supporting schedule. Use invented records for banking instruments, company accounts, client references and staff clearances. These identifiers allow a committee member to find and challenge the scored evidence."),
         note("Status of this RFP", "The published tender supplies the historical conditions. The twelve weighted criteria are a teaching adaptation. The three demonstration bids and their evidence are fictional. This case makes no claim about the actual competition or award.")]),
    ("Eligibility and technical evidence", "Business identity and experience",
     "Identify the organisation that will accept the contract, then establish the history of its work for other institutions. Keep evidence of incorporation and evidence of service delivery separately identifiable.", [
         "E1", "E2",
         body("Structure of a client record", "Use one record per institution. Give a fictional client name, the service start and end dates, scope and typical monthly contract value. Connect the record to an invoice sample or reference. Identify the role able to confirm its contents. Compare the records across the full three-year period before concluding that the experience criterion is supported."),
         note("Example clarification", "If an offer lists three venues under one client contract, identify the independent institutions that held agreements and locate the records for each engagement.")]),
    ("Eligibility and technical evidence", "Kitchen and inspection records",
     "Identify the actual preparation premises and the inspection evidence for that location. Use a consistent facility name or address across the offer and the supporting records.", [
         "E3", "E4",
         body("Preparing the facility file", "Use a stable label for each record. Describe what a reviewer can verify, such as the workflow from raw storage to packing or the site recorded on an inspection certificate. Date any planned improvement to distinguish existing capability from a proposed purchase. Erroneous location matches can give credit to a kitchen used by a different business."),
         note("A time-sensitive decision", "A licence valid on the day of this coursework may cover a different period from the tender. State its beginning and expiry dates and assess its coverage on the historical bid closing date.")]),
    ("Functional service requirements", "Delivering a training-day order",
     "Describe how an authorised request becomes a completed service. Identify what the caterer controls and the point at which CBSL Security receives the crew's clearance.", ["S1", "S2", "S3", "S4"]),
    ("Commercial requirements", "Prices and bid security",
     "Give the committee the complete commercial basis of the bid. Separate the price schedule, any reservation that can alter it and the instrument securing participation.", [
         "C1", "C2",
         body("A comparable price schedule", "Group like formats together and show the base amount, applicable tax components and inclusive per-head total. Include a menu description and a note wherever a service would trigger a different price. Use the original Annex III for the sequence of meal and refreshment categories. The written compliance score does not compute the relative cost of an entire order."),
         note("Illustrative arithmetic", "A made-up category with LKR 1,020 in base cost and LKR 180 in combined taxes produces a total of LKR 1,200 per head. These are exercise figures, independent of market prices or tax rates.")]),
    ("Commercial requirements", "Financial records and billing",
     "Connect the bidder's reporting period to its financial evidence, and then trace a separate programme order to the proposed invoice. Give dates and references for both tasks.", [
         "C3", "C4",
         body("Two programmes at one venue", "Imagine an induction and a workshop using the same building on one day. Explain which order, attendance and delivery records the billing team would attach to each invoice. Identify the programme reference, service date and latest issue date. A committee member should be able to distinguish the two orders without having to infer their identity from the grand total."),
         note("A useful question for a monthly billing offer", "Request an example timetable showing how the stated arrangement would meet the per-programme deadline. Cite the monthly-billing passage so the vendor can see exactly what prompted the question.")]),
    ("Evaluation instructions", "How the committee will score",
     "The historical selection method names cost, quality and financial soundness. This teaching exercise assigns its own points and measures written evidence against selected criteria.", [
         table(["Evidence group", "Criteria and weights", "Points"], ["Eligibility / technical", "E1 (6), E2 (9), E3 (10), E4 (10)", "35"],
               ["Functional service", "S1 (9), S2 (5), S3 (7), S4 (8)", "29"], ["Commercial", "C1 (12), C2 (8), C3 (9), C4 (7)", "36"], ["Total", "12 requirements", "100"]),
         body("Evidence and partial credit", "Use a factor of 1 for fully met, 0.5 for partially met and 0 for not addressed. For each criterion, multiply its points by the factor and add the twelve contributions. Partial coverage of C1 earns 6 of its 12 points. A material reservation can reduce a supported claim to partial. No supported checks earn zero. Record what prompted the finding."),
         body("Missing or contradictory evidence", "Read supporting and adverse clauses together. Ask for the exact missing commitment, record or date. Cite the bidder passage when a relevant one exists. For genuinely missing evidence cite the RFP criterion and record the unsuccessful search. Check the complete proposal before interpreting silence."),
         note("Committee decision", "Use the ranking to prioritise the review of claims and original documents. The score measures textual support. It cannot verify an issuer, perform an inspection or decide an award. The historical source permits more than one provider.")]),
]

MANUAL = [
    ("Submission and forms", "Document A §§9 and 11, pp. 2–3, Document B p. 4, Annex VI p. 16", "Inspect signed forms, the completed checklist, sealing, channel and actual receipt time."),
    ("Site inspection", "Document A §6, p. 2", "Compare the visit report to the declared premises. A cited statement about facilities does not establish their physical condition."),
    ("Performance security and signature", "Document A §§5 and 7 (Signing), p. 2, Document B p. 4, Annex V p. 15", "Check the post-award LKR 300,000 instrument, the fourteen-day award-letter deadline, its 30 April 2025 expiry and the separate deadline for signing. C2 concerns the bid-stage security."),
    ("Buyer payment and tax registrations", "Document A §7 (Payment) and §9(vii), pp. 2–3", "Review the buyer's fourteen-day payment window, approval and tax documentation where applicable. C4 concerns when the supplier issues its invoice."),
    ("Capacity, quality and award discretion", "Document A §§8 and 10, pp. 2–3, Annex II §1.1(iii), p. 7", "Analyse actual financial health, compare payable costs and assess service quality. The issuer may select more than one provider and may decline the lowest price."),
    ("Detailed menu and schedule", "Annex III, pp. 9–13", "Check all applicable menu items, category coverage, portion specifications, refreshment options and arithmetic. C1 targets the commercial terms stated in the bid."),
    ("Service conduct and risk", "Annex II §1.2(i)–(x), p. 8", "Check staffing, uniforms, waste, liability, venue rules and health instructions. S4 covers one aspect of this broader group."),
    ("Extension and termination", "Document A §10, p. 3, Annex II §1.2(x), p. 8", "Review performance and contract terms with the procurement team."),
]


def font_setup():
    font_dir = Path(reportlab.__file__).resolve().parent / "fonts"
    for name, filename in [("CaseSans", "Vera.ttf"), ("CaseBold", "VeraBd.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(font_dir / filename)))


def para(text, size, leading, colour=INK, font="CaseSans"):
    style = ParagraphStyle("case", fontName=font, fontSize=size, leading=leading,
                           textColor=HexColor(colour), splitLongWords=False)
    return Paragraph(escape(text), style)


class PDF:
    def __init__(self, path, title):
        self.c = Canvas(str(path), pagesize=A4, invariant=1, pageCompression=1)
        self.c.setTitle(title)
        self.c.setAuthor("Intelligent Procurement Proposal Evaluation System coursework")
        self.y = 0

    def line(self, y, end=W-M):
        self.c.setStrokeColor(HexColor(LINE))
        self.c.setLineWidth(0.65)
        self.c.line(M, y, end, y)

    def text(self, left, y, text, font, size, colour=INK):
        self.c.setFillColor(HexColor(colour))
        self.c.setFont(font, size)
        self.c.drawString(left, y, text)

    def right(self, y, text, font="CaseSans", size=8.5, colour=SOFT):
        self.c.setFillColor(HexColor(colour))
        self.c.setFont(font, size)
        self.c.drawRightString(W-M, y, text)

    def add(self, text, size=10, leading=15, font="CaseSans", colour=INK, after=8, width=WIDTH):
        obj = para(text, size, leading, colour, font)
        _, height = obj.wrap(width, H)
        obj.drawOn(self.c, M, self.y-height)
        self.y -= height + after

    def page(self, left, right, section, title, key, intro=None):
        self.c.bookmarkPage(key)
        self.c.addOutlineEntry(title, key)
        self.text(M, H-39, left, "CaseBold", 9, TEAL)
        self.right(H-39, right)
        self.line(H-53)
        self.y = H-82
        self.add(section, 9.2, 13, "CaseBold", TEAL, 7)
        self.add(title, 29, 32, "Times-Roman", after=11)
        if intro:
            self.add(intro, 10.6, 15.5, colour=SOFT, after=19)

    def add_clause(self, item):
        key = item["id"]
        ask, evidence = INSTRUCTIONS[key]
        self.right(self.y-11, f"{item['weight']} points", "CaseBold", 9, TEAL)
        self.add(f"{key}   {item['title']}", 12, 15, "CaseBold", width=WIDTH-65, after=5)
        self.add(ask, 9.9, 14.5, after=3)
        self.add(evidence, 9.6, 14, colour=SOFT, after=4)
        top = self.y
        citation = f"{item['clause']}   /   Source p. {item['page']}"
        self.add(citation, 8.25, 11.2, colour=TEAL, after=13)
        length = min(WIDTH, pdfmetrics.stringWidth(citation, "CaseSans", 8.25))
        self.c.linkURL(f"{SOURCE}#page={item['page']}", (M,self.y+12,M+length,top+1))

    def add_table(self, rows):
        widths = [WIDTH*.31, WIDTH*.69] if len(rows[0]) == 2 else [WIDTH*.29, WIDTH*.57, WIDTH*.14]
        cells = [[para(v,9.2,13,"#FFFFFF" if i==0 else INK,
                       "CaseBold" if i==0 else "CaseSans") for v in row] for i,row in enumerate(rows)]
        t = Table(cells, colWidths=widths)
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor(INK)),
            ("ROWBACKGROUNDS",(0,1),(-1,-1),[HexColor("#FFFFFF"),HexColor(PALE)]),
            ("VALIGN",(0,0),(-1,-1),"TOP"), ("TOPPADDING",(0,0),(-1,-1),5),
            ("BOTTOMPADDING",(0,0),(-1,-1),6), ("LEFTPADDING",(0,0),(-1,-1),8),
            ("LINEBELOW",(0,-1),(-1,-1),.6,HexColor(LINE))]))
        _, height = t.wrap(WIDTH,H)
        t.drawOn(self.c,M,self.y-height)
        self.y -= height + 17

    def add_note(self, title, text):
        q = 12
        a, b = para(title,10.3,14,TEAL,"CaseBold"), para(text,9.6,14)
        ha, hb = a.wrap(WIDTH-2*q,H)[1], b.wrap(WIDTH-2*q,H)[1]
        height = 2*q+ha+hb+3
        self.c.setFillColor(HexColor(PALE))
        self.c.rect(M,self.y-height,WIDTH,height,stroke=0,fill=1)
        a.drawOn(self.c,M+q,self.y-q-ha)
        b.drawOn(self.c,M+q,self.y-q-ha-3-hb)
        self.y -= height+8

    def end(self, page, count, left, source=False):
        if self.y < 59:
            raise ValueError(f"Content on page {page} reaches the footer: {self.y:.1f}")
        self.line(50)
        self.text(M,32,left,"CaseSans",8,SOFT)
        if source:
            x = M + pdfmetrics.stringWidth(left,"CaseSans",8) + 12
            label = "Original tender (PDF)"
            self.text(x,32,label,"CaseBold",8,TEAL)
            self.c.linkURL(SOURCE,(x,29,x+pdfmetrics.stringWidth(label,"CaseBold",8),42))
        self.right(32,f"Page {page} of {count}")
        self.c.showPage()


def write_rfp(requirements):
    doc = PDF(OUT/"tender-brief.pdf", "Catering at the Centre for Banking Studies | Coursework RFP")
    for n, (section, title, intro, blocks) in enumerate(PAGES,1):
        doc.page("Coursework RFP","Historical catering case",section,title,f"rfp-{n}",intro)
        for block in blocks:
            if isinstance(block,str):
                doc.add_clause(requirements[block])
            elif block[0] == "table":
                doc.add_table(block[1])
            elif block[0] == "note":
                doc.add_note(*block[1:])
            else:
                doc.add(block[1],12,15,"CaseBold",after=4)
                doc.add(block[2],after=15)
        doc.end(n,len(PAGES),f"CBSL {REF}  /  Academic adaptation",source=True)
    doc.c.save()


def write_bid(bid):
    doc = PDF(OUT/f"{bid['id']}.pdf",f"{bid['name']} | Fictional catering proposal")
    pages = bid["pages"]
    for n, page in enumerate(pages,1):
        doc.page(bid["name"],"Fictional vendor proposal","Centre for Banking Studies  /  Catering proposal",
                 page["title"],f"{bid['id']}-{n}")
        doc.y -= 15
        for i, passage in enumerate(page["passages"]):
            if i:
                doc.line(doc.y,M+37)
                doc.y -= 16
            doc.add(passage["id"],10,14,"CaseBold",TEAL,5)
            doc.add(passage["text"],11.1,17.5,after=23)
        doc.end(n,len(pages),f"Synthetic case document  /  Ref. {REF}")
    doc.c.save()


def write_map(requirements):
    lines = ["# Source and coverage map", "",
        f"Central Bank of Sri Lanka (2024) *Catering services for the Centre for Banking Studies*. Invitation and annexes, ref. {REF}, 25 February. Accessed 10 December 2026. [Original tender]({SOURCE})", "",
        "The case keeps the 2024 historical event dates. The fictional bids, criterion IDs and point allocations belong to the coursework. Document A §10 identifies cost, quality and financial soundness as selection factors without assigning these weights.", "",
        "| ID | Indexed requirement | Teaching points | Historical source |", "| --- | --- | ---: | --- |"]
    for key, item in requirements.items():
        lines.append(f"| {key} | {item['title']} | {item['weight']} | [{item['clause']}, p. {item['page']}]({SOURCE}#page={item['page']}) |")
    lines += ["","E1–E4 carry 35 points, S1–S4 carry 29 and C1–C4 carry 36. The score measures documented coverage. Relative cost and financial health require separate review.","",
        "## Matters reserved for human review","","| Matter | Historical source | Review action |","| --- | --- | --- |"]
    lines.extend("| "+" | ".join(row)+" |" for row in MANUAL)
    lines += ["","## Interpreting the references","",
        "The source uses §7 twice, for signing and payment. This map names the relevant heading. Both a bank draft and a qualifying bank guarantee are eligible forms of bid security. Annex IV on p. 14 illustrates a guarantee. The performance instrument differs in purpose, amount and expiry.","",
        "Each anchor opens the relevant page of the issuer's 16-page PDF. Some criteria combine evidence from multiple pages. For E2 consult Annex I on pp. 5–6. For C1 read the Annex III price schedules together with Annex II §1.1(v)–(vi) on p. 7 and Document A §3 on p. 1. For E3 see the source invitation on pp. 1–2 and the kitchen obligation on p. 7.","",
        "The academic RFP has its own pagination. Vendor passage IDs are local to each offer. Record the vendor, page and passage ID together. The vendor PDFs reproduce data/bids.json. Statements about attached certificates, photographs or bank instruments are fictional bidder claims. Verification of the originals requires an authorised reviewer.",""]
    (OUT/"source-map.md").write_text("\n".join(lines),encoding="utf-8")


def main():
    requirements = {r["id"]:r for r in json.loads((DATA/"rubric.json").read_text(encoding="utf-8"))["requirements"]}
    if set(requirements) != set(INSTRUCTIONS) or sum(r["weight"] for r in requirements.values()) != 100:
        raise ValueError("Reconcile the teaching brief with the current app rubric before rendering")
    font_setup()
    OUT.mkdir(parents=True,exist_ok=True)
    write_rfp(requirements)
    write_map(requirements)
    for bid in json.loads((DATA/"bids.json").read_text(encoding="utf-8")):
        write_bid(bid)


if __name__ == "__main__":
    main()
