"""
Wizard Engine — Phase 4

Step-by-step calculation functions for the Internal Evaluation wizard.
Each function handles one stage of the guided computation pipeline.

Column Layout (Internal Evaluation):
  A(1)=S.No  B(2)=Roll  C(3)=Name
  D-G(4-7)  = MID-I Subjective CO-1(a,b), CO-2, CO-3
  H(8)      = Total Subjective I  [AUTO]
  I-K(9-11) = MID-I Objective CO-1, CO-2, CO-3
  L(12)     = Total Objective I   [AUTO]
  M(13)     = TOTAL I MID         [AUTO = H + L]
  N-Q(14-17)= MID-II Subjective CO-4(a,b), CO-5, CO-6
  R(18)     = Total Subjective II [AUTO]
  S-U(19-21)= MID-II Objective CO-4, CO-5, CO-6
  V(22)     = Total Objective II  [AUTO]
  W(23)     = TOTAL II MID        [AUTO = R + V]
  X-AA(24-27)= Assignment CO-1, CO-2, CO-4, CO-5  (configurable)
  AB(28)    = TOTAL Assignment    [AUTO]
  AC-AF(29-32) = 80% MID-I, 20% MID-I, 80% MID-II, 20% MID-II [AUTO]
  AG(33)    = Total Assignment Marks (copy of AB) [AUTO]
  AH(34)    = % Cal. Total Marks  [AUTO: ROUNDUP(0.8*best + 0.2*worst)]
  AI(35)    = Total Marks         [AUTO: AH + AG]

Verified Formulas:
  Total Subjective   = sum of subjective CO marks
  Total Objective    = sum of objective CO marks
  TOTAL MID          = Total Subjective + Total Objective
  % Cal.             = ROUNDUP(0.8 × max(MID1,MID2) + 0.2 × min(MID1,MID2))
  Total Marks        = % Cal. + Total Assignment
  Benchmark          = max_marks × benchmark_pct (default 50%)
  Assessment %       = (students_scored_benchmark / students_attempted) × 100
  Attainment Level   = CIE: ≥80→3, ≥70→2, else→1
"""

from __future__ import annotations

import math
from typing import Any, Optional


# ──────────────────────────────────────────────────────────────────────
# Step 1–4: Compute totals for subjective/objective/MID sections
# ──────────────────────────────────────────────────────────────────────

def compute_section_total(co_marks: dict[str, float]) -> float:
    """Sum all CO marks for a section (subjective, objective, or assignment)."""
    return sum(v for v in co_marks.values() if v is not None)


def compute_mid_total(subj_total: float, obj_total: float) -> float:
    """TOTAL MID = Total Subjective + Total Objective."""
    return subj_total + obj_total


# ──────────────────────────────────────────────────────────────────────
# Step 5: Assignment total
# ──────────────────────────────────────────────────────────────────────

def compute_assignment_total(assignment_marks: dict[str, float]) -> float:
    """Sum of all assignment CO marks."""
    return sum(v for v in assignment_marks.values() if v is not None)


# ──────────────────────────────────────────────────────────────────────
# Step 6: 80/20 formula + % Cal + Total Marks
# ──────────────────────────────────────────────────────────────────────

def compute_80_20(mid1_total: float, mid2_total: float) -> dict[str, float]:
    """
    Apply the 80/20 best-worst formula.
    
    Formula: ROUNDUP(0.8 × max(MID1,MID2) + 0.2 × min(MID1,MID2))
    
    Returns dict with:
      pct_80_mid1, pct_20_mid1: 80% and 20% of MID-I
      pct_80_mid2, pct_20_mid2: 80% and 20% of MID-II
      pct_cal: the final ROUNDUP value
    """
    best = max(mid1_total, mid2_total)
    worst = min(mid1_total, mid2_total)
    
    raw = 0.8 * best + 0.2 * worst
    pct_cal = math.ceil(raw)  # ROUNDUP to nearest integer
    
    # Track which mid gets 80% and which gets 20%
    if mid1_total >= mid2_total:
        return {
            "pct_80_mid1": round(0.8 * mid1_total, 2),
            "pct_20_mid1": round(0.2 * mid1_total, 2),
            "pct_80_mid2": round(0.8 * mid2_total, 2),
            "pct_20_mid2": round(0.2 * mid2_total, 2),
            "pct_cal": pct_cal,
            "best_mid": "MID1",
        }
    else:
        return {
            "pct_80_mid1": round(0.8 * mid1_total, 2),
            "pct_20_mid1": round(0.2 * mid1_total, 2),
            "pct_80_mid2": round(0.8 * mid2_total, 2),
            "pct_20_mid2": round(0.2 * mid2_total, 2),
            "pct_cal": pct_cal,
            "best_mid": "MID2",
        }


