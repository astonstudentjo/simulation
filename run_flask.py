#!/usr/bin/env python3
"""
Flask Web Server Launcher for Stadium Evacuation Simulation.

This script launches the Flask web server that provides a user-friendly
interface for launching and controlling the Mesa simulation.
"""

import sys
import os

def main():
    """Launch the Flask web server."""
    try:
        # Check if Flask is installed
        try:
            import flask
        except ImportError:
            print("Flask is not installed!")
            print("Please install Flask first:")
            print("pip install flask")
            sys.exit(1)
        
        # Add the app directory to the Python path
        app_dir = os.path.join(os.path.dirname(__file__), 'app')
        sys.path.insert(0, app_dir)
        
        # Import and run the Flask server
        from app.flask_server import app
        
        print("Starting Flask Web Server...")
        print("=" * 60)
        print("Web Interface: http://localhost:5000")
        print("Use the web interface to:")
        print("   - Test the simulation model")
        print("   - Configure simulation parameters")
        print("   - Launch the simulation")
        print("   - Monitor simulation status")
        print("=" * 60)
        print("Open your browser and navigate to: http://localhost:5000")
        print("Press Ctrl+C to stop the server")
        print("=" * 60)
        
        # Run the Flask app
        app.run(debug=False, host='0.0.0.0', port=5000)
        
    except ImportError as e:
        print(f"Import error: {e}")
        print("Make sure you're running this from the project root directory.")
        sys.exit(1)
    except Exception as e:
        print(f"Error launching Flask server: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
