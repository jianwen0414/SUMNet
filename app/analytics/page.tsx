'use client';

import { Droplets } from "lucide-react";
import Link from "next/link";
import { Button } from "@/components/ui/button";
import { useState } from "react";

export default function AnalyticsPage() {
  const [imageError, setImageError] = useState(false);

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="border-b border-border bg-card">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary">
                <Droplets className="h-6 w-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="text-xl font-bold text-foreground">Rapid Seal</h1>
                <p className="text-sm text-muted-foreground">Analytics Dashboard</p>
              </div>
            </div>

            <nav className="flex gap-4">
              <Link href="/">
                <Button variant="ghost">Dashboard</Button>
              </Link>
              <Link href="/technician">
                <Button variant="ghost">Technician Portal</Button>
              </Link>
              <Link href="/simulator">
                <Button variant="ghost">Simulator</Button>
              </Link>
              <Link href="/analytics">
                <Button variant="outline">Analytics</Button>
              </Link>
            </nav>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-8">
        <div className="mb-6">
          <h2 className="text-3xl font-bold text-foreground">SAP Analytics Cloud Dashboard</h2>
          <p className="mt-2 text-muted-foreground">Real-time leak detection analytics and insights</p>
        </div>

        {/* SAC Image Dashboard */}
        <div className="rounded-lg border border-border bg-card shadow-lg overflow-hidden">
          {imageError ? (
            <div className="text-center py-12 px-4">
              <p className="text-red-500 font-semibold">Failed to load analytics image</p>
              <p className="text-sm text-muted-foreground mt-2">
                Please ensure &quot;Story 1.0.jpg&quot; is in:{" "}
                <code className="bg-muted px-2 py-1 rounded">public/Story 1.0.jpg</code>
              </p>
            </div>
          ) : (
            <img
              src="/Story 1.0.jpg"
              alt="SAP Analytics Cloud Dashboard"
              className="w-full h-auto"
              onError={() => setImageError(true)}
              onLoad={() => console.log("Image loaded successfully")}
            />
          )}
        </div>

        <div className="mt-6 rounded-lg border border-border bg-card p-6">
          <h3 className="text-lg font-semibold mb-2">💡 Dashboard Features</h3>
          <ul className="space-y-2 text-sm text-muted-foreground">
            <li>✅ Real-time leak detection analytics from HANA Cloud</li>
            <li>✅ Visualizations updated via OData service</li>
            <li>✅ Segment-level leak analysis and trends</li>
            <li>✅ Work order status monitoring</li>
          </ul>
        </div>
      </main>
    </div>
  );
}
