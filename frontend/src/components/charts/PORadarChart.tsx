"use client";

import React from "react";
import {
  RadarChart,
  PolarGrid,
  PolarAngleAxis,
  PolarRadiusAxis,
  Radar,
  ResponsiveContainer,
  Tooltip,
  Legend,
} from "recharts";

interface PORadarData {
  subject: string;
  attainment: number;
  target: number;
}

interface PORadarChartProps {
  data: PORadarData[];
  id?: string;
}

export function PORadarChart({ data, id = "po-radar-chart" }: PORadarChartProps) {
  return (
    <div className="w-full h-[400px]" id={id}>
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart cx="50%" cy="50%" outerRadius="75%" data={data}>
          <PolarGrid
            stroke="hsl(230, 20%, 22%)"
            strokeDasharray="3 3"
          />
          <PolarAngleAxis
            dataKey="subject"
            stroke="hsl(230, 15%, 55%)"
            fontSize={11}
            tickLine={false}
          />
          <PolarRadiusAxis
            angle={90}
            domain={[0, 3]}
            stroke="hsl(230, 20%, 25%)"
            fontSize={10}
            tickCount={4}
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
          <Radar
            name="Attainment"
            dataKey="attainment"
            stroke="hsl(245, 58%, 65%)"
            fill="hsl(245, 58%, 65%)"
            fillOpacity={0.25}
            strokeWidth={2}
          />
          <Radar
            name="Target"
            dataKey="target"
            stroke="hsl(35, 92%, 55%)"
            fill="hsl(35, 92%, 55%)"
            fillOpacity={0.08}
            strokeWidth={2}
            strokeDasharray="5 5"
          />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  );
}
