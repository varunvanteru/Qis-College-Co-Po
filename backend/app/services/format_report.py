"""
FORMAT Final Report Generator

Builds the downloadable Excel workbook in the exact layout of
"CN-I CO Attainment 13.08.2022 Final (3)":

  Sheet 1: Internal Evaluation  — full computed sheet (totals, 80/20, %Cal,
           assessment table, CO-Question mapping, CO-PO mapping with ALL
           POs/PSOs, Table 5, CO Avg list)
  Sheet 2: External Evaluation  — Part A/B marks with the two DROPPED Part-B
           values highlighted ORANGE, Final COs, assessment rows, mapping
           table, final CO table
  Sheet 3: Course End Survey    — levels, Level, %age
  Sheet 4: Total Attainment %   — all eight analysis tables + PO contribution
"""

from __future__ import annotations

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.services.format_engine import (
    ALL_PO_IDS, EXTERNAL_PART_A, INTERNAL_COLUMNS,
)

# ── styles ────────────────────────────────────────────────────────────
THIN = Side(style="thin", color="666666")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
LEFT = Alignment(horizontal="left", vertical="center")
BOLD = Font(bold=True, size=10)
TITLE_FONT = Font(bold=True, size=12, color="1F3864")
HDR_FILL = PatternFill("solid", fgColor="F2DCDB")
SUB_FILL = PatternFill("solid", fgColor="DDEBF7")
MAX_FILL = PatternFill("solid", fgColor="FCE4D6")
TOT_FILL = PatternFill("solid", fgColor="E2EFDA")
ORANGE = PatternFill("solid", fgColor="ED7D31")   # dropped Part-B values
YELLOW = PatternFill("solid", fgColor="FFF2CC")


def _set(ws, r, c, value, *, bold=False, fill=None, center=True, border=True,
         font=None):
    cell = ws.cell(r, c, value)
    if border:
        cell.border = BORDER
    cell.alignment = CENTER if center else LEFT
    if bold:
        cell.font = BOLD
    if font:
        cell.font = font
    if fill:
        cell.fill = fill
    return cell


def _merge(ws, r1, c1, r2, c2, value, *, bold=True, fill=None):
    ws.merge_cells(start_row=r1, start_column=c1, end_row=r2, end_column=c2)
    _set(ws, r1, c1, value, bold=bold, fill=fill)
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            ws.cell(r, c).border = BORDER


def _v(x):
    """None -> empty cell"""
    return "" if x is None else x


# ══════════════════════════════════════════════════════════════════════
# Internal Evaluation sheet
# ══════════════════════════════════════════════════════════════════════

