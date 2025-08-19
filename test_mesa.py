import requests
import json

# Test the Mesa server endpoints
base_url = "http://localhost:8521"

endpoints = [
    "/api/stats",
    "/api/step", 
    "/api/grid"
]

for endpoint in endpoints:
    try:
        print(f"\nTesting {endpoint}...")
        response = requests.get(base_url + endpoint, timeout=5)
        print(f"Status: {response.status_code}")
        
        if response.status_code == 200:
            try:
                data = response.json()
                print(f"Response: {json.dumps(data, indent=2)}")
            except:
                print(f"Response text: {response.text[:200]}...")
        else:
            print(f"Error response: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print(f"Connection error for {endpoint}")
    except requests.exceptions.Timeout:
        print(f"Timeout for {endpoint}")
    except Exception as e:
        print(f"Error testing {endpoint}: {e}")
