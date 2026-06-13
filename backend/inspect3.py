"""Even more focused: Internal Marks headers and first student, External Marks headers and first student, Internal Evaluation."""
import openpyxl

wb = openpyxl.load_workbook(
    r'c:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx',
    data_only=True
)

print("=" * 80)
print("INTERNAL MARKS: ALL columns for rows 1-5")
print("=" * 80)
ws = wb['Internal Marks']
for row_idx in range(1, 6):
    print(f"\n  Row {row_idx}:")
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            print(f"    col {col_idx}: {repr(val)}")

print("\n" + "=" * 80)
print("EXTERNAL MARKS: ALL columns for rows 1-4")
print("=" * 80)
ws = wb['External Marks']
for row_idx in range(1, 5):
    print(f"\n  Row {row_idx}:")
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            print(f"    col {col_idx}: {repr(val)}")

print("\n" + "=" * 80)
print("INTERNAL EVALUATION: ALL data")
print("=" * 80)
ws = wb['Internal Evaluation']
for row_idx in range(1, ws.max_row + 1):
    vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            vals.append(f"c{col_idx}={repr(val)}")
    if vals:
        print(f"  Row {row_idx}: {', '.join(vals)}")

print("\n" + "=" * 80)
print("EXTERNAL EVALUATION: ALL data")
print("=" * 80)
ws = wb['External Evaluation']
for row_idx in range(1, ws.max_row + 1):
    vals = []
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            vals.append(f"c{col_idx}={repr(val)}")
    if vals:
        print(f"  Row {row_idx}: {', '.join(vals)}")

print("\n" + "=" * 80)
print("SHEET3 rows 1-8: ALL columns")
print("=" * 80)
ws = wb['Sheet3']
for row_idx in range(1, 9):
    print(f"\n  Row {row_idx}:")
    for col_idx in range(1, ws.max_column + 1):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            print(f"    col {col_idx}: {repr(val)}")

wb.close()
print("\nDone!")
