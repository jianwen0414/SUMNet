"""
SUMNet Flask Backend
Main API server for water leak detection and maintenance coordination
"""

from dotenv import load_dotenv
load_dotenv()  # Load environment variables from .env file

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import requests
import os
import io
import uuid
from datetime import datetime
from typing import Dict, Any
from werkzeug.utils import secure_filename

from hana_utils import (
    insert_telemetry, insert_prediction, create_alert, create_workorder,
    update_workorder_status, get_workorders, insert_image, get_image_data,
    link_image_to_workorder, get_summary_stats, get_technician_stats,
    insert_external_request, get_external_requests, update_workorder_fix_description
)
from bpa_client import get_bpa_client
from odata_service import odata_bp
from image_qa import verify_pipe_image
from ai_assistant import create_assistant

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


@app.route('/images/<image_id>')
def serve_image(image_id):
    """Serve image from database"""
    try:
        image_data = get_image_data(image_id)
        if not image_data:
            return jsonify({'error': 'Image not found'}), 404
            
        return send_file(
            io.BytesIO(image_data),
            mimetype='image/jpeg',
            as_attachment=False,
            download_name=f"{image_id}.jpg"
        )
    except Exception as e:
        print(f"[ERROR] Failed to serve image: {e}")
        return jsonify({'error': str(e)}), 500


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
                leak_detected = data['pressure'] < 2.0
                leak_probability = 0.85 if leak_detected else 0.15
                risk_category = 'High' if leak_detected else 'Low'
                print(f"[PREDICTION] Using fallback: Probability={leak_probability:.4f}")
            else:
                prediction = ml_response.json()
                # Extract actual leak probability (0.0 to 1.0) from model
                leak_probability = prediction.get('leak_probability', 0.0)
                leak_detected = prediction.get('leak_detected', False)
                risk_category = 'High' if leak_detected else 'Low'
                
                print(f"[PREDICTION] ML output: Probability={leak_probability:.4f}, Leak={leak_detected}, Risk={risk_category}")

        except requests.exceptions.Timeout as e:
            print(f"[ML MODEL] Timeout: {e}")
            # Use fallback
            leak_detected = data['pressure'] < 2.0
            leak_probability = 0.85 if leak_detected else 0.15
            risk_category = 'High' if leak_detected else 'Low'
            print(f"[PREDICTION] Using fallback (timeout): Probability={leak_probability:.4f}, Risk={risk_category}")
        except Exception as e:
            print(f"[ML MODEL] Exception: {e}")
            # Fallback: use simple threshold-based classification
            leak_detected = data['pressure'] < 2.0
            leak_probability = 0.85 if leak_detected else 0.15
            risk_category = 'High' if leak_detected else 'Low'
            print(f"[PREDICTION] Using fallback: Probability={leak_probability:.4f}, Leak={leak_detected}, Risk={risk_category}")
        
        # 3. Insert prediction into HANA (store actual probability value)
        pred_id = insert_prediction(
            segment_id=data['segment_id'],
            leak_probability=leak_probability,  # Store actual probability 0.0-1.0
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
            'leak_probability': leak_probability,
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
    """
    Get list of work orders with optional filtering and sorting
    
    Query params:
        assigned_to: Filter by technician email
        status: Filter by work order status
        sort_by: Sort order - 'leak_probability' (default) or 'created_ts'
    """
    try:
        assigned_to = request.args.get('assigned_to')
        status = request.args.get('status')
        sort_by = request.args.get('sort_by', 'leak_probability')  # Default to leak_probability
        
        workorders = get_workorders(assigned_to=assigned_to, status=status, sort_by=sort_by)
        
        return jsonify({
            'success': True,
            'count': len(workorders),
            'workorders': workorders,
            'sort_by': sort_by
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


@app.route('/workorders/<workorder_id>/fix_description', methods=['POST'])
def update_fix_description(workorder_id):
    """Update work order fix description"""
    try:
        data = request.get_json()
        description = data.get('description')
        
        if description is None:
            return jsonify({'error': 'Description is required'}), 400
            
        update_workorder_fix_description(workorder_id, description)
        
        return jsonify({
            'success': True,
            'workorder_id': workorder_id,
            'message': 'Fix description updated'
        }), 200
    except Exception as e:
        print(f"[ERROR] Failed to update fix description: {e}")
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
        
        if not image_file.filename:
            return jsonify({'error': 'No image file selected'}), 400
        
        # Read file content
        image_data = image_file.read()
        image_file.seek(0)  # Reset for AI verification
        
        # Generate ID and URL
        image_id = f"IMG-{uuid.uuid4().hex[:12].upper()}"
        base_url = request.host_url.rstrip('/')
        image_url = f"{base_url}/images/{image_id}"
        
        print(f"\n[IMAGE] Uploaded for workorder {workorder_id}: {image_file.filename}")
        print(f"[IMAGE] Generated URL: {image_url}")
        
        # Run AI verification using the deployed model
        try:
            # Verify image using the external AI model
            qa_result = verify_pipe_image(image_file.filename, image_file)
            ai_leak_detected = qa_result['leak_detected']
            ai_confidence = qa_result['confidence']
            ai_raw_probability = qa_result.get('raw_probability', 0.0)
            
            print(f"[IMAGE QA] Filename: {image_file.filename}")
            print(f"[IMAGE QA] Result: {qa_result['result']}")
            print(f"[IMAGE QA] Leak detected: {ai_leak_detected}, Confidence: {ai_confidence:.2f}")
            print(f"[IMAGE QA] Raw Probability: {ai_raw_probability:.4f}")
            print(f"[IMAGE QA] Message: {qa_result['message']}")
            
        except Exception as e:
            print(f"[IMAGE QA] Verification error: {e}")
            # Fallback to default values in case of API failure
            # We default to 'False' (no leak) but with low confidence to trigger manual review
            ai_leak_detected = False
            ai_confidence = 0.0 
            ai_raw_probability = 0.0
            qa_result = {'message': f'AI verification failed: {str(e)}', 'result': 'ERROR'}
        
        # Insert image record
        image_id = insert_image(
            workorder_id=workorder_id,
            uploaded_by=uploaded_by,
            image_url=image_url,
            ai_leak_detected=ai_leak_detected,
            ai_confidence=ai_confidence,
            image_data=image_data,
            image_id=image_id
        )
        
        # Link image to workorder
        link_image_to_workorder(workorder_id, image_id)
        
        # Update fix description if provided (auto-save on upload)
        fix_description = request.form.get('fix_description')
        if fix_description:
            update_workorder_fix_description(workorder_id, fix_description)
            print(f"[WORKORDER] {workorder_id} fix description updated during upload")
        
        # Auto-close if QA passed (no leak detected with high confidence)
        if not ai_leak_detected and ai_confidence >= 0.85:
            update_workorder_status(
                workorder_id, 
                'COMPLETED',
                notes=f'Auto-closed: QA verified - {qa_result.get("message", "No leak detected")} (Probability: {ai_raw_probability:.1%})'
            )
            status = 'COMPLETED'
            print(f"[WORKORDER] {workorder_id} auto-closed (QA passed)")
        else:
            update_workorder_status(
                workorder_id,
                'NEEDS_REVIEW',
                notes=f'Manual review required - {qa_result.get("message", "Leak still detected")} (Probability: {ai_raw_probability:.1%})'
            )
            status = 'NEEDS_REVIEW'
            print(f"[WORKORDER] {workorder_id} requires manual review")
        
        return jsonify({
            'success': True,
            'image_id': image_id,
            'workorder_id': workorder_id,
            'filename': image_file.filename,
            'ai_leak_detected': ai_leak_detected,
            'ai_confidence': ai_confidence,
            'ai_raw_probability': ai_raw_probability,
            'qa_result': qa_result.get('result'),
            'qa_message': qa_result.get('message'),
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


@app.route('/technician/stats', methods=['GET'])
def get_technician_statistics():
    """
    Get detailed statistics for a specific technician
    
    Query params:
        assigned_to: Technician email (required)
    """
    try:
        assigned_to = request.args.get('assigned_to')
        
        if not assigned_to:
            return jsonify({'error': 'assigned_to parameter is required'}), 400
        
        stats = get_technician_stats(assigned_to)
        
        return jsonify({
            'success': True,
            'stats': stats,
            'technician': assigned_to
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch technician stats: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/telemetry', methods=['GET'])
def get_telemetry():
    """Get telemetry data with optional filters"""
    try:
        segment_id = request.args.get('segment_id')
        sensor_id = request.args.get('sensor_id')
        limit = int(request.args.get('limit', 50))
        
        from hana_utils import get_hana_connection
        conn = get_hana_connection()
        
        query = "SELECT * FROM TELEMETRY WHERE 1=1"
        params = []
        
        if segment_id:
            query += " AND SEGMENT_ID = ?"
            params.append(segment_id)
        
        if sensor_id:
            query += " AND SENSOR_ID = ?"
            params.append(sensor_id)
        
        query += f" ORDER BY TS DESC LIMIT {limit}"
        
        telemetry_data = conn.execute_query(query, tuple(params) if params else None)
        
        return jsonify({
            'success': True,
            'count': len(telemetry_data),
            'telemetry': telemetry_data
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch telemetry: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/segments', methods=['GET'])
def get_segments():
    """Get list of unique segments"""
    try:
        from hana_utils import get_hana_connection
        conn = get_hana_connection()
        
        segments = conn.execute_query(
            "SELECT DISTINCT SEGMENT_ID FROM TELEMETRY ORDER BY SEGMENT_ID"
        )
        
        return jsonify({
            'success': True,
            'segments': [s['SEGMENT_ID'] for s in segments]
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch segments: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/sensors', methods=['GET'])
def get_sensors():
    """Get list of unique sensors"""
    try:
        segment_id = request.args.get('segment_id')
        
        from hana_utils import get_hana_connection
        conn = get_hana_connection()
        
        query = "SELECT DISTINCT SENSOR_ID FROM TELEMETRY"
        params = []
        
        if segment_id:
            query += " WHERE SEGMENT_ID = ?"
            params.append(segment_id)
        
        query += " ORDER BY SENSOR_ID"
        
        sensors = conn.execute_query(query, tuple(params) if params else None)
        
        return jsonify({
            'success': True,
            'sensors': [s['SENSOR_ID'] for s in sensors]
        }), 200
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch sensors: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/chat', methods=['POST'])
def chat():
    """
    AI Assistant chat endpoint
    
    Request body:
    {
        "message": "What are my high priority work orders?",
        "context": {
            "technician_email": "jianwen0414@gmail.com",
            "current_workorder": "W-ABC123"
        }
    }
    """
    try:
        data = request.get_json()
        
        if not data or 'message' not in data:
            return jsonify({'error': 'Message is required'}), 400
        
        message = data['message']
        user_context = data.get('context', {})
        
        # Create AI assistant instance
        assistant = create_assistant()
        
        # Get response using new chat method
        response_text = assistant.chat(message, user_context)
        
        return jsonify({
            'success': True,
            'response': response_text,
            'timestamp': datetime.now().isoformat()
        }), 200
        
    except ValueError as e:
        return jsonify({
            'error': str(e),
            'message': 'Please configure GOOGLE_API_KEY in .env file'
        }), 500
    except Exception as e:
        print(f"[ERROR] Chat failed: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500


@app.route('/ai/summarize_request', methods=['POST'])
def summarize_request():
    """Summarize external assistance request using AI"""
    try:
        data = request.get_json()
        department = data.get('department')
        description = data.get('description')
        
        if not department or not description:
            return jsonify({'error': 'Department and description are required'}), 400
            
        assistant = create_assistant()
        summary = assistant.summarize_request(department, description)
        
        return jsonify({
            'success': True,
            'summary': summary
        }), 200
    except Exception as e:
        print(f"[ERROR] Summarization failed: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/workorders/<workorder_id>/external_request', methods=['POST'])
def create_external_request(workorder_id):
    """Create a new external assistance request"""
    try:
        data = request.get_json()
        department = data.get('department')
        description = data.get('description')
        
        if not department or not description:
            return jsonify({'error': 'Department and description are required'}), 400
            
        request_id = insert_external_request(workorder_id, department, description)
        
        # Update work order notes to indicate waiting for authority
        update_workorder_status(
            workorder_id, 
            'IN_PROGRESS', 
            notes=f"Awaiting response from {department}. Request ID: {request_id}"
        )
        
        return jsonify({
            'success': True,
            'request_id': request_id,
            'status': 'PENDING'
        }), 200
    except Exception as e:
        print(f"[ERROR] Failed to create external request: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/workorders/<workorder_id>/external_requests', methods=['GET'])
def list_external_requests(workorder_id):
    """Get external requests for a work order"""
    try:
        requests = get_external_requests(workorder_id)
        return jsonify({
            'success': True,
            'requests': requests
        }), 200
    except Exception as e:
        print(f"[ERROR] Failed to list external requests: {e}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    port = int(os.getenv('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=True)
