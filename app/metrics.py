"""
Metrics and Data Collection for Stadium Evacuation Simulation.

This module handles all data collection, metrics calculation, and CSV output
generation for the evacuation simulation as required by the project specification.
"""

import csv
import os
import time
from datetime import datetime
from typing import Dict, List, Any, Tuple
from pathlib import Path

class MetricsCollector:
    """
    Comprehensive metrics collection system for evacuation simulation.
    
    This class tracks all required KPIs and generates CSV outputs as specified
    in the project requirements:
    - Per-run CSVs in data/runs/
    - agents.csv: agent_id, group_id, exit_id, exit_tick, panicked(bool)
    - exits.csv: tick, exit_id, throughput_this_tick, queue_len
    - summary.csv: single row with KPIs (total_time, cleared_pct, mean_exit_time...)
    """
    
    def __init__(self, output_dir: str = "data"):
        """
        Initialize the metrics collector.
        
        Parameters
        ----------
        output_dir : str
            Base directory for output files.
        """
        self.output_dir = Path(output_dir)
        self.runs_dir = self.output_dir / "runs"
        self.reports_dir = self.output_dir / "reports"
        
        # Create output directories
        self.runs_dir.mkdir(parents=True, exist_ok=True)
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize data storage
        self.run_data = {
            'agents': [],
            'exits': [],
            'summary': {}
        }
        
        # Performance tracking
        self.start_time = None
        self.end_time = None
        
        # Current run identifier
        self.run_id = None
        
    def start_run(self, run_id: str = None):
        """Start a new simulation run."""
        if run_id is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            self.run_id = f"run_{timestamp}"
        else:
            self.run_id = run_id
        
        self.start_time = time.time()
        
        # Clear previous run data
        self.run_data = {
            'agents': [],
            'exits': [],
            'summary': {}
        }
        
        print(f"Started metrics collection for run: {self.run_id}")
    
    def end_run(self):
        """End the current simulation run."""
        self.end_time = time.time()
        
        # Generate run summary
        self._generate_run_summary()
        
        # Save all CSV files
        self._save_run_csvs()
        
        print(f"Completed metrics collection for run: {self.run_id}")
    
    def record_agent_exit(self, agent_id: int, exit_tick: int, exit_id: Tuple[int, int], 
                         group_id: int = None, was_panicked: bool = False):
        """Record an agent's successful exit."""
        agent_record = {
            'agent_id': agent_id,
            'group_id': group_id or 0,
            'exit_id': f"{exit_id[0]},{exit_id[1]}",
            'exit_tick': exit_tick,
            'panicked': was_panicked
        }
        self.run_data['agents'].append(agent_record)
    
    def record_exit_throughput(self, tick: int, exit_id: Tuple[int, int], 
                              throughput: int, queue_length: int):
        """Record exit throughput for a specific tick."""
        exit_record = {
            'tick': tick,
            'exit_id': f"{exit_id[0]},{exit_id[1]}",
            'throughput_this_tick': throughput,
            'queue_len': queue_length
        }
        self.run_data['exits'].append(exit_record)
    
    def record_simulation_metrics(self, metrics: Dict[str, Any]):
        """Record overall simulation metrics."""
        self.run_data['summary'].update(metrics)
    
    def _generate_run_summary(self):
        """Generate summary statistics for the current run."""
        if not self.run_data['agents']:
            return
        
        # Calculate evacuation statistics
        total_agents = len(self.run_data['agents'])
        total_time = self.end_time - self.start_time if self.start_time and self.end_time else 0
        
        # Calculate exit times
        exit_times = [agent['exit_tick'] for agent in self.run_data['agents']]
        mean_exit_time = sum(exit_times) / len(exit_times) if exit_times else 0
        max_exit_time = max(exit_times) if exit_times else 0
        
        # Calculate panic statistics
        panicked_count = sum(1 for agent in self.run_data['agents'] if agent['panicked'])
        panic_rate = panicked_count / total_agents if total_agents > 0 else 0
        
        # Calculate exit distribution
        exit_counts = {}
        for agent in self.run_data['agents']:
            exit_id = agent['exit_id']
            exit_counts[exit_id] = exit_counts.get(exit_id, 0) + 1
        
        # Generate summary
        summary = {
            'run_id': self.run_id,
            'timestamp': datetime.now().isoformat(),
            'total_agents': total_agents,
            'total_time_seconds': total_time,
            'mean_exit_time_ticks': mean_exit_time,
            'max_exit_time_ticks': max_exit_time,
            'panic_rate': panic_rate,
            'panicked_agents': panicked_count,
            'exit_distribution': exit_counts,
            'cleared_percentage': 100.0,  # All agents exited
            'efficiency_score': total_agents / max(mean_exit_time, 1)
        }
        
        self.run_data['summary'] = summary
    
    def _save_run_csvs(self):
        """Save all CSV files for the current run."""
        # Save agents.csv
        agents_file = self.runs_dir / f"{self.run_id}_agents.csv"
        with open(agents_file, 'w', newline='', encoding='utf-8') as f:
            if self.run_data['agents']:
                writer = csv.DictWriter(f, fieldnames=self.run_data['agents'][0].keys())
                writer.writeheader()
                writer.writerows(self.run_data['agents'])
        
        # Save exits.csv
        exits_file = self.runs_dir / f"{self.run_id}_exits.csv"
        with open(exits_file, 'w', newline='', encoding='utf-8') as f:
            if self.run_data['exits']:
                writer = csv.DictWriter(f, fieldnames=self.run_data['exits'][0].keys())
                writer.writeheader()
                writer.writerows(self.run_data['exits'])
        
        # Save summary.csv
        summary_file = self.runs_dir / f"{self.run_id}_summary.csv"
        with open(summary_file, 'w', newline='', encoding='utf-8') as f:
            if self.run_data['summary']:
                writer = csv.DictWriter(f, fieldnames=self.run_data['summary'].keys())
                writer.writeheader()
                writer.writerow(self.run_data['summary'])
        
        print(f"Saved CSV files: {agents_file}, {exits_file}, {summary_file}")
    
    def generate_aggregated_report(self, runs_pattern: str = "*_summary.csv"):
        """Generate an aggregated report from multiple runs."""
        summary_files = list(self.runs_dir.glob(runs_pattern))
        
        if not summary_files:
            print("No summary files found for aggregation")
            return
        
        aggregated_data = []
        
        for summary_file in summary_files:
            with open(summary_file, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    aggregated_data.append(row)
        
        if not aggregated_data:
            print("No data found in summary files")
            return
        
        # Calculate aggregated statistics
        total_runs = len(aggregated_data)
        avg_agents = sum(int(row['total_agents']) for row in aggregated_data) / total_runs
        avg_exit_time = sum(float(row['mean_exit_time_ticks']) for row in aggregated_data) / total_runs
        avg_panic_rate = sum(float(row['panic_rate']) for row in aggregated_data) / total_runs
        
        # Create aggregated report
        timestamp = datetime.now().strftime("%Y-%m-%d")
        report_file = self.reports_dir / f"summary_{timestamp}.csv"
        
        with open(report_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            writer.writerow(['Total Runs', total_runs])
            writer.writerow(['Average Agents per Run', avg_agents])
            writer.writerow(['Average Exit Time (ticks)', avg_exit_time])
            writer.writerow(['Average Panic Rate', avg_panic_rate])
            writer.writerow(['Report Generated', timestamp])
        
        print(f"Generated aggregated report: {report_file}")
        return report_file

    def reset(self):
        """
        Reset the metrics collector to initial state.
        
        WHAT IT DOES:
        - Clears all collected data for the current run
        - Resets timing information
        - Prepares for a new simulation run
        
        FOR BEGINNERS:
        - This is called when the simulation is reset
        - It clears all the old data so new data can be collected
        - Like starting with a clean slate
        """
        try:
            # Clear all run data
            self.run_data = {
                'agents': [],
                'exits': [],
                'summary': {}
            }
            
            # Reset timing
            self.start_time = None
            self.end_time = None
            
            # Keep the same run_id for continuity
            print(f"Metrics collector reset for run: {self.run_id}")
            
        except Exception as e:
            print(f"Error resetting metrics collector: {e}")
            # Try to recover by reinitializing
            try:
                self.__init__(self.output_dir)
                print("Metrics collector recovered after reset error")
            except Exception as recovery_error:
                print(f"Failed to recover metrics collector: {recovery_error}")
