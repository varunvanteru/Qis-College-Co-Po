"""Quick end-to-end test: upload workbook, calculate, verify DB persistence."""
import requests, json, sys

BASE = "http://127.0.0.1:8000"

# 1. Upload
print("=== STEP 1: Upload ===")
fpath = r"C:\Users\vante\Downloads\Senthil Sir Co=po\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx"
with open(fpath, "rb") as f:
    fname = fpath.split("\\")[-1]
    resp = requests.post(f"{BASE}/api/upload", files={"file": (fname, f)})

print(f"Status: {resp.status_code}")
upload = resp.json()
print(json.dumps(upload, indent=2))

# 2. Calculate
print("\n=== STEP 2: Calculate ===")
calc = requests.post(f"{BASE}/api/calculate", json={
    "filename": upload["filename"],
    "course_name": "Circuits & Networks - I",
    "academic_year": "2016 - 2017",
    "faculty_name": "Dr. B. Venkata Prasanth",
})
print(f"Status: {calc.status_code}")
cdata = calc.json()
if calc.status_code == 200:
    msg = cdata.get("message", "")
    rpt = cdata.get("report_filename", "")
    print(f"Message: {msg}")
    print(f"Report: {rpt}")
    att = cdata.get("attainment") or {}
    print(f"CO Results: {len(att.get('co_results', []))} COs")
    print(f"PO Results: {len(att.get('po_results', []))} POs")
    avg = att.get("course_attainment_avg", 0)
    print(f"Avg CO Level: {avg:.6f}")
else:
    print(f"Error: {json.dumps(cdata, indent=2)}")
    sys.exit(1)

# 3. Fetch from DB
print("\n=== STEP 3: Verify Results from DB ===")
res = requests.get(f"{BASE}/api/results")
print(f"Status: {res.status_code}")
rdata = res.json()
st = rdata.get("status", "")
print(f"Status field: {st}")
if st == "ok":
    print("SUCCESS: Results fetched from PostgreSQL database!")
else:
    print(f"Response: {json.dumps(rdata, indent=2)}")
