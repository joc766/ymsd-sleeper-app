# YMSD Sleeper App

A Python application for managing fantasy football data from the Sleeper API and storing it in a SQLite database.

## Overview

This application provides a complete workflow for:
- Creating a SQLite database with the proper schema
- Updating the database with fresh data from the Sleeper API
- Running integrity checks to ensure data consistency
- Managing multiple leagues and seasons

## Files

### Core Scripts
- `run_sleeper_app.py` - Main command-line interface for all operations
- `create_database.py` - Creates a new database with the schema from `schema.sql`
- `update_database.py` - Updates the database with fresh data from Sleeper API
- `check_database.py` - Runs comprehensive integrity checks on the database
- `get_data.py` - Core data processing logic (your existing script)
- `sleeper_api.py` - Sleeper API wrapper functions

### Configuration
- `config.py` - Configuration file for database paths, league IDs, and settings
- `schema.sql` - Database schema definition
- `requirements.txt` - Python dependencies

## Quick Start

### 1. Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Check configuration
python run_sleeper_app.py status
```

### 2. Create Database (First Time)
```bash
# Create a new database with the schema
python run_sleeper_app.py create
```

### 3. Update Database
```bash
# Update with fresh data from Sleeper API
python run_sleeper_app.py update
```

### 4. Run Integrity Checks
```bash
# Check database integrity and data consistency
python run_sleeper_app.py check
```

### 5. Full Workflow
```bash
# Complete workflow: create/update + check
python run_sleeper_app.py full
```

### 6. S3 Upload (Optional)
```bash
# Upload current database snapshot to S3
python run_sleeper_app.py upload

# List recent S3 snapshots
python run_sleeper_app.py list-snapshots
```

## Configuration

Edit `config.py` to customize:

### League IDs
```python
LEAGUE_IDS = [
    '1219656680917176320',  # Your latest league
    # Add more league IDs here
]
```

### Database Path
```python
DATABASE_PATH = BASE_DIR / "football.sqlite"
```

### Other Settings
- `LOAD_PLAYERS_ON_UPDATE` - Whether to load player data during updates
- `RUN_INTEGRITY_CHECK_AFTER_UPDATE` - Whether to run checks after updates
- `BATCH_SIZE` - For bulk database operations

### S3 Upload Settings
```python
S3_ENABLED = True  # Set to True to enable S3 uploads
S3_BUCKET_NAME = "your-bucket-name"  # Your S3 bucket name
S3_PREFIX = "sleeper-snapshots/"  # Prefix for uploaded files
S3_REGION = "us-east-1"  # AWS region
S3_UPLOAD_AFTER_UPDATE = False  # Upload after successful database updates (manual only)
S3_UPLOAD_AFTER_CREATE = False  # Upload after database creation (manual only)
```

## Departed Users

The app handles users who left your league but still have historical data (matchups, stats, etc.) that needs to be preserved.

### Configuration

Add departed users to `config.py` by league, season, and roster code:

```python
DEPARTED_USERS = {
    '1219656680917176320': {
        # '2022': [roster_code_1, roster_code_2],  # Departed users in 2022
        # '2023': [roster_code_3],  # Departed users in 2023
    },
    '868563615295410176': {
        '2022': [10],  # User with roster code 10 left in 2022
    },
}
```

### How It Works

1. **Automatic Detection**: When you run `python run_sleeper_app.py check`, the integrity check will identify missing users and show you exactly what to add:
   ```
   ⚠ Found 17 matchup rosters without valid teams
   Missing teams details:
     - League 868563615295410176, Season 2022, Roster 10: 17 matchups
       → Add to config: DEPARTED_USERS['868563615295410176']['2022'] = [10]
   ```

2. **Automatic Handling**: Once configured, the app automatically creates placeholder User and Team records for departed users when you run `python run_sleeper_app.py update`.

3. **Data Preservation**: Historical matchup data, statistics, and draft picks are preserved even when users leave the league.

### Example Workflow

```bash
# 1. Run integrity check to identify missing users
python run_sleeper_app.py check

