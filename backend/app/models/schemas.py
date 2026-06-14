"""
Pydantic models for the CO-PO Attainment Management System — Phase 3.

All request/response schemas are defined here.
Supports the faculty's exact workbook structure:
  - Table 4: CO-PO Mapping with Levels
  - Table 5: Question-CO Mapping with CO Avg/Level/Attainment
  - Total Attainment % with all sub-tables
"""

from __future__ import annotations

import math
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


# ──────────────────────────────────────────────────────────────────────
# Core data models
# ──────────────────────────────────────────────────────────────────────

class StudentInternalMarks(BaseModel):
    """Raw internal marks for a single student."""

    sno: int
    roll_no: str
    name: str

    # MID-I marks: subjective per CO + objective per CO
    mid1_subjective: dict[str, float] = Field(
        default_factory=dict,
        description="CO-keyed subjective marks for MID-I, e.g. {'CO1': 5, 'CO2': 3}",
    )
    mid1_objective: dict[str, float] = Field(
        default_factory=dict,
        description="CO-keyed objective marks for MID-I",
    )

    # MID-II marks
    mid2_subjective: dict[str, float] = Field(
        default_factory=dict,
        description="CO-keyed subjective marks for MID-II",
    )
    mid2_objective: dict[str, float] = Field(
        default_factory=dict,
        description="CO-keyed objective marks for MID-II",
    )

    # Assignment marks per CO
    assignment: dict[str, float] = Field(
        default_factory=dict,
        description="CO-keyed assignment marks",
    )

    # Computed totals (filled by engine)
    mid1_total: float = 0.0
    mid2_total: float = 0.0
    mid1_80pct: float = 0.0
    mid1_20pct: float = 0.0
    mid2_80pct: float = 0.0
    mid2_20pct: float = 0.0
    percent_cal: float = 0.0
    assignment_total: float = 0.0
    final_internal: float = 0.0
    is_absent: bool = False


class StudentExternalMarks(BaseModel):
    """External (SEE) marks for a single student, organised by CO."""

    sno: int
    roll_no: str
    name: str

    # CO-keyed marks, e.g. {'CO1': 12, 'CO2': 10, ...}
    co_marks: dict[str, float] = Field(default_factory=dict)
    total: float = 0.0
    is_absent: bool = False


class SurveyResponse(BaseModel):
    """Course End Survey data for a single CO."""

    co_id: str = Field(..., description="e.g. 'C126.1' or 'CO1'")
    co_statement: str = ""
    strongly_agree: int = Field(0, alias="C", description="Count of 5-Strongly Agree")
    agree: int = Field(0, alias="D", description="Count of 4-Agree")
    neutral: int = Field(0, alias="E", description="Count of 3-Neutral")
    disagree: int = Field(0, alias="F", description="Count of 2-Disagree")
    strongly_disagree: int = Field(0, alias="G", description="Count of 1-Strongly Disagree")
    total_responses: int = 0
    grade: float = 0.0
    percentage: float = 0.0

    class Config:
        populate_by_name = True


# ──────────────────────────────────────────────────────────────────────
# Question-level assessment (Tables 1-3 rows)
# ──────────────────────────────────────────────────────────────────────

class QuestionAssessment(BaseModel):
    """Per-question assessment data from the evaluation sheet."""

    question_label: str = ""          # e.g. "1a", "2", "3"
    question_type: str = ""           # "subjective", "objective", "assignment"
    co_id: str = ""                   # which CO this question maps to
    max_marks: float = 0.0
    benchmark: float = 0.0
    students_attempted: int = 0
    students_scored_benchmark: int = 0
    assessment_pct: float = 0.0       # (scored/attempted)*100
    attainment_level: int = 0


# ──────────────────────────────────────────────────────────────────────
# Table 5: CO-Question Mapping with CO Avg, Level, Attainment
# ──────────────────────────────────────────────────────────────────────

class Table5COResult(BaseModel):
    """One CO row in Table 5."""

    co_id: str
    sub_avg: Optional[float] = None       # Subjective average %
    obj_avg: Optional[float] = None       # Objective average %
    asg_avg: Optional[float] = None       # Assignment average %
    co_avg: float = 0.0                   # Overall CO average %
    co_level: int = 0
    attainment: str = "NO"                # YES/NO

    # For external: per-question assessment % values (for display)
    question_pcts: dict[str, float] = Field(default_factory=dict)


class Table5Result(BaseModel):
    """Complete Table 5 for one evaluation sheet."""

    title: str = "Mapping of COs with Questions"
    co_results: list[Table5COResult] = Field(default_factory=list)
    # The question-CO mapping matrix (question_label -> co_id -> 1/0)
    question_co_map: dict[str, str] = Field(default_factory=dict)
    # Question headers for display
    question_headers: list[str] = Field(default_factory=list)
    question_groups: dict[str, list[str]] = Field(default_factory=dict)


