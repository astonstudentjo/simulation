"""
Mesa Web Server for Stadium Evacuation Simulation.

This module provides a web-based interface for the
stadium evacuation simulation using Mesa 3.2.0.

WHAT THIS FILE DOES:
- Creates a web server that runs on port 8521
- Provides a visual interface to control the simulation
- Handles HTTP requests for simulation control (start, stop, step, reset)
- Displays the simulation grid and statistics in a web browser

HOW TO USE:
1. Run this file: python app/server.py
2. Open your browser to http://localhost:8521
3. Use the buttons to control the simulation:
   - Reset: Start a new simulation
   - Step: Advance one step at a time
   - Run: Run continuously
   - Stop: Stop the continuous run


- This file creates a web interface so you can see the simulation in your browser
- It's like having a remote control for the simulation
- The simulation runs on your computer but you control it through your web browser
"""

import os
import sys
import json
import time
import threading
from typing import Dict, Any, List
import mesa
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.parse

from app.model import StadiumEvacuationModel
from app.agents import PersonAgent, HazardAgent, StaffAgent

class EvacuationStats:
    """
    This class creates a nice-looking display of evacuation statistics.
    
    WHAT IT DOES:
    - Shows how many people have evacuated
    - Displays the current step number
    - Calculates evacuation progress percentage
    
    FOR BEGINNERS:
    - Think of this as a "scoreboard" that shows how well the evacuation is going
    - It updates automatically as the simulation runs
    """
    
    def __init__(self):
        """Initialize the statistics display."""
        pass
    
    def render(self, model):
        """
        Create the HTML display for evacuation statistics.
        
        PARAMETERS:
        - model: The simulation model containing all the data
        
        RETURNS:
        - HTML string that shows the statistics in a nice format
        """
        if not model:
            return "Simulation not started"
            
        # Use the correct agent lists from our model
        person_agents = getattr(model, 'person_agents', [])
        total_agents = len(person_agents)
        evacuated_agents = sum(1 for agent in person_agents if hasattr(agent, 'status') and agent.status == 'exited')
        remaining_agents = total_agents - evacuated_agents
        step = getattr(model, 'step_count', 0)
        
        return f"""
        <div style="background: #f0f0f0; padding: 10px; border-radius: 5px; margin: 10px 0;">
            <h3>Evacuation Statistics</h3>
            <p><strong>Step:</strong> {step}</p>
            <p><strong>Total Agents:</strong> {total_agents}</p>
            <p><strong>Evacuated:</strong> {evacuated_agents}</p>
            <p><strong>Remaining:</strong> {remaining_agents}</p>
            <p><strong>Evacuation Progress:</strong> {(evacuated_agents/total_agents*100):.1f}%</p>
        </div>
        """

