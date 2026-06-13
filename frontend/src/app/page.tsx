"use client";

import React from "react";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  Upload,
  Cpu,
  Download,
  CheckCircle,
  Layers,
  Zap,
  ArrowRight,
  BarChart3,
  FileSpreadsheet,
  Target,
} from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card, CardContent } from "@/components/ui/Card";

const fadeInUp = {
  initial: { opacity: 0, y: 30 },
  animate: { opacity: 1, y: 0 },
};

const staggerContainer = {
  animate: {
    transition: {
      staggerChildren: 0.15,
    },
  },
};

const features = [
  {
    icon: Upload,
    title: "Upload Workbook",
    description:
      "Drag & drop your Excel workbook containing student marks, internal, and external evaluation data.",
    step: "01",
    color: "from-indigo-500 to-blue-500",
    shadowColor: "shadow-indigo-500/20",
  },
  {
    icon: Cpu,
    title: "Auto-Calculate",
    description:
      "Our engine processes all sheets — CIE, SEE, surveys — and computes attainment levels automatically.",
    step: "02",
    color: "from-purple-500 to-violet-500",
    shadowColor: "shadow-purple-500/20",
  },
  {
    icon: Download,
    title: "Download Report",
    description:
      "Get a comprehensive Excel report with CO attainment, PO mapping, and detailed analytics.",
    step: "03",
    color: "from-emerald-500 to-teal-500",
    shadowColor: "shadow-emerald-500/20",
  },
];

const stats = [
  {
    icon: CheckCircle,
    value: "100%",
    label: "Formula Accuracy",
    description: "Exact replication of manual calculations",
  },
  {
    icon: Layers,
    value: "CO1-CO8",
    label: "Full CO Support",
    description: "Support for up to 8 course outcomes",
  },
  {
    icon: Zap,
    value: "Instant",
    label: "Report Generation",
    description: "Process complete workbooks in seconds",
  },
  {
    icon: Target,
    value: "PO1-PO12",
    label: "PO/PSO Mapping",
    description: "Complete PO and PSO attainment analysis",
  },
];

