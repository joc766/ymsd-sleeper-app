#!/usr/bin/env python3
"""
Database Integrity Check Script for YMSD Sleeper App

This script performs comprehensive integrity checks on the SQLite database
to ensure data consistency and database health.
"""

import sqlite3
import os
import sys
from pathlib import Path

def run_basic_integrity_check(db_path):
    """
    Run basic SQLite integrity check
    
    Args:
        db_path (str): Path to the SQLite database file
        
    Returns:
        bool: True if integrity check passes, False otherwise
    """
    print(f"Running basic integrity check on {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("PRAGMA integrity_check")
        result = cursor.fetchone()
        if result[0] == "ok":
            print("✓ Basic integrity check passed")
            return True
        else:
            print(f"✗ Basic integrity check failed: {result[0]}")
            return False
    except Exception as e:
        print(f"✗ Error running basic integrity check: {e}")
        return False
    finally:
        conn.close()

def run_foreign_key_check(db_path):
    """
    Run foreign key constraint check
    
    Args:
        db_path (str): Path to the SQLite database file
        
    Returns:
        bool: True if foreign key check passes, False otherwise
    """
    print(f"Running foreign key check on {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Enable foreign key constraints
        cursor.execute("PRAGMA foreign_keys = ON")
        
        # Check for foreign key violations
        cursor.execute("PRAGMA foreign_key_check")
        violations = cursor.fetchall()
        
        if not violations:
            print("✓ Foreign key check passed")
            return True
        else:
            print(f"✗ Foreign key check failed - {len(violations)} violations found:")
            for violation in violations:
                print(f"  - {violation}")
            return False
    except Exception as e:
        print(f"✗ Error running foreign key check: {e}")
        return False
    finally:
        conn.close()

def check_table_counts(db_path):
    """
    Check table row counts and basic data consistency
    
    Args:
        db_path (str): Path to the SQLite database file
        
    Returns:
        bool: True if table counts look reasonable, False otherwise
    """
    print(f"Checking table counts in {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Get all table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()
        
        print("Table row counts:")
        total_rows = 0
        for table in tables:
            table_name = table[0]
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cursor.fetchone()[0]
            total_rows += count
            print(f"  - {table_name}: {count:,} rows")
        
        print(f"Total rows across all tables: {total_rows:,}")
        
        # Basic sanity checks
        if total_rows == 0:
            print("⚠ Warning: Database appears to be empty")
            return False
        
        # Check for core tables that should have data
        core_tables = ['League', 'User', 'Team']
        for table in core_tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            count = cursor.fetchone()[0]
            if count == 0:
                print(f"⚠ Warning: Core table '{table}' is empty")
        
        print("✓ Table count check completed")
        return True
        
    except Exception as e:
        print(f"✗ Error checking table counts: {e}")
        return False
    finally:
        conn.close()

def check_data_consistency(db_path):
    """
    Check for basic data consistency issues
    
    Args:
        db_path (str): Path to the SQLite database file
        
    Returns:
        bool: True if data consistency checks pass, False otherwise
    """
    print(f"Checking data consistency in {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        issues_found = 0
        
        # Check for orphaned records
        print("Checking for orphaned records...")
        
        # Check for teams without users
        cursor.execute("""
            SELECT COUNT(*) FROM Team t 
            LEFT JOIN User u ON t.UserID = u.UserID 
            WHERE u.UserID IS NULL
        """)
        orphaned_teams = cursor.fetchone()[0]
        if orphaned_teams > 0:
            print(f"  ⚠ Found {orphaned_teams} teams without valid users")
            issues_found += 1
        
        # Check for matchup rosters without valid teams
        cursor.execute("""
            SELECT COUNT(*) FROM MatchupRoster mr 
            LEFT JOIN Team t ON mr.RosterCode = t.RosterCode AND mr.LeagueID = t.LeagueID
            WHERE t.RosterCode IS NULL
        """)
        orphaned_rosters = cursor.fetchone()[0]
        if orphaned_rosters > 0:
            print(f"  ⚠ Found {orphaned_rosters} matchup rosters without valid teams")
            
            # Show specific details about missing teams to help identify departed users
            cursor.execute("""
                SELECT DISTINCT mr.LeagueID, mr.Season, mr.RosterCode, COUNT(*) as matchup_count
                FROM MatchupRoster mr 
                LEFT JOIN Team t ON mr.RosterCode = t.RosterCode AND mr.LeagueID = t.LeagueID
                WHERE t.RosterCode IS NULL
                GROUP BY mr.LeagueID, mr.Season, mr.RosterCode
                ORDER BY mr.LeagueID, mr.Season, mr.RosterCode
            """)
            missing_teams = cursor.fetchall()
            
            print("  Missing teams details:")
            for league_id, season, roster_code, count in missing_teams:
                print(f"    - League {league_id}, Season {season}, Roster {roster_code}: {count} matchups")
                print(f"      → Add to config: DEPARTED_USERS['{league_id}']['{season}'] = [{roster_code}]")
            
            issues_found += 1
        
        # Check for negative values where they shouldn't exist
        print("Checking for invalid numeric values...")
        
        cursor.execute("SELECT COUNT(*) FROM Team WHERE Wins < 0 OR Losses < 0 OR Ties < 0")
        negative_records = cursor.fetchone()[0]
        if negative_records > 0:
            print(f"  ⚠ Found {negative_records} teams with negative win/loss/tie values")
            issues_found += 1
        
        cursor.execute("SELECT COUNT(*) FROM WeeklyStats WHERE Points < 0")
        negative_points = cursor.fetchone()[0]
        if negative_points > 0:
            print(f"  ⚠ Found {negative_points} weekly stats with negative points")
            issues_found += 1
        
        if issues_found == 0:
            print("✓ Data consistency check passed")
            return True
        else:
            print(f"⚠ Data consistency check found {issues_found} potential issues")
            return False
            
    except Exception as e:
        print(f"✗ Error checking data consistency: {e}")
        return False
    finally:
        conn.close()

def run_vacuum(db_path):
    """
    Run VACUUM to optimize database and reclaim space
    
    Args:
        db_path (str): Path to the SQLite database file
    """
    print(f"Running VACUUM on {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("VACUUM")
        print("✓ VACUUM completed successfully")
    except Exception as e:
        print(f"✗ Error running VACUUM: {e}")
    finally:
        conn.close()

def main():
    """Main function to run all database checks"""
    # Get the directory where this script is located
    script_dir = Path(__file__).parent
    db_path = script_dir / "football.sqlite"
    
    if not os.path.exists(db_path):
        print(f"✗ Database file not found: {db_path}")
        return 1
    
    print(f"Checking database: {db_path}")
    print("=" * 50)
    
    all_checks_passed = True
    
    # Run all checks
    checks = [
        ("Basic Integrity", lambda: run_basic_integrity_check(str(db_path))),
        ("Foreign Keys", lambda: run_foreign_key_check(str(db_path))),
        ("Table Counts", lambda: check_table_counts(str(db_path))),
        ("Data Consistency", lambda: check_data_consistency(str(db_path))),
    ]
    
    for check_name, check_func in checks:
        print(f"\n--- {check_name} Check ---")
        if not check_func():
            all_checks_passed = False
    
    # Run VACUUM at the end
    print(f"\n--- Database Optimization ---")
    run_vacuum(str(db_path))
    
    print("\n" + "=" * 50)
    if all_checks_passed:
        print("✓ All database checks passed!")
        return 0
    else:
        print("⚠ Some database checks failed - review the output above")
        return 1

if __name__ == "__main__":
    sys.exit(main())
