#!/usr/bin/env python3

import os
import secrets
import json
from typing import Dict, Any, Optional

class SecureConfig:
    """Secure configuration management for ABEMIGISHAZ system"""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir
        self.ensure_config_directory()
        self._config_cache = {}
    
    def ensure_config_directory(self):
        """Ensure config directory exists"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)
    
    def get_secret_key(self) -> str:
        """Get or generate secure secret key for Flask sessions"""
        # Check environment variable first
        secret_key = os.getenv('ABEMIGISHAZ_SECRET_KEY')
        if secret_key:
            return secret_key
        
        # Check if we have a stored secret key file
        secret_file = os.path.join(self.config_dir, '.secret_key')
        
        if os.path.exists(secret_file):
            try:
                with open(secret_file, 'r') as f:
                    secret_key = f.read().strip()
                    if secret_key and len(secret_key) >= 32:
                        return secret_key
            except Exception:
                pass  # Will generate new key below
        
        # Generate new secure secret key
        secret_key = secrets.token_urlsafe(64)  # 64 bytes = 512 bits of entropy
        
        try:
            # Save to file for persistence across restarts
            with open(secret_file, 'w') as f:
                f.write(secret_key)
            
            # Set restrictive permissions (Windows)
            if os.name == 'nt':
                import stat
                os.chmod(secret_file, stat.S_IREAD | stat.S_IWRITE)
            
            print("🔐 Generated new secure secret key")
            print(f"💾 Secret key saved to: {secret_file}")
            print("⚠️  Keep this file secure and backed up!")
            
        except Exception as e:
            print(f"Warning: Could not save secret key to file: {e}")
            print("Using temporary secret key (will change on restart)")
        
        return secret_key
    
    def get_database_config(self) -> Dict[str, Any]:
        """Get database configuration with security enhancements"""
        config = self.load_config_file('config.json')
        
        db_config = config.get('database', {})
        
        # Add security defaults
        return {
            'path': db_config.get('path', 'data/abemigishaz.db'),
            'backup_enabled': db_config.get('backup_enabled', True),
            'backup_frequency': db_config.get('backup_frequency', 'daily'),
            'encryption_enabled': db_config.get('encryption_enabled', False),
            'connection_timeout': db_config.get('connection_timeout', 30),
            'max_connections': db_config.get('max_connections', 10)
        }
    
    def get_web_config(self) -> Dict[str, Any]:
        """Get web application configuration"""
        return {
            'host': os.getenv('ABEMIGISHAZ_HOST', '0.0.0.0'),
            'port': int(os.getenv('ABEMIGISHAZ_PORT', '5000')),
            'debug': os.getenv('ABEMIGISHAZ_DEBUG', 'False').lower() == 'true',
            'session_timeout': int(os.getenv('ABEMIGISHAZ_SESSION_TIMEOUT', '30')),
            'bcrypt_cost_factor': int(os.getenv('ABEMIGISHAZ_BCRYPT_COST', '12'))
        }
    
    def get_security_config(self) -> Dict[str, Any]:
        """Get security configuration"""
        return {
            'password_min_length': int(os.getenv('ABEMIGISHAZ_PASSWORD_MIN_LENGTH', '8')),
            'password_require_uppercase': os.getenv('ABEMIGISHAZ_PASSWORD_REQUIRE_UPPERCASE', 'True').lower() == 'true',
            'password_require_lowercase': os.getenv('ABEMIGISHAZ_PASSWORD_REQUIRE_LOWERCASE', 'True').lower() == 'true',
            'password_require_numbers': os.getenv('ABEMIGISHAZ_PASSWORD_REQUIRE_NUMBERS', 'True').lower() == 'true',
            'password_require_symbols': os.getenv('ABEMIGISHAZ_PASSWORD_REQUIRE_SYMBOLS', 'False').lower() == 'true',
            'max_login_attempts': int(os.getenv('ABEMIGISHAZ_MAX_LOGIN_ATTEMPTS', '5')),
            'lockout_duration': int(os.getenv('ABEMIGISHAZ_LOCKOUT_DURATION', '15'))  # minutes
        }
    
    def load_config_file(self, filename: str) -> Dict[str, Any]:
        """Load configuration from JSON file with caching"""
        if filename in self._config_cache:
            return self._config_cache[filename]
        
        config_path = os.path.join(self.config_dir, filename)
        
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    self._config_cache[filename] = config
                    return config
        except Exception as e:
            print(f"Warning: Could not load config file {filename}: {e}")
        
        # Return empty dict if file doesn't exist or can't be loaded
        return {}
    
    def validate_password_strength(self, password: str) -> tuple[bool, str]:
        """Validate password against security policy"""
        security_config = self.get_security_config()
        
        min_length = security_config['password_min_length']
        require_uppercase = security_config['password_require_uppercase']
        require_lowercase = security_config['password_require_lowercase'] 
        require_numbers = security_config['password_require_numbers']
        require_symbols = security_config['password_require_symbols']
        
        issues = []
        
        if len(password) < min_length:
            issues.append(f"at least {min_length} characters")
        
        if require_uppercase and not any(c.isupper() for c in password):
            issues.append("uppercase letter")
        
        if require_lowercase and not any(c.islower() for c in password):
            issues.append("lowercase letter")
        
        if require_numbers and not any(c.isdigit() for c in password):
            issues.append("number")
        
        if require_symbols and not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            issues.append("special character")
        
        if issues:
            return False, f"Password must contain: {', '.join(issues)}"
        
        return True, "Password meets security requirements"
    
    def get_session_config(self) -> Dict[str, Any]:
        """Get unified session configuration for both CLI and Web applications"""
        return {
            'default_timeout_minutes': int(os.getenv('ABEMIGISHAZ_SESSION_TIMEOUT', '30')),
            'web_regular_timeout_minutes': int(os.getenv('ABEMIGISHAZ_WEB_SESSION_TIMEOUT', '10080')),  # Changed to 7 days (7*24*60 = 10080 minutes)
            'remember_me_timeout_days': int(os.getenv('ABEMIGISHAZ_REMEMBER_ME_TIMEOUT', '7')),
            'warning_before_expiry_minutes': int(os.getenv('ABEMIGISHAZ_SESSION_WARNING', '5')),
            'grace_period_minutes': int(os.getenv('ABEMIGISHAZ_SESSION_GRACE_PERIOD', '2')),
            'allow_extension': os.getenv('ABEMIGISHAZ_ALLOW_SESSION_EXTENSION', 'True').lower() == 'true',
            'max_extension_count': int(os.getenv('ABEMIGISHAZ_MAX_SESSION_EXTENSIONS', '3')),
            'auto_save_sessions': os.getenv('ABEMIGISHAZ_AUTO_SAVE_SESSIONS', 'False').lower() == 'true'  # Security consideration
        }
    
    def update_session_config(self, config_updates: Dict[str, Any]) -> bool:
        """Update session configuration dynamically (for admin use)"""
        try:
            session_config_file = os.path.join(self.config_dir, 'session_config.json')
            
            # Load existing config or create new one
            existing_config = {}
            if os.path.exists(session_config_file):
                with open(session_config_file, 'r') as f:
                    existing_config = json.load(f)
            
            # Update with new values
            existing_config.update(config_updates)
            
            # Save updated config
            with open(session_config_file, 'w') as f:
                json.dump(existing_config, f, indent=2)
            
            # Clear cache to force reload
            if 'session_config.json' in self._config_cache:
                del self._config_cache['session_config.json']
            
            return True
            
        except Exception as e:
            print(f"Error updating session config: {e}")
            return False
    
    def get_dynamic_session_config(self) -> Dict[str, Any]:
        """Get session config with dynamic updates support"""
        # Load from file if exists (for dynamic updates)
        file_config = self.load_config_file('session_config.json')
        
        # Get base config from environment
        base_config = self.get_session_config()
        
        # Merge file config over base config
        base_config.update(file_config)
        
        return base_config
    
    def create_env_template(self):
        """Create .env template file with documentation"""
        env_template = '''# ABEMIGISHAZ Financial Management System - Environment Configuration
# Copy this file to .env and fill in your values

# Security Configuration
ABEMIGISHAZ_SECRET_KEY=your-super-secret-key-here-min-64-chars
ABEMIGISHAZ_PASSWORD_MIN_LENGTH=8
ABEMIGISHAZ_PASSWORD_REQUIRE_UPPERCASE=True
ABEMIGISHAZ_PASSWORD_REQUIRE_LOWERCASE=True
ABEMIGISHAZ_PASSWORD_REQUIRE_NUMBERS=True
ABEMIGISHAZ_PASSWORD_REQUIRE_SYMBOLS=False

# Web Server Configuration
ABEMIGISHAZ_HOST=0.0.0.0
ABEMIGISHAZ_PORT=5000
ABEMIGISHAZ_DEBUG=False

# Session Configuration
ABEMIGISHAZ_SESSION_TIMEOUT=30
ABEMIGISHAZ_WEB_SESSION_TIMEOUT=60
ABEMIGISHAZ_REMEMBER_ME_TIMEOUT=7
ABEMIGISHAZ_SESSION_WARNING=5
ABEMIGISHAZ_SESSION_GRACE_PERIOD=2
ABEMIGISHAZ_ALLOW_SESSION_EXTENSION=True
ABEMIGISHAZ_MAX_SESSION_EXTENSIONS=3
ABEMIGISHAZ_AUTO_SAVE_SESSIONS=False

# Authentication Configuration
ABEMIGISHAZ_BCRYPT_COST=12
ABEMIGISHAZ_MAX_LOGIN_ATTEMPTS=5
ABEMIGISHAZ_LOCKOUT_DURATION=15

# Database Configuration (for future cloud migration)
# ABEMIGISHAZ_DB_URL=sqlite:///data/abemigishaz.db
# ABEMIGISHAZ_DB_ENCRYPTION_KEY=your-db-encryption-key

# Cloud Storage Configuration (for future mobile support)
# ABEMIGISHAZ_CLOUD_PROVIDER=aws|gcp|azure
# ABEMIGISHAZ_STORAGE_BUCKET=your-bucket-name
# ABEMIGISHAZ_STORAGE_ACCESS_KEY=your-access-key
# ABEMIGISHAZ_STORAGE_SECRET_KEY=your-secret-key

# Monitoring and Logging
# ABEMIGISHAZ_LOG_LEVEL=INFO
# ABEMIGISHAZ_LOG_FILE=logs/abemigishaz.log
'''
        
        env_template_path = os.path.join(self.config_dir, '.env.template')
        try:
            with open(env_template_path, 'w') as f:
                f.write(env_template)
            print(f"📝 Environment template created: {env_template_path}")
            print("📋 Copy this file to .env and configure your settings")
        except Exception as e:
            print(f"Warning: Could not create .env template: {e}")

# Global instance for easy access
secure_config = SecureConfig()
