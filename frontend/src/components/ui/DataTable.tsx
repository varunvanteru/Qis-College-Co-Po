"use client";

import React, { useState, useMemo } from "react";
import { cn } from "@/lib/utils";
import { ChevronUp, ChevronDown, Download } from "lucide-react";
import { Button } from "./Button";

interface Column {
  key: string;
  label: string;
  sortable?: boolean;
  colorCode?: boolean; // Whether to apply color coding
  width?: string;
}

interface DataTableProps {
  columns: Column[];
  data: Record<string, unknown>[];
  className?: string;
  id?: string;
  title?: string;
  onDownload?: () => void;
  emptyMessage?: string;
}

type SortDirection = "asc" | "desc" | null;

export function DataTable({
  columns,
  data,
  className,
  id = "data-table",
  title,
  onDownload,
  emptyMessage = "No data available",
}: DataTableProps) {
  const [sortKey, setSortKey] = useState<string | null>(null);
  const [sortDirection, setSortDirection] = useState<SortDirection>(null);

  const handleSort = (key: string) => {
    if (sortKey === key) {
      if (sortDirection === "asc") setSortDirection("desc");
      else if (sortDirection === "desc") {
        setSortKey(null);
        setSortDirection(null);
      }
    } else {
      setSortKey(key);
      setSortDirection("asc");
    }
  };

  const sortedData = useMemo(() => {
    if (!sortKey || !sortDirection) return data;
    return [...data].sort((a, b) => {
      const aVal = a[sortKey];
      const bVal = b[sortKey];
      if (aVal == null) return 1;
      if (bVal == null) return -1;
      if (typeof aVal === "number" && typeof bVal === "number") {
        return sortDirection === "asc" ? aVal - bVal : bVal - aVal;
      }
      const aStr = String(aVal);
      const bStr = String(bVal);
      return sortDirection === "asc"
        ? aStr.localeCompare(bStr)
        : bStr.localeCompare(aStr);
    });
  }, [data, sortKey, sortDirection]);

  const getCellColor = (value: unknown): string => {
    if (typeof value === "string") {
      const v = value.toLowerCase();
      if (v === "yes" || v === "attained" || v === "pass") return "text-emerald-400 bg-emerald-500/10";
      if (v === "no" || v === "not attained" || v === "fail") return "text-red-400 bg-red-500/10";
      if (v === "borderline" || v === "partial") return "text-amber-400 bg-amber-500/10";
    }
    if (typeof value === "number") {
      if (value >= 70) return "text-emerald-400";
      if (value >= 50) return "text-amber-400";
      if (value < 50 && value > 0) return "text-red-400";
    }
    return "";
  };

  return (
    <div className={cn("w-full", className)} id={id}>
      {(title || onDownload) && (
        <div className="flex items-center justify-between mb-4">
          {title && <h3 className="text-lg font-semibold">{title}</h3>}
          {onDownload && (
            <Button variant="outline" size="sm" onClick={onDownload} id={`${id}-download`}>
              <Download className="w-4 h-4" />
              Download
            </Button>
          )}
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-border">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border bg-muted/50">
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={cn(
                    "px-4 py-3 text-left font-semibold text-muted-foreground",
                    col.sortable && "cursor-pointer select-none hover:text-foreground transition-colors"
                  )}
                  style={col.width ? { width: col.width } : undefined}
                  onClick={() => col.sortable && handleSort(col.key)}
                >
                  <div className="flex items-center gap-1">
                    {col.label}
                    {col.sortable && sortKey === col.key && (
                      <span className="text-primary">
                        {sortDirection === "asc" ? (
                          <ChevronUp className="w-4 h-4" />
                        ) : (
                          <ChevronDown className="w-4 h-4" />
                        )}
                      </span>
                    )}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {sortedData.length === 0 ? (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-12 text-center text-muted-foreground"
                >
                  {emptyMessage}
                </td>
              </tr>
            ) : (
              sortedData.map((row, rowIndex) => (
                <tr
                  key={rowIndex}
                  className={cn(
                    "border-b border-border/50 transition-colors hover:bg-muted/30",
                    rowIndex % 2 === 0 ? "bg-transparent" : "bg-muted/10"
                  )}
                >
                  {columns.map((col) => (
                    <td
                      key={col.key}
                      className={cn(
                        "px-4 py-3",
                        col.colorCode && getCellColor(row[col.key])
                      )}
                    >
                      {col.colorCode && (typeof row[col.key] === "string") ? (
                        <span
                          className={cn(
                            "inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium",
                            getCellColor(row[col.key])
                          )}
                        >
                          {String(row[col.key] ?? "-")}
                        </span>
                      ) : (
                        String(row[col.key] ?? "-")
                      )}
                    </td>
                  ))}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
