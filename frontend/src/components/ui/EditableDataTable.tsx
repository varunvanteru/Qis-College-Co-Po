"use client";

import React, { useState, useCallback, useMemo, useRef, useEffect } from "react";
import { cn } from "@/lib/utils";
import { ChevronLeft, ChevronRight, Pencil, RotateCcw } from "lucide-react";

interface EditableColumn {
  key: string;
  label: string;
  editable?: boolean;
  computed?: boolean; // Auto-calculated columns are greyed out
  width?: string;
  type?: "number" | "text";
  precision?: number; // Decimal places for display
}

interface EditableDataTableProps {
  columns: EditableColumn[];
  data: Record<string, unknown>[];
  onCellEdit?: (rowIndex: number, colKey: string, newValue: unknown) => void;
  onReset?: () => void;
  className?: string;
  id?: string;
  title?: string;
  pageSize?: number;
  editedCells?: Set<string>; // "rowIndex-colKey" format
  highlightColumn?: string;
}

export function EditableDataTable({
  columns,
  data,
  onCellEdit,
  onReset,
  className,
  id = "editable-table",
  title,
  pageSize = 20,
  editedCells = new Set(),
  highlightColumn,
}: EditableDataTableProps) {
  const [currentPage, setCurrentPage] = useState(0);
  const [editingCell, setEditingCell] = useState<{ row: number; col: string } | null>(null);
  const [editValue, setEditValue] = useState<string>("");
  const inputRef = useRef<HTMLInputElement>(null);

  const totalPages = Math.ceil(data.length / pageSize);
  const pageData = useMemo(
    () => data.slice(currentPage * pageSize, (currentPage + 1) * pageSize),
    [data, currentPage, pageSize]
  );

  // Focus input when editing starts
  useEffect(() => {
    if (editingCell && inputRef.current) {
      inputRef.current.focus();
      inputRef.current.select();
    }
  }, [editingCell]);

  const handleCellClick = useCallback(
    (globalRowIndex: number, col: EditableColumn) => {
      if (!col.editable || col.computed) return;
      const currentVal = data[globalRowIndex]?.[col.key];
      setEditingCell({ row: globalRowIndex, col: col.key });
      setEditValue(currentVal != null ? String(currentVal) : "");
    },
    [data]
  );

  const handleEditConfirm = useCallback(() => {
    if (!editingCell || !onCellEdit) return;
    const col = columns.find((c) => c.key === editingCell.col);
    let value: unknown = editValue;
    if (col?.type === "number") {
      value = parseFloat(editValue) || 0;
    }
    onCellEdit(editingCell.row, editingCell.col, value);
    setEditingCell(null);
  }, [editingCell, editValue, onCellEdit, columns]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent) => {
      if (e.key === "Enter") {
        handleEditConfirm();
      } else if (e.key === "Escape") {
        setEditingCell(null);
      } else if (e.key === "Tab") {
        e.preventDefault();
        handleEditConfirm();
        // Move to next editable cell
        if (editingCell) {
          const colIdx = columns.findIndex((c) => c.key === editingCell.col);
          for (let i = colIdx + 1; i < columns.length; i++) {
            if (columns[i].editable && !columns[i].computed) {
              handleCellClick(editingCell.row, columns[i]);
              break;
            }
          }
        }
      }
    },
    [handleEditConfirm, editingCell, columns, handleCellClick]
  );

  const formatValue = (val: unknown, col: EditableColumn) => {
    if (val == null || val === "") return "-";
    if (typeof val === "number") {
      const p = col.precision ?? 2;
      return Number.isInteger(val) ? String(val) : val.toFixed(p);
    }
    return String(val);
  };

  return (
    <div className={cn("w-full", className)} id={id}>
      {/* Header */}
      {(title || onReset) && (
        <div className="flex items-center justify-between mb-3">
          {title && <h3 className="text-sm font-semibold text-muted-foreground uppercase tracking-wide">{title}</h3>}
          {onReset && (
            <button
              onClick={onReset}
              className="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
              id={`${id}-reset`}
            >
              <RotateCcw className="w-3 h-3" />
              Reset to Original
            </button>
          )}
        </div>
      )}

      {/* Table */}
      <div className="overflow-x-auto rounded-xl border border-border/50 bg-card/50">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border bg-muted/40">
              {columns.map((col) => (
                <th
                  key={col.key}
                  className={cn(
                    "px-3 py-2.5 text-center font-semibold text-xs tracking-wide",
                    col.computed
                      ? "text-indigo-400 bg-indigo-500/5"
                      : col.editable
                      ? "text-foreground"
                      : "text-muted-foreground",
                    highlightColumn === col.key && "bg-primary/10"
                  )}
                  style={col.width ? { width: col.width, minWidth: col.width } : { minWidth: "60px" }}
                >
                  <div className="flex items-center justify-center gap-1">
                    {col.label}
                    {col.editable && !col.computed && (
                      <Pencil className="w-2.5 h-2.5 opacity-40" />
                    )}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {pageData.map((row, localIdx) => {
              const globalIdx = currentPage * pageSize + localIdx;
              return (
                <tr
                  key={globalIdx}
                  className={cn(
                    "border-b border-border/30 transition-colors",
                    localIdx % 2 === 0 ? "bg-transparent" : "bg-muted/5"
                  )}
                >
                  {columns.map((col) => {
                    const cellKey = `${globalIdx}-${col.key}`;
                    const isEditing =
                      editingCell?.row === globalIdx && editingCell?.col === col.key;
                    const isEdited = editedCells.has(cellKey);

                    return (
                      <td
                        key={col.key}
                        className={cn(
                          "px-2 py-1.5 text-center text-sm",
                          col.computed && "bg-indigo-500/5 text-indigo-300 font-medium",
                          col.editable && !col.computed && "cursor-pointer hover:bg-primary/5",
                          isEdited && "bg-amber-500/10 text-amber-300",
                          highlightColumn === col.key && "bg-primary/5"
                        )}
                        onClick={() => handleCellClick(globalIdx, col)}
                      >
                        {isEditing ? (
                          <input
                            ref={inputRef}
                            type={col.type === "number" ? "number" : "text"}
                            value={editValue}
                            onChange={(e) => setEditValue(e.target.value)}
                            onBlur={handleEditConfirm}
                            onKeyDown={handleKeyDown}
                            className="w-full bg-primary/10 border border-primary/30 rounded px-1.5 py-0.5 text-center text-sm text-foreground outline-none focus:ring-1 focus:ring-primary"
                            step="any"
                          />
                        ) : (
                          formatValue(row[col.key], col)
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between mt-3 text-sm text-muted-foreground">
          <span>
            Showing {currentPage * pageSize + 1}–
            {Math.min((currentPage + 1) * pageSize, data.length)} of {data.length}
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentPage((p) => Math.max(0, p - 1))}
              disabled={currentPage === 0}
              className="p-1.5 rounded-lg hover:bg-muted/50 disabled:opacity-30 transition-colors"
              id={`${id}-prev`}
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <span className="font-medium">
              {currentPage + 1} / {totalPages}
            </span>
            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={currentPage >= totalPages - 1}
              className="p-1.5 rounded-lg hover:bg-muted/50 disabled:opacity-30 transition-colors"
              id={`${id}-next`}
            >
              <ChevronRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
