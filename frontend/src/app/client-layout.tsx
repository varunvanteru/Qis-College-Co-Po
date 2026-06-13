"use client";

import React from "react";
import { Navbar, Footer } from "@/components/layout/Navbar";
import { ToastProvider } from "@/components/ui/Toast";
import { StoreProvider } from "@/lib/store";
import { ErrorBoundary } from "@/components/ui/ErrorBoundary";

export function ClientLayout({ children }: { children: React.ReactNode }) {
  return (
    <StoreProvider>
      <ToastProvider>
        <Navbar />
        <main className="flex-1">
          <ErrorBoundary>{children}</ErrorBoundary>
        </main>
        <Footer />
      </ToastProvider>
    </StoreProvider>
  );
}
