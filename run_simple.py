#!/usr/bin/env python3
"""
Simple command-line version of the Stadium Evacuation Simulation.

This script runs the simulation without the web UI to test core functionality.
"""

import sys
import os
import time

# Add the app directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

from app.model import StadiumEvacuationModel
from app.agents import PersonAgent, StaffAgent, HazardAgent

def run_simulation(config_path: str, max_steps: int = 100):
    """
    Run the simulation for a specified number of steps.
    
    Parameters
    ----------
    config_path : str
        Path to the configuration file.
    max_steps : int
        Maximum number of simulation steps to run.
    """
    print(f"🚀 Starting Stadium Evacuation Simulation...")
    print(f"📁 Configuration: {config_path}")
    print(f"⏱️  Max Steps: {max_steps}")
    print("=" * 60)
    
    try:
        # Create the model
        print("🔧 Creating simulation model...")
        model = StadiumEvacuationModel(config_path)
        print(f"✅ Model created successfully!")
        print(f"   Grid: {model.grid.width} × {model.grid.height}")
        print(f"   Total Agents: {len(model.schedule.agents)}")
        print(f"   Person Agents: {len([a for a in model.schedule.agents if isinstance(a, PersonAgent)])}")
        print(f"   Staff Agents: {len([a for a in model.schedule.agents if isinstance(a, StaffAgent)])}")
        print(f"   Hazard Agents: {len([a for a in model.schedule.agents if isinstance(a, HazardAgent)])}")
        print()
        
        # Run simulation steps
        print("🏃 Running simulation...")
        start_time = time.time()
        
        for step in range(max_steps):
            if not model.running:
                print(f"✅ Simulation completed at step {step}")
                break
                
            model.step()
            
            # Print progress every 10 steps
            if step % 10 == 0:
                person_agents = [a for a in model.schedule.agents if isinstance(a, PersonAgent)]
                evacuated = [a for a in person_agents if a.status == 'exited']
                panicked = [a for a in person_agents if hasattr(a, 'is_panicked') and a.is_panicked]
                
                progress = len(evacuated) / len(person_agents) if person_agents else 0
                panic_rate = len(panicked) / len(person_agents) if person_agents else 0
                
                print(f"Step {step:3d}: Progress: {progress:6.1%} | Evacuated: {len(evacuated):3d}/{len(person_agents):3d} | Panic: {panic_rate:6.1%}")
        
        end_time = time.time()
        simulation_time = end_time - start_time
        
        print()
        print("📊 Simulation Results:")
        print("=" * 40)
        
        # Final statistics
        person_agents = [a for a in model.schedule.agents if isinstance(a, PersonAgent)]
        evacuated = [a for a in person_agents if a.status == 'exited']
        panicked = [a for a in person_agents if hasattr(a, 'is_panicked') and a.is_panicked]
        
        print(f"Total Steps: {model.step_count}")
        print(f"Simulation Time: {simulation_time:.2f} seconds")
        print(f"Total Agents: {len(person_agents)}")
        print(f"Evacuated: {len(evacuated)}")
        print(f"Remaining: {len(person_agents) - len(evacuated)}")
        print(f"Panic Rate: {len(panicked) / len(person_agents):.1%}" if person_agents else "Panic Rate: N/A")
        print(f"Evacuation Progress: {len(evacuated) / len(person_agents):.1%}" if person_agents else "Progress: N/A")
        
        if model.running:
            print(f"⏰ Simulation stopped at step limit: {max_steps}")
        else:
            print(f"✅ All agents evacuated successfully!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error running simulation: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """Main function to run the simulation."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Stadium Evacuation Simulation (Command Line)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_simple.py                                    # Run demo with 100 steps
  python run_simple.py --config configs/params_production.json  # Run production scenario
  python run_simple.py --steps 200                       # Run for 200 steps
        """
    )
    
    parser.add_argument(
        '--config',
        default='configs/params_demo.json',
        help='Path to configuration JSON file (default: configs/params_demo.json)'
    )
    
    parser.add_argument(
        '--steps',
        type=int,
        default=100,
        help='Maximum number of simulation steps (default: 100)'
    )
    
    args = parser.parse_args()
    
    # Check if config file exists
    if not os.path.exists(args.config):
        print(f"❌ Error: Configuration file '{args.config}' not found.")
        print("Available configs:")
        for config_file in os.listdir('configs'):
            if config_file.endswith('.json'):
                print(f"  - configs/{config_file}")
        sys.exit(1)
    
    # Run the simulation
    success = run_simulation(args.config, args.steps)
    
    if success:
        print("\n🎉 Simulation completed successfully!")
        print("\nTo run with web UI (when available):")
        print("  python run.py --config", args.config)
    else:
        print("\n❌ Simulation failed!")
        sys.exit(1)

if __name__ == "__main__":
    main()
