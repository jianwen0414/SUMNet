"use client"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Activity, CheckCircle2, Clock, AlertTriangle, TrendingUp, Timer } from "lucide-react"
import type { TechnicianStats } from "@/lib/api"
import { Area, AreaChart, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer, Defs, LinearGradient, Stop } from "recharts"
import { motion } from "framer-motion"

interface TechnicianDashboardProps {
  stats: TechnicianStats
  technicianEmail: string
}

export function TechnicianDashboard({ stats, technicianEmail }: TechnicianDashboardProps) {
  // Calculate completion rate
  const completionRate = stats.total > 0 
    ? Math.round((stats.completed / stats.total) * 100) 
    : 0

  // Calculate active work orders
  const activeOrders = stats.pending + stats.in_progress

  // Prepare data for chart
  const chartData = [
    { name: 'Pending', value: stats.pending },
    { name: 'In Progress', value: stats.in_progress },
    { name: 'Review', value: stats.needs_review },
    { name: 'Completed', value: stats.completed },
  ]

  return (
    <motion.div 
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.5 }}
      className="mb-8"
    >
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-slate-800">Performance Dashboard</h2>
        <p className="text-sm text-slate-500 mt-1">Overview of your work order statistics</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4 mb-6">
        {/* Total Work Orders */}
        <Card className="bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Total Work Orders</CardTitle>
            <Activity className="h-4 w-4 text-slate-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-slate-800">{stats.total}</div>
            <p className="text-xs text-slate-500 mt-1">
              All time assignments
            </p>
          </CardContent>
        </Card>

        {/* Active Work Orders */}
        <Card className="bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Active Orders</CardTitle>
            <Clock className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{activeOrders}</div>
            <p className="text-xs text-slate-500 mt-1">
              {stats.pending} pending, {stats.in_progress} in progress
            </p>
          </CardContent>
        </Card>

        {/* High Priority */}
        <Card className="bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">High Priority</CardTitle>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats.high_priority}</div>
            <p className="text-xs text-slate-500 mt-1">
              Leak probability ≥ 50%
            </p>
          </CardContent>
        </Card>

        {/* Completion Rate */}
        <Card className="bg-white/60 backdrop-blur-xl border-white/40 shadow-lg hover:shadow-xl transition-all duration-300">
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium text-slate-500">Completion Rate</CardTitle>
            <TrendingUp className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{completionRate}%</div>
            <p className="text-xs text-slate-500 mt-1">
              {stats.completed} of {stats.total} completed
            </p>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 md:grid-cols-3">
        {/* Chart Section */}
        <Card className="md:col-span-2 bg-white/70 backdrop-blur-xl border-white/40 shadow-lg rounded-2xl overflow-hidden">
          <CardHeader>
            <CardTitle className="text-slate-800">Work Order Status Distribution</CardTitle>
            <CardDescription className="text-slate-500">Visual breakdown of current workload</CardDescription>
          </CardHeader>
          <CardContent className="h-[300px]">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="colorValue" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.8}/>
                    <stop offset="95%" stopColor="#3b82f6" stopOpacity={0}/>
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                <XAxis dataKey="name" axisLine={false} tickLine={false} tick={{ fill: '#64748b' }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#64748b' }} />
                <Tooltip 
                  contentStyle={{ 
                    backgroundColor: 'rgba(255, 255, 255, 0.8)', 
                    backdropFilter: 'blur(8px)',
                    borderRadius: '12px',
                    border: '1px solid rgba(255, 255, 255, 0.5)',
                    boxShadow: '0 4px 6px -1px rgba(0, 0, 0, 0.1)'
                  }}
                />
                <Area 
                  type="monotone" 
                  dataKey="value" 
                  stroke="#3b82f6" 
                  strokeWidth={3}
                  fillOpacity={1} 
                  fill="url(#colorValue)" 
                  animationDuration={1500}
                />
              </AreaChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        {/* Average Completion Time */}
        <Card className="bg-gradient-to-br from-blue-500 to-cyan-500 text-white border-none shadow-lg rounded-2xl">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2 text-blue-100">
              <Timer className="h-4 w-4" />
              Avg. Completion Time
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col justify-center h-[200px]">
            <div className="text-5xl font-bold mb-2">
              {stats.avg_completion_time_hours > 0 
                ? `${stats.avg_completion_time_hours}h` 
                : 'N/A'}
            </div>
            <p className="text-sm text-blue-100">
              {stats.avg_completion_time_hours > 0 
                ? 'From creation to closure'
                : 'No completed work orders yet'}
            </p>
            <div className="mt-6 h-2 bg-white/20 rounded-full overflow-hidden">
              <motion.div 
                initial={{ width: 0 }}
                animate={{ width: "60%" }}
                transition={{ duration: 1.5, delay: 0.5 }}
                className="h-full bg-white/80 rounded-full"
              />
            </div>
            <p className="text-xs text-blue-200 mt-2">Efficiency Rating: Good</p>
          </CardContent>
        </Card>
      </div>
    </motion.div>
  )
}
