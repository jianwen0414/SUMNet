const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:5000';

export interface TelemetryData {
  sensor_id: string;
  segment_id: string;
  flow_rate: number;
  pressure: number;
  temperature: number;
}

export async function ingestTelemetry(data: TelemetryData) {
  const response = await fetch(`${API_BASE_URL}/ingest-telemetry`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const error = await response.text();
    throw new Error(`API error: ${response.statusText}\n${error}`);
  }

  return response.json();
}

export async function getWorkOrders() {
  const response = await fetch(`${API_BASE_URL}/workorders`);
  if (!response.ok) throw new Error('Failed to fetch work orders');
  return response.json();
}

export async function getSummary() {
  const response = await fetch(`${API_BASE_URL}/summary`);
  if (!response.ok) throw new Error('Failed to fetch summary');
  return response.json();
}