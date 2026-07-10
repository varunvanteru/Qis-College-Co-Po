"""
Parser Validation Script
Tests the Excel parser against known values from the workbook.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app.services.excel_parser import parse_workbook

WORKBOOK_PATH = r"C:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx"

def test_parser():
    print("=" * 70)
    print("PARSER VALIDATION TEST")
    print("=" * 70)
    
    try:
        result = parse_workbook(WORKBOOK_PATH)
        print(f"\n[OK] Parsing succeeded!")
        print(f"   Sheets detected: {result.sheet_names}")
        print(f"   Number of COs: {result.num_cos}")
        print(f"   Internal students: {len(result.internal_students)}")
        print(f"   External students: {len(result.external_students)}")
        print(f"   Survey responses: {len(result.survey_responses)}")
    except Exception as e:
        print(f"\n[FAIL] Parsing FAILED: {e}")
        import traceback
        traceback.print_exc()
        return
    
    # --- Test Internal Marks ---
    print("\n" + "-" * 70)
    print("INTERNAL MARKS VALIDATION")
    print("-" * 70)
    
    if result.internal_students:
        for i, student in enumerate(result.internal_students[:3]):
            print(f"\n  Student {i+1}: {student.name} ({student.roll_no})")
            print(f"    MID-I Subjective: {student.mid1_subjective}")
            print(f"    MID-I Objective:  {student.mid1_objective}")
            print(f"    MID-II Subjective: {student.mid2_subjective}")
            print(f"    MID-II Objective:  {student.mid2_objective}")
            print(f"    Assignment:       {student.assignment}")
            print(f"    Is Absent: {student.is_absent}")
        
        # Look for ARIKATLA MANOGNA
        manogna = None
        for s in result.internal_students:
            if "ARIKATLA" in s.name.upper() or "MANOGNA" in s.name.upper():
                manogna = s
                break
        
        if manogna:
            print(f"\n  TARGET STUDENT: {manogna.name}")
            print(f"    Expected: MID-I=16, MID-II=18")
            print(f"    Got:      MID-I={manogna.mid1_total}, MID-II={manogna.mid2_total}")
        else:
            print("\n  WARNING: Could not find target student ARIKATLA MANOGNA")
    else:
        print("  [FAIL] No internal students parsed!")
    
    # --- Test External Marks ---
    print("\n" + "-" * 70)
    print("EXTERNAL MARKS VALIDATION")
    print("-" * 70)
    
    if result.external_students:
        print(f"  External students count: {len(result.external_students)}")
        for i, student in enumerate(result.external_students[:2]):
            print(f"\n  Student {i+1}: {student.name} ({student.roll_no})")
            print(f"    CO Marks: {student.co_marks}")
            print(f"    Total: {student.total}")
    else:
        print("  [FAIL] No external students parsed!")
    
    if result.external_co_max_marks:
        print(f"\n  External CO Max Marks: {result.external_co_max_marks}")
    
    # --- Test Survey ---
    print("\n" + "-" * 70)
    print("SURVEY VALIDATION")
    print("-" * 70)
    
    if result.survey_responses:
        for resp in result.survey_responses:
            stmt = resp.co_statement[:50] if resp.co_statement else "(no statement)"
            print(f"\n  {resp.co_id}: {stmt}...")
            print(f"    SA={resp.strongly_agree}, A={resp.agree}, "
                  f"N={resp.neutral}, D={resp.disagree}, "
                  f"SD={resp.strongly_disagree}")
            print(f"    Total={resp.total_responses}, Grade={resp.grade}, %={resp.percentage}")
    else:
        print("  [FAIL] No survey responses parsed!")
    
    # --- Assessment Percentages ---
    print("\n" + "-" * 70)
    print("ASSESSMENT PERCENTAGES")
    print("-" * 70)
    
    if result.internal_assessment_pcts:
        print(f"  Internal CIE: {result.internal_assessment_pcts}")
    else:
        print("  WARNING: No pre-computed internal assessment percentages")
    
    print("\n" + "=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    test_parser()
