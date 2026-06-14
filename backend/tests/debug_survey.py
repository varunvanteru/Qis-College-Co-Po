"""Quick check: what CO IDs does the survey parser produce?"""
import sys
sys.path.insert(0, ".")
from app.services.excel_parser import parse_workbook

parsed = parse_workbook(r"C:\Users\vante\Downloads\Senthil Sir Co=po\Senthil Sir Co=po\CN-I CO Attainment 13.08.2022 Final (3).xlsx")

print("CO Labels:", parsed.co_labels)
print("\nInternal Assessment keys:", list(parsed.internal_assessment_pcts.keys()))
print("External Assessment keys:", list(parsed.external_assessment_pcts.keys()))
print("\nSurvey responses:")
for sr in parsed.survey_responses:
    print(f"  co_id={sr.co_id!r}, grade={sr.grade}, pct={sr.percentage}")
