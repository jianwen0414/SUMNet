"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Droplets, Clock, AlertCircle, CheckCircle2, LogOut } from "lucide-react"
import Link from "next/link"
import { api, type WorkOrder } from "@/lib/api"
import { useAuth } from "@/lib/auth-context"

export default function TechnicianPortal() {
  const router = useRouter()
  const { technicianEmail, logout, isAuthenticated } = useAuth()
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState<"all" | "pending" | "in_progress" | "completed" | "needs_review">("all")

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/technician/login")
    }
  }, [isAuthenticated, router])

  useEffect(() => {
    if (isAuthenticated && technicianEmail) {
      fetchWorkOrders()
    }
  }, [filter, isAuthenticated, technicianEmail])

  const fetchWorkOrders = async () => {
    if (!technicianEmail) return
    
    setLoading(true)
    try {
      let statusFilter: string | undefined = undefined
      
      if (filter === "pending") statusFilter = "PENDING"
      else if (filter === "in_progress") statusFilter = "IN_PROGRESS"
      else if (filter === "completed") statusFilter = "COMPLETED"
      else if (filter === "needs_review") statusFilter = "NEEDS_REVIEW"
      
      const response = await api.getWorkOrders(technicianEmail, statusFilter)
      setWorkOrders(response.workorders || [])
    } catch (error) {
      console.error("Failed to fetch work orders:", error)
    } finally {
      setLoading(false)
    }
  }

  const handleLogout = () => {
    logout()
    router.push("/technician/login")
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case "PENDING":
        return "bg-yellow-500/10 text-yellow-600 border-yellow-500/20"
      case "IN_PROGRESS":
        return "bg-blue-500/10 text-blue-600 border-blue-500/20"
      case "COMPLETED":
        return "bg-green-500/10 text-green-600 border-green-500/20"
      case "NEEDS_REVIEW":
        return "bg-orange-500/10 text-orange-600 border-orange-500/20"
      default:
        return "bg-muted text-muted-foreground border-border"
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  if (!isAuthenticated || !technicianEmail) {
    return null // Will redirect to login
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
                <p className="text-sm text-muted-foreground">Technician Portal</p>
              </div>
            </div>

            <nav className="flex gap-4 items-center">
              <div className="flex items-center gap-2 px-3 py-1.5 rounded-md bg-muted">
                <span className="text-sm text-muted-foreground">Logged in as:</span>
                <span className="text-sm font-medium text-foreground">{technicianEmail}</span>
              </div>
              <Link href="/">
                <Button variant="ghost">Dashboard</Button>
              </Link>
              <Link href="/simulator">
                <Button variant="outline">Simulator</Button>
              </Link>
              <Button variant="outline" onClick={handleLogout}>
                <LogOut className="mr-2 h-4 w-4" />
                Logout
              </Button>
            </nav>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-8">
        {/* Page Header */}
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-foreground">My Work Orders</h2>
          <p className="mt-2 text-muted-foreground">Assigned to: {technicianEmail}</p>
        </div>

        {/* Filters */}
        <div className="mb-6 flex gap-2">
          <Button variant={filter === "all" ? "default" : "outline"} onClick={() => setFilter("all")}>
            All Orders
          </Button>
          <Button variant={filter === "pending" ? "default" : "outline"} onClick={() => setFilter("pending")}>
            Pending
          </Button>
          <Button variant={filter === "in_progress" ? "default" : "outline"} onClick={() => setFilter("in_progress")}>
            In Progress
          </Button>
          <Button variant={filter === "completed" ? "default" : "outline"} onClick={() => setFilter("completed")}>
            Completed
          </Button>
          <Button variant={filter === "needs_review" ? "default" : "outline"} onClick={() => setFilter("needs_review")}>
            Needs Review
          </Button>
        </div>

        {/* Work Orders List */}
        {loading ? (
          <div className="flex h-64 items-center justify-center">
            <div className="text-muted-foreground">Loading work orders...</div>
          </div>
        ) : workOrders.length === 0 ? (
          <Card>
            <CardContent className="flex h-64 items-center justify-center">
              <div className="text-center">
                <CheckCircle2 className="mx-auto h-12 w-12 text-muted-foreground" />
                <p className="mt-4 font-medium text-foreground">No work orders found</p>
                <p className="mt-2 text-sm text-muted-foreground">
                  {filter === "all"
                    ? "All caught up! No work orders assigned to you."
                    : `No ${filter.replace("_", " ")} work orders.`}
                </p>
              </div>
            </CardContent>
          </Card>
        ) : (
          <div className="grid gap-4">
            {workOrders.map((wo) => (
              <Card key={wo.WORKORDER_ID} className="hover:border-primary/50 transition-colors">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3">
                        <CardTitle className="text-lg">{wo.WORKORDER_ID}</CardTitle>
                        <Badge className={getStatusColor(wo.STATUS)}>{wo.STATUS.replace("_", " ")}</Badge>
                      </div>
                      <CardDescription className="mt-2">Segment: {wo.SEGMENT_ID}</CardDescription>
                    </div>
                    <Link href={`/technician/${wo.WORKORDER_ID}`}>
                      <Button>View Details</Button>
                    </Link>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="grid gap-2 text-sm">
                    <div className="flex items-center gap-2 text-muted-foreground">
                      <Clock className="h-4 w-4" />
                      <span>Created: {formatDate(wo.CREATED_TS)}</span>
                    </div>
                    {wo.START_TS && (
                      <div className="flex items-center gap-2 text-muted-foreground">
                        <AlertCircle className="h-4 w-4" />
                        <span>Started: {formatDate(wo.START_TS)}</span>
                      </div>
                    )}
                    {wo.NOTES && <div className="mt-2 rounded-md bg-muted p-2 text-xs">{wo.NOTES}</div>}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  )
}
