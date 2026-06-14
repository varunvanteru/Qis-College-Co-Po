"use client";

import React, { useState, useEffect, useMemo } from "react";
import { motion } from "framer-motion";
import {
  Download,
  BookOpen,
  GraduationCap,
  ClipboardList,
  Calculator,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/Tabs";
import { TableSkeleton } from "@/components/ui/Loader";
import { useToast } from "@/components/ui/Toast";
import { getResults, downloadReport } from "@/lib/api";
import { useStore, CalculationData, Table4Result, Table5Result, TotalAttainmentResult, POResult } from "@/lib/store";

/* ────────────────────────────────────────────────────────────────
   Reusable Faculty Table Component
   ──────────────────────────────────────────────────────────────── */

function FacultyTable({
  title,
  headers,
  rows,
  id,
  headerColor = "bg-rose-900/40",
  highlightLast = false,
}: {
  title?: string;
  headers: string[];
  rows: (string | number)[][];
  id?: string;
  headerColor?: string;
  highlightLast?: boolean;
}) {
  return (
    <div className="mb-6" id={id}>
      {title && (
        <h3 className="text-sm font-semibold text-white/80 mb-2 px-1">{title}</h3>
      )}
      <div className="overflow-x-auto rounded-lg border border-white/10">
        <table className="w-full text-sm">
          <thead>
            <tr className={headerColor}>
              {headers.map((h, i) => (
                <th
                  key={i}
                  className="px-3 py-2 text-left font-semibold text-white/90 border-r border-white/10 last:border-r-0 whitespace-nowrap"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, ri) => {
              const isLast = ri === rows.length - 1 && highlightLast;
              return (
                <tr
                  key={ri}
                  className={`border-t border-white/5 ${isLast ? "bg-white/10 font-semibold" : ri % 2 === 0 ? "bg-white/[0.02]" : ""}`}
                >
                  {row.map((cell, ci) => {
                    let cellClass = "px-3 py-1.5 border-r border-white/5 last:border-r-0 whitespace-nowrap ";
                    // Color-code YES/NO and Attained
                    const cellStr = String(cell);
                    if (cellStr === "YES" || cellStr === "Attained") cellClass += "text-emerald-400 font-semibold";
                    else if (cellStr === "NO" || cellStr === "Not Attained") cellClass += "text-red-400 font-semibold";
                    else cellClass += "text-white/70";
                    return <td key={ci} className={cellClass}>{cell}</td>;
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   Table 4: CO-PO Mapping with Levels
   ──────────────────────────────────────────────────────────────── */

function Table4Component({ table4 }: { table4: Table4Result }) {
  const poDisplay = table4.po_ids.filter(
    (p) => Object.values(table4.mapping).some((m) => (m[p] || 0) > 0)
  );
  const headers = ["CO No.", ...poDisplay, "CO Average"];

  const rows: (string | number)[][] = [];
  for (const co of table4.co_ids) {
    const row: (string | number)[] = [co];
    for (const po of poDisplay) {
      const val = table4.mapping[co]?.[po];
      row.push(val && val > 0 ? val.toFixed(2) : "");
    }
    row.push((table4.co_averages[co] || 0).toFixed(2));
    rows.push(row);
  }

  // AVG row
  const avgRow: (string | number)[] = ["AVG"];
  for (const po of poDisplay) {
    avgRow.push((table4.po_averages[po] || 0).toFixed(2));
  }
  avgRow.push(table4.course_avg.toFixed(2));
  rows.push(avgRow);

  // WEIGHTAGE row
  const wtRow: (string | number)[] = ["WEIGHTAGE"];
  for (const po of poDisplay) {
    wtRow.push((table4.po_weightages[po] || 0).toFixed(2));
  }
  wtRow.push("");
  rows.push(wtRow);

  // Course Target
  const targetRow: (string | number)[] = ["Course Target (70%)"];
  for (const po of poDisplay) {
    targetRow.push("");
  }
  targetRow.push(table4.course_target.toFixed(2));
  rows.push(targetRow);

  return (
    <FacultyTable
      title="Map the Course Outcome LEVEL with the Program Outcomes(POs) and Program Specific Outcomes(PSOs)"
      headers={headers}
      rows={rows}
      id="table4"
      headerColor="bg-rose-800/50"
      highlightLast
    />
  );
}

/* ────────────────────────────────────────────────────────────────
   Table 5: CO-Question Mapping with CO Avg, Level, Attainment
   ──────────────────────────────────────────────────────────────── */

function Table5Component({ table5, evalType }: { table5: Table5Result; evalType: string }) {
  const headers = evalType === "internal"
    ? ["CO No.", "Sub Avg", "Obj Avg", "Asg Avg", "CO Avg", "CO Level", "Attainment"]
    : ["CO No.", "CO Avg", "CO Level", "Attainment"];

  const rows: (string | number)[][] = table5.co_results.map((cr) => {
    if (evalType === "internal") {
      return [
        cr.co_id,
        cr.sub_avg != null ? cr.sub_avg.toFixed(2) : "—",
        cr.obj_avg != null ? cr.obj_avg.toFixed(2) : "—",
        cr.asg_avg != null ? cr.asg_avg.toFixed(2) : "—",
        cr.co_avg.toFixed(2),
        cr.co_level,
        cr.attainment,
      ];
    }
    return [cr.co_id, cr.co_avg.toFixed(2), cr.co_level, cr.attainment];
  });

  // CO Avg summary row
  const coAvgRow: (string | number)[] = ["CO No."];
  if (evalType === "internal") coAvgRow.push("", "", "");
  coAvgRow.push("CO Avg", "", "");
  rows.push(["", "", "", "", "", "", ""]); // spacer

  return (
    <FacultyTable
      title="Map the COs with Questions by marking 1 (CO Avg / Level / Attainment)"
      headers={headers}
      rows={rows}
      id={`table5-${evalType}`}
      headerColor="bg-blue-800/40"
    />
  );
}

/* ────────────────────────────────────────────────────────────────
   Total Attainment Tab Content
   ──────────────────────────────────────────────────────────────── */

function TotalAttainmentTab({ data }: { data: TotalAttainmentResult }) {
  // 1. Direct Attainment %
  const directPctHeaders = ["CO No.", "CIE", "SEE", "Total"];
  const directPctRows = data.direct_pct.map((r) => [r.co_id, r.cie.toFixed(2), r.see.toFixed(2), r.total.toFixed(2)]);
  directPctRows.push(["Average", data.direct_pct_avg.cie.toFixed(2), data.direct_pct_avg.see.toFixed(2), data.direct_pct_avg.total.toFixed(2)]);

  // 2. Indirect Attainment %
  const indirectPctHeaders = ["CO No.", "Course End Survey"];
  const indirectPctRows = data.indirect_pct.map((r) => [r.co_id, r.survey_pct.toFixed(2)]);
  indirectPctRows.push(["Average", (data.indirect_pct_avg || 0).toFixed(2)]);

  // 3. Total Attainment %
  const totalPctHeaders = ["CO No.", "Direct", "Indirect", "Total"];
  const totalPctRows = data.total_pct.map((r) => [r.co_id, r.direct.toFixed(2), r.indirect.toFixed(2), r.total.toFixed(2)]);
  const ta = data.total_pct_avg;
  totalPctRows.push(["Average", ta.direct.toFixed(2), ta.indirect.toFixed(2), ta.total.toFixed(2)]);

  // 4. Course Attainment % Analysis
  const courseAttPctHeaders = ["CO No.", "CO Average", "CO Target", "Attained", "Target Achieved"];
  const courseAttPctRows = data.course_att_pct_analysis.map((r) => [
    r.co_id, r.co_average.toFixed(0), r.co_target.toFixed(0), r.attained.toFixed(2), r.target_achieved,
  ]);

  // 5. Direct Attainment Levels
  const directLvlHeaders = ["CO No.", "CIE", "SEE", "Total"];
  const directLvlRows = data.direct_levels.map((r) => [r.co_id, r.cie, r.see, r.total]);
  directLvlRows.push(["Average", data.direct_levels_avg.cie, data.direct_levels_avg.see, data.direct_levels_avg.total]);

  // 6. Indirect Attainment Levels
  const indirectLvlHeaders = ["CO No.", "Survey Grade"];
  const indirectLvlRows = data.indirect_levels.map((r) => [r.co_id, r.survey_grade.toFixed(2)]);
  indirectLvlRows.push(["Average", (data.indirect_levels_avg || 0).toFixed(2)]);

  // 7. Total Attainment Levels
  const totalLvlHeaders = ["CO No.", "Direct", "Indirect", "Total"];
  const totalLvlRows = data.total_levels.map((r) => [r.co_id, r.direct, r.indirect, r.total.toFixed(3)]);
  const tla = data.total_levels_avg;
  totalLvlRows.push(["Average", tla.direct, tla.indirect, tla.total.toFixed(3)]);

  // 8. Course Attainment Levels Analysis
  const courseAttLvlHeaders = ["CO No.", "CO Avg", "CO Target", "Attained", "Target Achieved"];
  const courseAttLvlRows = data.course_att_levels_analysis.map((r) => [
    r.co_id, r.co_avg.toFixed(2), r.co_target.toFixed(2), r.attained.toFixed(3), r.target_achieved,
  ]);

  return (
    <div className="space-y-4">
      {/* Header */}
      <div className="px-2 py-3 rounded-lg bg-white/5 border border-white/10">
        <p className="text-xs text-white/50">
          CO target set = 70% of (CO average obtained during mapping of CO Vs PO & PSO)
        </p>
        <p className="text-xs text-white/50">
          Total Marks % = CIE (40%) + SEE (60%) &nbsp;|&nbsp; Total Attainment = Direct (80%) + Indirect (20%)
        </p>
      </div>

      {/* Row 1: Four tables side by side */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <FacultyTable title="Direct Attainment %" headers={directPctHeaders} rows={directPctRows} headerColor="bg-green-800/50" highlightLast id="ta-direct-pct" />
        <FacultyTable title="Indirect Attainment %" headers={indirectPctHeaders} rows={indirectPctRows} headerColor="bg-amber-800/50" highlightLast id="ta-indirect-pct" />
        <FacultyTable title="Total Attainment %" headers={totalPctHeaders} rows={totalPctRows} headerColor="bg-red-800/50" highlightLast id="ta-total-pct" />
        <FacultyTable title="Course Attainment % Analysis" headers={courseAttPctHeaders} rows={courseAttPctRows} headerColor="bg-purple-800/50" id="ta-course-att-pct" />
      </div>

      {/* Row 2: Four tables side by side (Levels) */}
      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <FacultyTable title="Direct Attainment Levels" headers={directLvlHeaders} rows={directLvlRows} headerColor="bg-green-800/50" highlightLast id="ta-direct-lvl" />
        <FacultyTable title="Indirect Attainment" headers={indirectLvlHeaders} rows={indirectLvlRows} headerColor="bg-amber-800/50" highlightLast id="ta-indirect-lvl" />
        <FacultyTable title="Total Attainment Levels" headers={totalLvlHeaders} rows={totalLvlRows} headerColor="bg-red-800/50" highlightLast id="ta-total-lvl" />
        <FacultyTable title="Course Attainment Levels Analysis" headers={courseAttLvlHeaders} rows={courseAttLvlRows} headerColor="bg-purple-800/50" id="ta-course-att-lvl" />
      </div>

      {/* PO/PSO Contribution Table */}
      {data.po_results && data.po_results.length > 0 && (
        <FacultyTable
          title="Course Contribution towards POs and PSOs Attainment"
          headers={["PO/PSO", "PO Avg", "PO Weightage", "PO Target", "PO Attainment", "Target Achieved"]}
          rows={data.po_results.map((r) => [
            r.po_id,
            r.mapping_avg.toFixed(2),
            r.po_weightage.toFixed(5),
            r.target_value.toFixed(2),
            r.attainment_value.toFixed(5),
            r.target_met,
          ])}
          headerColor="bg-cyan-800/50"
          id="ta-po-contribution"
        />
      )}
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   Survey Tab
   ──────────────────────────────────────────────────────────────── */

function SurveyTab({ data }: { data: CalculationData }) {
  if (!data.survey?.responses?.length) {
    return <p className="text-white/50 py-8 text-center">No survey data available.</p>;
  }
  const headers = ["CO No.", "5 (SA)", "4 (A)", "3 (N)", "2 (D)", "1 (SD)", "Total", "GRADE", "% age"];
  const rows = data.survey.responses.map((r) => [
    r.co_id,
    r.strongly_agree,
    r.agree,
    r.neutral,
    r.disagree,
    r.strongly_disagree,
    r.total_responses,
    r.grade.toFixed(2),
    r.percentage.toFixed(2),
  ]);
  return (
    <FacultyTable
      title="Course End Survey Results"
      headers={headers}
      rows={rows}
      headerColor="bg-indigo-800/50"
      id="table-survey"
    />
  );
}

/* ────────────────────────────────────────────────────────────────
   Main Results Page
   ──────────────────────────────────────────────────────────────── */

const tabs = [
  { value: "internal", label: "Internal Evaluation", icon: BookOpen },
  { value: "external", label: "External Evaluation", icon: GraduationCap },
  { value: "survey", label: "Course End Survey", icon: ClipboardList },
  { value: "total", label: "Total Attainment %", icon: Calculator },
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
        // Use demo mode
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [calculationData, setResults]);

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
      addToast("Download unavailable — run calculations first", "warning");
    }
  };

  const data = calculationData;

  return (
    <div className="relative min-h-screen">
      <div className="absolute inset-0 gradient-mesh pointer-events-none opacity-30" />
      <div className="relative max-w-[95rem] mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-8"
        >
          <div>
            <h1 className="text-4xl font-bold" id="results-title">
              CO-PO Attainment Report
            </h1>
            <p className="text-muted-foreground mt-1">
              Faculty-accurate results matching the workbook layout
            </p>
          </div>
          <Button variant="gradient" onClick={handleFullDownload} id="btn-full-download">
            <Download className="w-4 h-4" />
            Download Excel Report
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
              <strong>Demo Mode</strong> — Upload a workbook and run calculations to see real results.
            </p>
          </motion.div>
        )}

        {loading ? (
          <TableSkeleton rows={8} cols={8} />
        ) : !isDemo && data ? (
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

                  {/* Internal Evaluation Tab */}
                  <TabsContent value="internal">
                    <div className="space-y-6 mt-4">
                      {data.internal_eval?.table5 && (
                        <Table5Component table5={data.internal_eval.table5} evalType="internal" />
                      )}
                      {data.internal_eval?.table4 && (
                        <Table4Component table4={data.internal_eval.table4} />
                      )}
                    </div>
                  </TabsContent>

                  {/* External Evaluation Tab */}
                  <TabsContent value="external">
                    <div className="space-y-6 mt-4">
                      {data.external_eval?.table5 && (
                        <Table5Component table5={data.external_eval.table5} evalType="external" />
                      )}
                      {data.external_eval?.table4 && (
                        <Table4Component table4={data.external_eval.table4} />
                      )}
                    </div>
                  </TabsContent>

                  {/* Survey Tab */}
                  <TabsContent value="survey">
                    <div className="mt-4">
                      <SurveyTab data={data} />
                    </div>
                  </TabsContent>

                  {/* Total Attainment % Tab */}
                  <TabsContent value="total">
                    <div className="mt-4">
                      {data.total_attainment ? (
                        <TotalAttainmentTab data={data.total_attainment} />
                      ) : (
                        <p className="text-white/50 py-8 text-center">No total attainment data available.</p>
                      )}
                    </div>
                  </TabsContent>
                </Tabs>
              </CardContent>
            </Card>
          </motion.div>
        ) : (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="text-center py-16"
          >
            <div className="mx-auto w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mb-4">
              <Calculator className="w-8 h-8 text-white/30" />
            </div>
            <h2 className="text-xl font-semibold text-white/70 mb-2">No Results Yet</h2>
            <p className="text-white/40">Upload a workbook and run calculations to see the attainment report.</p>
          </motion.div>
        )}
      </div>
    </div>
  );
}
