"""
Stadium Evacuation Simulation Model.

This module implements the main Mesa model for simulating stadium evacuation
scenarios with configurable parameters and multiple agent types.

WHAT THIS FILE DOES:
- Creates the main simulation environment (the stadium)
- Manages all agents (people, staff, hazards) during the simulation
- Controls the simulation step-by-step progression
- Collects data about what happens during evacuation
- Handles the grid layout and movement rules


"""

import random
import math
import numpy as np
import networkx as nx
from typing import List, Tuple, Dict, Any, Optional
from mesa import Model, Agent
from mesa.space import MultiGrid
from mesa.datacollection import DataCollector

from app.agents import PersonAgent, StaffAgent, HazardAgent
from app.utils import load_config, load_stadium_layout, calculate_distance, get_exit_positions
from app.pathfinding import PathFinder
from app.metrics import MetricsCollector

class StadiumEvacuationModel(Model):
    """
    Advanced Stadium Evacuation Simulation Model.
    
    This is the main class that runs the entire evacuation simulation.
    
    WHAT IT DOES:
    - Creates a virtual stadium with seats, aisles, and exits
    - Places people in the stadium and staff members to help
    - Simulates an emergency alarm that triggers evacuation
    - Manages how people move toward exits while avoiding hazards
    - Tracks how long it takes everyone to evacuate
    
    FOR BEGINNERS:
    - This class is like the "game engine" for the simulation
    - It creates the stadium, places people, and runs the evacuation
    - You can customize how many people, how big the stadium is, etc.
    - It keeps track of everything that happens during the simulation
    
    HOW TO USE:
    1. Create a model: model = StadiumEvacuationModel(num_agents=50)
    2. Start evacuation: model._trigger_alarm()
    3. Run steps: model.step() (do this repeatedly)
    4. Check progress: model.get_evacuation_progress()
    
    EXAMPLE:
    # Create a small simulation with 50 people
    model = StadiumEvacuationModel(
        num_agents=50,           # 50 people in the stadium
        stadium_width=30,        # 30 cells wide
        stadium_height=20,       # 20 cells tall
        num_exits=3              # 3 exit doors
    )
    
    # Start the evacuation
    model._trigger_alarm()
    
    # Run the simulation step by step
    for i in range(100):
        model.step()
        if not model.running:
            break
    """
    
    def __init__(self, **kwargs):
        """
        Initialize the stadium evacuation model.
        
        WHAT THIS DOES:
        - Sets up the stadium size and layout
        - Creates the grid where agents will move
        - Sets initial parameters (number of people, staff, etc.)
        - Prepares exits and hazard areas
        
        PARAMETERS (all optional):
        - num_agents: How many people to simulate (default: 100)
        - stadium_width: Stadium width in grid cells (default: 60)
        - stadium_height: Stadium height in grid cells (default: 50)
        - num_staff: How many staff members to help (default: 20)
        - num_hazards: How many hazard zones to create (default: 5)
        - base_speed: How fast people move (default: 1.0)
        - reaction_delay: How long before people start moving (default: 10)
        - panic_threshold: When people start panicking (default: 0.7)
        
        FOR BEGINNERS:
        - This function runs automatically when you create a new model
        - It's like setting up a new board game before you start playing
        - You can change the parameters to make the simulation easier or harder
        """
        super().__init__()
        
        # Load stadium layout first to determine correct dimensions
        self.stadium_layout = load_stadium_layout("configs/stadium_layout.csv")
        
        # Determine grid dimensions from stadium layout
        if self.stadium_layout:
            coords = list(self.stadium_layout.keys())
            x_coords = [x for x, y in coords]
            y_coords = [y for x, y in coords]
            self.stadium_width = max(x_coords) + 1
            self.stadium_height = max(y_coords) + 1
            print(f"Using stadium layout dimensions: {self.stadium_width} x {self.stadium_height}")
        else:
            # Fallback to passed parameters if no layout
            self.stadium_width = kwargs.get('stadium_width', 60)  # Updated default
            self.stadium_height = kwargs.get('stadium_height', 50)  # Updated default
            print(f"Using fallback dimensions: {self.stadium_width} x {self.stadium_height}")
        
        # Override with any explicitly passed dimensions
        if 'stadium_width' in kwargs:
            self.stadium_width = kwargs['stadium_width']
        if 'stadium_height' in kwargs:
            self.stadium_height = kwargs['stadium_height']
        
        # Other parameters
        self.num_agents = kwargs.get('num_agents', 100)  # Default for 100 spectators
        self.num_staff = kwargs.get('num_staff', 20)  # Staff for medium crowd
        self.num_hazards = kwargs.get('num_hazards', 5)  # Hazards for medium area
        self.base_speed = kwargs.get('base_speed', 1.0)
        self.reaction_delay = kwargs.get('reaction_delay', 10)
        self.panic_threshold = kwargs.get('panic_threshold', 0.7)
        self.step_count = 0
        self.running = True
        
        # Initialize Mesa components
        # Note: Mesa MultiGrid expects (width, height) order
        self.grid = MultiGrid(self.stadium_width, self.stadium_height, True)
        
        # Create exits with capacity management
        self.exits = self._create_exits()
        self.exit_capacities = self._create_exit_capacities()
        self.exit_queues = {exit_pos: [] for exit_pos in self.exits}
        
        # Initialize pathfinding
        self.pathfinder = PathFinder(self.stadium_layout)
        
        # Initialize metrics collection
        self.metrics = MetricsCollector()
        self.metrics.start_run()
        
        # Initialize Mesa datacollector
        self.datacollector = DataCollector(
            model_reporters={
                "Total_Agents": lambda m: len(self.person_agents),
                "Evacuated_Agents": lambda m: len([a for a in self.person_agents if a.status == "exited"]),
                "Remaining_Agents": lambda m: len([a for a in self.person_agents if a.status != "exited"]),
                "Step_Count": lambda m: self.step_count
            }
        )
        
        # Create agents and environment
        self.person_agents = []
        self.staff_agents = []
        self.hazard_agents = []
        
        self._create_agents()
        self._create_staff()
        self._create_hazards()
        
        # Trigger evacuation alarm
        self.alarm_triggered = False
        self._trigger_alarm()
        
        print(f"Stadium Evacuation Model initialized:")
        print(f"  Grid: {self.grid.width} x {self.grid.height}")
        print(f"  Agents: {len(self.person_agents)}")
        print(f"  Staff: {len(self.staff_agents)}")
        print(f"  Hazards: {len(self.hazard_agents)}")
        print(f"  Exits: {len(self.exits)}")
    
    # Data collection is now set up in __init__
    
    # Test method removed - not needed
    
    def _safe_count_agents(self, agent_type):
        """Safely count agents of a specific type."""
        try:
            if agent_type == PersonAgent:
                count = len(self.person_agents)
            elif agent_type == StaffAgent:
                count = len(self.staff_agents)
            elif agent_type == HazardAgent:
                count = len(self.hazard_agents)
            else:
                count = 0
            return max(0, count)  # Ensure non-negative
        except Exception:
            return 0
    
    def _safe_count_evacuated_agents(self):
        """Safely count evacuated agents."""
        try:
            count = len([a for a in self.person_agents 
                        if hasattr(a, 'status') and 
                        a.status == "exited"])
            return max(0, count)  # Ensure non-negative
        except Exception:
            return 0
    
    def _debug_data_collection(self):
        """Debug method to track data collection."""
        try:
            if hasattr(self, 'datacollector'):
                model_data = self.datacollector.get_model_vars_dataframe()
                if not model_data.empty:
                    latest = model_data.iloc[-1]
                    print(f"Step {self.step_count} - Data collected successfully:")
                    
                    # Print all available columns and their values
                    for col in model_data.columns:
                        try:
                            val = latest[col]
                            print(f"  {col}: {val} (type: {type(val)})")
                        except (KeyError, IndexError):
                            print(f"  {col}: Error accessing value")
                    
                    # Also check agent counts directly
                    person_agents = self.person_agents
                    evacuated_agents = [a for a in person_agents if hasattr(a, 'status') and a.status == "exited"]
                    print(f"  Direct count - Person agents: {len(person_agents)}, Evacuated: {len(evacuated_agents)}")
                else:
                    print(f"Step {self.step_count} - No data collected yet")
                    
            else:
                print(f"Step {self.step_count} - No datacollector found")
        except Exception as e:
            print(f"Step {self.step_count} - Debug error: {e}")
            import traceback
            traceback.print_exc()
    
    def _safe_panic_rate_calculation(self):
        """Safely calculate panic rate without division by zero errors."""
        try:
            person_agents = self.person_agents
            if not person_agents:
                return 0.0
            
            panicked_agents = [a for a in person_agents if hasattr(a, 'is_panicked') and a.is_panicked]
            panic_rate = len(panicked_agents) / len(person_agents)
            
            # Ensure the result is a valid number
            if math.isnan(panic_rate) or math.isinf(panic_rate):
                return 0.0
                
            return float(panic_rate)
        except Exception as e:
            print(f"Warning: Error calculating panic rate: {e}")
            return 0.0
    
    def validate_agent_positions(self):
        """Validate that all agents have valid positions."""
        all_agents = self.person_agents + self.staff_agents + self.hazard_agents
        for agent in all_agents:
            if not hasattr(agent, 'position') or agent.position is None:
                print(f"Warning: Agent {agent.unique_id} has no position")
                continue
            
            try:
                x, y = agent.position
                if not (isinstance(x, (int, float)) and isinstance(y, (int, float))):
                    print(f"Warning: Agent {agent.unique_id} has invalid position type: {type(x)}, {type(y)}")
                    continue
                
                if math.isnan(x) or math.isnan(y) or math.isinf(x) or math.isinf(y):
                    print(f"Warning: Agent {agent.unique_id} has non-finite position: {x}, {y}")
                    continue
                    
            except (TypeError, ValueError) as e:
                print(f"Warning: Agent {agent.unique_id} position error: {e}")
                continue
    
    def _find_random_position(self):
        """Find a random accessible position in the stadium."""
        # Get all valid positions from the stadium layout
        valid_positions = []
        for pos, cell_data in self.stadium_layout.items():
            if cell_data.get('type') in ['concourse', 'seat', 'aisle']:  # Use all valid cell types for better distribution
                valid_positions.append(pos)
        
        if not valid_positions:
            print("Warning: No valid positions found in stadium layout")
            # Fallback to center position
            return (self.stadium_width // 2, self.stadium_height // 2)
        
        # Shuffle positions for better randomization
        import random
        random.shuffle(valid_positions)
        
        # Choose a random valid position
        return random.choice(valid_positions)
    
    def _is_valid_position(self, pos):
        """Check if a position is valid and accessible."""
        x, y = pos
        if not (0 <= x < self.stadium_width and 0 <= y < self.stadium_height):
            return False
        
        # Check if position exists in stadium layout
        if (x, y) in self.stadium_layout:
            cell_type = self.stadium_layout[(x, y)].get('type', 'seat')
            return cell_type in ['seat', 'concourse', 'aisle', 'exit']  # Allow these cell types
        
        # If position not in layout, it's not valid
        return False
    
    def _is_grid_position_valid(self, pos):
        """Check if a position is valid for the Mesa grid (x, y order)."""
        x, y = pos
        if not (0 <= x < self.grid.width and 0 <= y < self.grid.height):
            return False
        return True
    
    def _setup_stadium_layout(self):
        """Setup the stadium layout based on CSV configuration."""
        # This is a simplified layout setup
        # In a full implementation, you would load from CSV and mark walls/obstacles
        pass
    
    def _create_exits(self):
        """Create exit positions from the stadium layout."""
        # Use exits from the stadium layout instead of creating our own
        from app.utils import get_exit_positions
        exits = get_exit_positions(self.stadium_layout)
        
        # If no exits found in layout, create some default ones
        if not exits:
            print("Warning: No exits found in stadium layout, creating default exits")
            exits = []
            exits.append((0, self.stadium_height // 2))  # Left edge
            exits.append((self.stadium_width - 1, self.stadium_height // 2))  # Right edge
            exits.append((self.stadium_width // 2, 0))  # Top edge
            exits.append((self.stadium_width // 2, self.stadium_height - 1))  # Bottom edge
        
        print(f"Using {len(exits)} exits from stadium layout: {exits[:5]}...")
        return exits
    
    def _create_exit_capacities(self):
        """Create exit capacities based on the stadium layout."""
        capacities = {}
        for exit_pos in self.exits:
            if exit_pos in self.stadium_layout:
                # Use capacity from stadium layout if specified
                capacity = self.stadium_layout[exit_pos].get('capacity', 12)
                if capacity is None:
                    capacity = 12  # Default capacity
                capacities[exit_pos] = capacity
            else:
                # Fallback capacity
                capacities[exit_pos] = 12
        
        print(f"Exit capacities: {capacities}")
        return capacities
    
    def add_agent_to_exit_queue(self, agent, exit_pos):
        """Add an agent to an exit queue."""
        if exit_pos in self.exit_queues and agent not in self.exit_queues[exit_pos]:
            self.exit_queues[exit_pos].append(agent)
    
    def process_exit_queues(self):
        """Process exit queues and allow agents to exit based on capacity."""
        for exit_pos, queue in self.exit_queues.items():
            capacity = self.exit_capacities.get(exit_pos, 1)
            
            # Process agents in queue up to capacity
            agents_to_exit = queue[:capacity]
            for agent in agents_to_exit:
                if agent in queue:
                    queue.remove(agent)
                    self._process_agent_exit(agent, exit_pos)
    
    def _process_agent_exit(self, agent, exit_pos):
        """Process an agent successfully exiting the stadium."""
        if hasattr(agent, 'status'):
            agent.status = "exited"
            agent.exit_tick = self.step_count
        
        # Remove agent from grid
        if agent in self.grid.get_cell_list_contents([agent.position]):
            self.grid.remove_agent(agent)
        
        # Remove agent from person_agents list
        if agent in self.person_agents:
            self.person_agents.remove(agent)
        
        # Record exit statistics
        if hasattr(agent, 'start_tick') and agent.start_tick is not None:
            evacuation_time = self.step_count - agent.start_tick
            self.metrics.record_agent_exit(
                agent.unique_id,
                self.step_count,  # exit_tick
                agent.target_exit,  # exit_id
                evacuation_time,
                getattr(agent, 'is_panicked', False)
            )
    
    def _create_pathfinding_graph(self):
        """Create a pathfinding graph for the stadium."""
        # Create a simple grid graph
        G = nx.grid_2d_graph(self.stadium_width, self.stadium_height)
        return G
    
    def _check_evacuation_completion(self):
        """Check if evacuation is complete and handle stuck agents."""
        # Count agents in different states
        active_agents = [a for a in self.person_agents if a.status not in ["exited"]]
        evacuating_agents = [a for a in active_agents if a.status in ["evacuating", "panicked"]]
        
        # Check for stuck agents (agents that have been evacuating for too long)
        stuck_agents = []
        for agent in evacuating_agents:
            if hasattr(agent, 'evacuation_start_tick'):
                time_evacuating = self.step_count - agent.evacuation_start_tick
                # Reduce threshold and add more sophisticated stuck detection
                if time_evacuating > 50:  # Reduced from 100 to 50 steps
                    # Check if agent has moved recently
                    if hasattr(agent, 'last_move_tick'):
                        if self.step_count - agent.last_move_tick > 10:  # Stuck if no movement for 10 steps
                            stuck_agents.append(agent)
                    else:
                        stuck_agents.append(agent)
        
        # Help stuck agents
        if stuck_agents:
            print(f"Found {len(stuck_agents)} stuck agents, attempting to help...")
            for agent in stuck_agents:
                self._help_stuck_agent(agent)
        
        # Check if all agents have evacuated
        if len(active_agents) == 0:
            self.running = False
            print(f"All agents evacuated in {self.step_count} steps!")
            return True
        
        return False
    
    def _help_stuck_agent(self, agent):
        """Help a stuck agent by recalculating path and moving it closer to exit."""
        try:
            # Find the closest exit
            closest_exit = None
            min_distance = float('inf')
            
            for exit_pos in self.exits:
                distance = calculate_distance(agent.position, exit_pos)
                if distance < min_distance:
                    min_distance = distance
                    closest_exit = exit_pos
            
            if closest_exit:
                # Force agent to move towards exit
                agent.target_exit = closest_exit
                agent.path = None  # Clear current path
                agent.path_index = 0
                
                # Reset stuck agent flags
                if hasattr(agent, '_exit_search_attempted'):
                    delattr(agent, '_exit_search_attempted')
                if hasattr(agent, '_recalculation_count'):
                    delattr(agent, '_recalculation_count')
                
                # Recalculate path
                if hasattr(agent, '_calculate_path'):
                    agent._calculate_path()
                
                # If still no path, move agent closer to exit
                if not agent.path or len(agent.path) == 0:
                    # Move agent one step closer to exit
                    dx = closest_exit[0] - agent.position[0]
                    dy = closest_exit[1] - agent.position[1]
                    
                    if abs(dx) > abs(dy):
                        new_x = agent.position[0] + (1 if dx > 0 else -1)
                        new_y = agent.position[1]
                    else:
                        new_x = agent.position[0]
                        new_y = agent.position[1] + (1 if dy > 0 else -1)
                    
                    new_pos = (new_x, new_y)
                    if self._is_valid_position(new_pos):
                        # Remove from old position
                        self.grid.remove_agent(agent)
                        # Place at new position
                        agent.position = new_pos
                        self.grid.place_agent(agent, new_pos)
                        # Update last move tick
                        agent.last_move_tick = self.step_count
                        print(f"Helped stuck agent {agent.unique_id} move to {new_pos}")
                    else:
                        # If direct path blocked, try diagonal movement
                        diagonal_pos = (new_x, new_y)
                        if self._is_valid_position(diagonal_pos):
                            self.grid.remove_agent(agent)
                            agent.position = diagonal_pos
                            self.grid.place_agent(agent, diagonal_pos)
                            agent.last_move_tick = self.step_count
                            print(f"Helped stuck agent {agent.unique_id} move diagonally to {diagonal_pos}")
                
        except Exception as e:
            print(f"Error helping stuck agent {agent.unique_id}: {e}")
            # Last resort: teleport agent to exit
            try:
                self.grid.remove_agent(agent)
                agent.position = closest_exit
                self.grid.place_agent(agent, closest_exit)
                agent.status = "exited"
                agent.exit_tick = self.step_count
                print(f"Emergency teleport for stuck agent {agent.unique_id} to exit")
            except Exception as teleport_error:
                print(f"Failed to teleport agent {agent.unique_id}: {teleport_error}")
    
    def _create_agents(self):
        """Create person agents and place them in the stadium."""
        used_positions = set()  # Track used positions to avoid clustering
        
        for i in range(self.num_agents):
            # Find a random accessible position that hasn't been used
            attempts = 0
            max_attempts = 50
            
            while attempts < max_attempts:
                pos = self._find_random_position()
                
                if pos and self._is_grid_position_valid(pos) and pos not in used_positions:
                    agent = PersonAgent(self, pos, self.base_speed, self.reaction_delay)
                    self.grid.place_agent(agent, pos)
                    self.person_agents.append(agent)
                    used_positions.add(pos)  # Mark position as used
                    # Register agent with Mesa 3.x
                    self.register_agent(agent)
                    break
                else:
                    attempts += 1
                    if attempts >= max_attempts:
                        print(f"Warning: Could not place agent {i} after {max_attempts} attempts")
                        break
        
        print(f"Created {len(self.person_agents)} person agents")
    
    def _create_staff(self):
        """Create staff agents and place them in the stadium."""
        used_positions = set()  # Track used positions to avoid clustering
        
        for i in range(self.num_staff):
            attempts = 0
            max_attempts = 30
            
            while attempts < max_attempts:
                pos = self._find_random_position()
                if pos and self._is_grid_position_valid(pos) and pos not in used_positions:
                    staff = StaffAgent(self, pos, "guide")
                    self.grid.place_agent(staff, pos)
                    self.staff_agents.append(staff)
                    used_positions.add(pos)  # Mark position as used
                    # Register agent with Mesa 3.x
                    self.register_agent(staff)
                    break
                else:
                    attempts += 1
                    if attempts >= max_attempts:
                        print(f"Warning: Could not place staff {i} after {max_attempts} attempts")
                        break
        
        print(f"Created {len(self.staff_agents)} staff agents")
    
    def _create_hazards(self):
        """Create hazard agents and place them in the stadium."""
        used_positions = set()  # Track used positions to avoid clustering
        
        # Create some default hazards if none specified
        hazard_positions = [
            (self.stadium_width // 4, self.stadium_height // 4),
            (3 * self.stadium_width // 4, self.stadium_height // 4),
            (self.stadium_width // 2, 3 * self.stadium_height // 4)
        ]
        
        for i, pos in enumerate(hazard_positions[:self.num_hazards]):
            if self._is_grid_position_valid(pos) and pos not in used_positions:
                hazard = HazardAgent(self, pos, "smoke", 1.0, 5)
                self.grid.place_agent(hazard, pos)
                self.hazard_agents.append(hazard)
                used_positions.add(pos)  # Mark position as used
                # Register agent with Mesa 3.x
                self.register_agent(hazard)
        
        print(f"Created {len(self.hazard_agents)} hazard agents")
    
    def _trigger_alarm(self):
        """
        Trigger the evacuation alarm and start the simulation.
        
        WHAT IT DOES:
        - Sets the alarm_triggered flag to True
        - Starts the evacuation process for all agents
        - Initializes the simulation as running
        
        FOR BEGINNERS:
        - This is like sounding the fire alarm in a real building
        - It tells everyone to start evacuating
        - The simulation begins counting steps from this point
        """
        print("*** EVACUATION ALARM TRIGGERED! ***")
        self.alarm_triggered = True
        self.running = True
        
        # Set evacuation start time for all agents
        for agent in self.person_agents:
            if hasattr(agent, 'status'):
                agent.status = "reacting"  # Start in reacting state
                agent.evacuation_start_tick = self.step_count
                agent.start_tick = self.step_count
        
        print(f"Evacuation started for {len(self.person_agents)} agents")
        print(f"Simulation is now running: {self.running}")
    
    def step(self):
        """Execute one step of the simulation."""
        if not self.running:
            return
        
        try:
            # Call the traditional step method for each person agent
            # Use a copy of the list to avoid modification during iteration
            agents_to_step = self.person_agents.copy()
            for agent in agents_to_step:
                if hasattr(agent, 'step') and agent.status != "exited":
                    agent.step()

            # Process exit queues
            self.process_exit_queues()

            # Update step count
            self.step_count += 1

            # Check if evacuation is complete
            self._check_evacuation_completion()
            
            # Collect data for visualization
            self.datacollector.collect(self)
        
        except Exception as e:
            print(f"Error in step method: {e}")
            self._debug_data_collection()
    
    def _update_exits(self):
        """Update exit queues and handle congestion."""
        exit_positions = get_exit_positions(self.stadium_layout)
        
        for exit_pos in exit_positions:
            # Count agents at this exit
            agents_here = self.grid.get_cell_list_contents([exit_pos])
            person_agents = [a for a in agents_here if isinstance(a, PersonAgent)]
            
            # Update exit throughput
            if person_agents:
                self.metrics.record_exit_queue_change(exit_pos, len(person_agents))
    
    def _check_termination(self):
        """Check if simulation should terminate."""
        # Check if all agents have evacuated
        evacuated = [a for a in self.person_agents if a.status == "exited"]
        
        if len(evacuated) == len(self.person_agents):
            self.running = False
            print(f"All agents evacuated in {self.step_count} steps!")
            return
        
        # Check step limit
        if self.step_count >= self.config.get("tick_limit", 2000):
            self.running = False
            print(f"Simulation reached step limit: {self.step_count}")
            return
    
    def get_accessible_positions(self, agent, radius: int = 1) -> List[Tuple[int, int]]:
        """Get accessible positions within radius of agent."""
        accessible = []
        agent_pos = agent.position
        
        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                new_pos = (agent_pos[0] + dx, agent_pos[1] + dy)
                if self._is_valid_position(new_pos):
                    accessible.append(new_pos)
        
        return accessible
    
    def is_position_accessible(self, position: Tuple[int, int]) -> bool:
        """Check if a position is accessible for movement."""
        return self._is_valid_position(position)
    
    def _is_valid_position(self, pos: Tuple[int, int]) -> bool:
        """Check if position is valid within grid bounds."""
        x, y = pos
        return 0 <= x < self.grid.width and 0 <= y < self.grid.height
    
    def handle_agent_exit(self, agent):
        """Handle agent successfully exiting the stadium."""
        # In Mesa 3.x, agents are automatically tracked by model.agents
        # We just need to remove them from the grid
        if agent in self.grid.get_cell_list_contents([agent.position]):
            self.grid.remove_agent(agent)
        
        # Record evacuation time
        if hasattr(agent, 'evacuation_start_time'):
            evacuation_time = self.step_count - agent.evacuation_start_time
            # Note: metrics system would need to be updated for Mesa 3.x
            pass
    
    def get_available_exits(self):
        """Get all available exits."""
        return self.exits
    
    def get_all_exits(self):
        """Get all exits in the stadium."""
        return self.exits
    
    def record_agent_exit(self, agent_id: int, evacuation_time: int, was_panicked: bool):
        """Record agent exit statistics."""
        if hasattr(self, 'metrics'):
            self.metrics.record_agent_exit(agent_id, evacuation_time, was_panicked)
    
    def get_simulation_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive simulation statistics and performance metrics.
        
        This method provides real-time access to simulation state including:
        - Agent counts and status distributions
        - Evacuation progress and efficiency metrics
        - Hazard impact and environmental conditions
        - Staff performance and coordination metrics
        - Performance and optimization statistics
        
        Returns
        -------
        Dict[str, Any]
            Dictionary containing comprehensive simulation statistics.
        """
        # Get agent statistics
        person_agents = self.person_agents
        staff_agents = self.staff_agents
        hazard_agents = self.hazard_agents
        
        # Calculate evacuation progress
        evacuated_agents = [a for a in person_agents if a.status == "exited"]
        panicked_agents = [a for a in person_agents if a.status == "panicked"]
        
        # Calculate staff effectiveness
        total_agents_helped = sum(a.agents_helped for a in staff_agents)
        total_panic_reduced = sum(a.panic_reduced for a in staff_agents)
        
        # Calculate hazard statistics
        active_hazards = [h for h in hazard_agents if h.active]
        total_hazard_affected = sum(len(h.affected_positions) for h in active_hazards)
        
        # Compile comprehensive statistics
        stats = {
            # Simulation state
            "step_count": self.step_count,
            "running": self.running,
            "alarm_triggered": self.alarm_triggered,
            
            # Agent counts and status
            "total_person_agents": len(person_agents),
            "total_staff_agents": len(staff_agents),
            "total_hazard_agents": len(hazard_agents),
            "evacuated_agents": len(evacuated_agents),
            "remaining_agents": len(person_agents) - len(evacuated_agents),
            "panicked_agents": len(panicked_agents),
            
            # Evacuation progress
            "evacuation_progress": len(evacuated_agents) / max(len(person_agents), 1),
            "panic_rate": len(panicked_agents) / max(len(person_agents), 1),
            "evacuation_efficiency": len(evacuated_agents) / max(self.step_count, 1),
            
            # Staff performance
            "staff_effectiveness": {
                "total_agents_helped": total_agents_helped,
                "total_panic_reduced": total_panic_reduced,
                "average_help_per_staff": total_agents_helped / max(len(staff_agents), 1),
                "panic_reduction_rate": total_panic_reduced / max(len(panicked_agents), 1)
            },
            
            # Hazard impact
            "hazard_statistics": {
                "active_hazards": len(active_hazards),
                "total_affected_positions": total_hazard_affected,
                "hazard_types": list(set(h.hazard_type for h in active_hazards)),
                "average_hazard_intensity": sum(h.intensity for h in active_hazards) / max(len(active_hazards), 1)
            },
            
            # Performance metrics
            "performance_metrics": {
                "grid_dimensions": (self.grid.width, self.grid.height),
                "total_agents": len(self.person_agents) + len(self.staff_agents) + len(self.hazard_agents),
                "pathfinder_cache_size": 0,  # Simplified for Mesa 3.x
                "memory_usage_estimate": (len(self.person_agents) + len(self.staff_agents) + len(self.hazard_agents)) * 100  # Rough estimate in bytes
            }
        }
        
        return stats
    
    def get_agent_positions(self) -> Dict[str, List[Tuple[int, int]]]:
        """
        Get current positions of all agents by type.
        
        Returns
        -------
        Dict[str, List[Tuple[int, int]]]
            Dictionary mapping agent types to their positions.
        """
        positions = {
            "person_agents": [],
            "staff_agents": [],
            "hazard_agents": []
        }
        
        for agent in self.person_agents:
                positions["person_agents"].append(agent.position)
        for agent in self.staff_agents:
                positions["staff_agents"].append(agent.position)
        for agent in self.hazard_agents:
                positions["hazard_agents"].append(agent.position)
        
        return positions
    
    def get_congestion_map(self) -> Dict[Tuple[int, int], int]:
        """
        Get congestion map showing agent density across the stadium.
        
        Returns
        -------
        Dict[Tuple[int, int], int]
            Dictionary mapping positions to agent counts.
        """
        congestion = {}
        
        for x in range(self.grid.width):
            for y in range(self.grid.height):
                pos = (x, y)
                agents_here = self.grid.get_cell_list_contents([pos])
                person_agents = [a for a in agents_here if isinstance(a, PersonAgent)]
                congestion[pos] = len(person_agents)
        
        return congestion
    
    def get_grid_data(self) -> Dict:
        """
        Get current grid state for visualization.
        
        Returns
        -------
        Dict
            Dictionary containing grid dimensions and cell data.
        """
        try:
            print(f"Getting grid data for {self.grid.width}x{self.grid.height} grid...")
            grid_data = []
            
            # Only process cells that actually have agents to improve performance
            agent_positions = set()
            for agent in self.person_agents + self.staff_agents + self.hazard_agents:
                if hasattr(agent, 'position') and agent.position:
                    agent_positions.add(agent.position)
            
            print(f"Found {len(agent_positions)} agent positions")
            
            # Process only cells with agents and a few empty cells for context
            for x in range(self.grid.width):
                for y in range(self.grid.height):
                    pos = (x, y)
                    cell_agents = self.grid.get_cell_list_contents([pos])
                    
                    # Only include cells with agents or if they're near agents
                    if cell_agents or pos in agent_positions:
                        cell_data = {
                            'x': x,
                            'y': y,
                            'agents': []
                        }
                        
                        for agent in cell_agents:
                            portrayal = self._get_agent_portrayal(agent)
                            if portrayal:
                                cell_data['agents'].append(portrayal)
                        
                        grid_data.append(cell_data)
            
            print(f"Generated grid data with {len(grid_data)} cells")
            return {
                'width': self.grid.width,
                'height': self.grid.height,
                'grid': grid_data
            }
        except Exception as e:
            print(f"Error getting grid data: {e}")
            import traceback
            traceback.print_exc()
            return {
                'width': 0,
                'height': 0,
                'grid': [],
                'error': str(e)
            }
    
    def _get_agent_portrayal(self, agent) -> Dict:
        """
        Get visual representation of an agent for the web interface.
        
        Parameters
        ----------
        agent : Agent
            The agent to portray.
            
        Returns
        -------
        Dict
            Dictionary containing visual properties of the agent.
        """
        try:
            if hasattr(agent, 'unique_id'):
                if isinstance(agent, PersonAgent):
                    if agent.status == "exited":
                        return None  # Don't show exited agents
                    elif agent.status == "panicked":
                        return {
                            'text': 'P',  # Changed from 😱 to P for panicked
                            'Color': '#ff0000',
                            'type': 'person_panicked'
                        }
                    elif agent.status == "evacuating":
                        return {
                            'text': 'A',  # Changed from 👤 to A for agent
                            'Color': '#0000ff',
                            'type': 'person_evacuating'
                        }
                    else:
                        return {
                            'text': 'A',  # Changed from 👤 to A for agent
                            'Color': '#00ff00',
                            'type': 'person'
                        }
                elif isinstance(agent, StaffAgent):
                    return {
                        'text': 'S',  # Changed from 👷 to S for staff
                        'Color': '#ffff00',
                        'type': 'staff'
                    }
                elif isinstance(agent, HazardAgent):
                    if agent.active:
                        return {
                            'text': 'H',  # Changed from 🔥 to H for hazard
                            'Color': '#ff6600',
                            'type': 'hazard'
                        }
                    else:
                        return None
                else:
                    return {
                        'text': '?',
                        'Color': '#cccccc',
                        'type': 'unknown'
                    }
            return None
        except Exception as e:
            print(f"Error portraying agent: {e}")
            return None

    def reset(self):
        """
        Reset the simulation to its initial state.
        
        WHAT IT DOES:
        - Clears all agents from the grid
        - Resets step count and running state
        - Recreates all agents in their initial positions
        - Resets all agent states and statistics
        
        FOR BEGINNERS:
        - This is like pressing a "restart" button
        - It puts everything back to the beginning
        - Useful for running multiple simulations with different parameters
        """
        try:
            print("Resetting simulation...")
            
            # Clear the grid
            self.grid.clear()
            
            # Reset simulation state
            self.step_count = 0
            self.running = True
            self.alarm_triggered = False
            
            # Clear agent lists
            self.person_agents.clear()
            self.staff_agents.clear()
            self.hazard_agents.clear()
            
            # Reset metrics
            if hasattr(self, 'metrics'):
                self.metrics.reset()
            
            # Recreate all agents
            self._create_agents()
            
            # Place agents on the grid
            self._place_agents_on_grid()
            
            print("Simulation reset completed successfully")
            
        except Exception as e:
            print(f"Error resetting simulation: {e}")
            # Try to recover by creating a minimal working state
            try:
                self.grid.clear()
                self.person_agents = []
                self.staff_agents = []
                self.hazard_agents = []
                self.running = False
                print("Simulation reset to safe state after error")
            except Exception as recovery_error:
                print(f"Failed to recover from reset error: {recovery_error}")
    
    def _place_agents_on_grid(self):
        """Place all agents on the grid after reset."""
        try:
            # Place person agents
            for agent in self.person_agents:
                if agent.position and self._is_grid_position_valid(agent.position):
                    self.grid.place_agent(agent, agent.position)
            
            # Place staff agents
            for agent in self.staff_agents:
                if agent.position and self._is_grid_position_valid(agent.position):
                    self.grid.place_agent(agent, agent.position)
            
            # Place hazard agents
            for agent in self.hazard_agents:
                if agent.position and self._is_grid_position_valid(agent.position):
                    self.grid.place_agent(agent, agent.position)
                    
        except Exception as e:
            print(f"Error placing agents on grid: {e}")
