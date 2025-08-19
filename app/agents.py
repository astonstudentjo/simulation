"""
Agent classes for the Stadium Evacuation Simulation.

This module defines the different types of agents that interact in the simulation:
- PersonAgent: Individual spectators evacuating the stadium
- StaffAgent: Stadium staff who can guide evacuation
- HazardAgent: Hazards like smoke or fire that affect movement
"""

import random
import math
from typing import Tuple, List, Optional, Dict, Any
from mesa import Agent
from app.pathfinding import PathFinder
from app.utils import calculate_distance

class PersonAgent(Agent):
    """
    Advanced Person Agent representing a realistic spectator in the stadium.
    
    This agent implements sophisticated evacuation behavior including:
    - Multi-state behavior management (seated → reacting → evacuating → exited)
    - Dynamic panic simulation with realistic triggers and recovery
    - Group cohesion and social influence effects
    - Adaptive pathfinding with hazard avoidance
    - Realistic movement patterns and speed variations
    - Memory of previous paths and exit preferences
    - Stress accumulation and panic threshold management
    - Environmental awareness and adaptive decision making
    
    States:
    - seated: Initial state, waiting for evacuation signal
    - reacting: Processing evacuation signal with delay
    - evacuating: Actively moving toward exit
    - panicked: Emergency behavior with modified movement
    - exited: Successfully evacuated from stadium
    
    Behavioral Features:
    - Reaction delays based on individual characteristics
    - Panic triggers from hazards, congestion, and social influence
    - Group cohesion affecting movement and exit choice
    - Familiar exit preference for regular attendees
    - Adaptive speed based on conditions and panic state
    """
    
    def __init__(self, model, position: Tuple[int, int], 
                 base_speed: float, reaction_delay: int, group_id: int = None,
                 familiar_exit: Tuple[int, int] = None, panic_enabled: bool = True,
                 stress_tolerance: float = 0.7, social_influence: float = 0.3):
        """
        Initialize an advanced person agent with sophisticated behavior parameters.
        
        Parameters
        ----------
        model : MesaModel
            Reference to the simulation model.
        position : Tuple[int, int]
            Initial position (x, y) in the stadium.
        base_speed : float
            Base walking speed in cells per tick.
        reaction_delay : int
            Number of ticks to wait after alarm before starting evacuation.
        group_id : int, optional
            Group identifier for family/friend cohesion.
        familiar_exit : Tuple[int, int], optional
            Exit the agent is familiar with (affects exit choice).
        panic_enabled : bool
            Whether the agent can panic during evacuation.
        stress_tolerance : float
            Individual stress tolerance (0.0-1.0, higher = more resistant to panic).
        social_influence : float
            How much the agent is influenced by nearby panicked agents (0.0-1.0).
        """
        super().__init__(model)  # Mesa 3.x: auto-assigns unique_id
        
        # Position and movement
        self.position = position
        self.base_speed = base_speed
        self.current_speed = base_speed
        
        # State management
        self.status = "seated"  # seated, reacting, evacuating, panicked, exited
        self.reaction_delay = reaction_delay
        self.panic_enabled = panic_enabled
        self.is_panicked = False
        
        # Pathfinding
        self.target_exit = None
        self.path = []
        self.path_index = 0
        
        # Group behavior
        self.group_id = group_id
        self.familiar_exit = familiar_exit
        self.group_leader = None
        
        # Statistics
        self.start_tick = None
        self.exit_tick = None
        self.total_distance = 0.0
        
        # Panic behavior
        self.panic_probability = 0.15
        self.panic_boost = 0.5
        self.last_panic_check = 0
        
        # Advanced behavioral parameters
        self.stress_tolerance = stress_tolerance
        self.social_influence = social_influence
        self.stress_level = 0.0  # Accumulated stress over time
        self.panic_threshold = 1.0 - stress_tolerance  # Stress level that triggers panic
        
        # Memory and learning
        self.path_history = []  # Remember previous paths
        self.exit_preferences = {}  # Track exit success rates
        self.congestion_memory = {}  # Remember congested areas
        
        # Environmental awareness
        self.last_hazard_check = 0
        self.hazard_awareness = 0.0  # How aware the agent is of nearby hazards
        
    def step(self) -> None:
        """
        Execute one step of agent behavior.
        
        This method is called by the Mesa scheduler each tick and implements
        the agent's decision-making logic.
        """
        if self.status == "exited":
            return
        
        # Handle alarm delay
        if self.status == "seated":
            self._handle_seated_state()
        elif self.status == "reacting":
            self._handle_reacting_state()
        elif self.status == "evacuating":
            self._handle_evacuating_state()
        elif self.status == "panicked":
            self._handle_panicked_state()
        
        # Check if we should exit after state changes
        if self.status in ["evacuating", "panicked"] and self._should_exit():
            self._exit_stadium()
    
    def compute(self):
        """Compute next state without committing changes (Mesa 3.x staged activation)."""
        # Store current state for potential rollback
        self._previous_position = self.position
        self._previous_status = self.status
        
        # Calculate next position and status
        self._calculate_next_state()
    
    def advance(self):
        """Commit the computed state changes (Mesa 3.x staged activation)."""
        # Move to the grid position
        if hasattr(self, '_next_position') and self._next_position:
            # Only move if the new position is different
            if self._next_position != self.position:
                self.model.grid.move_agent(self, self._next_position)
                self.position = self._next_position
            self._next_position = None
        
        # Update status
        if hasattr(self, '_next_status') and self._next_status:
            self.status = self._next_status
            self._next_status = None
        
        # Check if we should exit after moving
        if self.status in ["evacuating", "panicked"] and self._should_exit():
            self._exit_stadium()
    
    def _calculate_next_state(self):
        """Calculate the next state without committing changes."""
        if self.status == 'exited':
            return
        
        # Calculate next position
        if self.status == 'evacuating':
            self._next_position = self._calculate_evacuation_move()
        elif self.status == 'panicking':
            self._next_position = self._calculate_panic_move()
        else:
            self._next_position = self._calculate_normal_move()
        
        # Calculate next status
        self._next_status = self._calculate_next_status()
    
    def _calculate_next_status(self):
        """Calculate the next status without committing changes."""
        if self.status == 'exited':
            return 'exited'
        
        # Check if should start evacuation
        if self.status == 'seated' and self.model.alarm_triggered:
            if self.reaction_delay <= 0:
                return 'evacuating'
            else:
                return 'reacting'
        
        # Check if should panic
        if self.status in ['evacuating'] and self._should_panic():
            return 'panicked'
        
        # Check if should exit
        if self.status in ['evacuating', 'panicked'] and self._should_exit():
            return 'exited'
        
        return self.status
    
    def _handle_seated_state(self) -> None:
        """Handle behavior when agent is seated waiting for evacuation."""
        if self.model.alarm_triggered:
            if self.reaction_delay <= 0:
                self._start_evacuation()
            else:
                self.status = "reacting"
                self.reaction_delay -= 1
    
    def _handle_reacting_state(self) -> None:
        """Handle behavior during reaction delay period."""
        if self.reaction_delay <= 0:
            self._start_evacuation()
        else:
            self.reaction_delay -= 1
    
    def _handle_evacuating_state(self) -> None:
        """Handle behavior during active evacuation."""
        # Check for panic
        if self.panic_enabled and self._should_panic():
            self._trigger_panic()
            return
        
        # Follow path to exit
        if self.path and self.path_index < len(self.path):
            self._move_along_path()
        else:
            # Recalculate path if needed
            self._recalculate_path()
    
    def _handle_panicked_state(self) -> None:
        """Handle behavior when agent is panicked."""
        # Panic behavior: random movement with some path following
        if random.random() < 0.3:  # 30% chance to follow path
            if self.path and self.path_index < len(self.path):
                self._move_along_path()
        else:
            # Random movement
            self._random_movement()
        
        # Check if panic should end
        if random.random() < 0.1:  # 10% chance per tick
            self._end_panic()
    
    def _start_evacuation(self) -> None:
        """Start the evacuation process."""
        self.status = "evacuating"
        self.evacuation_start_tick = self.model.step_count
        print(f"Agent {self.unique_id} started evacuating at step {self.evacuation_start_tick}")
        
        # Choose target exit
        self._choose_target_exit()
        
        # Calculate initial path
        self._calculate_path()
    
    def _choose_target_exit(self) -> None:
        """Choose the target exit for evacuation."""
        available_exits = self.model.get_available_exits()
        
        if not available_exits:
            # Fallback to any exit
            available_exits = self.model.get_all_exits()
        
        # Group cohesion: follow group leader if in a group
        if self.group_id and self.group_leader and self.group_leader.target_exit:
            self.target_exit = self.group_leader.target_exit
            return
        
        if self.familiar_exit and self.familiar_exit in available_exits:
            # Use familiar exit if available
            self.target_exit = self.familiar_exit
        else:
            # Choose nearest available exit
            if hasattr(self.model, 'pathfinder') and self.model.pathfinder:
                self.target_exit = self.model.pathfinder.find_nearest_exit(
                    self.position, available_exits
                )
            else:
                # Fallback: choose first available exit
                self.target_exit = available_exits[0] if available_exits else None
    
    def _calculate_path(self) -> None:
        """Calculate path to target exit."""
        if not self.target_exit:
            return
        
        # Get hazards from the model
        hazards = getattr(self.model, 'hazard_agents', [])
        
        # Prevent infinite path calculation attempts
        if hasattr(self, '_path_attempts'):
            self._path_attempts += 1
            if self._path_attempts > 5:  # Max 5 path calculation attempts
                print(f"Agent {self.unique_id} failed to find path after {self._path_attempts} attempts")
                self.path = []
                self.path_index = 0
                return
        else:
            self._path_attempts = 1
        
        try:
            path_result = self.model.pathfinder.find_path(
                self.position, 
                self.target_exit,
                hazards
            )
            
            # Ensure path is always a list
            if path_result and isinstance(path_result, list) and len(path_result) > 0:
                self.path = path_result
                self.path_index = 0
                # Reset path attempts on success
                if hasattr(self, '_path_attempts'):
                    delattr(self, '_path_attempts')
            else:
                # No path found, try alternative exits (but only once)
                if not hasattr(self, '_exit_search_attempted'):
                    self._exit_search_attempted = True
                    self._find_alternative_exit()
                else:
                    # If we've already tried, just wait and clear path
                    self.path = []
                    self.path_index = 0
                    print(f"Agent {self.unique_id} cannot find path to any exit")
        except Exception as e:
            print(f"Error calculating path for agent {self.unique_id}: {e}")
            self.path = []
            self.path_index = 0
    
    def _recalculate_path(self) -> None:
        """Recalculate path if current path is invalid."""
        if not self.target_exit:
            return
        
        # Check if current path is still valid
        if (self.path and self.path_index < len(self.path) and 
            self._is_path_valid()):
            return
        
        # Prevent infinite recursion
        if hasattr(self, '_recalculation_count'):
            self._recalculation_count += 1
            if self._recalculation_count > 3:  # Max 3 recalculations
                return
        else:
            self._recalculation_count = 1
        
        # Recalculate path
        self._calculate_path()
    
    def _is_path_valid(self) -> bool:
        """Check if current path is still valid."""
        if not self.path:
            return False
        
        # Check if next position in path is accessible
        if self.path_index < len(self.path):
            next_pos = self.path[self.path_index]
            return self.model.is_position_accessible(next_pos)
        
        return True
    
    def _move_along_path(self) -> None:
        """Move along the calculated path."""
        # Safety check: ensure path is a list and path_index is valid
        if not isinstance(self.path, list) or not self.path or self.path_index >= len(self.path):
            return
        
        next_pos = self.path[self.path_index]
        
        # Check if next position is accessible
        if self.model.is_position_accessible(next_pos):
            # Move to next position
            old_pos = self.position
            self.model.grid.move_agent(self, next_pos)
            self.position = next_pos
            
            # Update statistics and movement tracking
            self.total_distance += calculate_distance(old_pos, self.position)
            self.path_index += 1
            self.last_move_tick = self.model.step_count
            
            # Check if reached exit
            if self.position == self.target_exit:
                self._exit_stadium()
        else:
            # Path blocked, recalculate
            self._recalculate_path()
    
    def _random_movement(self) -> None:
        """Move randomly when panicked."""
        # Get neighboring positions instead of agents
        x, y = self.position
        neighbor_positions = []
        
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                new_pos = (x + dx, y + dy)
                if self.model.is_position_accessible(new_pos):
                    neighbor_positions.append(new_pos)
        
        if neighbor_positions:
            # Choose random valid neighbor position
            target = random.choice(neighbor_positions)
            self.model.grid.move_agent(self, target)
            self.position = target
            # Update movement tracking
            self.last_move_tick = self.model.step_count
    
    def _calculate_evacuation_move(self):
        """Calculate the next position for evacuation movement."""
        if not hasattr(self, 'path') or not self.path:
            self._recalculate_path()
        
        if self.path and len(self.path) > 1:
            # Get next position in path
            next_pos = self.path[1]
            if self.model.is_position_accessible(next_pos):
                # Apply hazard avoidance
                safe_pos = self._avoid_hazards(next_pos)
                return safe_pos
        
        # If no path or path blocked, move toward exit directly
        if self.target_exit:
            dx = self.target_exit[0] - self.position[0]
            dy = self.target_exit[1] - self.position[1]
            
            # Move one step toward exit
            new_x = self.position[0] + (1 if dx > 0 else -1 if dx < 0 else 0)
            new_y = self.position[1] + (1 if dy > 0 else -1 if dy < 0 else 0)
            
            new_pos = (new_x, new_y)
            if self.model.is_position_accessible(new_pos):
                # Apply hazard avoidance
                safe_pos = self._avoid_hazards(new_pos)
                return safe_pos
        
        # Fallback to current position
        return self.position
    
    def _calculate_panic_move(self):
        """Calculate the next position for panic movement."""
        # Panic movement is more erratic
        return self._random_movement()
    
    def _calculate_normal_move(self):
        """Calculate the next position for normal movement."""
        # Minimal movement when not evacuating
        return self.position
    
    def _should_panic(self):
        """Determine if the agent should panic."""
        # Check proximity to hazards
        for agent in self.model.hazard_agents:
            if isinstance(agent, HazardAgent):
                distance = calculate_distance(self.position, agent.position)
                if distance <= agent.radius:
                    return True
        
        # Check crowd density
        nearby_agents = self.model.grid.get_neighbors(self.position, moore=True, include_center=False)
        if len(nearby_agents) > 8:  # High density threshold
            return random.random() < 0.1  # 10% chance to panic
        
        # Check stress level
        if hasattr(self, 'stress_level') and self.stress_level > self.model.panic_threshold:
            return True
        
        return False
    
    def _avoid_hazards(self, target_position: Tuple[int, int]) -> Tuple[int, int]:
        """Avoid hazards when moving to target position."""
        # Check if target position is near hazards
        for agent in self.model.agents:
            if isinstance(agent, HazardAgent):
                distance = calculate_distance(target_position, agent.position)
                if distance <= agent.radius:
                    # Find alternative position away from hazard
                    alternatives = self._find_safe_alternatives(target_position, agent.position)
                    if alternatives:
                        return random.choice(alternatives)
        
        return target_position
    
    def _find_safe_alternatives(self, target_pos: Tuple[int, int], hazard_pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Find safe alternative positions away from hazards."""
        alternatives = []
        x, y = target_pos
        
        # Check positions in a 3x3 grid around target
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                
                new_pos = (x + dx, y + dy)
                if (self.model.is_position_accessible(new_pos) and 
                    calculate_distance(new_pos, hazard_pos) > 2):
                    alternatives.append(new_pos)
        
        return alternatives
    
    def _should_exit(self):
        """Determine if the agent should exit."""
        # Check if agent is at an exit
        for exit_pos in self.model.exits:
            if self.position == exit_pos:
                # Check exit capacity
                if hasattr(self.model, 'exit_queues') and exit_pos in self.model.exit_queues:
                    # Add to exit queue instead of exiting immediately
                    self.model.add_agent_to_exit_queue(self, exit_pos)
                    return False
                else:
                    # No queue system, exit immediately
                    return True
        
        # Check if agent is very close to an exit (within 2 cells)
        for exit_pos in self.model.exits:
            if calculate_distance(self.position, exit_pos) <= 2.0:
                # Agent is close to exit, should exit
                return True
        
        return False
    
    def _update_stress_level(self) -> None:
        """
        Update agent's stress level based on current environmental conditions.
        
        Stress accumulates from:
        - Proximity to hazards
        - Congestion and movement difficulties
        - Social influence from panicked agents
        - Time spent in evacuation
        """
        # Base stress from evacuation time
        if self.status in ["evacuating", "panicked"]:
            self.stress_level += 0.01  # Gradual stress increase
        
        # Stress from hazard proximity
        for hazard in self.model.hazard_agents:
            if hasattr(hazard, 'position'):
                hazard_pos = hazard.position
                hazard_radius = hazard.radius
            else:
                hazard_pos = (hazard['x'], hazard['y'])
                hazard_radius = hazard['radius']
            
            distance = calculate_distance(self.position, hazard_pos)
            if distance <= hazard_radius * 3:  # Extended stress zone
                stress_factor = 1.0 - (distance / (hazard_radius * 3))
                self.stress_level += stress_factor * 0.05
        
        # Stress from congestion
        nearby_agents = self.model.grid.get_neighbors(
            self.position, moore=True, radius=2, include_center=False
        )
        congestion_stress = len(nearby_agents) * 0.02
        self.stress_level += min(congestion_stress, 0.1)  # Cap congestion stress
        
        # Natural stress decay
        self.stress_level = max(0.0, self.stress_level - 0.005)
    
    def _check_environmental_panic(self) -> bool:
        """
        Check if environmental conditions should trigger panic.
        
        Returns
        -------
        bool
            True if environmental factors should cause panic.
        """
        for hazard in self.model.hazard_agents:
            if hasattr(hazard, 'position'):
                hazard_pos = hazard.position
                hazard_radius = hazard.radius
            else:
                hazard_pos = (hazard['x'], hazard['y'])
                hazard_radius = hazard['radius']
            
            distance = calculate_distance(self.position, hazard_pos)
            if distance <= hazard_radius * 2:  # Extended panic zone
                if random.random() < 0.3:  # 30% chance when near hazard
                    return True
        
        return False
    
    def _check_social_panic(self) -> bool:
        """
        Check if social influence from nearby agents should trigger panic.
        
        Returns
        -------
        bool
            True if social factors should cause panic.
        """
        nearby_agents = self.model.grid.get_neighbors(
            self.position, moore=True, radius=3, include_center=False
        )
        
        panicked_count = 0
        for agent in nearby_agents:
            if isinstance(agent, PersonAgent) and agent.is_panicked:
                panicked_count += 1
        
        # Social panic probability increases with nearby panicked agents
        if panicked_count > 0:
            social_panic_prob = (panicked_count / 9) * self.social_influence
            return random.random() < social_panic_prob
        
        return False
    
    def _trigger_panic(self) -> None:
        """Trigger panic behavior."""
        self.is_panicked = True
        self.status = "panicked"
        
        # Modify speed
        if random.random() < 0.5:
            self.current_speed = self.base_speed * (1 + self.panic_boost)
        else:
            self.current_speed = self.base_speed * (1 - self.panic_boost)
        
        # Clear current path for random movement
        self.path = []
        self.path_index = 0
    
    def _end_panic(self) -> None:
        """End panic behavior."""
        self.is_panicked = False
        self.status = "evacuating"
        self.current_speed = self.base_speed
        
        # Recalculate path
        self._calculate_path()
    
    def _find_alternative_exit(self) -> None:
        """Find alternative exit if current target is unreachable."""
        all_exits = self.model.get_all_exits()
        available_exits = [exit_pos for exit_pos in all_exits 
                          if exit_pos != self.target_exit]
        
        if available_exits:
            # Choose nearest alternative exit
            self.target_exit = self.model.pathfinder.find_nearest_exit(
                self.position, available_exits
            )
            # Don't call _calculate_path() here to avoid recursion
            # Just recalculate the path in the next step
    
    def _suggest_alternative_exit(self, new_exit: Tuple[int, int]) -> None:
        """
        Accept suggestion for alternative exit from staff or system.
        
        Parameters
        ----------
        new_exit : Tuple[int, int]
            Suggested alternative exit position.
        """
        if new_exit != self.target_exit:
            # Update exit preferences based on staff suggestion
            if new_exit not in self.exit_preferences:
                self.exit_preferences[new_exit] = 0.8  # Staff suggestion bonus
            
            # Consider switching to suggested exit
            if random.random() < 0.7:  # 70% chance to follow staff guidance
                self.target_exit = new_exit
                self._calculate_path()
                
                # Clear panic if following guidance
                if self.is_panicked:
                    self._end_panic()
    
    def _exit_stadium(self) -> None:
        """Handle successful exit from stadium."""
        self.status = "exited"
        self.exit_tick = self.model.step_count
        
        # Record exit statistics
        if self.start_tick is not None:
            evacuation_time = self.exit_tick - self.start_tick
            self.model.record_agent_exit(self.unique_id, evacuation_time, self.is_panicked)
    
    def trigger_evacuation(self) -> None:
        """Trigger evacuation for this agent."""
        if self.status == "seated":
            self.status = "reacting"
            # Start evacuation after reaction delay
            if self.reaction_delay <= 0:
                self._start_evacuation()
    
    def get_status_color(self) -> str:
        """
        Get color representation for visualization.
        
        Returns
        -------
        str
            Color string for the agent's current status.
        """
        if self.status == "exited":
            return "green"
        elif self.status == "panicked":
            return "red"
        elif self.status == "evacuating":
            return "blue"
        elif self.status == "reacting":
            return "yellow"
        else:  # seated
            return "gray"

class StaffAgent(Agent):
    """
    Advanced Staff Agent representing stadium personnel during evacuation.
    
    Staff agents provide critical support during evacuations:
    - Panic reduction through calming influence
    - Exit flow management and congestion control
    - Group guidance and coordination
    - Emergency response coordination
    - Information dissemination to evacuees
    
    Staff Types:
    - guide: General evacuation guidance and crowd control
    - security: Emergency response and panic management
    - medical: First aid and medical emergency support
    - supervisor: Coordination and strategic decision making
    
    Influence Mechanisms:
    - Direct agent interaction for panic reduction
    - Environmental calming effects in radius
    - Exit flow optimization and bottleneck prevention
    - Group coordination and path guidance
    """
    
    def __init__(self, model, position: Tuple[int, int], 
                 role: str = "guide", experience_level: int = 5):
        """
        Initialize an advanced staff agent with role-specific capabilities.
        
        Parameters
        ----------
        model : MesaModel
            Reference to the simulation model.
        position : Tuple[int, int]
            Position (x, y) in the stadium.
        role : str
            Staff role (guide, security, medical, supervisor).
        experience_level : int
            Staff experience level (1-10, affects effectiveness).
        """
        super().__init__(model)  # Mesa 3.x: auto-assigns unique_id
        
        self.position = position
        self.role = role
        self.status = "active"
        self.experience_level = max(1, min(10, experience_level))
        
        # Role-specific influence parameters
        if role == "guide":
            self.influence_radius = 5
            self.panic_reduction = 0.3
            self.flow_management = 0.4
        elif role == "security":
            self.influence_radius = 7
            self.panic_reduction = 0.5
            self.flow_management = 0.3
        elif role == "medical":
            self.influence_radius = 4
            self.panic_reduction = 0.6
            self.flow_management = 0.2
        elif role == "supervisor":
            self.influence_radius = 8
            self.panic_reduction = 0.4
            self.flow_management = 0.6
        else:
            self.influence_radius = 5
            self.panic_reduction = 0.3
            self.flow_management = 0.3
        
        # Experience-based effectiveness multipliers
        self.effectiveness_multiplier = self.experience_level / 10.0
        
        # Activity tracking
        self.agents_helped = 0
        self.panic_reduced = 0
        self.last_activity = 0
        
    def step(self) -> None:
        """
        Execute one step of advanced staff behavior.
        
        Staff behavior includes:
        - Panic reduction through calming influence
        - Exit flow management and congestion control
        - Group coordination and guidance
        - Strategic positioning for maximum effectiveness
        - Emergency response coordination
        """
        if self.status != "active":
            return
        
        # Update last activity
        self.last_activity = self.model.step_count
        
        # Guide nearby agents (panic reduction)
        self._guide_nearby_agents()
        
        # Manage exit flow and congestion
        self._manage_exit_flow()
        
        # Strategic positioning for maximum coverage
        self._optimize_position()
        
        # Coordinate with other staff members
        self._coordinate_with_staff()
    
    def compute(self):
        """Compute next state without committing changes (Mesa 3.x staged activation)."""
        # Store current state for potential rollback
        self._previous_position = self.position
        self._previous_status = self.status
        
        # Calculate next position and status
        self._calculate_next_state()
    
    def advance(self):
        """Commit the computed state changes (Mesa 3.x staged activation)."""
        # Move to the grid position
        if hasattr(self, '_next_position') and self._next_position:
            self.model.grid.move_agent(self, self._next_position)
            self.position = self._next_position
            self._next_position = None
        
        # Update status
        if hasattr(self, '_next_status') and self._next_status:
            self.status = self._next_status
            self._next_status = None
    
    def _calculate_next_state(self):
        """Calculate the next state without committing changes."""
        if self.status == 'exited':
            return
        
        # Calculate next position
        if self.status == 'evacuating':
            self._next_position = self._calculate_evacuation_move()
        elif self.status == 'panicking':
            self._next_position = self._calculate_panic_move()
        else:
            self._next_position = self._calculate_normal_move()
        
        # Calculate next status
        self._next_status = self._calculate_next_status()
    
    def _calculate_next_status(self):
        """Calculate the next status without committing changes."""
        if self.status == 'exited':
            return 'exited'
        
        # Check if should start evacuation
        if self.status == 'normal' and self.model.evacuation_started:
            return 'evacuating'
        
        # Check if should panic
        if self.status in ['normal', 'evacuating'] and self._should_panic():
            return 'panicking'
        
        # Check if should exit
        if self.status in ['evacuating', 'panicking'] and self._should_exit():
            return 'exited'
        
        return self.status
    
    def _guide_nearby_agents(self) -> None:
        """
        Guide and calm nearby agents within influence radius.
        
        This method implements sophisticated panic reduction:
        - Calms panicked agents with role-specific effectiveness
        - Provides guidance to confused agents
        - Coordinates group movements
        - Tracks effectiveness for performance metrics
        """
        nearby_agents = self.model.grid.get_neighbors(
            self.position,
            moore=True,
            radius=self.influence_radius,
            include_center=False
        )
        
        for agent in nearby_agents:
            if isinstance(agent, PersonAgent):
                # Panic reduction with role-specific effectiveness
                if agent.is_panicked:
                    success_prob = self.panic_reduction * self.effectiveness_multiplier
                    if random.random() < success_prob:
                        agent._end_panic()
                        self.panic_reduced += 1
                        self.agents_helped += 1
                
                # General guidance for non-panicked agents
                elif agent.status == "evacuating" and random.random() < 0.2:
                    self._provide_guidance(agent)
                    self.agents_helped += 1
    
    def _manage_exit_flow(self) -> None:
        """
        Manage exit flow and prevent bottlenecks.
        
        This method implements:
        - Exit queue monitoring and optimization
        - Congestion detection and mitigation
        - Alternative route suggestions
        - Flow rate optimization
        """
        # Get nearby exits
        nearby_exits = self.model.get_available_exits()
        if not nearby_exits:
            return
        
        # Monitor exit congestion
        for exit_pos in nearby_exits:
            agents_at_exit = self.model.grid.get_cell_list_contents([exit_pos])
            person_agents = [a for a in agents_at_exit if isinstance(a, PersonAgent)]
            
            if len(person_agents) > 8:  # High congestion threshold
                self._mitigate_congestion(exit_pos, person_agents)
    
    def _mitigate_congestion(self, exit_pos: Tuple[int, int], agents: List) -> None:
        """
        Mitigate congestion at a specific exit.
        
        Parameters
        ----------
        exit_pos : Tuple[int, int]
            Position of the congested exit.
        agents : List
            List of agents at the exit.
        """
        # Suggest alternative exits to nearby agents
        alternative_exits = [e for e in self.model.get_available_exits() if e != exit_pos]
        if not alternative_exits:
            return
        
        # Find agents that could be redirected
        for agent in agents[:3]:  # Limit to first 3 agents
            if isinstance(agent, PersonAgent) and random.random() < 0.4:
                nearest_alt = min(alternative_exits, 
                                key=lambda e: calculate_distance(agent.position, e))
                agent._suggest_alternative_exit(nearest_alt)
    
    def _provide_guidance(self, agent: 'PersonAgent') -> None:
        """
        Provide guidance to an agent for better evacuation.
        
        Parameters
        ----------
        agent : PersonAgent
            The agent to guide.
        """
        # Suggest optimal exit based on current position
        optimal_exit = self.model.pathfinder.find_nearest_exit(
            agent.position, 
            self.model.get_available_exits()
        )
        
        if optimal_exit and optimal_exit != agent.target_exit:
            agent._suggest_alternative_exit(optimal_exit)
    
    def _optimize_position(self) -> None:
        """
        Optimize staff position for maximum coverage and effectiveness.
        
        This method implements strategic positioning:
        - Move toward areas with high panic rates
        - Position near congested exits
        - Maintain optimal coverage of the stadium
        """
        # Find areas with high panic rates
        high_panic_areas = self._find_high_panic_areas()
        if high_panic_areas:
            target_area = max(high_panic_areas, key=lambda x: x[1])
            self._move_toward_area(target_area[0])
    
    def _find_high_panic_areas(self) -> List[Tuple[Tuple[int, int], float]]:
        """
        Find areas with high panic rates for strategic positioning.
        
        Returns
        -------
        List[Tuple[Tuple[int, int], float]]
            List of (position, panic_rate) tuples.
        """
        panic_areas = []
        for x in range(max(0, self.position[0] - 10), 
                       min(self.model.grid.width, self.position[0] + 11)):
            for y in range(max(0, self.position[1] - 10), 
                          min(self.model.grid.height, self.position[1] + 11)):
                pos = (x, y)
                agents_here = self.model.grid.get_cell_list_contents([pos])
                person_agents = [a for a in agents_here if isinstance(a, PersonAgent)]
                
                if person_agents:
                    panicked_count = sum(1 for a in person_agents if a.is_panicked)
                    panic_rate = panicked_count / len(person_agents)
                    if panic_rate > 0.3:  # High panic threshold
                        panic_areas.append((pos, panic_rate))
        
        return panic_areas
    
    def _move_toward_area(self, target_area: Tuple[int, int]) -> None:
        """
        Move toward a target area for better coverage.
        
        Parameters
        ----------
        target_area : Tuple[int, int]
            Target area to move toward.
        """
        # Simple movement toward target area
        dx = target_area[0] - self.position[0]
        dy = target_area[1] - self.position[1]
        
        # Move one step toward target
        new_x = self.position[0] + (1 if dx > 0 else -1 if dx < 0 else 0)
        new_y = self.position[1] + (1 if dy > 0 else -1 if dy < 0 else 0)
        
        new_pos = (new_x, new_y)
        if self.model.is_position_accessible(new_pos):
            self.model.grid.move_agent(self, new_pos)
            self.position = new_pos
    
    def _coordinate_with_staff(self) -> None:
        """
        Coordinate with other staff members for optimal coverage.
        
        This method implements:
        - Staff communication and coordination
        - Coverage gap identification
        - Resource allocation optimization
        - Emergency response coordination
        """
        # Find other staff members
        all_staff = [a for a in self.model.schedule.agents 
                     if isinstance(a, StaffAgent) and a != self]
        
        if not all_staff:
            return
        
        # Check for coverage gaps
        coverage_gaps = self._identify_coverage_gaps(all_staff)
        if coverage_gaps:
            # Move to fill the largest gap
            largest_gap = max(coverage_gaps, key=lambda x: x[1])
            self._move_toward_area(largest_gap[0])
    
    def _identify_coverage_gaps(self, other_staff: List['StaffAgent']) -> List[Tuple[Tuple[int, int], float]]:
        """
        Identify areas with poor staff coverage.
        
        Parameters
        ----------
        other_staff : List[StaffAgent]
            List of other staff members.
        
        Returns
        -------
        List[Tuple[Tuple[int, int], float]]
            List of (position, gap_size) tuples.
        """
        gaps = []
        for x in range(0, self.model.grid.width, 5):  # Check every 5th cell
            for y in range(0, self.model.grid.height, 5):
                pos = (x, y)
                
                # Calculate distance to nearest staff
                min_staff_distance = min(
                    calculate_distance(pos, staff.position) 
                    for staff in [self] + other_staff
                )
                
                if min_staff_distance > 8:  # Gap threshold
                    gaps.append((pos, min_staff_distance))
        
        return gaps

    def _calculate_evacuation_move(self):
        """Calculate the next position for evacuation movement."""
        # Staff move towards high-density areas to guide people
        return self._find_guidance_position()
    
    def _calculate_panic_move(self):
        """Calculate the next position for panic movement."""
        # Staff don't panic, they try to calm others
        return self.position
    
    def _calculate_normal_move(self):
        """Calculate the next position for normal movement."""
        # Staff patrol their assigned area
        return self._patrol_movement()
    
    def _should_panic(self):
        """Staff agents don't panic."""
        return False
    
    def _should_exit(self):
        """Staff agents don't exit during evacuation."""
        return False
    
    def _find_guidance_position(self):
        """Find position to guide nearby agents."""
        # Move towards areas with many agents
        nearby_agents = self.model.grid.get_neighbors(self.position, moore=True, include_center=False)
        if nearby_agents:
            # Move towards the center of nearby agents
            avg_x = sum(agent.position[0] for agent in nearby_agents) / len(nearby_agents)
            avg_y = sum(agent.position[1] for agent in nearby_agents) / len(nearby_agents)
            target = (int(avg_x), int(avg_y))
            if self.model.grid.is_cell_empty(target):
                return target
        
        return self.position
    
    def _patrol_movement(self):
        """Move in a patrol pattern."""
        # Simple patrol: move in a small circle
        directions = [(0, 1), (1, 0), (0, -1), (-1, 0)]
        if not hasattr(self, '_patrol_direction'):
            self._patrol_direction = 0
        
        direction = directions[self._patrol_direction % 4]
        new_pos = (self.position[0] + direction[0], self.position[1] + direction[1])
        
        if (0 <= new_pos[0] < self.model.grid.width and 
            0 <= new_pos[1] < self.model.grid.height and
            self.model.grid.is_cell_empty(new_pos)):
            self._patrol_direction += 1
            return new_pos
        
        return self.position

class HazardAgent(Agent):
    """
    Advanced Hazard Agent representing dynamic environmental threats.
    
    Hazard agents implement sophisticated environmental effects:
    - Dynamic hazard evolution (spreading, intensifying, dissipating)
    - Multi-layered effects on agent behavior and movement
    - Environmental impact simulation (visibility, air quality)
    - Realistic hazard physics and progression
    - Adaptive threat assessment and response
    
    Hazard Types:
    - smoke: Reduces visibility, slows movement, causes stress
    - fire: Blocks paths, high panic trigger, spreads over time
    - chemical: Complex effects, requires specialized response
    - structural: Building damage, affects evacuation routes
    
    Effect Mechanisms:
    - Direct movement penalties and path blocking
    - Psychological effects (panic, stress accumulation)
    - Environmental degradation (visibility, air quality)
    - Secondary hazard creation (smoke from fire)
    """
    
    def __init__(self, model, position: Tuple[int, int], 
                 hazard_type: str, radius: int, intensity: float = 1.0,
                 spread_rate: float = 0.0, dissipation_rate: float = 0.0):
        """
        Initialize an advanced hazard agent with dynamic behavior parameters.
        
        Parameters
        ----------
        model : MesaModel
            Reference to the simulation model.
        position : Tuple[int, int]
            Position (x, y) of the hazard.
        hazard_type : str
            Type of hazard (smoke, fire, chemical, structural).
        radius : int
            Initial radius of effect in cells.
        intensity : float
            Initial intensity of the hazard effect (0.0 to 1.0).
        spread_rate : float
            Rate at which hazard spreads to adjacent cells per tick.
        dissipation_rate : float
            Rate at which hazard intensity decreases over time.
        """
        super().__init__(model)  # Mesa 3.x: auto-assigns unique_id
        
        self.position = position
        self.hazard_type = hazard_type
        self.radius = radius
        self.intensity = intensity
        self.spread_rate = spread_rate
        self.dissipation_rate = dissipation_rate
        self.active = True
        self.status = "active"  # Add status attribute for Mesa 3.x compatibility
        
        # Dynamic hazard properties
        self.max_radius = radius * 2  # Maximum possible radius
        self.creation_tick = model.step_count
        self.spread_history = []  # Track spread pattern
        self.affected_positions = set()  # Cache of affected positions
        
        # Hazard-specific behavior parameters
        self._initialize_hazard_behavior()
        
    def step(self) -> None:
        """
        Execute one step of dynamic hazard behavior.
        
        This method implements:
        - Hazard spreading to adjacent areas
        - Intensity changes over time
        - Dynamic radius adjustments
        - Secondary hazard creation
        - Environmental impact updates
        """
        if not self.active:
            return
        
        # Update hazard evolution
        self._evolve_hazard()
        
        # Spread hazard to adjacent areas
        if self.spread_rate > 0:
            self._spread_hazard()
        
        # Update affected positions cache
        self._update_affected_positions()
        
        # Check for hazard deactivation
        if self.intensity <= 0.1:
            self._deactivate_hazard()
    
    def compute(self):
        """Compute next state without committing changes (Mesa 3.x staged activation)."""
        # Store current state for potential rollback
        self._previous_position = self.position
        self._previous_status = self.status
        
        # Calculate next position and status
        self._calculate_next_state()
    
    def advance(self):
        """Commit the computed state changes (Mesa 3.x staged activation)."""
        # Move to the grid position
        if hasattr(self, '_next_position') and self._next_position:
            self.model.grid.move_agent(self, self._next_position)
            self.position = self._next_position
            self._next_position = None
        
        # Update status
        if hasattr(self, '_next_status') and self._next_status:
            self.status = self._next_status
            self._next_status = None
    
    def _calculate_next_state(self):
        """Calculate the next state without committing changes."""
        if self.status == 'exited':
            return
        
        # Calculate next position
        if self.status == 'evacuating':
            self._next_position = self._calculate_evacuation_move()
        elif self.status == 'panicking':
            self._next_position = self._calculate_panic_move()
        else:
            self._next_position = self._calculate_normal_move()
        
        # Calculate next status
        self._next_status = self._calculate_next_status()
    
    def _calculate_next_status(self):
        """Calculate the next status without committing changes."""
        if self.status == 'exited':
            return 'exited'
        
        # Check if should start evacuation
        if self.status == 'normal' and self.model.evacuation_started:
            return 'evacuating'
        
        # Check if should panic
        if self.status in ['normal', 'evacuating'] and self._should_panic():
            return 'panicking'
        
        # Check if should exit
        if self.status in ['evacuating', 'panicking'] and self._should_exit():
            return 'exited'
        
        return self.status
    
    def _initialize_hazard_behavior(self) -> None:
        """
        Initialize hazard-specific behavior parameters.
        
        This method sets up type-specific behavior:
        - Movement penalties and effects
        - Panic trigger probabilities
        - Spread and dissipation characteristics
        - Environmental impact factors
        """
        if self.hazard_type == "smoke":
            self.movement_penalty = 0.4
            self.panic_trigger = 0.2
            self.visibility_reduction = 0.6
            self.spread_rate = 0.1
            self.dissipation_rate = 0.02
            
        elif self.hazard_type == "fire":
            self.movement_penalty = 1.0
            self.panic_trigger = 0.8
            self.visibility_reduction = 0.9
            self.spread_rate = 0.3
            self.dissipation_rate = 0.01
            
        elif self.hazard_type == "chemical":
            self.movement_penalty = 0.7
            self.panic_trigger = 0.6
            self.visibility_reduction = 0.4
            self.spread_rate = 0.05
            self.dissipation_rate = 0.005
            
        elif self.hazard_type == "structural":
            self.movement_penalty = 0.9
            self.panic_trigger = 0.4
            self.visibility_reduction = 0.2
            self.spread_rate = 0.0
            self.dissipation_rate = 0.0
            
        else:  # Default hazard
            self.movement_penalty = 0.5
            self.panic_trigger = 0.3
            self.visibility_reduction = 0.5
            self.spread_rate = 0.1
            self.dissipation_rate = 0.01
    
    def _evolve_hazard(self) -> None:
        """
        Evolve hazard characteristics over time.
        
        This method implements:
        - Intensity changes based on dissipation rate
        - Radius adjustments based on spread
        - Hazard type evolution (e.g., fire to smoke)
        - Environmental condition effects
        """
        # Natural dissipation
        if self.dissipation_rate > 0:
            self.intensity = max(0.0, self.intensity - self.dissipation_rate)
        
        # Dynamic radius adjustment
        age = self.model.step_count - self.creation_tick
        if age > 50:  # Hazards become more stable over time
            self.radius = min(self.max_radius, 
                             self.radius + (age - 50) * 0.01)
        
        # Type-specific evolution
        if self.hazard_type == "fire" and self.intensity < 0.3:
            # Fire can evolve into smoke
            if random.random() < 0.1:
                self._evolve_to_smoke()
    
    def _spread_hazard(self) -> None:
        """
        Spread hazard to adjacent areas based on spread rate.
        
        This method implements:
        - Probabilistic spreading to neighboring cells
        - Intensity reduction with distance
        - Obstacle-aware spreading
        - Secondary hazard creation
        """
        if random.random() > self.spread_rate:
            return
        
        # Find adjacent positions
        adjacent_positions = []
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if dx == 0 and dy == 0:
                    continue
                
                new_pos = (self.position[0] + dx, self.position[1] + dy)
                if self._is_valid_spread_position(new_pos):
                    adjacent_positions.append(new_pos)
        
        # Spread to random adjacent position
        if adjacent_positions:
            target_pos = random.choice(adjacent_positions)
            self._create_secondary_hazard(target_pos)
    
    def _create_secondary_hazard(self, position: Tuple[int, int]) -> None:
        """
        Create a secondary hazard at the specified position.
        
        Parameters
        ----------
        position : Tuple[int, int]
            Position to create secondary hazard.
        """
        # Create secondary hazard with reduced intensity
        secondary_intensity = self.intensity * 0.7
        secondary_radius = max(1, self.radius // 2)
        
        # Generate unique ID for secondary hazard
        secondary_id = f"{self.unique_id}_secondary_{self.model.step_count}"
        
        secondary_hazard = HazardAgent(
            self.model,
            position,
            self.hazard_type,
            secondary_radius,
            secondary_intensity,
            self.spread_rate * 0.5,
            self.dissipation_rate * 1.2
        )
        
        self.model.schedule.add(secondary_hazard)
        self.model.grid.place_agent(secondary_hazard, position)
        self.spread_history.append(position)
    
    def _is_valid_spread_position(self, position: Tuple[int, int]) -> bool:
        """
        Check if a position is valid for hazard spreading.
        
        Parameters
        ----------
        position : Tuple[int, int]
            Position to check.
            
        Returns
        -------
        bool
            True if position is valid for spreading.
        """
        # Check grid bounds
        if not (0 <= position[0] < self.model.grid.width and 
                0 <= position[1] < self.model.grid.height):
            return False
        
        # Check if position already has a hazard
        agents_here = self.model.grid.get_cell_list_contents([position])
        for agent in agents_here:
            if isinstance(agent, HazardAgent):
                return False
        
        return True
    
    def _update_affected_positions(self) -> None:
        """
        Update cache of positions affected by this hazard.
        
        This method optimizes performance by caching affected positions
        instead of recalculating them every time.
        """
        self.affected_positions.clear()
        
        radius_int = int(self.radius)
        for x in range(max(0, self.position[0] - radius_int),
                       min(self.model.grid.width, self.position[0] + radius_int + 1)):
            for y in range(max(0, self.position[1] - radius_int),
                          min(self.model.grid.height, self.position[1] + radius_int + 1)):
                pos = (x, y)
                if self.affects_position(pos):
                    self.affected_positions.add(pos)
    
    def _deactivate_hazard(self) -> None:
        """
        Deactivate hazard when intensity becomes too low.
        
        This method:
        - Removes hazard from simulation
        - Cleans up resources
        - Updates model state
        """
        self.active = False
        self.intensity = 0.0
        
        # Remove from grid and schedule
        if self in self.model.grid.get_cell_list_contents([self.position]):
            self.model.grid.remove_agent(self)
        
        if self in self.model.schedule.agents:
            self.model.schedule.remove(self)
    
    def _evolve_to_smoke(self) -> None:
        """
        Evolve fire hazard to smoke hazard.
        
        This method implements realistic hazard evolution:
        - Fire burns out and becomes smoke
        - Smoke has different properties and effects
        - Maintains position and some intensity
        """
        self.hazard_type = "smoke"
        self.movement_penalty = 0.4
        self.panic_trigger = 0.2
        self.visibility_reduction = 0.6
        self.spread_rate = 0.1
        self.dissipation_rate = 0.02
    
    def affects_position(self, position: Tuple[int, int]) -> bool:
        """
        Check if hazard affects a given position.
        
        Parameters
        ----------
        position : Tuple[int, int]
            Position to check (x, y).
            
        Returns
        -------
        bool
            True if position is affected by hazard.
        """
        distance = calculate_distance(self.position, position)
        return distance <= self.radius
    
    def get_effect_strength(self, position: Tuple[int, int]) -> float:
        """
        Get the strength of hazard effect at a position.
        
        Parameters
        ----------
        position : Tuple[int, int]
            Position to check (x, y).
            
        Returns
        -------
        float
            Effect strength (0.0 to 1.0).
        """
        if not self.affects_position(position):
            return 0.0
        
        distance = calculate_distance(self.position, position)
        # Linear decay with distance
        effect = 1.0 - (distance / self.radius)
        return max(0.0, effect * self.intensity)

    def _calculate_evacuation_move(self):
        """Calculate the next position for hazard movement."""
        # Hazards don't move during evacuation
        return self.position
    
    def _calculate_panic_move(self):
        """Calculate the next position for hazard movement."""
        # Hazards don't move during panic
        return self.position
    
    def _calculate_normal_move(self):
        """Calculate the next position for hazard movement."""
        # Hazards can spread to nearby cells
        return self._spread_hazard()
    
    def _should_panic(self):
        """Hazard agents don't panic."""
        return False
    
    def _should_exit(self):
        """Hazard agents don't exit."""
        return False
    
    def _spread_hazard(self):
        """Calculate hazard spreading to nearby cells."""
        if not hasattr(self, '_spread_timer'):
            self._spread_timer = 0
        
        self._spread_timer += 1
        
        # Spread every 10 steps
        if self._spread_timer >= 10:
            self._spread_timer = 0
            
            # Find empty neighboring cells
            neighbors = self.model.grid.get_neighbors(self.position, moore=True, include_center=False)
            empty_neighbors = [pos for pos in neighbors if self.model.grid.is_cell_empty(pos)]
            
            if empty_neighbors:
                # Randomly select a neighbor to spread to
                spread_pos = random.choice(empty_neighbors)
                # Create a new hazard at the spread position
                new_hazard = HazardAgent(self.model, spread_pos, self.hazard_type, 
                                       self.intensity * 0.8, max(1, self.radius - 1))
                self.model.grid.place_agent(new_hazard, spread_pos)
        
        return self.position
