"""Script to examine the Excel workbook structure."""
import openpyxl

wb = openpyxl.load_workbook(
    r'c:\Users\varun\OneDrive\Desktop\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx',
    data_only=True
)

print("=" * 80)
print(f"Sheets: {wb.sheetnames}")
print("=" * 80)

for sname in wb.sheetnames:
    ws = wb[sname]
    print(f"\n--- Sheet: '{sname}' ---")
    print(f"  Dimensions: {ws.dimensions}")
    print(f"  Max Row: {ws.max_row}, Max Col: {ws.max_column}")
    
    # Print first 20 rows with values
    print(f"  First 20 rows:")
    for row_idx in range(1, min(21, ws.max_row + 1)):
        row_vals = []
        for col_idx in range(1, min(50, ws.max_column + 1)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                row_vals.append(f"C{col_idx}={val}")
        if row_vals:
            print(f"    Row {row_idx}: {', '.join(row_vals[:15])}")

print("\n" + "=" * 80)
print("INTERNAL EVALUATION SHEET DETAILS")
print("=" * 80)

# Check for internal evaluation sheet
for sname in wb.sheetnames:
    if 'internal' in sname.lower() or 'evaluation' in sname.lower() or sname == wb.sheetnames[0]:
        ws = wb[sname]
        print(f"\nDetailed view of '{sname}':")
        # Print headers (rows 1-16)
        for row_idx in range(1, min(17, ws.max_row + 1)):
            row_vals = []
            for col_idx in range(1, min(50, ws.max_column + 1)):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val is not None:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_vals.append(f"{col_letter}={val}")
            if row_vals:
                print(f"  Row {row_idx}: {', '.join(row_vals)}")
        
        # Print a sample student row (row 16-18)
        print(f"\n  Sample data rows (16-20):")
        for row_idx in range(16, min(21, ws.max_row + 1)):
            row_vals = []
            for col_idx in range(1, min(50, ws.max_column + 1)):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val is not None:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_vals.append(f"{col_letter}={val}")
            if row_vals:
                print(f"  Row {row_idx}: {', '.join(row_vals)}")

        # Print summary rows (100-120)
        print(f"\n  Summary rows (100-170):")
        for row_idx in range(100, min(171, ws.max_row + 1)):
            row_vals = []
            for col_idx in range(1, min(50, ws.max_column + 1)):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val is not None:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_vals.append(f"{col_letter}={val}")
            if row_vals:
                print(f"  Row {row_idx}: {', '.join(row_vals)}")
        break

# Check Sheet2
print("\n" + "=" * 80)
print("SHEET2 / CO-WISE EVALUATION")
print("=" * 80)
if len(wb.sheetnames) > 1:
    ws = wb[wb.sheetnames[1]]
    print(f"\nSheet: '{wb.sheetnames[1]}'")
    for row_idx in range(1, min(30, ws.max_row + 1)):
        row_vals = []
        for col_idx in range(1, min(60, ws.max_column + 1)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is not None:
                col_letter = openpyxl.utils.get_column_letter(col_idx)
                row_vals.append(f"{col_letter}={val}")
        if row_vals:
            print(f"  Row {row_idx}: {', '.join(row_vals)}")

# Check Total Attainment sheet
print("\n" + "=" * 80)
print("TOTAL ATTAINMENT SHEET")
print("=" * 80)
for sname in wb.sheetnames:
    if 'total' in sname.lower() or 'attainment' in sname.lower():
        ws = wb[sname]
        print(f"\nSheet: '{sname}'")
        for row_idx in range(1, min(50, ws.max_row + 1)):
            row_vals = []
            for col_idx in range(1, min(30, ws.max_column + 1)):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val is not None:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_vals.append(f"{col_letter}={val}")
            if row_vals:
                print(f"  Row {row_idx}: {', '.join(row_vals)}")

# Survey sheet
print("\n" + "=" * 80)
print("SURVEY SHEET")
print("=" * 80)
for sname in wb.sheetnames:
    if 'survey' in sname.lower() or 'end' in sname.lower():
        ws = wb[sname]
        print(f"\nSheet: '{sname}'")
        for row_idx in range(1, min(30, ws.max_row + 1)):
            row_vals = []
            for col_idx in range(1, min(15, ws.max_column + 1)):
                val = ws.cell(row=row_idx, column=col_idx).value
                if val is not None:
                    col_letter = openpyxl.utils.get_column_letter(col_idx)
                    row_vals.append(f"{col_letter}={val}")
            if row_vals:
                print(f"  Row {row_idx}: {', '.join(row_vals)}")

wb.close()
print("\nDone!")
