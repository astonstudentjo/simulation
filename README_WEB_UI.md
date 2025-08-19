# 🏟️ Stadium Evacuation Simulation - Web Interface

This document describes how to use the web-based interface for the Stadium Evacuation Simulation project.


## 🚀 Quick Start

### Flask Web Interface (Recommended)

1. **Start the Flask web server**:
   ```bash
   python run_flask.py
   ```

2. **Open your browser** and navigate to:
   ```
   http://localhost:5000
   ```

3. **Use the web interface** to:
   - Test the model
   - Configure parameters
   - Launch the simulation


## 🎮 Using the Web Interface

### 1. Parameter Configuration

The web interface allows you to adjust:

- **Number of Agents**: 10-500 people in the simulation
- **Grid Dimensions**: 20x20 to 100x100 grid size
- **Number of Exits**: 1-10 exit points
- **Obstacle Density**: 0-30% of grid cells as obstacles
- **Panic Factor**: 0-1 influence on evacuation behavior


## 🔧 Configuration

### Flask Server Settings

- **Port**: 5000 (configurable in `app/flask_server.py`)
- **Host**: 0.0.0.0 (accessible from any network interface)
- **Debug Mode**: Disabled for production

### Agent Behavior

- **Evacuation Strategy**: Shortest path to nearest exit
- **Panic Factor**: Influences movement randomness
- **Obstacle Avoidance**: Agents navigate around obstacles

### Visualization

- **Grid Display**: Real-time agent positions
- **Charts**: Evacuation progress and timing
- **Statistics**: Live updates of evacuation status


## 🎯 Requirements

- Python 3.8+
- Mesa 3.2.0+
- Flask 3.0+
- Modern web browser with JavaScript enabled
