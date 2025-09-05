#!/usr/bin/env python3
"""
Database Update Script for YMSD Sleeper App

This script updates the SQLite database with fresh data from the Sleeper API
using the get_data.py module. It includes proper error handling and logging.
"""

import os
import sys
import traceback
from pathlib import Path
from datetime import datetime

# Add the current directory to Python path so we can import get_data
sys.path.insert(0, str(Path(__file__).parent))

def update_database():
    """
    Update the database with fresh data from Sleeper API
    
    Returns:
        bool: True if update was successful, False otherwise
    """
    print("=" * 60)
    print("YMSD SLEEPER APP - DATABASE UPDATE")
    print("=" * 60)
    print(f"Update started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    try:
        # Import and run the main function from get_data
        from get_data import main as get_data_main
        
        print("Starting data update from Sleeper API...")
        get_data_main()
        
        print("\n✓ Database update completed successfully!")
        return True
        
    except ImportError as e:
        print(f"✗ Error importing get_data module: {e}")
        print("Make sure get_data.py is in the same directory as this script")
        return False
        
    except Exception as e:
        print(f"✗ Error updating database: {e}")
        print("\nFull error details:")
        traceback.print_exc()
        return False

def check_database_exists(db_path):
    """
    Check if the database file exists
    
    Args:
        db_path (str): Path to the database file
        
    Returns:
        bool: True if database exists, False otherwise
    """
    if not os.path.exists(db_path):
        print(f"✗ Database file not found: {db_path}")
        print("Please run create_database.py first to create the database")
        return False
    return True

def main():
    """Main function to update the database"""
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    db_path = script_dir / "football.sqlite"
    
    # Check if database exists
    if not check_database_exists(str(db_path)):
        return 1
    
    # Update the database
    if update_database():
        print(f"\nUpdate completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        return 0
    else:
        print(f"\nUpdate failed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
