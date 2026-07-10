"use client";

import React, { useState, useEffect, useMemo } from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  BarChart3,
  Target,
  TrendingUp,
  CheckCircle,
  XCircle,
  Download,
  FileText,
  Upload,
  Award,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { DataTable } from "@/components/ui/DataTable";
import { CardSkeleton } from "@/components/ui/Loader";
import { COAttainmentChart } from "@/components/charts/COAttainmentChart";
import { PORadarChart } from "@/components/charts/PORadarChart";
import { AttainmentComparisonChart } from "@/components/charts/AttainmentComparisonChart";
import { useToast } from "@/components/ui/Toast";
import { EmptyState } from "@/components/ui/EmptyState";
import { getResults, downloadReport } from "@/lib/api";
import { useStore, CalculationData } from "@/lib/store";

// Demo data (fallback when no real data exists)
const demoSummary = { totalCOs: 6, attainedCOs: 4, avgAttainment: 62.5, targetMet: true };
const demoBarData = [
  { co: "CO1", cie: 72, see: 68, total: 70, target: 50, attained: true },
  { co: "CO2", cie: 65, see: 58, total: 62, target: 50, attained: true },
  { co: "CO3", cie: 45, see: 42, total: 44, target: 50, attained: false },
  { co: "CO4", cie: 78, see: 72, total: 75, target: 50, attained: true },
  { co: "CO5", cie: 38, see: 35, total: 37, target: 50, attained: false },
  { co: "CO6", cie: 82, see: 75, total: 79, target: 50, attained: true },
];
const demoRadarData = [
  { subject: "PO1", attainment: 2.4, target: 2.0 },
  { subject: "PO2", attainment: 1.8, target: 2.0 },
  { subject: "PO3", attainment: 2.1, target: 2.0 },
  { subject: "PO4", attainment: 1.5, target: 2.0 },
  { subject: "PO5", attainment: 2.8, target: 2.0 },
];
const demoComparisonData = [
  { co: "CO1", direct: 2.5, indirect: 2.1, total: 2.3 },
  { co: "CO2", direct: 2.0, indirect: 1.8, total: 1.9 },
  { co: "CO3", direct: 1.4, indirect: 1.6, total: 1.5 },
  { co: "CO4", direct: 2.8, indirect: 2.4, total: 2.6 },
  { co: "CO5", direct: 1.1, indirect: 1.3, total: 1.2 },
  { co: "CO6", direct: 2.9, indirect: 2.6, total: 2.8 },
];
const demoLevelsData = [
  { co: "CO1", cieLevel: 2, seeLevel: 2, directLevel: 2, surveyGrade: "Good", totalLevel: 2, status: "Attained" },
  { co: "CO2", cieLevel: 2, seeLevel: 2, directLevel: 2, surveyGrade: "Average", totalLevel: 2, status: "Attained" },
  { co: "CO3", cieLevel: 1, seeLevel: 1, directLevel: 1, surveyGrade: "Average", totalLevel: 1, status: "Not Attained" },
  { co: "CO4", cieLevel: 3, seeLevel: 2, directLevel: 3, surveyGrade: "Good", totalLevel: 3, status: "Attained" },
  { co: "CO5", cieLevel: 1, seeLevel: 1, directLevel: 1, surveyGrade: "Poor", totalLevel: 1, status: "Not Attained" },
  { co: "CO6", cieLevel: 3, seeLevel: 3, directLevel: 3, surveyGrade: "Excellent", totalLevel: 3, status: "Attained" },
];

// ─── Transform API data to chart data ────────────────────────

