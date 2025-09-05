#!/usr/bin/env python3
"""
Main Runner Script for YMSD Sleeper App

This script provides a command-line interface to manage the Sleeper database.
It can create the database, update it with fresh data, run integrity checks,
or perform a complete workflow.

Usage:
    python run_sleeper_app.py create    # Create new database
    python run_sleeper_app.py update    # Update existing database
    python run_sleeper_app.py check     # Run integrity checks
    python run_sleeper_app.py full      # Create/update + check (full workflow)
    python run_sleeper_app.py --help    # Show help
"""

import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

def run_script(script_name, description=""):
    """
    Run a Python script and return the exit code
    
    Args:
        script_name (str): Name of the script to run (without .py extension)
        description (str): Description of what the script does
        
    Returns:
        int: Exit code from the script (0 for success, non-zero for failure)
    """
    script_path = Path(__file__).parent / f"{script_name}.py"
    
    if not script_path.exists():
        print(f"✗ Script not found: {script_path}")
        return 1
    
    print(f"Running {script_name}.py...")
    if description:
        print(f"  {description}")
    print()
    
    try:
        result = subprocess.run([sys.executable, str(script_path)], 
                              capture_output=False, 
                              text=True)
        return result.returncode
    except Exception as e:
        print(f"✗ Error running {script_name}.py: {e}")
        return 1

def create_database():
    """Create a new database"""
    print("=" * 60)
    print("CREATING NEW DATABASE")
    print("=" * 60)
    return run_script("create_database", "Creating database with schema from schema.sql")

def update_database():
    """Update the database with fresh data"""
    print("=" * 60)
    print("UPDATING DATABASE")
    print("=" * 60)
    return run_script("update_database", "Updating database with fresh data from Sleeper API")

def check_database():
    """Run integrity checks on the database"""
    print("=" * 60)
    print("CHECKING DATABASE")
    print("=" * 60)
    return run_script("check_database", "Running comprehensive database integrity checks")

def full_workflow():
    """Run the complete workflow: create/update + check"""
    print("=" * 60)
    print("FULL WORKFLOW - CREATE/UPDATE + CHECK")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Check if database exists
    db_path = Path(__file__).parent / "football.sqlite"
    if db_path.exists():
        print("Database exists - running update workflow")
        print()
        
        # Update database
        update_result = update_database()
        if update_result != 0:
            print("\n✗ Update failed - stopping workflow")
            return update_result
        
        print("\n" + "=" * 60)
        
        # Check database
        check_result = check_database()
        if check_result != 0:
            print("\n⚠ Update succeeded but integrity check found issues")
            return check_result
        
    else:
        print("Database does not exist - running create workflow")
        print()
        
        # Create database
        create_result = create_database()
        if create_result != 0:
            print("\n✗ Database creation failed - stopping workflow")
            return create_result
        
        print("\n" + "=" * 60)
        
        # Update database
        update_result = update_database()
        if update_result != 0:
            print("\n✗ Update failed - stopping workflow")
            return update_result
        
        print("\n" + "=" * 60)
        
        # Check database
        check_result = check_database()
        if check_result != 0:
            print("\n⚠ Update succeeded but integrity check found issues")
            return check_result
    
    print(f"\n✓ Full workflow completed successfully!")
    print(f"Finished at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    return 0

def show_status():
    """Show the current status of the database"""
    print("=" * 60)
    print("DATABASE STATUS")
    print("=" * 60)
    
    db_path = Path(__file__).parent / "football.sqlite"
    schema_path = Path(__file__).parent / "schema.sql"
    
    print(f"Database file: {db_path}")
    if db_path.exists():
        size = db_path.stat().st_size
        print(f"  Status: ✓ Exists ({size:,} bytes)")
        print(f"  Modified: {datetime.fromtimestamp(db_path.stat().st_mtime).strftime('%Y-%m-%d %H:%M:%S')}")
    else:
        print(f"  Status: ✗ Not found")
    
    print(f"\nSchema file: {schema_path}")
    if schema_path.exists():
        print(f"  Status: ✓ Exists")
    else:
        print(f"  Status: ✗ Not found")
    
    # Check config
    try:
        from config import get_league_ids, validate_config
        print(f"\nConfiguration:")
        print(f"  League IDs: {get_league_ids()}")
        errors = validate_config()
        if errors:
            print(f"  Status: ✗ Configuration errors found")
            for error in errors:
                print(f"    - {error}")
        else:
            print(f"  Status: ✓ Valid")
    except ImportError:
        print(f"\nConfiguration: ✗ config.py not found")
    except Exception as e:
        print(f"\nConfiguration: ✗ Error loading config: {e}")

def main():
    """Main function with command-line argument parsing"""
    parser = argparse.ArgumentParser(
        description="YMSD Sleeper App Database Manager",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_sleeper_app.py create    # Create new database
  python run_sleeper_app.py update    # Update existing database  
  python run_sleeper_app.py check     # Run integrity checks
  python run_sleeper_app.py full      # Complete workflow
  python run_sleeper_app.py status    # Show database status
        """
    )
    
    parser.add_argument(
        'command',
        choices=['create', 'update', 'check', 'full', 'status'],
        help='Command to execute'
    )
    
    args = parser.parse_args()
    
    # Execute the requested command
    if args.command == 'create':
        return create_database()
    elif args.command == 'update':
        return update_database()
    elif args.command == 'check':
        return check_database()
    elif args.command == 'full':
        return full_workflow()
    elif args.command == 'status':
        show_status()
        return 0

if __name__ == "__main__":
    sys.exit(main())