def compute_total_marks(pct_cal: float, assignment_total: float) -> float:
    """Total Marks = % Cal. Total Marks + Total Assignment Marks."""
    return pct_cal + assignment_total


# ──────────────────────────────────────────────────────────────────────
# Step 7: Assessment table (rows 112-117)
# ──────────────────────────────────────────────────────────────────────

def compute_assessment_rows(
    student_marks_per_question: dict[str, list[float]],
    max_marks_per_question: dict[str, float],
    benchmark_pct: float = 0.5,
) -> dict[str, dict[str, Any]]:
    """
    Compute the assessment table for each question column.
    
    For each question/CO column:
      - No. of students attempted (non-zero/non-absent marks)
      - Benchmark marks = max_marks × benchmark_pct
      - No. of students scored >= benchmark
      - Assessment % = (scored / attempted) × 100
      - Attainment: 2 if assessment% >= some threshold, else check
    
    Args:
        student_marks_per_question: {question_label: [marks for each student]}
        max_marks_per_question: {question_label: max_marks}
        benchmark_pct: Benchmark percentage (default 0.5 = 50%)
    
    Returns: {question_label: {attempted, benchmark, scored, assessment_pct, attainment}}
    """
    result = {}
    for q_label, marks_list in student_marks_per_question.items():
        max_m = max_marks_per_question.get(q_label, 0)
        benchmark = max_m * benchmark_pct
        
        attempted = sum(1 for m in marks_list if m > 0)
        scored = sum(1 for m in marks_list if m >= benchmark)
        
        assessment_pct = (scored / attempted * 100) if attempted > 0 else 0.0
        
        # CIE Attainment: ≥80→3, ≥70→2, else→1
        if assessment_pct >= 80:
            attainment = 3
        elif assessment_pct >= 70:
            attainment = 2
        else:
            attainment = 1
        
        result[q_label] = {
            "students_attempted": attempted,
            "benchmark": round(benchmark, 2),
            "students_scored": scored,
            "assessment_pct": round(assessment_pct, 2),
            "attainment": attainment,
        }
    
    return result


# ──────────────────────────────────────────────────────────────────────
# Step 8: CO-Question mapping average
# ──────────────────────────────────────────────────────────────────────

def compute_co_question_average(
    co_question_mapping: dict[str, dict[str, int]],
    assessment_data: dict[str, dict[str, Any]],
) -> dict[str, float]:
    """
    Compute the Average column for the CO-Question mapping table.
    
    For each CO, the average is the mean of all assessment % values
    where the CO has a "1" in the mapping.
    
    Args:
        co_question_mapping: {co_id: {question_label: 1_or_0}}
        assessment_data: {question_label: {assessment_pct: float, ...}}
    
    Returns: {co_id: average_assessment_pct}
    """
    averages = {}
    for co_id, question_map in co_question_mapping.items():
        mapped_pcts = []
        for q_label, is_mapped in question_map.items():
            if is_mapped == 1 and q_label in assessment_data:
                mapped_pcts.append(assessment_data[q_label]["assessment_pct"])
        
        if mapped_pcts:
            averages[co_id] = round(sum(mapped_pcts) / len(mapped_pcts), 2)
        else:
            averages[co_id] = 0.0
    
    return averages


# ──────────────────────────────────────────────────────────────────────
# Step 9: Table 5 — compute Sub Avg, Obj Avg, Asg Avg, CO Avg, CO Level
# ──────────────────────────────────────────────────────────────────────

def compute_table5_from_assessment(
    co_question_mapping: dict[str, dict[str, int]],
    assessment_data: dict[str, dict[str, Any]],
    question_types: dict[str, str],  # {question_label: "subjective"|"objective"|"assignment"}
) -> list[dict[str, Any]]:
    """
    Compute Table 5 rows from assessment data + CO-question mapping.
    
    For each CO:
      - Sub Avg = mean of assessment % for subjective questions mapped to this CO
      - Obj Avg = mean of assessment % for objective questions mapped to this CO
      - Asg Avg = mean of assessment % for assignment questions mapped to this CO
      - CO Avg = mean of all mapped question assessment %
      - CO Level: ≥80→3, ≥70→2, else→1
      - Attainment: YES/NO (always YES for internal per workbook convention)
    
    Returns: list of dicts for each CO
    """
    results = []
    
    for co_id, question_map in co_question_mapping.items():
        sub_pcts = []
        obj_pcts = []
        asg_pcts = []
        all_pcts = []
        
        for q_label, is_mapped in question_map.items():
            if is_mapped != 1:
                continue
            if q_label not in assessment_data:
                continue
            
            pct = assessment_data[q_label]["assessment_pct"]
            q_type = question_types.get(q_label, "unknown")
            
            all_pcts.append(pct)
            if q_type == "subjective":
                sub_pcts.append(pct)
            elif q_type == "objective":
                obj_pcts.append(pct)
            elif q_type == "assignment":
                asg_pcts.append(pct)
        
        sub_avg = round(sum(sub_pcts) / len(sub_pcts), 2) if sub_pcts else None
        obj_avg = round(sum(obj_pcts) / len(obj_pcts), 2) if obj_pcts else None
        asg_avg = round(sum(asg_pcts) / len(asg_pcts), 2) if asg_pcts else None
        co_avg = round(sum(all_pcts) / len(all_pcts), 2) if all_pcts else 0.0
        
        # CIE Level: ≥80→3, ≥70→2, else→1
        if co_avg >= 80:
            co_level = 3
        elif co_avg >= 70:
            co_level = 2
        else:
            co_level = 1
        
        results.append({
            "co_id": co_id,
            "sub_avg": sub_avg,
            "obj_avg": obj_avg,
            "asg_avg": asg_avg,
            "co_avg": co_avg,
            "co_level": co_level,
            "attainment": "YES",  # Internal: all COs attain per convention
        })
    
    return results


