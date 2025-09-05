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

# S3 Upload Configuration
S3_ENABLED = True  # Set to True to enable S3 uploads
S3_BUCKET_NAME = "ymsd-football"  # Your S3 bucket name
S3_PREFIX = "sleeper-snapshots/"  # Prefix for uploaded files
S3_REGION = "us-east-1"  # AWS region
S3_UPLOAD_AFTER_UPDATE = False  # Upload after successful database updates (manual only)
S3_UPLOAD_AFTER_CREATE = False  # Upload after database creation (manual only)

# AWS Credentials (set via environment variables or AWS config)
# AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY should be set in environment
# or use AWS CLI configuration: aws configure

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

def get_s3_config():
    """Get S3 configuration settings"""
    return {
        'enabled': S3_ENABLED,
        'bucket_name': S3_BUCKET_NAME,
        'prefix': S3_PREFIX,
        'region': S3_REGION,
        'upload_after_update': S3_UPLOAD_AFTER_UPDATE,
        'upload_after_create': S3_UPLOAD_AFTER_CREATE
    }

def is_s3_enabled():
    """Check if S3 uploads are enabled and properly configured"""
    if not S3_ENABLED:
        return False
    
    if not S3_BUCKET_NAME:
        return False
    
    return True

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
    
    # Check S3 configuration if enabled
    if S3_ENABLED:
        if not S3_BUCKET_NAME:
            errors.append("S3 is enabled but S3_BUCKET_NAME is not configured")
        
        # Check if AWS credentials are available
        try:
            import boto3
            # Try to create a session to validate credentials
            session = boto3.Session()
            credentials = session.get_credentials()
            if not credentials:
                errors.append("S3 is enabled but AWS credentials not found. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables or run 'aws configure'")
        except ImportError:
            errors.append("S3 is enabled but boto3 is not installed. Run 'pip install boto3'")
        except Exception as e:
            errors.append(f"S3 configuration error: {e}")
    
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