# 2. Add the suggested configuration to config.py
# DEPARTED_USERS['868563615295410176']['2022'] = [10]

# 3. Update the database to create placeholder records
python run_sleeper_app.py update

# 4. Verify the fix worked
python run_sleeper_app.py check
# ✓ All database checks passed!
```

## S3 Upload Feature

The app includes optional S3 upload functionality to store database snapshots and manifests in Amazon S3 with SHA256 hash verification.

### Features
- **Automatic Uploads**: Upload snapshots after database creation or updates
- **SHA256 Verification**: Each file includes a SHA256 hash for integrity verification
- **Manifest Generation**: Creates manifest.json files with file metadata and hashes
- **Incremental Snapshots**: Each upload gets a unique timestamp-based filename
- **Server-Side Encryption**: Files are encrypted using AES256

### Setup

1. **Install Dependencies**:
   ```bash
   pip install boto3
   ```

2. **Configure AWS Credentials** (choose one):
   ```bash
   # Option 1: AWS CLI
   aws configure
   
   # Option 2: Environment Variables
   export AWS_ACCESS_KEY_ID=your_access_key
   export AWS_SECRET_ACCESS_KEY=your_secret_key
   ```

3. **Configure S3 Settings** in `config.py`:
   ```python
   S3_ENABLED = True
   S3_BUCKET_NAME = "your-bucket-name"
   S3_PREFIX = "sleeper-snapshots/"
   S3_REGION = "us-east-1"
   ```

### Usage

**Manual Uploads Only** (recommended approach):
- Uploads are manual-only by default to ensure database validity before backup
- Use after running integrity checks to confirm database is valid

**Workflow**:
```bash
# 1. Update your database
python run_sleeper_app.py update

# 2. Verify database integrity
python run_sleeper_app.py check

# 3. If checks pass, upload to S3
python run_sleeper_app.py upload

# 4. List recent snapshots
python run_sleeper_app.py list-snapshots
```

**Optional Automatic Uploads** (if desired):
- Set `S3_UPLOAD_AFTER_CREATE = True` and `S3_UPLOAD_AFTER_UPDATE = True` in config.py
- Snapshots will be automatically uploaded after successful database operations

### S3 Structure

Uploads are organized as follows:
```
your-bucket/
└── sleeper-snapshots/
    ├── snapshots/
    │   ├── database_20241201_143022.sqlite
    │   ├── database_20241201_150145.sqlite
    │   └── ...
    └── manifests/
        ├── manifest_20241201_143022.json
        ├── manifest_20241201_150145.json
        └── ...