export default function LandingPage() {
  return (
    <div className="relative overflow-hidden">
      {/* Background Effects */}
      <div className="absolute inset-0 gradient-mesh pointer-events-none" />
      <div className="absolute top-0 left-1/2 -translate-x-1/2 w-[800px] h-[600px] bg-indigo-500/5 rounded-full blur-3xl pointer-events-none" />

      {/* Floating orbs */}
      <motion.div
        animate={{ y: [-20, 20, -20], x: [-10, 10, -10] }}
        transition={{ duration: 8, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-32 left-20 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none"
      />
      <motion.div
        animate={{ y: [20, -20, 20], x: [10, -10, 10] }}
        transition={{ duration: 10, repeat: Infinity, ease: "easeInOut" }}
        className="absolute top-64 right-20 w-48 h-48 bg-purple-500/10 rounded-full blur-3xl pointer-events-none"
      />

      {/* Hero Section */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-20 pb-32" id="hero">
        <motion.div
          variants={staggerContainer}
          initial="initial"
          animate="animate"
          className="text-center max-w-4xl mx-auto"
        >
          {/* Badge */}
          <motion.div variants={fadeInUp} transition={{ duration: 0.5 }}>
            <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-sm font-medium bg-primary/10 text-primary border border-primary/20 mb-8">
              <Zap className="w-3.5 h-3.5" />
              Automated OBE Attainment Analysis
            </span>
          </motion.div>

          {/* Main Title */}
          <motion.h1
            variants={fadeInUp}
            transition={{ duration: 0.5, delay: 0.1 }}
            className="text-5xl sm:text-6xl lg:text-7xl font-bold leading-tight tracking-tight mb-6"
            id="hero-title"
          >
            Automated{" "}
            <span className="gradient-text">CO-PO</span>
            <br />
            Attainment System
          </motion.h1>

          {/* Subtitle */}
          <motion.p
            variants={fadeInUp}
            transition={{ duration: 0.5, delay: 0.2 }}
            className="text-xl sm:text-2xl text-muted-foreground max-w-2xl mx-auto mb-10 leading-relaxed"
            id="hero-subtitle"
          >
            Transform Excel workbooks into comprehensive attainment reports with
            a single click
          </motion.p>

          {/* CTA Buttons */}
          <motion.div
            variants={fadeInUp}
            transition={{ duration: 0.5, delay: 0.3 }}
            className="flex flex-col sm:flex-row items-center justify-center gap-4"
          >
            <Link href="/upload">
              <Button variant="gradient" size="xl" id="cta-upload">
                <Upload className="w-5 h-5" />
                Upload Workbook
                <ArrowRight className="w-5 h-5" />
              </Button>
            </Link>
            <Link href="/dashboard">
              <Button variant="outline" size="xl" id="cta-dashboard">
                <BarChart3 className="w-5 h-5" />
                View Dashboard
              </Button>
            </Link>
          </motion.div>
        </motion.div>
      </section>

      {/* Features Section */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-24" id="features">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            How It Works
          </h2>
          <p className="text-muted-foreground text-lg max-w-xl mx-auto">
            Three simple steps to generate your attainment report
          </p>
        </motion.div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
          {features.map((feature, index) => {
            const Icon = feature.icon;
            return (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 30 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: index * 0.15 }}
              >
                <Card
                  glass
                  hover
                  className="relative overflow-hidden h-full"
                  id={`feature-card-${index}`}
                >
                  {/* Step number */}
                  <div className="absolute top-4 right-4 text-6xl font-black text-muted-foreground/5">
                    {feature.step}
                  </div>

                  <CardContent className="p-8 relative">
                    {/* Icon */}
                    <div
                      className={`w-14 h-14 rounded-2xl bg-gradient-to-br ${feature.color} flex items-center justify-center mb-6 shadow-lg ${feature.shadowColor}`}
                    >
                      <Icon className="w-7 h-7 text-white" />
                    </div>

                    <h3 className="text-xl font-bold mb-3">{feature.title}</h3>
                    <p className="text-muted-foreground leading-relaxed">
                      {feature.description}
                    </p>
                  </CardContent>

                  {/* Connector arrow (not for last card) */}
                  {index < features.length - 1 && (
                    <div className="hidden md:block absolute -right-4 top-1/2 -translate-y-1/2 z-10">
                      <ArrowRight className="w-8 h-8 text-muted-foreground/20" />
                    </div>
                  )}
                </Card>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Stats Section */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-24" id="stats">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
          className="text-center mb-16"
        >
          <h2 className="text-3xl sm:text-4xl font-bold mb-4">
            Built for Accuracy
          </h2>
          <p className="text-muted-foreground text-lg max-w-xl mx-auto">
            Every calculation mirrors the manual Excel process — guaranteed
          </p>
        </motion.div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {stats.map((stat, index) => {
            const Icon = stat.icon;
            return (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: index * 0.1 }}
              >
                <Card glass hover className="text-center h-full" id={`stat-card-${index}`}>
                  <CardContent className="p-8">
                    <div className="w-12 h-12 rounded-xl bg-primary/10 flex items-center justify-center mx-auto mb-4">
                      <Icon className="w-6 h-6 text-primary" />
                    </div>
                    <div className="text-3xl font-bold gradient-text mb-1">
                      {stat.value}
                    </div>
                    <div className="text-sm font-semibold text-foreground mb-1">
                      {stat.label}
                    </div>
                    <div className="text-xs text-muted-foreground">
                      {stat.description}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            );
          })}
        </div>
      </section>

      {/* Bottom CTA */}
      <section className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-24" id="bottom-cta">
        <motion.div
          initial={{ opacity: 0, scale: 0.95 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          transition={{ duration: 0.5 }}
        >
          <Card glass className="overflow-hidden">
            <CardContent className="p-12 text-center relative">
              {/* Background glow */}
              <div className="absolute inset-0 gradient-mesh opacity-50" />

              <div className="relative">
                <div className="w-16 h-16 rounded-2xl gradient-primary flex items-center justify-center mx-auto mb-6 shadow-xl shadow-indigo-500/30">
                  <FileSpreadsheet className="w-8 h-8 text-white" />
                </div>
                <h2 className="text-3xl font-bold mb-4">
                  Ready to Get Started?
                </h2>
                <p className="text-muted-foreground text-lg max-w-lg mx-auto mb-8">
                  Upload your Excel workbook and generate your attainment report
                  in seconds.
                </p>
                <Link href="/upload">
                  <Button variant="gradient" size="xl" id="cta-bottom-upload">
                    Get Started Now
                    <ArrowRight className="w-5 h-5" />
                  </Button>
                </Link>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </section>
    </div>
  );
}
