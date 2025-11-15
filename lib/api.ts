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
}

export interface SummaryStats {
  open_workorders: number
  completed_workorders: number
  high_risk_segments: number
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

  async getWorkOrders(assignedTo?: string, status?: string): Promise<{ workorders: WorkOrder[] }> {
    const params = new URLSearchParams()
    if (assignedTo) params.append("assigned_to", assignedTo)
    if (status) params.append("status", status)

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

  async uploadImage(workorderId: string, imageFile: File, uploadedBy: string) {
    const formData = new FormData()
    formData.append("image", imageFile)
    formData.append("uploaded_by", uploadedBy)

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
}