def agent_portrayal(agent):
    """
    Define how each type of agent looks on the simulation grid.
    
    WHAT IT DOES:
    - Decides the color, shape, and text for each agent type
    - Makes the simulation easy to understand visually
    
    PARAMETERS:
    - agent: The agent object (person, staff, or hazard)
    
    RETURNS:
    - Dictionary describing how to display the agent
    
    FOR BEGINNERS:
    - This function is like a "paintbrush" that decides how each character looks
    - Different colors and shapes help you understand what's happening
    - Green = evacuated, Red = panicked, Blue = evacuating, Yellow = reacting
    """
    if agent is None:
        return {}
    
    portrayal = {}
    
    if isinstance(agent, PersonAgent):
        # Handle different states of people in the stadium
        if hasattr(agent, 'status') and agent.status == 'exited':
            # Evacuated person - show as green (success!)
            portrayal["Color"] = "#00FF00"  # Green
            portrayal["Shape"] = "circle"
            portrayal["Filled"] = True
            portrayal["Layer"] = 1
            portrayal["r"] = 0.8
            portrayal["text"] = "E"  # E for Exited
            portrayal["text_color"] = "black"
        elif hasattr(agent, 'status') and agent.status == 'panicked':
            # Panicked person - show as red (danger!)
            portrayal["Color"] = "#FF0000"  # Red
            portrayal["Shape"] = "circle"
            portrayal["Filled"] = True
            portrayal["Layer"] = 2
            portrayal["r"] = 0.6
            portrayal["text"] = "P"  # P for Panicked
            portrayal["text_color"] = "white"
        elif hasattr(agent, 'status') and agent.status == 'evacuating':
            # Evacuating person - show as blue (moving to exit)
            portrayal["Color"] = "#0066FF"  # Blue
            portrayal["Shape"] = "circle"
            portrayal["Filled"] = True
            portrayal["Layer"] = 2
            portrayal["r"] = 0.6
            portrayal["text"] = "P"  # P for Person
            portrayal["text_color"] = "white"
        elif hasattr(agent, 'status') and agent.status == 'reacting':
            # Reacting person - show as yellow (just heard alarm)
            portrayal["Color"] = "#FFFF00"  # Yellow
            portrayal["Shape"] = "circle"
            portrayal["Filled"] = True
            portrayal["Layer"] = 2
            portrayal["r"] = 0.6
            portrayal["text"] = "P"  # P for Person
            portrayal["text_color"] = "black"
        else:
            # Seated person - show as gray (waiting)
            portrayal["Color"] = "#808080"  # Gray
            portrayal["Shape"] = "circle"
            portrayal["Filled"] = True
            portrayal["Layer"] = 2
            portrayal["r"] = 0.6
            portrayal["text"] = "P"  # P for Person
            portrayal["text_color"] = "white"
            
    elif isinstance(agent, StaffAgent):
        # Staff member - show as orange square (helpers)
        portrayal["Color"] = "#FFA500"  # Orange
        portrayal["Shape"] = "rect"
        portrayal["Filled"] = True
        portrayal["Layer"] = 0
        portrayal["w"] = 0.8
        portrayal["h"] = 0.8
        portrayal["text"] = "S"  # S for Staff
        portrayal["text_color"] = "white"
        
    elif isinstance(agent, HazardAgent):
        # Hazard - show as red rectangle (danger zone)
        portrayal["Color"] = "#FF0000"  # Red
        portrayal["Shape"] = "rect"
        portrayal["Filled"] = True
        portrayal["Layer"] = 0
        portrayal["w"] = 0.9
        portrayal["h"] = 0.9
        portrayal["text"] = "H"  # H for Hazard
        portrayal["text_color"] = "white"
    
    return portrayal

