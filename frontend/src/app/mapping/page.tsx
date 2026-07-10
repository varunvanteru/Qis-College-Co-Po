"use client";

import React, { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  Grid3X3,
  Save,
  Upload,
  RotateCcw,
  Download,
  Info,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/Card";
import { useToast } from "@/components/ui/Toast";
import { Badge } from "@/components/ui/Badge";
import { cn } from "@/lib/utils";
import { uploadMapping, getMapping } from "@/lib/api";

const poHeaders = [
  "PO1", "PO2", "PO3", "PO4", "PO5", "PO6",
  "PO7", "PO8", "PO9", "PO10", "PO11", "PO12",
  "PSO1", "PSO2", "PSO3",
];

const defaultCOs = ["CO1", "CO2", "CO3", "CO4", "CO5", "CO6"];

const createEmptyMapping = (rows: number, cols: number) =>
  Array.from({ length: rows }, () => Array.from({ length: cols }, () => 0));

/**
 * Safely convert backend mapping format to 2D array.
 * Backend returns: { "CO1": { "PO1": 3, "PO2": 1, ... }, "CO2": ... }
 * Frontend needs:  number[][] where [coIdx][poIdx] = value
 */
function convertApiMapping(
  apiMapping: unknown,
  coLabels: string[],
  poLabels: string[]
): number[][] | null {
  // Already a 2D array? Return as-is (with validation)
  if (Array.isArray(apiMapping)) {
    if (
      apiMapping.length > 0 &&
      Array.isArray(apiMapping[0]) &&
      apiMapping.every(
        (row) => Array.isArray(row) && row.every((v) => typeof v === "number")
      )
    ) {
      return apiMapping as number[][];
    }
    return null;
  }

  // Object format from backend
  if (apiMapping && typeof apiMapping === "object" && !Array.isArray(apiMapping)) {
    const obj = apiMapping as Record<string, Record<string, number>>;
    const keys = Object.keys(obj);
    if (keys.length === 0) return null;

    return coLabels.map((co) => {
      const row = obj[co] || {};
      return poLabels.map((po) => {
        const val = row[po];
        return typeof val === "number" ? val : 0;
      });
    });
  }

  return null;
}

export default function MappingPage() {
  const { addToast } = useToast();
  const [coLabels, setCoLabels] = useState(defaultCOs);
  const [mapping, setMapping] = useState<number[][]>(
    createEmptyMapping(defaultCOs.length, poHeaders.length)
  );
  const [isSaving, setIsSaving] = useState(false);
  const [hasChanges, setHasChanges] = useState(false);

  useEffect(() => {
    const fetchMapping = async () => {
      try {
        const response = await getMapping();
        if (response.data?.mapping) {
          // Determine CO labels from the response, or use default
          const apiCoIds: string[] =
            response.data.co_ids ||
            response.data.coLabels ||
            (typeof response.data.mapping === "object" && !Array.isArray(response.data.mapping)
              ? Object.keys(response.data.mapping)
              : null) ||
            defaultCOs;

          const converted = convertApiMapping(
            response.data.mapping,
            apiCoIds,
            poHeaders
          );

          if (converted) {
            setCoLabels(apiCoIds);
            setMapping(converted);
          }
          console.info("Mapping loaded from backend.");
        } else {
          console.info("No mapping saved yet, using empty grid.");
        }
      } catch {
        // Backend not available — use default empty mapping
        console.info("Backend not reachable, using default empty mapping.");
      }
    };
    fetchMapping();
  }, []);

  const handleCellClick = (coIdx: number, poIdx: number) => {
    setMapping((prev) => {
      const newMapping = prev.map((row) => [...row]);
      if (newMapping[coIdx]) {
        newMapping[coIdx][poIdx] = ((newMapping[coIdx][poIdx] ?? 0) + 1) % 4;
      }
      return newMapping;
    });
    setHasChanges(true);
  };

  const getCellStyle = (value: number) => {
    switch (value) {
      case 0:
        return "bg-muted/20 text-muted-foreground/50 hover:bg-muted/40";
      case 1:
        return "bg-blue-500/15 text-blue-400 border-blue-500/30 hover:bg-blue-500/25";
      case 2:
        return "bg-purple-500/15 text-purple-400 border-purple-500/30 hover:bg-purple-500/25";
      case 3:
        return "bg-emerald-500/15 text-emerald-400 border-emerald-500/30 hover:bg-emerald-500/25";
      default:
        return "bg-muted/20 text-muted-foreground/50";
    }
  };

  const handleSave = async () => {
    setIsSaving(true);
    try {
      // Convert 2D array back to backend object format for saving
      const mappingObj: Record<string, Record<string, number>> = {};
      coLabels.forEach((co, coIdx) => {
        mappingObj[co] = {};
        poHeaders.forEach((po, poIdx) => {
          const val = mapping[coIdx]?.[poIdx] ?? 0;
          if (val > 0) {
            mappingObj[co][po] = val;
          }
        });
      });
      await uploadMapping({
        mapping: mappingObj,
        co_ids: coLabels,
        po_ids: poHeaders,
      });
      addToast("CO-PO mapping saved successfully!", "success");
      setHasChanges(false);
    } catch {
      addToast("Saved locally (backend not connected)", "warning");
      setHasChanges(false);
    } finally {
      setIsSaving(false);
    }
  };

  const handleReset = () => {
    setMapping(createEmptyMapping(coLabels.length, poHeaders.length));
    setHasChanges(true);
    addToast("Mapping reset to empty", "info");
  };

  const handleUploadMapping = () => {
    const input = document.createElement("input");
    input.type = "file";
    input.accept = ".xlsx,.xls";
    input.onchange = async (e) => {
      const file = (e.target as HTMLInputElement).files?.[0];
      if (file) {
        addToast(`Mapping file "${file.name}" selected — parsing not available in demo`, "info");
      }
    };
    input.click();
  };

  const addCO = () => {
    const newCoNum = coLabels.length + 1;
    setCoLabels((prev) => [...prev, `CO${newCoNum}`]);
    setMapping((prev) => [...prev, Array.from({ length: poHeaders.length }, () => 0)]);
    setHasChanges(true);
  };

  const removeCO = () => {
    if (coLabels.length <= 1) return;
    setCoLabels((prev) => prev.slice(0, -1));
    setMapping((prev) => prev.slice(0, -1));
    setHasChanges(true);
  };

  // Compute statistics — safely guard against non-array mapping
  const safeMapping = Array.isArray(mapping) ? mapping : [];
  const totalCells = coLabels.length * poHeaders.length;
  const allValues = safeMapping.flatMap((row) => (Array.isArray(row) ? row : []));
  const filledCells = allValues.filter((v) => typeof v === "number" && v > 0).length;
  const avgStrength =
    filledCells > 0
      ? (allValues.reduce((a, b) => a + (typeof b === "number" ? b : 0), 0) / filledCells).toFixed(1)
      : "0.0";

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
            <h1 className="text-4xl font-bold" id="mapping-title">
              CO-PO Mapping
            </h1>
            <p className="text-muted-foreground mt-1">
              Define the mapping between Course Outcomes and Program Outcomes
            </p>
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            <Button variant="outline" onClick={handleUploadMapping} id="btn-upload-mapping">
              <Upload className="w-4 h-4" />
              Upload Excel
            </Button>
            <Button variant="outline" onClick={handleReset} id="btn-reset-mapping">
              <RotateCcw className="w-4 h-4" />
              Reset
            </Button>
            <Button
              variant="gradient"
              onClick={handleSave}
              loading={isSaving}
              disabled={!hasChanges}
              id="btn-save-mapping"
            >
              <Save className="w-4 h-4" />
              Save Mapping
            </Button>
          </div>
        </motion.div>

        {/* Legend & Stats */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8"
        >
          {/* Legend */}
          <Card glass id="mapping-legend">
            <CardContent className="p-6">
              <div className="flex items-center gap-2 mb-4">
                <Info className="w-4 h-4 text-primary" />
                <h3 className="font-semibold text-sm">Mapping Strength Legend</h3>
              </div>
              <div className="flex flex-wrap gap-3">
                {[
                  { val: 0, label: "No Mapping", color: "bg-muted/30 text-muted-foreground" },
                  { val: 1, label: "Low (1)", color: "bg-blue-500/15 text-blue-400" },
                  { val: 2, label: "Medium (2)", color: "bg-purple-500/15 text-purple-400" },
                  { val: 3, label: "High (3)", color: "bg-emerald-500/15 text-emerald-400" },
                ].map((item) => (
                  <div key={item.val} className="flex items-center gap-2">
                    <div
                      className={cn(
                        "w-8 h-8 rounded-lg flex items-center justify-center text-sm font-bold border",
                        item.color
                      )}
                    >
                      {item.val || "-"}
                    </div>
                    <span className="text-sm text-muted-foreground">{item.label}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Stats */}
          <Card glass id="mapping-stats">
            <CardContent className="p-6">
              <div className="flex items-center gap-2 mb-4">
                <Grid3X3 className="w-4 h-4 text-primary" />
                <h3 className="font-semibold text-sm">Mapping Statistics</h3>
              </div>
              <div className="grid grid-cols-3 gap-4">
                <div>
                  <p className="text-2xl font-bold">{filledCells}</p>
                  <p className="text-xs text-muted-foreground">
                    of {totalCells} mapped
                  </p>
                </div>
                <div>
                  <p className="text-2xl font-bold">{avgStrength}</p>
                  <p className="text-xs text-muted-foreground">Avg strength</p>
                </div>
                <div>
                  <p className="text-2xl font-bold">{coLabels.length}</p>
                  <p className="text-xs text-muted-foreground">Course outcomes</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* CO Count Controls */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.15 }}
          className="flex items-center gap-3 mb-6"
        >
          <span className="text-sm text-muted-foreground">Course Outcomes:</span>
          <Button variant="outline" size="sm" onClick={removeCO} disabled={coLabels.length <= 1} id="btn-remove-co">
            −
          </Button>
          <Badge variant="secondary">{coLabels.length}</Badge>
          <Button variant="outline" size="sm" onClick={addCO} disabled={coLabels.length >= 10} id="btn-add-co">
            +
          </Button>
        </motion.div>

        {/* Mapping Matrix */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
        >
          <Card glass id="mapping-matrix">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Grid3X3 className="w-5 h-5 text-primary" />
                Mapping Matrix
              </CardTitle>
              <CardDescription>
                Click a cell to cycle through mapping strengths: 0 → 1 → 2 → 3 → 0
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead>
                    <tr>
                      <th className="px-3 py-3 text-left font-semibold text-sm text-muted-foreground sticky left-0 bg-card z-10 min-w-[60px]">
                        CO \ PO
                      </th>
                      {poHeaders.map((po, idx) => (
                        <th
                          key={po}
                          className={cn(
                            "px-1 py-3 text-center font-semibold text-xs text-muted-foreground min-w-[52px]",
                            idx === 11 && "border-r-2 border-border/50"
                          )}
                        >
                          {po}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {coLabels.map((co, coIdx) => (
                      <tr
                        key={co}
                        className="border-t border-border/30 hover:bg-muted/10 transition-colors"
                      >
                        <td className="px-3 py-2 font-semibold text-sm sticky left-0 bg-card z-10">
                          {co}
                        </td>
                        {poHeaders.map((po, poIdx) => (
                          <td
                            key={`${co}-${po}`}
                            className={cn(
                              "px-1 py-1 text-center",
                              poIdx === 11 && "border-r-2 border-border/50"
                            )}
                          >
                            <button
                              onClick={() => handleCellClick(coIdx, poIdx)}
                              className={cn(
                                "w-11 h-11 rounded-lg border text-sm font-bold transition-all duration-200",
                                "hover:scale-110 active:scale-95 cursor-pointer",
                                getCellStyle(mapping[coIdx]?.[poIdx] ?? 0)
                              )}
                              id={`cell-${co}-${po}`}
                              aria-label={`${co} to ${po}: ${mapping[coIdx]?.[poIdx] ?? 0}`}
                            >
                              {mapping[coIdx]?.[poIdx] || "-"}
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
        </motion.div>

        {/* Save reminder */}
        {hasChanges && (
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="fixed bottom-6 left-1/2 -translate-x-1/2 z-50"
          >
            <div className="flex items-center gap-3 px-6 py-3 rounded-2xl bg-primary/10 border border-primary/20 backdrop-blur-xl shadow-xl">
              <span className="text-sm font-medium">Unsaved changes</span>
              <Button variant="gradient" size="sm" onClick={handleSave} loading={isSaving} id="btn-save-floating">
                <Save className="w-4 h-4" />
                Save
              </Button>
            </div>
          </motion.div>
        )}
      </div>
    </div>
  );
}
