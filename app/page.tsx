"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Droplets, AlertTriangle, CheckCircle, Activity, Filter, RefreshCw } from "lucide-react"
import Link from "next/link"
import { api, type SummaryStats, type TelemetryRecord } from "@/lib/api"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"

export default function DashboardPage() {
  const [stats, setStats] = useState<SummaryStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [imageError, setImageError] = useState(false)
  
  // Telemetry state
  const [telemetry, setTelemetry] = useState<TelemetryRecord[]>([])
  const [segments, setSegments] = useState<string[]>([])
  const [sensors, setSensors] = useState<string[]>([])
  const [selectedSegment, setSelectedSegment] = useState<string>("all")
  const [selectedSensor, setSelectedSensor] = useState<string>("all")
  const [telemetryLoading, setTelemetryLoading] = useState(false)
  const [autoRefresh, setAutoRefresh] = useState(true)

  useEffect(() => {
    fetchStats()
    fetchSegments()
    fetchTelemetry()
    
    // Auto-refresh every 10 seconds
    const statsInterval = setInterval(fetchStats, 10000)
    const telemetryInterval = setInterval(() => {
      if (autoRefresh) fetchTelemetry()
    }, 10000)
    
    return () => {
      clearInterval(statsInterval)
      clearInterval(telemetryInterval)
    }
  }, [])

  useEffect(() => {
    fetchSensors()
    fetchTelemetry()
  }, [selectedSegment])

  useEffect(() => {
    fetchTelemetry()
  }, [selectedSensor])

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

  const fetchSegments = async () => {
    try {
      const response = await api.getSegments()
      setSegments(response.segments)
    } catch (error) {
      console.error("Failed to fetch segments:", error)
    }
  }

  const fetchSensors = async () => {
    try {
      const segmentFilter = selectedSegment === "all" ? undefined : selectedSegment
      const response = await api.getSensors(segmentFilter)
      setSensors(response.sensors)
      setSelectedSensor("all") // Reset sensor filter when segment changes
    } catch (error) {
      console.error("Failed to fetch sensors:", error)
    }
  }

  const fetchTelemetry = async () => {
    setTelemetryLoading(true)
    try {
      const segmentFilter = selectedSegment === "all" ? undefined : selectedSegment
      const sensorFilter = selectedSensor === "all" ? undefined : selectedSensor
      const response = await api.getTelemetry(segmentFilter, sensorFilter, 50)
      setTelemetry(response.telemetry)
    } catch (error) {
      console.error("Failed to fetch telemetry:", error)
    } finally {
      setTelemetryLoading(false)
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  const getRiskLevel = (flowRate: number, pressure: number, temperature: number) => {
    // High risk: low pressure, high flow, high temp
    if (pressure < 2.0 || flowRate > 200 || temperature > 25) {
      return { level: "High", color: "text-red-600" }
    }
    // Medium risk
    if (pressure < 2.5 || flowRate > 150 || temperature > 20) {
      return { level: "Medium", color: "text-yellow-600" }
    }
    return { level: "Normal", color: "text-green-600" }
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

        {/* Live Telemetry Data */}
        <Card className="mb-8">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Live Telemetry Data</CardTitle>
                <CardDescription>Real-time sensor readings from HANA Cloud</CardDescription>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setAutoRefresh(!autoRefresh)}
                  className={autoRefresh ? "bg-primary/10" : ""}
                >
                  <RefreshCw className={`mr-2 h-4 w-4 ${autoRefresh ? "animate-spin" : ""}`} />
                  {autoRefresh ? "Auto-refresh ON" : "Auto-refresh OFF"}
                </Button>
                <Button variant="outline" size="sm" onClick={fetchTelemetry} disabled={telemetryLoading}>
                  <RefreshCw className={`mr-2 h-4 w-4 ${telemetryLoading ? "animate-spin" : ""}`} />
                  Refresh
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            {/* Filters */}
            <div className="mb-4 flex items-center gap-4">
              <div className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-muted-foreground" />
                <span className="text-sm font-medium">Filters:</span>
              </div>
              <Select value={selectedSegment} onValueChange={setSelectedSegment}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="Select Segment" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Segments</SelectItem>
                  {segments.map((segment) => (
                    <SelectItem key={segment} value={segment}>
                      {segment}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              
              <Select value={selectedSensor} onValueChange={setSelectedSensor}>
                <SelectTrigger className="w-[200px]">
                  <SelectValue placeholder="Select Sensor" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Sensors</SelectItem>
                  {sensors.map((sensor) => (
                    <SelectItem key={sensor} value={sensor}>
                      {sensor}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              
              <Badge variant="outline" className="ml-auto">
                {telemetry.length} records
              </Badge>
            </div>

            {/* Telemetry Table */}
            <div className="rounded-md border">
              <div className="max-h-[500px] overflow-auto">
                <table className="w-full text-sm">
                  <thead className="sticky top-0 bg-muted/50 backdrop-blur">
                    <tr className="border-b">
                      <th className="px-4 py-3 text-left font-medium">Timestamp</th>
                      <th className="px-4 py-3 text-left font-medium">Segment</th>
                      <th className="px-4 py-3 text-left font-medium">Sensor</th>
                      <th className="px-4 py-3 text-right font-medium">Flow (L/s)</th>
                      <th className="px-4 py-3 text-right font-medium">Pressure (bar)</th>
                      <th className="px-4 py-3 text-right font-medium">Temp (°C)</th>
                      <th className="px-4 py-3 text-center font-medium">Risk</th>
                    </tr>
                  </thead>
                  <tbody>
                    {telemetry.length === 0 ? (
                      <tr>
                        <td colSpan={7} className="px-4 py-8 text-center text-muted-foreground">
                          {telemetryLoading ? "Loading telemetry data..." : "No telemetry data found"}
                        </td>
                      </tr>
                    ) : (
                      telemetry.map((record) => {
                        const risk = getRiskLevel(record.FLOW_RATE, record.PRESSURE, record.TEMPERATURE)
                        return (
                          <tr key={record.TELEMETRY_ID} className="border-b hover:bg-muted/50 transition-colors">
                            <td className="px-4 py-3 font-mono text-xs">{formatDate(record.TS)}</td>
                            <td className="px-4 py-3">
                              <Badge variant="outline">{record.SEGMENT_ID}</Badge>
                            </td>
                            <td className="px-4 py-3">
                              <code className="text-xs">{record.SENSOR_ID}</code>
                            </td>
                            <td className="px-4 py-3 text-right font-mono">{record.FLOW_RATE.toFixed(2)}</td>
                            <td className="px-4 py-3 text-right font-mono">{record.PRESSURE.toFixed(2)}</td>
                            <td className="px-4 py-3 text-right font-mono">{record.TEMPERATURE.toFixed(1)}</td>
                            <td className="px-4 py-3 text-center">
                              <Badge
                                variant={risk.level === "High" ? "destructive" : "outline"}
                                className={risk.level === "Normal" ? "bg-green-500/10 text-green-600 border-green-500/20" : ""}
                              >
                                {risk.level}
                              </Badge>
                            </td>
                          </tr>
                        )
                      })
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </CardContent>
        </Card>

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
