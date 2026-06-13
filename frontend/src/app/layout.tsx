import type { Metadata } from "next";
import "./globals.css";
import { ClientLayout } from "./client-layout";

export const metadata: Metadata = {
  title: "CO-PO Attainment System | Automated Course Outcome Analysis",
  description:
    "Transform Excel workbooks into comprehensive CO-PO attainment reports. Automated calculation of Course Outcome and Program Outcome attainment levels.",
  keywords: [
    "CO-PO",
    "attainment",
    "course outcome",
    "program outcome",
    "OBE",
    "education",
    "analytics",
  ],
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <head>
        {/* Unregister any stale service workers from other projects (e.g. SARAS) */}
        <script
          dangerouslySetInnerHTML={{
            __html: `
              if ('serviceWorker' in navigator) {
                navigator.serviceWorker.getRegistrations().then(function(registrations) {
                  for (var i = 0; i < registrations.length; i++) {
                    registrations[i].unregister().then(function(success) {
                      if (success) {
                        console.log('[CO-PO] Unregistered stale service worker');
                      }
                    });
                  }
                  if (registrations.length > 0) {
                    caches.keys().then(function(names) {
                      for (var j = 0; j < names.length; j++) {
                        caches.delete(names[j]);
                      }
                      console.log('[CO-PO] Cleared cached data from previous project');
                    });
                  }
                });
              }
            `,
          }}
        />
      </head>
      <body className="min-h-screen flex flex-col">
        <ClientLayout>{children}</ClientLayout>
      </body>
    </html>
  );
}
