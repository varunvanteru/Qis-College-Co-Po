"""
FORMAT Workbook Engine

Computes the complete CO-PO attainment pipeline from the RAW faculty upload
("CN-I CO Attainment 15.06.2026 (FORMAT)" layout). The faculty uploads only
raw marks; every derived value below is computed by the system and verified
cell-by-cell against "CN-I CO Attainment 13.08.2022 Final (3)".

FORMAT workbook layout
──────────────────────
Sheet "Internal Evaluation":
  Row 5 = max marks, students from row 6. Columns:
    A=S.No  B=Roll  C=Name
    D-G  = MID-I Subjective  CO-1(a), CO-1(b), CO-2(a), CO-3(a)
    H-J  = MID-I Objective   CO-1, CO-2, CO-3
    K-N  = MID-II Subjective CO-4(a), CO-4(b), CO-5(a), CO-6(a)
    O-Q  = MID-II Objective  CO-4, CO-5, CO-6
    R-U  = Assignment        CO-1, CO-2, CO-4, CO-5
  Below students: CO-Question mapping table, then CO-PO/PSO mapping table
  (CO rows with PO1..PO12, PSO1, PSO2).

Sheet "External Evaluation":
  Row 4 = max marks, students from row 5. Columns:
    A=S.No B=Roll C=Name
    D-M = PART A (2 marks each): CO-1(a,b) CO-2(a) CO-3(a,b) CO-4(a,b) CO-5(a,b) CO-6(a)
    N-S = PART B (10 marks each): CO-1..CO-6
  Below students: CO-Question mapping table (displayed as uploaded).

Sheet "Course end survey":
  Rows from 4: CO No | Description | No. of Students | counts for levels 5,4,3,2,1

Verified formulas (from the Final workbook)
───────────────────────────────────────────
Internal per student:
  TotalSubj = sum of subjective COs      TotalObj = sum of objective COs
  TOTAL MID = TotalSubj + TotalObj       TotalAsg = sum of assignment COs
  80%/20% of each MID displayed raw (x*0.8 / x*0.2)
  %Cal      = ROUNDUP(0.8*MAX(M1,M2) + 0.2*MIN(M1,M2))
  TotalMarks= %Cal + TotalAsg
Assessment per question column:
  attempted = COUNTIF(">0")   benchmark = max*benchmark_pct (default 50%)
  scored    = COUNTIF("> benchmark")  (STRICTLY greater)
  pct       = scored/attempted*100
  attainment= pct>=80 -> 3 | pct>=70 -> 2 | else 1        (CIE)
Internal Table 5:
  mapped cell = assessment pct of that question
  SubAvg = AVERAGE(subj cells)  ObjAvg = AVERAGE(obj cells) AsgAvg = AVERAGE(asg cells)
  COAvg  = AVERAGE(SubAvg, ObjAvg, AsgAvg)   (blank sections skipped)
  COLevel: >=80 ->3, >=70 ->2, else 1        Attainment: YES if COAvg>=60
CO-PO table:
  CO Average = mean of the CO's non-blank PO/PSO levels
  AVG(PO)    = mean of non-blank column values (0 when unmapped)
  WEIGHTAGE  = AVG/3
  Course Target = mean(CO Averages) * target_pct  (default 70%)
External:
  Final CO(i) = sum(PART A cols of CO i) + PART B CO i   [only for kept COs]
  kept = highest 4 of the 6 PART B values; the 2 lowest are DROPPED
  (dropped cells rendered orange; dropped CO's Final cell left blank)
  Assessment rows identical to internal but:
    PART A/B attainment thresholds 80/70; Final CO thresholds 70/60
  CO Avg (per CO) = assessment pct of its Final CO column
  CO Level: >=70 ->3, >=60 ->2, else 1       Attainment: YES if COAvg>=60
Survey:
  Level = ROUND(((5*n5+4*n4+3*n3+2*n2+1*n1)/sum(n))*(3/5), 2)
  %age  = Level*(100/3)
Total Attainment:
  Direct% = 0.4*CIE + 0.6*SEE      Total% = 0.8*Direct + 0.2*Indirect
  CIE level: >=80:3 >=70:2 >=60:1 else 0
  SEE level: >=70:3 >=60:2 >=50:1 else 0
  DirectLvl = 0.4*CIElvl+0.6*SEElvl   TotalLvl = 0.8*DirectLvl+0.2*SurveyLvl
  PO Avg (from internal CO-PO AVG row)  PO Attainment = POAvg*avg(TotalLvl)/3
  PO Target = POAvg*target_pct          Achieved: YES if Target <= Attainment
"""

from __future__ import annotations

import math
import re
from typing import Any, Optional

import openpyxl

# ──────────────────────────────────────────────────────────────────────
# Column/question metadata (canonical FORMAT layout)
# ──────────────────────────────────────────────────────────────────────

