#!/usr/bin/env python3
"""
CodeQL Scanner Backend API
Flask application for handling CodeQL scanning operations
"""

import os
import json
import uuid
import logging
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from codeql_scanner import CodeQLScanner
from utils import validate_github_url, get_repo_info, setup_logging

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

# Configuration
app.config['UPLOAD_FOLDER'] = '/tmp/codeql-scans'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Initialize CodeQL scanner
scanner = CodeQLScanner()

# In-memory storage for demo (use Redis/DB in production)
scan_results = {}
recent_scans = []

@app.route('/')
def index():
    return jsonify({
        'service': 'BlackFlag CodeQL Scanner',
        'version': '1.0.0',
        'status': 'operational'
    })

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    try:
        # Check if CodeQL CLI is available
        codeql_available = scanner.check_codeql_availability()
        
        return jsonify({
            'status': 'healthy' if codeql_available else 'degraded',
            'codeql_available': codeql_available,
            'timestamp': datetime.utcnow().isoformat()
        })
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 500

@app.route('/api/detect-language', methods=['POST'])
def detect_language():
    """Detect primary language of a GitHub repository"""
    try:
        data = request.get_json()
        repo_url = data.get('repo_url')
        
        if not validate_github_url(repo_url):
            return jsonify({'error': 'Invalid GitHub URL'}), 400
        
        repo_info = get_repo_info(repo_url)
        language = scanner.detect_primary_language(repo_url)
        
        return jsonify({
            'language': language,
            'repo_info': repo_info
        })
        
    except Exception as e:
        logger.error(f"Language detection failed: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan', methods=['POST'])
def start_scan():
    """Start a new CodeQL scan"""
    try:
        data = request.get_json()
        
        # Validate input
        repo_url = data.get('repo_url')
        language = data.get('language', 'auto')
        scan_type = data.get('scan_type', 'security')
        
        if not validate_github_url(repo_url):
            return jsonify({'error': 'Invalid GitHub URL'}), 400
        
        # Generate scan ID
        scan_id = str(uuid.uuid4())
        
        # Initialize scan record
        scan_record = {
            'scan_id': scan_id,
            'repo_url': repo_url,
            'language': language,
            'scan_type': scan_type,
            'status': 'initiated',
            'created_at': datetime.utcnow().isoformat(),
            'progress': 0,
            'logs': []
        }
        
        scan_results[scan_id] = scan_record
        
        # Start asynchronous scan
        scanner.start_scan_async(scan_id, repo_url, language, scan_type, 
                                update_callback=lambda sid, status: update_scan_status(sid, status))
        
        logger.info(f"Started CodeQL scan {scan_id} for {repo_url}")
        
        return jsonify({
            'scan_id': scan_id,
            'status': 'initiated',
            'message': 'CodeQL scan started successfully'
        })
        
    except Exception as e:
        logger.error(f"Scan initiation failed: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan/<scan_id>/status')
def get_scan_status(scan_id):
    """Get current status of a scan"""
    try:
        if scan_id not in scan_results:
            return jsonify({'error': 'Scan not found'}), 404
        
        scan_data = scan_results[scan_id]
        
        return jsonify({
            'scan_id': scan_id,
            'status': scan_data.get('status', 'unknown'),
            'progress': scan_data.get('progress', 0),
            'logs': scan_data.get('logs', [])[-10:],  # Last 10 log entries
            'updated_at': scan_data.get('updated_at', scan_data.get('created_at'))
        })
        
    except Exception as e:
        logger.error(f"Status check failed for {scan_id}: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan/<scan_id>/results')
def get_scan_results(scan_id):
    """Get results of a completed scan"""
    try:
        if scan_id not in scan_results:
            return jsonify({'error': 'Scan not found'}), 404
        
        scan_data = scan_results[scan_id]
        
        if scan_data.get('status') != 'completed':
            return jsonify({'error': 'Scan not completed yet'}), 400
        
        results = scan_data.get('results', {})
        
        return jsonify({
            'scan_id': scan_id,
            'repo_url': scan_data.get('repo_url'),
            'language': scan_data.get('language'),
            'scan_type': scan_data.get('scan_type'),
            'completed_at': scan_data.get('completed_at'),
            'summary': results.get('summary', {}),
            'findings': results.get('findings', []),
            'metadata': results.get('metadata', {})
        })
        
    except Exception as e:
        logger.error(f"Results retrieval failed for {scan_id}: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan/<scan_id>/report')
def download_report(scan_id):
    """Download detailed scan report"""
    try:
        if scan_id not in scan_results:
            return jsonify({'error': 'Scan not found'}), 404
        
        scan_data = scan_results[scan_id]
        
        if scan_data.get('status') != 'completed':
            return jsonify({'error': 'Scan not completed yet'}), 400
        
        # Generate report file
        report_path = scanner.generate_report(scan_id, scan_data)
        
        return send_file(
            report_path,
            as_attachment=True,
            download_name=f'codeql-scan-{scan_id}.json',
            mimetype='application/json'
        )
        
    except Exception as e:
        logger.error(f"Report download failed for {scan_id}: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scans/recent')
def get_recent_scans():
    """Get list of recent scans"""
    try:
        # Sort by creation date, most recent first
        sorted_scans = sorted(
            scan_results.values(),
            key=lambda x: x.get('created_at', ''),
            reverse=True
        )
        
        # Return only completed scans with summary info
        recent = []
        for scan in sorted_scans[:10]:  # Last 10 scans
            if scan.get('status') == 'completed':
                results = scan.get('results', {})
                summary = results.get('summary', {})
                
                recent.append({
                    'scan_id': scan['scan_id'],
                    'repo_url': scan['repo_url'],
                    'language': scan['language'],
                    'created_at': scan['created_at'],
                    'findings_count': summary.get('total', 0),
                    'summary': summary
                })
        
        return jsonify(recent)
        
    except Exception as e:
        logger.error(f"Recent scans retrieval failed: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/scan/<scan_id>', methods=['DELETE'])
def delete_scan(scan_id):
    """Delete a scan and its results"""
    try:
        if scan_id not in scan_results:
            return jsonify({'error': 'Scan not found'}), 404
        
        # Clean up scan files
        scanner.cleanup_scan(scan_id)
        
        # Remove from memory
        del scan_results[scan_id]
        
        logger.info(f"Deleted scan {scan_id}")
        
        return jsonify({'message': 'Scan deleted successfully'})
        
    except Exception as e:
        logger.error(f"Scan deletion failed for {scan_id}: {e}")
        return jsonify({'error': str(e)}), 500

def update_scan_status(scan_id, status_update):
    """Callback function to update scan status"""
    try:
        if scan_id in scan_results:
            scan_results[scan_id].update(status_update)
            scan_results[scan_id]['updated_at'] = datetime.utcnow().isoformat()
            
            # Add to recent scans if completed
            if status_update.get('status') == 'completed':
                recent_scans.append(scan_results[scan_id])
                
    except Exception as e:
        logger.error(f"Status update failed for {scan_id}: {e}")

if __name__ == '__main__':
    # Ensure required directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Start Flask development server
    app.run(host='0.0.0.0', port=5001, debug=True)