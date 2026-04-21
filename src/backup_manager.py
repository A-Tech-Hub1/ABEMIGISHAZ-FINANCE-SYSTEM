#!/usr/bin/env python3

import os
import shutil
import sqlite3
import json
import zipfile
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from logging_config import log_app, log_error, log_user_action

class BackupManager:
    """Comprehensive backup and restore system for ABEMIGISHAZ"""
    
    def __init__(self, config_dir: str = "config", backup_dir: str = "backups"):
        self.config_dir = config_dir
        self.backup_dir = backup_dir
        self.ensure_backup_directory()
        self.load_backup_config()
    
    def ensure_backup_directory(self):
        """Ensure backup directory exists"""
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)
            log_app(f"Created backup directory: {self.backup_dir}")
    
    def load_backup_config(self):
        """Load backup configuration from config.json"""
        config_path = os.path.join(self.config_dir, "config.json")
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    self.backup_config = config.get('database', {})
            else:
                self.backup_config = {}
        except Exception as e:
            log_error(e, "Failed to load backup configuration")
            self.backup_config = {}
        
        # Set defaults
        self.backup_enabled = self.backup_config.get('backup_enabled', True)
        self.backup_frequency = self.backup_config.get('backup_frequency', 'daily')
        self.max_backups = self.backup_config.get('max_backups', 30)  # Keep 30 days of backups
        self.db_path = self.backup_config.get('path', 'data/abemigishaz.db')
    
    def create_full_backup(self, backup_name: str = None, include_logs: bool = True) -> Tuple[bool, str]:
        """Create a complete system backup including database, receipts, reports, and config"""
        
        if backup_name is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"abemigishaz_full_backup_{timestamp}"
        
        backup_path = os.path.join(self.backup_dir, f"{backup_name}.zip")
        
        try:
            log_app(f"Starting full backup: {backup_name}")
            
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as backup_zip:
                
                # Backup database
                if os.path.exists(self.db_path):
                    backup_zip.write(self.db_path, f"database/{os.path.basename(self.db_path)}")
                    log_app(f"Added database to backup: {self.db_path}")
                
                # Backup configuration files
                if os.path.exists(self.config_dir):
                    for root, dirs, files in os.walk(self.config_dir):
                        for file in files:
                            if not file.startswith('.secret'):  # Don't backup secret files
                                file_path = os.path.join(root, file)
                                arcname = os.path.relpath(file_path, start=os.path.dirname(self.config_dir))
                                backup_zip.write(file_path, arcname)
                    log_app(f"Added configuration files to backup")
                
                # Backup receipts
                receipts_dir = "receipts"
                if os.path.exists(receipts_dir):
                    for root, dirs, files in os.walk(receipts_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, start=".")
                            backup_zip.write(file_path, arcname)
                    log_app(f"Added receipts to backup")
                
                # Backup reports
                reports_dir = "reports"
                if os.path.exists(reports_dir):
                    for root, dirs, files in os.walk(reports_dir):
                        for file in files:
                            file_path = os.path.join(root, file)
                            arcname = os.path.relpath(file_path, start=".")
                            backup_zip.write(file_path, arcname)
                    log_app(f"Added reports to backup")
                
                # Backup logs (if requested)
                if include_logs and os.path.exists("logs"):
                    for root, dirs, files in os.walk("logs"):
                        for file in files:
                            if file.endswith('.log'):
                                file_path = os.path.join(root, file)
                                arcname = os.path.relpath(file_path, start=".")
                                backup_zip.write(file_path, arcname)
                    log_app(f"Added logs to backup")
                
                # Create backup manifest
                manifest = {
                    'backup_name': backup_name,
                    'created_at': datetime.now().isoformat(),
                    'backup_type': 'full',
                    'includes': ['database', 'config', 'receipts', 'reports'],
                    'database_path': self.db_path,
                    'system_version': '1.0'
                }
                
                if include_logs:
                    manifest['includes'].append('logs')
                
                backup_zip.writestr('backup_manifest.json', json.dumps(manifest, indent=2))
            
            log_app(f"✅ Full backup completed successfully: {backup_path}")
            log_user_action("create_full_backup", backup_name=backup_name, backup_path=backup_path)
            
            return True, backup_path
            
        except Exception as e:
            log_error(e, f"Failed to create full backup: {backup_name}")
            return False, str(e)
    
    def create_database_backup(self, backup_name: str = None) -> Tuple[bool, str]:
        """Create database-only backup using SQLite backup API"""
        
        if backup_name is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"database_backup_{timestamp}.db"
        
        backup_path = os.path.join(self.backup_dir, backup_name)
        
        try:
            log_app(f"Starting database backup: {backup_name}")
            
            # Use SQLite backup API for consistent backup
            with sqlite3.connect(self.db_path) as source_conn:
                with sqlite3.connect(backup_path) as backup_conn:
                    source_conn.backup(backup_conn)
            
            log_app(f"✅ Database backup completed: {backup_path}")
            log_user_action("create_database_backup", backup_name=backup_name, backup_path=backup_path)
            
            return True, backup_path
            
        except Exception as e:
            log_error(e, f"Failed to create database backup: {backup_name}")
            return False, str(e)
    
    def restore_from_backup(self, backup_path: str, restore_type: str = "full") -> Tuple[bool, str]:
        """Restore system from backup file"""
        
        if not os.path.exists(backup_path):
            return False, f"Backup file not found: {backup_path}"
        
        try:
            log_app(f"Starting restore from backup: {backup_path}")
            
            if backup_path.endswith('.zip'):
                return self._restore_from_zip(backup_path)
            elif backup_path.endswith('.db'):
                return self._restore_database_only(backup_path)
            else:
                return False, "Unsupported backup file format"
                
        except Exception as e:
            log_error(e, f"Failed to restore from backup: {backup_path}")
            return False, str(e)
    
    def _restore_from_zip(self, backup_zip_path: str) -> Tuple[bool, str]:
        """Restore from full ZIP backup"""
        
        # Create temporary restore directory
        temp_restore_dir = os.path.join(self.backup_dir, "temp_restore")
        
        try:
            # Extract backup
            with zipfile.ZipFile(backup_zip_path, 'r') as backup_zip:
                backup_zip.extractall(temp_restore_dir)
            
            # Read manifest
            manifest_path = os.path.join(temp_restore_dir, "backup_manifest.json")
            if os.path.exists(manifest_path):
                with open(manifest_path, 'r') as f:
                    manifest = json.load(f)
                log_app(f"Restoring backup created at: {manifest.get('created_at')}")
            
            # Restore database
            db_backup_path = os.path.join(temp_restore_dir, "database", os.path.basename(self.db_path))
            if os.path.exists(db_backup_path):
                # Backup current database first
                current_db_backup = f"{self.db_path}.pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                if os.path.exists(self.db_path):
                    shutil.copy2(self.db_path, current_db_backup)
                    log_app(f"Current database backed up to: {current_db_backup}")
                
                # Restore database
                os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
                shutil.copy2(db_backup_path, self.db_path)
                log_app(f"Database restored from backup")
            
            # Restore receipts
            receipts_backup_dir = os.path.join(temp_restore_dir, "receipts")
            if os.path.exists(receipts_backup_dir):
                if os.path.exists("receipts"):
                    shutil.rmtree("receipts")
                shutil.copytree(receipts_backup_dir, "receipts")
                log_app(f"Receipts restored from backup")
            
            # Restore reports
            reports_backup_dir = os.path.join(temp_restore_dir, "reports")
            if os.path.exists(reports_backup_dir):
                if os.path.exists("reports"):
                    shutil.rmtree("reports")
                shutil.copytree(reports_backup_dir, "reports")
                log_app(f"Reports restored from backup")
            
            # Clean up temporary directory
            shutil.rmtree(temp_restore_dir)
            
            log_app(f"✅ Full restore completed successfully from: {backup_zip_path}")
            log_user_action("restore_from_backup", backup_path=backup_zip_path, restore_type="full")
            
            return True, f"System restored successfully from {os.path.basename(backup_zip_path)}"
            
        except Exception as e:
            # Clean up on failure
            if os.path.exists(temp_restore_dir):
                shutil.rmtree(temp_restore_dir)
            raise e
    
    def _restore_database_only(self, backup_db_path: str) -> Tuple[bool, str]:
        """Restore database from .db file"""
        
        try:
            # Backup current database first
            current_db_backup = f"{self.db_path}.pre_restore_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            if os.path.exists(self.db_path):
                shutil.copy2(self.db_path, current_db_backup)
                log_app(f"Current database backed up to: {current_db_backup}")
            
            # Restore database
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            shutil.copy2(backup_db_path, self.db_path)
            
            log_app(f"✅ Database restored from: {backup_db_path}")
            log_user_action("restore_database", backup_path=backup_db_path)
            
            return True, f"Database restored successfully from {os.path.basename(backup_db_path)}"
            
        except Exception as e:
            raise e
    
    def list_backups(self) -> List[Dict]:
        """List all available backups with their details"""
        
        backups = []
        
        try:
            if not os.path.exists(self.backup_dir):
                return backups
            
            for file in os.listdir(self.backup_dir):
                file_path = os.path.join(self.backup_dir, file)
                
                if os.path.isfile(file_path) and (file.endswith('.zip') or file.endswith('.db')):
                    backup_info = {
                        'name': file,
                        'path': file_path,
                        'size': os.path.getsize(file_path),
                        'created': datetime.fromtimestamp(os.path.getctime(file_path)).isoformat(),
                        'type': 'full' if file.endswith('.zip') else 'database'
                    }
                    
                    # Try to read manifest for ZIP files
                    if file.endswith('.zip'):
                        try:
                            with zipfile.ZipFile(file_path, 'r') as zf:
                                if 'backup_manifest.json' in zf.namelist():
                                    manifest_data = zf.read('backup_manifest.json')
                                    manifest = json.loads(manifest_data.decode('utf-8'))
                                    backup_info['manifest'] = manifest
                        except Exception:
                            pass  # Manifest read failed, continue without it
                    
                    backups.append(backup_info)
            
            # Sort by creation time (newest first)
            backups.sort(key=lambda x: x['created'], reverse=True)
            
        except Exception as e:
            log_error(e, "Failed to list backups")
        
        return backups
    
    def cleanup_old_backups(self) -> Tuple[int, List[str]]:
        """Remove old backups based on retention policy"""
        
        removed_count = 0
        removed_files = []
        
        try:
            backups = self.list_backups()
            
            if len(backups) <= self.max_backups:
                log_app(f"No cleanup needed. Current backups: {len(backups)}, Max: {self.max_backups}")
                return 0, []
            
            # Sort by creation date (oldest first for removal)
            backups.sort(key=lambda x: x['created'])
            
            # Remove oldest backups beyond retention limit
            backups_to_remove = backups[:-self.max_backups]
            
            for backup in backups_to_remove:
                try:
                    os.remove(backup['path'])
                    removed_files.append(backup['name'])
                    removed_count += 1
                    log_app(f"Removed old backup: {backup['name']}")
                except Exception as e:
                    log_error(e, f"Failed to remove backup: {backup['name']}")
            
            log_app(f"Backup cleanup completed. Removed {removed_count} old backups")
            
        except Exception as e:
            log_error(e, "Failed to cleanup old backups")
        
        return removed_count, removed_files
    
    def auto_backup(self) -> Tuple[bool, str]:
        """Perform automatic backup based on frequency settings"""
        
        if not self.backup_enabled:
            return True, "Automatic backups are disabled"
        
        try:
            # Check if backup is needed based on frequency
            if self._is_backup_needed():
                success, result = self.create_full_backup()
                
                if success:
                    # Cleanup old backups after successful backup
                    self.cleanup_old_backups()
                    log_app("✅ Automatic backup completed successfully")
                    return True, f"Automatic backup created: {os.path.basename(result)}"
                else:
                    log_error(Exception(result), "Automatic backup failed")
                    return False, f"Automatic backup failed: {result}"
            else:
                return True, "No backup needed at this time"
                
        except Exception as e:
            log_error(e, "Auto backup process failed")
            return False, str(e)
    
    def _is_backup_needed(self) -> bool:
        """Check if backup is needed based on frequency and last backup time"""
        
        try:
            backups = self.list_backups()
            
            if not backups:
                log_app("No previous backups found, backup needed")
                return True
            
            # Get most recent backup
            latest_backup = max(backups, key=lambda x: x['created'])
            latest_backup_time = datetime.fromisoformat(latest_backup['created'])
            now = datetime.now()
            
            # Check based on frequency
            if self.backup_frequency == 'daily':
                return (now - latest_backup_time).days >= 1
            elif self.backup_frequency == 'weekly':
                return (now - latest_backup_time).days >= 7
            elif self.backup_frequency == 'monthly':
                return (now - latest_backup_time).days >= 30
            else:
                log_app(f"Unknown backup frequency: {self.backup_frequency}, defaulting to daily")
                return (now - latest_backup_time).days >= 1
                
        except Exception as e:
            log_error(e, "Failed to check if backup is needed")
            return True  # Default to needing backup on error
    
    def verify_backup_integrity(self, backup_path: str) -> Tuple[bool, str]:
        """Verify backup file integrity"""
        
        try:
            if not os.path.exists(backup_path):
                return False, "Backup file not found"
            
            if backup_path.endswith('.zip'):
                return self._verify_zip_backup(backup_path)
            elif backup_path.endswith('.db'):
                return self._verify_database_backup(backup_path)
            else:
                return False, "Unknown backup file format"
                
        except Exception as e:
            log_error(e, f"Failed to verify backup integrity: {backup_path}")
            return False, str(e)
    
    def _verify_zip_backup(self, backup_path: str) -> Tuple[bool, str]:
        """Verify ZIP backup integrity"""
        
        try:
            with zipfile.ZipFile(backup_path, 'r') as zf:
                # Test ZIP file integrity
                bad_files = zf.testzip()
                if bad_files:
                    return False, f"Corrupted files in backup: {bad_files}"
                
                # Check for required files
                file_list = zf.namelist()
                
                required_files = ['backup_manifest.json']
                missing_files = [f for f in required_files if f not in file_list]
                
                if missing_files:
                    return False, f"Missing required files: {missing_files}"
                
                # Verify manifest
                manifest_data = zf.read('backup_manifest.json')
                manifest = json.loads(manifest_data.decode('utf-8'))
                
                if not manifest.get('backup_name') or not manifest.get('created_at'):
                    return False, "Invalid backup manifest"
                
                return True, f"ZIP backup verification passed. Contains: {', '.join(manifest.get('includes', []))}"
                
        except Exception as e:
            return False, f"ZIP verification failed: {str(e)}"
    
    def _verify_database_backup(self, backup_path: str) -> Tuple[bool, str]:
        """Verify database backup integrity"""
        
        try:
            # Try to open database and run basic query
            with sqlite3.connect(backup_path) as conn:
                cursor = conn.cursor()
                
                # Check if main tables exist
                cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                tables = [row[0] for row in cursor.fetchall()]
                
                required_tables = ['categories', 'transactions', 'receipts']
                missing_tables = [t for t in required_tables if t not in tables]
                
                if missing_tables:
                    return False, f"Missing required tables: {missing_tables}"
                
                # Run integrity check
                cursor.execute("PRAGMA integrity_check")
                result = cursor.fetchone()
                
                if result[0] != 'ok':
                    return False, f"Database integrity check failed: {result[0]}"
                
                # Count records
                cursor.execute("SELECT COUNT(*) FROM transactions")
                transaction_count = cursor.fetchone()[0]
                
                return True, f"Database backup verification passed. {transaction_count} transactions found"
                
        except Exception as e:
            return False, f"Database verification failed: {str(e)}"
    
    def get_backup_status(self) -> Dict:
        """Get current backup system status"""
        
        try:
            backups = self.list_backups()
            
            status = {
                'backup_enabled': self.backup_enabled,
                'backup_frequency': self.backup_frequency,
                'max_backups': self.max_backups,
                'total_backups': len(backups),
                'backup_directory': self.backup_dir,
                'last_backup': None,
                'next_backup_due': None,
                'disk_usage_mb': 0
            }
            
            if backups:
                latest_backup = max(backups, key=lambda x: x['created'])
                status['last_backup'] = {
                    'name': latest_backup['name'],
                    'created': latest_backup['created'],
                    'size_mb': round(latest_backup['size'] / (1024 * 1024), 2),
                    'type': latest_backup['type']
                }
                
                # Calculate total disk usage
                total_size = sum(backup['size'] for backup in backups)
                status['disk_usage_mb'] = round(total_size / (1024 * 1024), 2)
                
                # Calculate next backup due time
                if self.backup_enabled:
                    latest_time = datetime.fromisoformat(latest_backup['created'])
                    if self.backup_frequency == 'daily':
                        next_due = latest_time + timedelta(days=1)
                    elif self.backup_frequency == 'weekly':
                        next_due = latest_time + timedelta(weeks=1)
                    elif self.backup_frequency == 'monthly':
                        next_due = latest_time + timedelta(days=30)
                    else:
                        next_due = latest_time + timedelta(days=1)
                    
                    status['next_backup_due'] = next_due.isoformat()
            
            return status
            
        except Exception as e:
            log_error(e, "Failed to get backup status")
            return {'error': str(e)}
    
    def export_data_json(self, output_path: str = None) -> Tuple[bool, str]:
        """Export all data to JSON format for portability"""
        
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(self.backup_dir, f"data_export_{timestamp}.json")
        
        try:
            log_app(f"Starting data export to JSON: {output_path}")
            
            export_data = {
                'export_info': {
                    'created_at': datetime.now().isoformat(),
                    'system_version': '1.0',
                    'export_type': 'json'
                },
                'categories': [],
                'transactions': []
            }
            
            # Export data from database
            with sqlite3.connect(self.db_path) as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Export categories
                cursor.execute("SELECT * FROM categories ORDER BY id")
                export_data['categories'] = [dict(row) for row in cursor.fetchall()]
                
                # Export transactions
                cursor.execute("""
                    SELECT t.*, c.name as category_name 
                    FROM transactions t
                    LEFT JOIN categories c ON t.category_id = c.id
                    ORDER BY t.date DESC, t.id DESC
                """)
                export_data['transactions'] = [dict(row) for row in cursor.fetchall()]
            
            # Write JSON export
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, indent=2, ensure_ascii=False)
            
            log_app(f"✅ Data export completed: {output_path}")
            log_user_action("export_data_json", output_path=output_path)
            
            return True, output_path
            
        except Exception as e:
            log_error(e, f"Failed to export data to JSON: {output_path}")
            return False, str(e)

# Global backup manager instance
backup_manager = BackupManager()
