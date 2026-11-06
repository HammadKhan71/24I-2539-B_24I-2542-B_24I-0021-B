"""
Render the LIFELINE reports (approach note and proposal) as professional PDFs
using ReportLab.  Produces:

    approach.pdf   -- the approach note (Section 5, four parts)
    proposal.pdf   -- the two-page algorithm-selection report (Section 6)

Run:
    python make_pdfs.py
"""

from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle,
                                HRFlowable)


# ---------------------------------------------------------------------------
# Shared palette and styles
# ---------------------------------------------------------------------------

NAVY = colors.HexColor("#1F3A5F")
ACCENT = colors.HexColor("#C0392B")
LIGHT = colors.HexColor("#EAF0F6")
MIDGREY = colors.HexColor("#5A6B7B")
HEADER_BG = colors.HexColor("#1F3A5F")
ROW_ALT = colors.HexColor("#F4F7FA")

GROUP = "24I-2539-B  ·  24I-2542-B  ·  24I-0021-B"
SEED = "Group seed s = 20"
COURSE = "Design and Analysis of Algorithms  |  BS Data Science & AI"
UNIV = "National University of Computer and Emerging Sciences — Islamabad"


def styles():
    ss = getSampleStyleSheet()
    out = {}
    out["title"] = ParagraphStyle(
        "title", parent=ss["Title"], fontName="Helvetica-Bold",
        fontSize=26, textColor=NAVY, leading=30, spaceAfter=6,
        alignment=TA_CENTER)
    out["subtitle"] = ParagraphStyle(
        "subtitle", parent=ss["Normal"], fontName="Helvetica",
        fontSize=13, textColor=ACCENT, leading=17, alignment=TA_CENTER,
        spaceAfter=2)
    out["meta"] = ParagraphStyle(
        "meta", parent=ss["Normal"], fontName="Helvetica",
        fontSize=10.5, textColor=MIDGREY, leading=15, alignment=TA_CENTER)
    out["h1"] = ParagraphStyle(
        "h1", parent=ss["Heading1"], fontName="Helvetica-Bold",
        fontSize=14, textColor=NAVY, leading=18, spaceBefore=12,
        spaceAfter=5)
    out["h2"] = ParagraphStyle(
        "h2", parent=ss["Heading2"], fontName="Helvetica-Bold",
        fontSize=11.5, textColor=ACCENT, leading=15, spaceBefore=8,
        spaceAfter=3)
    out["body"] = ParagraphStyle(
        "body", parent=ss["Normal"], fontName="Helvetica",
        fontSize=9.5, leading=13.5, alignment=TA_LEFT, spaceAfter=5,
        textColor=colors.HexColor("#1A1A1A"))
    out["bullet"] = ParagraphStyle(
        "bullet", parent=out["body"], leftIndent=12, bulletIndent=2,
        spaceAfter=3)
    out["cell"] = ParagraphStyle(
        "cell", parent=ss["Normal"], fontName="Helvetica", fontSize=8,
        leading=10.5, textColor=colors.HexColor("#1A1A1A"))
    out["cellhdr"] = ParagraphStyle(
        "cellhdr", parent=ss["Normal"], fontName="Helvetica-Bold",
        fontSize=8.5, leading=11, textColor=colors.white)
    out["cellb"] = ParagraphStyle(
        "cellb", parent=out["cell"], fontName="Helvetica-Bold")
    out["footer"] = ParagraphStyle(
        "footer", parent=ss["Normal"], fontName="Helvetica", fontSize=7.5,
        textColor=MIDGREY, alignment=TA_CENTER)
    return out


# ---------------------------------------------------------------------------
# Page furniture (header rule + footer with page number)
# ---------------------------------------------------------------------------

