"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import { Upload, FileSpreadsheet, AlertTriangle } from "lucide-react";
import { Button } from "./Button";

interface EmptyStateProps {
  icon?: "upload" | "file" | "warning";
  title?: string;
  description?: string;
  ctaText?: string;
  ctaHref?: string;
}

const icons = {
  upload: Upload,
  file: FileSpreadsheet,
  warning: AlertTriangle,
};

export function EmptyState({
  icon = "upload",
  title = "No Data Available",
  description = "Upload a workbook and run calculations to see your attainment results here.",
  ctaText = "Upload Workbook",
  ctaHref = "/upload",
}: EmptyStateProps) {
  const Icon = icons[icon];

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      className="flex flex-col items-center justify-center py-16 px-6"
    >
      <div className="w-20 h-20 rounded-2xl bg-primary/10 flex items-center justify-center mb-6">
        <Icon className="w-10 h-10 text-primary/60" />
      </div>
      <h3 className="text-xl font-semibold text-foreground mb-2">{title}</h3>
      <p className="text-muted-foreground text-center max-w-md mb-6">
        {description}
      </p>
      <Link href={ctaHref}>
        <Button variant="gradient" id="btn-empty-cta">
          <Upload className="w-4 h-4" />
          {ctaText}
        </Button>
      </Link>
    </motion.div>
  );
}