function transformData(data: CalculationData) {
  const coResults = data.attainment?.co_results || [];
  const poResults = data.attainment?.po_results || [];

  const attainedCount = coResults.filter((r) => r.attained === "YES").length;
  const avgLevel = coResults.length > 0
    ? parseFloat((coResults.reduce((s, r) => s + r.total_level, 0) / coResults.length).toFixed(1))
    : 0;

  const summary = {
    totalCOs: coResults.length,
    attainedCOs: attainedCount,
    avgAttainment: avgLevel,
    targetMet: attainedCount >= Math.ceil(coResults.length / 2),
  };

  const barData = coResults.map((r) => ({
    co: r.co_id,
    cie: parseFloat(r.cie_percentage.toFixed(1)),
    see: parseFloat(r.see_percentage.toFixed(1)),
    total: parseFloat(r.total_percentage.toFixed(1)),
    target: parseFloat((r.target_value * 33.33).toFixed(1)),
    attained: r.attained === "YES",
  }));

  const radarData = poResults.map((r) => ({
    subject: r.po_id,
    attainment: parseFloat(r.attainment_value.toFixed(2)),
    target: parseFloat(r.target_value.toFixed(2)),
  }));

  const comparisonData = coResults.map((r) => ({
    co: r.co_id,
    direct: parseFloat(r.direct_level.toFixed(2)),
    indirect: parseFloat(r.survey_grade.toFixed(2)),
    total: parseFloat(r.total_level.toFixed(2)),
  }));

  const gradeLabel = (g: number) => g >= 2.5 ? "Excellent" : g >= 2.0 ? "Good" : g >= 1.5 ? "Average" : "Poor";

  const levelsData = coResults.map((r) => ({
    co: r.co_id,
    cieLevel: r.cie_level,
    seeLevel: r.see_level,
    directLevel: parseFloat(r.direct_level.toFixed(2)),
    surveyGrade: gradeLabel(r.survey_grade),
    totalLevel: parseFloat(r.total_level.toFixed(2)),
    status: r.attained === "YES" ? "Attained" : "Not Attained",
  }));

  return { summary, barData, radarData, comparisonData, levelsData };
}

// ─── Column definitions ────────────────────────────────────

const levelColumns = [
  { key: "co", label: "Course Outcome", sortable: true },
  { key: "cieLevel", label: "CIE Level", sortable: true },
  { key: "seeLevel", label: "SEE Level", sortable: true },
  { key: "directLevel", label: "Direct Level", sortable: true },
  { key: "surveyGrade", label: "Survey Grade", sortable: true },
  { key: "totalLevel", label: "Total Level", sortable: true },
  { key: "status", label: "Status", sortable: true, colorCode: true },
];

const summaryCards = [
  { title: "Total COs", key: "totalCOs" as const, icon: BarChart3, color: "from-indigo-500 to-blue-500", shadow: "shadow-indigo-500/20" },
  { title: "Attained COs", key: "attainedCOs" as const, icon: CheckCircle, color: "from-emerald-500 to-teal-500", shadow: "shadow-emerald-500/20" },
  { title: "Avg Attainment", key: "avgAttainment" as const, icon: TrendingUp, color: "from-purple-500 to-violet-500", shadow: "shadow-purple-500/20", suffix: "" },
  { title: "Target Status", key: "targetMet" as const, icon: Target, color: "from-amber-500 to-orange-500", shadow: "shadow-amber-500/20", isBoolean: true },
];

// ─── Component ─────────────────────────────────────────────

