"""
Pydantic models for the CO-PO Attainment Management System.

All request/response schemas are defined here with flexible CO support.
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
# CO-PO mapping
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
        description="CIE attainment level per CO (0-3)",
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
        description="SEE attainment level per CO (0-3)",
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
