"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Droplets, AlertTriangle, CheckCircle, Activity, Filter, RefreshCw, Zap, X } from "lucide-react"
import Link from "next/link"
import { api, type SummaryStats, type TelemetryRecord } from "@/lib/api"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { motion, AnimatePresence } from "framer-motion"

// Animation variants
const containerVariants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.1
    }
  }
}

const itemVariants = {
  hidden: { y: 20, opacity: 0 },
  visible: {
    y: 0,
    opacity: 1,
    transition: {
      type: "spring",
      stiffness: 100,
      damping: 15
    }
  }
}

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
  const [selectedRisk, setSelectedRisk] = useState<"all" | "High" | "Medium" | "Normal">("all")
  const [telemetryLoading, setTelemetryLoading] = useState(false)
  const [autoRefresh, setAutoRefresh] = useState(true)

  // Alert Popup State
  const [showRiskAlert, setShowRiskAlert] = useState(false)
  const [latestAlert, setLatestAlert] = useState<any>(null)
  const [lastAlertId, setLastAlertId] = useState<string | null>(null)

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

      // Check for new high risk alert
      const alert = response.stats.latest_alert
      if (alert) {
        // Check if this specific alert ID has been dismissed previously
        const dismissedId = localStorage.getItem('dismissed_alert_id')
        const isDismissed = dismissedId === alert.ALERT_ID
        
        // Check if alert is recent (within last 5 minutes)
        const alertTime = new Date(alert.CREATED_TS).getTime()
        const now = new Date().getTime()
        const isRecent = (now - alertTime) < 5 * 60 * 1000 // 5 minutes
        
        // Show if:
        // 1. It's NOT dismissed
        // 2. It IS recent
        // 3. It's a new ID we haven't seen in this session OR it's the first load (lastAlertId is null)
        if (!isDismissed && isRecent && (lastAlertId === null || alert.ALERT_ID !== lastAlertId)) {
          setLatestAlert(alert)
          setShowRiskAlert(true)
        }
        
        // Update last seen alert ID
        setLastAlertId(alert.ALERT_ID)
      }
    } catch (error) {
      console.error("Failed to fetch stats:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleDismissAlert = () => {
    setShowRiskAlert(false)
    if (latestAlert) {
      localStorage.setItem('dismissed_alert_id', latestAlert.ALERT_ID)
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

  const filteredTelemetry = telemetry.filter(record => {
    if (selectedRisk === "all") return true
    const risk = getRiskLevel(record.FLOW_RATE, record.PRESSURE, record.TEMPERATURE)
    return risk.level === selectedRisk
  })

  return (
    <div className="min-h-screen">
      {/* Header */}
      <header className="hidden lg:block sticky top-0 z-50 border-b border-white/20 bg-white/70 backdrop-blur-xl shadow-sm">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 shadow-lg shadow-blue-500/20">
                <Droplets className="h-6 w-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-600 to-cyan-600">Rapid Seal</h1>
                <p className="text-sm text-muted-foreground">Smart Utility Monitoring</p>
              </div>
            </div>

            <nav className="flex gap-2">
              <Link href="/">
                <Button variant="ghost" className="hover:bg-blue-50 hover:text-blue-600">Dashboard</Button>
              </Link>
              <Link href="/technician">
                <Button variant="ghost" className="hover:bg-blue-50 hover:text-blue-600">Technician Portal</Button>
              </Link>
              <Link href="/simulator">
                <Button variant="outline" className="border-blue-200 hover:bg-blue-50 hover:text-blue-600">Simulator</Button>
              </Link>
            </nav>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 lg:px-6 py-8">
        {/* Hero Section */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-8 flex flex-col items-center text-center lg:flex-row lg:justify-between lg:text-left gap-4"
        >
          <div>
            <h2 className="text-3xl lg:text-4xl font-bold text-slate-800 tracking-tight">System Dashboard</h2>
            <p className="mt-2 text-slate-500 text-base lg:text-lg">
              Real-time monitoring and analytics for water distribution network
            </p>
          </div>
          <div className="flex items-center gap-3 px-4 py-2 rounded-full bg-white/60 backdrop-blur-md border border-white/40 shadow-sm">
            <div className="relative flex h-3 w-3">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-green-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-3 w-3 bg-green-500"></span>
            </div>
            <span className="text-sm font-medium text-slate-600">System Status: Optimal</span>
          </div>
        </motion.div>

        {/* Bento Grid Layout */}
        <motion.div 
          variants={containerVariants}
          initial="hidden"
          animate="visible"
          className="flex flex-col space-y-4 md:grid md:grid-cols-3 md:space-y-0 md:gap-6 mb-8"
        >
          {/* KPI Cards */}
          <motion.div variants={itemVariants} whileHover={{ scale: 1.02 }} className="h-full">
            <Card className="h-full bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-br from-blue-50/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <CardHeader className="flex flex-row items-center justify-between pb-2 relative">
                <CardTitle className="text-sm font-medium text-slate-500">Open Work Orders</CardTitle>
                <div className="p-2 rounded-lg bg-blue-100/50 text-blue-600">
                  <Activity className="h-4 w-4" />
                </div>
              </CardHeader>
              <CardContent className="relative">
                <div className="text-4xl font-bold text-slate-800">{loading ? "..." : stats?.open_workorders || 0}</div>
                <p className="mt-1 text-xs text-slate-500">Pending and in-progress maintenance</p>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div variants={itemVariants} whileHover={{ scale: 1.02 }} className="h-full">
            <Card className="h-full bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-br from-teal-50/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <CardHeader className="flex flex-row items-center justify-between pb-2 relative">
                <CardTitle className="text-sm font-medium text-slate-500">Completed Orders</CardTitle>
                <div className="p-2 rounded-lg bg-teal-100/50 text-teal-600">
                  <CheckCircle className="h-4 w-4" />
                </div>
              </CardHeader>
              <CardContent className="relative">
                <div className="text-4xl font-bold text-slate-800">
                  {loading ? "..." : stats?.completed_workorders || 0}
                </div>
                <p className="mt-1 text-xs text-slate-500">Successfully resolved issues</p>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div variants={itemVariants} whileHover={{ scale: 1.02 }} className="h-full">
            <Card className="h-full bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden group">
              <div className="absolute inset-0 bg-gradient-to-br from-red-50/50 to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-500" />
              <CardHeader className="flex flex-row items-center justify-between pb-2 relative">
                <CardTitle className="text-sm font-medium text-slate-500">High Risk Segments</CardTitle>
                <div className="p-2 rounded-lg bg-red-100/50 text-red-600">
                  <AlertTriangle className="h-4 w-4" />
                </div>
              </CardHeader>
              <CardContent className="relative">
                <div className="text-4xl font-bold text-red-600">
                  {loading ? "..." : stats?.high_risk_segments || 0}
                </div>
                <p className="mt-1 text-xs text-slate-500">Segments requiring attention</p>
              </CardContent>
            </Card>
          </motion.div>
        </motion.div>

        {/* Live Telemetry Data */}
        <motion.div 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
        >
          <Card className="mb-8 bg-white/70 backdrop-blur-xl border-white/40 shadow-xl rounded-3xl overflow-hidden">
            <CardHeader className="border-b border-slate-100 bg-white/40">
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-xl text-slate-800">Live Telemetry Data</CardTitle>
                  <CardDescription className="text-slate-500">Real-time sensor readings from HANA Cloud</CardDescription>
                </div>
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setAutoRefresh(!autoRefresh)}
                    className={`transition-all duration-300 ${autoRefresh ? "bg-blue-50 text-blue-600 border-blue-200" : "bg-white/50"}`}
                  >
                    <RefreshCw className={`mr-2 h-4 w-4 ${autoRefresh ? "animate-spin" : ""}`} />
                    {autoRefresh ? "Auto-refresh ON" : "Auto-refresh OFF"}
                  </Button>
                  <Button 
                    variant="outline" 
                    size="sm" 
                    onClick={fetchTelemetry} 
                    disabled={telemetryLoading}
                    className="bg-white/50 hover:bg-blue-50 hover:text-blue-600 transition-colors"
                  >
                    <RefreshCw className={`mr-2 h-4 w-4 ${telemetryLoading ? "animate-spin" : ""}`} />
                    Refresh
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent className="p-6">
              {/* Filters */}
              <div className="mb-6 flex flex-wrap items-center gap-4 p-4 rounded-2xl bg-slate-50/50 border border-slate-100">
                <div className="flex items-center gap-2">
                  <Filter className="h-4 w-4 text-slate-500" />
                  <span className="text-sm font-medium text-slate-700">Filters:</span>
                </div>
                <Select value={selectedSegment} onValueChange={setSelectedSegment}>
                  <SelectTrigger className="w-[180px] bg-white border-slate-200">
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
                  <SelectTrigger className="w-[180px] bg-white border-slate-200">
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

                <Select value={selectedRisk} onValueChange={(value: "all" | "High" | "Medium" | "Normal") => setSelectedRisk(value)}>
                  <SelectTrigger className="w-[180px] bg-white border-slate-200">
                    <SelectValue placeholder="Risk Level" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="all">All Risks</SelectItem>
                    <SelectItem value="High">High Risk</SelectItem>
                    <SelectItem value="Medium">Medium Risk</SelectItem>
                    <SelectItem value="Normal">Normal</SelectItem>
                  </SelectContent>
                </Select>
                
                <Badge variant="outline" className="ml-auto bg-white text-slate-600 border-slate-200">
                  {filteredTelemetry.length} records
                </Badge>
              </div>

              {/* Telemetry Table */}
              <div className="rounded-2xl border border-slate-100 overflow-hidden bg-white/40">
                {/* Desktop Table */}
                <div className="hidden lg:block max-h-[500px] overflow-auto custom-scrollbar">
                  <table className="w-full text-sm">
                    <thead className="sticky top-0 bg-blue-50/80 backdrop-blur-md z-10">
                      <tr className="border-b border-blue-100">
                        <th className="px-6 py-4 text-left font-semibold text-slate-700">Timestamp</th>
                        <th className="px-6 py-4 text-left font-semibold text-slate-700">Segment</th>
                        <th className="px-6 py-4 text-left font-semibold text-slate-700">Sensor</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-700">Flow (L/s)</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-700">Pressure (bar)</th>
                        <th className="px-6 py-4 text-right font-semibold text-slate-700">Temp (°C)</th>
                        <th className="px-6 py-4 text-center font-semibold text-slate-700">Risk</th>
                      </tr>
                    </thead>
                    <tbody>
                      <AnimatePresence mode="wait">
                        {filteredTelemetry.length === 0 ? (
                          <motion.tr
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                          >
                            <td colSpan={7} className="px-6 py-12 text-center text-slate-500">
                              {telemetryLoading ? (
                                <div className="flex flex-col items-center gap-2">
                                  <RefreshCw className="h-6 w-6 animate-spin text-blue-400" />
                                  <span>Loading telemetry data...</span>
                                </div>
                              ) : (
                                "No telemetry data found"
                              )}
                            </td>
                          </motion.tr>
                        ) : (
                          filteredTelemetry.map((record, index) => {
                            const risk = getRiskLevel(record.FLOW_RATE, record.PRESSURE, record.TEMPERATURE)
                            return (
                              <motion.tr 
                                key={record.TELEMETRY_ID}
                                initial={{ opacity: 0, x: -10 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: index * 0.05 }}
                                className="border-b border-slate-50 hover:bg-blue-50/30 transition-colors"
                              >
                                <td className="px-6 py-4 font-mono text-xs text-slate-600">{formatDate(record.TS)}</td>
                                <td className="px-6 py-4">
                                  <Badge variant="outline" className="bg-white/50 border-slate-200">{record.SEGMENT_ID}</Badge>
                                </td>
                                <td className="px-6 py-4">
                                  <code className="text-xs bg-slate-100 px-2 py-1 rounded text-slate-600">{record.SENSOR_ID}</code>
                                </td>
                                <td className="px-6 py-4 text-right font-mono text-slate-700">{record.FLOW_RATE.toFixed(2)}</td>
                                <td className="px-6 py-4 text-right font-mono text-slate-700">{record.PRESSURE.toFixed(2)}</td>
                                <td className="px-6 py-4 text-right font-mono text-slate-700">{record.TEMPERATURE.toFixed(1)}</td>
                                <td className="px-6 py-4 text-center">
                                  <Badge
                                    variant={risk.level === "High" ? "destructive" : "outline"}
                                    className={`
                                      ${risk.level === "Normal" ? "bg-green-500/10 text-green-700 border-green-200" : ""}
                                      ${risk.level === "Medium" ? "bg-yellow-500/10 text-yellow-700 border-yellow-200" : ""}
                                      ${risk.level === "High" ? "bg-red-500/10 text-red-700 border-red-200 hover:bg-red-500/20" : ""}
                                    `}
                                  >
                                    {risk.level}
                                  </Badge>
                                </td>
                              </motion.tr>
                            )
                          })
                        )}
                      </AnimatePresence>
                    </tbody>
                  </table>
                </div>

                {/* Mobile Card List */}
                <div className="block lg:hidden max-h-[500px] overflow-auto custom-scrollbar p-4 space-y-4">
                  <AnimatePresence mode="wait">
                    {filteredTelemetry.length === 0 ? (
                      <div className="flex flex-col items-center justify-center py-12 text-slate-500">
                        {telemetryLoading ? (
                          <div className="flex flex-col items-center gap-2">
                            <RefreshCw className="h-6 w-6 animate-spin text-blue-400" />
                            <span>Loading telemetry data...</span>
                          </div>
                        ) : (
                          "No telemetry data found"
                        )}
                      </div>
                    ) : (
                      filteredTelemetry.map((record, index) => {
                        const risk = getRiskLevel(record.FLOW_RATE, record.PRESSURE, record.TEMPERATURE)
                        return (
                          <motion.div
                            key={record.TELEMETRY_ID}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.05 }}
                            className="bg-white/60 backdrop-blur-md border border-white/40 rounded-xl p-4 shadow-sm"
                          >
                            <div className="flex items-center justify-between mb-2">
                              <div className="flex items-center gap-2">
                                <Badge variant="outline" className="bg-white/50 border-slate-200">{record.SEGMENT_ID}</Badge>
                                <span className="text-xs text-slate-400">{formatDate(record.TS)}</span>
                              </div>
                              <Badge
                                variant={risk.level === "High" ? "destructive" : "outline"}
                                className={`
                                  ${risk.level === "Normal" ? "bg-green-500/10 text-green-700 border-green-200" : ""}
                                  ${risk.level === "Medium" ? "bg-yellow-500/10 text-yellow-700 border-yellow-200" : ""}
                                  ${risk.level === "High" ? "bg-red-500/10 text-red-700 border-red-200 hover:bg-red-500/20" : ""}
                                `}
                              >
                                {risk.level}
                              </Badge>
                            </div>
                            <div className="grid grid-cols-2 gap-2 text-sm">
                              <div className="flex flex-col">
                                <span className="text-xs text-slate-500">Sensor</span>
                                <code className="text-xs bg-slate-100 px-1 py-0.5 rounded text-slate-600 w-fit">{record.SENSOR_ID}</code>
                              </div>
                              <div className="flex flex-col items-end">
                                <span className="text-xs text-slate-500">Pressure</span>
                                <span className="font-mono font-medium text-slate-700">{record.PRESSURE.toFixed(2)} bar</span>
                              </div>
                              <div className="flex flex-col">
                                <span className="text-xs text-slate-500">Flow Rate</span>
                                <span className="font-mono font-medium text-slate-700">{record.FLOW_RATE.toFixed(2)} L/s</span>
                              </div>
                              <div className="flex flex-col items-end">
                                <span className="text-xs text-slate-500">Temp</span>
                                <span className="font-mono font-medium text-slate-700">{record.TEMPERATURE.toFixed(1)} °C</span>
                              </div>
                            </div>
                          </motion.div>
                        )
                      })
                    )}
                  </AnimatePresence>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* SAP Analytics Cloud Dashboard */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
        >
          <Card className="mb-8 bg-white/70 backdrop-blur-xl border-white/40 shadow-xl rounded-3xl overflow-hidden">
            <CardHeader className="border-b border-slate-100 bg-white/40">
              <CardTitle className="text-slate-800">SAP Analytics Cloud - Live Dashboard</CardTitle>
              <CardDescription className="text-slate-500">Real-time analytics powered by SAP HANA Cloud data</CardDescription>
            </CardHeader>
            <CardContent className="p-6">
              {imageError ? (
                <div className="flex aspect-video w-full items-center justify-center rounded-2xl border-2 border-dashed border-slate-200 bg-slate-50/50">
                  <div className="text-center">
                    <Activity className="mx-auto h-12 w-12 text-slate-300" />
                    <p className="mt-4 font-medium text-slate-600">Failed to load analytics image</p>
                    <p className="mt-2 text-sm text-slate-400">
                      Please ensure &quot;Story 1.0.jpg&quot; is in:{" "}
                      <code className="bg-slate-100 px-2 py-1 rounded text-slate-500">public/Story 1.0.jpg</code>
                    </p>
                  </div>
                </div>
              ) : (
                <div className="w-full overflow-hidden rounded-2xl border border-slate-200 shadow-inner">
                  <img
                    src="/Story 1.0.jpg"
                    alt="SAP Analytics Cloud Dashboard"
                    className="w-full h-auto hover:scale-[1.01] transition-transform duration-700"
                    onError={() => setImageError(true)}
                  />
                </div>
              )}
            </CardContent>
          </Card>
        </motion.div>

        {/* Quick Actions */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.5 }}
        >
          <Card className="bg-white/70 backdrop-blur-xl border-white/40 shadow-lg rounded-2xl">
            <CardHeader>
              <CardTitle className="text-slate-800">Quick Actions</CardTitle>
              <CardDescription className="text-slate-500">Common tasks and tools</CardDescription>
            </CardHeader>
            <CardContent className="flex gap-4">
              <Link href="/technician">
                <Button className="bg-gradient-to-r from-blue-600 to-cyan-600 hover:from-blue-700 hover:to-cyan-700 text-white shadow-md hover:shadow-lg transition-all duration-300">
                  View Work Orders
                </Button>
              </Link>
              <Link href="/simulator">
                <Button variant="outline" className="border-blue-200 hover:bg-blue-50 text-blue-700">
                  Run Telemetry Simulation
                </Button>
              </Link>
            </CardContent>
          </Card>
        </motion.div>
      </main>

      {/* High Risk Alert Notification (Non-blocking Toast) */}
      <AnimatePresence mode="wait">
        {showRiskAlert && latestAlert && (
          <motion.div 
            key={latestAlert.ALERT_ID}
            initial={{ opacity: 0, x: 50, y: -20, scale: 0.95 }}
            animate={{ opacity: 1, x: 0, y: 0, scale: 1 }}
            exit={{ opacity: 0, x: 50, scale: 0.95 }}
            transition={{ type: "spring", stiffness: 400, damping: 25 }}
            className="fixed top-20 right-4 z-50 w-full max-w-sm md:max-w-md"
          >
            <Card className="border-l-4 border-l-red-600 shadow-2xl bg-white/95 backdrop-blur-xl overflow-hidden">
              <div className="absolute top-0 right-0 p-2">
                <Button 
                  variant="ghost" 
                  size="icon" 
                  className="h-6 w-6 text-slate-400 hover:text-slate-600 rounded-full"
                  onClick={handleDismissAlert}
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>
              
              <div className="p-4">
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0 p-2 rounded-full bg-red-100 text-red-600 animate-pulse mt-1">
                    <AlertTriangle className="h-5 w-5" />
                  </div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex justify-between items-start pr-6">
                      <h4 className="text-base font-bold text-red-700 leading-tight mb-1">
                        High Risk Leak Detected
                      </h4>
                      <span className="text-[10px] font-mono font-medium text-red-500 bg-red-50 px-1.5 py-0.5 rounded border border-red-100 whitespace-nowrap ml-2">
                        {new Date(latestAlert.CREATED_TS).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}
                      </span>
                    </div>
                    <p className="text-xs text-red-600/80 mb-3">
                      Critical anomaly detected in network segment.
                    </p>
                    
                    <div className="space-y-2 bg-red-50/50 rounded-lg p-2 border border-red-100 mb-3">
                      <div className="flex justify-between text-sm">
                        <span className="text-red-800 font-medium">Segment:</span>
                        <span className="font-mono font-bold text-red-700">{latestAlert.SEGMENT_ID}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm">
                        <span className="text-red-800 font-medium">Probability:</span>
                        <div className="h-2 flex-1 bg-red-200 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-red-600 rounded-full" 
                            style={{ width: `${(latestAlert.LEAK_PROBABILITY || 0) * 100}%` }}
                          />
                        </div>
                        <span className="font-bold text-red-700">{((latestAlert.LEAK_PROBABILITY || 0) * 100).toFixed(0)}%</span>
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Link href="/technician" className="flex-1">
                        <Button size="sm" className="w-full bg-red-600 hover:bg-red-700 text-white h-8 text-xs shadow-sm">
                          View Work Order
                        </Button>
                      </Link>
                      <Button 
                        variant="outline" 
                        size="sm"
                        onClick={handleDismissAlert}
                        className="flex-1 border-red-200 text-red-700 hover:bg-red-50 h-8 text-xs"
                      >
                        Dismiss
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
