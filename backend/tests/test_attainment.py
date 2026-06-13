"""
Verification script — validates the attainment engine against verified workbook data.

Expected results (from the user's verified spreadsheet):
  CO Total Levels: [2.918, 1.506, 1.982, 2.934, 2.454, 2.310]
  Avg CO Level:    2.350667

  PO1: Avg=3.0,     Wt=1.0,     Att=2.35067, Tgt=2.1,     Met=YES
  PO2: Avg=2.83333, Wt=0.94444, Att=2.22007, Tgt=1.98333, Met=YES
  PO3: Avg=1.75,    Wt=0.58333, Att=1.37122, Tgt=1.225,   Met=YES
  PO4: Avg=1.0,     Wt=0.33333, Att=0.78356, Tgt=0.7,     Met=YES
  PO5: Avg=1.0,     Wt=0.33333, Att=0.78356, Tgt=0.7,     Met=YES
  PSO2:Avg=2.33333, Wt=0.77778, Att=1.82830, Tgt=1.63333, Met=YES
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.models.schemas import (
    InternalResult, ExternalResult, SurveyResult,
    SurveyResponse, COPOMapping, COResult, POResult,
)
from app.services.survey_engine import run_survey_engine
from app.services.attainment_engine import calculate_attainment


def test_survey_engine():
    """Verify survey grades and percentages."""
    print("=" * 60)
    print("TEST 1: Survey Engine")
    print("=" * 60)

    survey_data = [
        SurveyResponse(co_id="CO1", C=39, D=43, E=5, F=3, G=0),
        SurveyResponse(co_id="CO2", C=51, D=38, E=1, F=0, G=0),
        SurveyResponse(co_id="CO3", C=49, D=39, E=2, F=0, G=0),
        SurveyResponse(co_id="CO4", C=52, D=28, E=8, F=2, G=0),
        SurveyResponse(co_id="CO5", C=51, D=30, E=7, F=2, G=0),
        SurveyResponse(co_id="CO6", C=57, D=30, E=2, F=1, G=0),
    ]

    expected_grades = {"CO1": 2.59, "CO2": 2.73, "CO3": 2.71, "CO4": 2.67, "CO5": 2.67, "CO6": 2.75}
    expected_pcts = {"CO1": 86.33, "CO2": 91.0, "CO3": 90.33, "CO4": 89.0, "CO5": 89.0, "CO6": 91.67}

    result = run_survey_engine(survey_data)

    all_pass = True
    for co_id in expected_grades:
        grade = result.co_grades[co_id]
        pct = result.co_percentages[co_id]
        g_ok = abs(grade - expected_grades[co_id]) < 0.01
        p_ok = abs(pct - expected_pcts[co_id]) < 0.5
        status = "✓" if (g_ok and p_ok) else "✗"
        if not (g_ok and p_ok):
            all_pass = False
        print(f"  {status} {co_id}: Grade={grade:.2f} (exp {expected_grades[co_id]}), %={pct:.2f} (exp {expected_pcts[co_id]})")

    print(f"\n  Survey Engine: {'ALL PASSED' if all_pass else 'FAILED'}")
    return result, all_pass


def test_attainment_engine(survey_result: SurveyResult):
    """Verify CO total levels and PO/PSO attainment."""
    print("\n" + "=" * 60)
    print("TEST 2: Attainment Engine (CO Levels + PO/PSO)")
    print("=" * 60)

    # Mock internal and external results with the verified values
    # Direct Attainment % and Levels from the spreadsheet
    internal = InternalResult(
        students=[],
        co_assessment_pct={
            "CO1": 92.39, "CO2": 64.35, "CO3": 65.04,
            "CO4": 82.41, "CO5": 71.90, "CO6": 72.20,
        },
        co_cie_levels={"CO1": 3, "CO2": 1, "CO3": 1, "CO4": 3, "CO5": 2, "CO6": 2},
        num_cos=6,
    )

    external = ExternalResult(
        students=[],
        co_assessment_pct={
            "CO1": 92.39, "CO2": 64.35, "CO3": 65.04,
            "CO4": 82.41, "CO5": 71.90, "CO6": 72.20,
        },
        co_see_levels={"CO1": 3, "CO2": 1, "CO3": 2, "CO4": 3, "CO5": 3, "CO6": 2},
        co_max_marks={},
        num_cos=6,
    )

    # CO-PO Mapping from workbook
    mapping = COPOMapping(
        mapping={
            "CO1": {"PO1": 3, "PO2": 3},
            "CO2": {"PO1": 3, "PO2": 3},
            "CO3": {"PO1": 3, "PO2": 3, "PO3": 2},
            "CO4": {"PO1": 3, "PO2": 3, "PO3": 2, "PO4": 1, "PSO2": 2},
            "CO5": {"PO1": 3, "PO2": 2, "PO3": 1, "PSO2": 3},
            "CO6": {"PO1": 3, "PO2": 3, "PO3": 2, "PO5": 1, "PSO2": 2},
        },
        po_ids=["PO1", "PO2", "PO3", "PO4", "PO5", "PSO2"],
        co_ids=["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"],
    )

    result = calculate_attainment(internal, external, survey_result, mapping)

    # Check CO total levels
    expected_total_levels = {
        "CO1": 2.918, "CO2": 1.506, "CO3": 1.982,
        "CO4": 2.934, "CO5": 2.454, "CO6": 2.310,
    }

    all_pass = True
    print("\n  CO Total Attainment Levels:")
    for co_result in result.co_results:
        expected = expected_total_levels.get(co_result.co_id, 0.0)
        actual = co_result.total_level
        ok = abs(actual - expected) < 0.01
        if not ok:
            all_pass = False
        status = "✓" if ok else "✗"
        print(f"    {status} {co_result.co_id}: {actual:.3f} (exp {expected:.3f})")

    # Check Avg CO Level
    avg_co = result.course_attainment_avg
    expected_avg = 2.350667
    avg_ok = abs(avg_co - expected_avg) < 0.001
    if not avg_ok:
        all_pass = False
    print(f"\n    {'✓' if avg_ok else '✗'} Avg CO Level: {avg_co:.6f} (exp {expected_avg:.6f})")

    # Check PO/PSO results
    expected_po = {
        "PO1": {"avg": 3.0, "wt": 1.0, "att": 2.35067, "tgt": 2.1, "met": "YES"},
        "PO2": {"avg": 2.83333, "wt": 0.94444, "att": 2.22007, "tgt": 1.98333, "met": "YES"},
        "PO3": {"avg": 1.75, "wt": 0.58333, "att": 1.37122, "tgt": 1.225, "met": "YES"},
        "PO4": {"avg": 1.0, "wt": 0.33333, "att": 0.78356, "tgt": 0.7, "met": "YES"},
        "PO5": {"avg": 1.0, "wt": 0.33333, "att": 0.78356, "tgt": 0.7, "met": "YES"},
        "PSO2": {"avg": 2.33333, "wt": 0.77778, "att": 1.82830, "tgt": 1.63333, "met": "YES"},
    }

    print("\n  PO/PSO Attainment:")
    print(f"  {'PO':<6} {'Avg':>8} {'Wt':>8} {'Target':>8} {'Attain':>8} {'Met':>5}")
    print("  " + "-" * 50)

    for po_result in result.po_results:
        exp = expected_po.get(po_result.po_id)
        if not exp:
            continue

        avg_ok = abs(po_result.mapping_avg - exp["avg"]) < 0.001
        wt_ok = abs(po_result.po_weightage - exp["wt"]) < 0.001
        att_ok = abs(po_result.attainment_value - exp["att"]) < 0.001
        tgt_ok = abs(po_result.target_value - exp["tgt"]) < 0.001
        met_ok = po_result.target_met == exp["met"]

        row_ok = avg_ok and wt_ok and att_ok and tgt_ok and met_ok
        if not row_ok:
            all_pass = False

        status = "✓" if row_ok else "✗"
        print(f"  {status} {po_result.po_id:<5} {po_result.mapping_avg:8.5f} {po_result.po_weightage:8.5f} {po_result.target_value:8.5f} {po_result.attainment_value:8.5f} {po_result.target_met:>5}")

        if not row_ok:
            print(f"    Expected: avg={exp['avg']:.5f} wt={exp['wt']:.5f} tgt={exp['tgt']:.5f} att={exp['att']:.5f} met={exp['met']}")

    print(f"\n  Attainment Engine: {'ALL PASSED' if all_pass else 'FAILED'}")
    return all_pass


if __name__ == "__main__":
    print("\n" + "═" * 60)
    print("  CO-PO Attainment System — Verification Suite")
    print("═" * 60)

    survey_result, survey_ok = test_survey_engine()
    attainment_ok = test_attainment_engine(survey_result)

    print("\n" + "═" * 60)
    overall = survey_ok and attainment_ok
    print(f"  OVERALL: {'ALL TESTS PASSED ✓' if overall else 'SOME TESTS FAILED ✗'}")
    print("═" * 60 + "\n")

    sys.exit(0 if overall else 1)
