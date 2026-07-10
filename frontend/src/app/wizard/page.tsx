"use client";

import React, { useState, useCallback, useEffect, useMemo } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  ChevronRight,
  ChevronLeft,
  CheckCircle,
  Loader2,
  BookOpen,
  Calculator,
  ClipboardList,
  FileSpreadsheet,
  Settings,
  ArrowRight,
  AlertCircle,
  Percent,
  Grid3X3,
  Table2,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { Badge } from "@/components/ui/Badge";
import { EditableDataTable } from "@/components/ui/EditableDataTable";
import { WizardSettings } from "@/components/ui/WizardSettings";
import { useToast } from "@/components/ui/Toast";
import { useStore } from "@/lib/store";
import { wizardParse, wizardRecalculate, calculateAttainment } from "@/lib/api";

// ── Step definitions ──
const STEP_DEFS = [
  {
    title: "MID-I Subjective",
    description: "CO-1, CO-2, CO-3 Subjective Marks",
    icon: BookOpen,
    autoCalc: "Total Subjective",
    editable: true,
  },
  {
    title: "MID-I Objective",
    description: "CO-1, CO-2, CO-3 Objective Marks",
    icon: ClipboardList,
    autoCalc: "Total Objective + TOTAL I MID",
    editable: true,
  },
  {
    title: "MID-II Subjective",
    description: "CO-4, CO-5, CO-6 Subjective Marks",
    icon: BookOpen,
    autoCalc: "Total Subjective II",
    editable: true,
  },
  {
    title: "MID-II Objective",
    description: "CO-4, CO-5, CO-6 Objective Marks",
    icon: ClipboardList,
    autoCalc: "Total Objective II + TOTAL II MID",
    editable: true,
  },
  {
    title: "Assignment",
    description: "Assignment marks for configured COs",
    icon: FileSpreadsheet,
    autoCalc: "TOTAL Assignment",
    editable: true,
  },
  {
    title: "80/20 + Total",
    description: "80% best MID + 20% worst MID → Total Marks",
    icon: Calculator,
    autoCalc: "% Cal. + Total Marks",
    editable: false,
  },
  {
    title: "Assessment Table",
    description: "Attempted, Benchmark, Scored, Assessment %, Attainment",
    icon: Table2,
    autoCalc: "Full assessment auto-calculated",
    editable: false,
  },
  {
    title: "CO-Question Mapping",
    description: "Mark '1' in CO-Question cells → Average auto-calculated",
    icon: Grid3X3,
    autoCalc: "Average column",
    editable: true,
  },
  {
    title: "Table 5 & Finalize",
    description: "CO Avg, Level, Attainment → Complete pipeline",
    icon: Percent,
    autoCalc: "Sub/Obj/Asg Avg, CO Level, Attainment",
    editable: true,
  },
];

// ── Types for wizard data ──
interface WizardStudent {
  sno: number;
  roll_no: string;
  name: string;
  is_absent: boolean;
  mid1_subjective: Record<string, number>;
  mid1_objective: Record<string, number>;
  mid2_subjective: Record<string, number>;
  mid2_objective: Record<string, number>;
  assignment: Record<string, number>;
  total_subj_1: number;
  total_obj_1: number;
  total_mid1: number;
  total_subj_2: number;
  total_obj_2: number;
  total_mid2: number;
  total_assignment: number;
  pct_80_mid1: number;
  pct_20_mid1: number;
  pct_80_mid2: number;
  pct_20_mid2: number;
  pct_cal: number;
  best_mid: string;
  total_marks: number;
}

