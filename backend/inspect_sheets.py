"""Detailed inspection of Internal Marks, External Marks, Sheet3, Internal Evaluation, External Evaluation."""
import openpyxl

wb = openpyxl.load_workbook(
    r'c:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx',
    data_only=True
)

print("=" * 80)
print("INTERNAL MARKS SHEET (raw per-CO marks)")
print("=" * 80)
ws = wb['Internal Marks']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 8):
    row_vals = []
    for col_idx in range(1, min(55, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

# First student data row
print("\n  First 3 student rows:")
for row_idx in range(4, 7):
    row_vals = []
    for col_idx in range(1, min(55, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("SHEET2 (Consolidated Internal)")
print("=" * 80)
ws = wb['Sheet2']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 8):
    row_vals = []
    for col_idx in range(1, min(20, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("EXTERNAL MARKS SHEET")
print("=" * 80)
ws = wb['External Marks']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 6):
    row_vals = []
    for col_idx in range(1, min(35, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("SHEET3 (Master CO Breakdown)")
print("=" * 80)
ws = wb['Sheet3']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, 12):
    row_vals = []
    for col_idx in range(1, min(55, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")
# First 2 data rows
print("\n  First 2 data rows:")
for row_idx in range(7, 9):
    row_vals = []
    for col_idx in range(1, min(55, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("INTERNAL EVALUATION SHEET")
print("=" * 80)
ws = wb['Internal Evaluation']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, ws.max_row + 1):
    row_vals = []
    for col_idx in range(1, min(20, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

print("\n" + "=" * 80)
print("EXTERNAL EVALUATION SHEET")
print("=" * 80)
ws = wb['External Evaluation']
print(f"Max Row: {ws.max_row}, Max Col: {ws.max_column}")
for row_idx in range(1, ws.max_row + 1):
    row_vals = []
    for col_idx in range(1, min(20, ws.max_column + 1)):
        val = ws.cell(row=row_idx, column=col_idx).value
        if val is not None:
            col_letter = openpyxl.utils.get_column_letter(col_idx)
            row_vals.append(f"{col_letter}({col_idx})={val}")
    if row_vals:
        print(f"  Row {row_idx}: {', '.join(row_vals)}")

wb.close()
print("\nDone!")