# Internal data columns: (excel col index, question id, section, CO id, header label)
INTERNAL_COLUMNS = [
    (4,  "m1s_1a", "mid1_subj", "CO1", "1a"),
    (5,  "m1s_1b", "mid1_subj", "CO1", "1b"),
    (6,  "m1s_2",  "mid1_subj", "CO2", "2"),
    (7,  "m1s_3",  "mid1_subj", "CO3", "3"),
    (8,  "m1o_1",  "mid1_obj",  "CO1", "1"),
    (9,  "m1o_2",  "mid1_obj",  "CO2", "2"),
    (10, "m1o_3",  "mid1_obj",  "CO3", "3"),
    (11, "m2s_1a", "mid2_subj", "CO4", "1a"),
    (12, "m2s_1b", "mid2_subj", "CO4", "1b"),
    (13, "m2s_2",  "mid2_subj", "CO5", "2"),
    (14, "m2s_3",  "mid2_subj", "CO6", "3"),
    (15, "m2o_1",  "mid2_obj",  "CO4", "1"),
    (16, "m2o_2",  "mid2_obj",  "CO5", "2"),
    (17, "m2o_3",  "mid2_obj",  "CO6", "3"),
    (18, "asg_1",  "assignment", "CO1", "1"),
    (19, "asg_2",  "assignment", "CO2", "2"),
    (20, "asg_4",  "assignment", "CO4", "4"),
    (21, "asg_5",  "assignment", "CO5", "5"),
]

SECTION_OF = {qid: sec for _, qid, sec, _, _ in INTERNAL_COLUMNS}
CO_OF_QUESTION = {qid: co for _, qid, _, co, _ in INTERNAL_COLUMNS}

# Canonical CO -> question ids (matches the Final workbook Table-5 formulas)
CO_QUESTIONS = {
    "CO1": ["m1s_1a", "m1s_1b", "m1o_1", "asg_1"],
    "CO2": ["m1s_2", "m1o_2", "asg_2"],
    "CO3": ["m1s_3", "m1o_3"],
    "CO4": ["m2s_1a", "m2s_1b", "m2o_1", "asg_4"],
    "CO5": ["m2s_2", "m2o_2", "asg_5"],
    "CO6": ["m2s_3", "m2o_3"],
}

# The faculty's verified workbook pulls these VALUES for Table-5 cells.
# NOTE: for C126.2 and C126.3 the objective references in the source
# workbook point one column left (CO-2 obj cell shows CO-1's objective
# assessment %, CO-3 obj cell shows CO-2's).  The faculty confirmed those
# outputs as correct, so we replicate the workbook cell-for-cell.
TABLE5_VALUE_SOURCE = {
    ("CO2", "m1o_2"): "m1o_1",
    ("CO3", "m1o_3"): "m1o_2",
}

# External data columns: PART A (col, qid, CO, sub-label)
EXTERNAL_PART_A = [
    (4,  "pa_co1_a", "CO1", "a"), (5,  "pa_co1_b", "CO1", "b"),
    (6,  "pa_co2_a", "CO2", "a"),
    (7,  "pa_co3_a", "CO3", "a"), (8,  "pa_co3_b", "CO3", "b"),
    (9,  "pa_co4_a", "CO4", "a"), (10, "pa_co4_b", "CO4", "b"),
    (11, "pa_co5_a", "CO5", "a"), (12, "pa_co5_b", "CO5", "b"),
    (13, "pa_co6_a", "CO6", "a"),
]
EXTERNAL_PART_B = [(14 + i, f"pb_co{i+1}", f"CO{i+1}") for i in range(6)]

ALL_PO_IDS = [f"PO{i}" for i in range(1, 13)] + ["PSO1", "PSO2"]

DEFAULT_CO_LABELS = ["C126.1", "C126.2", "C126.3", "C126.4", "C126.5", "C126.6"]


# ──────────────────────────────────────────────────────────────────────
# Helpers
# ──────────────────────────────────────────────────────────────────────

def _num(val: Any) -> Optional[float]:
    """Convert a cell to float; None for blanks; None for AB/absent markers."""
    if val is None:
        return None
    if isinstance(val, str):
        s = val.strip().upper()
        if s in ("", "AB", "A", "ABSENT", "-"):
            return None
        try:
            return float(s)
        except ValueError:
            return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _is_absent_cell(val: Any) -> bool:
    if isinstance(val, str) and val.strip().upper() in ("AB", "A", "ABSENT"):
        return True
    n = _num(val)
    return n is not None and n == -1


def _r2(x: Optional[float]) -> Optional[float]:
    return None if x is None else round(x, 2)


def _cie_attainment(pct: float) -> int:
    return 3 if pct >= 80 else (2 if pct >= 70 else 1)


def _see_attainment(pct: float) -> int:
    return 3 if pct >= 70 else (2 if pct >= 60 else 1)


def _avg(values: list[float]) -> Optional[float]:
    vals = [v for v in values if v is not None]
    return sum(vals) / len(vals) if vals else None


# ──────────────────────────────────────────────────────────────────────
# Parsing
# ──────────────────────────────────────────────────────────────────────

