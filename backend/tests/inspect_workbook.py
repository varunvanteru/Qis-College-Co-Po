"""
Workbook Structure Inspector
Dumps the raw structure of each sheet to understand what the parser should expect.
"""
import openpyxl
import sys

WORKBOOK_PATH = r"C:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx"

wb = openpyxl.load_workbook(WORKBOOK_PATH, data_only=True)

print(f"Workbook sheets: {wb.sheetnames}\n")

for sheet_name in wb.sheetnames:
    ws = wb[sheet_name]
    print(f"\n{'='*70}")
    print(f"SHEET: '{sheet_name}'")
    print(f"Dimensions: {ws.dimensions}, Rows: {ws.max_row}, Cols: {ws.max_column}")
    print(f"{'='*70}")
    
    # Print first 6 rows to see headers
    max_rows_to_show = min(8, ws.max_row)
    for row_idx in range(1, max_rows_to_show + 1):
        cells = []
        for col_idx in range(1, min(ws.max_column + 1, 50)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                val_str = str(val)[:20]
                cells.append(f"[{col_idx}]{val_str}")
        if cells:
            print(f"  Row {row_idx}: {', '.join(cells)}")
    
    print()

wb.close()
