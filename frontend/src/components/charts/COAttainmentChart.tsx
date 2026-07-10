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
  ReferenceLine,
} from "recharts";

interface COAttainmentData {
  co: string;
  cie: number;
  see: number;
  total: number;
  target: number;
  attained: boolean;
}

interface COAttainmentChartProps {
  data: COAttainmentData[];
  id?: string;
}

export function COAttainmentChart({ data, id = "co-attainment-chart" }: COAttainmentChartProps) {
  const targetValue = data.length > 0 ? data[0].target : 50;

  return (
    <div className="w-full h-[400px]" id={id}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 20, right: 30, left: 20, bottom: 5 }}
          barGap={2}
          barCategoryGap="20%"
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
            domain={[0, 100]}
            tickFormatter={(value) => `${value}%`}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "hsl(230, 25%, 12%)",
              border: "1px solid hsl(230, 20%, 20%)",
              borderRadius: "12px",
              padding: "12px 16px",
              boxShadow: "0 20px 40px rgba(0,0,0,0.3)",
            }}
            labelStyle={{ color: "hsl(210, 40%, 98%)", fontWeight: 600, marginBottom: 4 }}
            itemStyle={{ color: "hsl(210, 40%, 90%)" }}
            formatter={(value: number) => [`${value.toFixed(1)}%`]}
            cursor={{ fill: "hsl(245, 58%, 51%, 0.08)" }}
          />
          <Legend
            wrapperStyle={{ paddingTop: "20px" }}
            formatter={(value: string) => (
              <span style={{ color: "hsl(230, 15%, 60%)", fontSize: 12 }}>{value}</span>
            )}
          />
          <ReferenceLine
            y={targetValue}
            stroke="hsl(35, 92%, 55%)"
            strokeDasharray="8 4"
            strokeWidth={2}
            label={{
              value: `Target: ${targetValue}%`,
              position: "right",
              fill: "hsl(35, 92%, 55%)",
              fontSize: 11,
            }}
          />
          <Bar
            dataKey="cie"
            name="CIE %"
            fill="hsl(245, 58%, 65%)"
            radius={[4, 4, 0, 0]}
          />
          <Bar
            dataKey="see"
            name="SEE %"
            fill="hsl(280, 65%, 65%)"
            radius={[4, 4, 0, 0]}
          />
          <Bar
            dataKey="total"
            name="Total %"
            fill="hsl(160, 84%, 50%)"
            radius={[4, 4, 0, 0]}
          />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