def _find_sheet(wb, *candidates: str):
    lower = {s.lower().strip(): s for s in wb.sheetnames}
    for cand in candidates:
        if cand.lower() in lower:
            return wb[lower[cand.lower()]]
    # substring match
    for name in wb.sheetnames:
        for cand in candidates:
            if cand.lower() in name.lower():
                return wb[name]
    return None


def is_format_workbook(path: str) -> bool:
    """Detect the RAW FORMAT layout: 'S. No.' in A1 of Internal Evaluation
    and no computed columns (sheet ends around column U)."""
    try:
        wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
        ws = _find_sheet(wb, "Internal Evaluation")
        if ws is None:
            return False
        a1 = str(ws.cell(1, 1).value or "").strip().lower()
        return a1.startswith("s.") and "no" in a1
    except Exception:
        return False


def _find_label_row(ws, label: str, col: int = 3, start: int = 1, end: int = 300) -> Optional[int]:
    tgt = label.lower()
    end = min(end, ws.max_row)
    for r in range(start, end + 1):
        for c in (col, 1, 2):
            v = str(ws.cell(r, c).value or "").strip().lower()
            if tgt in v:
                return r
    return None


def _parse_uploaded_table(ws, title_row: int, max_cols: int = 25) -> Optional[dict]:
    """Parse a faculty-uploaded mapping table VERBATIM — its own header
    structure (honoring merged cells) and its own columns. Nothing is
    remapped or reformatted; the website/report reproduce exactly what the
    faculty put in the sheet.

    Returns {header_rows: [[{label, span, row_span, col}]], num_cols, rows}.
    """
    # find the first CO data row (e.g. C126.1) below the title
    first_co = None
    for rr in range(title_row + 1, min(title_row + 8, ws.max_row) + 1):
        if re.match(r"^C\d+\.\d+$", str(ws.cell(rr, 3).value or "").strip()):
            first_co = rr
            break
    if first_co is None or first_co == title_row + 1:
        return None
    h1, h2 = title_row + 1, first_co - 1

    # CO rows and the last data column actually used
    rows = []
    rr = first_co
    while rr <= ws.max_row:
        label = str(ws.cell(rr, 3).value or "").strip()
        if not re.match(r"^C\d+\.\d+$", label):
            break
        rows.append((rr, label))
        rr += 1

    c2 = 4
    for r in list(range(h1, h2 + 1)) + [r_ for r_, _ in rows]:
        for c in range(4, max_cols + 1):
            if ws.cell(r, c).value is not None:
                c2 = max(c2, c)

    # header grid honoring merged cells (clipped to the header block)
    merged = list(ws.merged_cells.ranges)
    covered = set()
    header_rows = []
    for r in range(h1, h2 + 1):
        cells = []
        c = 3
        while c <= c2:
            if (r, c) in covered:
                c += 1
                continue
            span, rspan = 1, 1
            for m in merged:
                if m.min_row == r and m.min_col == c:
                    span = max(1, min(m.max_col, c2) - c + 1)
                    rspan = max(1, min(m.max_row, h2) - r + 1)
                    break
            for r_ in range(r, r + rspan):
                for c_ in range(c, c + span):
                    if (r_, c_) != (r, c):
                        covered.add((r_, c_))
            val = ws.cell(r, c).value
            cells.append({"label": "" if val is None else str(val).strip(),
                          "span": span, "row_span": rspan, "col": c})
            c += span
        header_rows.append(cells)

    data_rows = [{"co_label": label,
                  "cells": [_num(ws.cell(r, c).value) for c in range(4, c2 + 1)]}
                 for r, label in rows]
    return {"header_rows": header_rows, "num_cols": c2 - 3, "rows": data_rows}


