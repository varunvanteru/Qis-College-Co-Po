"use client";

import React, { useState, useEffect, memo } from "react";
import {
  Download,
  BookOpen,
  GraduationCap,
  ClipboardList,
  Calculator,
  AlertCircle,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "@/components/ui/Tabs";
import { TableSkeleton } from "@/components/ui/Loader";
import { useToast } from "@/components/ui/Toast";
import { getResults, downloadReport, formatCalculate } from "@/lib/api";
import {
  useStore,
  CalculationData,
  Table4Result,
  Table5Result,
  TotalAttainmentResult,
  FormatSheets,
} from "@/lib/store";

/* ────────────────────────────────────────────────────────────────
   Excel color palette (matches the faculty workbook fills)
   ──────────────────────────────────────────────────────────────── */

const XL = {
  rose: "bg-[#F2DCDB]",      // table titles / CO No. headers
  green: "bg-[#EBF1DE]",     // Mid Term - I / PART A sections
  blue: "bg-[#DCE6F1]",      // Mid Term - II / PART B sections
  lavender: "bg-[#E4DFEC]",  // Assignment sections
  peach: "bg-[#FCE4D6]",     // max-marks row
  cream: "bg-[#FDE9D9]",     // computed / total columns
  khaki: "bg-[#DDD9C4]",     // PSO columns
  ltblue: "bg-[#DDEBF7]",    // 80/20 columns
  orange: "bg-[#ED7D31]",    // dropped PART-B values
  white: "bg-white",
};

/* ────────────────────────────────────────────────────────────────
   Excel-style plain-table renderer (memoized, no animations)
   ──────────────────────────────────────────────────────────────── */

type Cell = string | number | null | undefined;

const fmt = (v: Cell): string => {
  if (v === null || v === undefined || v === "") return "";
  if (typeof v === "number") return Number.isInteger(v) ? String(v) : v.toFixed(2);
  return String(v);
};

interface HeaderCell {
  label: string;
  span?: number;
  rowSpan?: number;
  cls?: string;
}

const SheetTable = memo(function SheetTable({
  title,
  headerRows,
  rows,
  colClasses,
  maxHeight,
  id,
  onCellClick,
}: {
  title?: string;
  headerRows: { cells: HeaderCell[] }[];
  rows: { cells: Cell[]; classNames?: (string | undefined)[]; bold?: boolean }[];
  colClasses?: (string | undefined)[];
  maxHeight?: string;
  id?: string;
  onCellClick?: (ri: number, ci: number) => void;
}) {
  return (
    <div className="mb-6" id={id}>
      {title && (
        <h3 className="text-sm font-semibold text-white/85 mb-2 px-1">{title}</h3>
      )}
      <div
        className="overflow-auto rounded-md border border-gray-400 bg-white"
        style={maxHeight ? { maxHeight } : undefined}
      >
        <table className="text-xs border-collapse min-w-full text-gray-900">
          <thead className="sticky top-0 z-10">
            {headerRows.map((hr, ri) => (
              <tr key={ri}>
                {hr.cells.map((h, ci) => (
                  <th
                    key={ci}
                    colSpan={h.span || 1}
                    rowSpan={h.rowSpan || 1}
                    className={`px-2 py-1.5 font-bold border border-gray-400 whitespace-nowrap text-center ${h.cls || XL.rose}`}
                  >
                    {h.label}
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {rows.map((row, ri) => (
              <tr key={ri} className={row.bold ? "font-bold" : ""}>
                {row.cells.map((cell, ci) => {
                  const s = String(cell ?? "");
                  const override = row.classNames?.[ci];
                  const colCls = override || colClasses?.[ci] || XL.white;
                  let textCls = "";
                  if (s === "YES") textCls = "text-green-700 font-bold";
                  else if (s === "NO") textCls = "text-red-700 font-bold";
                  return (
                    <td
                      key={ci}
                      onClick={onCellClick ? () => onCellClick(ri, ci) : undefined}
                      className={`px-2 py-1 border border-gray-300 whitespace-nowrap text-center ${colCls} ${textCls}`}
                    >
                      {typeof cell === "number" ? fmt(cell) : cell ?? ""}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
});

const ORANGE_CELL = `${XL.orange} text-black font-bold`;

/* ────────────────────────────────────────────────────────────────
   FORMAT: Internal Evaluation sheet view
   ──────────────────────────────────────────────────────────────── */

const INT_Q_ORDER = [
  "m1s_1a", "m1s_1b", "m1s_2", "m1s_3",
  "m1o_1", "m1o_2", "m1o_3",
  "m2s_1a", "m2s_1b", "m2s_2", "m2s_3",
  "m2o_1", "m2o_2", "m2o_3",
  "asg_1", "asg_2", "asg_4", "asg_5",
];

const INT_Q_LABEL: Record<string, string> = {
  m1s_1a: "CO-1 a", m1s_1b: "CO-1 b", m1s_2: "CO-2", m1s_3: "CO-3",
  m1o_1: "CO-1", m1o_2: "CO-2", m1o_3: "CO-3",
  m2s_1a: "CO-4 a", m2s_1b: "CO-4 b", m2s_2: "CO-5", m2s_3: "CO-6",
  m2o_1: "CO-4", m2o_2: "CO-5", m2o_3: "CO-6",
  asg_1: "CO-1", asg_2: "CO-2", asg_4: "CO-4", asg_5: "CO-5",
};

// section color per internal question column
const INT_Q_CLS: Record<string, string> = {
  m1s_1a: XL.green, m1s_1b: XL.green, m1s_2: XL.green, m1s_3: XL.green,
  m1o_1: XL.green, m1o_2: XL.green, m1o_3: XL.green,
  m2s_1a: XL.blue, m2s_1b: XL.blue, m2s_2: XL.blue, m2s_3: XL.blue,
  m2o_1: XL.blue, m2o_2: XL.blue, m2o_3: XL.blue,
  asg_1: XL.lavender, asg_2: XL.lavender, asg_4: XL.lavender, asg_5: XL.lavender,
};

function FormatInternalTab({ sheets }: { sheets: FormatSheets }) {
  const int = sheets.internal;
  const mm = int.max_marks;
  const sum = (keys: string[]) => keys.reduce((a, k) => a + (mm[k] || 0), 0);
  const s1max = sum(["m1s_1a", "m1s_1b", "m1s_2", "m1s_3"]);
  const o1max = sum(["m1o_1", "m1o_2", "m1o_3"]);
  const s2max = sum(["m2s_1a", "m2s_1b", "m2s_2", "m2s_3"]);
  const o2max = sum(["m2o_1", "m2o_2", "m2o_3"]);
  const amax = sum(["asg_1", "asg_2", "asg_4", "asg_5"]);

  const mark = (s: (typeof int.students)[0], q: string): Cell =>
    s.ab_cells?.includes(q) ? "AB" : s.marks[q];

  // column classes for the 35-column student table
  const studentColCls: (string | undefined)[] = [
    undefined, undefined, undefined,
    XL.green, XL.green, XL.green, XL.green, XL.cream,            // m1 subj + total
    XL.green, XL.green, XL.green, XL.cream, XL.cream,            // m1 obj + total + MID I
    XL.blue, XL.blue, XL.blue, XL.blue, XL.cream,                // m2 subj + total
    XL.blue, XL.blue, XL.blue, XL.cream, XL.cream,               // m2 obj + total + MID II
    XL.lavender, XL.lavender, XL.lavender, XL.lavender, XL.cream, // asg + total
    XL.ltblue, XL.ltblue, XL.ltblue, XL.ltblue,                  // 80/20
    XL.cream, XL.cream, XL.peach,                                // asg copy, %cal, total
  ];

  const studentRows = [
    {
      bold: true,
      classNames: Array.from({ length: 35 }, () => XL.peach),
      cells: [
        "", "", "Max. Marks",
        mm.m1s_1a, mm.m1s_1b, mm.m1s_2, mm.m1s_3, s1max,
        mm.m1o_1, mm.m1o_2, mm.m1o_3, o1max, s1max + o1max,
        mm.m2s_1a, mm.m2s_1b, mm.m2s_2, mm.m2s_3, s2max,
        mm.m2o_1, mm.m2o_2, mm.m2o_3, o2max, s2max + o2max,
        mm.asg_1, mm.asg_2, mm.asg_4, mm.asg_5, amax,
        0.8 * (s1max + o1max), 0.2 * (s1max + o1max),
        0.8 * (s2max + o2max), 0.2 * (s2max + o2max),
        amax, s1max + o1max, s1max + o1max + amax,
      ] as Cell[],
    },
    ...int.students.map((s) => ({
      cells: [
        s.sno, s.roll_no, s.name,
        mark(s, "m1s_1a"), mark(s, "m1s_1b"), mark(s, "m1s_2"), mark(s, "m1s_3"), s.total_subj_1,
        mark(s, "m1o_1"), mark(s, "m1o_2"), mark(s, "m1o_3"), s.total_obj_1, s.total_mid1,
        mark(s, "m2s_1a"), mark(s, "m2s_1b"), mark(s, "m2s_2"), mark(s, "m2s_3"), s.total_subj_2,
        mark(s, "m2o_1"), mark(s, "m2o_2"), mark(s, "m2o_3"), s.total_obj_2, s.total_mid2,
        mark(s, "asg_1"), mark(s, "asg_2"), mark(s, "asg_4"), mark(s, "asg_5"), s.total_assignment,
        s.pct_80_mid1, s.pct_20_mid1, s.pct_80_mid2, s.pct_20_mid2,
        s.total_assignment, s.pct_cal, s.total_marks,
      ] as Cell[],
    })),
  ];

  const headerRows: { cells: HeaderCell[] }[] = [
    {
      cells: [
        { label: "S. No.", rowSpan: 3 }, { label: "Roll No.", rowSpan: 3 },
        { label: "Name of the Student", rowSpan: 3 },
        { label: "FIRST MID EXAMINATION", span: 10, cls: XL.green },
        { label: "SECOND MID EXAMINATION", span: 10, cls: XL.blue },
        { label: "Assignment (Max. Marks)", span: 5, cls: XL.lavender },
        { label: "80% of MID-I", rowSpan: 3, cls: XL.ltblue }, { label: "20% of MID-I", rowSpan: 3, cls: XL.ltblue },
        { label: "80% of MID-II", rowSpan: 3, cls: XL.ltblue }, { label: "20% of MID-II", rowSpan: 3, cls: XL.ltblue },
        { label: "Total Assignment Marks", rowSpan: 3, cls: XL.cream },
        { label: "% Cal. Total Marks", rowSpan: 3, cls: XL.cream },
        { label: "Total Marks", rowSpan: 3, cls: XL.peach },
      ],
    },
    {
      cells: [
        { label: "Subjective Questions", span: 4, cls: XL.green },
        { label: "Total Subjective", rowSpan: 2, cls: XL.cream },
        { label: "Objective Questions", span: 3, cls: XL.green },
        { label: "Total Objective", rowSpan: 2, cls: XL.cream },
        { label: "TOTAL I MID", rowSpan: 2, cls: XL.cream },
        { label: "Subjective Questions", span: 4, cls: XL.blue },
        { label: "Total Subjective", rowSpan: 2, cls: XL.cream },
        { label: "Objective Questions", span: 3, cls: XL.blue },
        { label: "Total Objective", rowSpan: 2, cls: XL.cream },
        { label: "TOTAL II MID", rowSpan: 2, cls: XL.cream },
        { label: "CO-1", rowSpan: 2, cls: XL.lavender }, { label: "CO-2", rowSpan: 2, cls: XL.lavender },
        { label: "CO-4", rowSpan: 2, cls: XL.lavender }, { label: "CO-5", rowSpan: 2, cls: XL.lavender },
        { label: "TOTAL Assignment", rowSpan: 2, cls: XL.cream },
      ],
    },
    {
      cells: [
        { label: "CO-1 a", cls: XL.green }, { label: "CO-1 b", cls: XL.green },
        { label: "CO-2", cls: XL.green }, { label: "CO-3", cls: XL.green },
        { label: "CO-1", cls: XL.green }, { label: "CO-2", cls: XL.green }, { label: "CO-3", cls: XL.green },
        { label: "CO-4 a", cls: XL.blue }, { label: "CO-4 b", cls: XL.blue },
        { label: "CO-5", cls: XL.blue }, { label: "CO-6", cls: XL.blue },
        { label: "CO-4", cls: XL.blue }, { label: "CO-5", cls: XL.blue }, { label: "CO-6", cls: XL.blue },
      ],
    },
  ];

  // Assessment table
  const assess = int.assessment;
  const assessColCls = [XL.rose, ...INT_Q_ORDER.map((q) => INT_Q_CLS[q])];
  const rowsOf = (label: string, key: "attempted" | "benchmark" | "scored" | "pct" | "attainment") => ({
    cells: [label, ...INT_Q_ORDER.map((q) => assess[q]?.[key] as Cell)] as Cell[],
  });
  const assessRows = [
    rowsOf("No. of students attempted", "attempted"),
    rowsOf("Benchmark marks", "benchmark"),
    rowsOf("No. of students scored >= benchmark", "scored"),
    rowsOf("Assessment", "pct"),
    rowsOf("Attainment", "attainment"),
  ];

  // CO-Question mapping — rendered VERBATIM as the faculty uploaded it
  // (same header structure, same columns, same '1' positions)
  const cq = int.co_question_display && !Array.isArray(int.co_question_display)
    ? int.co_question_display
    : null;
  const cqHeaderCls = (label: string): string => {
    if (label.includes("Mid Term - I") && !label.includes("II")) return XL.green;
    if (label.includes("Mid Term - II")) return XL.blue;
    if (label === "CO No.") return XL.rose;
    return "bg-[#F2F2F2]";
  };
  const cqHeaders = cq
    ? cq.header_rows.map((hr, i) => ({
        cells: [
          ...hr.map((h) => ({
            label: h.label,
            span: h.span,
            rowSpan: h.row_span,
            cls: cqHeaderCls(h.label),
          })),
          ...(i === 0
            ? [{ label: "Average", rowSpan: cq.header_rows.length, cls: XL.cream }]
            : []),
        ],
      }))
    : [];
  const cqRows = cq
    ? cq.rows.map((r, i) => ({
        cells: [
          r.co_label,
          ...r.cells.map((c) => (c === null ? "" : c)),
          int.co_question_averages[i],
        ] as Cell[],
      }))
    : [];
  const cqColCls = cq
    ? [XL.rose, ...Array.from({ length: cq.num_cols }, () => XL.white), XL.cream]
    : [];

  // CO-PO mapping — ALL POs/PSOs
  const cp = int.co_po;
  const cpColCls = [XL.rose, ...cp.po_ids.map((p) => (p.startsWith("PSO") ? XL.khaki : XL.white)), XL.cream];
  const cpRows = [
    ...cp.rows.map((r) => ({
      cells: [r.co_label, ...cp.po_ids.map((p) => r.values[p]), r.co_average] as Cell[],
    })),
    { bold: true, cells: ["AVG", ...cp.po_ids.map((p) => cp.avg_row[p]), cp.course_avg] as Cell[] },
    { bold: true, cells: ["WEIGHTAGE", ...cp.po_ids.map((p) => cp.weightage_row[p]), ""] as Cell[] },
    {
      bold: true,
      classNames: [XL.rose, ...cp.po_ids.map(() => XL.rose), XL.cream],
      cells: [
        `Course Target Value (${cp.target_pct}% of course Avg.)`,
        ...cp.po_ids.map(() => ""),
        cp.course_target,
      ] as Cell[],
    },
  ];

  // Table 5
  const t5ColCls = [XL.rose, ...INT_Q_ORDER.map((q) => INT_Q_CLS[q]),
    XL.cream, XL.cream, XL.cream, XL.cream, XL.cream, XL.cream];
  const t5Rows = int.table5.map((t) => ({
    cells: [
      t.co_label,
      ...INT_Q_ORDER.map((q) => (q in t.cells ? t.cells[q] : "")),
      t.sub_avg, t.obj_avg, t.asg_avg, t.co_avg, t.co_level, t.attainment,
    ] as Cell[],
  }));

  return (
    <div className="space-y-6 mt-4">
      <SheetTable
        title="Assessment of Continuous Internal Evaluation — Student Marks (computed by the system)"
        headerRows={headerRows}
        rows={studentRows}
        colClasses={studentColCls}
        maxHeight="34rem"
        id="fmt-int-students"
      />
      <SheetTable
        title="Assessment (per question column)"
        headerRows={[{ cells: [{ label: "" }, ...INT_Q_ORDER.map((q) => ({ label: INT_Q_LABEL[q], cls: INT_Q_CLS[q] }))] }]}
        rows={assessRows}
        colClasses={assessColCls}
        id="fmt-int-assessment"
      />
      {cq && (
        <SheetTable
          title="Map the COs with Questions by marking 1 in the respective cells, otherwise leave BLANK (exactly as uploaded)"
          headerRows={cqHeaders}
          rows={cqRows}
          colClasses={cqColCls}
          id="fmt-int-coq"
        />
      )}
      <SheetTable
        title="Map the Course Outcome LEVEL with the Program Outcomes(POs) and Program Specific Outcomes(PSOs)"
        headerRows={[{
          cells: [
            { label: "CO No." },
            ...cp.po_ids.map((p) => ({ label: p, cls: p.startsWith("PSO") ? XL.khaki : XL.rose })),
            { label: "CO Average", cls: XL.cream },
          ],
        }]}
        rows={cpRows}
        colClasses={cpColCls}
        id="fmt-int-copo"
      />
      <SheetTable
        title="CO Attainment (auto-filled from Assessment values)"
        headerRows={[
          {
            cells: [
              { label: "CO No.", rowSpan: 2 },
              { label: "Mid Term - I Subjective", span: 4, cls: XL.green },
              { label: "Mid Term - I Objective", span: 3, cls: XL.green },
              { label: "Mid Term - II Subjective", span: 4, cls: XL.blue },
              { label: "Mid Term - II Objective", span: 3, cls: XL.blue },
              { label: "Assignment", span: 4, cls: XL.lavender },
              { label: "Sub Avg.", rowSpan: 2, cls: XL.cream }, { label: "Obj Avg.", rowSpan: 2, cls: XL.cream },
              { label: "Asg Avg.", rowSpan: 2, cls: XL.cream }, { label: "CO Avg.", rowSpan: 2, cls: XL.cream },
              { label: "CO Level", rowSpan: 2, cls: XL.cream }, { label: "Attainment", rowSpan: 2, cls: XL.cream },
            ],
          },
          { cells: INT_Q_ORDER.map((q) => ({ label: INT_Q_LABEL[q], cls: INT_Q_CLS[q] })) },
        ]}
        rows={t5Rows}
        colClasses={t5ColCls}
        id="fmt-int-table5"
      />
      <SheetTable
        title="CO Averages"
        headerRows={[{ cells: [{ label: "CO No." }, { label: "CO Avg.", cls: XL.cream }] }]}
        rows={int.table5.map((t) => ({ cells: [t.co_label, t.co_avg] as Cell[] }))}
        colClasses={[XL.rose, XL.white]}
        id="fmt-int-coavg"
      />
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   FORMAT: External Evaluation sheet view
   ──────────────────────────────────────────────────────────────── */

const EXT_PA = [
  "pa_co1_a", "pa_co1_b", "pa_co2_a", "pa_co3_a", "pa_co3_b",
  "pa_co4_a", "pa_co4_b", "pa_co5_a", "pa_co5_b", "pa_co6_a",
];
const EXT_PA_LABEL: Record<string, string> = {
  pa_co1_a: "CO-1 a", pa_co1_b: "CO-1 b", pa_co2_a: "CO-2 a",
  pa_co3_a: "CO-3 a", pa_co3_b: "CO-3 b", pa_co4_a: "CO-4 a", pa_co4_b: "CO-4 b",
  pa_co5_a: "CO-5 a", pa_co5_b: "CO-5 b", pa_co6_a: "CO-6 a",
};

function ExternalCOPOTable({ sheets }: { sheets: FormatSheets }) {
  const cp = sheets.internal.co_po;
  const colCls = [XL.rose, ...cp.po_ids.map((p) => (p.startsWith("PSO") ? XL.khaki : XL.white)), XL.cream];
  const rows = [
    ...cp.rows.map((r) => ({
      cells: [r.co_label, ...cp.po_ids.map((p) => r.values[p]), r.co_average] as Cell[],
    })),
    { bold: true, cells: ["AVG", ...cp.po_ids.map((p) => cp.avg_row[p]), cp.course_avg] as Cell[] },
    { bold: true, cells: ["WEIGHTAGE", ...cp.po_ids.map((p) => cp.weightage_row[p]), ""] as Cell[] },
    {
      bold: true,
      classNames: [XL.rose, ...cp.po_ids.map(() => XL.rose), XL.cream],
      cells: [
        `Course Target Value (${cp.target_pct}% of course Avg.)`,
        ...cp.po_ids.map(() => ""),
        cp.course_target,
      ] as Cell[],
    },
  ];
  return (
    <SheetTable
      title="Map the Course Outcome LEVEL with the Program Outcomes(POs) and Program Specific Outcomes(PSOs)"
      headerRows={[{
        cells: [
          { label: "CO No." },
          ...cp.po_ids.map((p) => ({ label: p, cls: p.startsWith("PSO") ? XL.khaki : XL.rose })),
          { label: "CO Average", cls: XL.cream },
        ],
      }]}
      rows={rows}
      colClasses={colCls}
      id="fmt-ext-copo"
    />
  );
}

function FormatExternalTab({
  sheets,
  filename,
}: {
  sheets: FormatSheets;
  filename: string | null;
}) {
  const ext = sheets.external;
  const { setResults } = useStore();
  const { addToast } = useToast();
  const [pendingRoll, setPendingRoll] = useState<string | null>(null);
  const [pendingDrops, setPendingDrops] = useState<number[]>([]);
  const [recalcing, setRecalcing] = useState(false);

  const PB_START = 3 + EXT_PA.length; // first PART-B column index

  const recalc = async (newOverrides: Record<string, number[]>) => {
    if (!filename) {
      addToast("Original file not found — please re-upload the workbook first", "warning");
      return;
    }
    setRecalcing(true);
    try {
      const resp = await formatCalculate({
        filename,
        target_pct: sheets.target_pct,
        benchmark_pct: sheets.benchmark_pct,
        drop_overrides: newOverrides,
      });
      if (resp.data) setResults(resp.data);
      addToast("Recalculated with your drop selection", "success");
    } catch {
      addToast("Recalculation failed — is the backend running?", "error");
    } finally {
      setRecalcing(false);
      setPendingRoll(null);
      setPendingDrops([]);
    }
  };

  const handleCellClick = (ri: number, ci: number) => {
    if (recalcing) return;
    if (ri === 0) return; // max-marks row
    if (ci < PB_START || ci >= PB_START + 6) return; // only PART-B cells
    const s = ext.students[ri - 1];
    if (!s) return;
    const co = ci - PB_START;

    if (pendingRoll && pendingRoll !== s.roll_no) {
      addToast(`Finish selecting the drop for ${pendingRoll} first (or click its orange cell again to cancel)`, "warning");
      return;
    }

    const current = pendingRoll === s.roll_no ? pendingDrops : s.dropped;

    if (current.includes(co)) {
      if (current.length === 2) {
        // un-drop this cell → enter pending state (1 drop left)
        setPendingRoll(s.roll_no);
        setPendingDrops(current.filter((d) => d !== co));
      } else {
        // clicking the remaining dropped cell cancels the edit
        setPendingRoll(null);
        setPendingDrops([]);
        addToast("Edit cancelled", "info");
      }
      return;
    }

    if (current.length === 1) {
      // complete the swap → exactly 2 drops → recalculate instantly
      const newDrops = [...current, co].sort((a, b) => a - b);
      const newOverrides: Record<string, number[]> = {
        ...(ext.drop_overrides || {}),
        [s.roll_no]: newDrops,
      };
      recalc(newOverrides);
    } else {
      addToast("First click one of the orange cells to un-drop it, then click the value you want to drop instead", "info");
    }
  };

  const resetOverrides = () => {
    if (recalcing) return;
    recalc({});
  };

  const overrideCount = Object.keys(ext.drop_overrides || {}).length;

  const studentColCls: (string | undefined)[] = [
    undefined, undefined, undefined,
    ...EXT_PA.map(() => XL.green),
    ...Array.from({ length: 6 }, () => XL.blue),
    ...Array.from({ length: 6 }, () => XL.cream),
  ];

  const PB_CLICK = "cursor-pointer hover:ring-2 hover:ring-orange-500 hover:ring-inset";

  const studentRows = [
    {
      bold: true,
      classNames: Array.from({ length: 25 }, () => XL.peach),
      cells: [
        "", "", "Max. Marks",
        ...EXT_PA.map(() => 2),
        ...Array.from({ length: 6 }, () => 10),
        ...Array.from({ length: 6 }, (_, i) => ext.final_max[`CO${i + 1}`]),
      ] as Cell[],
    },
    ...ext.students.map((s) => {
      const ab = s.ab_cells || [];
      const isPending = pendingRoll === s.roll_no;
      const drops = isPending ? pendingDrops : s.dropped;
      const cells: Cell[] = [
        s.sno, s.roll_no,
        s.drop_overridden ? `${s.name} ✎` : s.name,
        ...EXT_PA.map((q) => (ab.includes(q) ? "AB" : s.part_a[q])),
        ...Array.from({ length: 6 }, (_, i) => {
          const q = `pb_co${i + 1}`;
          return ab.includes(q) ? "AB" : s.part_b[q];
        }),
        // absent students show AB in every Final CO column (as in the
        // faculty workbook) — AB is never counted as attempted
        ...Array.from({ length: 6 }, (_, i) =>
          s.is_absent ? "AB" : s.final_cos[`CO${i + 1}`]
        ),
      ];
      const classNames: (string | undefined)[] = cells.map(() => undefined);
      for (let i = 0; i < 6; i++) {
        const base = drops.includes(i) ? ORANGE_CELL : XL.blue;
        const pend = isPending ? " ring-2 ring-orange-500 ring-inset" : "";
        classNames[PB_START + i] = `${base} ${PB_CLICK}${pend}`;
      }
      return { cells, classNames };
    }),
  ];

  const headerRows: { cells: HeaderCell[] }[] = [
    {
      cells: [
        { label: "S. No.", rowSpan: 2 }, { label: "Roll No.", rowSpan: 2 },
        { label: "Name of the Student", rowSpan: 2 },
        { label: "PART - A Question No. 1 (2 Marks each)", span: 10, cls: XL.green },
        { label: "PART B - Question No. 2 to 7 (10 Marks each)", span: 6, cls: XL.blue },
        { label: "Final COs", span: 6, cls: XL.cream },
      ],
    },
    {
      cells: [
        ...EXT_PA.map((q) => ({ label: EXT_PA_LABEL[q], cls: XL.green })),
        ...Array.from({ length: 6 }, (_, i) => ({ label: `CO-${i + 1}`, cls: XL.blue })),
        ...Array.from({ length: 6 }, (_, i) => ({ label: `CO-${i + 1}`, cls: XL.cream })),
      ],
    },
  ];

  const cols: { key: string; label: string; cls: string }[] = [
    ...EXT_PA.map((q) => ({ key: q, label: EXT_PA_LABEL[q], cls: XL.green })),
    ...Array.from({ length: 6 }, (_, i) => ({ key: `pb_co${i + 1}`, label: `PB CO-${i + 1}`, cls: XL.blue })),
    ...Array.from({ length: 6 }, (_, i) => ({ key: `final_co${i + 1}`, label: `Final CO-${i + 1}`, cls: XL.cream })),
  ];
  const a = ext.assessment;
  const rowOf = (label: string, key: "attempted" | "benchmark" | "scored" | "pct" | "attainment") => ({
    cells: [label, ...cols.map((c) => a[c.key]?.[key] as Cell)] as Cell[],
  });
  const assessRows = [
    rowOf("No. of students attempted", "attempted"),
    rowOf("Benchmark marks", "benchmark"),
    rowOf("No. of students scored >= benchmark", "scored"),
    rowOf("Assessment", "pct"),
    rowOf("Attainment", "attainment"),
  ];
  const assessColCls = [XL.rose, ...cols.map((c) => c.cls)];

  const mapRows = ext.mapping_display.map((r, i) => ({
    cells: [r.co_label, ...r.cells.map((c) => (c === null ? "" : c)), ext.mapping_averages[i]] as Cell[],
  }));
  const mapColCls = [XL.rose,
    ...EXT_PA.map(() => XL.white), ...Array.from({ length: 6 }, () => XL.white), XL.cream];

  const ftCols = [...EXT_PA, ...Array.from({ length: 6 }, (_, i) => `pb_co${i + 1}`)];
  const ftRows = ext.final_table.map((t) => ({
    cells: [
      t.co_label,
      ...ftCols.map((q) => (q in t.cells ? t.cells[q] : "")),
      t.co_avg, t.co_level, t.attainment,
    ] as Cell[],
  }));
  const ftColCls = [XL.rose, ...EXT_PA.map(() => XL.green),
    ...Array.from({ length: 6 }, () => XL.blue), XL.cream, XL.cream, XL.cream];

  return (
    <div className="space-y-6 mt-4">
      <div className="px-3 py-2 rounded-lg bg-orange-500/10 border border-orange-500/30 text-xs text-orange-200 space-y-1">
        <p>
          In PART B, the system automatically keeps the <strong>highest 4</strong> of the 6 CO values;
          the <strong>2 least values</strong> are marked <span className={`px-1.5 py-0.5 rounded ${ORANGE_CELL}`}>orange</span> and
          excluded from the Final COs.
        </p>
        <p>
          <strong>Manual override:</strong> to change which value is dropped (e.g. on ties), click the{" "}
          <span className={`px-1.5 py-0.5 rounded ${ORANGE_CELL}`}>orange</span> cell you want to KEEP,
          then click the value to drop instead — everything recalculates instantly.
          Students edited manually are marked with ✎.
        </p>
        <div className="flex items-center gap-3 pt-1">
          {recalcing && (
            <span className="font-semibold text-orange-100 animate-pulse">Recalculating…</span>
          )}
          {pendingRoll && !recalcing && (
            <span className="font-semibold text-orange-100">
              Now click the PART-B value to drop for {pendingRoll} (or click its orange cell to cancel)
            </span>
          )}
          {overrideCount > 0 && !recalcing && (
            <button
              onClick={resetOverrides}
              className="px-2 py-1 rounded bg-orange-500/30 hover:bg-orange-500/50 text-orange-100 font-semibold"
            >
              Reset {overrideCount} manual drop selection{overrideCount > 1 ? "s" : ""} to automatic
            </button>
          )}
        </div>
      </div>
      <SheetTable
        title="Semester End Examinations (SEE) — Marks Award List (Final COs computed by the system; click PART-B cells to change drops)"
        headerRows={headerRows}
        rows={studentRows}
        colClasses={studentColCls}
        maxHeight="34rem"
        id="fmt-ext-students"
        onCellClick={handleCellClick}
      />
      <SheetTable
        title="Assessment (per question column)"
        headerRows={[{ cells: [{ label: "" }, ...cols.map((c) => ({ label: c.label, cls: c.cls }))] }]}
        rows={assessRows}
        colClasses={assessColCls}
        id="fmt-ext-assessment"
      />
      <SheetTable
        title="Map the COs with Questions by marking 1 in the respective cells, otherwise leave BLANK (as uploaded)"
        headerRows={[
          {
            cells: [
              { label: "CO No." },
              ...EXT_PA.map((q) => ({ label: EXT_PA_LABEL[q], cls: XL.green })),
              ...Array.from({ length: 6 }, (_, i) => ({ label: `PB CO-${i + 1}`, cls: XL.blue })),
              { label: "Average", cls: XL.cream },
            ],
          },
        ]}
        rows={mapRows}
        colClasses={mapColCls}
        id="fmt-ext-mapping"
      />
      <ExternalCOPOTable sheets={sheets} />
      <SheetTable
        title="CO Attainment (auto-filled from Assessment values)"
        headerRows={[
          {
            cells: [
              { label: "CO No." },
              ...EXT_PA.map((q) => ({ label: EXT_PA_LABEL[q], cls: XL.green })),
              ...Array.from({ length: 6 }, (_, i) => ({ label: `PB CO-${i + 1}`, cls: XL.blue })),
              { label: "CO Avg.", cls: XL.cream }, { label: "CO Level", cls: XL.cream },
              { label: "Attainment", cls: XL.cream },
            ],
          },
        ]}
        rows={ftRows}
        colClasses={ftColCls}
        id="fmt-ext-table5"
      />
      <SheetTable
        title="CO Averages"
        headerRows={[{ cells: [{ label: "CO No." }, { label: "CO Avg.", cls: XL.cream }] }]}
        rows={ext.final_table.map((t) => ({ cells: [t.co_label, t.co_avg] as Cell[] }))}
        colClasses={[XL.rose, XL.white]}
        id="fmt-ext-coavg"
      />
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   FORMAT: Course End Survey sheet view
   ──────────────────────────────────────────────────────────────── */

const LEVEL_CLS = ["bg-[#F2DCDB]", "bg-[#DAEEF3]", "bg-[#EBF1DE]", "bg-[#DCE6F1]", "bg-[#FDE9D9]"];

function FormatSurveyTab({ sheets }: { sheets: FormatSheets }) {
  const rows = sheets.survey.rows.map((r) => ({
    cells: [
      r.co_label, r.description, r.num_students,
      r.levels["5"], r.levels["4"], r.levels["3"], r.levels["2"], r.levels["1"],
      r.level, r.pct,
    ] as Cell[],
  }));
  const colCls = [XL.rose, XL.white, XL.green, ...LEVEL_CLS, XL.lavender, XL.lavender];
  return (
    <div className="mt-4">
      <SheetTable
        title="INDIRECT ASSESSMENT — COURSE END SURVEY (Level and % age computed by the system)"
        headerRows={[
          {
            cells: [
              { label: "CO No.", rowSpan: 2 }, { label: "Description", rowSpan: 2 },
              { label: "No. of Students", rowSpan: 2, cls: XL.green },
              { label: "Levels", span: 5, cls: XL.khaki },
              { label: "Level", rowSpan: 2, cls: XL.lavender }, { label: "% age", rowSpan: 2, cls: XL.lavender },
            ],
          },
          { cells: ["5", "4", "3", "2", "1"].map((l, i) => ({ label: l, cls: LEVEL_CLS[i] })) },
        ]}
        rows={rows}
        id="fmt-survey"
        colClasses={colCls}
      />
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   Legacy faculty tables (old workbook uploads)
   ──────────────────────────────────────────────────────────────── */

function Table4Component({ table4 }: { table4: Table4Result }) {
  const poDisplay = table4.po_ids; // ALWAYS every PO/PSO column
  const rows = [
    ...table4.co_ids.map((co) => ({
      cells: [
        co,
        ...poDisplay.map((po) => {
          const val = table4.mapping[co]?.[po];
          return val && val > 0 ? val : "";
        }),
        table4.co_averages[co] || 0,
      ] as Cell[],
    })),
    { bold: true, cells: ["AVG", ...poDisplay.map((po) => table4.po_averages[po] ?? 0), table4.course_avg] as Cell[] },
    { bold: true, cells: ["WEIGHTAGE", ...poDisplay.map((po) => table4.po_weightages[po] ?? 0), ""] as Cell[] },
    { bold: true, cells: ["Course Target", ...poDisplay.map(() => ""), table4.course_target] as Cell[] },
  ];
  return (
    <SheetTable
      title="Map the Course Outcome LEVEL with the Program Outcomes(POs) and Program Specific Outcomes(PSOs)"
      headerRows={[{ cells: [{ label: "CO No." }, ...poDisplay.map((p) => ({ label: p })), { label: "CO Average", cls: XL.cream }] }]}
      rows={rows}
      id="table4"
    />
  );
}

function Table5Component({ table5, evalType }: { table5: Table5Result; evalType: string }) {
  const headers =
    evalType === "internal"
      ? ["CO No.", "Sub Avg", "Obj Avg", "Asg Avg", "CO Avg", "CO Level", "Attainment"]
      : ["CO No.", "CO Avg", "CO Level", "Attainment"];
  const rows = table5.co_results.map((cr) => ({
    cells:
      evalType === "internal"
        ? ([cr.co_id, cr.sub_avg, cr.obj_avg, cr.asg_avg, cr.co_avg, cr.co_level, cr.attainment] as Cell[])
        : ([cr.co_id, cr.co_avg, cr.co_level, cr.attainment] as Cell[]),
  }));
  return (
    <SheetTable
      title="CO Attainment Summary"
      headerRows={[{ cells: headers.map((h) => ({ label: h })) }]}
      rows={rows}
      id={`table5-${evalType}`}
    />
  );
}

/* ────────────────────────────────────────────────────────────────
   Total Attainment Tab
   ──────────────────────────────────────────────────────────────── */

function TotalAttainmentTab({ data }: { data: TotalAttainmentResult }) {
  const mk = (rows: Cell[][], boldLast = true) =>
    rows.map((cells, i) => ({ cells, bold: boldLast && i === rows.length - 1 }));

  const directPct = mk([
    ...data.direct_pct.map((r) => [r.co_id, r.cie, r.see, r.total] as Cell[]),
    ["Average of CO", data.direct_pct_avg.cie, data.direct_pct_avg.see, data.direct_pct_avg.total],
  ]);
  const indirectPct = mk([
    ...data.indirect_pct.map((r) => [r.co_id, r.survey_pct] as Cell[]),
    ["Average of CO", data.indirect_pct_avg || 0],
  ]);
  const totalPct = mk([
    ...data.total_pct.map((r) => [r.co_id, r.direct, r.indirect, r.total] as Cell[]),
    ["Average of CO", data.total_pct_avg.direct, data.total_pct_avg.indirect, data.total_pct_avg.total],
  ]);
  const coursePct = mk(
    data.course_att_pct_analysis.map(
      (r) => [r.co_id, r.co_average, r.co_target, r.attained, r.target_achieved] as Cell[]
    ),
    false
  );
  const directLvl = mk([
    ...data.direct_levels.map((r) => [r.co_id, r.cie, r.see, r.total] as Cell[]),
    ["Average of CO", data.direct_levels_avg.cie, data.direct_levels_avg.see, data.direct_levels_avg.total],
  ]);
  const indirectLvl = mk([
    ...data.indirect_levels.map((r) => [r.co_id, r.survey_grade] as Cell[]),
    ["Average of CO", data.indirect_levels_avg || 0],
  ]);
  const totalLvl = mk([
    ...data.total_levels.map((r) => [r.co_id, r.direct, r.indirect, r.total] as Cell[]),
    ["Average of CO", data.total_levels_avg.direct, data.total_levels_avg.indirect, data.total_levels_avg.total],
  ]);
  const courseLvl = mk(
    data.course_att_levels_analysis.map(
      (r) => [r.co_id, r.co_avg, r.co_target, r.attained, r.target_achieved] as Cell[]
    ),
    false
  );

  const h = (labels: string[], cls?: string) => [{ cells: labels.map((l) => ({ label: l, cls })) }];

  return (
    <div className="space-y-4">
      <div className="px-2 py-3 rounded-lg bg-white/5 border border-white/10">
        <p className="text-xs text-white/60">
          CO target set = % of (CO average obtained during mapping of CO Vs PO &amp; PSO)
        </p>
        <p className="text-xs text-white/60">
          Total Marks % = CIE (40%) + SEE (60%) &nbsp;|&nbsp; Total Attainment = Direct (80%) + Indirect (20%)
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <SheetTable title="Direct attainment %" headerRows={h(["CO No.", "CIE", "SEE", "Total"], XL.green)} rows={directPct} id="ta-direct-pct" />
        <SheetTable title="Indirect attainment %" headerRows={h(["CO No.", "Course End Survey"], XL.cream)} rows={indirectPct} id="ta-indirect-pct" />
        <SheetTable title="Total attainment %" headerRows={h(["CO No.", "Direct", "Indirect", "Total"], XL.rose)} rows={totalPct} id="ta-total-pct" />
        <SheetTable title="Course Attainment % Analysis" headerRows={h(["CO No.", "CO Average", "CO Target", "Attained", "Target Achieved"], XL.lavender)} rows={coursePct} id="ta-course-att-pct" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-4">
        <SheetTable title="Direct attainment" headerRows={h(["CO No.", "CIE", "SEE", "Total"], XL.green)} rows={directLvl} id="ta-direct-lvl" />
        <SheetTable title="Indirect attainment" headerRows={h(["CO No.", "Course End Survey"], XL.cream)} rows={indirectLvl} id="ta-indirect-lvl" />
        <SheetTable title="Total attainment" headerRows={h(["CO No.", "Direct", "Indirect", "Total"], XL.rose)} rows={totalLvl} id="ta-total-lvl" />
        <SheetTable title="Course Attainment Levels Analysis" headerRows={h(["CO No.", "CO Average", "CO Target", "Attained", "Target Achieved"], XL.lavender)} rows={courseLvl} id="ta-course-att-lvl" />
      </div>

      {data.po_results && data.po_results.length > 0 && (
        <SheetTable
          title="Course Contribution towards POs and PSOs attainment (ASSESSMENT OF POs and PSOs through the COURSE)"
          headerRows={[
            {
              cells: [
                { label: "" },
                ...data.po_results.map((r) => ({
                  label: r.po_id,
                  cls: r.po_id.startsWith("PSO") ? XL.khaki : XL.rose,
                })),
              ],
            },
          ]}
          rows={[
            { cells: ["PO Avg", ...data.po_results.map((r) => r.mapping_avg)] as Cell[] },
            { cells: ["PO Attainment", ...data.po_results.map((r) => r.attainment_value)] as Cell[] },
            { cells: ["PO Target", ...data.po_results.map((r) => r.target_value)] as Cell[] },
            { cells: ["Target Achieved", ...data.po_results.map((r) => r.target_met)] as Cell[] },
          ]}
          colClasses={[XL.rose, ...data.po_results.map((r) => (r.po_id.startsWith("PSO") ? XL.khaki : XL.white))]}
          id="ta-po-contribution"
        />
      )}
    </div>
  );
}

/* ────────────────────────────────────────────────────────────────
   Legacy Survey tab
   ──────────────────────────────────────────────────────────────── */

function SurveyTab({ data }: { data: CalculationData }) {
  if (!data.survey?.responses?.length) {
    return <p className="text-white/50 py-8 text-center">No survey data available.</p>;
  }
  return (
    <SheetTable
      title="Course End Survey Results"
      headerRows={[
        { cells: ["CO No.", "5", "4", "3", "2", "1", "Total", "Level", "% age"].map((l) => ({ label: l })) },
      ]}
      rows={data.survey.responses.map((r) => ({
        cells: [
          r.co_id, r.strongly_agree, r.agree, r.neutral, r.disagree, r.strongly_disagree,
          r.total_responses, r.grade, r.percentage,
        ] as Cell[],
      }))}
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
  const { calculationData, setResults, uploadedFilename } = useStore();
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
        // Demo mode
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
      link.download = reportFilename || "CO-PO_Final_Report.xlsx";
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      addToast("Final Excel sheet downloaded!", "success");
    } catch {
      addToast("Download unavailable — run calculations first", "warning");
    }
  };

  const data = calculationData;
  const sheets = data?.sheets;
  const sourceFilename = data?.source_filename || uploadedFilename;

  return (
    <div className="relative min-h-screen">
      <div className="relative max-w-[120rem] mx-auto px-4 sm:px-6 lg:px-8 py-12">
        {/* Header */}
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 mb-8">
          <div>
            <h1 className="text-4xl font-bold" id="results-title">
              CO-PO MAPPING
            </h1>
            <p className="text-muted-foreground mt-1">
              Faculty-accurate results computed by the system from the uploaded raw marks
            </p>
          </div>
          <Button variant="gradient" onClick={handleFullDownload} id="btn-full-download">
            <Download className="w-4 h-4" />
            Download Final Excel Sheet
          </Button>
        </div>

        {/* Demo Mode Banner */}
        {isDemo && !loading && (
          <div className="mb-6 flex items-center gap-3 px-4 py-3 rounded-xl bg-amber-500/10 border border-amber-500/20">
            <AlertCircle className="w-5 h-5 text-amber-400 flex-shrink-0" />
            <p className="text-sm text-amber-200">
              <strong>Demo Mode</strong> — Upload a workbook and run calculations to see real results.
            </p>
          </div>
        )}

        {loading ? (
          <TableSkeleton rows={8} cols={8} />
        ) : !isDemo && data ? (
          <div className="rounded-2xl border border-white/10 bg-[#1a1025] p-6" id="results-card">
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
                {sheets ? (
                  <FormatInternalTab sheets={sheets} />
                ) : (
                  <div className="space-y-6 mt-4">
                    {data.internal_eval?.table5 && (
                      <Table5Component table5={data.internal_eval.table5} evalType="internal" />
                    )}
                    {data.internal_eval?.table4 && (
                      <Table4Component table4={data.internal_eval.table4} />
                    )}
                  </div>
                )}
              </TabsContent>

              <TabsContent value="external">
                {sheets ? (
                  <FormatExternalTab sheets={sheets} filename={sourceFilename} />
                ) : (
                  <div className="space-y-6 mt-4">
                    {data.external_eval?.table5 && (
                      <Table5Component table5={data.external_eval.table5} evalType="external" />
                    )}
                    {data.external_eval?.table4 && (
                      <Table4Component table4={data.external_eval.table4} />
                    )}
                  </div>
                )}
              </TabsContent>

              <TabsContent value="survey">
                {sheets ? (
                  <FormatSurveyTab sheets={sheets} />
                ) : (
                  <div className="mt-4">
                    <SurveyTab data={data} />
                  </div>
                )}
              </TabsContent>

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
          </div>
        ) : (
          <div className="text-center py-16">
            <div className="mx-auto w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mb-4">
              <Calculator className="w-8 h-8 text-white/30" />
            </div>
            <h2 className="text-xl font-semibold text-white/70 mb-2">No Results Yet</h2>
            <p className="text-white/40">Upload a workbook and run calculations to see the attainment report.</p>
          </div>
        )}
      </div>
    </div>
  );
}
