"""Phase 3 End-to-End Test: verify values match the faculty workbook exactly."""
import requests, json, sys

BASE = "http://127.0.0.1:8000"

# ── Step 1: Upload ──
print("=" * 60)
print("STEP 1: Upload workbook")
print("=" * 60)
fpath = r"C:\Users\vante\Downloads\Senthil Sir Co=po\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx"
with open(fpath, "rb") as f:
    fname = fpath.split("\\")[-1]
    resp = requests.post(f"{BASE}/api/upload", files={"file": (fname, f)})
print(f"Status: {resp.status_code}")
upload = resp.json()
print(f"Students: {upload.get('num_students')}, COs: {upload.get('num_cos')}")

# ── Step 2: Calculate ──
print("\n" + "=" * 60)
print("STEP 2: Calculate attainment")
print("=" * 60)
calc = requests.post(f"{BASE}/api/calculate", json={
    "filename": upload["filename"],
    "course_name": "Circuits & Networks - I",
    "academic_year": "2016 - 2017",
    "faculty_name": "Dr. B. Venkata Prasanth",
})
print(f"Status: {calc.status_code}")
if calc.status_code != 200:
    print(f"ERROR: {calc.text}")
    sys.exit(1)

data = calc.json()

# ── Step 3: Verify CO labels ──
print("\n" + "=" * 60)
print("STEP 3: Verify CO labels and count")
print("=" * 60)
att = data.get("attainment", {})
co_results = att.get("co_results", [])
print(f"Number of COs: {len(co_results)}")
for cr in co_results:
    print(f"  {cr['co_id']}: CIE={cr['cie_percentage']:.2f}%, SEE={cr['see_percentage']:.2f}%")

# ── Step 4: Verify CIE values from workbook ──
print("\n" + "=" * 60)
print("STEP 4: Verify CIE (Internal) CO Avg values")
print("=" * 60)
# Expected from workbook Table 5b: C126.1=93.88, C126.2=93.26, C126.3=81.65, etc.
expected_cie = {
    "CO1": 93.88, "CO2": 93.26, "CO3": 81.65,
    "CO4": 94.48, "CO5": 88.09, "CO6": 64.97,
}
internal = data.get("internal", {})
cie_pcts = internal.get("co_assessment_pct", {})
cie_levels = internal.get("co_cie_levels", {})
print(f"{'CO':<6} {'Expected':>10} {'Got':>10} {'Level':>6} {'Match':>6}")
print("-" * 42)
all_match = True
for co in ["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"]:
    exp = expected_cie[co]
    got = cie_pcts.get(co, 0)
    lvl = cie_levels.get(co, 0)
    match = abs(got - exp) < 1.0  # within 1%
    if not match:
        all_match = False
    print(f"{co:<6} {exp:>10.2f} {got:>10.2f} {lvl:>6} {'OK' if match else 'FAIL':>6}")
print(f"\nCIE Levels: {cie_levels}")
print(f"Expected:  CO1=3, CO2=3, CO3=3, CO4=3, CO5=3, CO6=1")

# ── Step 5: Verify SEE values ──
print("\n" + "=" * 60)
print("STEP 5: Verify SEE (External) CO Avg values")
print("=" * 60)
expected_see = {
    "CO1": 91.40, "CO2": 45.07, "CO3": 53.97,
    "CO4": 74.36, "CO5": 61.11, "CO6": 77.01,
}
external = data.get("external", {})
see_pcts = external.get("co_assessment_pct", {})
see_levels = external.get("co_see_levels", {})
print(f"{'CO':<6} {'Expected':>10} {'Got':>10} {'Level':>6} {'Match':>6}")
print("-" * 42)
for co in ["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"]:
    exp = expected_see[co]
    got = see_pcts.get(co, 0)
    lvl = see_levels.get(co, 0)
    match = abs(got - exp) < 1.0
    if not match:
        all_match = False
    print(f"{co:<6} {exp:>10.2f} {got:>10.2f} {lvl:>6} {'OK' if match else 'FAIL':>6}")
print(f"\nSEE Levels: {see_levels}")
print(f"Expected:  CO1=3, CO2=1, CO3=1, CO4=3, CO5=2, CO6=3")

# ── Step 6: Verify Total Attainment ──
print("\n" + "=" * 60)
print("STEP 6: Verify Total Attainment values")
print("=" * 60)
total_att = data.get("total_attainment", {})
if total_att:
    print("Direct Attainment %:")
    for row in total_att.get("direct_pct", []):
        print(f"  {row['co_id']}: CIE={row['cie']:.2f}, SEE={row['see']:.2f}, Total={row['total']:.2f}")

    print("\nDirect Attainment Levels:")
    for row in total_att.get("direct_levels", []):
        print(f"  {row['co_id']}: CIE={row['cie']}, SEE={row['see']}, Total={row['total']}")

    print("\nTotal Attainment Levels:")
    for row in total_att.get("total_levels", []):
        print(f"  {row['co_id']}: Direct={row['direct']}, Indirect={row['indirect']}, Total={row['total']}")

    print("\nCourse Attainment Levels Analysis:")
    for row in total_att.get("course_att_levels_analysis", []):
        print(f"  {row['co_id']}: CO Avg={row['co_avg']}, Target={row['co_target']}, Attained={row['attained']}, Achieved={row['target_achieved']}")
else:
    print("WARNING: No total_attainment data!")

# ── Step 7: Table 4 Check ──
print("\n" + "=" * 60)
print("STEP 7: Table 4 CO-PO Mapping")
print("=" * 60)
int_eval = data.get("internal_eval", {})
t4 = int_eval.get("table4")
if t4:
    print(f"CO IDs: {t4.get('co_ids')}")
    print(f"PO IDs: {t4.get('po_ids')}")
    print(f"CO Averages: {t4.get('co_averages')}")
    print(f"Course Target: {t4.get('course_target')}")
else:
    print("WARNING: No Table 4 data!")

# ── Step 8: Table 5 Check ──
print("\n" + "=" * 60)
print("STEP 8: Table 5 Internal CO Avg/Level/Attainment")
print("=" * 60)
t5 = int_eval.get("table5")
if t5:
    for cr in t5.get("co_results", []):
        sub = f"Sub={cr.get('sub_avg', 'N/A')}" if cr.get('sub_avg') else ""
        obj = f"Obj={cr.get('obj_avg', 'N/A')}" if cr.get('obj_avg') else ""
        asg = f"Asg={cr.get('asg_avg', 'N/A')}" if cr.get('asg_avg') else ""
        print(f"  {cr['co_id']}: {sub} {obj} {asg} -> CO Avg={cr['co_avg']:.2f}, Level={cr['co_level']}, Att={cr['attainment']}")
else:
    print("WARNING: No Table 5 internal data!")

ext_eval = data.get("external_eval", {})
t5e = ext_eval.get("table5")
print("\nTable 5 External CO Avg/Level/Attainment:")
if t5e:
    for cr in t5e.get("co_results", []):
        print(f"  {cr['co_id']}: CO Avg={cr['co_avg']:.2f}, Level={cr['co_level']}, Att={cr['attainment']}")
else:
    print("WARNING: No Table 5 external data!")

# ── Final verdict ──
print("\n" + "=" * 60)
if all_match:
    print("OVERALL: ALL VALUE CHECKS PASSED ✓")
else:
    print("OVERALL: SOME VALUES DIFFER - check details above")
print("=" * 60)