def parse_format_workbook(path: str) -> dict:
    """Parse the raw FORMAT workbook into a normalized structure."""
    wb = openpyxl.load_workbook(path, data_only=True)

    ws_int = _find_sheet(wb, "Internal Evaluation")
    ws_ext = _find_sheet(wb, "External Evaluation")
    ws_sur = _find_sheet(wb, "Course end survey", "Course End Survey")
    if ws_int is None:
        raise ValueError("'Internal Evaluation' sheet not found in workbook")
    if ws_ext is None:
        raise ValueError("'External Evaluation' sheet not found in workbook")
    if ws_sur is None:
        raise ValueError("'Course end survey' sheet not found in workbook")

    # ── Internal: max marks (row 5) + students (rows 6..) ──
    int_max = {}
    for col, qid, _, _, _ in INTERNAL_COLUMNS:
        int_max[qid] = _num(ws_int.cell(5, col).value) or 0.0

    # NOTE: absence is PER CELL, not per student. A student may be absent
    # for MID-I but present for MID-II — every AB cell is excluded from
    # that column's counts, while the student's other marks stay valid.
    int_students = []
    r = 6
    while r <= ws_int.max_row:
        roll = str(ws_int.cell(r, 2).value or "").strip()
        name = str(ws_int.cell(r, 3).value or "").strip()
        if not roll or not name:
            break
        marks = {}
        ab_cells = []
        for col, qid, _, _, _ in INTERNAL_COLUMNS:
            raw = ws_int.cell(r, col).value
            if _is_absent_cell(raw):
                ab_cells.append(qid)
                marks[qid] = None
            else:
                marks[qid] = _num(raw)
        int_students.append({
            "sno": len(int_students) + 1,
            "roll_no": roll,
            "name": name,
            "is_absent": len(ab_cells) == len(INTERNAL_COLUMNS),
            "ab_cells": ab_cells,
            "marks": marks,
        })
        r += 1

    # ── Internal: CO labels + CO-Question mapping table (VERBATIM copy) ──
    co_labels = list(DEFAULT_CO_LABELS)
    map_row = _find_label_row(ws_int, "map the cos with", start=r)
    co_q_table = None
    if map_row:
        co_q_table = _parse_uploaded_table(ws_int, map_row)
        if co_q_table and co_q_table["rows"]:
            co_labels = [x["co_label"] for x in co_q_table["rows"]][:6] or co_labels

    # ── Internal: CO-PO/PSO mapping table ──
    co_po = {}
    po_row = _find_label_row(ws_int, "mapping of cos with pos", start=r)
    if po_row is None:
        po_row = _find_label_row(ws_int, "po1", start=r)
    if po_row is not None:
        # header row containing PO1..
        hdr = None
        for rr in range(po_row, min(po_row + 4, ws_int.max_row) + 1):
            if str(ws_int.cell(rr, 4).value or "").strip().upper() == "PO1":
                hdr = rr
                break
        if hdr:
            po_cols = {}
            for c in range(4, 4 + len(ALL_PO_IDS)):
                pid = str(ws_int.cell(hdr, c).value or "").strip().upper()
                if pid:
                    po_cols[pid] = c
            rr = hdr + 1
            while rr <= ws_int.max_row:
                label = str(ws_int.cell(rr, 3).value or "").strip()
                if not re.match(r"^C\d+\.\d+$", label):
                    break
                co_po[label] = {
                    pid: _num(ws_int.cell(rr, po_cols[pid]).value)
                    for pid in ALL_PO_IDS if pid in po_cols
                }
                rr += 1

    # ── External: students (row 4 = max marks, rows 5..) ──
    # AB handled per cell; a student counts as fully absent only when
    # EVERY cell of the row is AB.
    ext_students = []
    r = 5
    while r <= ws_ext.max_row:
        roll = str(ws_ext.cell(r, 2).value or "").strip()
        name = str(ws_ext.cell(r, 3).value or "").strip()
        if not roll or not name:
            break
        part_a = {}
        ab_cells = []
        for col, qid, _, _ in EXTERNAL_PART_A:
            raw = ws_ext.cell(r, col).value
            if _is_absent_cell(raw):
                ab_cells.append(qid)
                part_a[qid] = None
            else:
                part_a[qid] = _num(raw)
        part_b = {}
        for col, qid, _ in EXTERNAL_PART_B:
            raw = ws_ext.cell(r, col).value
            if _is_absent_cell(raw):
                ab_cells.append(qid)
                part_b[qid] = None
            else:
                part_b[qid] = _num(raw)
        ext_students.append({
            "sno": len(ext_students) + 1,
            "roll_no": roll,
            "name": name,
            "is_absent": len(ab_cells) == len(EXTERNAL_PART_A) + len(EXTERNAL_PART_B),
            "ab_cells": ab_cells,
            "part_a": part_a,
            "part_b": part_b,
        })
        r += 1

    # ── External: CO-Question mapping table (displayed as uploaded) ──
    ext_map_display = []
    map_row = _find_label_row(ws_ext, "map the cos with", start=r)
    if map_row:
        rr = map_row + 1
        while rr <= ws_ext.max_row and len(ext_map_display) < 12:
            label = str(ws_ext.cell(rr, 3).value or "").strip()
            if re.match(r"^C\d+\.\d+$", label):
                cells = [_num(ws_ext.cell(rr, c).value) for c in range(4, 20)]
                ext_map_display.append({"co_label": label, "cells": cells})
            elif ext_map_display:
                break
            rr += 1

    # ── Survey ──
    survey_rows = []
    for rr in range(2, ws_sur.max_row + 1):
        label = str(ws_sur.cell(rr, 1).value or "").strip()
        if not re.match(r"^C\d+\.\d+$", label):
            continue
        desc = str(ws_sur.cell(rr, 2).value or "").strip()
        counts = [(_num(ws_sur.cell(rr, c).value) or 0.0) for c in range(4, 9)]  # levels 5..1
        survey_rows.append({"co_label": label, "description": desc, "counts": counts})

    return {
        "co_labels": co_labels,
        "internal": {
            "max_marks": int_max,
            "students": int_students,
            "co_question_display": co_q_table,
            "co_po_mapping": co_po,
        },
        "external": {
            "students": ext_students,
            "mapping_display": ext_map_display,
        },
        "survey": {"rows": survey_rows},
    }


# ──────────────────────────────────────────────────────────────────────
# Internal Evaluation computation
# ──────────────────────────────────────────────────────────────────────