def _write_internal(ws, result: dict, meta: dict):
    internal = result["internal"]
    students = internal["students"]
    assessment = internal["assessment"]
    max_marks = internal["max_marks"]

    # metadata + title
    _merge(ws, 2, 4, 2, 13, f"Academic Year: {meta.get('academic_year', '')}")
    _merge(ws, 3, 4, 3, 13, f"Course Name: {meta.get('course_name', '')}")
    _merge(ws, 4, 4, 4, 13, f"Faculty Name: {meta.get('faculty_name', '')}")
    _merge(ws, 6, 1, 6, 35, "Assessment of Continuous Internal Evaluation")
    ws.cell(6, 1).font = TITLE_FONT

    # column layout of the full sheet
    # A B C | D E F G | H | I J K | L | M | N O P Q | R | S T U | V | W |
    # X Y Z AA | AB | AC AD AE AF | AG | AH | AI
    hdr = 11   # group header row
    qids = [q for _, q, _, _, _ in INTERNAL_COLUMNS]
    col_of = {}
    data_cols = [
        ("m1s_1a", 4), ("m1s_1b", 5), ("m1s_2", 6), ("m1s_3", 7),
        ("m1o_1", 9), ("m1o_2", 10), ("m1o_3", 11),
        ("m2s_1a", 14), ("m2s_1b", 15), ("m2s_2", 16), ("m2s_3", 17),
        ("m2o_1", 19), ("m2o_2", 20), ("m2o_3", 21),
        ("asg_1", 24), ("asg_2", 25), ("asg_4", 26), ("asg_5", 27),
    ]
    col_of = dict(data_cols)

    _merge(ws, hdr, 1, hdr + 4, 1, "S. No.", fill=HDR_FILL)
    _merge(ws, hdr, 2, hdr + 4, 2, "Roll No.", fill=HDR_FILL)
    _merge(ws, hdr, 3, hdr + 4, 3, "Name of the Student", fill=HDR_FILL)

    _merge(ws, hdr, 4, hdr, 13, "FIRST MID EXAMINATION", fill=SUB_FILL)
    _merge(ws, hdr, 14, hdr, 23, "SECOND MID EXAMINATION", fill=SUB_FILL)
    _merge(ws, hdr, 24, hdr, 28, "Assignment (Max. Marks)", fill=SUB_FILL)
    _merge(ws, hdr, 29, hdr + 1, 32, "", fill=None)

    _merge(ws, hdr + 1, 4, hdr + 1, 8, "Subjective Questions (Max. Marks)", fill=SUB_FILL)
    _merge(ws, hdr + 1, 9, hdr + 1, 13, "Objective Questions (Max. Marks)", fill=SUB_FILL)
    _merge(ws, hdr + 1, 14, hdr + 1, 18, "Subjective Questions (Max. Marks)", fill=SUB_FILL)
    _merge(ws, hdr + 1, 19, hdr + 1, 23, "Objective Questions (Max. Marks)", fill=SUB_FILL)

    co_row = hdr + 2
    _merge(ws, co_row, 4, co_row, 5, "CO-1", fill=SUB_FILL)
    _set(ws, co_row, 6, "CO-2", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 7, "CO-3", bold=True, fill=SUB_FILL)
    _merge(ws, co_row, 8, hdr + 3, 8, "Total Subjective", fill=TOT_FILL)
    _set(ws, co_row, 9, "CO-1", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 10, "CO-2", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 11, "CO-3", bold=True, fill=SUB_FILL)
    _merge(ws, co_row, 12, hdr + 3, 12, "Total Objective", fill=TOT_FILL)
    _merge(ws, co_row, 13, hdr + 3, 13, "TOTAL\nI MID", fill=TOT_FILL)
    _merge(ws, co_row, 14, co_row, 15, "CO-4", fill=SUB_FILL)
    _set(ws, co_row, 16, "CO-5", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 17, "CO-6", bold=True, fill=SUB_FILL)
    _merge(ws, co_row, 18, hdr + 3, 18, "Total Subjective", fill=TOT_FILL)
    _set(ws, co_row, 19, "CO-4", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 20, "CO-5", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 21, "CO-6", bold=True, fill=SUB_FILL)
    _merge(ws, co_row, 22, hdr + 3, 22, "Total Objective", fill=TOT_FILL)
    _merge(ws, co_row, 23, hdr + 3, 23, "TOTAL\nII MID", fill=TOT_FILL)
    _set(ws, co_row, 24, "CO-1", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 25, "CO-2", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 26, "CO-4", bold=True, fill=SUB_FILL)
    _set(ws, co_row, 27, "CO-5", bold=True, fill=SUB_FILL)
    _merge(ws, co_row, 28, hdr + 3, 28, "TOTAL\nAssignment", fill=TOT_FILL)
    _merge(ws, co_row, 29, hdr + 3, 29, "80%\nof\nMID-I", fill=TOT_FILL)
    _merge(ws, co_row, 30, hdr + 3, 30, "20%\nof\nMID-I", fill=TOT_FILL)
    _merge(ws, co_row, 31, hdr + 3, 31, "80%\nof\nMID-II", fill=TOT_FILL)
    _merge(ws, co_row, 32, hdr + 3, 32, "20%\nof\nMID-II", fill=TOT_FILL)
    _merge(ws, co_row, 33, hdr + 3, 33, "Total\nAssignment\nMarks", fill=TOT_FILL)
    _merge(ws, co_row, 34, hdr + 3, 34, "% Cal.\nTotal\nMarks", fill=TOT_FILL)
    _merge(ws, co_row, 35, hdr + 3, 35, "Total\nMarks", fill=TOT_FILL)

    # sub-question row (a/b)
    ab_row = hdr + 3
    subq = {"m1s_1a": "a", "m1s_1b": "b", "m1s_2": "a", "m1s_3": "a",
            "m2s_1a": "a", "m2s_1b": "b", "m2s_2": "a", "m2s_3": "a"}
    for qid, c in data_cols:
        _set(ws, ab_row, c, subq.get(qid, ""), fill=SUB_FILL)

    # max marks row
    mx_row = hdr + 4
    for qid, c in data_cols:
        _set(ws, mx_row, c, max_marks.get(qid, ""), bold=True, fill=MAX_FILL)
    subj1_max = sum(max_marks.get(q, 0) for q in ("m1s_1a", "m1s_1b", "m1s_2", "m1s_3"))
    obj1_max = sum(max_marks.get(q, 0) for q in ("m1o_1", "m1o_2", "m1o_3"))
    subj2_max = sum(max_marks.get(q, 0) for q in ("m2s_1a", "m2s_1b", "m2s_2", "m2s_3"))
    obj2_max = sum(max_marks.get(q, 0) for q in ("m2o_1", "m2o_2", "m2o_3"))
    asg_max = sum(max_marks.get(q, 0) for q in ("asg_1", "asg_2", "asg_4", "asg_5"))
    _set(ws, mx_row, 8, subj1_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 12, obj1_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 13, subj1_max + obj1_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 18, subj2_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 22, obj2_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 23, subj2_max + obj2_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 28, asg_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 29, round(0.8 * (subj1_max + obj1_max), 2), bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 30, round(0.2 * (subj1_max + obj1_max), 2), bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 31, round(0.8 * (subj2_max + obj2_max), 2), bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 32, round(0.2 * (subj2_max + obj2_max), 2), bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 33, asg_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 34, subj1_max + obj1_max, bold=True, fill=MAX_FILL)
    _set(ws, mx_row, 35, subj1_max + obj1_max + asg_max, bold=True, fill=MAX_FILL)

    # student rows (AB is per cell — a student can be absent for one exam only)
    r0 = mx_row + 1
    for i, s in enumerate(students):
        r = r0 + i
        ab = set(s.get("ab_cells", []))
        _set(ws, r, 1, s["sno"])
        _set(ws, r, 2, s["roll_no"], center=False)
        _set(ws, r, 3, s["name"], center=False)
        for qid, c in data_cols:
            val = s["marks"].get(qid)
            _set(ws, r, c, "AB" if qid in ab else _v(val))
        _set(ws, r, 8, _v(s["total_subj_1"]))
        _set(ws, r, 12, _v(s["total_obj_1"]))
        _set(ws, r, 13, _v(s["total_mid1"]))
        _set(ws, r, 18, _v(s["total_subj_2"]))
        _set(ws, r, 22, _v(s["total_obj_2"]))
        _set(ws, r, 23, _v(s["total_mid2"]))
        _set(ws, r, 28, _v(s["total_assignment"]))
        _set(ws, r, 29, _v(s["pct_80_mid1"]))
        _set(ws, r, 30, _v(s["pct_20_mid1"]))
        _set(ws, r, 31, _v(s["pct_80_mid2"]))
        _set(ws, r, 32, _v(s["pct_20_mid2"]))
        _set(ws, r, 33, _v(s["total_assignment"]))
        _set(ws, r, 34, _v(s["pct_cal"]))
        _set(ws, r, 35, _v(s["total_marks"]))

    # assessment table
    ar = r0 + len(students) + 2
    labels = ["No. of students attempted", "Benchmark marks",
              "No. of students scored > = benchmark", "Assessment", "Attainment"]
    keys = ["attempted", "benchmark", "scored", "pct", "attainment"]
    _merge(ws, ar - 1, 4, ar - 1, 27, "Assessment (per question column)", fill=HDR_FILL)
    for j, (lbl, key) in enumerate(zip(labels, keys)):
        _merge(ws, ar + j, 1, ar + j, 3, lbl, bold=True)
        for qid, c in data_cols:
            _set(ws, ar + j, c, assessment[qid][key])

    # CO-Question mapping table — written VERBATIM as the faculty uploaded
    # it (same header structure, same columns, same '1' positions)
    co_q = internal["co_question_display"]
    avgs = internal["co_question_averages"]
    mr = ar + 7
    n_hdr = len(co_q["header_rows"]) if co_q else 1
    n_rows = len(co_q["rows"]) if co_q else 0
    if co_q:
        avg_col = 4 + co_q["num_cols"]
        _merge(ws, mr, 1, mr, avg_col,
               "Map the COs with  Questions by marking 1 in the "
               "respective cells, otherwise leave BLANK", fill=HDR_FILL)
        for hi, hrow in enumerate(co_q["header_rows"]):
            r = mr + 1 + hi
            for cell in hrow:
                c = cell["col"]
                if cell["span"] > 1 or cell["row_span"] > 1:
                    _merge(ws, r, c, r + cell["row_span"] - 1,
                           c + cell["span"] - 1, cell["label"], fill=SUB_FILL)
                else:
                    _set(ws, r, c, cell["label"], bold=True, fill=SUB_FILL)
        _merge(ws, mr + 1, avg_col, mr + n_hdr, avg_col, "Average", fill=HDR_FILL)
        for j, row in enumerate(co_q["rows"]):
            r = mr + 1 + n_hdr + j
            _set(ws, r, 3, row["co_label"], bold=True, fill=HDR_FILL)
            for k, cell in enumerate(row["cells"]):
                _set(ws, r, 4 + k, _v(cell))
            _set(ws, r, avg_col, _v(avgs[j] if j < len(avgs) else None), fill=YELLOW)

    # CO-PO mapping — ALL POs and PSOs
    cp = internal["co_po"]
    pr = mr + 1 + n_hdr + n_rows + 2
    _merge(ws, pr, 1, pr, 19, "Map the Course Outcome LEVEL with the "
           "Program Outcomes(POs) and Program Specific Outcomes(PSOs)", fill=HDR_FILL)
    _merge(ws, pr + 1, 3, pr + 1, 18, "Mapping of COs with POs and PSOs", fill=SUB_FILL)
    hr = pr + 2
    _set(ws, hr, 3, "CO No.", bold=True, fill=HDR_FILL)
    for k, pid in enumerate(ALL_PO_IDS):
        _set(ws, hr, 4 + k, pid, bold=True, fill=HDR_FILL)
    _set(ws, hr, 4 + len(ALL_PO_IDS), "CO Average", bold=True, fill=HDR_FILL)
    for j, row in enumerate(cp["rows"]):
        r = hr + 1 + j
        _set(ws, r, 3, row["co_label"], bold=True, fill=HDR_FILL)
        for k, pid in enumerate(ALL_PO_IDS):
            _set(ws, r, 4 + k, _v(row["values"][pid]))
        _set(ws, r, 4 + len(ALL_PO_IDS), _v(row["co_average"]), fill=YELLOW)
    avg_r = hr + 1 + len(cp["rows"])
    _set(ws, avg_r, 3, "AVG", bold=True, fill=HDR_FILL)
    _set(ws, avg_r + 1, 3, "WEIGHTAGE", bold=True, fill=HDR_FILL)
    for k, pid in enumerate(ALL_PO_IDS):
        _set(ws, avg_r, 4 + k, _v(cp["avg_row"][pid]))
        _set(ws, avg_r + 1, 4 + k, _v(cp["weightage_row"][pid]))
    _set(ws, avg_r, 4 + len(ALL_PO_IDS), _v(cp["course_avg"]), fill=YELLOW)
    _merge(ws, avg_r + 2, 3, avg_r + 2, 17,
           f"Course Target Value ({cp['target_pct']:g}% of course Avg.)", fill=HDR_FILL)
    _set(ws, avg_r + 2, 4 + len(ALL_PO_IDS), _v(cp["course_target"]), bold=True, fill=YELLOW)

    # Table 5
    t5 = internal["table5"]
    tr = avg_r + 5
    _merge(ws, tr, 1, tr, 24, "Map the COs with  Questions by marking 1 in the "
           "respective cells, otherwise leave BLANK", fill=HDR_FILL)
    hr5 = tr + 1
    _set(ws, hr5, 3, "CO No.", bold=True, fill=HDR_FILL)
    q_order = [q for _, q, _, _, _ in INTERNAL_COLUMNS]
    for k, qid in enumerate(q_order):
        sec = qid.split("_")[0]
        _set(ws, hr5, 4 + k, {"m1s": "MID-I Sub", "m1o": "MID-I Obj",
                              "m2s": "MID-II Sub", "m2o": "MID-II Obj",
                              "asg": "Asg"}[sec] + " " + assessment[qid]["label"],
             bold=True, fill=SUB_FILL)
    extra = ["Sub Avg.", "Obj Avg.", "Asg Avg.", "CO Avg.", "CO Level", "Attainment"]
    for k, lbl in enumerate(extra):
        _set(ws, hr5, 4 + len(q_order) + k, lbl, bold=True, fill=HDR_FILL)
    for j, t in enumerate(t5):
        r = hr5 + 1 + j
        _set(ws, r, 3, t["co_label"], bold=True, fill=HDR_FILL)
        for k, qid in enumerate(q_order):
            _set(ws, r, 4 + k, _v(t["cells"].get(qid)))
        vals = [t["sub_avg"], t["obj_avg"], t["asg_avg"], t["co_avg"],
                t["co_level"], t["attainment"]]
        for k, v in enumerate(vals):
            _set(ws, r, 4 + len(q_order) + k, _v(v), fill=YELLOW)

    # CO Avg list
    lr = hr5 + len(t5) + 3
    _set(ws, lr, 3, "CO No.", bold=True, fill=HDR_FILL)
    _set(ws, lr, 4, "CO Avg.", bold=True, fill=HDR_FILL)
    for j, t in enumerate(t5):
        _set(ws, lr + 1 + j, 3, t["co_label"], bold=True)
        _set(ws, lr + 1 + j, 4, _v(t["co_avg"]))

    # column widths
    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 30
    for c in range(4, 36):
        ws.column_dimensions[get_column_letter(c)].width = 8


