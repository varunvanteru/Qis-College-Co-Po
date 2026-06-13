"use client";

import { cn } from "@/lib/utils";
import { motion } from "framer-motion";

interface ProgressBarProps {
  value: number; // 0-100
  className?: string;
  label?: string;
  showPercentage?: boolean;
  variant?: "default" | "gradient" | "success";
  id?: string;
}

export function ProgressBar({
  value,
  className,
  label,
  showPercentage = true,
  variant = "default",
  id = "progress-bar",
}: ProgressBarProps) {
  const clampedValue = Math.min(100, Math.max(0, value));

  const barColors = {
    default: "bg-primary",
    gradient: "gradient-primary",
    success: "bg-emerald-500",
  };

  return (
    <div className={cn("w-full", className)} id={id}>
      {(label || showPercentage) && (
        <div className="flex items-center justify-between mb-2">
          {label && (
            <span className="text-sm font-medium text-foreground">{label}</span>
          )}
          {showPercentage && (
            <span className="text-sm font-semibold text-muted-foreground">
              {Math.round(clampedValue)}%
            </span>
          )}
        </div>
      )}
      <div className="h-2.5 w-full rounded-full bg-muted overflow-hidden">
        <motion.div
          className={cn("h-full rounded-full", barColors[variant])}
          initial={{ width: 0 }}
          animate={{ width: `${clampedValue}%` }}
          transition={{ duration: 0.5, ease: "easeOut" }}
        />
      </div>
    </div>
  );
}
