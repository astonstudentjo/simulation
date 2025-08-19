#!/usr/bin/env python3
"""
Simple launcher for the Stadium Evacuation Web Server.

Run this script to start the web-based simulation interface.
"""

import sys
import os
import argparse

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

def main():
    """Launch the web server."""
    try:
        from app.server import launch_web_server
        
        # Parse command line arguments
        parser = argparse.ArgumentParser(description='Stadium Evacuation Simulation')
        parser.add_argument('--num-agents', type=int, default=100, help='Number of agents')
        parser.add_argument('--grid-width', type=int, default=60, help='Grid width')
        parser.add_argument('--grid-height', type=int, default=50, help='Grid height')
        parser.add_argument('--num-exits', type=int, default=8, help='Number of exits')
        parser.add_argument('--obstacle-density', type=float, default=0.1, help='Obstacle density')
        parser.add_argument('--panic-factor', type=float, default=0.5, help='Panic factor')
        
        args = parser.parse_args()
        
        print("Stadium Evacuation Simulation - Web Interface")
        print("=" * 60)
        print("Starting web server...")
        print("This will open your default web browser automatically.")
        print("If it doesn't open, navigate to: http://localhost:8521")
        print("=" * 60)
        print(f"Parameters: {args.num_agents} agents, {args.grid_width}x{args.grid_height} grid, {args.num_exits} exits")
        print("=" * 60)
        
        # Launch the web server with custom parameters
        launch_web_server(args)
        
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure you're running this from the project root directory.")
        sys.exit(1)
    except Exception as e:
        print(f"Error launching web server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
