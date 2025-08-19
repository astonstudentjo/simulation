#!/usr/bin/env python3
"""
Web UI Launcher for Stadium Evacuation Simulation.

This script launches both the Flask web interface and Mesa simulation server
simultaneously, ensuring proper communication between the web UI and simulation.
"""

import sys
import os
import subprocess
import time
import signal
import threading
from pathlib import Path

def check_dependencies():
    """Check if required packages are installed."""
    try:
        import flask
        import mesa
        print("✓ All required packages are installed")
        return True
    except ImportError as e:
        print(f"✗ Missing package: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        return False

def launch_mesa_server():
    """Launch the Mesa simulation server in a separate process."""
    try:
        print("Starting Mesa simulation server on port 8521...")
        mesa_process = subprocess.Popen(
            [sys.executable, "run_web.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print(f"Mesa server started with PID: {mesa_process.pid}")
        return mesa_process
    except Exception as e:
        print(f"Error starting Mesa server: {e}")
        return None

def launch_flask_server():
    """Launch the Flask web interface."""
    try:
        print("Starting Flask web interface on port 5000...")
        # Import and run Flask app
        app_dir = os.path.join(os.path.dirname(__file__), 'app')
        sys.path.insert(0, app_dir)
        
        from app.flask_server import app
        
        print("=" * 60)
        print("Web Interface: http://localhost:5000")
        print("Mesa Server: http://localhost:8521")
        print("=" * 60)
        print("Open your browser to: http://localhost:5000")
        print("Press Ctrl+C to stop both servers")
        print("=" * 60)
        
        app.run(debug=False, host='0.0.0.0', port=5000)
        
    except Exception as e:
        print(f"Error starting Flask server: {e}")
        import traceback
        traceback.print_exc()

def main():
    """Main function to launch both servers."""
    print("=" * 60)
    print("Stadium Evacuation Simulation - Web UI Launcher")
    print("=" * 60)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Check if ports are available
    import socket
    def is_port_in_use(port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0
    
    if is_port_in_use(5000):
        print("✗ Port 5000 is already in use")
        sys.exit(1)
    
    if is_port_in_use(8521):
        print("✗ Port 8521 is already in use")
        sys.exit(1)
    
    print("✓ Ports 5000 and 8521 are available")
    
    # Launch Mesa server
    mesa_process = launch_mesa_server()
    if not mesa_process:
        print("Failed to start Mesa server")
        sys.exit(1)
    
    # Wait a moment for Mesa server to start
    print("Waiting for Mesa server to initialize...")
    time.sleep(3)
    
    # Check if Mesa server is responding
    try:
        import requests
        response = requests.get("http://localhost:8521/", timeout=5)
        if response.status_code == 200:
            print("✓ Mesa server is responding")
        else:
            print(f"⚠ Mesa server responded with status: {response.status_code}")
    except Exception as e:
        print(f"⚠ Could not verify Mesa server: {e}")
    
    try:
        # Launch Flask server (this will block until Flask stops)
        launch_flask_server()
    except KeyboardInterrupt:
        print("\nShutting down servers...")
    finally:
        # Clean up Mesa process
        if mesa_process:
            print(f"Stopping Mesa server (PID: {mesa_process.pid})...")
            mesa_process.terminate()
            try:
                mesa_process.wait(timeout=5)
                print("Mesa server stopped")
            except subprocess.TimeoutExpired:
                print("Force killing Mesa server...")
                mesa_process.kill()
                mesa_process.wait()
                print("Mesa server force stopped")
        
        print("All servers stopped")

if __name__ == "__main__":
    main()
