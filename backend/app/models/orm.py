from sqlalchemy import Column, Integer, String, Text, Boolean, Numeric, ForeignKey, JSON, DateTime, UniqueConstraint, func
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB
from app.db.database import Base

# Portable JSON type: JSONB on PostgreSQL, native JSON on MySQL
PortableJSON = JSON().with_variant(JSONB(), "postgresql")

class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    course_code = Column(String(20), nullable=False)
    course_name = Column(String(200), nullable=False)
    academic_year = Column(String(20), nullable=False)
    semester = Column(String(50), nullable=False)
    section = Column(String(20), default="ALL")
    faculty_name = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    __table_args__ = (UniqueConstraint('course_code', 'academic_year', 'semester', name='_course_term_uc'),)

    # Relationships
    outcomes = relationship("CourseOutcome", back_populates="course", cascade="all, delete-orphan")
    mappings = relationship("COPOMappingORM", back_populates="course", cascade="all, delete-orphan")
    students = relationship("Student", back_populates="course", cascade="all, delete-orphan")
    survey_responses = relationship("SurveyResponseORM", back_populates="course", cascade="all, delete-orphan")
    computation_results = relationship("ComputationResult", back_populates="course", cascade="all, delete-orphan")


class CourseOutcome(Base):
    __tablename__ = "course_outcomes"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"))
    co_number = Column(Integer, nullable=False)
    co_label = Column(String(20), nullable=False)
    description = Column(Text, nullable=False)

    __table_args__ = (UniqueConstraint('course_id', 'co_number', name='_course_co_uc'),)

    course = relationship("Course", back_populates="outcomes")


class COPOMappingORM(Base):
    __tablename__ = "co_po_mappings"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"))
    co_number = Column(Integer, nullable=False)
    po_label = Column(String(10), nullable=False)
    mapping_value = Column(Integer, nullable=False) # CHECK mapping_value BETWEEN 1 AND 3 in DB

    __table_args__ = (UniqueConstraint('course_id', 'co_number', 'po_label', name='_course_copo_uc'),)

    course = relationship("Course", back_populates="mappings")


class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"))
    roll_no = Column(String(20), nullable=False)
    name = Column(String(200), nullable=False)
    is_absent = Column(Boolean, default=False)

    __table_args__ = (UniqueConstraint('course_id', 'roll_no', name='_course_student_uc'),)

    course = relationship("Course", back_populates="students")
    internal_marks = relationship("InternalMark", back_populates="student", cascade="all, delete-orphan")
    external_marks = relationship("ExternalMark", back_populates="student", cascade="all, delete-orphan")


class InternalMark(Base):
    __tablename__ = "internal_marks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"))
    co_number = Column(Integer, nullable=False)
    mid1_subjective = Column(Numeric(5, 2), default=0)
    mid1_objective = Column(Numeric(5, 2), default=0)
    mid2_subjective = Column(Numeric(5, 2), default=0)
    mid2_objective = Column(Numeric(5, 2), default=0)
    assignment = Column(Numeric(5, 2), default=0)

    __table_args__ = (UniqueConstraint('student_id', 'co_number', name='_student_internal_co_uc'),)

    student = relationship("Student", back_populates="internal_marks")


class ExternalMark(Base):
    __tablename__ = "external_marks"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"))
    co_number = Column(Integer, nullable=False)
    marks = Column(Numeric(5, 2), default=0)
    max_marks = Column(Numeric(5, 2), default=14)

    __table_args__ = (UniqueConstraint('student_id', 'co_number', name='_student_external_co_uc'),)

    student = relationship("Student", back_populates="external_marks")


class SurveyResponseORM(Base):
    __tablename__ = "survey_responses"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"))
    co_number = Column(Integer, nullable=False)
    strongly_agree = Column(Integer, default=0)
    agree = Column(Integer, default=0)
    neutral = Column(Integer, default=0)
    disagree = Column(Integer, default=0)
    strongly_disagree = Column(Integer, default=0)
    computed_grade = Column(Numeric(4, 2))
    computed_pct = Column(Numeric(6, 2))

    __table_args__ = (UniqueConstraint('course_id', 'co_number', name='_course_survey_co_uc'),)

    course = relationship("Course", back_populates="survey_responses")


class ComputationResult(Base):
    __tablename__ = "computation_results"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"))
    result_json = Column(PortableJSON, nullable=False)
    report_path = Column(String(500))
    computed_at = Column(DateTime(timezone=True), server_default=func.now())

    course = relationship("Course", back_populates="computation_results")