# ──────────────────────────────────────────────────────────────────────
# Table 4: CO-PO Mapping with Levels
# ──────────────────────────────────────────────────────────────────────

class Table4Result(BaseModel):
    """Table 4: Map the Course Outcome LEVEL with POs and PSOs."""

    title: str = "Map the Course Outcome LEVEL with the Program Outcomes(POs) and Program Specific Outcomes(PSOs)"
    # mapping[co_id][po_id] = weight (1/2/3)
    mapping: dict[str, dict[str, float]] = Field(default_factory=dict)
    co_ids: list[str] = Field(default_factory=list)
    po_ids: list[str] = Field(default_factory=list)
    # CO Average per CO row (mean of non-zero values)
    co_averages: dict[str, float] = Field(default_factory=dict)
    # AVG row per PO column
    po_averages: dict[str, float] = Field(default_factory=dict)
    # WEIGHTAGE row per PO column (AVG/3)
    po_weightages: dict[str, float] = Field(default_factory=dict)
    # Overall course average (avg of co_averages)
    course_avg: float = 0.0
    # Course Target Value (70% of course avg)
    course_target: float = 0.0


# ──────────────────────────────────────────────────────────────────────
# Complete Evaluation Tab Result
# ──────────────────────────────────────────────────────────────────────

class EvaluationTabResult(BaseModel):
    """Complete result for one evaluation tab (Internal or External)."""

    tab_name: str = ""                   # "Internal Evaluation" or "External Evaluation"
    # Question-level assessments (rows 116-117)
    question_assessments: list[QuestionAssessment] = Field(default_factory=list)
    # Table 4: CO-PO Mapping
    table4: Optional[Table4Result] = None
    # Table 5: Question-CO mapping with CO Avg/Level/Attainment
    table5: Optional[Table5Result] = None
    # CO-wise assessment percentage (the final CO Avg values)
    co_assessment_pct: dict[str, float] = Field(default_factory=dict)
    # CO levels
    co_levels: dict[str, int] = Field(default_factory=dict)


# ──────────────────────────────────────────────────────────────────────
# CO / PO result models
# ──────────────────────────────────────────────────────────────────────

class COResult(BaseModel):
    """Attainment result for a single CO."""

    co_id: str
    cie_percentage: float = 0.0
    see_percentage: float = 0.0
    direct_percentage: float = 0.0
    indirect_percentage: float = 0.0
    total_percentage: float = 0.0
    cie_level: float = 0.0
    see_level: float = 0.0
    direct_level: float = 0.0
    survey_grade: float = 0.0
    total_level: float = 0.0
    target_value: float = 0.0
    attained: str = "NO"


class POResult(BaseModel):
    """Attainment result for a single PO/PSO."""

    po_id: str
    mapping_avg: float = 0.0
    po_weightage: float = 0.0
    attainment_value: float = 0.0
    target_value: float = 0.0
    target_met: str = "NO"
    mapped_cos: list[str] = Field(default_factory=list)


class AttainmentResult(BaseModel):
    """Complete attainment calculation result."""

    co_results: list[COResult] = Field(default_factory=list)
    po_results: list[POResult] = Field(default_factory=list)
    course_attainment_avg: float = 0.0
    co_target: float = 0.0


# ──────────────────────────────────────────────────────────────────────
# CO-PO mapping (input format)
# ──────────────────────────────────────────────────────────────────────

class COPOMapping(BaseModel):
    """
    CO-PO/PSO mapping matrix.
    mapping[co_id][po_id] = weight (0/1/2/3).
    """

    mapping: dict[str, dict[str, float]] = Field(
        default_factory=dict,
        description="Nested dict: outer key=CO id, inner key=PO/PSO id, value=mapping weight",
    )
    po_ids: list[str] = Field(
        default_factory=list,
        description="Ordered list of PO/PSO column ids, e.g. ['PO1','PO2',...,'PSO1','PSO2']",
    )
    co_ids: list[str] = Field(
        default_factory=list,
        description="Ordered list of CO ids",
    )


# ──────────────────────────────────────────────────────────────────────
# Internal-engine intermediate results
# ──────────────────────────────────────────────────────────────────────

class InternalResult(BaseModel):
    """Results from the internal-marks engine."""

    students: list[StudentInternalMarks] = Field(default_factory=list)
    co_assessment_pct: dict[str, float] = Field(
        default_factory=dict,
        description="CO-wise assessment percentage (students_attained/students_attempted*100)",
    )
    co_cie_levels: dict[str, int] = Field(
        default_factory=dict,
        description="CIE attainment level per CO (1-3)",
    )
    num_cos: int = 0


