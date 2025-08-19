"""
A* Pathfinding Algorithm for Stadium Evacuation Simulation.

This module implements efficient pathfinding for agents to navigate from their
current position to target exits, considering various penalties and obstacles.
"""

import heapq
from typing import Dict, List, Tuple, Optional, Set, Any
from app.utils import calculate_distance, get_neighbors

class PathFinder:
    """
    A* pathfinding implementation for stadium navigation.
    
    This class provides efficient pathfinding between any two positions in the
    stadium, considering cell types, speed penalties, and hazards.
    """
    
    def __init__(self, layout: Dict[Tuple[int, int], Dict[str, Any]]):
        """
        Initialize the pathfinder with stadium layout.
        
        Parameters
        ----------
        layout : Dict[Tuple[int, int], Dict[str, Any]]
            Stadium layout dictionary mapping positions to cell properties.
        """
        self.layout = layout
        self.path_cache = {}  # Cache for computed paths
        
    def find_path(self, start: Tuple[int, int], goal: Tuple[int, int], 
                  hazards: List[Dict] = None) -> Optional[List[Tuple[int, int]]]:
        """
        Find optimal path from start to goal using A* algorithm.
        
        Parameters
        ----------
        start : Tuple[int, int]
            Starting position (x, y).
        goal : Tuple[int, int]
            Target position (x, y).
        hazards : List[Dict], optional
            List of hazard objects with position and radius.
            
        Returns
        -------
        Optional[List[Tuple[int, int]]]
            List of positions forming the path, or None if no path exists.
        """
        # Check cache first
        if hazards:
            # Create a cache key that can be sorted
            hazard_keys = []
            for hazard in hazards:
                if hasattr(hazard, 'position'):
                    # Hazard is a HazardAgent object
                    hazard_keys.append((hazard.position, hazard.radius, hazard.hazard_type))
                else:
                    # Hazard is a dictionary
                    hazard_keys.append((hazard['x'], hazard['y'], hazard['radius'], hazard.get('type', 'smoke')))
            cache_key = (start, goal, tuple(sorted(hazard_keys)))
        else:
            cache_key = (start, goal, ())
            
        if cache_key in self.path_cache:
            return self.path_cache[cache_key]
        
        # Validate start and goal positions
        if not self._is_valid_position(start):
            return None
        if not self._is_valid_position(goal):
            return None
        
        # Initialize data structures
        open_set = []  # Priority queue for frontier
        closed_set = set()  # Set of explored positions
        came_from = {}  # Track path reconstruction
        g_score = {start: 0}  # Cost from start to current position
        f_score = {start: self._heuristic(start, goal)}  # Estimated total cost
        
        # Add start position to frontier
        heapq.heappush(open_set, (f_score[start], start))
        
        iterations = 0
        while open_set:
            iterations += 1
            if iterations > 1000:  # Safety limit
                break
                
            current_f, current = heapq.heappop(open_set)
            
            # Check if we reached the goal
            if current == goal:
                path = self._reconstruct_path(came_from, current)
                self.path_cache[cache_key] = path
                return path
            
            closed_set.add(current)
            
            # Explore neighbors
            neighbors = get_neighbors(current, self.layout)
            
            for neighbor in neighbors:
                if neighbor in closed_set:
                    continue
                
                # Calculate tentative g score
                tentative_g = g_score[current] + self._movement_cost(current, neighbor, hazards)
                
                # Check if this path is better than previous ones
                if neighbor not in g_score or tentative_g < g_score[neighbor]:
                    came_from[neighbor] = current
                    g_score[neighbor] = tentative_g
                    f_score[neighbor] = tentative_g + self._heuristic(neighbor, goal)
                    
                    # Add to frontier if not already there
                    if neighbor not in [pos for _, pos in open_set]:
                        heapq.heappush(open_set, (f_score[neighbor], neighbor))
        
        # No path found
        self.path_cache[cache_key] = None
        return None
    
    def _heuristic(self, pos: Tuple[int, int], goal: Tuple[int, int]) -> float:
        """
        Calculate heuristic (estimated distance) from position to goal.
        
        Parameters
        ----------
        pos : Tuple[int, int]
            Current position (x, y).
        goal : Tuple[int, int]
            Target position (x, y).
            
        Returns
        -------
        float
            Estimated distance to goal.
        """
        return calculate_distance(pos, goal)
    
    def _movement_cost(self, from_pos: Tuple[int, int], to_pos: Tuple[int, int], 
                       hazards: List[Dict] = None) -> float:
        """
        Calculate movement cost between two adjacent positions.
        
        Parameters
        ----------
        from_pos : Tuple[int, int]
            Starting position (x, y).
        to_pos : Tuple[int, int]
            Target position (x, y).
        hazards : List[Dict], optional
            List of hazard objects.
            
        Returns
        -------
        float
            Movement cost between positions.
        """
        base_cost = 1.0
        
        # Add diagonal movement penalty
        dx = abs(to_pos[0] - from_pos[0])
        dy = abs(to_pos[1] - from_pos[1])
        if dx == 1 and dy == 1:
            base_cost = 1.4  # Diagonal movement
        
        # Add cell-specific penalties
        if to_pos in self.layout:
            cell = self.layout[to_pos]
            base_cost += cell.get('speed_penalty', 0.0)
        
        # Add hazard penalties
        if hazards:
            for hazard in hazards:
                if hasattr(hazard, 'position'):
                    # Hazard is a HazardAgent object
                    hazard_pos = hazard.position
                    hazard_radius = hazard.radius
                    hazard_type = hazard.hazard_type
                else:
                    # Hazard is a dictionary
                    hazard_pos = (hazard['x'], hazard['y'])
                    hazard_radius = hazard['radius']
                    hazard_type = hazard.get('type', 'smoke')
                
                # Check if position is within hazard radius
                if calculate_distance(to_pos, hazard_pos) <= hazard_radius:
                    if hazard_type == 'smoke':
                        base_cost += 0.4  # Smoke penalty
                    elif hazard_type == 'fire':
                        base_cost += 1.0  # Fire penalty (very high)
        
        return base_cost
    
    def _is_valid_position(self, pos: Tuple[int, int]) -> bool:
        """
        Check if a position is valid for pathfinding.
        
        Parameters
        ----------
        pos : Tuple[int, int]
            Position to check (x, y).
            
        Returns
        -------
        bool
            True if position is valid, False otherwise.
        """
        return pos in self.layout and self.layout[pos]['type'] != 'wall'
    
    def _reconstruct_path(self, came_from: Dict[Tuple[int, int], Tuple[int, int]], 
                         current: Tuple[int, int]) -> List[Tuple[int, int]]:
        """
        Reconstruct path from came_from dictionary.
        
        Parameters
        ----------
        came_from : Dict[Tuple[int, int], Tuple[int, int]]
            Dictionary mapping positions to their predecessors.
        current : Tuple[int, int]
            Current position in the path.
            
        Returns
        -------
        List[Tuple[int, int]]
            List of positions forming the path from start to goal.
        """
        path = [current]
        while current in came_from:
            current = came_from[current]
            path.append(current)
        path.reverse()
        return path
    
    def clear_cache(self) -> None:
        """Clear the path cache to free memory."""
        self.path_cache.clear()
    
    def get_cached_paths_count(self) -> int:
        """
        Get the number of cached paths.
        
        Returns
        -------
        int
            Number of cached paths.
        """
        return len(self.path_cache)
    
    def find_nearest_exit(self, position: Tuple[int, int], 
                          exit_positions: List[Tuple[int, int]]) -> Tuple[int, int]:
        """
        Find the nearest exit to a given position.
        
        Parameters
        ----------
        position : Tuple[int, int]
            Current position (x, y).
        exit_positions : List[Tuple[int, int]]
            List of available exit positions.
            
        Returns
        -------
        Tuple[int, int]
            Position of the nearest exit.
        """
        if not exit_positions:
            raise ValueError("No exit positions provided")
        
        nearest_exit = min(exit_positions, 
                          key=lambda exit_pos: calculate_distance(position, exit_pos))
        return nearest_exit
    
    def find_alternative_path(self, start: Tuple[int, int], goal: Tuple[int, int],
                             blocked_positions: Set[Tuple[int, int]], 
                             hazards: List[Dict] = None) -> Optional[List[Tuple[int, int]]]:
        """
        Find alternative path avoiding blocked positions.
        
        Parameters
        ----------
        start : Tuple[int, int]
            Starting position (x, y).
        goal : Tuple[int, int]
            Target position (x, y).
        blocked_positions : Set[Tuple[int, int]]
            Set of blocked positions to avoid.
        hazards : List[Dict], optional
            List of hazard objects.
            
        Returns
        -------
        Optional[List[Tuple[int, int]]]
            Alternative path avoiding blocked positions, or None if no path exists.
        """
        # Temporarily mark blocked positions as walls
        original_layout = self.layout.copy()
        
        for pos in blocked_positions:
            if pos in self.layout:
                self.layout[pos] = {'type': 'wall', 'capacity': None, 'speed_penalty': 0}
        
        try:
            path = self.find_path(start, goal, hazards)
            return path
        finally:
            # Restore original layout
            self.layout = original_layout
