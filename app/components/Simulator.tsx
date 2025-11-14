'use client';

import { useState } from 'react';
import { ingestTelemetry } from '../lib/api';

export default function Simulator() {
  const [selectedSegment, setSelectedSegment] = useState('SEG-1001');
  const [flowRate, setFlowRate] = useState(150);
  const [pressure, setPressure] = useState(2.5);
  const [temperature, setTemperature] = useState(18);
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState<any>(null);

  const segments = [
    'SEG-1001', 'SEG-1002', 'SEG-1003', 'SEG-1004', 'SEG-1005',
    'SEG-2001', 'SEG-2002', 'SEG-2003', 'SEG-3001', 'SEG-3002'
  ];

  const handleSendTelemetry = async () => {
    setIsLoading(true);
    setResult(null);

    try {
      const response = await ingestTelemetry({
        sensor_id: `SENSOR-${selectedSegment}`,
        segment_id: selectedSegment,
        flow_rate: flowRate,
        pressure: pressure,
        temperature: temperature
      });

      setResult(response);
    } catch (error: any) {
      setResult({ error: error.message });
    } finally {
      setIsLoading(false);
    }
  };

  const generateLeakScenario = () => {
    setFlowRate(Math.round(200 + Math.random() * 150));
    setPressure(Number((1.2 + Math.random() * 0.7).toFixed(2)));
    setTemperature(Number((25 + Math.random() * 10).toFixed(1)));
  };

  const generateNormalScenario = () => {
    setFlowRate(Math.round(100 + Math.random() * 80));
    setPressure(Number((2.0 + Math.random() * 1.5).toFixed(2)));
    setTemperature(Number((15 + Math.random() * 7).toFixed(1)));
  };

  return (
    <div className="bg-white rounded-lg shadow p-6">
      <h2 className="text-2xl font-bold mb-4">Telemetry Simulator</h2>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Segment
          </label>
          <select
            value={selectedSegment}
            onChange={(e) => setSelectedSegment(e.target.value)}
            className="w-full border border-gray-300 rounded-md p-2"
          >
            {segments.map((seg) => (
              <option key={seg} value={seg}>{seg}</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Flow Rate (L/s): {flowRate}
          </label>
          <input
            type="range"
            min="50"
            max="400"
            value={flowRate}
            onChange={(e) => setFlowRate(Number(e.target.value))}
            className="w-full"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Pressure (bar): {pressure}
          </label>
          <input
            type="range"
            min="0.5"
            max="4.0"
            step="0.1"
            value={pressure}
            onChange={(e) => setPressure(Number(e.target.value))}
            className="w-full"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700 mb-2">
            Temperature (°C): {temperature}
          </label>
          <input
            type="range"
            min="10"
            max="40"
            step="0.5"
            value={temperature}
            onChange={(e) => setTemperature(Number(e.target.value))}
            className="w-full"
          />
        </div>

        <div className="flex gap-2">
          <button
            onClick={generateLeakScenario}
            className="flex-1 bg-red-500 text-white px-4 py-2 rounded hover:bg-red-600"
          >
            Generate Leak Scenario
          </button>
          <button
            onClick={generateNormalScenario}
            className="flex-1 bg-green-500 text-white px-4 py-2 rounded hover:bg-green-600"
          >
            Generate Normal Scenario
          </button>
        </div>

        <button
          onClick={handleSendTelemetry}
          disabled={isLoading}
          className="w-full bg-blue-600 text-white px-4 py-3 rounded-lg hover:bg-blue-700 disabled:opacity-50"
        >
          {isLoading ? 'Sending...' : 'Send Telemetry'}
        </button>

        {result && (
          <div className={`mt-4 p-4 rounded ${result.error ? 'bg-red-50' : 'bg-green-50'}`}>
            {result.error ? (
              <div>
                <p className="text-red-800 font-bold">Error</p>
                <p className="text-red-600 text-sm">{result.error}</p>
              </div>
            ) : (
              <div>
                <p className="text-green-800 font-bold">Success!</p>
                <div className="mt-2 text-sm space-y-1">
                  <p><span className="font-medium">Telemetry ID:</span> {result.telemetry_id}</p>
                  <p><span className="font-medium">Prediction:</span> {result.leak_detected_value === 1 ? '🚨 LEAK DETECTED (1)' : '✅ No leak (0)'}</p>
                  <p><span className="font-medium">Risk Level:</span> <span className={result.risk_category === 'High' ? 'text-red-600 font-bold' : 'text-green-600'}>{result.risk_category}</span></p>
                  {result.workorder_id && (
                    <>
                      <p className="text-orange-600 font-bold mt-2">⚠ Work Order Created!</p>
                      <p><span className="font-medium">Work Order ID:</span> {result.workorder_id}</p>
                    </>
                  )}
                  {result.bpa_triggered && (
                    <p className="text-blue-600 font-bold">✉️ BPA Workflow Triggered: {result.bpa_workflow_id}</p>
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}