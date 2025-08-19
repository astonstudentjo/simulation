# 🏟️ Stadium Evacuation Simulation

A comprehensive agent-based simulation that models how people evacuate from a stadium during emergencies. This project demonstrates real-world evacuation scenarios with realistic human behavior patterns.

## 🌟 What This Project Does

This simulation models a stadium evacuation where:
- **People (Agents)** start seated in the stadium
- **Emergency alarm** triggers evacuation
- **Staff members** help guide people to exits
- **Hazards** can block certain paths
- **Realistic behavior** includes panic, crowd density, and pathfinding

## 🚀 Quick Start (Windows Users)


### Option 2: Manual Setup
1. **Install Python 3.8+** from [python.org](https://python.org)
2. **Open Command Prompt** in this folder
3. **Create virtual environment**:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```
4. **Install requirements**:
   ```bash
   pip install -r requirements.txt
   ```
5. **Run the simulation**:
   ```bash
   python run_flask.py
   ```

## 🌐 How to Use the Web Interface

### Starting the Simulation
1. **Run** `python run_flask.py`
2. **Open your browser** to `http://localhost:5000`
3. **Configure parameters**:
   - Number of people (agents)
   - Stadium size
   - Number of exits
   - Obstacle density
   - Panic threshold

### Controlling the Simulation
- **Start Simulation**: Click "Start Simulation" to begin
- **Monitor Progress**: Watch real-time statistics
- **Export Data**: Download CSV files with evacuation data
- **Reset**: Start over with new parameters

### Understanding the Display
- **Green circles (E)**: Successfully evacuated people
- **Blue circles (P)**: People currently evacuating
- **Red circles (P)**: Panicked people
- **Yellow circles (P)**: People reacting to alarm
- **Orange squares (S)**: Staff members
- **Red rectangles (H)**: Hazard zones

## 🔧 Advanced Usage

### Command Line Options
```bash
# Run Flask web interface
python run_flask.py

# Or use the startup script
python start_simulation.py
```



### Data Export
- **CSV Files**: Download evacuation data for analysis
- **Real-time Stats**: Monitor progress as simulation runs
- **Agent Paths**: See individual evacuation routes


## 🎯 Key Features


### Getting Help
1. **Check console output** for error messages
2. **Verify Python version** (3.8+ required)
3. **Ensure virtual environment** is activated
4. **Check firewall settings** if web interface doesn't load

## 📚 Learning Resources


