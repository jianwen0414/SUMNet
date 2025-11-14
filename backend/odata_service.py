"""
OData Service for SAP Analytics Cloud Integration
Exposes HANA data as OData endpoints for SAC consumption
"""

from flask import Blueprint, jsonify, request, Response
from hana_utils import get_hana_connection
from datetime import datetime

odata_bp = Blueprint('odata', __name__, url_prefix='/odata')


@odata_bp.route('/$metadata', methods=['GET'])
def metadata():
    """OData v4 metadata document for SAP Analytics Cloud"""
    
    # Get the base URL dynamically
    base_url = request.url_root.rstrip('/') + '/odata'
    
    metadata_xml = f'''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<edmx:Edmx xmlns:edmx="http://docs.oasis-open.org/odata/ns/edmx" Version="4.0">
  <edmx:Reference Uri="https://oasis-tcs.github.io/odata-vocabularies/vocabularies/Org.OData.Core.V1.xml">
    <edmx:Include Namespace="Org.OData.Core.V1" Alias="Core"/>
  </edmx:Reference>
  <edmx:DataServices>
    <Schema xmlns="http://docs.oasis-open.org/odata/ns/edm" Namespace="SUMNet">
      
      <EntityType Name="Telemetry">
        <Key>
          <PropertyRef Name="TELEMETRY_ID"/>
        </Key>
        <Property Name="TELEMETRY_ID" Type="Edm.String" Nullable="false" MaxLength="64"/>
        <Property Name="SENSOR_ID" Type="Edm.String" MaxLength="64"/>
        <Property Name="SEGMENT_ID" Type="Edm.String" MaxLength="64"/>
        <Property Name="TS" Type="Edm.DateTimeOffset" Precision="7"/>
        <Property Name="FLOW_RATE" Type="Edm.Double"/>
        <Property Name="PRESSURE" Type="Edm.Double"/>
        <Property Name="TEMPERATURE" Type="Edm.Double"/>
      </EntityType>
      
      <EntityType Name="Prediction">
        <Key>
          <PropertyRef Name="PRED_ID"/>
        </Key>
        <Property Name="PRED_ID" Type="Edm.String" Nullable="false" MaxLength="64"/>
        <Property Name="SEGMENT_ID" Type="Edm.String" MaxLength="64"/>
        <Property Name="TS" Type="Edm.DateTimeOffset" Precision="7"/>
        <Property Name="LEAK_PROBABILITY" Type="Edm.Int32"/>
        <Property Name="RISK_CATEGORY" Type="Edm.String" MaxLength="16"/>
        <Property Name="MODEL_VERSION" Type="Edm.String" MaxLength="32"/>
      </EntityType>
      
      <EntityType Name="WorkOrder">
        <Key>
          <PropertyRef Name="WORKORDER_ID"/>
        </Key>
        <Property Name="WORKORDER_ID" Type="Edm.String" Nullable="false" MaxLength="64"/>
        <Property Name="SEGMENT_ID" Type="Edm.String" MaxLength="64"/>
        <Property Name="ALERT_ID" Type="Edm.String" MaxLength="64"/>
        <Property Name="CREATED_TS" Type="Edm.DateTimeOffset" Precision="7"/>
        <Property Name="START_TS" Type="Edm.DateTimeOffset" Precision="7"/>
        <Property Name="CLOSED_TS" Type="Edm.DateTimeOffset" Precision="7"/>
        <Property Name="STATUS" Type="Edm.String" MaxLength="32"/>
        <Property Name="ASSIGNED_TO" Type="Edm.String" MaxLength="64"/>
        <Property Name="NOTES" Type="Edm.String" MaxLength="1024"/>
        <Property Name="WORKORDER_COUNT" Type="Edm.Int32"/>
        <Property Name="DURATION_HOURS" Type="Edm.Double"/>
      </EntityType>
      
      <EntityContainer Name="DefaultContainer">
        <EntitySet Name="Telemetry" EntityType="SUMNet.Telemetry">
          <Annotation Term="Core.Description" String="Water distribution telemetry data"/>
        </EntitySet>
        <EntitySet Name="Predictions" EntityType="SUMNet.Prediction">
          <Annotation Term="Core.Description" String="Leak detection predictions"/>
        </EntitySet>
        <EntitySet Name="WorkOrders" EntityType="SUMNet.WorkOrder">
          <Annotation Term="Core.Description" String="Maintenance work orders"/>
        </EntitySet>
      </EntityContainer>
      
    </Schema>
  </edmx:DataServices>
</edmx:Edmx>'''
    
    response = Response(metadata_xml, mimetype='application/xml; charset=utf-8')
    response.headers['OData-Version'] = '4.0'
    return response


