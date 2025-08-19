#!/usr/bin/env python3
"""
Test script to verify that removing emojis fixed the Unicode encoding issues.
"""

import json
import requests
import subprocess
import time
import sys

def test_grid_data_encoding():
    """Test that grid data can be properly encoded without Unicode issues."""
    print("Testing grid data encoding...")
    
    try:
        # Start Mesa server
        print("Starting Mesa server...")
        mesa_process = subprocess.Popen([
            sys.executable, "run_web.py",
            "--num-agents", "10",
            "--grid-width", "20",
            "--grid-height", "20",
            "--num-exits", "2",
            "--obstacle-density", "0.1",
            "--panic-factor", "0.3"
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait for server to start
        time.sleep(8)
        
        # Test grid endpoint
        try:
            response = requests.get('http://localhost:8521/api/grid', timeout=5)
            if response.status_code == 200:
                grid_data = response.json()
                print(f"✅ Grid endpoint working - Status: {response.status_code}")
                print(f"✅ Grid dimensions: {grid_data['width']}x{grid_data['height']}")
                print(f"✅ Grid data length: {len(str(grid_data))}")
                
                # Check for any Unicode characters in agent text
                unicode_chars = []
                for cell in grid_data['grid']:
                    for agent in cell['agents']:
                        if 'text' in agent:
                            text = agent['text']
                            if any(ord(char) > 127 for char in text):
                                unicode_chars.append(text)
                
                if unicode_chars:
                    print(f"⚠️  Found Unicode characters: {unicode_chars}")
                else:
                    print("✅ No Unicode characters found - using simple ASCII")
                
                # Test step endpoint
                step_response = requests.get('http://localhost:8521/api/step', timeout=5)
                if step_response.status_code == 200:
                    print("✅ Step endpoint working")
                    step_data = step_response.json()
                    print(f"✅ Step data: {step_data.get('step_count', 'N/A')}")
                else:
                    print(f"❌ Step endpoint failed: {step_response.status_code}")
                
            else:
                print(f"❌ Grid endpoint failed: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Connection error: {e}")
        
        # Clean up
        mesa_process.terminate()
        mesa_process.wait(timeout=10)
        print("Mesa server stopped")
        
    except Exception as e:
        print(f"❌ Error in test: {e}")
        if 'mesa_process' in locals():
            mesa_process.terminate()

def main():
    """Run the Unicode fix test."""
    print("=" * 60)
    print("UNICODE ENCODING FIX TEST")
    print("=" * 60)
    
    test_grid_data_encoding()
    
    print("\n" + "=" * 60)
    print("TEST COMPLETED")
    print("=" * 60)

if __name__ == "__main__":
    main()

