# NetLogo Parity Model for Stadium Evacuation Simulation

## Overview

This NetLogo model provides a parity implementation of the Mesa-based stadium evacuation simulation. It serves as a validation tool and academic comparison model, implementing the same core parameters and behaviors as the Python implementation.

## Features

### Core Functionality
- **Multi-state agent behavior**: seated → reacting → evacuating → panicked → exited
- **Realistic evacuation dynamics**: reaction delays, panic simulation, group cohesion
- **Exit capacity management**: Queue-based exit processing with configurable throughput
- **Hazard avoidance**: Agents avoid smoke/fire zones during evacuation
- **Pathfinding**: Direct movement toward exits with obstacle avoidance

### Agent Types
- **Person Agents**: Spectators with realistic evacuation behavior
- **Hazard Zones**: Areas that affect movement and trigger panic

### Stadium Layout
- **Configurable grid**: Adjustable width and height
- **Cell types**: seats, aisles, walls, exits, hazards
- **Speed penalties**: Different movement costs for different cell types

## How to Run

### Prerequisites
- NetLogo 6.3.0 or later


### Setup Instructions
1. Open `StadiumEvacuation.nlogo` in NetLogo
2. Adjust parameters in the interface (optional)
3. Click "Setup" to initialize the simulation
4. Click "Go" to start the evacuation

### Interface Controls
- **Setup**: Initialize the simulation with current parameters
- **Go**: Start/stop the evacuation simulation
- **Export CSV**: Save current statistics to CSV file

## Parameters

### Simulation Configuration
- `num-agents`: Number of spectators (default: 100)
- `grid-width`: Stadium width in cells (default: 50)
- `grid-height`: Stadium height in cells (default: 50)
- `num-exits`: Number of available exits (default: 4)
- `obstacle-density`: Density of obstacles (default: 0.1)
- `panic-factor`: Panic influence factor (default: 0.5)

### Agent Behavior
- `tick-limit`: Maximum simulation ticks (default: 2000)
- `reaction-time-min`: Minimum reaction delay (default: 5)
- `reaction-time-max`: Maximum reaction delay (default: 60)
- `base-speed-mean`: Mean walking speed (default: 1.0)
- `base-speed-sd`: Walking speed standard deviation (default: 0.2)
- `panic-prob`: Probability of panic per tick (default: 0.15)
- `panic-boost`: Speed change when panicked (default: 0.5)
- `exit-capacity`: Agents per tick per exit (default: 12)
- `alarm-delay-ticks`: Delay before alarm triggers (default: 0)

## Output and Analysis

### Real-time Statistics
- **Total Agents**: Current number of agents in stadium
- **Evacuated Agents**: Number of successfully evacuated agents
- **Panicked Agents**: Number of currently panicked agents
- **Mean Exit Time**: Average time for agents to evacuate

### CSV Export
The model can export results to CSV format with columns:
- Tick
- Total_Agents
- Evacuated_Agents
- Panicked_Agents
- Mean_Exit_Time

### Visual Indicators
- **Blue agents**: Normal evacuating agents
- **Orange agents**: Panicked agents
- **Green agents**: Successfully exited agents
- **Green patches**: Exit locations
- **Red patches**: Hazard zones
- **Gray patches**: Seats
- **White patches**: Aisles
- **Black patches**: Walls



## Troubleshooting

### Common Issues
- **Agents not moving**: Check if alarm is triggered
- **No exits visible**: Verify grid dimensions and exit count
- **Performance issues**: Reduce agent count or grid size

### Debugging Tips
- Use `print` statements in the Command Center
- Monitor agent status with `ask turtles [print status]`
- Check exit positions with `ask patches with [cell-type = "exit"] [print self]`