interface AssessmentRow {
  question_label: string;
  question_type: string;
  co_id: string;
  max_marks: number;
  students_attempted: number;
  benchmark: number;
  students_scored: number;
  assessment_pct: number;
  attainment: number;
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Table5Row = Record<string, any>;

export default function WizardPage() {
  const router = useRouter();
  const { addToast } = useToast();
  const { uploadedFilename, setResults } = useStore();

  const [currentStep, setCurrentStep] = useState(0);
  const [isLoading, setIsLoading] = useState(true);
  const [isRecalculating, setIsRecalculating] = useState(false);
  const [isFinalizing, setIsFinalizing] = useState(false);

  // Data state
  const [students, setStudents] = useState<WizardStudent[]>([]);
  const [assessmentRows, setAssessmentRows] = useState<AssessmentRow[]>([]);
  const [coQuestionMapping, setCoQuestionMapping] = useState<Record<string, Record<string, number>>>({});
  const [coQuestionAverages, setCoQuestionAverages] = useState<Record<string, number>>({});
  const [table5Results, setTable5Results] = useState<Table5Row[]>([]);
  const [editedCells, setEditedCells] = useState<Set<string>>(new Set());
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [questionColumns, setQuestionColumns] = useState<any[]>([]);

  // Settings
  const [assignmentCOs, setAssignmentCOs] = useState(["CO1", "CO2", "CO4", "CO5"]);
  const [courseTargetPct, setCourseTargetPct] = useState(70);
  const [benchmarkPct, setBenchmarkPct] = useState(50);
  const [numCOs, setNumCOs] = useState(6);
  const [showSettings, setShowSettings] = useState(false);

  // Parse on mount
  useEffect(() => {
    if (!uploadedFilename) {
      addToast("No file uploaded. Redirecting to upload page.", "warning");
      router.push("/upload");
      return;
    }

    const parseFile = async () => {
      setIsLoading(true);
      try {
        const resp = await wizardParse({
          filename: uploadedFilename,
          settings: {
            assignment_cos: assignmentCOs,
            course_target_pct: courseTargetPct,
            benchmark_pct: benchmarkPct,
            num_cos: numCOs,
          },
        });
        const data = resp.data;
        setStudents(data.students || []);
        setAssessmentRows(data.assessment_columns || []);
        setCoQuestionMapping(data.co_question_mapping || {});
        setCoQuestionAverages(data.co_question_averages || {});
        setTable5Results(data.table5_results || []);
        setQuestionColumns(data.question_columns || []);
        if (data.num_cos) setNumCOs(data.num_cos);
        addToast("File parsed — wizard ready!", "success");
      } catch (err) {
        console.warn("Wizard parse error:", err);
        addToast("Failed to parse file for wizard. Check backend.", "error");
      } finally {
        setIsLoading(false);
      }
    };

    parseFile();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [uploadedFilename]);

  // ── Cell edit handler ──
  const handleCellEdit = useCallback(
    (rowIndex: number, colKey: string, newValue: unknown) => {
      setStudents((prev) => {
        const updated = [...prev];
        const student = { ...updated[rowIndex] };

        // Determine which section this column belongs to
        if (colKey.startsWith("m1s_")) {
          const co = colKey.replace("m1s_", "");
          student.mid1_subjective = { ...student.mid1_subjective, [co]: Number(newValue) || 0 };
        } else if (colKey.startsWith("m1o_")) {
          const co = colKey.replace("m1o_", "");
          student.mid1_objective = { ...student.mid1_objective, [co]: Number(newValue) || 0 };
        } else if (colKey.startsWith("m2s_")) {
          const co = colKey.replace("m2s_", "");
          student.mid2_subjective = { ...student.mid2_subjective, [co]: Number(newValue) || 0 };
        } else if (colKey.startsWith("m2o_")) {
          const co = colKey.replace("m2o_", "");
          student.mid2_objective = { ...student.mid2_objective, [co]: Number(newValue) || 0 };
        } else if (colKey.startsWith("asg_")) {
          const co = colKey.replace("asg_", "");
          student.assignment = { ...student.assignment, [co]: Number(newValue) || 0 };
        }

        // Recalculate totals locally (instant feedback)
        const sumVals = (d: Record<string, number>) => Object.values(d).reduce((a, b) => a + (b || 0), 0);
        student.total_subj_1 = sumVals(student.mid1_subjective);
        student.total_obj_1 = sumVals(student.mid1_objective);
        student.total_mid1 = student.total_subj_1 + student.total_obj_1;
        student.total_subj_2 = sumVals(student.mid2_subjective);
        student.total_obj_2 = sumVals(student.mid2_objective);
        student.total_mid2 = student.total_subj_2 + student.total_obj_2;
        student.total_assignment = sumVals(student.assignment);

        const best = Math.max(student.total_mid1, student.total_mid2);
        const worst = Math.min(student.total_mid1, student.total_mid2);
        student.pct_cal = Math.ceil(0.8 * best + 0.2 * worst);
        student.best_mid = student.total_mid1 >= student.total_mid2 ? "MID1" : "MID2";
        student.total_marks = student.pct_cal + student.total_assignment;

        updated[rowIndex] = student;
        return updated;
      });

      setEditedCells((prev) => new Set(prev).add(`${rowIndex}-${colKey}`));
    },
    []
  );

  // ── Recalculate downstream (call backend) ──
  const handleRecalculate = useCallback(async () => {
    if (!uploadedFilename) return;
    setIsRecalculating(true);
    try {
      const resp = await wizardRecalculate({
        filename: uploadedFilename,
        step_number: currentStep,
        settings: {
          assignment_cos: assignmentCOs,
          course_target_pct: courseTargetPct,
          benchmark_pct: benchmarkPct,
          num_cos: numCOs,
        },
        edited_students: students,
        edited_co_question_mapping:
          Object.keys(coQuestionMapping).length > 0 ? coQuestionMapping : undefined,
      });
      const data = resp.data;
      if (data.students) setStudents(data.students);
      if (data.assessment_columns) setAssessmentRows(data.assessment_columns);
      if (data.co_question_averages) setCoQuestionAverages(data.co_question_averages);
      if (data.table5_results) setTable5Results(data.table5_results);
      addToast("Recalculated successfully!", "success");
    } catch (err) {
      console.warn("Recalculate error:", err);
      addToast("Recalculation failed.", "error");
    } finally {
      setIsRecalculating(false);
    }
  }, [
    uploadedFilename, currentStep, assignmentCOs, courseTargetPct,
    benchmarkPct, numCOs, students, coQuestionMapping, addToast,
  ]);

  // ── Finalize: run full pipeline ──
  const handleFinalize = useCallback(async () => {
    if (!uploadedFilename) return;
    setIsFinalizing(true);
    try {
      const resp = await calculateAttainment({ filename: uploadedFilename });
      if (resp.data) {
        setResults(resp.data);
        addToast("Calculation complete! Redirecting to results.", "success");
        setTimeout(() => router.push("/results"), 1200);
      }
    } catch (err) {
      console.warn("Finalize error:", err);
      addToast("Final calculation failed.", "error");
    } finally {
      setIsFinalizing(false);
    }
  }, [uploadedFilename, setResults, addToast, router]);

  // ── Build columns for each step ──
  const buildStepColumns = useMemo(() => {
    const co1_3 = ["CO1", "CO2", "CO3"];
    const co4_6 = ["CO4", "CO5", "CO6"];
    const base = [
      { key: "sno", label: "S.No", editable: false, width: "50px", type: "number" as const, precision: 0 },
      { key: "roll_no", label: "Roll No", editable: false, width: "90px", type: "text" as const },
      { key: "name", label: "Name", editable: false, width: "140px", type: "text" as const },
    ];

    return {
      // Step 1: MID-I Subjective
      0: [
        ...base,
        ...co1_3.map((co) => ({
          key: `m1s_${co}`, label: `${co} Sub`, editable: true, type: "number" as const, precision: 1,
        })),
        { key: "total_subj_1", label: "Total Subj.", computed: true, type: "number" as const, precision: 1 },
      ],
      // Step 2: MID-I Objective
      1: [
        ...base,
        ...co1_3.map((co) => ({
          key: `m1o_${co}`, label: `${co} Obj`, editable: true, type: "number" as const, precision: 1,
        })),
        { key: "total_obj_1", label: "Total Obj.", computed: true, type: "number" as const, precision: 1 },
        { key: "total_mid1", label: "TOTAL I MID", computed: true, type: "number" as const, precision: 1 },
      ],
      // Step 3: MID-II Subjective
      2: [
        ...base,
        ...co4_6.map((co) => ({
          key: `m2s_${co}`, label: `${co} Sub`, editable: true, type: "number" as const, precision: 1,
        })),
        { key: "total_subj_2", label: "Total Subj. II", computed: true, type: "number" as const, precision: 1 },
      ],
      // Step 4: MID-II Objective
      3: [
        ...base,
        ...co4_6.map((co) => ({
          key: `m2o_${co}`, label: `${co} Obj`, editable: true, type: "number" as const, precision: 1,
        })),
        { key: "total_obj_2", label: "Total Obj. II", computed: true, type: "number" as const, precision: 1 },
        { key: "total_mid2", label: "TOTAL II MID", computed: true, type: "number" as const, precision: 1 },
      ],
      // Step 5: Assignment
      4: [
        ...base,
        ...assignmentCOs.map((co) => ({
          key: `asg_${co}`, label: `${co} Asg`, editable: true, type: "number" as const, precision: 1,
        })),
        { key: "total_assignment", label: "TOTAL Asg.", computed: true, type: "number" as const, precision: 1 },
      ],
      // Step 6: 80/20 + Total
      5: [
        ...base,
        { key: "total_mid1", label: "TOTAL I MID", computed: true, type: "number" as const, precision: 1 },
        { key: "total_mid2", label: "TOTAL II MID", computed: true, type: "number" as const, precision: 1 },
        { key: "best_mid", label: "Best", computed: true, type: "text" as const },
        { key: "pct_cal", label: "% Cal.", computed: true, type: "number" as const, precision: 0 },
        { key: "total_assignment", label: "Total Asg.", computed: true, type: "number" as const, precision: 1 },
        { key: "total_marks", label: "Total Marks", computed: true, type: "number" as const, precision: 0 },
      ],
    };
  }, [assignmentCOs]);

  // ── Flatten students to table row format ──
  const buildTableData = useMemo(() => {
    return students.map((s) => {
      const row: Record<string, unknown> = {
        sno: s.sno,
        roll_no: s.roll_no,
        name: s.name,
        total_subj_1: s.total_subj_1,
        total_obj_1: s.total_obj_1,
        total_mid1: s.total_mid1,
        total_subj_2: s.total_subj_2,
        total_obj_2: s.total_obj_2,
        total_mid2: s.total_mid2,
        total_assignment: s.total_assignment,
        pct_80_mid1: s.pct_80_mid1,
        pct_20_mid1: s.pct_20_mid1,
        pct_80_mid2: s.pct_80_mid2,
        pct_20_mid2: s.pct_20_mid2,
        pct_cal: s.pct_cal,
        best_mid: s.best_mid,
        total_marks: s.total_marks,
      };
      // Flatten section marks
      for (const [co, val] of Object.entries(s.mid1_subjective || {})) row[`m1s_${co}`] = val;
      for (const [co, val] of Object.entries(s.mid1_objective || {})) row[`m1o_${co}`] = val;
      for (const [co, val] of Object.entries(s.mid2_subjective || {})) row[`m2s_${co}`] = val;
      for (const [co, val] of Object.entries(s.mid2_objective || {})) row[`m2o_${co}`] = val;
      for (const [co, val] of Object.entries(s.assignment || {})) row[`asg_${co}`] = val;
      return row;
    });
  }, [students]);

  // ── Assessment table columns ──
  const assessmentColumns = useMemo(() => [
    { key: "question_label", label: "Question", type: "text" as const },
    { key: "co_id", label: "CO", type: "text" as const },
    { key: "question_type", label: "Type", type: "text" as const },
    { key: "max_marks", label: "Max Marks", type: "number" as const, precision: 1 },
    { key: "students_attempted", label: "Attempted", type: "number" as const, precision: 0, computed: true },
    { key: "benchmark", label: "Benchmark", type: "number" as const, precision: 2, computed: true },
    { key: "students_scored", label: "Scored ≥ BM", type: "number" as const, precision: 0, computed: true },
    { key: "assessment_pct", label: "Assessment %", type: "number" as const, precision: 2, computed: true },
    { key: "attainment", label: "Attainment", type: "number" as const, precision: 0, computed: true },
  ], []);

  // ── Table 5 columns ──
  const table5Columns = useMemo(() => [
    { key: "co_id", label: "CO", type: "text" as const },
    { key: "sub_avg", label: "Sub Avg", type: "number" as const, precision: 2, computed: true },
    { key: "obj_avg", label: "Obj Avg", type: "number" as const, precision: 2, computed: true },
    { key: "asg_avg", label: "Asg Avg", type: "number" as const, precision: 2, computed: true },
    { key: "co_avg", label: "CO Avg", type: "number" as const, precision: 2, computed: true },
    { key: "co_level", label: "CO Level", type: "number" as const, precision: 0, computed: true },
    { key: "attainment", label: "Attainment", type: "text" as const, computed: true },
  ], []);

  // ── Loading state ──
  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <motion.div
          initial={{ opacity: 0, scale: 0.9 }}
          animate={{ opacity: 1, scale: 1 }}
          className="text-center"
        >
          <Loader2 className="w-12 h-12 text-primary animate-spin mx-auto mb-4" />
          <p className="text-lg text-muted-foreground">Parsing workbook for wizard...</p>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="relative min-h-screen">
      <div className="absolute inset-0 gradient-mesh pointer-events-none opacity-30" />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold mb-1" id="wizard-title">
                Internal Evaluation Wizard
              </h1>
              <p className="text-muted-foreground">
                Step-by-step guided calculation with editable tables
              </p>
            </div>
            <button
              onClick={() => setShowSettings(!showSettings)}
              className={`flex items-center gap-2 px-4 py-2 rounded-xl border transition-all ${
                showSettings
                  ? "bg-indigo-500/10 border-indigo-500/30 text-indigo-400"
                  : "bg-muted/30 border-border/50 text-muted-foreground hover:text-foreground"
              }`}
              id="btn-settings-toggle"
            >
              <Settings className="w-4 h-4" />
              <span className="text-sm font-medium">Settings</span>
            </button>
          </div>
        </motion.div>

        {/* Settings Panel */}
        <AnimatePresence>
          {showSettings && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              className="mb-6 overflow-hidden"
            >
              <WizardSettings
                assignmentCOs={assignmentCOs}
                courseTargetPct={courseTargetPct}
                benchmarkPct={benchmarkPct}
                numCOs={numCOs}
                onAssignmentCOsChange={setAssignmentCOs}
                onCourseTargetChange={setCourseTargetPct}
                onBenchmarkChange={setBenchmarkPct}
                onReset={() => {
                  setAssignmentCOs(["CO1", "CO2", "CO4", "CO5"]);
                  setCourseTargetPct(70);
                  setBenchmarkPct(50);
                }}
              />
            </motion.div>
          )}
        </AnimatePresence>

        {/* Step Progress Bar */}
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-8"
        >
          <div className="flex items-center gap-1 overflow-x-auto pb-2">
            {STEP_DEFS.map((step, idx) => {
              const Icon = step.icon;
              const isActive = idx === currentStep;
              const isComplete = idx < currentStep;
              return (
                <React.Fragment key={idx}>
                  <button
                    onClick={() => setCurrentStep(idx)}
                    className={`flex items-center gap-2 px-3 py-2 rounded-xl text-xs font-medium transition-all whitespace-nowrap ${
                      isActive
                        ? "bg-primary/15 text-primary border border-primary/30 shadow-sm shadow-primary/10"
                        : isComplete
                        ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
                        : "bg-muted/20 text-muted-foreground border border-transparent hover:bg-muted/40"
                    }`}
                    id={`wizard-step-${idx}`}
                  >
                    {isComplete ? (
                      <CheckCircle className="w-3.5 h-3.5" />
                    ) : (
                      <Icon className="w-3.5 h-3.5" />
                    )}
                    <span className="hidden lg:inline">{step.title}</span>
                    <span className="lg:hidden">{idx + 1}</span>
                  </button>
                  {idx < STEP_DEFS.length - 1 && (
                    <div
                      className={`w-4 h-0.5 rounded-full flex-shrink-0 ${
                        isComplete ? "bg-emerald-500" : "bg-border/50"
                      }`}
                    />
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </motion.div>

        {/* Step Content */}
        <AnimatePresence mode="wait">
          <motion.div
            key={currentStep}
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.25 }}
          >
            {/* Step Header Card */}
            <Card glass className="mb-6">
              <CardContent className="p-5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-xl gradient-primary flex items-center justify-center shadow-lg shadow-indigo-500/20">
                      {React.createElement(STEP_DEFS[currentStep].icon, {
                        className: "w-6 h-6 text-white",
                      })}
                    </div>
                    <div>
                      <h2 className="text-xl font-bold">
                        Step {currentStep + 1}: {STEP_DEFS[currentStep].title}
                      </h2>
                      <p className="text-sm text-muted-foreground">
                        {STEP_DEFS[currentStep].description}
                      </p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge
                      variant={STEP_DEFS[currentStep].editable ? "default" : "secondary"}
                    >
                      {STEP_DEFS[currentStep].editable ? "Editable" : "Auto"}
                    </Badge>
                    <div className="text-right">
                      <p className="text-xs text-muted-foreground">Auto-calculates</p>
                      <p className="text-xs font-medium text-indigo-400">
                        {STEP_DEFS[currentStep].autoCalc}
                      </p>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Steps 1-6: Student Data Tables */}
            {currentStep <= 5 && (
              <Card glass className="mb-6">
                <CardContent className="p-4">
                  <EditableDataTable
                    columns={buildStepColumns[currentStep as keyof typeof buildStepColumns] || []}
                    data={buildTableData}
                    onCellEdit={STEP_DEFS[currentStep].editable ? handleCellEdit : undefined}
                    editedCells={editedCells}
                    pageSize={25}
                    title={`Student Marks — ${STEP_DEFS[currentStep].title}`}
                    id={`wizard-table-step-${currentStep}`}
                  />
                </CardContent>
              </Card>
            )}

            {/* Step 7: Assessment Table */}
            {currentStep === 6 && (
              <Card glass className="mb-6">
                <CardContent className="p-4">
                  <EditableDataTable
                    columns={assessmentColumns}
                    data={assessmentRows as unknown as Record<string, unknown>[]}
                    pageSize={50}
                    title="Assessment Table (Rows 112-117)"
                    id="wizard-assessment-table"
                  />
                </CardContent>
              </Card>
            )}

            {/* Step 8: CO-Question Mapping */}
            {currentStep === 7 && (
              <Card glass className="mb-6">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Grid3X3 className="w-5 h-5 text-primary" />
                    CO-Question Mapping Matrix
                  </CardTitle>
                  <p className="text-sm text-muted-foreground mt-1">
                    Click cells to toggle 1/0 mapping. Averages auto-calculate.
                  </p>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr className="border-b border-border bg-muted/40">
                          <th className="px-3 py-2 text-left font-semibold text-muted-foreground sticky left-0 bg-card z-10">
                            CO
                          </th>
                          {questionColumns.map((qc: { label: string }) => (
                            <th
                              key={qc.label}
                              className="px-2 py-2 text-center font-medium text-xs text-muted-foreground min-w-[60px]"
                            >
                              {qc.label.replace(/_/g, " ")}
                            </th>
                          ))}
                          <th className="px-3 py-2 text-center font-semibold text-indigo-400 bg-indigo-500/5">
                            Average
                          </th>
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(coQuestionMapping).map(([co, qMap]) => (
                          <tr key={co} className="border-b border-border/30">
                            <td className="px-3 py-2 font-medium sticky left-0 bg-card z-10">
                              {co}
                            </td>
                            {questionColumns.map((qc: { label: string }) => {
                              const val = qMap[qc.label] || 0;
                              return (
                                <td key={qc.label} className="px-1 py-1 text-center">
                                  <button
                                    onClick={() => {
                                      setCoQuestionMapping((prev) => {
                                        const newMap = { ...prev };
                                        newMap[co] = { ...newMap[co] };
                                        newMap[co][qc.label] = val === 1 ? 0 : 1;
                                        return newMap;
                                      });
                                    }}
                                    className={`w-8 h-8 rounded-lg text-xs font-bold transition-all ${
                                      val === 1
                                        ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30"
                                        : "bg-muted/20 text-muted-foreground/40 border border-transparent hover:bg-muted/40"
                                    }`}
                                  >
                                    {val || "-"}
                                  </button>
                                </td>
                              );
                            })}
                            <td className="px-3 py-2 text-center font-bold text-indigo-400 bg-indigo-500/5">
                              {coQuestionAverages[co]?.toFixed(2) || "-"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Step 9: Table 5 + Finalize */}
            {currentStep === 8 && (
              <>
                <Card glass className="mb-6">
                  <CardContent className="p-4">
                    <EditableDataTable
                      columns={table5Columns}
                      data={table5Results as unknown as Record<string, unknown>[]}
                      pageSize={10}
                      title="Table 5: CO Avg, Level & Attainment"
                      id="wizard-table5"
                    />
                  </CardContent>
                </Card>

                {/* Finalize Button */}
                <Card glass className="mb-6">
                  <CardContent className="p-6 text-center">
                    <div className="flex items-center justify-center gap-3 mb-4">
                      <AlertCircle className="w-5 h-5 text-amber-400" />
                      <p className="text-sm text-muted-foreground">
                        Ready to finalize? This will run the complete attainment pipeline
                        (Internal + External + Survey → Total Attainment).
                      </p>
                    </div>
                    <Button
                      variant="gradient"
                      size="lg"
                      onClick={handleFinalize}
                      loading={isFinalizing}
                      id="btn-finalize"
                    >
                      Finalize & Calculate Full Attainment
                      <ArrowRight className="w-5 h-5" />
                    </Button>
                  </CardContent>
                </Card>
              </>
            )}

            {/* Navigation */}
            <div className="flex items-center justify-between mt-6">
              <Button
                variant="outline"
                onClick={() => setCurrentStep((p) => Math.max(0, p - 1))}
                disabled={currentStep === 0}
                id="btn-prev-step"
              >
                <ChevronLeft className="w-4 h-4" />
                Previous
              </Button>

              <div className="flex items-center gap-3">
                {editedCells.size > 0 && (
                  <Button
                    variant="outline"
                    onClick={handleRecalculate}
                    loading={isRecalculating}
                    id="btn-recalculate"
                  >
                    <Calculator className="w-4 h-4" />
                    Recalculate
                  </Button>
                )}

                {currentStep < STEP_DEFS.length - 1 && (
                  <Button
                    variant="gradient"
                    onClick={() => setCurrentStep((p) => Math.min(STEP_DEFS.length - 1, p + 1))}
                    id="btn-next-step"
                  >
                    Next Step
                    <ChevronRight className="w-4 h-4" />
                  </Button>
                )}
              </div>
            </div>
          </motion.div>
        </AnimatePresence>
      </div>
    </div>
  );
}
