"""
Hybrid RAG Web Interface with Flask
Stage C: Interactive hybrid semantic + structured querying

A simple, dependency-free web interface that combines all three stages:
- Stage A: Semantic search with embeddings (MVP)
- Stage B: Event-driven architecture (observable)
- Stage C: Hybrid intelligence (this interface!)

Run with: python src/app_flask_hybrid.py
Then open: http://localhost:5000 in your browser
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import json
from datetime import datetime
from typing import Dict, Any, List
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import threading

from src.app_v3_hybrid import HybridRAGApp
from src.analyzer.query_analyzer import QueryType


class HybridRAGHandler(BaseHTTPRequestHandler):
    """HTTP request handler for the hybrid RAG web interface"""
    
    # Class variable for app instance
    app = None
    query_history: List[Dict] = []
    
    def log_message(self, format, *args):
        """Override to control logging"""
        print(f"[{self.client_address[0]}] {format % args}")
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/':
            self.serve_html()
        elif parsed_path.path == '/api/stats':
            self.serve_stats()
        elif parsed_path.path == '/api/examples':
            self.serve_examples()
        elif parsed_path.path.startswith('/api/query'):
            self.handle_query(parsed_path)
        else:
            self.send_error(404, "Not Found")
    
    def do_POST(self):
        """Handle POST requests"""
        parsed_path = urlparse(self.path)
        
        if parsed_path.path == '/api/query':
            self.handle_post_query()
        else:
            self.send_error(404, "Not Found")
    
    def serve_html(self):
        """Serve the main HTML interface"""
        html = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Hybrid RAG System - Web Interface</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 10px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.2);
            overflow: hidden;
        }
        
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
        }
        
        .header p {
            font-size: 1.1em;
            opacity: 0.9;
        }
        
        .main-content {
            display: grid;
            grid-template-columns: 1fr 350px;
            gap: 20px;
            padding: 30px;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
        }
        
        .query-section {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }
        
        .input-group {
            display: flex;
            gap: 10px;
        }
        
        #queryInput {
            flex: 1;
            padding: 12px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 5px;
            font-size: 1em;
            transition: border-color 0.3s;
        }
        
        #queryInput:focus {
            outline: none;
            border-color: #667eea;
        }
        
        button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 25px;
            border-radius: 5px;
            font-size: 1em;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        button:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }
        
        button:active {
            transform: translateY(0);
        }
        
        .result-section {
            display: flex;
            flex-direction: column;
            gap: 15px;
        }
        
        .result {
            background: #f5f5f5;
            padding: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }
        
        .result-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 1px solid #ddd;
        }
        
        .result-title {
            font-weight: bold;
            font-size: 1.1em;
        }
        
        .result-meta {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 10px;
            font-size: 0.9em;
            color: #666;
        }
        
        .meta-item {
            display: flex;
            justify-content: space-between;
        }
        
        .meta-label {
            font-weight: 500;
        }
        
        .meta-value {
            color: #333;
        }
        
        .result-content {
            margin-top: 15px;
            white-space: pre-wrap;
            word-wrap: break-word;
            font-family: 'Courier New', monospace;
            font-size: 0.95em;
        }
        
        .sidebar {
            display: flex;
            flex-direction: column;
            gap: 20px;
        }
        
        .sidebar-section {
            background: #f9f9f9;
            padding: 20px;
            border-radius: 8px;
            border: 1px solid #e0e0e0;
        }
        
        .sidebar-section h3 {
            margin-bottom: 15px;
            color: #667eea;
            font-size: 1.1em;
        }
        
        .stats-item {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
            padding-bottom: 8px;
            border-bottom: 1px solid #e0e0e0;
        }
        
        .stats-item:last-child {
            border-bottom: none;
        }
        
        .stats-label {
            font-weight: 500;
            color: #666;
        }
        
        .stats-value {
            color: #333;
            font-weight: bold;
        }
        
        .examples {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }
        
        .example-btn {
            text-align: left;
            background: white;
            border: 2px solid #e0e0e0;
            color: #333;
            padding: 10px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 0.9em;
            transition: all 0.2s;
        }
        
        .example-btn:hover {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        
        .loading {
            display: none;
            text-align: center;
            color: #667eea;
            font-weight: bold;
        }
        
        .loading.show {
            display: block;
        }
        
        .error {
            background: #fee;
            border-left-color: #c33;
            color: #c33;
        }
        
        .success {
            background: #efe;
            border-left-color: #3c3;
            color: #3c3;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>Hybrid RAG System</h1>
            <p>Interactive semantic + structured querying interface</p>
        </div>
        
        <div class="main-content">
            <div class="query-section">
                <div class="input-group">
                    <input type="text" id="queryInput" placeholder="Ask a question..." autocomplete="off">
                    <button onclick="submitQuery()">Search</button>
                </div>
                
                <div class="loading" id="loading">
                    <p>Processing query...</p>
                </div>
                
                <div class="result-section" id="resultsContainer">
                    <div class="result" style="background: #f0f0f0; text-align: center; color: #999;">
                        <p>Enter a query above to get started</p>
                    </div>
                </div>
            </div>
            
            <div class="sidebar">
                <div class="sidebar-section">
                    <h3>System Stats</h3>
                    <div class="stats-item">
                        <span class="stats-label">Total Queries:</span>
                        <span class="stats-value" id="totalQueries">0</span>
                    </div>
                    <div class="stats-item">
                        <span class="stats-label">Semantic Queries:</span>
                        <span class="stats-value" id="semanticCount">0</span>
                    </div>
                    <div class="stats-item">
                        <span class="stats-label">Structured Queries:</span>
                        <span class="stats-value" id="structuredCount">0</span>
                    </div>
                    <div class="stats-item">
                        <span class="stats-label">Hybrid Queries:</span>
                        <span class="stats-value" id="hybridCount">0</span>
                    </div>
                    <div class="stats-item">
                        <span class="stats-label">Avg Response Time:</span>
                        <span class="stats-value" id="avgTime">0ms</span>
                    </div>
                </div>
                
                <div class="sidebar-section">
                    <h3>Example Queries</h3>
                    <div class="examples" id="examples"></div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        let responseTimings = [];
        
        function submitQuery() {
            const query = document.getElementById('queryInput').value.trim();
            if (!query) return;
            
            document.getElementById('loading').classList.add('show');
            
            fetch('/api/query', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({query: query})
            })
            .then(r => r.json())
            .then(data => {
                displayResult(data);
                document.getElementById('queryInput').value = '';
                updateStats();
                responseTimings.push(data.execution_time_ms);
                if (responseTimings.length > 100) responseTimings.shift();
            })
            .catch(e => {
                console.error('Error:', e);
                displayError('Failed to process query');
            })
            .finally(() => {
                document.getElementById('loading').classList.remove('show');
            });
        }
        
        function displayResult(result) {
            const container = document.getElementById('resultsContainer');
            const isError = result.error ? true : false;
            
            const resultDiv = document.createElement('div');
            resultDiv.className = 'result ' + (isError ? 'error' : '');
            
            let html = '<div class="result-header">';
            html += '<span class="result-title">' + (isError ? 'Error' : 'Result') + '</span>';
            html += '<span style="font-size: 0.9em; color: #999;">' + new Date().toLocaleTimeString() + '</span>';
            html += '</div>';
            
            if (!isError) {
                html += '<div class="result-meta">';
                html += '<div class="meta-item"><span class="meta-label">Type:</span><span class="meta-value">' + result.analysis.type + '</span></div>';
                html += '<div class="meta-item"><span class="meta-label">Confidence:</span><span class="meta-value">' + (result.analysis.confidence * 100).toFixed(1) + '%</span></div>';
                html += '<div class="meta-item"><span class="meta-label">Time:</span><span class="meta-value">' + result.execution_time_ms.toFixed(1) + 'ms</span></div>';
                html += '<div class="meta-item"><span class="meta-label">Data Types:</span><span class="meta-value">' + result.analysis.detected_data_types.join(', ') + '</span></div>';
                html += '</div>';
                html += '<div class="result-content">';
                if (result.structured_results && result.structured_results.length > 0) {
                    html += 'Found: ' + result.structured_results.length + ' items\\n\\n';
                    html += JSON.stringify(result.structured_results, null, 2);
                } else if (result.semantic_results) {
                    html += result.semantic_results;
                } else {
                    html += 'No results found.';
                }
                html += '</div>';
            } else {
                html += '<div class="result-content">Error: ' + result.error + '</div>';
            }
            
            resultDiv.innerHTML = html;
            container.innerHTML = '';
            container.appendChild(resultDiv);
        }
        
        function displayError(msg) {
            const container = document.getElementById('resultsContainer');
            const div = document.createElement('div');
            div.className = 'result error';
            div.innerHTML = '<div class="result-content">ERROR: ' + msg + '</div>';
            container.innerHTML = '';
            container.appendChild(div);
        }
        
        function updateStats() {
            fetch('/api/stats')
            .then(r => r.json())
            .then(stats => {
                document.getElementById('totalQueries').textContent = stats.total_queries;
                document.getElementById('semanticCount').textContent = stats.query_types.semantic;
                document.getElementById('structuredCount').textContent = stats.query_types.structured;
                document.getElementById('hybridCount').textContent = stats.query_types.hybrid;
                const avgTime = responseTimings.length > 0 
                    ? (responseTimings.reduce((a,b) => a+b) / responseTimings.length).toFixed(1)
                    : '0';
                document.getElementById('avgTime').textContent = avgTime + 'ms';
            });
        }
        
        function loadExamples() {
            fetch('/api/examples')
            .then(r => r.json())
            .then(data => {
                const container = document.getElementById('examples');
                container.innerHTML = '';
                data.examples.forEach(ex => {
                    const btn = document.createElement('button');
                    btn.className = 'example-btn';
                    btn.textContent = ex;
                    btn.onclick = () => {
                        document.getElementById('queryInput').value = ex;
                        submitQuery();
                    };
                    container.appendChild(btn);
                });
            });
        }
        
        // Initialize on page load
        document.addEventListener('DOMContentLoaded', () => {
            loadExamples();
            updateStats();
            document.getElementById('queryInput').focus();
            
            // Allow Enter key to submit
            document.getElementById('queryInput').addEventListener('keypress', (e) => {
                if (e.key === 'Enter') submitQuery();
            });
        });
        
        // Auto-update stats every 5 seconds
        setInterval(updateStats, 5000);
    </script>
</body>
</html>"""
        
        self.send_response(200)
        self.send_header('Content-type', 'text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(html.encode('utf-8'))
    
    def serve_stats(self):
        """Serve system statistics"""
        stats = {
            'total_queries': len(self.query_history),
            'query_types': {
                'semantic': sum(1 for q in self.query_history if q.get('type') == 'SEMANTIC'),
                'structured': sum(1 for q in self.query_history if q.get('type') == 'STRUCTURED'),
                'hybrid': sum(1 for q in self.query_history if q.get('type') == 'HYBRID'),
            }
        }
        self.send_json(stats)
    
    def serve_examples(self):
        """Serve example queries"""
        examples = {
            'examples': [
                '[Semantic] How do I install?',
                '[Semantic] What is event-driven architecture?',
                '[Structured] List all decisions',
                '[Structured] Show me rules about testing',
                '[Structured] What warnings exist?',
                '[Hybrid] How should I implement semantic search?'
            ]
        }
        self.send_json(examples)
    
    def handle_query(self, parsed_path):
        """Handle GET query parameter"""
        try:
            query_params = parse_qs(parsed_path.query)
            query = query_params.get('q', [''])[0]
            
            if not query:
                self.send_error(400, "Missing 'q' parameter")
                return
            
            result = self.process_query(query)
            self.send_json(result)
        except Exception as e:
            self.send_json({'error': str(e)}, status=500)
    
    def handle_post_query(self):
        """Handle POST query"""
        try:
            content_length = int(self.headers['Content-Length'])
            body = self.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))
            query = data.get('query', '')
            
            if not query:
                self.send_json({'error': 'Missing query'}, status=400)
                return
            
            result = self.process_query(query)
            self.send_json(result)
        except Exception as e:
            self.send_json({'error': str(e)}, status=500)
    
    def process_query(self, query: str) -> Dict[str, Any]:
        """Process query and return results"""
        try:
            if self.app is None:
                return {'error': 'App not initialized'}
            
            import time
            start = time.time()
            
            # Process with hybrid app
            result = self.app.query(query)
            
            elapsed_ms = (time.time() - start) * 1000
            result['execution_time_ms'] = elapsed_ms
            
            # Track in history
            self.query_history.append({
                'query': query,
                'type': result['analysis']['type'],
                'timestamp': datetime.now().isoformat()
            })
            
            return result
        except Exception as e:
            return {'error': str(e)}
    
    def send_json(self, data: Dict, status: int = 200):
        """Send JSON response"""
        self.send_response(status)
        self.send_header('Content-type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode('utf-8'))


def run_server(port: int = 5000):
    """Run the Flask-like server"""
    # Initialize app
    print("\n" + "="*60)
    print("Hybrid RAG Web Interface - Flask Server")
    print("="*60)
    print("\n[*] Initializing Hybrid RAG App...")
    
    app = HybridRAGApp()
    app.initialize_data()
    HybridRAGHandler.app = app
    
    print("[OK] App initialized successfully\n")
    
    # Check Cohere status
    import os
    cohere_key = os.getenv("COHERE_API_KEY")
    if cohere_key and cohere_key != "demo-key":
        print(f"[OK] Cohere API key detected: {cohere_key[:20]}...")
        print(f"[OK] Using REAL embeddings from Cohere API\n")
    else:
        print(f"[INFO] No Cohere API key found (using mock embeddings)\n")
        print(f"[TIP] To add Cohere API key:")
        print(f"      Windows: $env:COHERE_API_KEY = 'your-key'")
        print(f"      Linux/Mac: export COHERE_API_KEY='your-key'\n")
    
    # Create and start server
    server = HTTPServer(('0.0.0.0', port), HybridRAGHandler)
    print(f"[*] Starting server on port {port}...")
    print(f"[*] Open your browser to: http://localhost:{port}")
    print(f"[*] Press Ctrl+C to stop\n")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[*] Shutting down server...")
        server.shutdown()
        print("[OK] Server stopped")


if __name__ == '__main__':
    run_server()
