import axios from "axios";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    "Content-Type": "application/json",
  },
  timeout: 60000, // 60s for large workbook processing
});

// Request interceptor
api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor — uses console.warn to avoid Next.js dev overlay
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status;
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      "An unexpected error occurred";

    if (status === 404 || status === 422) {
      console.warn("API Warning:", message);
    } else {
      console.warn("API Error:", status, message);
    }
    return Promise.reject(error);
  }
);

// ─── API Functions ────────────────────────────────────────────

/** Upload an Excel workbook */
export const uploadFile = async (file: File) => {
  const formData = new FormData();
  formData.append("file", file);
  return api.post("/api/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    timeout: 60000,
  });
};

/** Run the full calculation pipeline */
export const calculateAttainment = async (data: {
  filename: string;
  co_po_mapping?: Record<string, unknown>;
  cie_threshold?: number;
  see_threshold?: number;
  target_pct?: number;
  benchmark_pct?: number;
  course_name?: string;
  academic_year?: string;
  faculty_name?: string;
}) => {
  return api.post("/api/calculate", data, { timeout: 60000 });
};

/** Recalculate a FORMAT workbook with manual PART-B drop overrides */
export const formatCalculate = async (data: {
  filename: string;
  target_pct?: number;
  benchmark_pct?: number;
  drop_overrides?: Record<string, number[]>;
  course_name?: string;
  academic_year?: string;
  faculty_name?: string;
}) => {
  return api.post("/api/format/calculate", data, { timeout: 60000 });
};

/** Get the latest calculation results */
export const getResults = async () => {
  return api.get("/api/results");
};

/** Download generated Excel report by filename */
export const downloadReport = async (filename?: string) => {
  const fname = filename || "Attainment_report.xlsx";
  return api.get(`/api/download/${fname}`, { responseType: "blob" });
};

/** Save CO-PO mapping */
export const uploadMapping = async (mapping: Record<string, unknown>) => {
  return api.post("/api/mapping", mapping);
};

/** Get current CO-PO mapping */
export const getMapping = async () => {
  return api.get("/api/mapping");
};

// ─── Wizard (Phase 4) API Functions ──────────────────────────

/** Parse uploaded file for wizard step-by-step processing */
export const wizardParse = async (data: {
  filename: string;
  settings?: {
    assignment_cos?: string[];
    course_target_pct?: number;
    benchmark_pct?: number;
    num_cos?: number;
  };
}) => {
  return api.post("/api/wizard/parse", data, { timeout: 60000 });
};

/** Recalculate wizard data after faculty edits */
export const wizardRecalculate = async (data: {
  filename: string;
  step_number: number;
  settings: {
    assignment_cos: string[];
    course_target_pct: number;
    benchmark_pct: number;
    num_cos: number;
  };
  edited_students: unknown[];
  edited_co_question_mapping?: Record<string, Record<string, number>>;
  edited_table4_mapping?: Record<string, Record<string, number>>;
}) => {
  return api.post("/api/wizard/recalculate", data, { timeout: 60000 });
};

/** Get default wizard settings */
export const getWizardSettings = async () => {
  return api.get("/api/wizard/settings");
};

/** Save wizard settings */
export const saveWizardSettings = async (settings: {
  assignment_cos: string[];
  course_target_pct: number;
  benchmark_pct: number;
  num_cos: number;
}) => {
  return api.post("/api/wizard/settings", settings);
};

export default api;