# ──────────────────────────────────────────────────────────────────────
# Full wizard pipeline: process all students through all steps
# ──────────────────────────────────────────────────────────────────────

def process_all_students(
    students_raw: list[dict[str, Any]],
    assignment_cos: list[str] | None = None,
) -> list[dict[str, Any]]:
    """
    Process all students through Steps 1-6 of the wizard.
    
    Input: list of student dicts with raw per-CO marks.
    Output: list of student dicts with all computed columns added.
    
    Each student dict has:
      sno, roll_no, name,
      mid1_subjective: {CO1: marks, CO2: marks, CO3: marks}
      mid1_objective: {CO1: marks, CO2: marks, CO3: marks}
      mid2_subjective: {CO4: marks, CO5: marks, CO6: marks}
      mid2_objective: {CO4: marks, CO5: marks, CO6: marks}
      assignment: {CO1: marks, CO2: marks, CO4: marks, CO5: marks}
    """
    if assignment_cos is None:
        assignment_cos = ["CO1", "CO2", "CO4", "CO5"]
    
    processed = []
    for stu in students_raw:
        s = dict(stu)  # copy
        
        # Step 1: Total Subjective I
        s["total_subj_1"] = compute_section_total(s.get("mid1_subjective", {}))
        
        # Step 2: Total Objective I + TOTAL I MID
        s["total_obj_1"] = compute_section_total(s.get("mid1_objective", {}))
        s["total_mid1"] = compute_mid_total(s["total_subj_1"], s["total_obj_1"])
        
        # Step 3: Total Subjective II
        s["total_subj_2"] = compute_section_total(s.get("mid2_subjective", {}))
        
        # Step 4: Total Objective II + TOTAL II MID
        s["total_obj_2"] = compute_section_total(s.get("mid2_objective", {}))
        s["total_mid2"] = compute_mid_total(s["total_subj_2"], s["total_obj_2"])
        
        # Step 5: Total Assignment
        s["total_assignment"] = compute_assignment_total(s.get("assignment", {}))
        
        # Step 6: 80/20 formula
        result_80_20 = compute_80_20(s["total_mid1"], s["total_mid2"])
        s["pct_80_mid1"] = result_80_20["pct_80_mid1"]
        s["pct_20_mid1"] = result_80_20["pct_20_mid1"]
        s["pct_80_mid2"] = result_80_20["pct_80_mid2"]
        s["pct_20_mid2"] = result_80_20["pct_20_mid2"]
        s["pct_cal"] = result_80_20["pct_cal"]
        s["best_mid"] = result_80_20["best_mid"]
        
        # Total Marks
        s["total_marks"] = compute_total_marks(s["pct_cal"], s["total_assignment"])
        
        processed.append(s)
    
    return processed


def build_question_marks_matrix(
    students: list[dict[str, Any]],
    question_columns: list[dict[str, Any]],
) -> dict[str, list[float]]:
    """
    Build a matrix of marks per question across all students.
    
    question_columns: list of {label, section, co_id, key_in_section}
      e.g. {"label": "1a", "section": "mid1_subjective", "co_id": "CO1", "key_in_section": "CO1"}
    
    Returns: {question_label: [mark_for_student_0, mark_for_student_1, ...]}
    """
    result = {}
    for qcol in question_columns:
        label = qcol["label"]
        section = qcol["section"]
        key = qcol["key_in_section"]
        
        marks = []
        for s in students:
            section_data = s.get(section, {})
            marks.append(section_data.get(key, 0.0))
        
        result[label] = marks
    
    return result
