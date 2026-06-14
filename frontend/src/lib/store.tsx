"use client";

import React, { createContext, useContext, useState, useCallback } from "react";

// Types matching the backend CalculationResponse

export interface COResult {
  co_id: string;
  cie_percentage: number;
  see_percentage: number;
  direct_percentage: number;
  indirect_percentage: number;
  total_percentage: number;
  cie_level: number;
  see_level: number;
  direct_level: number;
  survey_grade: number;
  total_level: number;
  target_value: number;
  attained: string;
}

export interface POResult {
  po_id: string;
  mapping_avg: number;
  po_weightage: number;
  attainment_value: number;
  target_value: number;
  target_met: string;
  mapped_cos: string[];
}

export interface StudentInternal {
  sno: number;
  roll_no: string;
  name: string;
  mid1_total: number;
  mid2_total: number;
  percent_cal: number;
  assignment_total: number;
  final_internal: number;
  is_absent: boolean;
  mid1_subjective?: Record<string, number>;
  mid1_objective?: Record<string, number>;
}

export interface StudentExternal {
  sno: number;
  roll_no: string;
  name: string;
  co_marks: Record<string, number>;
  total: number;
  is_absent: boolean;
}

export interface SurveyItem {
  co_id: string;
  co_statement: string;
  strongly_agree: number;
  agree: number;
  neutral: number;
  disagree: number;
  strongly_disagree: number;
  total_responses: number;
  grade: number;
  percentage: number;
}

// ── Faculty Table Types (Phase 3) ──

export interface Table5COResult {
  co_id: string;
  sub_avg: number | null;
  obj_avg: number | null;
  asg_avg: number | null;
  co_avg: number;
  co_level: number;
  attainment: string;
  question_pcts: Record<string, number>;
}

export interface Table5Result {
  title: string;
  co_results: Table5COResult[];
  question_co_map: Record<string, string>;
  question_headers: string[];
  question_groups: Record<string, string[]>;
}

export interface Table4Result {
  title: string;
  mapping: Record<string, Record<string, number>>;
  co_ids: string[];
  po_ids: string[];
  co_averages: Record<string, number>;
  po_averages: Record<string, number>;
  po_weightages: Record<string, number>;
  course_avg: number;
  course_target: number;
}

export interface EvaluationTabResult {
  tab_name: string;
  table4: Table4Result | null;
  table5: Table5Result | null;
  co_assessment_pct: Record<string, number>;
  co_levels: Record<string, number>;
}

export interface TotalAttainmentResult {
  course_name: string;
  course_code: string;
  academic_year: string;
  faculty_name: string;
  direct_pct: Array<{ co_id: string; cie: number; see: number; total: number }>;
  direct_pct_avg: { cie: number; see: number; total: number };
  indirect_pct: Array<{ co_id: string; survey_pct: number }>;
  indirect_pct_avg: number;
  total_pct: Array<{ co_id: string; direct: number; indirect: number; total: number }>;
  total_pct_avg: { direct: number; indirect: number; total: number };
  course_att_pct_analysis: Array<{ co_id: string; co_average: number; co_target: number; attained: number; target_achieved: string }>;
  direct_levels: Array<{ co_id: string; cie: number; see: number; total: number }>;
  direct_levels_avg: { cie: number; see: number; total: number };
  indirect_levels: Array<{ co_id: string; survey_grade: number }>;
  indirect_levels_avg: number;
  total_levels: Array<{ co_id: string; direct: number; indirect: number; total: number }>;
  total_levels_avg: { direct: number; indirect: number; total: number };
  course_att_levels_analysis: Array<{ co_id: string; co_avg: number; co_target: number; attained: number; target_achieved: string }>;
  po_results: POResult[];
  table4: Table4Result | null;
}

export interface CalculationData {
  internal?: {
    students: StudentInternal[];
    co_assessment_pct: Record<string, number>;
    co_cie_levels: Record<string, number>;
    num_cos: number;
  };
  external?: {
    students: StudentExternal[];
    co_assessment_pct: Record<string, number>;
    co_see_levels: Record<string, number>;
    co_max_marks?: Record<string, number>;
    num_cos: number;
  };
  survey?: {
    responses: SurveyItem[];
    co_grades: Record<string, number>;
    co_percentages: Record<string, number>;
    num_cos: number;
  };
  attainment?: {
    co_results: COResult[];
    po_results: POResult[];
    course_attainment_avg: number;
    co_target: number;
  };
  // Phase 3: Faculty tables
  internal_eval?: EvaluationTabResult;
  external_eval?: EvaluationTabResult;
  total_attainment?: TotalAttainmentResult;
  report_filename?: string;
  message?: string;
}

interface StoreContextType {
  calculationData: CalculationData | null;
  uploadedFilename: string | null;
  isDataLoaded: boolean;
  setResults: (data: CalculationData) => void;
  setUploadedFilename: (filename: string) => void;
  clearResults: () => void;
}

const StoreContext = createContext<StoreContextType | undefined>(undefined);

export function StoreProvider({ children }: { children: React.ReactNode }) {
  const [calculationData, setCalculationData] = useState<CalculationData | null>(null);
  const [uploadedFilename, setUploadedFilenameState] = useState<string | null>(null);

  const setResults = useCallback((data: CalculationData) => {
    setCalculationData(data);
    try {
      sessionStorage.setItem("copo_results", JSON.stringify(data));
    } catch {
      // Ignore storage errors
    }
  }, []);

  const setUploadedFilename = useCallback((filename: string) => {
    setUploadedFilenameState(filename);
    try {
      sessionStorage.setItem("copo_filename", filename);
    } catch {
      // Ignore storage errors
    }
  }, []);

  const clearResults = useCallback(() => {
    setCalculationData(null);
    setUploadedFilenameState(null);
    try {
      sessionStorage.removeItem("copo_results");
      sessionStorage.removeItem("copo_filename");
    } catch {
      // Ignore storage errors
    }
  }, []);

  // Hydrate from sessionStorage on first render
  React.useEffect(() => {
    try {
      const savedData = sessionStorage.getItem("copo_results");
      const savedFilename = sessionStorage.getItem("copo_filename");
      if (savedData) {
        setCalculationData(JSON.parse(savedData));
      }
      if (savedFilename) {
        setUploadedFilenameState(savedFilename);
      }
    } catch {
      // Ignore parse errors
    }
  }, []);

  const isDataLoaded = calculationData !== null;

  return (
    <StoreContext.Provider
      value={{
        calculationData,
        uploadedFilename,
        isDataLoaded,
        setResults,
        setUploadedFilename,
        clearResults,
      }}
    >
      {children}
    </StoreContext.Provider>
  );
}

export function useStore() {
  const context = useContext(StoreContext);
  if (context === undefined) {
    throw new Error("useStore must be used within a StoreProvider");
  }
  return context;
}
