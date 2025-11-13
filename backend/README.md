# SUMNet Backend API

Flask-based backend for Smart Utility Monitoring Network (Water Leak Detection System)

## Features

- 📊 Telemetry data ingestion from IoT sensors
- 🤖 ML model integration for leak prediction
- 🔄 SAP BPA workflow automation
- 💾 SAP HANA Cloud database integration
- 📸 Image-based QA verification
- 📈 Dashboard analytics

## Setup

### 1. Install Dependencies

\`\`\`bash
cd backend
pip install -r requirements.txt
\`\`\`

### 2. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

\`\`\`bash
cp .env.example .env
\`\`\`

Required variables:
- `HANA_HOST`, `HANA_PORT`, `HANA_USER`, `HANA_PASS` - SAP HANA Cloud credentials
- `LEAK_MODEL_URL` - ML model endpoint for leak detection
- `IMAGE_MODEL_URL` - ML model endpoint for image verification
- `BPA_WORKFLOW_URL`, `BPA_AUTH_TOKEN` - SAP BPA credentials

### 3. Initialize Database

Run the SQL script to create tables in HANA Cloud:

\`\`\`bash
# Use SAP HANA Studio or DBeaver to execute:
scripts/01_create_tables.sql
\`\`\`

### 4. Run the Server

\`\`\`bash
python app.py
\`\`\`

Server runs on `http://localhost:5000`

## API Endpoints

### POST /ingest-telemetry
Ingest sensor data and trigger leak detection

**Request:**
\`\`\`json
{
  "sensor_id": "SENSOR-001",
  "segment_id": "SEG-1001",
  "flow": 150.5,
  "pressure": 1.8,
  "vibration": 0.45
}
\`\`\`

### GET /workorders
List work orders (supports filtering)

**Query params:**
- `assigned_to` - Filter by technician email
- `status` - Filter by status (PENDING, IN_PROGRESS, COMPLETED)

### POST /workorders/:id/start
Start a work order

### POST /workorders/:id/upload_image
Upload repair image for QA verification

**Form data:**
- `image` - Image file
- `uploaded_by` - Technician email

### GET /summary
Get dashboard statistics

## Deployment to Render

1. Create new Web Service on Render
2. Connect your GitHub repository
3. Set build command: `pip install -r requirements.txt`
4. Set start command: `python app.py`
5. Add all environment variables from `.env.example`

## Testing

See `simulate_telemetry.py` and `test_bpa.py` for testing utilities.
