"use client"

import { useState } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Droplets, Play, AlertCircle, CheckCircle } from "lucide-react"
import Link from "next/link"
import { api, type TelemetryData } from "@/lib/api"
import { useToast } from "@/hooks/use-toast"

export default function SimulatorPage() {
  const { toast } = useToast()
  const [loading, setLoading] = useState(false)
  const [lastResult, setLastResult] = useState<any>(null)

  const [telemetry, setTelemetry] = useState<TelemetryData>({
    sensor_id: "SENSOR-SIM-001",
    segment_id: "SEG-1001",
    flow_rate: 150.5,
    pressure: 2.3,
    temperature: 18,
  })
  
  const [assignedTo, setAssignedTo] = useState(
    process.env.NEXT_PUBLIC_DEFAULT_TECHNICIAN || "jianwen0414@gmail.com"
  )

  const handleInputChange = (field: keyof TelemetryData, value: string) => {
    setTelemetry((prev) => ({
      ...prev,
      [field]: field === "sensor_id" || field === "segment_id" ? value : Number.parseFloat(value) || 0,
    }))
  }

  const generateRandomTelemetry = (leakScenario = false) => {
    if (leakScenario) {
      // High risk scenario: low pressure, high flow, high temperature
      setTelemetry({
        sensor_id: `SENSOR-SIM-${Math.floor(Math.random() * 1000)}`,
        segment_id: `SEG-${1000 + Math.floor(Math.random() * 100)}`,
        flow_rate: Number.parseFloat((200 + Math.random() * 150).toFixed(2)),
        pressure: Number.parseFloat((1.2 + Math.random() * 0.7).toFixed(2)),
        temperature: Number.parseFloat((25 + Math.random() * 10).toFixed(1)),
      })
    } else {
      // Normal scenario
      setTelemetry({
        sensor_id: `SENSOR-SIM-${Math.floor(Math.random() * 1000)}`,
        segment_id: `SEG-${1000 + Math.floor(Math.random() * 100)}`,
        flow_rate: Number.parseFloat((100 + Math.random() * 80).toFixed(2)),
        pressure: Number.parseFloat((2.0 + Math.random() * 1.5).toFixed(2)),
        temperature: Number.parseFloat((15 + Math.random() * 7).toFixed(1)),
      })
    }
  }

  const handleSendTelemetry = async () => {
    setLoading(true)
    setLastResult(null)

    try {
      // Include assigned_to in telemetry data
      const telemetryWithTechnician = {
        ...telemetry,
        assigned_to: assignedTo,
      }
      
      const result = await api.ingestTelemetry(telemetryWithTechnician)
      setLastResult(result)

      if (result.risk_category === "High") {
        toast({
          title: "Leak detected!",
          description: `Work order ${result.workorder_id} created and assigned to ${result.assigned_to}`,
          variant: "destructive",
        })
      } else {
        toast({
          title: "No leak detected",
          description: "System operating normally.",
        })
      }
    } catch (error) {
      console.error("Failed to send telemetry:", error)
      toast({
        title: "Error",
        description: "Failed to send telemetry data. Check backend connection.",
        variant: "destructive",
      })
    } finally {
      setLoading(false)
    }
  }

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
                <p className="text-sm text-muted-foreground">Telemetry Simulator</p>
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
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-foreground">Telemetry Simulator</h2>
          <p className="mt-2 text-muted-foreground">Generate and send sensor data to test the leak detection system</p>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Input Form */}
          <Card>
            <CardHeader>
              <CardTitle>Sensor Data</CardTitle>
              <CardDescription>Configure telemetry values to send</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div>
                <Label htmlFor="sensor_id">Sensor ID</Label>
                <Input
                  id="sensor_id"
                  value={telemetry.sensor_id}
                  onChange={(e) => handleInputChange("sensor_id", e.target.value)}
                  placeholder="SENSOR-001"
                  className="mt-2"
                />
              </div>

              <div>
                <Label htmlFor="segment_id">Segment ID</Label>
                <Input
                  id="segment_id"
                  value={telemetry.segment_id}
                  onChange={(e) => handleInputChange("segment_id", e.target.value)}
                  placeholder="SEG-1001"
                  className="mt-2"
                />
              </div>
              
              <div>
                <Label htmlFor="assigned_to">Assigned Technician Email</Label>
                <Input
                  id="assigned_to"
                  type="email"
                  value={assignedTo}
                  onChange={(e) => setAssignedTo(e.target.value)}
                  placeholder="technician@example.com"
                  className="mt-2"
                />
                <p className="mt-1 text-xs text-muted-foreground">
                  Work orders will be assigned to this technician if high risk is detected
                </p>
              </div>

              <div>
                <Label htmlFor="flow_rate">Flow Rate (L/s)</Label>
                <Input
                  id="flow_rate"
                  type="number"
                  step="0.1"
                  value={telemetry.flow_rate}
                  onChange={(e) => handleInputChange("flow_rate", e.target.value)}
                  className="mt-2"
                />
                <p className="mt-1 text-xs text-muted-foreground">Normal: 100-180, High risk: 200+</p>
              </div>

              <div>
                <Label htmlFor="pressure">Pressure (bar)</Label>
                <Input
                  id="pressure"
                  type="number"
                  step="0.1"
                  value={telemetry.pressure}
                  onChange={(e) => handleInputChange("pressure", e.target.value)}
                  className="mt-2"
                />
                <p className="mt-1 text-xs text-muted-foreground">Normal: 2.0-3.5, High risk: below 2.0</p>
              </div>

              <div>
                <Label htmlFor="temperature">Temperature (°C)</Label>
                <Input
                  id="temperature"
                  type="number"
                  step="0.5"
                  value={telemetry.temperature}
                  onChange={(e) => handleInputChange("temperature", e.target.value)}
                  className="mt-2"
                />
                <p className="mt-1 text-xs text-muted-foreground">Normal: 15-22, High risk: 25+</p>
              </div>

              <div className="flex gap-2 pt-2">
                <Button onClick={() => generateRandomTelemetry(false)} variant="outline" className="flex-1">
                  Generate Normal
                </Button>
                <Button onClick={() => generateRandomTelemetry(true)} variant="outline" className="flex-1">
                  Generate Leak
                </Button>
              </div>

              <Button onClick={handleSendTelemetry} disabled={loading} className="w-full">
                <Play className="mr-2 h-4 w-4" />
                {loading ? "Sending..." : "Send Telemetry"}
              </Button>
            </CardContent>
          </Card>

          {/* Results */}
          <Card>
            <CardHeader>
              <CardTitle>Results</CardTitle>
              <CardDescription>Response from backend and ML model</CardDescription>
            </CardHeader>
            <CardContent>
              {!lastResult ? (
                <div className="flex h-64 items-center justify-center text-muted-foreground">
                  Send telemetry data to see results
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="flex items-start gap-3 rounded-lg border border-border bg-muted p-4">
                    {lastResult.risk_category === "High" ? (
                      <AlertCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-destructive" />
                    ) : (
                      <CheckCircle className="mt-0.5 h-5 w-5 flex-shrink-0 text-green-600" />
                    )}
                    <div className="flex-1">
                      <p className="font-semibold text-foreground">
                        {lastResult.leak_detected ? "Leak Detected" : "No Leak Detected"}
                      </p>
                      <p className="mt-1 text-sm text-muted-foreground">Risk Level: {lastResult.risk_category}</p>
                    </div>
                  </div>

                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Telemetry ID:</span>
                      <span className="font-mono text-foreground">{lastResult.telemetry_id}</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-muted-foreground">Prediction ID:</span>
                      <span className="font-mono text-foreground">{lastResult.prediction_id}</span>
                    </div>

                    {lastResult.alert_id && (
                      <>
                        <div className="my-2 border-t border-border" />
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Alert ID:</span>
                          <span className="font-mono text-foreground">{lastResult.alert_id}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Work Order ID:</span>
                          <span className="font-mono text-foreground">{lastResult.workorder_id}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Assigned To:</span>
                          <span className="font-mono text-foreground">{lastResult.assigned_to}</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">BPA Triggered:</span>
                          <span className="font-medium text-foreground">{lastResult.bpa_triggered ? "Yes" : "No"}</span>
                        </div>
                        {lastResult.bpa_workflow_id && (
                          <div className="flex justify-between">
                            <span className="text-muted-foreground">BPA Workflow ID:</span>
                            <span className="font-mono text-xs text-foreground">{lastResult.bpa_workflow_id}</span>
                          </div>
                        )}
                      </>
                    )}
                  </div>

                  {lastResult.workorder_id && (
                    <Link href={`/technician/${lastResult.workorder_id}`}>
                      <Button variant="outline" className="w-full bg-transparent">
                        View Work Order
                      </Button>
                    </Link>
                  )}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  )
}