# ══════════════════════════════════════════════════════════════════════
# External Evaluation sheet
# ══════════════════════════════════════════════════════════════════════

def _write_external(ws, result: dict, meta: dict):
    external = result["external"]
    students = external["students"]
    assessment = external["assessment"]

    _merge(ws, 7, 1, 7, 25, "Semester End Examinations(SEE) - Marks Award List "
           "for CO-PO Attainment Calulations")
    ws.cell(7, 1).font = TITLE_FONT

    hdr = 9
    _merge(ws, hdr, 1, hdr + 3, 1, "S. No.", fill=HDR_FILL)
    _merge(ws, hdr, 2, hdr + 3, 2, "Roll No.", fill=HDR_FILL)
    _merge(ws, hdr, 3, hdr + 3, 3, "Name of the Student", fill=HDR_FILL)
    _merge(ws, hdr, 4, hdr, 13, "PART - A Question No. 1 (2Marks each)", fill=SUB_FILL)
    _merge(ws, hdr, 14, hdr, 19, "PART B  - Question No. 2 to 7 (10Marks each)", fill=SUB_FILL)
    _merge(ws, hdr, 20, hdr, 25, "Final COs", fill=TOT_FILL)

    co_spans = [("CO-1", 4, 5), ("CO-2", 6, 6), ("CO-3", 7, 8),
                ("CO-4", 9, 10), ("CO-5", 11, 12), ("CO-6", 13, 13)]
    for lbl, c1, c2 in co_spans:
        if c1 == c2:
            _set(ws, hdr + 1, c1, lbl, bold=True, fill=SUB_FILL)
        else:
            _merge(ws, hdr + 1, c1, hdr + 1, c2, lbl, fill=SUB_FILL)
    for i in range(6):
        _set(ws, hdr + 1, 14 + i, f"CO-{i+1}", bold=True, fill=SUB_FILL)
        _set(ws, hdr + 1, 20 + i, f"CO-{i+1}", bold=True, fill=TOT_FILL)
    subs = ["a", "b", "a", "a", "b", "a", "b", "a", "b", "a"]
    for k, s_ in enumerate(subs):
        _set(ws, hdr + 2, 4 + k, s_, fill=SUB_FILL)
    for i in range(6):
        _set(ws, hdr + 2, 14 + i, "a", fill=SUB_FILL)
        _set(ws, hdr + 2, 20 + i, "", fill=TOT_FILL)
    # max marks
    for k in range(10):
        _set(ws, hdr + 3, 4 + k, 2, bold=True, fill=MAX_FILL)
    for i in range(6):
        _set(ws, hdr + 3, 14 + i, 10, bold=True, fill=MAX_FILL)
        _set(ws, hdr + 3, 20 + i, external["final_max"][f"CO{i+1}"], bold=True, fill=MAX_FILL)

    pa_qids = [q for _, q, _, _ in EXTERNAL_PART_A]
    r0 = hdr + 4
    for i, s in enumerate(students):
        r = r0 + i
        ab = set(s.get("ab_cells", []))
        _set(ws, r, 1, s["sno"])
        _set(ws, r, 2, s["roll_no"], center=False)
        _set(ws, r, 3, s["name"], center=False)
        for k, qid in enumerate(pa_qids):
            v = s["part_a"].get(qid)
            _set(ws, r, 4 + k, "AB" if qid in ab else _v(v))
        for j in range(6):
            qid = f"pb_co{j+1}"
            v = s["part_b"].get(qid)
            cell = _set(ws, r, 14 + j, "AB" if qid in ab else _v(v))
            if j in s["dropped"]:
                cell.fill = ORANGE          # least-2 values marked orange
        for j in range(6):
            # absent students show AB in every Final CO column (like the
            # faculty workbook); AB is never counted as attempted
            _set(ws, r, 20 + j,
                 "AB" if s["is_absent"] else _v(s["final_cos"].get(f"CO{j+1}")))

    # assessment rows
    ar = r0 + len(students) + 2
    labels = ["No. of students attempted", "Benchmark marks",
              "No. of students scored > = benchmark", "Assessment", "Attainment"]
    keys = ["attempted", "benchmark", "scored", "pct", "attainment"]
    all_cols = ([(4 + k, q) for k, q in enumerate(pa_qids)]
                + [(14 + j, f"pb_co{j+1}") for j in range(6)]
                + [(20 + j, f"final_co{j+1}") for j in range(6)])
    for j, (lbl, key) in enumerate(zip(labels, keys)):
        _merge(ws, ar + j, 1, ar + j, 3, lbl, bold=True)
        for c, qid in all_cols:
            _set(ws, ar + j, c, assessment[qid][key])

    # uploaded mapping table (displayed as-is)
    mr = ar + 7
    _merge(ws, mr, 1, mr, 20, "Map the COs with  Questions by marking 1 in the "
           "respective cells, otherwise leave BLANK", fill=HDR_FILL)
    _set(ws, mr + 1, 3, "CO No.", bold=True, fill=HDR_FILL)
    _set(ws, mr + 1, 20, "Average", bold=True, fill=HDR_FILL)
    for j, row in enumerate(external["mapping_display"]):
        r = mr + 2 + j
        _set(ws, r, 3, row["co_label"], bold=True, fill=HDR_FILL)
        for k, cell in enumerate(row["cells"]):
            _set(ws, r, 4 + k, _v(cell))
        avg = external["mapping_averages"]
        _set(ws, r, 20, _v(avg[j] if j < len(avg) else None), fill=YELLOW)

    # CO-PO/PSO mapping table (same as Internal — ALL POs and PSOs shown)
    cp = result["internal"]["co_po"]
    pr = mr + 2 + max(len(external["mapping_display"]), 6) + 2
    _merge(ws, pr, 1, pr, 19, "Map the Course Outcome LEVEL with the "
           "Program Outcomes(POs) and Program Specific Outcomes(PSOs)", fill=HDR_FILL)
    _merge(ws, pr + 1, 3, pr + 1, 18, "Mapping of COs with POs and PSOs", fill=SUB_FILL)
    hrp = pr + 2
    _set(ws, hrp, 3, "CO No.", bold=True, fill=HDR_FILL)
    for k, pid in enumerate(ALL_PO_IDS):
        _set(ws, hrp, 4 + k, pid, bold=True, fill=HDR_FILL)
    _set(ws, hrp, 4 + len(ALL_PO_IDS), "CO Average", bold=True, fill=HDR_FILL)
    for j, row in enumerate(cp["rows"]):
        r = hrp + 1 + j
        _set(ws, r, 3, row["co_label"], bold=True, fill=HDR_FILL)
        for k, pid in enumerate(ALL_PO_IDS):
            _set(ws, r, 4 + k, _v(row["values"][pid]))
        _set(ws, r, 4 + len(ALL_PO_IDS), _v(row["co_average"]), fill=YELLOW)
    avg_r = hrp + 1 + len(cp["rows"])
    _set(ws, avg_r, 3, "AVG", bold=True, fill=HDR_FILL)
    _set(ws, avg_r + 1, 3, "WEIGHTAGE", bold=True, fill=HDR_FILL)
    for k, pid in enumerate(ALL_PO_IDS):
        _set(ws, avg_r, 4 + k, _v(cp["avg_row"][pid]))
        _set(ws, avg_r + 1, 4 + k, _v(cp["weightage_row"][pid]))
    _set(ws, avg_r, 4 + len(ALL_PO_IDS), _v(cp["course_avg"]), fill=YELLOW)
    _merge(ws, avg_r + 2, 3, avg_r + 2, 17,
           f"Course Target Value ({cp['target_pct']:g}% of course Avg.)", fill=HDR_FILL)
    _set(ws, avg_r + 2, 4 + len(ALL_PO_IDS), _v(cp["course_target"]), bold=True, fill=YELLOW)

    # final CO table
    ft = external["final_table"]
    tr = avg_r + 5
    _merge(ws, tr, 1, tr, 23, "Map the COs with  Questions by marking 1 in the "
           "respective cells, otherwise leave BLANK", fill=HDR_FILL)
    hr5 = tr + 1
    _set(ws, hr5, 3, "CO No.", bold=True, fill=HDR_FILL)
    ext_q_cols = pa_qids + [f"pb_co{j+1}" for j in range(6)]
    for k, qid in enumerate(ext_q_cols):
        _set(ws, hr5, 4 + k, qid.replace("pa_", "").replace("pb_", "PB ").replace("_", " ").upper(),
             bold=True, fill=SUB_FILL)
    for k, lbl in enumerate(["CO Avg.", "CO Level", "Attainment"]):
        _set(ws, hr5, 4 + len(ext_q_cols) + k, lbl, bold=True, fill=HDR_FILL)
    for j, t in enumerate(ft):
        r = hr5 + 1 + j
        _set(ws, r, 3, t["co_label"], bold=True, fill=HDR_FILL)
        for k, qid in enumerate(ext_q_cols):
            _set(ws, r, 4 + k, _v(t["cells"].get(qid)))
        _set(ws, r, 4 + len(ext_q_cols), _v(t["co_avg"]), fill=YELLOW)
        _set(ws, r, 5 + len(ext_q_cols), t["co_level"], fill=YELLOW)
        _set(ws, r, 6 + len(ext_q_cols), t["attainment"], fill=YELLOW)

    # CO Avg list
    lr = hr5 + len(ft) + 3
    _set(ws, lr, 3, "CO No.", bold=True, fill=HDR_FILL)
    _set(ws, lr, 4, "CO Avg.", bold=True, fill=HDR_FILL)
    for j, t in enumerate(ft):
        _set(ws, lr + 1 + j, 3, t["co_label"], bold=True)
        _set(ws, lr + 1 + j, 4, _v(t["co_avg"]))

    ws.column_dimensions["A"].width = 6
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 30
    for c in range(4, 26):
        ws.column_dimensions[get_column_letter(c)].width = 7.5


