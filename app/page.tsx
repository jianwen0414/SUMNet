"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Droplets, AlertTriangle, CheckCircle, Activity } from "lucide-react"
import Link from "next/link"
import { api, type SummaryStats } from "@/lib/api"

export default function DashboardPage() {
  const [stats, setStats] = useState<SummaryStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [imageError, setImageError] = useState(false)

  useEffect(() => {
    fetchStats()
    // Refresh stats every 10 seconds
    const interval = setInterval(fetchStats, 10000)
    return () => clearInterval(interval)
  }, [])

  const fetchStats = async () => {
    try {
      const response = await api.getSummary()
      setStats(response.stats)
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    } finally {
      setLoading(false)
    }
  }

  const sacIframeUrl = process.env.NEXT_PUBLIC_SAC_IFRAME_URL || ""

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
                <p className="text-sm text-muted-foreground">Smart Utility Monitoring</p>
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
                <Button variant="outline">Simulator</Button>
              </Link>
            </nav>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-8">
        {/* Page Title */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-foreground">System Dashboard</h2>
          <p className="mt-2 text-muted-foreground">
            Real-time monitoring and analytics for water distribution network
          </p>
        </div>

        {/* KPI Cards */}
        <div className="mb-8 grid gap-6 md:grid-cols-3">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Open Work Orders</CardTitle>
              <Activity className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-foreground">{loading ? "..." : stats?.open_workorders || 0}</div>
              <p className="mt-1 text-xs text-muted-foreground">Pending and in-progress maintenance</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Completed Orders</CardTitle>
              <CheckCircle className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-foreground">
                {loading ? "..." : stats?.completed_workorders || 0}
              </div>
              <p className="mt-1 text-xs text-muted-foreground">Successfully resolved issues</p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">High Risk Segments</CardTitle>
              <AlertTriangle className="h-4 w-4 text-destructive" />
            </CardHeader>
            <CardContent>
              <div className="text-3xl font-bold text-destructive">
                {loading ? "..." : stats?.high_risk_segments || 0}
              </div>
              <p className="mt-1 text-xs text-muted-foreground">Segments requiring attention</p>
            </CardContent>
          </Card>
        </div>

        {/* SAP Analytics Cloud Dashboard */}
        <Card className="mb-8">
          <CardHeader>
            <CardTitle>SAP Analytics Cloud - Live Dashboard</CardTitle>
            <CardDescription>Real-time analytics powered by SAP HANA Cloud data</CardDescription>
          </CardHeader>
          <CardContent>
            {imageError ? (
              <div className="flex aspect-video w-full items-center justify-center rounded-lg border-2 border-dashed border-border bg-muted">
                <div className="text-center">
                  <Activity className="mx-auto h-12 w-12 text-muted-foreground" />
                  <p className="mt-4 font-medium text-foreground">Failed to load analytics image</p>
                  <p className="mt-2 text-sm text-muted-foreground">
                    Please ensure &quot;Story 1.0.jpg&quot; is in:{" "}
                    <code className="bg-muted px-2 py-1 rounded">public/Story 1.0.jpg</code>
                  </p>
                </div>
              </div>
            ) : (
              <div className="w-full overflow-hidden rounded-lg border border-border bg-muted">
                <img
                  src="/Story 1.0.jpg"
                  alt="SAP Analytics Cloud Dashboard"
                  className="w-full h-auto"
                  onError={() => setImageError(true)}
                />
              </div>
            )}
          </CardContent>
        </Card>

        {/* Quick Actions */}
        <Card>
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
            <CardDescription>Common tasks and tools</CardDescription>
          </CardHeader>
          <CardContent className="flex gap-4">
            <Link href="/technician">
              <Button>View Work Orders</Button>
            </Link>
            <Link href="/simulator">
              <Button variant="outline">Run Telemetry Simulation</Button>
            </Link>
          </CardContent>
        </Card>
      </main>
    </div>
  )
}
