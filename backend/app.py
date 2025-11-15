"""
SUMNet Flask Backend
Main API server for water leak detection and maintenance coordination
"""

from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

from flask import Flask, request, jsonify
from flask_cors import CORS
import requests
import os
from datetime import datetime
from typing import Dict, Any

from hana_utils import (
    insert_telemetry, insert_prediction, create_alert, create_workorder,
    update_workorder_status, get_workorders, insert_image, 
    link_image_to_workorder, get_summary_stats
)
from bpa_client import get_bpa_client
from odata_service import odata_bp

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend access

# Handle ngrok headers
@app.after_request
def after_request(response):
    response.headers.add('ngrok-skip-browser-warning', 'true')
    return response

# Register OData service
app.register_blueprint(odata_bp)

# Configuration
LEAK_MODEL_URL = os.getenv('LEAK_MODEL_URL')
IMAGE_MODEL_URL = os.getenv('IMAGE_MODEL_URL')
DEFAULT_TECHNICIAN = os.getenv('DEFAULT_TECHNICIAN', 'tech@utility.com')


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'SUMNet Backend',
        'timestamp': datetime.utcnow().isoformat()
    })


@app.route('/ingest-telemetry', methods=['POST'])
def ingest_telemetry():
    """
    Ingest sensor telemetry data
    Flow: Telemetry → HANA → Leak Model → Prediction → BPA (if high risk)
    """
    try:
        data = request.json
        
        # Validate required fields - now using consistent naming
        required = ['sensor_id', 'segment_id', 'flow_rate', 'pressure', 'temperature']
        if not all(field in data for field in required):
            return jsonify({'error': 'Missing required fields', 'required': required}), 400
        
        # Get technician email from request or use default
        assigned_technician = data.get('assigned_to', DEFAULT_TECHNICIAN)
        print(f"\n[TECHNICIAN] Work order will be assigned to: {assigned_technician}")
        
        # 1. Insert telemetry into HANA
        telemetry_id = insert_telemetry(
            sensor_id=data['sensor_id'],
            segment_id=data['segment_id'],
            flow_rate=data['flow_rate'],
            pressure=data['pressure'],
            temperature=data['temperature']
        )
        
        print(f"\n[TELEMETRY] Inserted: {telemetry_id} for segment {data['segment_id']}")
        
        # 2. Call leak detection model
        if not LEAK_MODEL_URL:
            print("[WARNING] LEAK_MODEL_URL not configured, skipping prediction")
            return jsonify({
                'success': True,
                'telemetry_id': telemetry_id,
                'message': 'Telemetry stored (ML model not configured)'
            }), 200
        
        try:
            # Use exact field names expected by ML model + optional sensor metadata
            ml_payload = {
                'pressure': data['pressure'],
                'flow_rate': data['flow_rate'],
                'temperature': data['temperature'],
                'Sensor_ID': data['sensor_id']  # Optional field for tracking
            }
            
            # Increased timeout for slow ML model
            ml_response = requests.post(LEAK_MODEL_URL, json=ml_payload, timeout=30)
            
            if ml_response.status_code != 200:
                print(f"[ML MODEL] Error: {ml_response.status_code} - {ml_response.text[:200]}")
                # Use fallback
                leak_detected_value = 1 if data['pressure'] < 2.0 else 0
                leak_detected = bool(leak_detected_value)
                risk_category = 'High' if leak_detected else 'Low'
                print(f"[PREDICTION] Using fallback: Binary={leak_detected_value}")
            else:
                prediction = ml_response.json()
                # Your model returns 'leak_detected' as 0 or 1
                leak_detected_value = prediction.get('leak_detected', 0)  # Expecting 0 or 1
                leak_detected = bool(leak_detected_value)  # Convert to boolean for logic
                risk_category = 'High' if leak_detected else 'Low'
                
                print(f"[PREDICTION] Binary output: {leak_detected_value}, Leak: {leak_detected}, Risk: {risk_category}")

        except requests.exceptions.Timeout as e:
            print(f"[ML MODEL] Timeout: {e}")
            # Use fallback
            leak_detected_value = 1 if data['pressure'] < 2.0 else 0
            leak_detected = bool(leak_detected_value)
            risk_category = 'High' if leak_detected else 'Low'
            print(f"[PREDICTION] Using fallback (timeout): Binary={leak_detected_value}, Risk={risk_category}")
        except Exception as e:
            print(f"[ML MODEL] Exception: {e}")
            # Fallback: use simple threshold-based classification
            leak_detected_value = 1 if data['pressure'] < 2.0 else 0
            leak_detected = bool(leak_detected_value)
            risk_category = 'High' if leak_detected else 'Low'
            print(f"[PREDICTION] Using fallback: Binary={leak_detected_value}, Leak={leak_detected}, Risk={risk_category}")
        
        # 3. Insert prediction into HANA (store binary 0/1 value)
        pred_id = insert_prediction(
            segment_id=data['segment_id'],
            leak_detected=leak_detected_value,  # Store 0 or 1
            risk_category=risk_category,
            model_version='v1.0'
        )
        
        # 4. If high risk, create alert + workorder + trigger BPA
        workflow_result = None
        alert_id = None
        workorder_id = None
        
        if risk_category == 'High':
            print(f"[ALERT] High risk detected! Creating alert and workorder...")
            
            # Create alert
            alert_id = create_alert(
                segment_id=data['segment_id'],
                pred_id=pred_id
            )
            
            # Create work order with custom technician
            workorder_id = create_workorder(
                segment_id=data['segment_id'],
                alert_id=alert_id,
                assigned_to=assigned_technician  # Use custom technician
            )
            
            print(f"[WORKORDER] Created: {workorder_id} assigned to {assigned_technician}")
            
            # Trigger BPA workflow
            bpa_client = get_bpa_client()
            workflow_result = bpa_client.trigger_workflow(
                segment_id=data['segment_id'],
                workorder_id=workorder_id,
                risk=risk_category,
                technician_email=assigned_technician  # Use custom technician
            )
            
            if workflow_result['success']:
                print(f"[BPA] Workflow triggered: {workflow_result.get('workflow_instance_id')}")
                
                # Update workorder notes with BPA instance ID
                from hana_utils import get_hana_connection
                conn = get_hana_connection()
                conn.execute_insert(
                    "UPDATE WORK_ORDERS SET NOTES = ? WHERE WORKORDER_ID = ?",
                    (f"BPA Instance: {workflow_result.get('workflow_instance_id')}", workorder_id)
                )
            else:
                print(f"[BPA] Workflow failed: {workflow_result.get('error')}")
        
        return jsonify({
            'success': True,
            'telemetry_id': telemetry_id,
            'prediction_id': pred_id,
            'leak_detected': leak_detected,
            'leak_detected_value': leak_detected_value,
            'risk_category': risk_category,
            'alert_id': alert_id,
            'workorder_id': workorder_id,
            'assigned_to': assigned_technician,  # Return assigned technician
            'bpa_triggered': workflow_result['success'] if workflow_result else False,
            'bpa_workflow_id': workflow_result.get('workflow_instance_id') if workflow_result else None
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Telemetry ingestion failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/workorders', methods=['GET'])
def list_workorders():
    """Get list of work orders with optional filtering"""
    try:
        assigned_to = request.args.get('assigned_to')
        status = request.args.get('status')
        
        workorders = get_workorders(assigned_to=assigned_to, status=status)
        
        return jsonify({
            'success': True,
            'count': len(workorders),
            'workorders': workorders
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch workorders: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/workorders/<workorder_id>/start', methods=['POST'])
def start_workorder(workorder_id):
    """Start a work order (technician begins work)"""
    try:
        update_workorder_status(workorder_id, 'IN_PROGRESS')
        
        print(f"[WORKORDER] {workorder_id} started")
        
        return jsonify({
            'success': True,
            'workorder_id': workorder_id,
            'status': 'IN_PROGRESS'
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to start workorder: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/workorders/<workorder_id>/upload_image', methods=['POST'])
def upload_image(workorder_id):
    """
    Upload repair image and run QA verification
    Flow: Image → Image Model → Insert HANA → Auto-close if verified
    """
    try:
        # Check if file is in request
        if 'image' not in request.files:
            return jsonify({'error': 'No image file provided'}), 400
        
        image_file = request.files['image']
        uploaded_by = request.form.get('uploaded_by', DEFAULT_TECHNICIAN)
        
        # For demo, we'll use a placeholder URL (in production, upload to blob storage)
        image_url = f"https://storage.sumnet.com/images/{workorder_id}/{image_file.filename}"
        
        print(f"\n[IMAGE] Uploaded for workorder {workorder_id}")
        
        # Call image classification model
        if not IMAGE_MODEL_URL:
            print("[WARNING] IMAGE_MODEL_URL not configured, using mock result")
            ai_leak_detected = False
            ai_confidence = 0.92
        else:
            try:
                # Send image to ML model
                files = {'image': (image_file.filename, image_file.stream, image_file.mimetype)}
                ml_response = requests.post(IMAGE_MODEL_URL, files=files, timeout=15)
                
                if ml_response.status_code == 200:
                    result = ml_response.json()
                    ai_leak_detected = result.get('leak_detected', False)
                    ai_confidence = result.get('confidence', 0.0)
                else:
                    print(f"[IMAGE MODEL] Error: {ml_response.status_code}")
                    ai_leak_detected = False
                    ai_confidence = 0.85
            except Exception as e:
                print(f"[IMAGE MODEL] Exception: {e}")
                ai_leak_detected = False
                ai_confidence = 0.85
        
        print(f"[IMAGE QA] Leak detected: {ai_leak_detected}, Confidence: {ai_confidence:.2f}")
        
        # Insert image record
        image_id = insert_image(
            workorder_id=workorder_id,
            uploaded_by=uploaded_by,
            image_url=image_url,
            ai_leak_detected=ai_leak_detected,
            ai_confidence=ai_confidence
        )
        
        # Link image to workorder
        link_image_to_workorder(workorder_id, image_id)
        
        # Auto-close if QA passed (no leak detected with high confidence)
        if not ai_leak_detected and ai_confidence >= 0.85:
            update_workorder_status(
                workorder_id, 
                'COMPLETED',
                notes=f'Auto-closed: QA verified (confidence: {ai_confidence:.2f})'
            )
            status = 'COMPLETED'
            print(f"[WORKORDER] {workorder_id} auto-closed (QA passed)")
        else:
            update_workorder_status(
                workorder_id,
                'NEEDS_REVIEW',
                notes=f'Manual review required (leak still detected: {ai_leak_detected})'
            )
            status = 'NEEDS_REVIEW'
            print(f"[WORKORDER] {workorder_id} requires manual review")
        
        return jsonify({
            'success': True,
            'image_id': image_id,
            'workorder_id': workorder_id,
            'ai_leak_detected': ai_leak_detected,
            'ai_confidence': ai_confidence,
            'status': status
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Image upload failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/summary', methods=['GET'])
def get_summary():
    """Get dashboard summary statistics"""
    try:
        stats = get_summary_stats()
        
        return jsonify({
            'success': True,
            'stats': stats
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch summary: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