```

### Manifest Format

Each manifest.json contains:
```json
{
  "timestamp": "2024-12-01T14:30:22.123456Z",
  "version": "1.0",
  "description": "YMSD Sleeper App Database Snapshot",
  "files": [
    {
      "name": "database_20241201_143022.sqlite",
      "s3_key": "sleeper-snapshots/snapshots/database_20241201_143022.sqlite",
      "size": 1048576,
      "sha256": "a1b2c3d4e5f6...",
      "type": "database_snapshot",
      "uploaded_at": "2024-12-01T14:30:22.123456Z"
    }
  ],
  "total_files": 1,
  "total_size": 1048576
}
```

### Security

- **Server-Side Encryption**: All files are encrypted using AES256
- **SHA256 Verification**: Each file includes a SHA256 hash for integrity checking
- **Metadata Storage**: File metadata is stored as S3 object metadata
- **Access Control**: Uses your AWS IAM credentials and permissions

## Command Reference

### `python run_sleeper_app.py create`
Creates a new SQLite database with the schema from `schema.sql`. This will:
- Remove any existing database file
- Create tables, indexes, and triggers
- Run basic integrity check
- Display table creation summary

### `python run_sleeper_app.py update`
Updates the existing database with fresh data from the Sleeper API. This will:
- Process all configured leagues (newest to oldest)
- Update league, user, team, matchup, and draft data
- Load player data (if enabled)
- Calculate weekly and season statistics

### `python run_sleeper_app.py check`
Runs comprehensive integrity checks on the database:
- Basic SQLite integrity check
- Foreign key constraint validation
- Table row count verification
- Data consistency checks (orphaned records, invalid values)
- Database optimization (VACUUM)

### `python run_sleeper_app.py full`
Runs the complete workflow:
- If database exists: update + check
- If database doesn't exist: create + update + check

### `python run_sleeper_app.py status`
Shows the current status of:
- Database file existence and size
- Schema file status
- Configuration validation
- League IDs configured
- S3 configuration status

### `python run_sleeper_app.py upload`
Uploads the current database snapshot to S3 with a manifest file:
- Calculates SHA256 hash of the database file
- Uploads database to S3 with metadata
- Generates and uploads manifest.json
- Provides upload confirmation and S3 URLs

### `python run_sleeper_app.py list-snapshots`
Lists recent database snapshots stored in S3:
- Shows up to 10 most recent snapshots
- Displays file size, upload date, and SHA256 hash
- Useful for tracking backup history

## Database Schema

The database uses a normalized schema with the following main tables:

- **League** - League information and settings
- **User** - User accounts and profiles
- **Team** - Team rosters and records
- **Matchup** - Weekly matchups between teams
- **MatchupRoster** - Individual team performance in matchups
- **Player** - NFL player information
- **WeeklyStats** - Pre-calculated weekly statistics
- **SeasonStats** - Pre-calculated season totals
- **Draft** - Draft information
- **DraftPick** - Individual draft picks

## Error Handling

All scripts include comprehensive error handling:
- Database connection errors
- API request failures
- Data validation issues
- File system errors

Errors are logged with full stack traces for debugging.

## Performance

The application is optimized for performance:
- Bulk database operations with `executemany()`
- Pre-calculated statistics tables
- Comprehensive indexing
- Database optimization with VACUUM

## Troubleshooting

### Database Not Found
```
✗ Database file not found: football.sqlite
```
**Solution**: Run `python run_sleeper_app.py create` first

### API Errors
```
✗ Error updating database: HTTP 429 Too Many Requests
```
**Solution**: The Sleeper API has rate limits. Wait a few minutes and try again.

### Integrity Check Failures
```
✗ Basic integrity check failed: database disk image is malformed
```
**Solution**: The database may be corrupted. Delete it and run `create` again.

### Orphaned Matchup Rosters
```
⚠ Found 17 matchup rosters without valid teams
Missing teams details:
  - League 868563615295410176, Season 2022, Roster 10: 17 matchups
    → Add to config: DEPARTED_USERS['868563615295410176']['2022'] = [10]
```
**Solution**: This indicates a user left your league but still has historical data. Add the suggested configuration to `config.py` and run `update` to create placeholder records.

### Configuration Errors
```
✗ No league IDs configured
```
**Solution**: Edit `config.py` and add your league IDs to the `LEAGUE_IDS` list.

### S3 Upload Errors
```
✗ S3 uploads are not enabled. Set S3_ENABLED=True and configure S3_BUCKET_NAME in config.py
```
**Solution**: Enable S3 in `config.py` and configure your bucket name.

```
✗ AWS credentials not found. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables or run 'aws configure'
```
**Solution**: Configure AWS credentials using `aws configure` or environment variables.

```
✗ S3 bucket 'your-bucket' not found
```
**Solution**: Create the S3 bucket or check the bucket name in `config.py`.

```
✗ Access denied to S3 bucket 'your-bucket'. Check your permissions.
```
**Solution**: Ensure your AWS credentials have the necessary S3 permissions (s3:PutObject, s3:GetObject, s3:ListBucket).

## Development

### Adding New Features
1. Modify the appropriate script (`get_data.py` for data processing, etc.)
2. Update `schema.sql` if database changes are needed
3. Test with `python run_sleeper_app.py check`
4. Update this README if needed

### Testing
```bash
# Test database creation
python run_sleeper_app.py create

# Test update with a small dataset
python run_sleeper_app.py update

# Verify everything works
python run_sleeper_app.py check
```

## License

This project is for personal use with the Sleeper API.
