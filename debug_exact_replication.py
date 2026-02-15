#!/usr/bin/env python3
"""Debug script to replicate exactly what update_database.py does"""

import subprocess
import sys
from pathlib import Path

# Add src to path for imports and get project root
PROJECT_ROOT = Path(__file__).parent

def main():
    print("Replicating exact update_database.py call...")
    print(f"Working directory: {PROJECT_ROOT}")
    
    # Remove checkpoint file
    checkpoint_file = PROJECT_ROOT / 'output/sec_data_checkpoint.json'
    if checkpoint_file.exists():
        checkpoint_file.unlink()
        print(f"Removed checkpoint file: {checkpoint_file}")
    
    # Exact same command as update_database.py
    cmd = ['python', str(PROJECT_ROOT / 'src/processors/SEC_api_update.py')]
    print(f"Running command: {' '.join(cmd)}")
    print(f"Working directory: {PROJECT_ROOT}")
    
    # Start the process with real-time output capture (same as update script)
    process = subprocess.Popen(
        cmd, 
        stdout=subprocess.PIPE, 
        stderr=subprocess.STDOUT,  # Merge stderr into stdout for combined output
        text=True, 
        bufsize=1,  # Line buffered
        universal_newlines=True,
        cwd=PROJECT_ROOT  # This is the key difference!
    )
    
    line_count = 0
    try:
        # Read output line by line in real-time
        while True:
            line = process.stdout.readline()
            if not line:
                break
            
            line = line.strip()
            if line:
                line_count += 1
                print(f"[{line_count:3d}] {line}")
                
                # Stop after seeing the first few batches to understand the pattern
                if line_count > 20 and 'Processing batch' in line:
                    print("\n*** Stopping after seeing initial processing pattern ***")
                    process.terminate()
                    break
                    
    except KeyboardInterrupt:
        process.terminate()
        print("\nInterrupted by user")

if __name__ == "__main__":
    main()