class ExternalResult(BaseModel):
    """Results from the external-marks engine."""

    students: list[StudentExternalMarks] = Field(default_factory=list)
    co_assessment_pct: dict[str, float] = Field(
        default_factory=dict,
        description="CO-wise assessment percentage",
    )
    co_see_levels: dict[str, int] = Field(
        default_factory=dict,
        description="SEE attainment level per CO (1-3)",
    )
    co_max_marks: dict[str, float] = Field(
        default_factory=dict,
        description="Maximum possible marks per CO",
    )
    num_cos: int = 0


class SurveyResult(BaseModel):
    """Results from the course-end survey engine."""

    responses: list[SurveyResponse] = Field(default_factory=list)
    co_grades: dict[str, float] = Field(
        default_factory=dict,
        description="CO-wise survey grade",
    )
    co_percentages: dict[str, float] = Field(
        default_factory=dict,
        description="CO-wise survey percentage",
    )
    num_cos: int = 0


# ──────────────────────────────────────────────────────────────────────
# Total Attainment % Sheet result
# ──────────────────────────────────────────────────────────────────────

class TotalAttainmentResult(BaseModel):
    """Complete Total Attainment % sheet with all sub-tables."""

    # Header info
    course_name: str = ""
    course_code: str = ""
    academic_year: str = ""
    faculty_name: str = ""

    # Sub-table 1: Direct Attainment % (CO, CIE, SEE, Total)
    direct_pct: list[dict[str, Any]] = Field(default_factory=list)
    direct_pct_avg: dict[str, float] = Field(default_factory=dict)

    # Sub-table 2: Indirect Attainment % (CO, Course End Survey)
    indirect_pct: list[dict[str, Any]] = Field(default_factory=list)
    indirect_pct_avg: float = 0.0

    # Sub-table 3: Total Attainment % (CO, Direct, Indirect, Total)
    total_pct: list[dict[str, Any]] = Field(default_factory=list)
    total_pct_avg: dict[str, float] = Field(default_factory=dict)

    # Sub-table 4: Course Attainment % Analysis (CO, CO Average, CO Target, Attained, Target Achieved)
    course_att_pct_analysis: list[dict[str, Any]] = Field(default_factory=list)

    # Sub-table 5: Direct Attainment Levels (CO, CIE, SEE, Total)
    direct_levels: list[dict[str, Any]] = Field(default_factory=list)
    direct_levels_avg: dict[str, float] = Field(default_factory=dict)

    # Sub-table 6: Indirect Attainment (CO, Survey Grade)
    indirect_levels: list[dict[str, Any]] = Field(default_factory=list)
    indirect_levels_avg: float = 0.0

    # Sub-table 7: Total Attainment Levels (CO, Direct, Indirect, Total)
    total_levels: list[dict[str, Any]] = Field(default_factory=list)
    total_levels_avg: dict[str, float] = Field(default_factory=dict)

    # Sub-table 8: Course Attainment Levels Analysis
    course_att_levels_analysis: list[dict[str, Any]] = Field(default_factory=list)

    # PO/PSO Contribution table
    po_results: list[POResult] = Field(default_factory=list)
    table4: Optional[Table4Result] = None


# ──────────────────────────────────────────────────────────────────────
# API request / response schemas
# ──────────────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    """Response after uploading an Excel file."""

    filename: str
    sheets: list[str]
    num_students: int = 0
    num_cos: int = 0
    message: str = "File uploaded and parsed successfully"


class CalculationRequest(BaseModel):
    """Request to run full calculation pipeline."""

    filename: str = Field(..., description="Name of previously uploaded file")
    co_po_mapping: Optional[COPOMapping] = None
    cie_threshold: float = Field(60.0, description="CIE benchmark threshold percentage")
    see_threshold: float = Field(50.0, description="SEE benchmark threshold percentage")
    course_name: str = ""
    academic_year: str = ""
    faculty_name: str = ""


class CalculationResponse(BaseModel):
    """Complete calculation pipeline response."""

    internal: Optional[InternalResult] = None
    external: Optional[ExternalResult] = None
    survey: Optional[SurveyResult] = None
    attainment: Optional[AttainmentResult] = None

    # Faculty tables
    internal_eval: Optional[EvaluationTabResult] = None
    external_eval: Optional[EvaluationTabResult] = None
    total_attainment: Optional[TotalAttainmentResult] = None

    report_filename: Optional[str] = None
    message: str = "Calculation completed successfully"


class ValidationError_(BaseModel):
    """A single validation issue."""

    field: str
    message: str
    severity: str = "error"  # error | warning


class ValidationResult(BaseModel):
    """Result of input validation."""

    is_valid: bool = True
    errors: list[ValidationError_] = Field(default_factory=list)
    warnings: list[ValidationError_] = Field(default_factory=list)


class MappingResponse(BaseModel):
    """Response for CO-PO mapping endpoints."""

    mapping: COPOMapping
    message: str = "Mapping saved successfully"