@odata_bp.route('/Telemetry', methods=['GET'])
def get_telemetry():
    """Get telemetry data - SAC compatible"""
    try:
        conn = get_hana_connection()
        
        top = request.args.get('$top', 1000, type=int)
        skip = request.args.get('$skip', 0, type=int)
        
        query = f"""
        SELECT TELEMETRY_ID, SENSOR_ID, SEGMENT_ID, TS, 
               FLOW_RATE, PRESSURE, TEMPERATURE
        FROM TELEMETRY
        ORDER BY TS DESC
        LIMIT {top} OFFSET {skip}
        """
        
        results = conn.execute_query(query)
        
        odata_response = {
            "@odata.context": f"{request.url_root}odata/$metadata#Telemetry",
            "@odata.count": len(results),
            "value": [
                {
                    "TELEMETRY_ID": str(row['TELEMETRY_ID']),
                    "SENSOR_ID": str(row['SENSOR_ID']),
                    "SEGMENT_ID": str(row['SEGMENT_ID']),
                    "TS": row['TS'].strftime('%Y-%m-%dT%H:%M:%S.%fZ') if row['TS'] else None,
                    "FLOW_RATE": float(row['FLOW_RATE']) if row['FLOW_RATE'] is not None else 0.0,
                    "PRESSURE": float(row['PRESSURE']) if row['PRESSURE'] is not None else 0.0,
                    "TEMPERATURE": float(row['TEMPERATURE']) if row['TEMPERATURE'] is not None else 0.0
                }
                for row in results
            ]
        }
        
        response = jsonify(odata_response)
        response.headers['OData-Version'] = '4.0'
        return response, 200
        
    except Exception as e:
        print(f"[ODATA ERROR] Telemetry: {e}")
        return jsonify({"error": str(e)}), 500


@odata_bp.route('/Predictions', methods=['GET'])
def get_predictions():
    """Get predictions data - SAC compatible format"""
    try:
        conn = get_hana_connection()
        
        top = request.args.get('$top', 1000, type=int)  # Increased default
        skip = request.args.get('$skip', 0, type=int)
        
        query = f"""
        SELECT PRED_ID, SEGMENT_ID, TS, LEAK_PROBABILITY, 
               RISK_CATEGORY, MODEL_VERSION
        FROM PREDICTIONS
        ORDER BY TS DESC
        LIMIT {top} OFFSET {skip}
        """
        
        results = conn.execute_query(query)
        
        # Format timestamps in ISO 8601 format that SAC expects
        odata_response = {
            "@odata.context": f"{request.url_root}odata/$metadata#Predictions",
            "@odata.count": len(results),
            "value": [
                {
                    "PRED_ID": str(row['PRED_ID']),
                    "SEGMENT_ID": str(row['SEGMENT_ID']),
                    "TS": row['TS'].strftime('%Y-%m-%dT%H:%M:%S.%fZ') if row['TS'] else None,
                    "LEAK_PROBABILITY": int(row['LEAK_PROBABILITY']) if row['LEAK_PROBABILITY'] is not None else 0,
                    "RISK_CATEGORY": str(row['RISK_CATEGORY']),
                    "MODEL_VERSION": str(row['MODEL_VERSION'])
                }
                for row in results
            ]
        }
        
        response = jsonify(odata_response)
        response.headers['OData-Version'] = '4.0'
        return response, 200
        
    except Exception as e:
        print(f"[ODATA ERROR] Predictions: {e}")
        return jsonify({"error": str(e)}), 500


@odata_bp.route('/WorkOrders', methods=['GET'])
def get_workorders_odata():
    """Get work orders data - SAC compatible"""
    try:
        conn = get_hana_connection()
        
        top = request.args.get('$top', 1000, type=int)
        skip = request.args.get('$skip', 0, type=int)
        
        query = f"""
        SELECT WORKORDER_ID, SEGMENT_ID, ALERT_ID, CREATED_TS, 
               START_TS, CLOSED_TS, STATUS, ASSIGNED_TO, NOTES,
               1 as WORKORDER_COUNT,
               CASE 
                 WHEN CLOSED_TS IS NOT NULL AND START_TS IS NOT NULL 
                 THEN CAST(SECONDS_BETWEEN(START_TS, CLOSED_TS) AS DOUBLE) / 3600.0
                 ELSE NULL 
               END as DURATION_HOURS
        FROM WORK_ORDERS
        ORDER BY CREATED_TS DESC
        LIMIT {top} OFFSET {skip}
        """
        
        results = conn.execute_query(query)
        
        odata_response = {
            "@odata.context": f"{request.url_root}odata/$metadata#WorkOrders",
            "@odata.count": len(results),
            "value": [
                {
                    "WORKORDER_ID": str(row['WORKORDER_ID']),
                    "SEGMENT_ID": str(row['SEGMENT_ID']),
                    "ALERT_ID": str(row['ALERT_ID']) if row['ALERT_ID'] else None,
                    "CREATED_TS": row['CREATED_TS'].strftime('%Y-%m-%dT%H:%M:%S.%fZ') if row['CREATED_TS'] else None,
                    "START_TS": row['START_TS'].strftime('%Y-%m-%dT%H:%M:%S.%fZ') if row['START_TS'] else None,
                    "CLOSED_TS": row['CLOSED_TS'].strftime('%Y-%m-%dT%H:%M:%S.%fZ') if row['CLOSED_TS'] else None,
                    "STATUS": str(row['STATUS']),
                    "ASSIGNED_TO": str(row['ASSIGNED_TO']),
                    "NOTES": str(row['NOTES']) if row['NOTES'] else None,
                    "WORKORDER_COUNT": 1,
                    "DURATION_HOURS": float(row['DURATION_HOURS']) if row['DURATION_HOURS'] else None
                }
                for row in results
            ]
        }
        
        response = jsonify(odata_response)
        response.headers['OData-Version'] = '4.0'
        return response, 200
        
    except Exception as e:
        print(f"[ODATA ERROR] WorkOrders: {e}")
        return jsonify({"error": str(e)}), 500
