"use client";

import React, { useState, useEffect, useMemo } from "react";
import { motion } from "framer-motion";
import {
  Download,
  BookOpen,
  GraduationCap,
  ClipboardList,
  Calculator,
  Target,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/Tabs";
import { DataTable } from "@/components/ui/DataTable";
import { TableSkeleton } from "@/components/ui/Loader";
import { EmptyState } from "@/components/ui/EmptyState";
import { useToast } from "@/components/ui/Toast";
import { getResults, downloadReport } from "@/lib/api";
import { useStore, CalculationData } from "@/lib/store";

// Demo data for fallback
const demoInternalData = [
  { sno: 1, roll: "15491A0201", name: "Student 1", mid1: 16, mid2: 18, pctCal: 18, assign: 10, final: 28 },
  { sno: 2, roll: "15491A0202", name: "Student 2", mid1: 23, mid2: 20, pctCal: 22, assign: 10, final: 33 },
];
const demoExternalData = [
  { co: "CO1", maxMarks: 14, avgMarks: 9.5, pct: 67.9, attainment: "YES" },
  { co: "CO2", maxMarks: 11, avgMarks: 5.2, pct: 47.3, attainment: "NO" },
];
const demoSurveyData = [
  { co: "C126.1", sa: 39, a: 43, n: 5, d: 3, sd: 0, total: 90, grade: 2.59, pct: 86.33 },
];
const demoAttainmentData = [
  { co: "CO1", ciePct: 89.2, cieLvl: 3, seePct: 91.4, seeLvl: 3, directPct: 90.5, directLvl: 3, survey: 2.59, totalLvl: 2.92, target: 2.1, status: "Attained" },
];
const demoPOData = [
  { po: "PO1", mappingAvg: 3.0, weightage: 1.0, attainment: 2.35067, target: 2.1, met: "YES" },
];

// Transform real data into table format
function buildInternalRows(data: CalculationData) {
  if (!data.internal?.students?.length) return null;
  return data.internal.students.map((s) => ({
    sno: s.sno,
    roll: s.roll_no,
    name: s.name || "N/A",
    mid1: s.mid1_total,
    mid2: s.mid2_total,
    pctCal: s.percent_cal,
    assign: s.assignment_total,
    final: s.final_internal,
  }));
}

function buildExternalRows(data: CalculationData) {
  if (!data.external?.students?.length) return null;
  const coKeys = Object.keys(data.external.students[0]?.co_marks || {});
  return coKeys.map((co) => {
    const vals = data.external!.students.map((s) => s.co_marks[co] || 0);
    const maxMark = data.external!.co_max_marks?.[co] || Math.max(...vals);
    const avg = vals.reduce((a, b) => a + b, 0) / vals.length;
    const pct = data.external!.co_assessment_pct?.[co] || (maxMark > 0 ? (avg / maxMark) * 100 : 0);
    return {
      co,
      maxMarks: maxMark,
      avgMarks: parseFloat(avg.toFixed(1)),
      pct: parseFloat(pct.toFixed(1)),
      attainment: (data.external!.co_see_levels?.[co] || 0) >= 1 ? "YES" : "NO",
    };
  });
}

function buildSurveyRows(data: CalculationData) {
  if (!data.survey?.responses?.length) return null;
  return data.survey.responses.map((r) => ({
    co: r.co_id,
    sa: r.strongly_agree,
    a: r.agree,
    n: r.neutral,
    d: r.disagree,
    sd: r.strongly_disagree,
    total: r.total_responses,
    grade: r.grade,
    pct: parseFloat(r.percentage.toFixed(2)),
  }));
}

function buildAttainmentRows(data: CalculationData) {
  if (!data.attainment?.co_results?.length) return null;
  return data.attainment.co_results.map((r) => ({
    co: r.co_id,
    ciePct: parseFloat(r.cie_percentage.toFixed(1)),
    cieLvl: r.cie_level,
    seePct: parseFloat(r.see_percentage.toFixed(1)),
    seeLvl: r.see_level,
    directPct: parseFloat(r.direct_percentage.toFixed(1)),
    directLvl: parseFloat(r.direct_level.toFixed(2)),
    survey: parseFloat(r.survey_grade.toFixed(2)),
    totalLvl: parseFloat(r.total_level.toFixed(2)),
    target: parseFloat(r.target_value.toFixed(2)),
    status: r.attained === "YES" ? "Attained" : "Not Attained",
  }));
}

function buildPORows(data: CalculationData) {
  if (!data.attainment?.po_results?.length) return null;
  return data.attainment.po_results.map((r) => ({
    po: r.po_id,
    mappingAvg: parseFloat(r.mapping_avg.toFixed(5)),
    weightage: parseFloat((r.po_weightage ?? r.mapping_avg / 3.0).toFixed(5)),
    attainment: parseFloat(r.attainment_value.toFixed(5)),
    target: parseFloat(r.target_value.toFixed(5)),
    met: r.target_met,
  }));
}

// Column definitions
const internalCols = [
  { key: "sno", label: "S.No", sortable: true },
  { key: "roll", label: "Roll No", sortable: true },
  { key: "name", label: "Name", sortable: true },
  { key: "mid1", label: "MID-I Total", sortable: true },
  { key: "mid2", label: "MID-II Total", sortable: true },
  { key: "pctCal", label: "Percent Cal", sortable: true },
  { key: "assign", label: "Assignment", sortable: true },
  { key: "final", label: "Final Internal", sortable: true },
];
const externalCols = [
  { key: "co", label: "CO", sortable: true },
  { key: "maxMarks", label: "Max Marks", sortable: true },
  { key: "avgMarks", label: "Avg Marks", sortable: true },
  { key: "pct", label: "%", sortable: true },
  { key: "attainment", label: "Attainment", sortable: true, colorCode: true },
];
const surveyCols = [
  { key: "co", label: "CO", sortable: true },
  { key: "sa", label: "5 (SA)", sortable: true },
  { key: "a", label: "4 (A)", sortable: true },
  { key: "n", label: "3 (N)", sortable: true },
  { key: "d", label: "2 (D)", sortable: true },
  { key: "sd", label: "1 (SD)", sortable: true },
  { key: "total", label: "Total", sortable: true },
  { key: "grade", label: "GRADE", sortable: true },
  { key: "pct", label: "% age", sortable: true },
];
const attainmentCols = [
  { key: "co", label: "CO", sortable: true },
  { key: "ciePct", label: "CIE %", sortable: true },
  { key: "cieLvl", label: "CIE Level", sortable: true },
  { key: "seePct", label: "SEE %", sortable: true },
  { key: "seeLvl", label: "SEE Level", sortable: true },
  { key: "directPct", label: "Direct %", sortable: true },
  { key: "directLvl", label: "Direct Level", sortable: true },
  { key: "survey", label: "Survey Grade", sortable: true },
  { key: "totalLvl", label: "Total Level", sortable: true },
  { key: "target", label: "Target", sortable: true },
  { key: "status", label: "Status", sortable: true, colorCode: true },
];
const poCols = [
  { key: "po", label: "PO/PSO", sortable: true },
  { key: "mappingAvg", label: "PO Avg", sortable: true },
  { key: "weightage", label: "Weightage", sortable: true },
  { key: "target", label: "Target", sortable: true },
  { key: "attainment", label: "Attainment", sortable: true },
  { key: "met", label: "Met?", sortable: true, colorCode: true },
];

const tabs = [
  { value: "internal", label: "Internal Evaluation", icon: BookOpen },
  { value: "external", label: "External Evaluation", icon: GraduationCap },
  { value: "survey", label: "Course End Survey", icon: ClipboardList },
  { value: "total", label: "Total Attainment", icon: Calculator },
  { value: "poPso", label: "PO/PSO Attainment", icon: Target },
];

export default function ResultsPage() {
  const { addToast } = useToast();
  const { calculationData, setResults } = useStore();
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(true);
  const [reportFilename, setReportFilename] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      if (calculationData?.attainment?.co_results?.length) {
        setIsDemo(false);
        setReportFilename(calculationData.report_filename || null);
        setLoading(false);
        return;
      }
      try {
        const response = await getResults();
        if (response.data?.status === "ok" && response.data?.data) {
          setResults(response.data.data);
          setIsDemo(false);
          setReportFilename(response.data.data.report_filename || null);
        }
      } catch {
        // Use demo data
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [calculationData, setResults]);

  // Build table data from real or demo sources
  const internalRows = useMemo(() => {
    if (!isDemo && calculationData) return buildInternalRows(calculationData) || demoInternalData;
    return demoInternalData;
  }, [isDemo, calculationData]);

  const externalRows = useMemo(() => {
    if (!isDemo && calculationData) return buildExternalRows(calculationData) || demoExternalData;
    return demoExternalData;
  }, [isDemo, calculationData]);

  const surveyRows = useMemo(() => {
    if (!isDemo && calculationData) return buildSurveyRows(calculationData) || demoSurveyData;
    return demoSurveyData;
  }, [isDemo, calculationData]);

  const attainmentRows = useMemo(() => {
    if (!isDemo && calculationData) return buildAttainmentRows(calculationData) || demoAttainmentData;
    return demoAttainmentData;
  }, [isDemo, calculationData]);

  const poRows = useMemo(() => {
    if (!isDemo && calculationData) return buildPORows(calculationData) || demoPOData;
    return demoPOData;
  }, [isDemo, calculationData]);

  const handleFullDownload = async () => {
    try {
      const response = await downloadReport(reportFilename || undefined);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.download = reportFilename || "CO-PO_Full_Report.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      addToast("Full report downloaded!", "success");
    } catch {
      addToast("Download unavailable -- run calculations first", "warning");
    }
  };

  return (
    <div className="relative min-h-screen">
      <div className="absolute inset-0 gradient-mesh pointer-events-none opacity-30" />

      <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-8"
        >
          <div>
            <h1 className="text-4xl font-bold" id="results-title">
              Detailed Results
            </h1>
            <p className="text-muted-foreground mt-1">
              View and download individual sections of the attainment report
            </p>
          </div>
          <Button variant="gradient" onClick={handleFullDownload} id="btn-full-download">
            <Download className="w-4 h-4" />
            Download Full Report
          </Button>
        </motion.div>

        {/* Demo Mode Banner */}
        {isDemo && !loading && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6 flex items-center gap-3 px-4 py-3 rounded-xl bg-amber-500/10 border border-amber-500/20"
          >
            <AlertCircle className="w-5 h-5 text-amber-400 flex-shrink-0" />
            <p className="text-sm text-amber-200">
              <strong>Demo Mode</strong> -- Showing sample data. Upload a workbook to see real results.
            </p>
          </motion.div>
        )}

        {loading ? (
          <TableSkeleton rows={8} cols={8} />
        ) : (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <Card glass id="results-card">
              <CardContent className="p-6">
                <Tabs defaultValue="internal" id="results-tabs">
                  <TabsList className="flex-wrap">
                    {tabs.map((tab) => {
                      const Icon = tab.icon;
                      return (
                        <TabsTrigger key={tab.value} value={tab.value} id={`tab-${tab.value}`}>
                          <Icon className="w-4 h-4 mr-2" />
                          <span className="hidden sm:inline">{tab.label}</span>
                          <span className="sm:hidden">{tab.label.split(" ")[0]}</span>
                        </TabsTrigger>
                      );
                    })}
                  </TabsList>

                  <TabsContent value="internal">
                    <DataTable columns={internalCols} data={internalRows} title="Internal Evaluation Marks" id="table-internal" />
                  </TabsContent>

                  <TabsContent value="external">
                    <DataTable columns={externalCols} data={externalRows} title="External Evaluation Results" id="table-external" />
                  </TabsContent>

                  <TabsContent value="survey">
                    <DataTable columns={surveyCols} data={surveyRows} title="Course End Survey Results" id="table-survey" />
                  </TabsContent>

                  <TabsContent value="total">
                    <DataTable columns={attainmentCols} data={attainmentRows} title="Total Attainment Overview" id="table-total" />
                  </TabsContent>

                  <TabsContent value="poPso">
                    <DataTable columns={poCols} data={poRows} title="PO/PSO Attainment" id="table-popso" />
                  </TabsContent>
                </Tabs>
              </CardContent>
            </Card>
          </motion.div>
        )}
      </div>
    </div>
  );
}
