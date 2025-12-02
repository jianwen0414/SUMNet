/**
 * API client for Rapid Seal backend
 */

const API_BASE_URL = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:5000"

export interface TelemetryData {
  sensor_id: string
  segment_id: string
  flow_rate: number
  pressure: number
  temperature: number
  assigned_to?: string // Optional technician email
}

export interface WorkOrder {
  WORKORDER_ID: string
  SEGMENT_ID: string
  ALERT_ID: string
  CREATED_TS: string
  START_TS?: string
  CLOSED_TS?: string
  STATUS: string
  ASSIGNED_TO: string
  NOTES?: string
  IMAGE_ID?: string
  LEAK_PROBABILITY: number  // Probability 0.0-1.0 from ML model
  FIX_DESCRIPTION?: string
  IMAGE_URL?: string
}

export interface SummaryStats {
  open_workorders: number
  completed_workorders: number
  high_risk_segments: number
}

export interface TelemetryRecord {
  TELEMETRY_ID: string
  SENSOR_ID: string
  SEGMENT_ID: string
  TS: string
  FLOW_RATE: number
  PRESSURE: number
  TEMPERATURE: number
}

export interface TechnicianStats {
  total: number
  pending: number
  in_progress: number
  completed: number
  needs_review: number
  closed: number
  high_priority: number
  avg_completion_time_hours: number
}

export const api = {
  async ingestTelemetry(data: TelemetryData) {
    const response = await fetch(`${API_BASE_URL}/ingest-telemetry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async getWorkOrders(assignedTo?: string, status?: string, sortBy?: 'leak_probability' | 'created_ts'): Promise<{ workorders: WorkOrder[]; sort_by: string }> {
    const params = new URLSearchParams()
    if (assignedTo) params.append("assigned_to", assignedTo)
    if (status) params.append("status", status)
    if (sortBy) params.append("sort_by", sortBy)

    const response = await fetch(`${API_BASE_URL}/workorders?${params.toString()}`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async startWorkOrder(workorderId: string) {
    const response = await fetch(`${API_BASE_URL}/workorders/${workorderId}/start`, {
      method: "POST",
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async uploadImage(workorderId: string, imageFile: File, uploadedBy: string, fixDescription?: string) {
    const formData = new FormData()
    formData.append("image", imageFile)
    formData.append("uploaded_by", uploadedBy)
    if (fixDescription) {
      formData.append("fix_description", fixDescription)
    }

    const response = await fetch(`${API_BASE_URL}/workorders/${workorderId}/upload_image`, {
      method: "POST",
      body: formData,
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async getSummary(): Promise<{ stats: SummaryStats }> {
    const response = await fetch(`${API_BASE_URL}/summary`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async getTelemetry(segmentId?: string, sensorId?: string, limit: number = 50): Promise<{ telemetry: TelemetryRecord[] }> {
    const params = new URLSearchParams()
    if (segmentId) params.append("segment_id", segmentId)
    if (sensorId) params.append("sensor_id", sensorId)
    params.append("limit", limit.toString())

    const response = await fetch(`${API_BASE_URL}/telemetry?${params.toString()}`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async getSegments(): Promise<{ segments: string[] }> {
    const response = await fetch(`${API_BASE_URL}/segments`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },
  async getSensors(segmentId?: string): Promise<{ sensors: string[] }> {
    const params = new URLSearchParams()
    if (segmentId) params.append("segment_id", segmentId)

    const response = await fetch(`${API_BASE_URL}/sensors?${params.toString()}`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async getTechnicianStats(assignedTo: string): Promise<{ stats: TechnicianStats; technician: string }> {
    const params = new URLSearchParams()
    params.append("assigned_to", assignedTo)

    const response = await fetch(`${API_BASE_URL}/technician/stats?${params.toString()}`)

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async summarizeRequest(department: string, description: string) {
    const response = await fetch(`${API_BASE_URL}/ai/summarize_request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ department, description }),
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async createExternalRequest(workorderId: string, department: string, description: string) {
    const response = await fetch(`${API_BASE_URL}/workorders/${workorderId}/external_request`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ department, description }),
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },

  async updateFixDescription(workorderId: string, description: string) {
    const response = await fetch(`${API_BASE_URL}/workorders/${workorderId}/fix_description`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ description }),
    })

    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }

    return response.json()
  },
} 