def compute_internal(raw: dict, benchmark_pct: float = 0.5, target_pct: float = 0.7) -> dict:
    data = raw["internal"]
    max_marks = data["max_marks"]
    students = data["students"]
    co_labels = raw["co_labels"]

    subj1 = [q for _, q, s, _, _ in INTERNAL_COLUMNS if s == "mid1_subj"]
    obj1 = [q for _, q, s, _, _ in INTERNAL_COLUMNS if s == "mid1_obj"]
    subj2 = [q for _, q, s, _, _ in INTERNAL_COLUMNS if s == "mid2_subj"]
    obj2 = [q for _, q, s, _, _ in INTERNAL_COLUMNS if s == "mid2_obj"]
    asg = [q for _, q, s, _, _ in INTERNAL_COLUMNS if s == "assignment"]

    # Per-student computed rows. AB cells count as 0 in the totals; a
    # student absent for one exam still gets full credit for the other
    # (e.g. absent MID-I, present MID-II -> %Cal = ROUNDUP(0.8 × MID-II)).
    rows = []
    for stu in students:
        m = stu["marks"]
        get = lambda q: m.get(q) or 0.0
        ts1 = sum(get(q) for q in subj1)
        to1 = sum(get(q) for q in obj1)
        mid1 = ts1 + to1
        ts2 = sum(get(q) for q in subj2)
        to2 = sum(get(q) for q in obj2)
        mid2 = ts2 + to2
        tasg = sum(get(q) for q in asg)
        best, worst = max(mid1, mid2), min(mid1, mid2)
        pct_cal = math.ceil(0.8 * best + 0.2 * worst)
        total = pct_cal + tasg
        rows.append({
            **{k: stu[k] for k in ("sno", "roll_no", "name", "is_absent", "ab_cells")},
            "marks": m,
            "total_subj_1": _r2(ts1), "total_obj_1": _r2(to1), "total_mid1": _r2(mid1),
            "total_subj_2": _r2(ts2), "total_obj_2": _r2(to2), "total_mid2": _r2(mid2),
            "total_assignment": _r2(tasg),
            "pct_80_mid1": _r2(0.8 * mid1), "pct_20_mid1": _r2(0.2 * mid1),
            "pct_80_mid2": _r2(0.8 * mid2), "pct_20_mid2": _r2(0.2 * mid2),
            "pct_cal": pct_cal,
            "total_marks": _r2(total),
        })

    # Assessment table per question column
    # "pct" is rounded for display; "pct_raw" keeps full precision so the
    # Table-5 averages match Excel's AVERAGE() exactly.
    assessment = {}
    for _, qid, sec, co, label in INTERNAL_COLUMNS:
        maxm = max_marks.get(qid, 0.0)
        benchmark = maxm * benchmark_pct
        col_marks = [(s["marks"].get(qid)) for s in students]
        attempted = sum(1 for v in col_marks if v is not None and v > 0)
        scored = sum(1 for v in col_marks if v is not None and v > benchmark)
        pct = (scored / attempted * 100) if attempted else 0.0
        assessment[qid] = {
            "section": sec, "co": co, "label": label,
            "max": maxm, "benchmark": _r2(benchmark),
            "attempted": attempted, "scored": scored,
            "pct": _r2(pct), "pct_raw": pct, "attainment": _cie_attainment(pct),
        }

    # CO-Question mapping average (average of the entered 1s -> 1)
    co_q_table = data["co_question_display"]
    co_q_avgs = []
    for row in (co_q_table["rows"] if co_q_table else []):
        marks = [c for c in row["cells"] if c is not None]
        co_q_avgs.append(_r2(_avg(marks)) if marks else None)

    # Table 5 — auto-filled from assessment pcts via canonical CO->question map
    label_of_co = {f"CO{i+1}": (co_labels[i] if i < len(co_labels) else f"CO{i+1}")
                   for i in range(6)}
    table5 = []
    co_avg_raw = {}
    for i in range(6):
        co = f"CO{i+1}"
        qids = CO_QUESTIONS[co]
        # cell position = canonical question column; cell VALUE may come from
        # the workbook's shifted reference (see TABLE5_VALUE_SOURCE)
        val_of = {q: assessment[TABLE5_VALUE_SOURCE.get((co, q), q)]["pct_raw"]
                  for q in qids}
        cells = {q: _r2(val_of[q]) for q in qids}
        sub = _avg([val_of[q] for q in qids if SECTION_OF[q] in ("mid1_subj", "mid2_subj")])
        obj = _avg([val_of[q] for q in qids if SECTION_OF[q] in ("mid1_obj", "mid2_obj")])
        a = _avg([val_of[q] for q in qids if SECTION_OF[q] == "assignment"])
        co_avg = _avg([v for v in (sub, obj, a) if v is not None]) or 0.0
        co_avg_raw[co] = co_avg
        table5.append({
            "co_id": co, "co_label": label_of_co[co],
            "cells": cells,
            "sub_avg": _r2(sub), "obj_avg": _r2(obj), "asg_avg": _r2(a),
            "co_avg": _r2(co_avg),
            "co_level": _cie_attainment(co_avg),
            "attainment": "YES" if co_avg >= 60 else "NO",
        })

    # CO-PO / PSO mapping — ALWAYS all 12 POs + PSO1 + PSO2
    co_po_in = data["co_po_mapping"]
    co_po_rows = []
    for i, lbl in enumerate(co_labels[:6]):
        vals = co_po_in.get(lbl, {})
        row_vals = {pid: vals.get(pid) for pid in ALL_PO_IDS}
        nz = [v for v in row_vals.values() if v is not None]
        co_po_rows.append({
            "co_label": lbl,
            "values": row_vals,
            "co_average": _r2(_avg(nz)) if nz else None,
        })
    avg_row, weight_row = {}, {}
    for pid in ALL_PO_IDS:
        col = [r["values"][pid] for r in co_po_rows if r["values"][pid] is not None]
        avg_val = _avg(col) or 0.0
        avg_row[pid] = _r2(avg_val)
        weight_row[pid] = _r2(avg_val / 3)
    course_avg = _avg([r["co_average"] for r in co_po_rows if r["co_average"] is not None]) or 0.0
    course_target = course_avg * target_pct

    return {
        "max_marks": max_marks,
        "students": rows,
        "assessment": assessment,
        "co_question_display": co_q_table,
        "co_question_averages": co_q_avgs,
        "table5": table5,
        "co_po": {
            "po_ids": ALL_PO_IDS,
            "rows": co_po_rows,
            "avg_row": avg_row,
            "weightage_row": weight_row,
            "course_avg": _r2(course_avg),
            "target_pct": round(target_pct * 100, 2),
            "course_target": _r2(course_target),
        },
        # CIE % per CO (feeds Total Attainment) — full precision
        "co_avg_list": {t["co_label"]: co_avg_raw[t["co_id"]] for t in table5},
    }


