#!/usr/bin/env python3
"""Debug script to trace what SEC API updater is actually doing"""

import sys
sys.path.insert(0, 'src/processors')

from SEC_api_update import SECDataUpdater
import os

def main():
    print("Testing SEC API updater...")
    
    # Remove any checkpoint file
    checkpoint_file = 'output/sec_data_checkpoint.json'
    if os.path.exists(checkpoint_file):
        os.remove(checkpoint_file)
        print(f"Removed existing checkpoint file: {checkpoint_file}")
    
    # Create updater and test the data fetch
    updater = SECDataUpdater()
    
    # Let's manually call the update_sec_data method to see what happens
    print("\nCalling update_sec_data method...")
    
    # Simulate the exact same call from the main execution
    success = updater.update_sec_data(None)  # No checkpoint file
    
    print(f"Update completed with success: {success}")

if __name__ == "__main__":
    main()