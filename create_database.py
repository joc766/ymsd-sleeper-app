#!/usr/bin/env python3
"""
Database Creation Script for YMSD Sleeper App

This script creates a new SQLite database with the schema defined in schema.sql.
It should be run when setting up a new database or when you need to recreate
the database from scratch.
"""

import sqlite3
import os
import sys
from pathlib import Path

def create_database(db_path, schema_path):
    """
    Create a new SQLite database with the schema from schema.sql
    
    Args:
        db_path (str): Path to the SQLite database file
        schema_path (str): Path to the schema.sql file
    """
    # Remove existing database if it exists
    if os.path.exists(db_path):
        print(f"Removing existing database at {db_path}")
        os.remove(db_path)
    
    # Read the schema file
    if not os.path.exists(schema_path):
        raise FileNotFoundError(f"Schema file not found: {schema_path}")
    
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
    
    # Create the database and execute schema
    print(f"Creating new database at {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Execute the schema SQL
        cursor.executescript(schema_sql)
        conn.commit()
        print("Database schema created successfully")
        
        # Verify tables were created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        print(f"Created {len(tables)} tables:")
        for table in tables:
            print(f"  - {table[0]}")
            
    except Exception as e:
        print(f"Error creating database: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def run_integrity_check(db_path):
    """
    Run SQLite integrity check on the database
    
    Args:
        db_path (str): Path to the SQLite database file
    """
    print(f"Running integrity check on {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()
        if result[0] == "ok":
            print("✓ Database integrity check passed")
            return True
        else:
            print(f"✗ Database integrity check failed: {result[0]}")
            return False
    except Exception as e:
        print(f"✗ Error running integrity check: {e}")
        return False
    finally:
        conn.close()

def main():
    """Main function to create database and run integrity check"""
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    db_path = script_dir / "football.sqlite"
    schema_path = script_dir / "schema.sql"
    
    try:
        # Create the database
        create_database(str(db_path), str(schema_path))
        
        # Run integrity check
        if run_integrity_check(str(db_path)):
            print("\n✓ Database creation completed successfully!")
            return 0
        else:
            print("\n✗ Database creation completed but integrity check failed!")
            return 1
            
    except Exception as e:
        print(f"\n✗ Database creation failed: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
