"""Focused inspection: Internal Marks rows 1-6, External Marks rows 1-5, Sheet3 rows 1-10, Internal/External Eval."""
import openpyxl

wb = openpyxl.load_workbook(
    r'c:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx',
    data_only=True
)

print("=" * 80)
print("INTERNAL MARKS SHEET")
print("=" * 80)
ws = wb['Internal Marks']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 7):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    print(f"  Row {row_idx}: {', '.join(row_vals) if row_vals else '(empty)'}")

print("\n" + "=" * 80)
print("EXTERNAL MARKS - first 5 rows, all cols")
print("=" * 80)
ws = wb['External Marks']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 6):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    print(f"  Row {row_idx}: {', '.join(row_vals) if row_vals else '(empty)'}")

print("\n" + "=" * 80)
print("SHEET3 - rows 1-10, all cols")
print("=" * 80)
ws = wb['Sheet3']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 10):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    print(f"  Row {row_idx}: {', '.join(row_vals) if row_vals else '(empty)'}")

print("\n" + "=" * 80)
print("INTERNAL EVALUATION - ALL rows")
print("=" * 80)
ws = wb['Internal Evaluation']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, ws.max_row + 1):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("EXTERNAL EVALUATION - ALL rows")
print("=" * 80)
ws = wb['External Evaluation']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, ws.max_row + 1):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("SHEET2 - first 6 rows")
print("=" * 80)
ws = wb['Sheet2']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 7):
    row_vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            row_vals.append(f"c{col_idx}={val}")
    print(f"  Row {row_idx}: {', '.join(row_vals) if row_vals else '(empty)'}")

wb.close()
print("\nDone!")
