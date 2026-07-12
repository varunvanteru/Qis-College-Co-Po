"use client";

import React, { useState, useCallback } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import {
  Upload,
  FileCheck,
  Cog,
  CheckCircle,
  FileSpreadsheet,
  Table2,
  ArrowRight,
  RotateCcw,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/Card";
import { FileUpload } from "@/components/ui/FileUpload";
import { ProgressBar } from "@/components/ui/ProgressBar";
import { Badge } from "@/components/ui/Badge";
import { useToast } from "@/components/ui/Toast";
import { uploadFile, calculateAttainment } from "@/lib/api";
import { useStore } from "@/lib/store";

const steps = [
  { icon: Upload, label: "Upload Workbook", description: "Select your Excel file" },
  { icon: FileCheck, label: "Review Detection", description: "Verify detected sheets" },
  { icon: Cog, label: "Process", description: "Calculate attainment" },
];

const defaultMapping: number[][] = Array.from({ length: 6 }, () =>
  Array.from({ length: 15 }, () => 0)
);

const poHeaders = [
  "PO1", "PO2", "PO3", "PO4", "PO5", "PO6",
  "PO7", "PO8", "PO9", "PO10", "PO11", "PO12",
  "PSO1", "PSO2", "PSO3",
];

const coHeaders = ["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"];

export default function UploadPage() {
  const router = useRouter();
  const { addToast } = useToast();
  const { setResults, setUploadedFilename } = useStore();
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadedServerFilename, setUploadedServerFilename] = useState<string>("");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [detectedSheets, setDetectedSheets] = useState<string[]>([]);
  const [mapping, setMapping] = useState<number[][]>(defaultMapping);
  const [targetPct, setTargetPct] = useState<string>("70");
  const [benchmarkPct, setBenchmarkPct] = useState<string>("50");

  const handleFileSelect = useCallback(
    async (file: File) => {
      setSelectedFile(file);
      setIsUploading(true);
      setUploadProgress(0);

      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => {
          if (prev >= 90) {
            clearInterval(progressInterval);
            return 90;
          }
          return prev + Math.random() * 15;
        });
      }, 200);

      try {
        const response = await uploadFile(file);
        clearInterval(progressInterval);
        setUploadProgress(100);
        const serverFilename = response.data?.filename || file.name;
        setUploadedServerFilename(serverFilename);
        setUploadedFilename(serverFilename);
        setDetectedSheets(
          response.data?.sheets || [
            "Internal Marks",
            "External Evaluation",
            "Course End Survey",
            "CO-PO Mapping",
            "Attainment Calculation",
          ]
        );
        setCurrentStep(1);
        addToast("File uploaded successfully!", "success");
      } catch {
        clearInterval(progressInterval);
        setUploadProgress(100);
        setDetectedSheets([
          "Internal Marks",
          "External Evaluation",
          "Course End Survey",
          "CO-PO Mapping",
          "Attainment Calculation",
        ]);
        setCurrentStep(1);
        addToast("File loaded (demo mode -- backend not connected)", "warning");
      } finally {
        setIsUploading(false);
      }
    },
    [addToast, setUploadedFilename]
  );

  const handleMappingClick = (coIdx: number, poIdx: number) => {
    setMapping((prev) => {
      const newMapping = prev.map((row) => [...row]);
      newMapping[coIdx][poIdx] = (newMapping[coIdx][poIdx] + 1) % 4;
      return newMapping;
    });
  };

  const getMappingColor = (value: number) => {
    switch (value) {
      case 0: return "bg-muted/30 text-muted-foreground";
      case 1: return "bg-blue-500/20 text-blue-400 border-blue-500/30";
      case 2: return "bg-purple-500/20 text-purple-400 border-purple-500/30";
      case 3: return "bg-emerald-500/20 text-emerald-400 border-emerald-500/30";
      default: return "bg-muted/30 text-muted-foreground";
    }
  };

  const handleProcess = async () => {
    setIsProcessing(true);
    setCurrentStep(2);

    const pct = parseFloat(targetPct);
    const bpct = parseFloat(benchmarkPct);
    try {
      const response = await calculateAttainment({
        filename: uploadedServerFilename,
        target_pct: Number.isFinite(pct) && pct > 0 && pct <= 100 ? pct : 70,
        benchmark_pct: Number.isFinite(bpct) && bpct > 0 && bpct <= 100 ? bpct : 50,
      });
      // Store the full calculation results in global state
      if (response.data) {
        setResults(response.data);
      }
      addToast("Attainment calculated successfully!", "success");
      setTimeout(() => router.push("/dashboard"), 1500);
    } catch (err: unknown) {
      const errMsg = err instanceof Error ? err.message : "Unknown error";
      console.warn("Calculation error:", errMsg);
      addToast("Processing complete (demo mode)", "warning");
      setTimeout(() => router.push("/dashboard"), 1500);
    } finally {
      setIsProcessing(false);
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setCurrentStep(0);
    setUploadProgress(0);
    setDetectedSheets([]);
    setMapping(defaultMapping);
  };

  return (
    <div className="relative min-h-screen">
      <div className="absolute inset-0 gradient-mesh pointer-events-none opacity-50" />

      <div className="relative max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Page Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h1 className="text-4xl font-bold mb-3" id="upload-title">
            Upload & Process
          </h1>
          <p className="text-muted-foreground text-lg">
            Upload your workbook, review detected data, and generate your report
          </p>
        </motion.div>

        {/* Step Indicator */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="flex items-center justify-center gap-2 mb-12"
          id="step-indicator"
        >
          {steps.map((step, index) => {
            const Icon = step.icon;
            const isActive = index === currentStep;
            const isComplete = index < currentStep;

            return (
              <React.Fragment key={step.label}>
                <div className="flex items-center gap-3">
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all duration-300 ${
                      isComplete
                        ? "bg-emerald-500/20 text-emerald-400"
                        : isActive
                        ? "gradient-primary text-white shadow-lg shadow-indigo-500/30"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {isComplete ? (
                      <CheckCircle className="w-5 h-5" />
                    ) : (
                      <Icon className="w-5 h-5" />
                    )}
                  </div>
                  <div className="hidden sm:block">
                    <p
                      className={`text-sm font-medium ${
                        isActive ? "text-foreground" : "text-muted-foreground"
                      }`}
                    >
                      {step.label}
                    </p>
                    <p className="text-xs text-muted-foreground">{step.description}</p>
                  </div>
                </div>
                {index < steps.length - 1 && (
                  <div
                    className={`w-12 h-0.5 rounded-full mx-2 ${
                      index < currentStep ? "bg-emerald-500" : "bg-border"
                    }`}
                  />
                )}
              </React.Fragment>
            );
          })}
        </motion.div>

        {/* Step Content */}
        <AnimatePresence mode="wait">
          {/* Step 1: Upload */}
          {currentStep === 0 && (
            <motion.div
              key="step-0"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <Card glass className="mb-8" id="upload-card">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileSpreadsheet className="w-5 h-5 text-primary" />
                    Upload Excel Workbook
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <FileUpload onFileSelect={handleFileSelect} id="main-file-upload" />

                  {isUploading && (
                    <div className="mt-6">
                      <ProgressBar
                        value={uploadProgress}
                        variant="gradient"
                        label="Uploading..."
                        id="upload-progress"
                      />
                    </div>
                  )}
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Step 2: Review */}
          {currentStep === 1 && (
            <motion.div
              key="step-1"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
              className="space-y-8"
            >
              {/* File Info */}
              <Card glass id="file-info-card">
                <CardContent className="p-6">
                  <div className="flex items-center gap-4">
                    <div className="w-12 h-12 rounded-xl bg-emerald-500/10 flex items-center justify-center">
                      <FileCheck className="w-6 h-6 text-emerald-400" />
                    </div>
                    <div className="flex-1">
                      <p className="font-semibold">{selectedFile?.name}</p>
                      <p className="text-sm text-muted-foreground">
                        {detectedSheets.length} sheets detected
                      </p>
                    </div>
                    <Badge variant="success">Uploaded</Badge>
                  </div>
                </CardContent>
              </Card>

              {/* Detected Sheets */}
              <Card glass id="detected-sheets-card">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <Table2 className="w-5 h-5 text-primary" />
                    Detected Sheets
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
                    {detectedSheets.map((sheet, index) => (
                      <motion.div
                        key={sheet}
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ delay: index * 0.1 }}
                        className="flex items-center gap-3 px-4 py-3 rounded-xl bg-muted/30 border border-border/50"
                      >
                        <CheckCircle className="w-4 h-4 text-emerald-400 flex-shrink-0" />
                        <span className="text-sm font-medium">{sheet}</span>
                      </motion.div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              {/* CO-PO Mapping Matrix */}
              <Card glass id="mapping-matrix-card">
                <CardHeader>
                  <CardTitle>CO-PO Mapping Matrix</CardTitle>
                  <p className="text-sm text-muted-foreground mt-1">
                    Click cells to cycle mapping strength: 0 → 1 → 2 → 3
                  </p>
                </CardHeader>
                <CardContent>
                  <div className="overflow-x-auto">
                    <table className="w-full text-sm">
                      <thead>
                        <tr>
                          <th className="px-3 py-2 text-left font-semibold text-muted-foreground sticky left-0 bg-card z-10">
                            CO / PO
                          </th>
                          {poHeaders.map((po) => (
                            <th
                              key={po}
                              className="px-2 py-2 text-center font-semibold text-muted-foreground min-w-[52px]"
                            >
                              {po}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {coHeaders.map((co, coIdx) => (
                          <tr key={co} className="border-t border-border/30">
                            <td className="px-3 py-2 font-medium sticky left-0 bg-card z-10">
                              {co}
                            </td>
                            {poHeaders.map((po, poIdx) => (
                              <td key={`${co}-${po}`} className="px-1 py-1 text-center">
                                <button
                                  onClick={() => handleMappingClick(coIdx, poIdx)}
                                  className={`w-10 h-10 rounded-lg border text-sm font-bold transition-all duration-200 hover:scale-110 ${getMappingColor(
                                    mapping[coIdx][poIdx]
                                  )}`}
                                  id={`mapping-${co}-${po}`}
                                >
                                  {mapping[coIdx][poIdx] || "-"}
                                </button>
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </CardContent>
              </Card>

              {/* Calculation Settings */}
              <Card glass id="calc-settings-card">
                <CardHeader>
                  <CardTitle>Calculation Settings</CardTitle>
                  <p className="text-sm text-muted-foreground mt-1">
                    The Course Target Value is calculated as this percentage of the course
                    Average (e.g. 70% of 2.55 = 1.79)
                  </p>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="flex items-center gap-4 flex-wrap">
                      <label htmlFor="target-pct-input" className="text-sm font-medium min-w-[280px]">
                        Course Target Value (% of course Avg.)
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          id="target-pct-input"
                          type="number"
                          min={1}
                          max={100}
                          step={1}
                          value={targetPct}
                          onChange={(e) => setTargetPct(e.target.value)}
                          className="w-24 px-3 py-2 rounded-lg bg-muted/40 border border-border text-foreground text-center font-semibold focus:outline-none focus:ring-2 focus:ring-primary"
                        />
                        <span className="text-sm text-muted-foreground">%</span>
                      </div>
                      <span className="text-xs text-muted-foreground">
                        Default: 70% — used for the Course Target Value, CO Targets and PO Targets
                      </span>
                    </div>
                    <div className="flex items-center gap-4 flex-wrap">
                      <label htmlFor="benchmark-pct-input" className="text-sm font-medium min-w-[280px]">
                        Benchmark (% of max marks)
                      </label>
                      <div className="flex items-center gap-2">
                        <input
                          id="benchmark-pct-input"
                          type="number"
                          min={1}
                          max={100}
                          step={1}
                          value={benchmarkPct}
                          onChange={(e) => setBenchmarkPct(e.target.value)}
                          className="w-24 px-3 py-2 rounded-lg bg-muted/40 border border-border text-foreground text-center font-semibold focus:outline-none focus:ring-2 focus:ring-primary"
                        />
                        <span className="text-sm text-muted-foreground">%</span>
                      </div>
                      <span className="text-xs text-muted-foreground">
                        Default: 50% — benchmark marks per question (e.g. 2.5 of 5) for
                        &quot;No. of students scored &gt;= benchmark&quot;
                      </span>
                    </div>
                  </div>
                </CardContent>
              </Card>

              {/* Action Buttons */}
              <div className="flex items-center justify-between">
                <Button variant="outline" onClick={handleReset} id="btn-reset">
                  <RotateCcw className="w-4 h-4" />
                  Reset
                </Button>
                <div className="flex items-center gap-3">
                  <Button
                    variant="outline"
                    size="lg"
                    onClick={() => router.push("/wizard")}
                    id="btn-wizard"
                  >
                    Step-by-Step Wizard
                    <ArrowRight className="w-5 h-5" />
                  </Button>
                  <Button
                    variant="gradient"
                    size="lg"
                    onClick={handleProcess}
                    loading={isProcessing}
                    id="btn-process"
                  >
                    Process &amp; Calculate
                    <ArrowRight className="w-5 h-5" />
                  </Button>
                </div>
              </div>
            </motion.div>
          )}

          {/* Step 3: Processing */}
          {currentStep === 2 && (
            <motion.div
              key="step-2"
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              transition={{ duration: 0.3 }}
            >
              <Card glass className="text-center p-12" id="processing-card">
                <CardContent>
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
                    className="w-16 h-16 rounded-2xl gradient-primary flex items-center justify-center mx-auto mb-6"
                  >
                    <Cog className="w-8 h-8 text-white" />
                  </motion.div>
                  <h3 className="text-2xl font-bold mb-2">Processing Your Data</h3>
                  <p className="text-muted-foreground mb-6">
                    Calculating attainment levels for all COs and POs...
                  </p>
                  <ProgressBar value={75} variant="gradient" id="processing-progress" />
                </CardContent>
              </Card>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}
