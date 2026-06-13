"""
Database persistence service.

Saves all parsed data, calculation results, and the CO-PO mapping
into PostgreSQL via SQLAlchemy ORM models.
"""

from sqlalchemy.orm import Session
from typing import Any
from app.models import orm, schemas
from app.services.excel_parser import ParsedWorkbook


def save_calculation_results(
    db: Session,
    parsed_data: ParsedWorkbook,
    calculation_res: schemas.CalculationResponse,
    mapping: schemas.COPOMapping,
    course_name: str,
    academic_year: str,
    faculty_name: str,
    semester: str = "1",
    course_code: str = "DEFAULT-CODE",
) -> orm.ComputationResult:
    """
    Persist all data from one full calculation run into PostgreSQL.

    Flow:
      1. Create (or replace) Course record
      2. Insert CourseOutcomes
      3. Insert CO-PO mapping rows
      4. Insert Students + Internal marks
      5. Insert External marks
      6. Insert Survey responses
      7. Insert ComputationResult (the full JSON snapshot)
    """

    # ── 1. Course ─────────────────────────────────────────────────────
    existing = (
        db.query(orm.Course)
        .filter_by(
            course_code=course_code,
            academic_year=academic_year,
            semester=semester,
        )
        .first()
    )
    if existing:
        db.delete(existing)
        db.commit()

    course = orm.Course(
        course_code=course_code,
        course_name=course_name,
        academic_year=academic_year,
        semester=semester,
        faculty_name=faculty_name,
    )
    db.add(course)
    db.flush()

    # ── 2. Course Outcomes ────────────────────────────────────────────
    for i in range(1, parsed_data.num_cos + 1):
        db.add(
            orm.CourseOutcome(
                course_id=course.id,
                co_number=i,
                co_label=f"CO{i}",
                description=f"Course Outcome {i}",
            )
        )
    db.flush()

    # ── 3. CO-PO Mappings ─────────────────────────────────────────────
    for co_id, po_map in mapping.mapping.items():
        co_num = int(co_id.replace("CO", ""))
        for po_id, val in po_map.items():
            if val > 0:
                db.add(
                    orm.COPOMappingORM(
                        course_id=course.id,
                        co_number=co_num,
                        po_label=po_id,
                        mapping_value=int(val),
                    )
                )

    # ── 4. Students + Internal Marks ──────────────────────────────────
    student_id_map: dict[str, int] = {}  # roll_no → student.id

    for st in parsed_data.internal_students:
        student = orm.Student(
            course_id=course.id,
            roll_no=st.roll_no,
            name=st.name or st.roll_no,
            is_absent=st.is_absent,
        )
        db.add(student)
        db.flush()
        student_id_map[st.roll_no] = student.id

        # Each CO's internal marks
        all_co_keys = set(
            list(st.mid1_subjective.keys())
            + list(st.mid1_objective.keys())
            + list(st.mid2_subjective.keys())
            + list(st.mid2_objective.keys())
            + list(st.assignment.keys())
        )
        for co_key in all_co_keys:
            co_num = int(co_key.replace("CO", ""))
            db.add(
                orm.InternalMark(
                    student_id=student.id,
                    co_number=co_num,
                    mid1_subjective=st.mid1_subjective.get(co_key, 0),
                    mid1_objective=st.mid1_objective.get(co_key, 0),
                    mid2_subjective=st.mid2_subjective.get(co_key, 0),
                    mid2_objective=st.mid2_objective.get(co_key, 0),
                    assignment=st.assignment.get(co_key, 0),
                )
            )

    # ── 5. External Marks ─────────────────────────────────────────────
    for st in parsed_data.external_students:
        sid = student_id_map.get(st.roll_no)
        if not sid:
            student = orm.Student(
                course_id=course.id,
                roll_no=st.roll_no,
                name=st.name or st.roll_no,
                is_absent=st.is_absent,
            )
            db.add(student)
            db.flush()
            sid = student.id
            student_id_map[st.roll_no] = sid

        for co_key, marks_val in st.co_marks.items():
            co_num = int(co_key.replace("CO", ""))
            max_marks = parsed_data.external_co_max_marks.get(co_key, 14)
            db.add(
                orm.ExternalMark(
                    student_id=sid,
                    co_number=co_num,
                    marks=marks_val,
                    max_marks=max_marks,
                )
            )

    # ── 6. Survey Responses ───────────────────────────────────────────
    for s_resp in parsed_data.survey_responses:
        co_num = int(s_resp.co_id.replace("CO", "").replace("C126.", ""))
        grade = (
            calculation_res.survey.co_grades.get(s_resp.co_id, 0)
            if calculation_res.survey
            else 0
        )
        pct = (
            calculation_res.survey.co_percentages.get(s_resp.co_id, 0)
            if calculation_res.survey
            else 0
        )
        db.add(
            orm.SurveyResponseORM(
                course_id=course.id,
                co_number=co_num,
                strongly_agree=s_resp.strongly_agree,
                agree=s_resp.agree,
                neutral=s_resp.neutral,
                disagree=s_resp.disagree,
                strongly_disagree=s_resp.strongly_disagree,
                computed_grade=grade,
                computed_pct=pct,
            )
        )

    # ── 7. Computation Result (full JSON snapshot) ────────────────────
    comp = orm.ComputationResult(
        course_id=course.id,
        result_json=calculation_res.model_dump(),
        report_path=calculation_res.report_filename,
    )
    db.add(comp)

    db.commit()
    db.refresh(comp)
    return comp