export default function DashboardPage() {
  const { addToast } = useToast();
  const { calculationData, setResults } = useStore();
  const [loading, setLoading] = useState(true);
  const [isDemo, setIsDemo] = useState(true);
  const [reportFilename, setReportFilename] = useState<string | null>(null);

  // Try to load real data from store or API
  useEffect(() => {
    const fetchData = async () => {
      // Check store first
      if (calculationData?.attainment?.co_results?.length) {
        setIsDemo(false);
        setReportFilename(calculationData.report_filename || null);
        setLoading(false);
        return;
      }

      // Try API
      try {
        const response = await getResults();
        if (response.data?.status === "ok" && response.data?.data) {
          setResults(response.data.data);
          setIsDemo(false);
          setReportFilename(response.data.data.report_filename || null);
        } else {
          setIsDemo(true);
        }
      } catch {
        setIsDemo(true);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [calculationData, setResults]);

  // Compute display data
  const { summary, barData, radarData, comparisonData, levelsData } = useMemo(() => {
    if (!isDemo && calculationData?.attainment?.co_results?.length) {
      return transformData(calculationData);
    }
    return {
      summary: demoSummary,
      barData: demoBarData,
      radarData: demoRadarData,
      comparisonData: demoComparisonData,
      levelsData: demoLevelsData,
    };
  }, [isDemo, calculationData]);

  const handleDownload = async () => {
    try {
      const fname = reportFilename || undefined;
      const response = await downloadReport(fname);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.download = reportFilename || "CO-PO_Attainment_Report.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      addToast("Report downloaded successfully!", "success");
    } catch {
      addToast("Download unavailable — run calculations first", "warning");
    }
  };

  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          {Array.from({ length: 4 }).map((_, i) => (
            <CardSkeleton key={i} />
          ))}
        </div>
      </div>
    );
  }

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
            <h1 className="text-4xl font-bold" id="dashboard-title">Dashboard</h1>
            <p className="text-muted-foreground mt-1">
              CO-PO Attainment Overview & Analytics
            </p>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/upload">
              <Button variant="outline" id="btn-new-upload">
                <Upload className="w-4 h-4" />
                New Upload
              </Button>
            </Link>
            <Button variant="gradient" onClick={handleDownload} id="btn-download-report">
              <Download className="w-4 h-4" />
              Download Report
            </Button>
          </div>
        </motion.div>

        {/* Demo Mode Banner */}
        {isDemo && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="mb-6 flex items-center gap-3 px-4 py-3 rounded-xl bg-amber-500/10 border border-amber-500/20"
          >
            <AlertCircle className="w-5 h-5 text-amber-400 flex-shrink-0" />
            <p className="text-sm text-amber-200">
              <strong>Demo Mode</strong> — Showing sample data. Upload a workbook to see your real attainment results.
            </p>
            <Link href="/upload" className="ml-auto">
              <Button variant="outline" size="sm">Upload Now</Button>
            </Link>
          </motion.div>
        )}

        {/* Summary Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 mb-8" id="summary-cards">
          {summaryCards.map((card, index) => {
            const Icon = card.icon;
            const value = summary[card.key];

            return (
              <motion.div
                key={card.title}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.1 }}
              >
                <Card glass hover id={`summary-${card.key}`}>
                  <CardContent className="p-6">
                    <div className="flex items-center justify-between mb-4">
                      <span className="text-sm font-medium text-muted-foreground">
                        {card.title}
                      </span>
                      <div
                        className={`w-10 h-10 rounded-xl bg-gradient-to-br ${card.color} flex items-center justify-center shadow-lg ${card.shadow}`}
                      >
                        <Icon className="w-5 h-5 text-white" />
                      </div>
                    </div>
                    <div className="flex items-end gap-2">
                      {card.isBoolean ? (
                        <div className="flex items-center gap-2">
                          {value ? (
                            <>
                              <CheckCircle className="w-6 h-6 text-emerald-400" />
                              <span className="text-2xl font-bold text-emerald-400">Met</span>
                            </>
                          ) : (
                            <>
                              <XCircle className="w-6 h-6 text-red-400" />
                              <span className="text-2xl font-bold text-red-400">Not Met</span>
                            </>
                          )}
                        </div>
                      ) : (
                        <span className="text-3xl font-bold">
                          {String(value)}
                          {card.suffix || ""}
                        </span>
                      )}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>

        {/* Charts Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8 mb-8">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
            <Card glass id="chart-co-attainment">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-primary" />
                  CO Attainment (%)
                </CardTitle>
              </CardHeader>
              <CardContent>
                <COAttainmentChart data={barData} />
              </CardContent>
            </Card>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }}>
            <Card glass id="chart-po-radar">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="w-5 h-5 text-primary" />
                  PO/PSO Radar
                </CardTitle>
              </CardHeader>
              <CardContent>
                <PORadarChart data={radarData} />
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Comparison Chart */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.5 }} className="mb-8">
          <Card glass id="chart-comparison">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Award className="w-5 h-5 text-primary" />
                Direct vs Indirect Attainment
              </CardTitle>
            </CardHeader>
            <CardContent>
              <AttainmentComparisonChart data={comparisonData} />
            </CardContent>
          </Card>
        </motion.div>

        {/* Attainment Levels Table */}
        <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }} className="mb-8">
          <Card glass id="attainment-levels-table">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  <FileText className="w-5 h-5 text-primary" />
                  Attainment Levels
                </CardTitle>
                <Badge variant="gradient">
                  {summary.attainedCOs}/{summary.totalCOs} Attained
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <DataTable columns={levelColumns} data={levelsData} id="levels-table" />
            </CardContent>
          </Card>
        </motion.div>

        {/* Quick Actions */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="flex flex-wrap items-center justify-center gap-4"
        >
          <Link href="/results">
            <Button variant="outline" size="lg" id="btn-view-details">
              <FileText className="w-4 h-4" />
              View Detailed Results
            </Button>
          </Link>
          <Link href="/mapping">
            <Button variant="outline" size="lg" id="btn-edit-mapping">
              <Target className="w-4 h-4" />
              Edit CO-PO Mapping
            </Button>
          </Link>
        </motion.div>
      </div>
    </div>
  );
}
