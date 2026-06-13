"use client";

import React from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";

interface ComparisonData {
  co: string;
  direct: number;
  indirect: number;
  total: number;
}

interface AttainmentComparisonChartProps {
  data: ComparisonData[];
  id?: string;
}

export function AttainmentComparisonChart({
  data,
  id = "attainment-comparison-chart",
}: AttainmentComparisonChartProps) {
  return (
    <div className="w-full h-[350px]" id={id}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
          barGap={4}
        >
          <CartesianGrid
            strokeDasharray="3 3"
            stroke="hsl(230, 20%, 20%)"
            strokeOpacity={0.5}
          />
          <XAxis
            dataKey="co"
            stroke="hsl(230, 15%, 60%)"
            fontSize={12}
            tickLine={false}
            axisLine={false}
          />
          <YAxis
            stroke="hsl(230, 15%, 60%)"
            fontSize={12}
            tickLine={false}
            axisLine={false}
            domain={[0, 3]}
            ticks={[0, 1, 2, 3]}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(230, 25%, 12%)",
              border: "1px solid hsl(230, 20%, 20%)",
              borderRadius: "12px",
              padding: "12px 16px",
              boxShadow: "0 20px 40px rgba(0,0,0,0.3)",
            }}
            labelStyle={{ color: "hsl(210, 40%, 98%)", fontWeight: 600 }}
          />
          <Legend
            wrapperStyle={{ paddingTop: "20px" }}
            formatter={(value: string) => (
              <span style={{ color: "hsl(230, 15%, 60%)", fontSize: 12 }}>{value}</span>
            )}
          />
          <Bar
            dataKey="direct"
            name="Direct Attainment"
            fill="hsl(245, 58%, 65%)"
            radius={[4, 4, 0, 0]}
          />
          <Bar
            dataKey="indirect"
            name="Indirect Attainment"
            fill="hsl(280, 65%, 65%)"
            radius={[4, 4, 0, 0]}
          />
          <Bar
            dataKey="total"
            name="Total Attainment"
            fill="hsl(160, 84%, 50%)"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
