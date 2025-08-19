"""
Flask Server for Stadium Evacuation Simulation Web Interface.

This provides a web interface that runs the simulation directly in Flask and includes Mesa visualization.
"""

from flask import Flask, render_template, jsonify, request, send_file, Response
import os
import sys
import threading
import time
import json
import csv
from datetime import datetime
from pathlib import Path
import io

# Get the project root directory
PROJECT_ROOT = Path(__file__).parent.parent
TEMPLATE_DIR = PROJECT_ROOT / 'templates'

# Create Flask app with correct template folder
app = Flask(__name__, template_folder=str(TEMPLATE_DIR))

# Global variables for simulation state
simulation_running = False
simulation_model = None
simulation_thread = None
simulation_data = {
    'status': 'stopped',
    'current_step': 0,
    'total_agents': 0,
    'evacuated_agents': 0,
    'evacuation_progress': 0.0,
    'simulation_complete': False
}

# Default simulation parameters
default_params = {
    'num_agents': 100,
    'grid_width': 60,
    'grid_height': 50,
    'num_staff': 20,
    'num_hazards': 5,
    'base_speed': 1.0,
    'reaction_delay': 10,
    'panic_threshold': 0.7
}

# Global variable to store current parameters
current_simulation_params = default_params.copy()

@app.route('/')
def index():
    """Serve the main HTML interface."""
    try:
        return render_template('index.html')
    except Exception as e:
        return f"Error: {str(e)}", 500

@app.route('/mesa')
def mesa_visualization():
    """Serve the Mesa visualization page"""
    print("Mesa page requested - serving mesa.html")
    return render_template('mesa.html')

