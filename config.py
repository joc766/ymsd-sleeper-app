"""
Configuration file for YMSD Sleeper App

This file contains all the configuration settings for the application,
including database paths, league IDs, and other settings.
"""

import os
import sys
from pathlib import Path

# Get the directory where this script is located
BASE_DIR = Path(__file__).parent

# Database Configuration
DATABASE_PATH = BASE_DIR / "football.sqlite"
SCHEMA_PATH = BASE_DIR / "schema.sql"

# League Configuration
# Add your league IDs here - the script will process them in order (newest to oldest)
LEAGUE_IDS = [
    '1219656680917176320',  # Latest league
    # Add more league IDs here as needed
    # '1120774194318479360',
    # '868563615295410176', 
    # '990267272524541952',
]

# Departed Users Configuration
# Users who left the league but should still be included in historical data
# Format: {league_id: {season: [list of roster_codes]}}
DEPARTED_USERS = {
    '1219656680917176320': {
        # '2022': [roster_code_1, roster_code_2],  # Add roster codes for departed users in 2022
        # '2023': [roster_code_3],  # Add roster codes for departed users in 2023
    },
    '868563615295410176': {
        '2022': [10],  # Departed user with roster code 10 in 2022
    },
    # Add more leagues and their departed users as needed
    # '1120774194318479360': {
    #     '2022': [roster_code_1, roster_code_2],
    # },
}

# Sleeper API Configuration
SLEEPER_BASE_URL = "https://api.sleeper.app/v1"
REQUEST_TIMEOUT = 30  # seconds
MAX_RETRIES = 3

# Data Processing Configuration
LOAD_PLAYERS_ON_UPDATE = True  # Whether to load player data during updates
LIMIT_PLAYERS_TO_EXISTING = True  # Only load players that are referenced in the database

# Logging Configuration
LOG_LEVEL = "INFO"  # DEBUG, INFO, WARNING, ERROR
LOG_TO_FILE = True
LOG_FILE_PATH = BASE_DIR / "sleeper_app.log"

# Performance Configuration
BATCH_SIZE = 1000  # For bulk database operations
ENABLE_VACUUM_AFTER_UPDATE = True  # Run VACUUM after each update

# Validation Configuration
RUN_INTEGRITY_CHECK_AFTER_UPDATE = True
RUN_FOREIGN_KEY_CHECK = True
RUN_DATA_CONSISTENCY_CHECK = True

def get_database_path():
    """Get the database path, creating parent directories if needed"""
    db_path = Path(DATABASE_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    return str(db_path)

def get_schema_path():
    """Get the schema file path"""
    return str(SCHEMA_PATH)

def get_league_ids():
    """Get the list of league IDs to process"""
    return LEAGUE_IDS.copy()

def get_latest_league_id():
    """Get the latest (first) league ID"""
    return LEAGUE_IDS[0] if LEAGUE_IDS else None

def get_departed_users(league_id, season=None):
    """
    Get the list of departed roster codes for a specific league and season
    
    Args:
        league_id (str): The league ID
        season (str, optional): The season. If None, returns all seasons for the league
        
    Returns:
        list: List of roster codes for departed users
    """
    league_departed = DEPARTED_USERS.get(league_id, {})
    
    if season is None:
        # Return all roster codes across all seasons
        all_roster_codes = []
        for season_roster_codes in league_departed.values():
            all_roster_codes.extend(season_roster_codes)
        return all_roster_codes
    
    return league_departed.get(season, [])

def validate_config():
    """Validate the configuration settings"""
    errors = []
    
    # Check if schema file exists
    if not SCHEMA_PATH.exists():
        errors.append(f"Schema file not found: {SCHEMA_PATH}")
    
    # Check if league IDs are provided
    if not LEAGUE_IDS:
        errors.append("No league IDs configured")
    
    # Check if database directory is writable
    try:
        db_path = Path(DATABASE_PATH)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        # Try to create a test file
        test_file = db_path.parent / ".test_write"
        test_file.touch()
        test_file.unlink()
    except Exception as e:
        errors.append(f"Cannot write to database directory: {e}")
    
    return errors

if __name__ == "__main__":
    # Validate configuration when run directly
    errors = validate_config()
    if errors:
        print("Configuration validation failed:")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)
    else:
        print("Configuration validation passed!")
        print(f"Database path: {get_database_path()}")
        print(f"Schema path: {get_schema_path()}")
        print(f"League IDs: {get_league_ids()}")
        print(f"Latest league ID: {get_latest_league_id()}")