# ══════════════════════════════════════════════════════════════════════
# Course End Survey sheet
# ══════════════════════════════════════════════════════════════════════

def _write_survey(ws, result: dict):
    survey = result["survey"]
    _merge(ws, 1, 1, 1, 10, "INDIRECT ASSESSMENT - COURSE END SURVEY", fill=HDR_FILL)
    _merge(ws, 2, 1, 3, 1, "CO No.", fill=HDR_FILL)
    _merge(ws, 2, 2, 3, 2, "Description", fill=HDR_FILL)
    _merge(ws, 2, 3, 3, 3, "No. of\nStudents", fill=TOT_FILL)
    _merge(ws, 2, 4, 2, 8, "Levels", fill=SUB_FILL)
    for k, lvl in enumerate(["5", "4", "3", "2", "1"]):
        _set(ws, 3, 4 + k, lvl, bold=True, fill=SUB_FILL)
    _merge(ws, 2, 9, 3, 9, "Level", fill=YELLOW)
    _merge(ws, 2, 10, 3, 10, "% age", fill=YELLOW)
    for j, r_ in enumerate(survey["rows"]):
        r = 4 + j
        _set(ws, r, 1, r_["co_label"], bold=True, fill=HDR_FILL)
        _set(ws, r, 2, r_["description"], center=False)
        _set(ws, r, 3, r_["num_students"], fill=TOT_FILL)
        for k, lvl in enumerate(["5", "4", "3", "2", "1"]):
            _set(ws, r, 4 + k, r_["levels"][lvl])
        _set(ws, r, 9, _v(r_["level"]), fill=YELLOW)
        _set(ws, r, 10, _v(r_["pct"]), fill=YELLOW)
    ws.column_dimensions["A"].width = 10
    ws.column_dimensions["B"].width = 60
    for c in range(3, 11):
        ws.column_dimensions[get_column_letter(c)].width = 10


