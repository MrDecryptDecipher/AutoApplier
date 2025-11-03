"""
📊 AutoApplier-X Dashboard Server
Real-time web dashboard with FastAPI and WebSocket support
"""

import asyncio
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path
import structlog
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from .metrics_collector import MetricsCollector
from .real_time_monitor import RealTimeMonitor
from ..shared import get_logger, get_config

logger = structlog.get_logger(__name__)


class DashboardServer:
    """
    Real-time dashboard server with WebSocket support
    Provides live monitoring and control interface
    """
    
    def __init__(self):
        self.config = get_config()
        self.metrics_collector = MetricsCollector()
        self.real_time_monitor = RealTimeMonitor()
        
        # WebSocket connections
        self.active_connections: List[WebSocket] = []
        
        # Initialize FastAPI app
        self.app = FastAPI(
            title="AutoApplier-X Dashboard",
            description="Real-time monitoring and control dashboard",
            version="1.0.0"
        )
        
        # Add CORS middleware
        self.app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
        
        # Setup routes
        self._setup_routes()
        
        # Setup static files
        self._setup_static_files()
        
        logger.info("Dashboard Server initialized")
    
    def _setup_routes(self):
        """Setup API routes"""
        
        @self.app.get("/")
        async def dashboard_home():
            """Serve dashboard HTML"""
            return HTMLResponse(self._get_dashboard_html())
        
        @self.app.get("/api/status")
        async def get_system_status():
            """Get overall system status"""
            return await self.metrics_collector.get_system_status()
        
        @self.app.get("/api/metrics")
        async def get_metrics():
            """Get current metrics"""
            return await self.metrics_collector.get_current_metrics()
        
        @self.app.get("/api/applications")
        async def get_applications(limit: int = 100):
            """Get recent applications"""
            return await self.metrics_collector.get_recent_applications(limit)
        
        @self.app.get("/api/applications/stats")
        async def get_application_stats(days: int = 7):
            """Get application statistics"""
            return await self.metrics_collector.get_application_stats(days)
        
        @self.app.get("/api/platforms")
        async def get_platform_status():
            """Get platform status"""
            return await self.metrics_collector.get_platform_status()
        
        @self.app.get("/api/agents")
        async def get_agent_status():
            """Get agent status"""
            return await self.metrics_collector.get_agent_status()
        
        @self.app.post("/api/agents/{agent_name}/start")
        async def start_agent(agent_name: str):
            """Start an agent"""
            # TODO: Implement agent control
            return {"status": "started", "agent": agent_name}
        
        @self.app.post("/api/agents/{agent_name}/stop")
        async def stop_agent(agent_name: str):
            """Stop an agent"""
            # TODO: Implement agent control
            return {"status": "stopped", "agent": agent_name}
        
        @self.app.websocket("/ws")
        async def websocket_endpoint(websocket: WebSocket):
            """WebSocket endpoint for real-time updates"""
            await self.connect_websocket(websocket)
    
    def _setup_static_files(self):
        """Setup static file serving"""
        # Create static directory if it doesn't exist
        static_dir = Path("data/dashboard/static")
        static_dir.mkdir(parents=True, exist_ok=True)
        
        # Mount static files
        self.app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    
    def _get_dashboard_html(self) -> str:
        """Generate dashboard HTML"""
        return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>AutoApplier-X Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
            gap: 20px;
            margin-bottom: 20px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        .stat-value {
            font-size: 2em;
            font-weight: bold;
            color: #667eea;
        }
        .stat-label {
            color: #666;
            margin-top: 5px;
        }
        .chart-container {
            background: white;
            padding: 20px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .status-indicator {
            display: inline-block;
            width: 10px;
            height: 10px;
            border-radius: 50%;
            margin-right: 5px;
        }
        .status-online { background-color: #4CAF50; }
        .status-offline { background-color: #f44336; }
        .status-warning { background-color: #ff9800; }
        .agent-list {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
        }
        .agent-card {
            background: white;
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }
        .btn {
            background: #667eea;
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            cursor: pointer;
            margin: 2px;
        }
        .btn:hover {
            background: #5a6fd8;
        }
        .btn-danger {
            background: #f44336;
        }
        .btn-danger:hover {
            background: #d32f2f;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>🚀 AutoApplier-X Dashboard</h1>
        <p>Real-time monitoring and control center</p>
        <div id="connection-status">
            <span class="status-indicator status-offline"></span>
            <span id="status-text">Connecting...</span>
        </div>
    </div>

    <div class="stats-grid">
        <div class="stat-card">
            <div class="stat-value" id="total-applications">-</div>
            <div class="stat-label">Total Applications</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="today-applications">-</div>
            <div class="stat-label">Today's Applications</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="response-rate">-</div>
            <div class="stat-label">Response Rate</div>
        </div>
        <div class="stat-card">
            <div class="stat-value" id="active-agents">-</div>
            <div class="stat-label">Active Agents</div>
        </div>
    </div>

    <div class="chart-container">
        <h3>📈 Applications Over Time</h3>
        <canvas id="applicationsChart" width="400" height="200"></canvas>
    </div>

    <div class="chart-container">
        <h3>🤖 Agent Status</h3>
        <div class="agent-list" id="agent-list">
            <!-- Agents will be populated here -->
        </div>
    </div>

    <script>
        // WebSocket connection
        let ws;
        let applicationsChart;

        function connectWebSocket() {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws`;
            
            ws = new WebSocket(wsUrl);
            
            ws.onopen = function() {
                document.getElementById('status-text').textContent = 'Connected';
                document.querySelector('#connection-status .status-indicator').className = 'status-indicator status-online';
            };
            
            ws.onmessage = function(event) {
                const data = JSON.parse(event.data);
                updateDashboard(data);
            };
            
            ws.onclose = function() {
                document.getElementById('status-text').textContent = 'Disconnected';
                document.querySelector('#connection-status .status-indicator').className = 'status-indicator status-offline';
                
                // Reconnect after 5 seconds
                setTimeout(connectWebSocket, 5000);
            };
            
            ws.onerror = function(error) {
                console.error('WebSocket error:', error);
                document.getElementById('status-text').textContent = 'Connection Error';
                document.querySelector('#connection-status .status-indicator').className = 'status-indicator status-warning';
            };
        }

        function updateDashboard(data) {
            if (data.type === 'metrics') {
                updateMetrics(data.data);
            } else if (data.type === 'agents') {
                updateAgents(data.data);
            } else if (data.type === 'applications') {
                updateApplicationsChart(data.data);
            }
        }

        function updateMetrics(metrics) {
            document.getElementById('total-applications').textContent = metrics.total_applications || '-';
            document.getElementById('today-applications').textContent = metrics.today_applications || '-';
            document.getElementById('response-rate').textContent = (metrics.response_rate || 0).toFixed(1) + '%';
            document.getElementById('active-agents').textContent = metrics.active_agents || '-';
        }

        function updateAgents(agents) {
            const agentList = document.getElementById('agent-list');
            agentList.innerHTML = '';
            
            agents.forEach(agent => {
                const agentCard = document.createElement('div');
                agentCard.className = 'agent-card';
                
                const statusClass = agent.status === 'running' ? 'status-online' : 'status-offline';
                
                agentCard.innerHTML = `
                    <h4>
                        <span class="status-indicator ${statusClass}"></span>
                        ${agent.name}
                    </h4>
                    <p>Status: ${agent.status}</p>
                    <p>Last Activity: ${agent.last_activity || 'Never'}</p>
                    <button class="btn" onclick="startAgent('${agent.name}')" ${agent.status === 'running' ? 'disabled' : ''}>
                        Start
                    </button>
                    <button class="btn btn-danger" onclick="stopAgent('${agent.name}')" ${agent.status !== 'running' ? 'disabled' : ''}>
                        Stop
                    </button>
                `;
                
                agentList.appendChild(agentCard);
            });
        }

        function updateApplicationsChart(data) {
            if (!applicationsChart) {
                const ctx = document.getElementById('applicationsChart').getContext('2d');
                applicationsChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: 'Applications',
                            data: [],
                            borderColor: '#667eea',
                            backgroundColor: 'rgba(102, 126, 234, 0.1)',
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        scales: {
                            y: {
                                beginAtZero: true
                            }
                        }
                    }
                });
            }
            
            applicationsChart.data.labels = data.labels;
            applicationsChart.data.datasets[0].data = data.values;
            applicationsChart.update();
        }

        function startAgent(agentName) {
            fetch(`/api/agents/${agentName}/start`, { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    console.log('Agent started:', data);
                })
                .catch(error => {
                    console.error('Error starting agent:', error);
                });
        }

        function stopAgent(agentName) {
            fetch(`/api/agents/${agentName}/stop`, { method: 'POST' })
                .then(response => response.json())
                .then(data => {
                    console.log('Agent stopped:', data);
                })
                .catch(error => {
                    console.error('Error stopping agent:', error);
                });
        }

        // Initialize dashboard
        connectWebSocket();
        
        // Load initial data
        fetch('/api/metrics')
            .then(response => response.json())
            .then(data => updateMetrics(data))
            .catch(error => console.error('Error loading metrics:', error));
            
        fetch('/api/agents')
            .then(response => response.json())
            .then(data => updateAgents(data))
            .catch(error => console.error('Error loading agents:', error));
    </script>
</body>
</html>
        """
    
    async def connect_websocket(self, websocket: WebSocket):
        """Handle new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        
        try:
            # Send initial data
            await self.send_metrics_update()
            await self.send_agents_update()
            
            # Keep connection alive
            while True:
                await websocket.receive_text()
                
        except WebSocketDisconnect:
            self.active_connections.remove(websocket)
            logger.info("WebSocket client disconnected")
        except Exception as e:
            logger.error("WebSocket error", error=str(e))
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
    
    async def broadcast_update(self, message: Dict[str, Any]):
        """Broadcast update to all connected clients"""
        if not self.active_connections:
            return
        
        message_str = json.dumps(message)
        
        # Send to all connections
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(message_str)
            except:
                disconnected.append(connection)
        
        # Remove disconnected clients
        for connection in disconnected:
            self.active_connections.remove(connection)
    
    async def send_metrics_update(self):
        """Send metrics update to clients"""
        metrics = await self.metrics_collector.get_current_metrics()
        await self.broadcast_update({
            "type": "metrics",
            "data": metrics
        })
    
    async def send_agents_update(self):
        """Send agents update to clients"""
        agents = await self.metrics_collector.get_agent_status()
        await self.broadcast_update({
            "type": "agents", 
            "data": agents
        })
    
    async def send_applications_update(self):
        """Send applications chart update to clients"""
        stats = await self.metrics_collector.get_application_stats(7)
        await self.broadcast_update({
            "type": "applications",
            "data": {
                "labels": stats.get("daily_labels", []),
                "values": stats.get("daily_counts", [])
            }
        })
    
    async def start_background_tasks(self):
        """Start background tasks for real-time updates"""
        async def update_loop():
            while True:
                try:
                    await self.send_metrics_update()
                    await self.send_agents_update()
                    await self.send_applications_update()
                    
                    await asyncio.sleep(5)  # Update every 5 seconds
                    
                except Exception as e:
                    logger.error("Background update error", error=str(e))
                    await asyncio.sleep(10)
        
        # Start the update loop
        asyncio.create_task(update_loop())
    
    async def start_server(self, host: str = "0.0.0.0", port: int = 8080):
        """Start the dashboard server"""
        import uvicorn
        
        # Start background tasks
        await self.start_background_tasks()
        
        logger.info("Starting dashboard server", host=host, port=port)
        
        config = uvicorn.Config(
            self.app,
            host=host,
            port=port,
            log_level="info"
        )
        
        server = uvicorn.Server(config)
        await server.serve()


if __name__ == "__main__":
    # Example usage
    async def run_dashboard():
        dashboard = DashboardServer()
        await dashboard.start_server()
    
    # asyncio.run(run_dashboard())
    print("Dashboard Server ready for use")
