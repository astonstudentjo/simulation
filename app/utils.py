"""
Utility functions for the Stadium Evacuation Simulation.

This module provides helper functions for:
- Loading configuration files
- Loading stadium layouts
- Random number generation with seeds
- Data validation and conversion
"""

import json
import csv
import random
import numpy as np
from pathlib import Path
from typing import Dict, List, Tuple, Any, Optional

def load_config(config_path: str) -> Dict[str, Any]:
    """
    Load simulation configuration from JSON file.
    
    Parameters
    ----------
    config_path : str
        Path to the configuration JSON file.
        
    Returns
    -------
    Dict[str, Any]
        Configuration dictionary with simulation parameters.
        
    Raises
    ------
    FileNotFoundError
        If the config file doesn't exist.
    json.JSONDecodeError
        If the JSON file is malformed.
    """
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        # Validate required fields
        required_fields = ['num_agents', 'tick_limit', 'stadium_width', 'stadium_height']
        for field in required_fields:
            if field not in config:
                raise ValueError(f"Missing required field: {field}")
        
        return config
        
    except FileNotFoundError:
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    except json.JSONDecodeError as e:
        raise json.JSONDecodeError(f"Invalid JSON in config file: {e}", e.doc, e.pos)

def load_stadium_layout(layout_path: str) -> Dict[Tuple[int, int], Dict[str, Any]]:
    """
    Load stadium layout from CSV file.
    
    Parameters
    ----------
    layout_path : str
        Path to the stadium layout CSV file.
        
    Returns
    -------
    Dict[Tuple[int, int], Dict[str, Any]]
        Dictionary mapping (x, y) coordinates to cell properties.
        
    Raises
    ------
    FileNotFoundError
        If the layout file doesn't exist.
    """
    try:
        layout = {}
        
        with open(layout_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            
            for row in reader:
                x = int(row['x'])
                y = int(row['y'])
                cell_type = row['type']
                
                # Parse capacity (empty string becomes None)
                capacity = row['capacity']
                if capacity and capacity.strip():
                    capacity = int(capacity)
                else:
                    capacity = None
                
                # Parse speed penalty (empty string becomes 0)
                speed_penalty = row['speed_penalty']
                if speed_penalty and speed_penalty.strip():
                    speed_penalty = float(speed_penalty)
                else:
                    speed_penalty = 0.0
                
                layout[(x, y)] = {
                    'type': cell_type,
                    'capacity': capacity,
                    'speed_penalty': speed_penalty
                }
        
        return layout
        
    except FileNotFoundError:
        raise FileNotFoundError(f"Stadium layout file not found: {layout_path}")

def get_random_seat_positions(layout: Dict[Tuple[int, int], Dict[str, Any]], 
                             num_agents: int) -> List[Tuple[int, int]]:
    """
    Get random seat positions for agents.
    
    Parameters
    ----------
    layout : Dict[Tuple[int, int], Dict[str, Any]]
        Stadium layout dictionary.
    num_agents : int
        Number of agents to position.
        
    Returns
    -------
    List[Tuple[int, int]]
        List of (x, y) coordinates for agent positions.
    """
    # Find all seat positions
    seat_positions = [
        pos for pos, cell in layout.items() 
        if cell['type'] == 'seat'
    ]
    
    if len(seat_positions) < num_agents:
        raise ValueError(f"Not enough seats ({len(seat_positions)}) for {num_agents} agents")
    
    # Randomly sample seat positions
    return random.sample(seat_positions, num_agents)

def get_exit_positions(layout: Dict[Tuple[int, int], Dict[str, Any]]) -> List[Tuple[int, int]]:
    """
    Get all exit positions from the stadium layout.
    
    Parameters
    ----------
    layout : Dict[Tuple[int, int], Dict[str, Any]]
        Stadium layout dictionary.
        
    Returns
    -------
    List[Tuple[int, int]]
        List of (x, y) coordinates for exit positions.
    """
    return [
        pos for pos, cell in layout.items() 
        if cell['type'] == 'exit'
    ]

def set_random_seed(seed: int) -> None:
    """
    Set random seed for reproducible results.
    
    Parameters
    ----------
    seed : int
        Random seed value.
    """
    random.seed(seed)
    np.random.seed(seed)

def calculate_distance(pos1: Tuple[int, int], pos2: Tuple[int, int]) -> float:
    """
    Calculate Euclidean distance between two positions.
    
    Parameters
    ----------
    pos1 : Tuple[int, int]
        First position (x, y).
    pos2 : Tuple[int, int]
        Second position (x, y).
        
    Returns
    -------
    float
        Euclidean distance between the positions.
    """
    return np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)

def is_valid_position(pos: Tuple[int, int], layout: Dict[Tuple[int, int], Dict[str, Any]]) -> bool:
    """
    Check if a position is valid (exists in layout and is not a wall).
    
    Parameters
    ----------
    pos : Tuple[int, int]
        Position to check (x, y).
    layout : Dict[Tuple[int, int], Dict[str, Any]]
        Stadium layout dictionary.
        
    Returns
    -------
    bool
        True if position is valid, False otherwise.
    """
    if pos not in layout:
        return False
    
    cell_type = layout[pos]['type']
    return cell_type != 'wall'

def get_neighbors(pos: Tuple[int, int], layout: Dict[Tuple[int, int], Dict[str, Any]]) -> List[Tuple[int, int]]:
    """
    Get valid neighboring positions for a given position.
    
    Parameters
    ----------
    pos : Tuple[int, int]
        Position to get neighbors for (x, y).
    layout : Dict[Tuple[int, int], Dict[str, Any]]
        Stadium layout dictionary.
        
    Returns
    -------
    List[Tuple[int, int]]
        List of valid neighboring positions.
    """
    x, y = pos
    neighbors = []
    
    # Check all 8 directions (including diagonals)
    for dx in [-1, 0, 1]:
        for dy in [-1, 0, 1]:
            if dx == 0 and dy == 0:
                continue
                
            new_pos = (x + dx, y + dy)
            if is_valid_position(new_pos, layout):
                neighbors.append(new_pos)
    
    return neighbors

def create_output_directory(base_dir: str = "data") -> str:
    """
    Create output directory for simulation results.
    
    Parameters
    ----------
    base_dir : str
        Base directory for outputs.
        
    Returns
    -------
    str
        Path to the created output directory.
    """
    from datetime import datetime
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = Path(base_dir) / "runs" / timestamp
    
    # Create directory structure
    output_dir.mkdir(parents=True, exist_ok=True)
    
    return str(output_dir)
