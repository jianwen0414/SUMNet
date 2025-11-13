# SUMNet - Smart Utility Monitoring Network

Complete working prototype for water leak detection and maintenance coordination system integrated with SAP Business Technology Platform (BTP).

## Architecture

**Frontend:** Next.js 15 React application with real-time dashboard and technician portal

**Backend:** Python Flask API with SAP HANA Cloud integration

**ML Services:** External REST APIs for leak detection and image QA verification

**SAP BTP Integration:**
- SAP HANA Cloud for data storage
- SAP Build Process Automation for workflow orchestration
- SAP Analytics Cloud for embedded dashboards

## System Flow

1. **Telemetry Ingestion** - IoT sensors send flow, pressure, and vibration data
2. **Leak Prediction** - ML model analyzes telemetry and predicts leak probability
3. **Automated Workflow** - High-risk predictions trigger SAP BPA workflows and create work orders
4. **Technician Portal** - Field technicians view assignments and start maintenance
5. **QA Verification** - Image upload triggers AI verification to auto-close work orders
6. **Analytics** - SAP Analytics Cloud visualizes live data from HANA

## Quick Start

### Backend Setup

\`\`\`bash
cd backend
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your SAP credentials
python app.py
\`\`\`

### Frontend Setup

\`\`\`bash
npm install
cp .env.local.example .env.local
# Edit .env.local with backend URL
npm run dev
\`\`\`

### Database Setup

Execute the SQL script in SAP HANA Cloud:
\`\`\`bash
scripts/01_create_tables.sql
\`\`\`

## Environment Variables

### Backend (.env)

\`\`\`
HANA_HOST=your-hana-host.hanacloud.ondemand.com
HANA_PORT=443
HANA_USER=your-user
HANA_PASS=your-password

LEAK_MODEL_URL=https://sumnet-leak-model.onrender.com/predict
IMAGE_MODEL_URL=https://sumnet-image-qa.onrender.com/predict

BPA_WORKFLOW_URL=https://api.workflow.cloud.sap/workflow/rest/v1/workflow-instances
BPA_AUTH_TOKEN=your-bpa-token

DEFAULT_TECHNICIAN=tech@utility.com
\`\`\`

### Frontend (.env.local)

\`\`\`
NEXT_PUBLIC_BACKEND_URL=http://localhost:5000
NEXT_PUBLIC_SAC_IFRAME_URL=https://your-sac-tenant.cloud.sap/...
NEXT_PUBLIC_DEFAULT_TECHNICIAN=tech@utility.com
\`\`\`

## Testing

### Test BPA Connectivity
\`\`\`bash
cd backend
python test_bpa.py
\`\`\`

### Run Telemetry Simulation
\`\`\`bash
cd backend
python simulate_telemetry.py 10 2 0.3
# Args: num_readings, interval_seconds, leak_probability
\`\`\`

### Web Simulator
Navigate to http://localhost:3000/simulator in the frontend

## API Endpoints

- `POST /ingest-telemetry` - Ingest sensor data
- `GET /workorders` - List work orders (supports filtering)
- `POST /workorders/:id/start` - Start work order
- `POST /workorders/:id/upload_image` - Upload QA image
- `GET /summary` - Dashboard statistics

## Deployment

### Backend (Render.com)
1. Create Web Service
2. Connect repository
3. Build: `pip install -r requirements.txt`
4. Start: `python app.py`
5. Add environment variables

### Frontend (Vercel)
1. Import repository
2. Framework: Next.js
3. Add environment variables
4. Deploy

## Demo Flow (2 minutes)

1. Open dashboard at http://localhost:3000
2. Navigate to Simulator
3. Generate "Leak Scenario" telemetry
4. Send telemetry - observe High Risk detection
5. View created work order in Technician Portal
6. Start work order
7. Upload repair image for QA verification
8. Observe auto-closure if leak fixed
9. Check SAC dashboard for updated analytics

## Database Schema

- **TELEMETRY** - Raw sensor data
- **PREDICTIONS** - ML model predictions
- **ALERTS** - High-risk alerts
- **WORK_ORDERS** - Maintenance tasks
- **IMAGES** - QA verification images

## Features

- Real-time telemetry processing
- ML-powered leak detection
- Automated SAP BPA workflow creation
- Technician mobile portal
- AI image verification
- Live SAP Analytics Cloud dashboards
- End-to-end orchestration in under 2 minutes

## Support

For issues or questions, refer to the backend and frontend README files in their respective directories.
\`\`\`

```json file="" isHidden