@app.route('/api/launch-simulation', methods=['POST'])
def launch_simulation():
    """Launch the simulation with the given parameters"""
    global simulation_model, simulation_thread, simulation_data, simulation_running, current_simulation_params
    
    try:
        data = request.get_json()
        if not data:
            data = default_params
        
        # Update current parameters with new values
        current_simulation_params.update(data)
        print(f"Launching simulation with parameters: {current_simulation_params}")
        
        # If no model exists or parameters changed, create a new one
        if (simulation_model is None or 
            simulation_model.num_agents != current_simulation_params.get('num_agents', default_params['num_agents']) or
            simulation_model.grid.width != current_simulation_params.get('grid_width', default_params['grid_width']) or
            simulation_model.grid.height != current_simulation_params.get('grid_height', default_params['grid_height'])):
            
            create_initial_model(current_simulation_params)
        
        if simulation_model is None:
            return jsonify({
                'status': 'error',
                'message': 'Failed to create simulation model'
            })
        
        # Trigger the alarm to start evacuation
        simulation_model._trigger_alarm()
        simulation_model.running = True
        
        # Start the simulation in a background thread
        simulation_thread = threading.Thread(target=run_simulation, args=(simulation_model,))
        simulation_thread.daemon = True
        simulation_thread.start()
        
        # Update simulation data
        simulation_data['status'] = 'running'
        simulation_data['url'] = 'http://localhost:5000/mesa'
        
        return jsonify({
            'status': 'success', 
            'message': 'Simulation launched successfully'
        })
        
    except Exception as e:
        print(f"Error launching simulation: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/simulation-status')
def simulation_status():
    """Get the current simulation status."""
    global simulation_running, simulation_data
    
    if simulation_running:
        return jsonify({
            'status': 'running',
            'data': simulation_data
        })
    else:
        return jsonify({
            'status': 'stopped',
            'data': simulation_data
        })

@app.route('/api/stop-simulation', methods=['POST'])
def stop_simulation():
    """Stop the currently running simulation"""
    global simulation_running, simulation_data
    
    try:
        simulation_running = False
        simulation_data['status'] = 'stopped'
        
        return jsonify({
            'status': 'success',
            'message': 'Simulation stopped successfully'
        })
        
    except Exception as e:
        print(f"Error stopping simulation: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/reset-simulation', methods=['POST'])
def reset_simulation():
    """Reset the simulation to initial state"""
    global simulation_running, simulation_model, simulation_data, current_simulation_params
    
    try:
        # Stop any running simulation
        simulation_running = False
        
        # Recreate the initial model with current parameters
        if create_initial_model(current_simulation_params):
            # Reset simulation data
            simulation_data.update({
                'status': 'stopped',
                'current_step': 0,
                'total_agents': current_simulation_params['num_agents'],
                'evacuated_agents': 0,
                'evacuation_progress': 0.0,
                'simulation_complete': False
            })
            
            return jsonify({
                'status': 'success',
                'message': 'Simulation reset successfully'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'Failed to recreate simulation model'
            })
        
    except Exception as e:
        print(f"Error resetting simulation: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/step-simulation', methods=['POST'])
def step_simulation():
    """Step the simulation by one step"""
    global simulation_model, simulation_data
    
    try:
        if simulation_model is None:
            return jsonify({
                'status': 'error',
                'message': 'No simulation model available'
            })
        
        if not simulation_model.running:
            return jsonify({
                'status': 'error',
                'message': 'Simulation is not running'
            })
        
        # Run one step
        simulation_model.step()
        
        # Update simulation data
        stats = simulation_model.get_simulation_statistics()
        simulation_data['current_step'] = simulation_model.schedule.steps
        simulation_data['evacuated_agents'] = stats.get('evacuated_agents', 0)
        simulation_data['total_agents'] = stats.get('total_person_agents', 0)  # Use total_person_agents
        simulation_data['evacuation_progress'] = stats.get('evacuation_progress', 0.0)
        simulation_data['simulation_complete'] = stats.get('simulation_complete', False)
        
        if simulation_data['simulation_complete']:
            simulation_data['status'] = 'completed'
        
        return jsonify({
            'status': 'success',
            'message': 'Simulation stepped successfully',
            'data': {
                'current_step': simulation_data['current_step'],
                'total_agents': simulation_data['total_agents'],
                'evacuated_agents': simulation_data['evacuated_agents'],
                'evacuation_progress': simulation_data['evacuation_progress'],
                'simulation_complete': simulation_data['simulation_complete']
            }
        })
        
    except Exception as e:
        print(f"Error stepping simulation: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/mesa/grid')
def mesa_grid():
    """Get current grid state and agent positions for Mesa visualization"""
    print("Mesa grid endpoint called")
    try:
        if simulation_model is None:
            print("No simulation model exists, creating one with default parameters")
            # Create a model with default parameters if none exists
            create_initial_model(default_params)
        
        if simulation_model is None:
            print("Failed to create simulation model")
            return jsonify({
                'status': 'error',
                'message': 'Failed to create simulation model'
            })
        
        print(f"Simulation model exists: {len(simulation_model.person_agents)} person agents, {len(simulation_model.staff_agents)} staff agents, {len(simulation_model.hazard_agents)} hazard agents")
        
        agents = []
        
        # Get person agents
        for agent in simulation_model.person_agents:
            agents.append({
                'agent_id': agent.unique_id,
                'agent_type': 'person',
                'x': agent.position[0],
                'y': agent.position[1],
                'color': get_agent_color(agent)
            })
        
        # Get staff agents
        for agent in simulation_model.staff_agents:
            agents.append({
                'agent_id': agent.unique_id,
                'agent_type': 'staff',
                'x': agent.position[0],
                'y': agent.position[1],
                'color': get_agent_color(agent)
            })
        
        # Get hazard agents
        for agent in simulation_model.hazard_agents:
            agents.append({
                'agent_id': agent.unique_id,
                'agent_type': 'hazard',
                'x': agent.position[0],
                'y': agent.position[1],
                'color': get_agent_color(agent)
            })
        
        print(f"Returning {len(agents)} agents for grid display")
        
        return jsonify({
            'status': 'success',
            'agents': agents,
            'grid_width': simulation_model.grid.width,
            'grid_height': simulation_model.grid.height
        })
    except Exception as e:
        print(f"Error getting grid data: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/mesa/stats')
def mesa_stats():
    """Get simulation statistics for Mesa visualization"""
    print("Mesa stats endpoint called")
    try:
        if simulation_model is None:
            print("No simulation model exists, creating one with default parameters")
            # Create a model with default parameters if none exists
            create_initial_model(default_params)
        
        if simulation_model is None:
            print("Failed to create simulation model")
            return jsonify({
                'status': 'error',
                'message': 'Failed to create simulation model'
            })
        
        print(f"Getting stats from simulation model with {len(simulation_model.person_agents)} agents")
        stats = simulation_model.get_simulation_statistics()
        print(f"Stats received: {stats}")
        
        # Ensure we have the correct total agents count
        total_agents = stats.get('total_person_agents', len(simulation_model.person_agents))
        evacuated_agents = stats.get('evacuated_agents', 0)
        
        return jsonify({
            'status': 'success',
            'data': {
                'current_step': getattr(simulation_model, 'step_count', 0),
                'total_agents': total_agents,
                'evacuated_agents': evacuated_agents,
                'evacuation_progress': stats.get('evacuation_progress', 0.0),
                'simulation_complete': stats.get('simulation_complete', False)
            }
        })
    except Exception as e:
        print(f"Error getting stats: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

@app.route('/api/simulation-parameters')
def get_simulation_parameters():
    """Get the current simulation parameters"""
    global current_simulation_params
    
    return jsonify({
        'status': 'success',
        'data': current_simulation_params
    })

@app.route('/api/update-parameters', methods=['POST'])
def update_simulation_parameters():
    """Update the current simulation parameters"""
    global current_simulation_params
    
    try:
        data = request.get_json()
        if not data:
            return jsonify({
                'status': 'error',
                'message': 'No parameters provided'
            })
        
        # Update current parameters
        current_simulation_params.update(data)
        print(f"Updated simulation parameters: {current_simulation_params}")
        
        # If a simulation model exists, recreate it with new parameters
        if simulation_model is not None:
            print("Recreating simulation model with new parameters...")
            create_initial_model(current_simulation_params)
        
        return jsonify({
            'status': 'success',
            'message': 'Parameters updated successfully',
            'data': current_simulation_params
        })
        
    except Exception as e:
        print(f"Error updating parameters: {e}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        })

def get_agent_color(agent):
    """Get the color for an agent based on its type."""
    # Since we're passing agent_type as a string from mesa_grid, we can use it directly
    if hasattr(agent, 'agent_type'):
        agent_type = agent.agent_type
    else:
        # Fallback: determine type from agent class
        if 'PersonAgent' in str(type(agent)):
            agent_type = 'person'
        elif 'StaffAgent' in str(type(agent)):
            agent_type = 'staff'
        elif 'HazardAgent' in str(type(agent)):
            agent_type = 'hazard'
        else:
            agent_type = 'unknown'
    
    if agent_type == 'person':
        if hasattr(agent, 'status') and agent.status == 'exited':
            return '#00FF00'  # Green for evacuated
        elif hasattr(agent, 'is_panicked') and agent.is_panicked:
            return '#FF0000'  # Red for panicked
        else:
            return '#0066FF'  # Blue for active
    elif agent_type == 'staff':
        return '#FFA500'  # Orange for staff
    elif agent_type == 'hazard':
        return '#FF0000'  # Red for hazards
    elif agent_type == 'exit':
        return '#FFA500'  # Orange for exits
    
    return '#999999'  # Default gray

@app.route('/api/test-model', methods=['POST'])
def test_model():
    """Test if the simulation model can be created and run."""
    try:
        # Get parameters from request
        data = request.get_json()
        num_agents = data.get('num_agents', 10)
        grid_width = data.get('grid_width', 20)
        grid_height = data.get('grid_height', 20)
        num_exits = data.get('num_exits', 2)
        obstacle_density = data.get('obstacle_density', 0.05)
        panic_factor = data.get('panic_factor', 0.3)
        
        # Import and test the model
        import sys
        import os
        # Add the parent directory to the path so we can import from app
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from app.model import StadiumEvacuationModel
        
        # Create a small test model
        test_model = StadiumEvacuationModel(
            num_agents=num_agents,
            stadium_width=grid_width,
            stadium_height=grid_height,
            num_exits=num_exits,
            obstacle_density=obstacle_density,
            panic_factor=panic_factor
        )
        
        # Test basic functionality
        test_model._trigger_alarm()
        test_model.step()
        
        # Get some basic stats
        stats = test_model.get_simulation_statistics()
        evacuated = stats.get('evacuated_agents', 0)
        progress = stats.get('evacuation_progress', 0.0)
        
        # Safely count agents - try different methods for Mesa compatibility
        agents_placed = 0
        try:
            if hasattr(test_model, 'schedule') and hasattr(test_model.schedule, 'agents'):
                agents_placed = len(test_model.schedule.agents)
            elif hasattr(test_model, 'person_agents'):
                agents_placed = len(test_model.person_agents) + len(test_model.staff_agents) + len(test_model.hazard_agents)
            else:
                agents_placed = stats.get('total_person_agents', 0) + stats.get('total_staff_agents', 0) + stats.get('total_hazard_agents', 0)
        except:
            agents_placed = num_agents  # Fallback to input parameter
        
        return jsonify({
            'status': 'success',
            'message': 'Model test successful',
            'test_results': {
                'agents_placed': agents_placed,
                'evacuated_count': evacuated,
                'evacuation_progress': progress,
                'model_running': test_model.running
            }
        })
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Model test failed: {str(e)}'
        })

@app.route('/api/export-data', methods=['POST'])
def export_data():
    """Export simulation data to CSV."""
    global simulation_model, simulation_data
    
    if not simulation_model:
        return jsonify({'status': 'error', 'message': 'No simulation data available'})
    
    try:
        # Create CSV data
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow(['Step', 'Total Agents', 'Evacuated Agents', 'Remaining Agents', 'Evacuation Progress', 'Timestamp'])
        
        # Write current simulation data
        writer.writerow([
            simulation_data['current_step'],
            simulation_data['total_agents'],
            simulation_data['evacuated_agents'],
            simulation_data['total_agents'] - simulation_data['evacuated_agents'],
            f"{simulation_data['evacuation_progress']:.2f}",
            datetime.now().isoformat()
        ])
        
        # Prepare response
        output.seek(0)
        csv_data = output.getvalue()
        
        # Create response with CSV file
        response = app.response_class(
            response=csv_data,
            status=200,
            mimetype='text/csv'
        )
        response.headers['Content-Disposition'] = f'attachment; filename=evacuation_data_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'
        
        return response
        
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)})

def create_initial_model(params):
    """Create a simulation model with the given parameters without starting it"""
    global simulation_model, current_simulation_params
    
    try:
        # Add the project root to Python path
        import sys
        import os
        sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        
        from app.model import StadiumEvacuationModel
        
        # Update current parameters
        current_simulation_params.update(params)
        
        # Create the model with parameters
        simulation_model = StadiumEvacuationModel(
            num_agents=current_simulation_params['num_agents'],
            stadium_width=current_simulation_params['grid_width'],
            stadium_height=current_simulation_params['grid_height'],
            num_staff=current_simulation_params.get('num_staff', 20),
            num_hazards=current_simulation_params.get('num_hazards', 5),
            base_speed=current_simulation_params.get('base_speed', 1.0),
            reaction_delay=current_simulation_params.get('reaction_delay', 10),
            panic_threshold=current_simulation_params.get('panic_threshold', 0.7)
        )
        
        # Immediately stop the simulation so agents don't start evacuating
        simulation_model.running = False
        simulation_model.alarm_triggered = False
        
        # Reset all agents to initial state
        for agent in simulation_model.person_agents:
            if hasattr(agent, 'status'):
                agent.status = "waiting"  # Set to waiting instead of reacting
                if hasattr(agent, 'evacuation_start_tick'):
                    agent.evacuation_start_tick = None
        
        # Update simulation data with initial state
        stats = simulation_model.get_simulation_statistics()
        simulation_data.update({
            'status': 'stopped',
            'current_step': 0,
            'total_agents': stats.get('total_person_agents', 0),  # Use total_person_agents instead of total_agents
            'evacuated_agents': 0,
            'evacuation_progress': 0.0,
            'simulation_complete': False
        })
        
        print(f"Initial model created with {current_simulation_params['num_agents']} agents")
        print(f"Agents created: {len(simulation_model.person_agents)} person, {len(simulation_model.staff_agents)} staff, {len(simulation_model.hazard_agents)} hazard")
        print(f"Model running: {simulation_model.running}, Alarm triggered: {simulation_model.alarm_triggered}")
        return True
        
    except Exception as e:
        print(f"Failed to create initial model: {e}")
        import traceback
        traceback.print_exc()
        simulation_model = None
        return False

def run_simulation(model):
    """Background thread to run the simulation model."""
    global simulation_running, simulation_data
    
    try:
        simulation_running = True
        step_count = 0
        max_steps = 1000  # Prevent infinite loops
        
        while simulation_running and step_count < max_steps:
            if not model.running:
                simulation_data['simulation_complete'] = True
                simulation_data['status'] = 'completed'
                break
            
            # Run one step
            model.step()
            step_count += 1
            
            # Update simulation data
            try:
                stats = model.get_simulation_statistics()
                simulation_data['current_step'] = step_count
                simulation_data['evacuated_agents'] = stats.get('evacuated_agents', 0)
                simulation_data['total_agents'] = stats.get('total_person_agents', 0)  # Use total_person_agents
                simulation_data['evacuation_progress'] = stats.get('evacuation_progress', 0.0)
            except:
                pass
            
            # Small delay to prevent overwhelming the system
            time.sleep(0.1)
        
        simulation_running = False
        if not simulation_data['simulation_complete']:
            simulation_data['status'] = 'stopped'
        
    except Exception as e:
        simulation_running = False
        simulation_data['status'] = 'error'
        print(f"Simulation error: {e}")

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)


