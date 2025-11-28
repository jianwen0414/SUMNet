"use client"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Activity, CheckCircle2, Clock, AlertTriangle, TrendingUp, Timer } from "lucide-react"
import type { TechnicianStats } from "@/lib/api"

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

  return (
    <div className="mb-8">
      <div className="mb-6">
        <h2 className="text-2xl font-bold text-foreground">Performance Dashboard</h2>
        <p className="text-sm text-muted-foreground mt-1">Overview of your work order statistics</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {/* Total Work Orders */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Work Orders</CardTitle>
            <Activity className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats.total}</div>
            <p className="text-xs text-muted-foreground mt-1">
              All time assignments
            </p>
          </CardContent>
        </Card>

        {/* Active Work Orders */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active Orders</CardTitle>
            <Clock className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">{activeOrders}</div>
            <p className="text-xs text-muted-foreground mt-1">
              {stats.pending} pending, {stats.in_progress} in progress
            </p>
          </CardContent>
        </Card>

        {/* High Priority */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">High Priority</CardTitle>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats.high_priority}</div>
            <p className="text-xs text-muted-foreground mt-1">
              Leak probability ≥ 50%
            </p>
          </CardContent>
        </Card>

        {/* Completion Rate */}
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Completion Rate</CardTitle>
            <TrendingUp className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">{completionRate}%</div>
            <p className="text-xs text-muted-foreground mt-1">
              {stats.completed} of {stats.total} completed
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Status Breakdown */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3 mt-4">
        {/* Pending */}
        <Card className="border-yellow-500/20 bg-yellow-500/5">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <div className="h-3 w-3 rounded-full bg-yellow-500"></div>
              Pending
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-yellow-600">{stats.pending}</div>
          </CardContent>
        </Card>

        {/* In Progress */}
        <Card className="border-blue-500/20 bg-blue-500/5">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <div className="h-3 w-3 rounded-full bg-blue-500"></div>
              In Progress
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-blue-600">{stats.in_progress}</div>
          </CardContent>
        </Card>

        {/* Needs Review */}
        <Card className="border-orange-500/20 bg-orange-500/5">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <div className="h-3 w-3 rounded-full bg-orange-500"></div>
              Needs Review
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-orange-600">{stats.needs_review}</div>
          </CardContent>
        </Card>

        {/* Completed */}
        <Card className="border-green-500/20 bg-green-500/5">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <div className="h-3 w-3 rounded-full bg-green-500"></div>
              Completed
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-green-600">{stats.completed}</div>
          </CardContent>
        </Card>

        {/* Average Completion Time */}
        <Card className="border-primary/20 bg-primary/5 md:col-span-2 lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-sm font-medium flex items-center gap-2">
              <Timer className="h-4 w-4 text-primary" />
              Average Completion Time
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-primary">
              {stats.avg_completion_time_hours > 0 
                ? `${stats.avg_completion_time_hours}h` 
                : 'N/A'}
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              {stats.avg_completion_time_hours > 0 
                ? 'From creation to closure'
                : 'No completed work orders yet'}
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