# ──────────────────────────────────────────────────────────────────────
# External Evaluation computation
# ──────────────────────────────────────────────────────────────────────

def _valid_override(ov) -> bool:
    return (isinstance(ov, (list, tuple)) and len(ov) == 2
            and all(isinstance(i, int) and 0 <= i <= 5 for i in ov)
            and ov[0] != ov[1])


def compute_external(raw: dict, benchmark_pct: float = 0.5,
                     drop_overrides: Optional[dict] = None) -> dict:
    """drop_overrides: {roll_no: [i, j]} — faculty's manual choice of which
    two PART-B CO values (0-based indices) to drop for that student. Used
    to resolve ties exactly the way the faculty wants; students without an
    override follow the automatic rule."""
    data = raw["external"]
    students = data["students"]
    co_labels = raw["co_labels"]
    drop_overrides = drop_overrides or {}

    pa_max = 2.0
    pb_max = 10.0
    # Final CO max = sum of its PART A columns + 10
    pa_cols_of_co = {}
    for col, qid, co, sub in EXTERNAL_PART_A:
        pa_cols_of_co.setdefault(co, []).append(qid)
    final_max = {co: pa_max * len(cols) + pb_max for co, cols in pa_cols_of_co.items()}

    # Per-student: drop lowest 2 of PART B, compute Final COs.
    # Absent students: nothing is dropped and all Final COs stay blank.
    # Tie rule (verified against the faculty workbook): when values tie,
    # the RIGHTMOST (later CO) is dropped first.
    rows = []
    applied_overrides = {}
    for stu in students:
        pb = stu["part_b"]
        override = drop_overrides.get(stu["roll_no"])
        if _valid_override(override):
            dropped = sorted(int(i) for i in override)
            overridden = True
            applied_overrides[stu["roll_no"]] = dropped
        else:
            vals = [(pb.get(f"pb_co{i+1}") if pb.get(f"pb_co{i+1}") is not None else 0.0, i)
                    for i in range(6)]
            order = sorted(vals, key=lambda t: (t[0], -t[1]))
            dropped = sorted(i for _, i in order[:2])
            overridden = False
        # Absent students: 2 PART-B cells are still marked orange (like the
        # faculty workbook), but every Final CO stays "AB" (no numeric value,
        # never counted as attempted).
        if stu["is_absent"]:
            finals = {f"CO{i+1}": None for i in range(6)}
        else:
            finals = {}
            for i in range(6):
                co = f"CO{i+1}"
                if i in dropped:
                    finals[co] = None
                else:
                    pa_sum = sum((stu["part_a"].get(q) or 0.0) for q in pa_cols_of_co[co])
                    finals[co] = _r2(pa_sum + (pb.get(f"pb_co{i+1}") or 0.0))
        rows.append({
            **{k: stu[k] for k in ("sno", "roll_no", "name", "is_absent", "ab_cells")},
            "part_a": stu["part_a"],
            "part_b": pb,
            "dropped": dropped,          # CO indices (0-based) rendered orange
            "drop_overridden": overridden,
            "final_cos": finals,
        })

    # Assessment rows per column: PART A (10) + PART B (6) + Final (6)
    def _assess(values: list, maxm: float, see: bool):
        benchmark = maxm * benchmark_pct
        attempted = sum(1 for v in values if v is not None and v > 0)
        scored = sum(1 for v in values if v is not None and v > benchmark)
        pct = (scored / attempted * 100) if attempted else 0.0
        return {
            "max": maxm, "benchmark": _r2(benchmark),
            "attempted": attempted, "scored": scored,
            "pct": _r2(pct), "pct_raw": pct,
            "attainment": _see_attainment(pct) if see else _cie_attainment(pct),
        }

    assessment = {}
    for col, qid, co, sub in EXTERNAL_PART_A:
        assessment[qid] = {"co": co, "label": sub,
                           **_assess([s["part_a"].get(qid) for s in rows], pa_max, see=False)}
    for col, qid, co in EXTERNAL_PART_B:
        assessment[qid] = {"co": co, "label": "a",
                           **_assess([s["part_b"].get(qid) for s in rows], pb_max, see=False)}
    for i in range(6):
        co = f"CO{i+1}"
        qid = f"final_co{i+1}"
        assessment[qid] = {"co": co, "label": co,
                           **_assess([s["final_cos"].get(co) for s in rows],
                                     final_max[co], see=True)}

    # Final CO-question table: mapped cells = assessment pct; CO Avg = Final CO pct
    label_of_co = {f"CO{i+1}": (co_labels[i] if i < len(co_labels) else f"CO{i+1}")
                   for i in range(6)}
    ext_co_questions = {
        "CO1": ["pa_co1_a", "pa_co1_b", "pb_co1"],
        "CO2": ["pa_co2_a", "pb_co2"],
        "CO3": ["pa_co3_a", "pa_co3_b", "pb_co3"],
        "CO4": ["pa_co4_a", "pa_co4_b", "pb_co4"],
        "CO5": ["pa_co5_a", "pa_co5_b", "pb_co5"],
        "CO6": ["pa_co6_a", "pb_co6"],
    }
    final_table = []
    for i in range(6):
        co = f"CO{i+1}"
        cells = {q: assessment[q]["pct"] for q in ext_co_questions[co]}
        co_avg = assessment[f"final_co{i+1}"]["pct_raw"] or 0.0
        final_table.append({
            "co_id": co, "co_label": label_of_co[co],
            "cells": cells,
            "co_avg": _r2(co_avg),
            "co_level": _see_attainment(co_avg),
            "attainment": "YES" if co_avg >= 60 else "NO",
        })

    # Uploaded mapping table displayed as-is (+ average of entered 1s)
    map_display = data["mapping_display"]
    map_avgs = []
    for row_ in map_display:
        marks = [c for c in row_["cells"] if c is not None]
        map_avgs.append(_r2(_avg(marks)) if marks else None)

    return {
        "part_a_max": pa_max, "part_b_max": pb_max, "final_max": final_max,
        "students": rows,
        "assessment": assessment,
        "mapping_display": map_display,
        "mapping_averages": map_avgs,
        "drop_overrides": applied_overrides,
        "final_table": final_table,
        # SEE % per CO (feeds Total Attainment) — full precision
        "co_avg_list": {t["co_label"]: (assessment[f"final_{t['co_id'].lower()}"]["pct_raw"] or 0.0)
                        for t in final_table},
    }


