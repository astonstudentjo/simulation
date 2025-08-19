"""
Stadium Evacuation Simulation Package.

This package contains the core simulation components:
- model: Main Mesa model and environment
- agents: Person, Staff, and Hazard agents
- pathfinding: A* pathfinding algorithm
- utils: Utilities and helpers
- server: Web visualization server
- metrics: KPI calculations and analysis
"""

__version__ = "1.0.0"
__author__ = "Stadium Evacuation"
__description__ = "Advanced agent-based evacuation simulation for stadiums"

# Import key components for easy access
from app.model import StadiumEvacuationModel
from app.agents import PersonAgent, StaffAgent, HazardAgent
from app.pathfinding import PathFinder
from app.metrics import MetricsCollector

__all__ = [
    'StadiumEvacuationModel',
    'PersonAgent', 
    'StaffAgent',
    'HazardAgent',
    'PathFinder',
    'MetricsCollector'
]
