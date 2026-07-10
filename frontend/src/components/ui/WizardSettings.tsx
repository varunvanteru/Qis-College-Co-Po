"use client";

import React from "react";
import { Settings, RotateCcw } from "lucide-react";

interface WizardSettingsProps {
  assignmentCOs: string[];
  courseTargetPct: number;
  benchmarkPct: number;
  numCOs: number;
  onAssignmentCOsChange: (cos: string[]) => void;
  onCourseTargetChange: (pct: number) => void;
  onBenchmarkChange: (pct: number) => void;
  onReset: () => void;
  id?: string;
}

const ALL_COS = ["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"];

export function WizardSettings({
  assignmentCOs,
  courseTargetPct,
  benchmarkPct,
  numCOs,
  onAssignmentCOsChange,
  onCourseTargetChange,
  onBenchmarkChange,
  onReset,
  id = "wizard-settings",
}: WizardSettingsProps) {
  const availableCOs = ALL_COS.slice(0, numCOs);

  const handleCOToggle = (co: string) => {
    if (assignmentCOs.includes(co)) {
      onAssignmentCOsChange(assignmentCOs.filter((c) => c !== co));
    } else {
      onAssignmentCOsChange([...assignmentCOs, co].sort());
    }
  };

  return (
    <div
      className="rounded-xl border border-border/50 bg-card/80 backdrop-blur-sm p-5"
      id={id}
    >
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 rounded-lg bg-indigo-500/10 flex items-center justify-center">
            <Settings className="w-4 h-4 text-indigo-400" />
          </div>
          <h3 className="text-sm font-semibold">Wizard Settings</h3>
        </div>
        <button
          onClick={onReset}
          className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
          id={`${id}-reset`}
        >
          <RotateCcw className="w-3 h-3" />
          Reset Defaults
        </button>
      </div>

      {/* Assignment CO Configuration */}
      <div className="mb-4">
        <label className="block text-xs font-medium text-muted-foreground mb-2">
          Assignment COs (which COs have assignment marks)
        </label>
        <div className="flex flex-wrap gap-2">
          {availableCOs.map((co) => {
            const isChecked = assignmentCOs.includes(co);
            return (
              <button
                key={co}
                onClick={() => handleCOToggle(co)}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-all duration-200 ${
                  isChecked
                    ? "bg-indigo-500/20 text-indigo-300 border-indigo-500/40 shadow-sm shadow-indigo-500/10"
                    : "bg-muted/30 text-muted-foreground border-border/50 hover:bg-muted/50"
                }`}
                id={`${id}-co-${co}`}
              >
                {co}
              </button>
            );
          })}
        </div>
      </div>

      {/* Course Target and Benchmark */}
      <div className="grid grid-cols-2 gap-4">
        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1.5">
            Course Target (%)
          </label>
          <div className="relative">
            <input
              type="number"
              value={courseTargetPct}
              onChange={(e) => onCourseTargetChange(parseFloat(e.target.value) || 70)}
              min={0}
              max={100}
              step={5}
              className="w-full bg-muted/30 border border-border/50 rounded-lg px-3 py-2 text-sm text-foreground outline-none focus:ring-1 focus:ring-primary/50 focus:border-primary/50"
              id={`${id}-target-pct`}
            />
            <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-muted-foreground">%</span>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-muted-foreground mb-1.5">
            Benchmark (%)
          </label>
          <div className="relative">
            <input
              type="number"
              value={benchmarkPct}
              onChange={(e) => onBenchmarkChange(parseFloat(e.target.value) || 50)}
              min={0}
              max={100}
              step={5}
              className="w-full bg-muted/30 border border-border/50 rounded-lg px-3 py-2 text-sm text-foreground outline-none focus:ring-1 focus:ring-primary/50 focus:border-primary/50"
              id={`${id}-benchmark-pct`}
            />
            <span className="absolute right-3 top-1/2 -translate-y-1/2 text-xs text-muted-foreground">%</span>
          </div>
        </div>
      </div>
    </div>
  );
}