# ──────────────────────────────────────────────────────────────────────
# Course End Survey computation
# ──────────────────────────────────────────────────────────────────────

def compute_survey(raw: dict) -> dict:
    rows = []
    for r in raw["survey"]["rows"]:
        n5, n4, n3, n2, n1 = r["counts"]
        total = n5 + n4 + n3 + n2 + n1
        if total > 0:
            level = round(((n5 * 5 + n4 * 4 + n3 * 3 + n2 * 2 + n1 * 1) / total) * (3 / 5), 2)
            pct = _r2(level * (100 / 3))
        else:
            level, pct = None, None
        rows.append({
            "co_label": r["co_label"],
            "description": r["description"],
            "num_students": int(total),
            "levels": {"5": n5, "4": n4, "3": n3, "2": n2, "1": n1},
            "level": level,
            "pct": pct,
        })
    return {"rows": rows}


# ──────────────────────────────────────────────────────────────────────
# Total Attainment computation
# ──────────────────────────────────────────────────────────────────────

def _cie_level(pct: float) -> int:
    return 3 if pct >= 80 else (2 if pct >= 70 else (1 if pct >= 60 else 0))


def _see_level(pct: float) -> int:
    return 3 if pct >= 70 else (2 if pct >= 60 else (1 if pct >= 50 else 0))


