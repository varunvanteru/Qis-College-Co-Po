-- ════════════════════════════════════════════════════════════════════
-- CO-PO Attainment System — MySQL Schema
-- Engine: InnoDB (FK support), charset utf8mb4
--
-- Create the database first:
--   CREATE DATABASE copo_attainment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
--
-- Tables mirror app/models/orm.py (SQLAlchemy creates them automatically
-- via scripts/init_db.py; this file documents the schema and can be run
-- manually instead).
-- ════════════════════════════════════════════════════════════════════

CREATE TABLE IF NOT EXISTS courses (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    course_code     VARCHAR(20)  NOT NULL,
    course_name     VARCHAR(200) NOT NULL,
    academic_year   VARCHAR(20)  NOT NULL,
    semester        VARCHAR(50)  NOT NULL,
    section         VARCHAR(20)  DEFAULT 'ALL',
    faculty_name    VARCHAR(200) NOT NULL,
    created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT _course_term_uc UNIQUE (course_code, academic_year, semester)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS course_outcomes (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    course_id   INT NOT NULL,
    co_number   INT NOT NULL,
    co_label    VARCHAR(20) NOT NULL,        -- e.g. C126.1
    description TEXT NOT NULL,
    CONSTRAINT _course_co_uc UNIQUE (course_id, co_number),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS co_po_mappings (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    course_id     INT NOT NULL,
    co_number     INT NOT NULL,
    po_label      VARCHAR(10) NOT NULL,      -- PO1..PO12, PSO1, PSO2
    mapping_value INT NOT NULL CHECK (mapping_value BETWEEN 1 AND 3),
    CONSTRAINT _course_copo_uc UNIQUE (course_id, co_number, po_label),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS students (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    course_id INT NOT NULL,
    roll_no   VARCHAR(20)  NOT NULL,
    name      VARCHAR(200) NOT NULL,
    is_absent BOOLEAN DEFAULT FALSE,
    CONSTRAINT _course_student_uc UNIQUE (course_id, roll_no),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS internal_marks (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    student_id      INT NOT NULL,
    co_number       INT NOT NULL,
    mid1_subjective DECIMAL(5,2) DEFAULT 0,
    mid1_objective  DECIMAL(5,2) DEFAULT 0,
    mid2_subjective DECIMAL(5,2) DEFAULT 0,
    mid2_objective  DECIMAL(5,2) DEFAULT 0,
    assignment      DECIMAL(5,2) DEFAULT 0,
    CONSTRAINT _student_internal_co_uc UNIQUE (student_id, co_number),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS external_marks (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    student_id INT NOT NULL,
    co_number  INT NOT NULL,
    marks      DECIMAL(5,2) DEFAULT 0,       -- Final CO marks (NULL = dropped)
    max_marks  DECIMAL(5,2) DEFAULT 14,
    CONSTRAINT _student_external_co_uc UNIQUE (student_id, co_number),
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS survey_responses (
    id                INT AUTO_INCREMENT PRIMARY KEY,
    course_id         INT NOT NULL,
    co_number         INT NOT NULL,
    strongly_agree    INT DEFAULT 0,          -- Level 5 count
    agree             INT DEFAULT 0,          -- Level 4 count
    neutral           INT DEFAULT 0,          -- Level 3 count
    disagree          INT DEFAULT 0,          -- Level 2 count
    strongly_disagree INT DEFAULT 0,          -- Level 1 count
    computed_grade    DECIMAL(4,2),           -- Level
    computed_pct      DECIMAL(6,2),           -- % age
    CONSTRAINT _course_survey_co_uc UNIQUE (course_id, co_number),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS computation_results (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    course_id   INT NOT NULL,
    result_json JSON NOT NULL,                -- complete computed pipeline output
    report_path VARCHAR(500),
    computed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_students_course   ON students(course_id);
CREATE INDEX idx_results_course    ON computation_results(course_id);
CREATE INDEX idx_internal_student  ON internal_marks(student_id);
CREATE INDEX idx_external_student  ON external_marks(student_id);