class SimulationHandler(BaseHTTPRequestHandler):
    """
    This class handles all the web requests from your browser.
    
    WHAT IT DOES:
    - Receives requests when you click buttons in the web interface
    - Sends back the current state of the simulation
    - Controls starting, stopping, and stepping the simulation
    
    FOR BEGINNERS:
    - Think of this as a "receptionist" that handles all requests from your browser
    - When you click a button, it tells the simulation what to do
    - It's the bridge between your web browser and the simulation
    """
    
    # Class variable to store the model - shared across all instances
    model = None
    
    def __init__(self, *args, **kwargs):
        """Initialize the request handler."""
        super().__init__(*args, **kwargs)
    
    def do_GET(self):
        """Handle GET requests for simulation data and control."""
        try:
            # Parse the request path
            path = self.path.split('?')[0]  # Remove query parameters
            
            if path == '/':
                # Serve the main HTML page
                self.send_response(200)
                self.send_header('Content-type', 'text/html')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(self.generate_simulation_page().encode('utf-8'))
                
            elif path == '/api/health':
                # Health check endpoint that responds immediately
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({"status": "healthy", "message": "Server is running"}).encode('utf-8'))
                    
            elif path == '/api/stats':
                # Get simulation statistics
                if SimulationHandler.model:
                    try:
                        stats = SimulationHandler.model.get_simulation_statistics()
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                        
                        response_json = json.dumps(stats)
                        self.wfile.write(response_json.encode('utf-8'))
                    except Exception as e:
                        print(f"Error getting stats: {e}")
                        self.send_error_response(500, f"Error getting stats: {str(e)}")
                else:
                    self.send_error_response(400, "Model not initialized")
                    
            elif path == '/api/step':
                # Advance simulation by one step
                if SimulationHandler.model:
                    try:
                        # Check if simulation is still running
                        if not SimulationHandler.model.running:
                            self.send_error_response(400, "Simulation has ended")
                            return
                        
                        # Advance the simulation
                        SimulationHandler.model.step()
                        
                        # Get updated statistics
                        stats = SimulationHandler.model.get_simulation_statistics()
                        
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                        
                        response_json = json.dumps(stats)
                        self.wfile.write(response_json.encode('utf-8'))
                        
                    except Exception as e:
                        print(f"Error in simulation step: {e}")
                        self.send_error_response(500, f"Error in simulation step: {str(e)}")
                else:
                    self.send_error_response(400, "Model not initialized")
                    
            elif path == '/api/grid':
                # Get current grid state
                if SimulationHandler.model:
                    try:
                        grid_data = SimulationHandler.model.get_grid_data()
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                        
                        response_json = json.dumps(grid_data)
                        self.wfile.write(response_json.encode('utf-8'))
                        
                    except Exception as e:
                        print(f"Error getting grid data: {e}")
                        self.send_error_response(500, f"Error getting grid data: {str(e)}")
                else:
                    self.send_error_response(400, "Model not initialized")
                    
            elif path == '/api/reset':
                # Reset the simulation
                if SimulationHandler.model:
                    try:
                        SimulationHandler.model.reset()
                        self.send_response(200)
                        self.send_header('Content-type', 'application/json')
                        self.send_header('Access-Control-Allow-Origin', '*')
                        self.end_headers()
                        self.wfile.write(json.dumps({"status": "reset"}).encode('utf-8'))
                    except Exception as e:
                        print(f"Error resetting simulation: {e}")
                        self.send_error_response(500, f"Error resetting simulation: {str(e)}")
                else:
                    self.send_error_response(400, "Model not initialized")
                    
            else:
                # Unknown endpoint
                self.send_error_response(404, "Endpoint not found")
                
        except Exception as e:
            print(f"Unexpected error in do_GET: {e}")
            self.send_error_response(500, f"Internal server error: {str(e)}")
    
    def do_POST(self):
        """
        Handle POST requests from the web browser.
        
        WHAT IT DOES:
        - Handles requests that change the simulation state
        - Currently only handles reset requests
        
        FOR BEGINNERS:
        - POST requests are like giving commands "do this action"
        - The browser tells us to do something and we do it
        """
        if self.path == '/api/reset':
            # Handle POST request to reset the simulation
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            
            try:
                # Create a new model with proper parameters
                SimulationHandler.model = StadiumEvacuationModel(num_agents=100)
                # Trigger the evacuation alarm to start the simulation
                SimulationHandler.model._trigger_alarm()
                print(f"Model reset via /api/reset (POST). New Model ID: {id(SimulationHandler.model)}")
                response = {'status': 'success', 'message': 'Model reset and evacuation started'}
            except Exception as e:
                print(f"Error resetting model (POST): {e}")
                response = {'status': 'error', 'message': str(e)}
            
            self.wfile.write(json.dumps(response).encode())
            
        else:
            # Handle unknown POST requests
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not Found')
    
    def generate_simulation_page(self):
        """
        Create the HTML page that users see in their browser.
        
        WHAT IT DOES:
        - Creates a complete web page with controls and visualization
        - Includes buttons for controlling the simulation
        - Shows statistics and the simulation grid
        
        RETURNS:
        - Complete HTML string for the simulation interface
        
        FOR BEGINNERS:
        - This function builds the entire web page you see
        - It's like creating a custom website for the simulation
        - The page updates automatically as the simulation runs
        """
        return """
        <!DOCTYPE html>
        <html>
        <head>
            <title>Stadium Evacuation Simulation</title>
            <style>
                body { font-family: Arial, sans-serif; margin: 20px; }
                .controls { margin: 20px 0; }
                button { padding: 10px 20px; margin: 5px; font-size: 16px; }
                .stats { background: #f0f0f0; padding: 15px; border-radius: 5px; margin: 20px 0; }
                .grid { display: grid; gap: 2px; margin: 20px 0; }
                .cell { width: 20px; height: 20px; border: 1px solid #ccc; display: flex; align-items: center; justify-content: center; font-size: 12px; }
            </style>
        </head>
        <body>
            <h1>Stadium Evacuation Simulation</h1>
            
            <div class="controls">
                <button onclick="resetSimulation()">Reset</button>
                <button onclick="stepSimulation()">Step</button>
                <button onclick="runSimulation()">Run</button>
                <button onclick="stopSimulation()">Stop</button>
            </div>
            
            <div class="stats" id="stats">
                <h3>Simulation Statistics</h3>
                <p><strong>Step:</strong> <span id="step">0</span></p>
                <p><strong>Total Agents:</strong> <span id="total-agents">0</span></p>
                <p><strong>Evacuated:</strong> <span id="evacuated">0</span></p>
                <p><strong>Progress:</strong> <span id="progress">0%</span></p>
            </div>
            
            <div id="grid-container">
                <h3>Simulation Grid</h3>
                <div id="grid" class="grid"></div>
            </div>
            
            <script>
                let running = false;
                let runInterval;
                
                async function resetSimulation() {
                    const response = await fetch('/api/reset');
                    const data = await response.json();
                    if (data.status === 'success') {
                        updateGrid();
                        updateStats();
                    }
                }
                
                async function stepSimulation() {
                    try {
                        const response = await fetch('/api/step');
                        if (!response.ok) {
                            throw new Error('HTTP ' + response.status + ': ' + response.statusText);
                        }
                        
                        const data = await response.json();
                        if (data.error) {
                            console.error('Server error:', data.error);
                            return;
                        }
                        
                        // Update both grid and stats after each step
                            updateGrid();
                            updateStats();
                    } catch (error) {
                        console.error('Error in stepSimulation:', error);
                    }
                }
                
                function runSimulation() {
                    if (!running) {
                        running = true;
                        runInterval = setInterval(stepSimulation, 1000);
                    }
                }
                
                function stopSimulation() {
                    if (running) {
                        running = false;
                        clearInterval(runInterval);
                    }
                }
                
                async function updateStats() {
                    try {
                        const response = await fetch('/api/stats');
                        if (!response.ok) {
                            throw new Error('HTTP ' + response.status + ': ' + response.statusText);
                        }
                        
                        const data = await response.json();
                        if (data.error) {
                            console.error('Server error in updateStats:', data.error);
                            return;
                        }
                        
                        // Update statistics display
                        document.getElementById('step').textContent = data.step_count || 0;
                        document.getElementById('total-agents').textContent = data.total_person_agents || 0;
                        document.getElementById('evacuated').textContent = data.evacuated_agents || 0;
                        
                        const totalAgents = data.total_person_agents || 0;
                        const evacuated = data.evacuated_agents || 0;
                        const progress = totalAgents > 0 ? Math.round((evacuated / totalAgents) * 100) : 0;
                            document.getElementById('progress').textContent = progress + '%';
                        

                    } catch (error) {
                        console.error('Error updating stats:', error);
                    }
                }
                
                async function updateGrid() {
                    try {
                        const response = await fetch('/api/grid');
                        if (!response.ok) {
                            throw new Error('HTTP ' + response.status + ': ' + response.statusText);
                        }
                        
                        const data = await response.json();
                        
                        if (data.error) {
                            console.error('Grid error:', data.error);
                            return;
                        }
                        

                        
                        const grid = document.getElementById('grid');
                        grid.innerHTML = '';
                        
                        // Create grid container
                        const gridContainer = document.createElement('div');
                        gridContainer.style.display = 'grid';
                        gridContainer.style.gridTemplateColumns = 'repeat(' + data.width + ', 20px)';
                        gridContainer.style.gap = '1px';
                        gridContainer.style.border = '2px solid #333';
                        gridContainer.style.padding = '10px';
                        gridContainer.style.backgroundColor = '#f0f0f0';
                        
                        // Create cells
                        for (let y = 0; y < data.height; y++) {
                            for (let x = 0; x < data.width; x++) {
                                const cell = document.createElement('div');
                                cell.style.width = '20px';
                                cell.style.height = '20px';
                                cell.style.border = '1px solid #ccc';
                                cell.style.backgroundColor = '#fff';
                                cell.style.display = 'flex';
                                cell.style.alignItems = 'center';
                                cell.style.justifyContent = 'center';
                                cell.style.fontSize = '12px';
                                cell.style.position = 'relative';
                                
                                // Find agents in this cell
                                const cellData = data.grid.find(c => c.x === x && c.y === y);
                                if (cellData && cellData.agents.length > 0) {
                                    // Show the first agent in the cell
                                    const agent = cellData.agents[0];
                                    if (agent.text) {
                                        cell.textContent = agent.text;
                                    }
                                    if (agent.Color) {
                                        cell.style.backgroundColor = agent.Color;
                                    }
                                }
                                
                                gridContainer.appendChild(cell);
                            }
                        }
                        
                        grid.appendChild(gridContainer);
                        
                    } catch (error) {
                        console.error('Error updating grid:', error);
                        const grid = document.getElementById('grid');
                        grid.innerHTML = '<p>Error loading grid visualization: ' + error.message + '</p>';
                    }
                }
                

                
                // Initialize
                updateGrid();
                updateStats();
            </script>
        </body>
        </html>
        """
    
    def log_message(self, format, *args):
        """Override to reduce logging noise - makes the console output cleaner."""
        pass

    def send_error_response(self, status_code, message):
        """Send a standardized error response."""
        try:
            self.send_response(status_code)
            self.send_header('Content-type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            error_response = json.dumps({"error": message, "status_code": status_code})
            self.wfile.write(error_response.encode('utf-8'))
        except Exception as e:
            print(f"Error sending error response: {e}")
            # Fallback to basic error response
            try:
                self.send_response(status_code)
                self.end_headers()
                self.wfile.write(f"Error: {message}".encode('utf-8'))
            except:
                pass  # If all else fails, just log the error

def launch_web_server(args=None):
    """
    Start the web server that runs the simulation.
    
    WHAT IT DOES:
    - Creates a new simulation model
    - Starts the web server on port 8521
    - Opens your browser to the simulation interface
    
    PARAMETERS:
    - args: Optional command line arguments for customizing the simulation
    
    RETURNS:
    - True if successful, False if failed
    
    FOR BEGINNERS:
    - This is the main function that starts everything
    - It's like pressing the "power button" on the simulation
    - After calling this, you can use your web browser to control the simulation
    """
    
    print("Launching Stadium Evacuation Web Server...")
    print("=" * 60)
    
    try:
        # Create the model with custom parameters if provided
        if args:
            print(f"Creating model with custom parameters:")
            print(f"  Agents: {args.num_agents}")
            print(f"  Grid: {args.grid_width}x{args.grid_height}")
            print(f"  Exits: {args.num_exits}")
            print(f"  Obstacle density: {args.obstacle_density}")
            print(f"  Panic factor: {args.panic_factor}")
            
            # Create model with custom parameters (mapped to correct config keys)
            model = StadiumEvacuationModel(
                num_agents=args.num_agents,
                stadium_width=args.grid_width,
                stadium_height=args.grid_height,
                num_exits=args.num_exits,
                obstacle_density=args.obstacle_density,
                panic_threshold=args.panic_factor
            )
        else:
            # Use default parameters when run directly
            print("Creating model with default parameters:")
            print("  Agents: 100")
            print("  Grid: 60x50")
            print("  Exits: 8")
            print("  Obstacle density: 0.1")
            print("  Panic factor: 0.5")
            
            model = StadiumEvacuationModel(
                num_agents=100,
                stadium_width=60,
                stadium_height=50,
                num_exits=8,
                obstacle_density=0.1,
                panic_threshold=0.5
            )
            
        print(f"Model created successfully with {len(model.person_agents)} person agents")
        
        # Create HTTP server
        server = HTTPServer(('localhost', 8521), SimulationHandler)
        
        # Set the model in the handler
        SimulationHandler.model = model
        
        print("Web server created successfully!")
        print("Starting server on http://localhost:8521")
        print("=" * 60)
    
        # Start the server in a separate thread to allow agent creation to continue
        def start_server():
            server.serve_forever()
        
        server_thread = threading.Thread(target=start_server, daemon=True)
        server_thread.start()
        
        # Give the server a moment to start
        time.sleep(1)
        print("HTTP server started successfully!")
        
        # Now trigger evacuation alarm and create agents
        print("Initializing simulation...")
        model._trigger_alarm()
        print("Evacuation alarm triggered - simulation started!")
        
        # Verify the model is properly initialized
        print(f"Initial step count: {model.step_count}")
        print(f"Total agents: {len(model.person_agents)}")
        
        # Keep the main thread alive
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nShutting down server...")
            server.shutdown()
        
    except Exception as e:
        print(f"Failed to launch web server: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    return True

def test_web_components():
    """
    Test if we can create the basic components needed for the web interface.
    
    WHAT IT DOES:
    - Tries to create a simulation model
    - Checks if everything is working correctly
    
    RETURNS:
    - True if successful, False if failed
    
    FOR BEGINNERS:
    - This is like a "safety check" before starting the server
    - It makes sure everything is set up correctly
    - If this fails, the web server won't start
    """
    try:
        model = StadiumEvacuationModel()
        return True
    except Exception as e:
        print(f"Failed to create model: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    """
    This is the main entry point when you run this file directly.
    
    WHAT IT DOES:
    - Tests the components first
    - Starts the web server if tests pass
    - Handles any errors that occur
    
    FOR BEGINNERS:
    - This section only runs when you execute this file directly
    - It's like the "main program" that coordinates everything
    - The "if __name__ == '__main__':" means "only run this when the file is the main program"
    """
    # Test model first
    if not test_web_components():
        print("Model test failed!")
        sys.exit(1)
    
    # Launch the web server
    success = launch_web_server()
    
    if not success:
        print("Failed to launch web server!")
        sys.exit(1)
