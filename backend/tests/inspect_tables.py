"""Inspect Internal Evaluation Table 5b values and formulas."""
import openpyxl

wb = openpyxl.load_workbook(
    r"C:\Users\vante\Downloads\Senthil Sir Co=po\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx",
    data_only=True,
)

ws = wb["Internal Evaluation"]

# Table 5b (rows 146-166) - the detailed question-CO mapping with averages
print("=== INT EVAL: Table 5b header (rows 148-151) ===")
for r in range(148, 166):
    vals = []
    for c in range(1, 36):
        v = ws.cell(r, c).value
        if v is not None:
            vals.append(f"C{c}={v}")
    sep = "  "
    if vals:
        print(f"  Row {r}: {sep.join(vals[:25])}")

# Now check the Assessment rows (rows 113-118)
print("\n=== INT EVAL: Assessment summary (rows 7-20, 113-118) ===")
for r in list(range(7, 21)) + list(range(113, 119)):
    vals = []
    for c in range(1, 36):
        v = ws.cell(r, c).value
        if v is not None:
            vals.append(f"C{c}={v}")
    sep = "  "
    if vals:
        print(f"  Row {r}: {sep.join(vals[:20])}")

# Check the Total Attainment % sheet for the 13-CO issue
print("\n=== TOTAL ATT: How many COs? ===")
ws3 = wb["Total Attainment %"]
for r in range(14, 33):
    co_no = ws3.cell(r, 1).value
    cie = ws3.cell(r, 2).value
    see = ws3.cell(r, 3).value
    total = ws3.cell(r, 4).value
    print(f"  Row {r}: CO={co_no}  CIE={cie}  SEE={see}  Total={total}")

# Check the formula sheet (not data_only)
print("\n=== Loading formula version for Total Attainment % ===")
wb_formulas = openpyxl.load_workbook(
    r"C:\Users\vante\Downloads\Senthil Sir Co=po\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx",
    data_only=False,
)
ws_f = wb_formulas["Total Attainment %"]
for r in range(15, 23):
    co = ws_f.cell(r, 1).value
    cie = ws_f.cell(r, 2).value
    see = ws_f.cell(r, 3).value
    total = ws_f.cell(r, 4).value
    print(f"  Row {r}: CO={co}  CIE={cie}  SEE={see}  Total={total}")

# Direct attainment formulas
print("\n=== FORMULAS: Direct Attainment % Total (col 4) ===")
for r in range(15, 23):
    formula = ws_f.cell(r, 4).value
    print(f"  Row {r}: {formula}")

print("\n=== FORMULAS: Direct Attainment Levels Total (col 4, rows 25-32) ===")
for r in range(25, 33):
    formula = ws_f.cell(r, 4).value
    print(f"  Row {r}: {formula}")
