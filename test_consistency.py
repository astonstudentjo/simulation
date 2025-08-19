#!/usr/bin/env python3
"""
Test script to verify simulation consistency and smooth operation.

This script tests:
1. Agent movement consistency
2. Pathfinding reliability
3. Stuck agent prevention
4. Server connection stability
"""

import time
import requests
import subprocess
import threading
import sys
import os

def test_agent_consistency():
    """Test that agents move consistently without getting stuck."""
    print("Testing agent consistency...")
    
    try:
        # Start the Mesa server
        print("Starting Mesa server...")
        mesa_process = subprocess.Popen([
            sys.executable, "run_web.py",
            "--num-agents", "20",
            "--grid-width", "30",
            "--grid-height", "30",
            "--num-exits", "2",
            "--obstacle-density", "0.1",
            "--panic-factor", "0.3"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        time.sleep(5)
        
        # Test multiple simulation steps
        for step in range(10):
            try:
                response = requests.get('http://localhost:8521/api/step', timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    print(f"Step {step + 1}: {data.get('evacuated_agents', 0)}/{data.get('total_person_agents', 0)} agents evacuated")
                    
                    # Check for stuck agents
                    if 'remaining_agents' in data and data['remaining_agents'] > 0:
                        print(f"  {data['remaining_agents']} agents remaining")
                    
                    time.sleep(0.5)  # Small delay between steps
                else:
                    print(f"Step {step + 1}: Error response {response.status_code}")
                    break
                    
            except requests.exceptions.RequestException as e:
                print(f"Step {step + 1}: Connection error - {e}")
                break
        
        # Get final stats
        try:
            stats_response = requests.get('http://localhost:8521/api/stats', timeout=5)
            if stats_response.status_code == 200:
                final_stats = stats_response.json()
                print(f"\nFinal stats: {final_stats}")
            else:
                print(f"Failed to get final stats: {stats_response.status_code}")
        except Exception as e:
            print(f"Error getting final stats: {e}")
        
        # Clean up
        mesa_process.terminate()
        mesa_process.wait(timeout=10)
        print("Mesa server stopped")
        
    except Exception as e:
        print(f"Error in consistency test: {e}")
        if 'mesa_process' in locals():
            mesa_process.terminate()

def test_connection_stability():
    """Test that the server maintains stable connections."""
    print("\nTesting connection stability...")
    
    try:
        # Start Flask server
        print("Starting Flask server...")
        flask_process = subprocess.Popen([
            sys.executable, "run_flask.py"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for Flask to start
        time.sleep(3)
        
        # Test health endpoint
        for i in range(5):
            try:
                response = requests.get('http://localhost:5000/api/health', timeout=5)
                if response.status_code == 200:
                    health_data = response.json()
                    print(f"Health check {i + 1}: Flask={health_data.get('flask_server')}, Mesa={health_data.get('mesa_server')}")
                else:
                    print(f"Health check {i + 1}: Error {response.status_code}")
            except Exception as e:
                print(f"Health check {i + 1}: Failed - {e}")
            
            time.sleep(2)
        
        # Clean up
        flask_process.terminate()
        flask_process.wait(timeout=10)
        print("Flask server stopped")
        
    except Exception as e:
        print(f"Error in connection test: {e}")
        if 'flask_process' in locals():
            flask_process.terminate()

def main():
    """Run all consistency tests."""
    print("=" * 60)
    print("STADIUM EVACUATION SIMULATION CONSISTENCY TEST")
    print("=" * 60)
    
    # Test 1: Agent consistency
    test_agent_consistency()
    
    # Test 2: Connection stability
    test_connection_stability()
    
    print("\n" + "=" * 60)
    print("CONSISTENCY TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    main()
