#!/usr/bin/env python3
"""
Stadium Evacuation Simulation - Main Entry Point

This script creates a JupyterViz visualization for the stadium evacuation
simulation using Mesa 3.2.0 for web-based visualization.

Usage:
    python run.py                    # Create visualization object
    jupyter notebook                 # Run Jupyter notebook
    jupyter lab                     # Run Jupyter lab
"""

import sys
import os

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

try:
    from app.server import launch
    print("Stadium Evacuation Simulation - Mesa 3.2.0 JupyterViz")
    print("=" * 50)
    print("Creating JupyterViz visualization for web interface...")
    print("=" * 50)
    
    # Create the visualization
    viz = launch()
    
    if viz:
        print("✅ JupyterViz visualization created successfully!")
        print("📚 To use in Jupyter notebook:")
        print("   1. Run this cell to get the 'viz' object")
        print("   2. Display the visualization with: viz")
        print("")
        print("🌐 To run as web app:")
        print("   jupyter notebook")
        print("   jupyter lab")
        print("")
        print("The visualization object is ready for use!")
    else:
        print("❌ Failed to create visualization")
        sys.exit(1)
    
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Please make sure all dependencies are installed:")
    print("  pip install -r requirements.txt")
    sys.exit(1)

except Exception as e:
    print(f"❌ Error creating visualization: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
