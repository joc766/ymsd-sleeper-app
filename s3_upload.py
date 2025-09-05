#!/usr/bin/env python3
"""
S3 Upload Module for YMSD Sleeper App

This module provides functionality to upload database snapshots and manifest files
to Amazon S3 with SHA256 hash verification.

Features:
- Upload database snapshots to S3
- Generate manifest.json with SHA256 hashes
- Verify uploads with hash comparison
- Support for incremental uploads
"""

import os
import json
import hashlib
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
    BOTO3_AVAILABLE = True
except ImportError:
    BOTO3_AVAILABLE = False

from config import get_s3_config, is_s3_enabled, get_database_path, BASE_DIR

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class S3Uploader:
    """Handles S3 uploads for database snapshots and manifests"""
    
    def __init__(self):
        """Initialize the S3 uploader"""
        self.config = get_s3_config()
        self.s3_client = None
        self.bucket_name = self.config['bucket_name']
        self.prefix = self.config['prefix']
        self.region = self.config['region']
        
        if not is_s3_enabled():
            raise ValueError("S3 uploads are not enabled or properly configured")
        
        if not BOTO3_AVAILABLE:
            raise ImportError("boto3 is required for S3 uploads. Install with: pip install boto3")
        
        self._initialize_s3_client()
    
    def _initialize_s3_client(self):
        """Initialize the S3 client"""
        try:
            self.s3_client = boto3.client('s3', region_name=self.region)
            # Test the connection
            self.s3_client.head_bucket(Bucket=self.bucket_name)
            logger.info(f"Successfully connected to S3 bucket: {self.bucket_name}")
        except NoCredentialsError:
            raise ValueError("AWS credentials not found. Set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY environment variables or run 'aws configure'")
        except ClientError as e:
            error_code = e.response['Error']['Code']
            if error_code == '404':
                raise ValueError(f"S3 bucket '{self.bucket_name}' not found")
            elif error_code == '403':
                raise ValueError(f"Access denied to S3 bucket '{self.bucket_name}'. Check your permissions.")
            else:
                raise ValueError(f"Error connecting to S3: {e}")
        except Exception as e:
            raise ValueError(f"Unexpected error initializing S3 client: {e}")
    
    def calculate_file_hash(self, file_path: Path) -> str:
        """
        Calculate SHA256 hash of a file
        
        Args:
            file_path (Path): Path to the file
            
        Returns:
            str: SHA256 hash in hexadecimal format
        """
        sha256_hash = hashlib.sha256()
        
        try:
            with open(file_path, "rb") as f:
                # Read file in chunks to handle large files efficiently
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            return sha256_hash.hexdigest()
        except Exception as e:
            logger.error(f"Error calculating hash for {file_path}: {e}")
            raise
    
    def generate_manifest(self, files_info: List[Dict]) -> Dict:
        """
        Generate a manifest.json with file information and hashes
        
        Args:
            files_info (List[Dict]): List of file information dictionaries
            
        Returns:
            Dict: Manifest dictionary
        """
        manifest = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "version": "1.0",
            "description": "YMSD Sleeper App Database Snapshot",
            "files": files_info,
            "total_files": len(files_info),
            "total_size": sum(file_info.get("size", 0) for file_info in files_info)
        }
        
        return manifest
    
    def upload_file(self, local_path: Path, s3_key: str, metadata: Optional[Dict] = None) -> bool:
        """
        Upload a single file to S3
        
        Args:
            local_path (Path): Local file path
            s3_key (str): S3 object key
            metadata (Dict, optional): Additional metadata to store with the object
            
        Returns:
            bool: True if upload successful, False otherwise
        """
        try:
            # Calculate file hash
            file_hash = self.calculate_file_hash(local_path)
            file_size = local_path.stat().st_size
            
            # Prepare metadata
            upload_metadata = {
                'sha256': file_hash,
                'size': str(file_size),
                'uploaded_at': datetime.utcnow().isoformat() + "Z"
            }
            
            if metadata:
                upload_metadata.update(metadata)
            
            # Upload file
            logger.info(f"Uploading {local_path.name} to s3://{self.bucket_name}/{s3_key}")
            
            self.s3_client.upload_file(
                str(local_path),
                self.bucket_name,
                s3_key,
                ExtraArgs={
                    'Metadata': upload_metadata,
                    'ServerSideEncryption': 'AES256'
                }
            )
            
            logger.info(f"Successfully uploaded {local_path.name} (SHA256: {file_hash[:16]}...)")
            return True
            
        except Exception as e:
            logger.error(f"Failed to upload {local_path.name}: {e}")
            return False
    
    def upload_database_snapshot(self, database_path: Optional[Path] = None) -> Tuple[bool, Dict]:
        """
        Upload database snapshot to S3
        
        Args:
            database_path (Path, optional): Path to database file. If None, uses config default.
            
        Returns:
            Tuple[bool, Dict]: (success, file_info_dict)
        """
        if database_path is None:
            database_path = Path(get_database_path())
        
        if not database_path.exists():
            logger.error(f"Database file not found: {database_path}")
            return False, {}
        
        # Generate timestamp for unique naming
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        s3_key = f"{self.prefix}snapshots/database_{timestamp}.sqlite"
        
        # Calculate file info
        file_size = database_path.stat().st_size
        file_hash = self.calculate_file_hash(database_path)
        
        # Upload the database
        success = self.upload_file(
            database_path,
            s3_key,
            metadata={
                'type': 'database_snapshot',
                'original_name': database_path.name
            }
        )
        
        file_info = {
            "name": f"database_{timestamp}.sqlite",
            "s3_key": s3_key,
            "size": file_size,
            "sha256": file_hash,
            "type": "database_snapshot",
            "uploaded_at": datetime.utcnow().isoformat() + "Z"
        }
        
        return success, file_info
    
    def upload_manifest(self, manifest: Dict, timestamp: Optional[str] = None) -> Tuple[bool, Dict]:
        """
        Upload manifest.json to S3
        
        Args:
            manifest (Dict): Manifest dictionary
            timestamp (str, optional): Timestamp for naming. If None, uses current time.
            
        Returns:
            Tuple[bool, Dict]: (success, file_info_dict)
        """
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create temporary manifest file
        manifest_content = json.dumps(manifest, indent=2, sort_keys=True)
        manifest_hash = hashlib.sha256(manifest_content.encode('utf-8')).hexdigest()
        
        # Upload manifest
        s3_key = f"{self.prefix}manifests/manifest_{timestamp}.json"
        
        try:
            logger.info(f"Uploading manifest to s3://{self.bucket_name}/{s3_key}")
            
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=s3_key,
                Body=manifest_content,
                ContentType='application/json',
                Metadata={
                    'sha256': manifest_hash,
                    'type': 'manifest',
                    'uploaded_at': datetime.utcnow().isoformat() + "Z"
                },
                ServerSideEncryption='AES256'
            )
            
            logger.info(f"Successfully uploaded manifest (SHA256: {manifest_hash[:16]}...)")
            
            file_info = {
                "name": f"manifest_{timestamp}.json",
                "s3_key": s3_key,
                "size": len(manifest_content),
                "sha256": manifest_hash,
                "type": "manifest",
                "uploaded_at": datetime.utcnow().isoformat() + "Z"
            }
            
            return True, file_info
            
        except Exception as e:
            logger.error(f"Failed to upload manifest: {e}")
            return False, {}
    
    def upload_snapshot_with_manifest(self, database_path: Optional[Path] = None) -> bool:
        """
        Upload database snapshot and manifest to S3
        
        Args:
            database_path (Path, optional): Path to database file. If None, uses config default.
            
        Returns:
            bool: True if both uploads successful, False otherwise
        """
        logger.info("Starting S3 snapshot upload with manifest...")
        
        # Upload database snapshot
        db_success, db_info = self.upload_database_snapshot(database_path)
        if not db_success:
            logger.error("Failed to upload database snapshot")
            return False
        
        # Generate manifest
        manifest = self.generate_manifest([db_info])
        
        # Upload manifest
        manifest_success, manifest_info = self.upload_manifest(manifest)
        if not manifest_success:
            logger.error("Failed to upload manifest")
            return False
        
        logger.info("Successfully uploaded snapshot and manifest to S3")
        logger.info(f"Database: s3://{self.bucket_name}/{db_info['s3_key']}")
        logger.info(f"Manifest: s3://{self.bucket_name}/{manifest_info['s3_key']}")
        
        return True
    
    def list_snapshots(self, limit: int = 10) -> List[Dict]:
        """
        List recent snapshots in S3
        
        Args:
            limit (int): Maximum number of snapshots to return
            
        Returns:
            List[Dict]: List of snapshot information
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.bucket_name,
                Prefix=f"{self.prefix}snapshots/",
                MaxKeys=limit
            )
            
            snapshots = []
            for obj in response.get('Contents', []):
                # Get metadata
                try:
                    metadata_response = self.s3_client.head_object(
                        Bucket=self.bucket_name,
                        Key=obj['Key']
                    )
                    metadata = metadata_response.get('Metadata', {})
                except:
                    metadata = {}
                
                snapshot_info = {
                    "key": obj['Key'],
                    "size": obj['Size'],
                    "last_modified": obj['LastModified'].isoformat(),
                    "sha256": metadata.get('sha256', 'unknown'),
                    "type": metadata.get('type', 'unknown')
                }
                snapshots.append(snapshot_info)
            
            # Sort by last modified (newest first)
            snapshots.sort(key=lambda x: x['last_modified'], reverse=True)
            return snapshots
            
        except Exception as e:
            logger.error(f"Error listing snapshots: {e}")
            return []
    
    def verify_upload(self, s3_key: str, expected_hash: str) -> bool:
        """
        Verify that an uploaded file matches the expected hash
        
        Args:
            s3_key (str): S3 object key
            expected_hash (str): Expected SHA256 hash
            
        Returns:
            bool: True if hash matches, False otherwise
        """
        try:
            response = self.s3_client.head_object(Bucket=self.bucket_name, Key=s3_key)
            actual_hash = response['Metadata'].get('sha256', '')
            
            if actual_hash == expected_hash:
                logger.info(f"Hash verification passed for {s3_key}")
                return True
            else:
                logger.error(f"Hash verification failed for {s3_key}. Expected: {expected_hash}, Got: {actual_hash}")
                return False
                
        except Exception as e:
            logger.error(f"Error verifying upload {s3_key}: {e}")
            return False


def upload_snapshot_to_s3(database_path: Optional[Path] = None) -> bool:
    """
    Convenience function to upload a snapshot to S3
    
    Args:
        database_path (Path, optional): Path to database file. If None, uses config default.
        
    Returns:
        bool: True if upload successful, False otherwise
    """
    try:
        uploader = S3Uploader()
        return uploader.upload_snapshot_with_manifest(database_path)
    except Exception as e:
        logger.error(f"S3 upload failed: {e}")
        return False


def list_recent_snapshots(limit: int = 10) -> List[Dict]:
    """
    Convenience function to list recent snapshots
    
    Args:
        limit (int): Maximum number of snapshots to return
        
    Returns:
        List[Dict]: List of snapshot information
    """
    try:
        uploader = S3Uploader()
        return uploader.list_snapshots(limit)
    except Exception as e:
        logger.error(f"Error listing snapshots: {e}")
        return []


if __name__ == "__main__":
    """Test the S3 upload functionality"""
    import sys
    
    if not is_s3_enabled():
        print("S3 uploads are not enabled. Set S3_ENABLED=True and configure S3_BUCKET_NAME in config.py")
        sys.exit(1)
    
    try:
        # Test upload
        print("Testing S3 upload...")
        success = upload_snapshot_to_s3()
        
        if success:
            print("✓ S3 upload test successful!")
            
            # List recent snapshots
            print("\nRecent snapshots:")
            snapshots = list_recent_snapshots(5)
            for snapshot in snapshots:
                print(f"  - {snapshot['key']} ({snapshot['size']} bytes, {snapshot['last_modified']})")
        else:
            print("✗ S3 upload test failed!")
            sys.exit(1)
            
    except Exception as e:
        print(f"✗ S3 upload test error: {e}")
        sys.exit(1)
