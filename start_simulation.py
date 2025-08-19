#!/usr/bin/env python3
"""
Stadium Evacuation Simulation - Startup Script

This script starts the Flask web interface for the simulation.
Perfect for beginners who want to get started quickly!


1. Run this script: python start_simulation.py
2. The Flask web interface will start automatically
3. Open your browser to http://localhost:5000


"""

import os
import sys
import subprocess
import webbrowser
import time

def print_banner():
    """Display a nice banner for the simulation."""
    print("=" * 60)
    print("🏟️  STADIUM EVACUATION SIMULATION 🏟️")
    print("=" * 60)
    print("A comprehensive agent-based simulation for evacuation modeling")
    print("Perfect for research, education, and emergency planning")
    print("=" * 60)
    print()

def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ ERROR: Python 3.8 or higher is required!")
        print(f"   Current version: {sys.version}")
        print("   Please upgrade Python and try again.")
        return False
    print(f"✅ Python {sys.version.split()[0]} detected - Version OK!")
    return True

def check_dependencies():
    """Check if required packages are installed."""
    print("🔍 Checking dependencies...")
    
    required_packages = ['mesa', 'flask', 'numpy', 'pandas']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
            print(f"   ✅ {package}")
        except ImportError:
            print(f"   ❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n❌ Missing packages: {', '.join(missing_packages)}")
        print("   Please install requirements first:")
        print("   pip install -r requirements.txt")
        return False
    
    print("✅ All required packages are installed!")
    return True

def setup_virtual_environment():
    """Set up virtual environment if needed."""
    if not os.path.exists('.venv'):
        print("🔧 Setting up virtual environment...")
        try:
            subprocess.run([sys.executable, '-m', 'venv', '.venv'], check=True)
            print("✅ Virtual environment created!")
        except subprocess.CalledProcessError:
            print("❌ Failed to create virtual environment")
            return False
    else:
        print("✅ Virtual environment already exists")
    
    return True

def install_requirements():
    """Install required packages."""
    print("📦 Installing requirements...")
    try:
        # Activate virtual environment and install requirements
        if os.name == 'nt':  # Windows
            activate_script = os.path.join('.venv', 'Scripts', 'activate.bat')
            install_cmd = f'"{activate_script}" && pip install -r requirements.txt'
            subprocess.run(install_cmd, shell=True, check=True)
        else:  # Linux/Mac
            activate_script = os.path.join('.venv', 'bin', 'activate')
            install_cmd = f'source "{activate_script}" && pip install -r requirements.txt'
            subprocess.run(install_cmd, shell=True, check=True)
        
        print("✅ Requirements installed successfully!")
        return True
    except subprocess.CalledProcessError:
        print("❌ Failed to install requirements")
        print("   Please run manually: pip install -r requirements.txt")
        return False

def run_flask_interface():
    """Start the Flask web interface."""
    print("\n🌐 Starting Flask Web Interface...")
    print("   This will open a web page in your browser")
    print("   URL: http://localhost:5000")
    print("   Press Ctrl+C to stop the server")
    print()
    
    try:
        # Start Flask server
        subprocess.run([sys.executable, 'run_flask.py'])
    except KeyboardInterrupt:
        print("\n🛑 Flask server stopped by user")
    except Exception as e:
        print(f"❌ Error starting Flask server: {e}")

def main():
    """Main function to run the startup script."""
    print_banner()
    
    # Check system requirements
    if not check_python_version():
        input("\nPress Enter to exit...")
        return
    
    if not check_dependencies():
        print("\n💡 Installing requirements...")
        if not setup_virtual_environment():
            input("\nPress Enter to exit...")
            return
        if not install_requirements():
            input("\nPress Enter to exit...")
            return
    
    print("\n🎮 STARTING FLASK SIMULATION:")
    print("🌐 Web Interface (Flask - Port 5000) - RECOMMENDED FOR BEGINNERS!")
    print("   - User-friendly web page in your browser")
    print("   - Easy parameter adjustment")
    print("   - Real-time statistics and visualization")
    print("   - Export data to CSV files")
    print()
    
    input("Press Enter to start the Flask simulation...")
    
    run_flask_interface()

if __name__ == "__main__":
    main()