def _decorate(canvas, doc, title_text):
    canvas.saveState()
    w, h = doc.pagesize
    # top band
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 14 * mm, w, 14 * mm, stroke=0, fill=1)
    canvas.setFillColor(colors.white)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(16 * mm, h - 9 * mm, "LIFELINE — " + title_text)
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(w - 16 * mm, h - 9 * mm, SEED)
    # footer
    canvas.setStrokeColor(LIGHT)
    canvas.setLineWidth(0.6)
    canvas.line(16 * mm, 13 * mm, w - 16 * mm, 13 * mm)
    canvas.setFillColor(MIDGREY)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(16 * mm, 9 * mm, GROUP)
    canvas.drawRightString(w - 16 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_doc(path, pagesize, title_text):
    doc = BaseDocTemplate(
        path, pagesize=pagesize,
        leftMargin=16 * mm, rightMargin=16 * mm,
        topMargin=20 * mm, bottomMargin=16 * mm,
        title=title_text, author=GROUP)
    frame = Frame(doc.leftMargin, doc.bottomMargin,
                  doc.width, doc.height, id="main")
    doc.addPageTemplates([PageTemplate(
        id="tpl", frames=[frame],
        onPage=lambda c, d: _decorate(c, d, title_text))])
    return doc


def title_block(S, heading, sub):
    el = []
    el.append(Spacer(1, 6 * mm))
    el.append(Paragraph(heading, S["title"]))
    el.append(HRFlowable(width="40%", thickness=1.4, color=ACCENT,
                         spaceBefore=4, spaceAfter=8, hAlign="CENTER"))
    el.append(Paragraph(sub, S["subtitle"]))
    el.append(Spacer(1, 3 * mm))
    el.append(Paragraph(COURSE, S["meta"]))
    el.append(Paragraph(UNIV, S["meta"]))
    el.append(Spacer(1, 2 * mm))
    el.append(Paragraph(GROUP + "  &nbsp;|&nbsp;  " + SEED, S["meta"]))
    el.append(Spacer(1, 6 * mm))
    el.append(HRFlowable(width="100%", thickness=0.8, color=LIGHT,
                         spaceBefore=2, spaceAfter=8))
    return el


# ===========================================================================
# APPROACH NOTE
# ===========================================================================

def approach_pdf():
    S = styles()
    doc = build_doc("approach.pdf", A4, "Approach Note")
    story = []
    story += title_block(S, "Approach Note",
                         "Iteration 1 — Data Generation")

    story.append(Paragraph(
        "Group seed <b>s = 20</b>. All randomness derives from <i>s</i> and "
        "the case number <i>k</i> through an independent, reproducible RNG "
        "stream per case and module. Every planted object is correct by "
        "construction and is re-checked independently by our validator.",
        S["body"]))

    # Part 1
    story.append(Paragraph("1. From story to numbers", S["h1"]))
    story.append(Paragraph(
        "For each case study we chose sizes, distributions and graph shapes so "
        "the signature rules hold by construction, tying each choice to a "
        "sentence of the story.", S["body"]))
    studies = [
        ("1. Delta Flood",
         "A sparse but connected mesh &rarr; average degree 2.3&ndash;3.1. "
         "&ldquo;Roads go under water in waves&rdquo; &rarr; &ge;3 waves; "
         "flooding &rarr; &ge;40% of locations carry penalty &ge;2; "
         "&ldquo;food and water matter most&rdquo; &rarr; crate cat 0+1 "
         "&ge;58%."),
        ("2. Mountain Earthquake",
         "Few roads/alternatives &rarr; a near-tree network, average degree "
         "2.05&ndash;2.55. &ldquo;Medicine and tools&rdquo; &rarr; cat 2+3 "
         "&ge;50%. &ldquo;Bursts of urgent calls&rdquo; &rarr; mean alarm "
         "priority &ge;6.0."),
        ("3. Coastal Cyclone",
         "Shelters everywhere &rarr; &ge;25% type S. &ldquo;Closes roads in "
         "waves&rdquo; &rarr; &ge;3 waves. Short, overlapping windows are "
         "clustered so each overlaps &ge;2 others on average. A noisy radio "
         "&rarr; a log using &ge;30 of the 38 symbols."),
        ("4. Urban Flash Flood",
         "A dense grid &rarr; average degree &ge;3.6. &ldquo;Calls arrive "
         "faster than answered&rdquo; &rarr; &ge;1.5 alarms/tick on tiers "
         "M/L. &ldquo;Rare equipment&rdquo; &rarr; cat 4 (Rare) &ge;14%."),
        ("5. Landslide Corridor",
         "A single highway &rarr; a corridor (path) backbone with the HQ at "
         "one end: average degree &le;2.35 and no location with &gt;4 roads; "
         "extra roads are only short local chords, so the farthest location "
         "stays &ge;&lfloor;V/4&rfloor; roads away. The far end is a degree-1 "
         "target whose single road one wave closes, so the union of waves "
         "leaves a target unreachable."),
        ("6. Outbreak Camp",
         "&ldquo;Medicine and water&rdquo; &rarr; cat 2+1 &ge;58%. "
         "&ldquo;Supplies spoil&rdquo; &rarr; &ge;half of crates expire by "
         "hour 300. &ldquo;Beacons repeat&rdquo; &rarr; one dominant symbol "
         "is &ge;25% of the log."),
    ]
    for name, txt in studies:
        story.append(Paragraph(name, S["h2"]))
        story.append(Paragraph(txt, S["body"]))
    story.append(Paragraph(
        "Common ranges follow the Section-3 tier table exactly; "
        "<font face='Courier'>generator/config.py</font> is the single source "
        "of truth.", S["body"]))

    # Part 2
    story.append(Paragraph("2. Planted objects and claims — correct by "
                           "construction", S["h1"]))
    planted = [
        "<b>Tour.</b> We write a permutation starting at site 0 and set "
        "tour_length to its measured closed Manhattan length; on tiers L/X "
        "it comes from nearest-neighbour + 2-opt, so it is &le; the NN tour.",
        "<b>Vertex cover.</b> We choose the cover first, then generate every "
        "edge with an endpoint in it, so the cover touches every edge.",
        "<b>Safety assignment.</b> We fix a 0/1 assignment, then build each "
        "3-literal clause with &ge;1 literal already satisfied.",
        "<b>Ration selection.</b> A random non-empty subset is marked "
        "planted=1 and rations_target is set to their exact sum.",
        "<b>Radio.</b> Pattern counts are exact overlapping counts; "
        "edit_bound is the exact Levenshtein distance of the two reports.",
        "<b>Tier-S claims.</b> True optima via exact 0/1-knapsack DP, "
        "weighted interval scheduling, rod-cutting DP, Held&ndash;Karp TSP "
        "and branch-and-bound vertex cover; the validator recomputes each.",
    ]
    for p in planted:
        story.append(Paragraph("&bull;&nbsp; " + p, S["bullet"]))
    story.append(Paragraph(
        "Cross-case variety rules are enforced by re-rolling a single "
        "case&rsquo;s independent RNG <i>salt</i> until it meets the required "
        "quota/band, never disturbing other cases.", S["body"]))

    # Part 3
    story.append(Paragraph("3. The traps (cases 46&ndash;49, tier X)", S["h1"]))
    traps = [
        ("46 — Dock-order trap (study 5 story)",
         "1,500&ndash;3,000 crates whose list is monotone in value, weight "
         "and expiry (3 of 5 fields) while serial and value/kg are not. "
         "Covered by V8(46)."),
        ("47 — Best-looking-crate trap (study 6 story)",
         "12&ndash;60 crates where decreasing value/kg greedy reaches &le;60% "
         "of the optimum: a high-ratio decoy is taken first and blocks the "
         "pair the optimum uses. Covered by V8(47)."),
        ("48 — Shortest-looks-cheapest trap (study 1 story)",
         "1,500&ndash;3,000 locations, hop-diameter &ge;500; a target is "
         "reachable by one expensive road or a cheap detour, so every "
         "fewest-roads route costs &ge;1.5&times; a cheapest route. Covered "
         "by V8(48)."),
        ("49 — Near-miss trap (study 2 story)",
         "50,000&ndash;100,000 symbols that are &ge;90% a one-symbol block; "
         "patterns share a prefix matching &ge;half of all start positions "
         "while one full pattern never occurs. Covered by V8(49)."),
    ]
    for name, txt in traps:
        story.append(Paragraph(name, S["h2"]))
        story.append(Paragraph(txt, S["body"]))

    # Part 4
    story.append(Paragraph("4. What will be hard (two hardest decisions per "
                           "study)", S["h1"]))
    hard = [
        "<b>1. Delta Flood.</b> (a) Route planning — penalised nodes split "
        "cheapest from fewest-roads routes. (b) Inventory — a varied "
        "food/water mix defeats the value/kg greedy.",
        "<b>2. Mountain Earthquake.</b> (a) Emergency queue — bursty equal-"
        "tick alarms. (b) Network planning — a near-tree leaves tight MST "
        "choices.",
        "<b>3. Coastal Cyclone.</b> (a) Rescue scheduling — dense overlaps "
        "make count-vs-value combinatorial. (b) Radio logs — high entropy "
        "stresses search and coding.",
        "<b>4. Urban Flash Flood.</b> (a) Emergency queue — &ge;1.5 "
        "alarms/tick never clears. (b) Route planning — many alternatives "
        "blur the cheapest/shortest gap.",
        "<b>5. Landslide Corridor.</b> (a) Reachability — closures can cut a "
        "target off, so &lsquo;no route&rsquo; must be reported. (b) Network "
        "planning — the corridor leaves no slack for cheap re-linking.",
        "<b>6. Outbreak Camp.</b> (a) Inventory under spoilage — expiry "
        "fights value/weight. (b) Radio logs — a repetitive log makes "
        "near-miss false starts likely.",
    ]
    for p in hard:
        story.append(Paragraph("&bull;&nbsp; " + p, S["bullet"]))

    doc.build(story)
    print("wrote approach.pdf")


# ===========================================================================
# PROPOSAL  (landscape, two wide tables)
# ===========================================================================

def _wrap(S, text, bold=False):
    return Paragraph(text, S["cellb"] if bold else S["cell"])


def proposal_pdf():
    S = styles()
    page = landscape(A4)
    doc = build_doc("proposal.pdf", page, "Algorithm-Selection Report")
    story = []
    # Compact header so the module table fits on page 1 (Section 6: exactly
    # one table per page).
    compact_title = ParagraphStyle(
        "ptitle", parent=S["title"], fontSize=17, leading=20, spaceAfter=1)
    story.append(Paragraph("Algorithm-Selection Report (Proposal)",
                           compact_title))
    story.append(HRFlowable(width="100%", thickness=1.0, color=ACCENT,
                            spaceBefore=2, spaceAfter=3))
    story.append(Paragraph(
        COURSE + " &nbsp;|&nbsp; " + UNIV, S["footer"]))
    story.append(Paragraph(
        GROUP + " &nbsp;|&nbsp; " + SEED + " &nbsp;|&nbsp; complexity "
        "variables: <b>n</b> items, <b>m</b> edges/clauses, <b>V</b> "
        "locations, <b>E</b> roads, <b>W</b> capacity, <b>L</b> log/drum "
        "length.", S["footer"]))
    story.append(Spacer(1, 2 * mm))
    story.append(Paragraph("Page 1 — Decision modules", S["h2"]))

    cols = ["Module", "Problem (in &rarr; out, objective)", "Candidates (time)",
            "Selection (primary / baseline)",
            "Justification (property, assumption, failure)"]
    rows = [
        ("A. Relief inventory",
         "crates (w,v)+capacity W &rarr; indivisible subset weight &le;W, max "
         "value",
         "0/1 knapsack DP O(nW); value/kg greedy O(n log n); B&amp;B O(2^n)",
         "DP O(nW) / value/kg greedy",
         "Small integer weights/values and bounded W make exact DP fast. "
         "Fails if W is huge (use FPTAS); trap 47 breaks the greedy baseline."),
        ("B. Route planning",
         "graph, source, blocked roads &rarr; cheapest route+cost, reachable "
         "set, fewest-roads route",
         "Dijkstra O((V+E)log V); Bellman&ndash;Ford O(VE); BFS O(V+E)",
         "Dijkstra (cost) + BFS (hops) / Bellman&ndash;Ford",
         "Costs minutes+penalty are non-negative, so Dijkstra is correct and "
         "near-linear; BFS gives the independent hop route."),
        ("C. Rescue scheduling",
         "windows [start,finish,value], touching compatible &rarr; max count "
         "/ max value",
         "greedy by finish O(n log n); weighted-interval DP O(n log n); brute "
         "O(2^n)",
         "greedy-by-finish (count) + weighted-interval DP (value) / brute",
         "Intervals on a 0&ndash;1440 line with touching allowed fit the "
         "earliest-finish argument. Brute force fails on M/L sizes."),
        ("D. Emergency queue",
         "alarms (tick,priority) &rarr; release order, one per tick, most "
         "urgent present first",
         "max-heap per tick O(n log n); sort-all O(n log n); scan O(n&middot;"
         "maxtick)",
         "max-heap on priority / full sort",
         "Non-decreasing ticks and &ge;1.2 alarms/tick mean a PQ drains the "
         "present set correctly; ties need a stable rule."),
        ("E. Radio logs",
         "log + two reports &rarr; all phrase starts; min edit distance+"
         "script; prefix-free code",
         "KMP O(L+p) / naive O(Lp); edit DP O(ab) / rec O(3^(a+b)); Huffman "
         "O(&sigma; log &sigma;)",
         "KMP + edit-distance DP + Huffman / naive &amp; recursion",
         "Long logs over 38 symbols: KMP avoids re-scans, Huffman is optimal. "
         "Near-miss trap 49 thrashes naive prefix search."),
        ("F. Network planning",
         "graph with cable costs &rarr; min-cost roads linking all reachable "
         "locations",
         "Kruskal O(E log E)+DSU; Prim O(E log V); Bor&#367;vka O(E log V)",
         "Kruskal + union-find / Prim",
         "Sparse graphs (E&le;3V) make edge-sort MST cheap; DSU handles the "
         "reachable component after closures."),
        ("G. Chains and cuts",
         "pipeline dims (matrix chain); drum prices (rod) &rarr; min-mult "
         "bracketing; max-price cut",
         "matrix-chain DP O(n^3) / Catalan brute; rod DP O(L^2) / rec O(2^L)",
         "both DP / brute-force recursion",
         "Classic optimal-substructure with small n,L per tier; prices are "
         "deliberately non-proportional. Brute force blows up past tier S."),
        ("H. Hard planning",
         "safety (3-SAT); rations (subset-sum); sites (TSP); sensors (vertex "
         "cover)",
         "DPLL vs 2^v; subset-sum DP O(nT) vs 2^n; Held&ndash;Karp O(2^V "
         "V^2) vs V!; B&amp;B cover vs 2^V",
         "DP / Held&ndash;Karp / branch-and-bound + brute baselines",
         "NP-hard in general, but tier-S is small, so exact methods are "
         "tractable and let us plant and verify optima. Large sizes need "
         "heuristics in Iter 2."),
        ("I. Nearest sites &amp; checksums",
         "sites (closest pair); serials (big-number product) &rarr; min "
         "sq-distance pair; product",
         "closest-pair D&amp;C O(n log n) / brute O(n^2); Karatsuba "
         "O(n^1.585) / schoolbook O(n^2)",
         "D&amp;C closest pair + Karatsuba / brute &amp; schoolbook",
         "Grid points and multi-digit serials make sub-quadratic methods pay "
         "off at scale; points are distinct. Brute is fine only on tier S."),
    ]

    tight = ParagraphStyle("tight", parent=S["cell"], fontSize=7,
                           leading=8.6)
    tightb = ParagraphStyle("tightb", parent=tight,
                            fontName="Helvetica-Bold")
    tighth = ParagraphStyle("tighth", parent=S["cellhdr"], fontSize=7.5,
                            leading=9.5)

    def w(text, kind="n"):
        st = {"n": tight, "b": tightb, "h": tighth}[kind]
        return Paragraph(text, st)

    data = [[w(c, "h") for c in cols]]
    for r in rows:
        data.append([w(r[0], "b")] + [w(c, "n") for c in r[1:]])

    widths = [30 * mm, 58 * mm, 54 * mm, 48 * mm, 62 * mm]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(_table_style(pad=2.5))
    story.append(t)

    # page 2 — work division
    from reportlab.platypus import PageBreak
    story.append(PageBreak())
    story.append(Paragraph("Page 2 — Work division", S["h1"]))
    story.append(Paragraph(
        "The group decides how work is shared. Every member can explain the "
        "whole submission: the generator design, seeded-RNG reproducibility, "
        "how each planted object is correct by construction, and how the "
        "validator recomputes and rejects.", S["body"]))

    wcols = ["Member (roll no., section)",
             "Contribution in Iteration 1 — data modules, validator checks, "
             "claims, approach note — and proposed Iteration-2 modules"]
    wrows = [
        ("Hammad Ullah Khan<br/>24I-2539-B — Section B",
         "<b>Data:</b> crates; locations/roads/waves and the network "
         "signature rules; trap cases 46 &amp; 48. "
         "<b>Validator:</b> V1&ndash;V4 and the graph recomputations "
         "(connectivity, BFS, Dijkstra). "
         "<b>Claims:</b> knapsack &amp; vertex-cover optima. "
         "<b>Approach note:</b> parts 1 &amp; 3. "
         "<b>Proposes Iteration-2 modules A, B, F.</b>"),
        ("Ali Bin Tariq<br/>24I-0021-B — Section B",
         "<b>Data:</b> sites/tour, pipeline, drum, sensors, safety, rations, "
         "and the cases/claims assembly. "
         "<b>Validator:</b> V6 (planted tour, cover, assignment, ration "
         "subset) and V8 trap rules. "
         "<b>Claims:</b> rod-cutting &amp; TSP optima; variety-rule "
         "enforcement. "
         "<b>Other:</b> approach-note consolidation and the proposal table. "
         "<b>Proposes Iteration-2 modules G, H, I.</b>"),
        ("Afaq Amin<br/>24I-2542-B — Section B",
         "<b>Data:</b> radio log/patterns/reports; windows; incidents; trap "
         "cases 47 &amp; 49. "
         "<b>Validator:</b> V5 (pattern counts, edit bound, log order) and "
         "V7 radio/window signature rules. "
         "<b>Claims:</b> window count/value optima. "
         "<b>Approach note:</b> parts 2 &amp; 4. "
         "<b>Proposes Iteration-2 modules C, D, E.</b>"),
    ]
    wdata = [[_wrap(S, c, bold=True) for c in wcols]]
    for r in wrows:
        wdata.append([_wrap(S, r[0], bold=True), _wrap(S, r[1])])
    wt = Table(wdata, colWidths=[52 * mm, 200 * mm], repeatRows=1)
    wt.setStyle(_table_style())
    story.append(wt)

    doc.build(story)
    print("wrote proposal.pdf")


def _table_style(pad=4):
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), HEADER_BG),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, ROW_ALT]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBC7D4")),
        ("BOX", (0, 0), (-1, -1), 0.9, NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), pad),
        ("BOTTOMPADDING", (0, 0), (-1, -1), pad),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ])


if __name__ == "__main__":
    approach_pdf()
    proposal_pdf()