# ══════════════════════════════════════════════════════════════════════
# Total Attainment % sheet
# ══════════════════════════════════════════════════════════════════════

def _write_total(ws, result: dict, meta: dict):
    total = result["total"]
    tp = total["target_pct"]

    _merge(ws, 1, 1, 1, 18, "TOTAL ATTAINMENT %", fill=HDR_FILL)
    _merge(ws, 2, 1, 2, 18,
           f"CO target set = {tp:g}% of (CO average obtained during mapping of "
           "CO Vs PO & PSO)    |    Total Marks % = CIE (40%) + SEE (60%)")

    def table(r0, c0, title, headers, rows, avg_row=None):
        _merge(ws, r0, c0, r0, c0 + len(headers) - 1, title, fill=HDR_FILL)
        for k, h in enumerate(headers):
            _set(ws, r0 + 1, c0 + k, h, bold=True, fill=SUB_FILL)
        for j, row in enumerate(rows):
            for k, v in enumerate(row):
                _set(ws, r0 + 2 + j, c0 + k, _v(v))
        if avg_row:
            r = r0 + 2 + len(rows)
            for k, v in enumerate(avg_row):
                _set(ws, r, c0 + k, _v(v), bold=True, fill=TOT_FILL)

    # % tables
    d = total
    table(4, 1, "Direct attainment %", ["CO No.", "CIE", "SEE", "Total"],
          [[r["co_id"], r["cie"], r["see"], r["total"]] for r in d["direct_pct"]],
          ["Average of CO", d["direct_pct_avg"]["cie"], d["direct_pct_avg"]["see"],
           d["direct_pct_avg"]["total"]])
    table(4, 6, "Indirect attainment %", ["CO No.", "Course End Survey"],
          [[r["co_id"], r["survey_pct"]] for r in d["indirect_pct"]],
          ["Average of CO", d["indirect_pct_avg"]])
    table(4, 9, "Total attainment %", ["CO No.", "Direct", "Indirect", "Total"],
          [[r["co_id"], r["direct"], r["indirect"], r["total"]] for r in d["total_pct"]],
          ["Average of CO", d["total_pct_avg"]["direct"], d["total_pct_avg"]["indirect"],
           d["total_pct_avg"]["total"]])
    table(4, 14, "Course Attainment % Analysis",
          ["CO No.", "CO Average", "CO Target", "Attained", "Target Achieved"],
          [[r["co_id"], r["co_average"], r["co_target"], r["attained"],
            r["target_achieved"]] for r in d["course_att_pct_analysis"]])

    # level tables
    r0 = 4 + 2 + len(d["direct_pct"]) + 3
    table(r0, 1, "Direct attainment", ["CO No.", "CIE", "SEE", "Total"],
          [[r["co_id"], r["cie"], r["see"], r["total"]] for r in d["direct_levels"]],
          ["Average of CO", d["direct_levels_avg"]["cie"], d["direct_levels_avg"]["see"],
           d["direct_levels_avg"]["total"]])
    table(r0, 6, "Indirect attainment", ["CO No.", "Course End Survey"],
          [[r["co_id"], r["survey_grade"]] for r in d["indirect_levels"]],
          ["Average of CO", d["indirect_levels_avg"]])
    table(r0, 9, "Total attainment", ["CO No.", "Direct", "Indirect", "Total"],
          [[r["co_id"], r["direct"], r["indirect"], r["total"]] for r in d["total_levels"]],
          ["Average of CO", d["total_levels_avg"]["direct"], d["total_levels_avg"]["indirect"],
           d["total_levels_avg"]["total"]])
    table(r0, 14, "Course Attainment Levels Analysis",
          ["CO No.", "CO Average", "CO Target", "Attained", "Target Achieved"],
          [[r["co_id"], r["co_avg"], r["co_target"], r["attained"],
            r["target_achieved"]] for r in d["course_att_levels_analysis"]])

    # PO contribution — ALL POs and PSOs, even zero
    pr = r0 + 2 + len(d["direct_levels"]) + 3
    _merge(ws, pr, 1, pr, 18, "Course Contribution towards POs and  PSOs  attainment",
           fill=HDR_FILL)
    hr = pr + 2
    _merge(ws, hr - 1, 3, hr - 1, 16, "ASSESSMENT OF POs and PSOs through the COURSE",
           fill=SUB_FILL)
    _set(ws, hr - 1, 1, f"Course Code: {meta.get('course_code', '')}", bold=True)
    for k, pid in enumerate(ALL_PO_IDS):
        _set(ws, hr, 3 + k, pid, bold=True, fill=SUB_FILL)
    rows = [("PO Avg", "po_avg"), ("PO Attainment", "po_attainment"),
            ("PO Target", "po_target"), ("Target Achieved", "target_achieved")]
    po_of = {r["po_id"]: r for r in d["po_rows"]}
    for j, (lbl, key) in enumerate(rows):
        _merge(ws, hr + 1 + j, 1, hr + 1 + j, 2, lbl)
        for k, pid in enumerate(ALL_PO_IDS):
            _set(ws, hr + 1 + j, 3 + k, _v(po_of[pid][key]))

    for c in range(1, 19):
        ws.column_dimensions[get_column_letter(c)].width = 12


# ══════════════════════════════════════════════════════════════════════
# Entry point
# ══════════════════════════════════════════════════════════════════════

def generate_format_report(result: dict, out_path: str, meta: dict) -> None:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "Internal Evaluation"
    _write_internal(ws1, result, meta)
    ws2 = wb.create_sheet("External Evaluation")
    _write_external(ws2, result, meta)
    ws3 = wb.create_sheet("Course End Survey")
    _write_survey(ws3, result)
    ws4 = wb.create_sheet("Total Attainment %")
    _write_total(ws4, result, meta)
    wb.save(out_path)