def compute_total_attainment(internal: dict, external: dict, survey: dict,
                             co_labels: list[str], target_pct: float = 0.7) -> dict:
    cie = internal["co_avg_list"]
    see = external["co_avg_list"]
    sur = {r["co_label"]: r for r in survey["rows"]}

    labels = co_labels[:6]
    direct_pct, indirect_pct, total_pct, course_pct_analysis = [], [], [], []
    direct_lvl, indirect_lvl, total_lvl, course_lvl_analysis = [], [], [], []

    co_po = internal["co_po"]
    co_avg_of = {r["co_label"]: (r["co_average"] or 0.0) for r in co_po["rows"]}

    for lbl in labels:
        c = cie.get(lbl, 0.0) or 0.0
        s = see.get(lbl, 0.0) or 0.0
        d = 0.4 * c + 0.6 * s
        ind = (sur.get(lbl, {}).get("pct") or 0.0)
        t = 0.8 * d + 0.2 * ind
        direct_pct.append({"co_id": lbl, "cie": _r2(c), "see": _r2(s), "total": _r2(d)})
        indirect_pct.append({"co_id": lbl, "survey_pct": _r2(ind)})
        total_pct.append({"co_id": lbl, "direct": _r2(d), "indirect": _r2(ind), "total": _r2(t)})
        course_pct_analysis.append({
            "co_id": lbl, "co_average": 100.0,
            "co_target": round(100.0 * target_pct, 2),
            "attained": _r2(t),
            "target_achieved": "YES" if t - 100.0 * target_pct > 0 else "NO",
        })

        cl, sl = _cie_level(c), _see_level(s)
        dl = 0.4 * cl + 0.6 * sl
        il = (sur.get(lbl, {}).get("level") or 0.0)
        tl = 0.8 * dl + 0.2 * il
        direct_lvl.append({"co_id": lbl, "cie": cl, "see": sl, "total": _r2(dl)})
        indirect_lvl.append({"co_id": lbl, "survey_grade": _r2(il)})
        total_lvl.append({"co_id": lbl, "direct": _r2(dl), "indirect": _r2(il), "total": _r2(tl)})
        co_avg_mapped = co_avg_of.get(lbl, 0.0)
        tgt = co_avg_mapped * target_pct
        course_lvl_analysis.append({
            "co_id": lbl, "co_avg": _r2(co_avg_mapped), "co_target": _r2(tgt),
            "attained": _r2(tl),
            "target_achieved": "YES" if tl - tgt > 0 else "NO",
        })

    def _avg_of(rows, key):
        vals = [r[key] for r in rows if isinstance(r.get(key), (int, float))]
        return _r2(sum(vals) / len(vals)) if vals else 0.0

    avg_total_level = _avg_of(total_lvl, "total") or 0.0

    # PO tables — ALL POs/PSOs, even zero
    po_avg = co_po["avg_row"]
    po_rows = []
    for pid in ALL_PO_IDS:
        avg_v = po_avg.get(pid) or 0.0
        att = avg_v * avg_total_level / 3
        tgt = avg_v * target_pct
        po_rows.append({
            "po_id": pid,
            "po_avg": _r2(avg_v),
            "po_attainment": _r2(att),
            "po_target": _r2(tgt),
            "target_achieved": ("YES" if tgt <= att else "NO") if avg_v > 0 else "",
        })

    return {
        "direct_pct": direct_pct,
        "direct_pct_avg": {"cie": _avg_of(direct_pct, "cie"), "see": _avg_of(direct_pct, "see"),
                           "total": _avg_of(direct_pct, "total")},
        "indirect_pct": indirect_pct,
        "indirect_pct_avg": _avg_of(indirect_pct, "survey_pct"),
        "total_pct": total_pct,
        "total_pct_avg": {"direct": _avg_of(total_pct, "direct"),
                          "indirect": _avg_of(total_pct, "indirect"),
                          "total": _avg_of(total_pct, "total")},
        "course_att_pct_analysis": course_pct_analysis,
        "direct_levels": direct_lvl,
        "direct_levels_avg": {"cie": _avg_of(direct_lvl, "cie"), "see": _avg_of(direct_lvl, "see"),
                              "total": _avg_of(direct_lvl, "total")},
        "indirect_levels": indirect_lvl,
        "indirect_levels_avg": _avg_of(indirect_lvl, "survey_grade"),
        "total_levels": total_lvl,
        "total_levels_avg": {"direct": _avg_of(total_lvl, "direct"),
                             "indirect": _avg_of(total_lvl, "indirect"),
                             "total": avg_total_level},
        "course_att_levels_analysis": course_lvl_analysis,
        "po_rows": po_rows,
        "avg_attained_level": avg_total_level,
        "target_pct": round(target_pct * 100, 2),
    }


# ──────────────────────────────────────────────────────────────────────
# Full pipeline
# ──────────────────────────────────────────────────────────────────────

def run_format_pipeline(path: str, benchmark_pct: float = 0.5,
                        target_pct: float = 0.7,
                        drop_overrides: Optional[dict] = None) -> dict:
    """Parse a FORMAT workbook and compute all four result tabs."""
    raw = parse_format_workbook(path)
    internal = compute_internal(raw, benchmark_pct, target_pct)
    external = compute_external(raw, benchmark_pct, drop_overrides)
    survey = compute_survey(raw)
    total = compute_total_attainment(internal, external, survey,
                                     raw["co_labels"], target_pct)
    return {
        "co_labels": raw["co_labels"],
        "num_students": len(internal["students"]),
        "benchmark_pct": round(benchmark_pct * 100, 2),
        "target_pct": round(target_pct * 100, 2),
        "internal": internal,
        "external": external,
        "survey": survey,
        "total": total,
    }
