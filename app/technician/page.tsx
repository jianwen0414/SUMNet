"use client"

import { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Droplets, Clock, AlertCircle, CheckCircle2, LogOut, ArrowUpDown, TrendingDown, MessageSquare, Sparkles, Calendar } from "lucide-react"
import Link from "next/link"
import { api, type WorkOrder, type TechnicianStats } from "@/lib/api"
import { useAuth } from "@/lib/auth-context"
import { TechnicianDashboard } from "@/app/components/TechnicianDashboard"
import AIAssistantSidebar from "@/app/components/AIAssistantSidebar"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { motion, AnimatePresence } from "framer-motion"

export default function TechnicianPortal() {
  const router = useRouter()
  const { technicianEmail, logout, isAuthenticated } = useAuth()
  const [workOrders, setWorkOrders] = useState<WorkOrder[]>([])
  const [stats, setStats] = useState<TechnicianStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [statsLoading, setStatsLoading] = useState(true)
  const [filter, setFilter] = useState<"all" | "pending" | "in_progress" | "completed" | "needs_review">("all")
  const [sortBy, setSortBy] = useState<'leak_probability' | 'created_ts'>('leak_probability')
  const [aiSidebarOpen, setAiSidebarOpen] = useState(false)

  // Redirect to login if not authenticated
  useEffect(() => {
    if (!isAuthenticated) {
      router.push("/technician/login")
    }
  }, [isAuthenticated, router])

  useEffect(() => {
    if (isAuthenticated && technicianEmail) {
      fetchWorkOrders()
      fetchStats()
    }
  }, [filter, sortBy, isAuthenticated, technicianEmail])

  const fetchStats = async () => {
    if (!technicianEmail) return
    
    setStatsLoading(true)
    try {
      const response = await api.getTechnicianStats(technicianEmail)
      setStats(response.stats)
    } catch (error) {
      console.error("Failed to fetch technician stats:", error)
    } finally {
      setStatsLoading(false)
    }
  }

  const fetchWorkOrders = async () => {
    if (!technicianEmail) return
    
    setLoading(true)
    try {
      let statusFilter: string | undefined = undefined
      
      if (filter === "pending") statusFilter = "PENDING"
      else if (filter === "in_progress") statusFilter = "IN_PROGRESS"
      else if (filter === "completed") statusFilter = "COMPLETED"
      else if (filter === "needs_review") statusFilter = "NEEDS_REVIEW"
      
      const response = await api.getWorkOrders(technicianEmail, statusFilter, sortBy)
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

  const getPriorityIndicator = (leakProbability: number) => {
    const isHigh = leakProbability >= 0.5
    return (
      <div className={`relative flex h-3 w-3 mr-2`}>
        {isHigh && <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>}
        <span className={`relative inline-flex rounded-full h-3 w-3 ${isHigh ? 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.6)]' : 'bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]'}`}></span>
      </div>
    )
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
        return "bg-slate-100 text-slate-500 border-slate-200"
    }
  }

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString()
  }

  if (!isAuthenticated || !technicianEmail) {
    return null // Will redirect to login
  }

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
                <p className="text-sm text-muted-foreground">Technician Portal</p>
              </div>
            </div>

            <nav className="flex gap-4 items-center">
              <div className="hidden md:flex items-center gap-2 px-3 py-1.5 rounded-full bg-white/50 border border-white/40 backdrop-blur-sm">
                <span className="text-sm text-slate-500">Logged in as:</span>
                <span className="text-sm font-medium text-slate-700">{technicianEmail}</span>
              </div>
              <Link href="/">
                <Button variant="ghost" className="hover:bg-blue-50 hover:text-blue-600">Dashboard</Button>
              </Link>
              <Button 
                onClick={() => setAiSidebarOpen(true)}
                variant="default" 
                className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white shadow-md hover:shadow-lg transition-all"
              >
                <Sparkles className="mr-2 h-4 w-4" />
                AI Assistant
              </Button>
              <Link href="/simulator">
                <Button variant="outline" className="border-blue-200 hover:bg-blue-50 hover:text-blue-600">Simulator</Button>
              </Link>
              <Button variant="outline" onClick={handleLogout} className="border-red-200 hover:bg-red-50 hover:text-red-600">
                <LogOut className="mr-2 h-4 w-4" />
                Logout
              </Button>
            </nav>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-4 lg:px-6 py-4 lg:py-8">
        {/* BI Dashboard */}
        {!statsLoading && stats && (
          <TechnicianDashboard stats={stats} technicianEmail={technicianEmail} />
        )}

        {/* Page Header */}
        <motion.div 
          initial={{ opacity: 0, y: -10 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-6 lg:mb-8 mt-4 lg:mt-0"
        >
          <h2 className="text-2xl lg:text-3xl font-bold text-slate-800">My Work Orders</h2>
          <p className="mt-1 lg:mt-2 text-sm lg:text-base text-slate-500">Manage your assigned maintenance tasks</p>
        </motion.div>

        {/* Filters and Sort Controls */}
        <div className="mb-6 flex flex-col lg:flex-row gap-4 lg:items-center p-4 rounded-2xl bg-white/40 backdrop-blur-md border border-white/40 shadow-sm">
          {/* Status Filters */}
          <div className="flex gap-2 overflow-x-auto pb-2 lg:pb-0 w-full lg:w-auto no-scrollbar">
            <Button variant={filter === "all" ? "default" : "outline"} onClick={() => setFilter("all")} className={`whitespace-nowrap ${filter === "all" ? "bg-blue-600 hover:bg-blue-700" : "bg-white/50"}`}>
              All Orders
            </Button>
            <Button variant={filter === "pending" ? "default" : "outline"} onClick={() => setFilter("pending")} className={`whitespace-nowrap ${filter === "pending" ? "bg-yellow-500 hover:bg-yellow-600" : "bg-white/50"}`}>
              Pending
            </Button>
            <Button variant={filter === "in_progress" ? "default" : "outline"} onClick={() => setFilter("in_progress")} className={`whitespace-nowrap ${filter === "in_progress" ? "bg-blue-500 hover:bg-blue-600" : "bg-white/50"}`}>
              In Progress
            </Button>
            <Button variant={filter === "completed" ? "default" : "outline"} onClick={() => setFilter("completed")} className={`whitespace-nowrap ${filter === "completed" ? "bg-green-500 hover:bg-green-600" : "bg-white/50"}`}>
              Completed
            </Button>
            <Button variant={filter === "needs_review" ? "default" : "outline"} onClick={() => setFilter("needs_review")} className={`whitespace-nowrap ${filter === "needs_review" ? "bg-orange-500 hover:bg-orange-600" : "bg-white/50"}`}>
              Needs Review
            </Button>
          </div>

          {/* Sort Control */}
          <div className="ml-auto w-full lg:w-auto flex items-center gap-2">
            <span className="text-sm text-slate-500 whitespace-nowrap">Sort by:</span>
            <Select value={sortBy} onValueChange={(value) => setSortBy(value as 'leak_probability' | 'created_ts')}>
              <SelectTrigger className="w-full lg:w-[180px] bg-white/80 border-slate-200">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="leak_probability">
                  <div className="flex items-center gap-2">
                    <TrendingDown className="h-4 w-4" />
                    Leak Priority
                  </div>
                </SelectItem>
                <SelectItem value="created_ts">
                  <div className="flex items-center gap-2">
                    <Clock className="h-4 w-4" />
                    Creation Time
                  </div>
                </SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>

        {/* Work Orders Grid */}
        {loading ? (
          <div className="flex h-64 items-center justify-center">
            <div className="flex flex-col items-center gap-2">
              <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-500 border-t-transparent"></div>
              <div className="text-slate-500">Loading work orders...</div>
            </div>
          </div>
        ) : workOrders.length === 0 ? (
          <Card className="bg-white/60 backdrop-blur-xl border-white/40">
            <CardContent className="flex h-64 items-center justify-center">
              <div className="text-center">
                <CheckCircle2 className="mx-auto h-12 w-12 text-slate-300" />
                <p className="mt-4 font-medium text-slate-600">No work orders found</p>
                <p className="mt-2 text-sm text-slate-400">
                  {filter === "all"
                    ? "All caught up! No work orders assigned to you."
                    : `No ${filter.replace("_", " ")} work orders.`}
                </p>
              </div>
            </CardContent>
          </Card>
        ) : (
          <motion.div 
            layout
            className="grid gap-4 lg:gap-6 grid-cols-1 md:grid-cols-2 lg:grid-cols-3"
          >
            <AnimatePresence>
              {workOrders.map((wo) => (
                <motion.div
                  layout
                  key={wo.WORKORDER_ID}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  exit={{ opacity: 0, scale: 0.9 }}
                  whileHover={{ y: -5, transition: { duration: 0.2 } }}
                >
                  <Card className="h-full bg-white/70 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300 overflow-hidden group">
                    <div className={`absolute top-0 left-0 w-1 h-full ${wo.LEAK_PROBABILITY >= 0.5 ? 'bg-red-500' : 'bg-green-500'}`} />
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between">
                        <div className="flex items-center gap-2">
                          {getPriorityIndicator(wo.LEAK_PROBABILITY)}
                          <Badge variant="outline" className="bg-white/50 font-mono text-xs">
                            {wo.WORKORDER_ID}
                          </Badge>
                        </div>
                        <Badge className={getStatusColor(wo.STATUS)}>{wo.STATUS.replace("_", " ")}</Badge>
                      </div>
                      <CardTitle className="text-lg mt-2 flex items-center justify-between">
                        <span>Segment: {wo.SEGMENT_ID}</span>
                      </CardTitle>
                      <CardDescription>
                        <div className="flex items-center gap-2 mt-1">
                          <span className="text-xs text-slate-500">Leak Probability:</span>
                          <div className="flex-1 h-2 bg-slate-100 rounded-full overflow-hidden w-24">
                            <div 
                              className={`h-full rounded-full ${wo.LEAK_PROBABILITY >= 0.5 ? 'bg-gradient-to-r from-red-500 to-orange-500' : 'bg-gradient-to-r from-green-500 to-emerald-500'}`}
                              style={{ width: `${wo.LEAK_PROBABILITY * 100}%` }}
                            />
                          </div>
                          <span className={`text-xs font-bold ${wo.LEAK_PROBABILITY >= 0.5 ? "text-red-600" : "text-green-600"}`}>
                            {(wo.LEAK_PROBABILITY * 100).toFixed(0)}%
                          </span>
                        </div>
                      </CardDescription>
                    </CardHeader>
                    <CardContent>
                      <div className="grid gap-3 text-sm">
                        <div className="flex items-center gap-2 text-slate-500">
                          <Calendar className="h-4 w-4" />
                          <span>Created: {formatDate(wo.CREATED_TS)}</span>
                        </div>
                        {wo.START_TS && (
                          <div className="flex items-center gap-2 text-blue-600 bg-blue-50 p-2 rounded-lg">
                            <Clock className="h-4 w-4" />
                            <span>Started: {formatDate(wo.START_TS)}</span>
                          </div>
                        )}
                        {wo.NOTES && (
                          <div className="mt-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-600 border border-slate-100 italic">
                            "{wo.NOTES}"
                          </div>
                        )}
                        
                        <div className="mt-4 pt-4 border-t border-slate-100 flex justify-end">
                          <Link href={`/technician/${wo.WORKORDER_ID}`} className="w-full">
                            <Button className="w-full bg-white border border-slate-200 text-slate-700 hover:bg-blue-50 hover:text-blue-600 hover:border-blue-200 transition-all shadow-sm">
                              View Details
                            </Button>
                          </Link>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                </motion.div>
              ))}
            </AnimatePresence>
          </motion.div>
        )}
      </main>

      {/* AI Assistant Sidebar */}
      <AIAssistantSidebar 
        isOpen={aiSidebarOpen}
        onClose={() => setAiSidebarOpen(false)}
        userEmail={technicianEmail}
      />

      {/* Mobile AI Assistant FAB */}
      <Button
        onClick={() => setAiSidebarOpen(true)}
        className="fixed bottom-24 right-4 h-14 w-14 rounded-full shadow-xl bg-gradient-to-r from-blue-600 to-purple-600 text-white lg:hidden z-40 flex items-center justify-center"
      >
        <Sparkles className="h-6 w-6" />
      </Button>
    </div>
  )
}
