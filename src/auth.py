#!/usr/bin/env python3

import bcrypt
import os
import json
import uuid
from typing import Optional, Dict, List, Set
from datetime import datetime, timedelta
from enum import Enum

class UserRole(Enum):
    """User roles with different permission levels."""
    ADMIN = "admin"           # Full system access
    MANAGER = "manager"       # Most features except user management
    USER = "user"             # Basic operations (add/view transactions)
    VIEWER = "viewer"         # Read-only access

class Permission(Enum):
    """System permissions that can be granted to roles."""
    # Transaction permissions
    ADD_TRANSACTION = "add_transaction"
    VIEW_TRANSACTIONS = "view_transactions"
    EDIT_TRANSACTION = "edit_transaction"
    DELETE_TRANSACTION = "delete_transaction"
    
    # Report permissions
    VIEW_REPORTS = "view_reports"
    GENERATE_REPORTS = "generate_reports"
    EXPORT_REPORTS = "export_reports"
    
    # User management permissions
    MANAGE_USERS = "manage_users"
    VIEW_USERS = "view_users"
    CHANGE_OWN_PASSWORD = "change_own_password"
    RESET_USER_PASSWORD = "reset_user_password"
    
    # System permissions
    VIEW_SECURITY_INFO = "view_security_info"
    MANAGE_CATEGORIES = "manage_categories"
    VIEW_CATEGORIES = "view_categories"
    PRINT_RECEIPTS = "print_receipts"
    SEARCH_TRANSACTIONS = "search_transactions"

class AuthManager:
    """
    Secure authentication manager using bcrypt with configurable cost factor.
    Handles password hashing, verification, and session management.
    """
    
    # Default bcrypt cost factor (12 = 2^12 = 4096 rounds)
    # Higher values are more secure but slower
    DEFAULT_COST_FACTOR = 12
    
    # Minimum and maximum cost factors for security
    MIN_COST_FACTOR = 10
    MAX_COST_FACTOR = 15
    
    def __init__(self, config_file: str = "config/auth.json", cost_factor: Optional[int] = None):
        """
        Initialize the authentication manager.
        
        Args:
            config_file: Path to store authentication configuration
            cost_factor: bcrypt cost factor (10-15, default 12)
        """
        self.config_file = config_file
        self.cost_factor = self._validate_cost_factor(cost_factor or self.DEFAULT_COST_FACTOR)
        self._ensure_config_dir()
        self._initialize_role_permissions()
        
    def _validate_cost_factor(self, cost_factor: int) -> int:
        """Validate and return a safe cost factor value."""
        if not isinstance(cost_factor, int):
            return self.DEFAULT_COST_FACTOR
        
        if cost_factor < self.MIN_COST_FACTOR:
            print(f"Warning: Cost factor {cost_factor} is too low. Using minimum value {self.MIN_COST_FACTOR}")
            return self.MIN_COST_FACTOR
        elif cost_factor > self.MAX_COST_FACTOR:
            print(f"Warning: Cost factor {cost_factor} is too high. Using maximum value {self.MAX_COST_FACTOR}")
            return self.MAX_COST_FACTOR
        
        return cost_factor
    
    def _ensure_config_dir(self):
        """Ensure the config directory exists."""
        config_dir = os.path.dirname(self.config_file)
        if config_dir and not os.path.exists(config_dir):
            os.makedirs(config_dir, exist_ok=True)
    
    def _initialize_role_permissions(self):
        """Initialize the role-permission mapping."""
        self.role_permissions = {
            UserRole.ADMIN: {
                # Admin has all permissions
                Permission.ADD_TRANSACTION, Permission.VIEW_TRANSACTIONS, 
                Permission.EDIT_TRANSACTION, Permission.DELETE_TRANSACTION,
                Permission.VIEW_REPORTS, Permission.GENERATE_REPORTS, Permission.EXPORT_REPORTS,
                Permission.MANAGE_USERS, Permission.VIEW_USERS, 
                Permission.CHANGE_OWN_PASSWORD, Permission.RESET_USER_PASSWORD,
                Permission.VIEW_SECURITY_INFO, Permission.MANAGE_CATEGORIES, 
                Permission.VIEW_CATEGORIES, Permission.PRINT_RECEIPTS, Permission.SEARCH_TRANSACTIONS
            },
            UserRole.MANAGER: {
                # Manager can do most things except user management
                Permission.ADD_TRANSACTION, Permission.VIEW_TRANSACTIONS, 
                Permission.EDIT_TRANSACTION, Permission.DELETE_TRANSACTION,
                Permission.VIEW_REPORTS, Permission.GENERATE_REPORTS, Permission.EXPORT_REPORTS,
                Permission.VIEW_USERS, Permission.CHANGE_OWN_PASSWORD,
                Permission.MANAGE_CATEGORIES, Permission.VIEW_CATEGORIES, 
                Permission.PRINT_RECEIPTS, Permission.SEARCH_TRANSACTIONS
            },
            UserRole.USER: {
                # User can add/view transactions and basic operations
                Permission.ADD_TRANSACTION, Permission.VIEW_TRANSACTIONS,
                Permission.VIEW_REPORTS, Permission.CHANGE_OWN_PASSWORD,
                Permission.VIEW_CATEGORIES, Permission.PRINT_RECEIPTS, Permission.SEARCH_TRANSACTIONS
            },
            UserRole.VIEWER: {
                # Viewer has read-only access
                Permission.VIEW_TRANSACTIONS, Permission.VIEW_REPORTS,
                Permission.CHANGE_OWN_PASSWORD, Permission.VIEW_CATEGORIES, Permission.SEARCH_TRANSACTIONS
            }
        }
    
    def hash_password(self, password: str, cost_factor: Optional[int] = None) -> str:
        """
        Hash a password using bcrypt with the specified cost factor.
        
        Args:
            password: Plain text password to hash
            cost_factor: Override the default cost factor for this operation
            
        Returns:
            Hashed password as a string
        """
        if not password:
            raise ValueError("Password cannot be empty")
        
        # Use provided cost factor or default
        rounds = cost_factor if cost_factor is not None else self.cost_factor
        rounds = self._validate_cost_factor(rounds)
        
        # Convert password to bytes and generate salt with cost factor
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt(rounds=rounds)
        
        # Hash the password
        hashed = bcrypt.hashpw(password_bytes, salt)
        
        # Return as string for storage
        return hashed.decode('utf-8')
    
    def verify_password(self, password: str, hashed_password: str) -> bool:
        """
        Verify a password against its bcrypt hash.
        
        Args:
            password: Plain text password to verify
            hashed_password: Stored bcrypt hash
            
        Returns:
            True if password matches, False otherwise
        """
        if not password or not hashed_password:
            return False
        
        try:
            password_bytes = password.encode('utf-8')
            hashed_bytes = hashed_password.encode('utf-8')
            return bcrypt.checkpw(password_bytes, hashed_bytes)
        except Exception as e:
            print(f"Error verifying password: {e}")
            return False
    
    def get_password_strength_info(self, cost_factor: Optional[int] = None) -> dict:
        """
        Get information about password strength based on cost factor.
        
        Args:
            cost_factor: Cost factor to analyze (uses default if None)
            
        Returns:
            Dictionary with strength information
        """
        rounds = cost_factor if cost_factor is not None else self.cost_factor
        rounds = self._validate_cost_factor(rounds)
        
        iterations = 2 ** rounds
        
        # Rough estimates for security levels
        if rounds >= 14:
            strength = "Very High"
            description = "Excellent for high-security applications"
        elif rounds >= 12:
            strength = "High"
            description = "Good for most applications"
        elif rounds >= 10:
            strength = "Medium"
            description = "Minimum recommended for production"
        else:
            strength = "Low"
            description = "Not recommended for production use"
        
        return {
            'cost_factor': rounds,
            'iterations': iterations,
            'strength': strength,
            'description': description
        }
    
    def save_hashed_password(self, username: str, hashed_password: str) -> bool:
        """
        Save a hashed password to the configuration file.
        (Legacy method - kept for backward compatibility)
        
        Args:
            username: Username/identifier
            hashed_password: bcrypt hashed password
            
        Returns:
            True if saved successfully, False otherwise
        """
        try:
            config = {}
            
            # Load existing config if it exists
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            
            # Add user credentials (legacy format)
            if 'users' not in config:
                config['users'] = {}
            
            # Update existing user or create with minimal info
            if username in config['users']:
                config['users'][username]['password_hash'] = hashed_password
                config['users'][username]['updated_at'] = datetime.now().isoformat()
                config['users'][username]['cost_factor'] = self.cost_factor
            else:
                config['users'][username] = {
                    'id': str(uuid.uuid4()),
                    'password_hash': hashed_password,
                    'role': 'admin' if username == 'admin' else 'user',
                    'full_name': '',
                    'email': '',
                    'created_at': datetime.now().isoformat(),
                    'created_by': 'system',
                    'last_login': None,
                    'is_active': True,
                    'cost_factor': self.cost_factor
                }
            
            # Save config
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error saving password: {e}")
            return False
    
    def load_hashed_password(self, username: str) -> Optional[str]:
        """
        Load a hashed password from the configuration file.
        
        Args:
            username: Username/identifier
            
        Returns:
            Hashed password if found, None otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return None
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            user_data = users.get(username, {})
            
            return user_data.get('password_hash')
            
        except Exception as e:
            print(f"Error loading password: {e}")
            return None
    
    def authenticate_user(self, username: str, password: str) -> bool:
        """
        Authenticate a user with username and password.
        
        Args:
            username: Username/identifier
            password: Plain text password
            
        Returns:
            True if authentication successful, False otherwise
        """
        hashed_password = self.load_hashed_password(username)
        if not hashed_password:
            return False
        
        return self.verify_password(password, hashed_password)
    
    def change_password(self, username: str, old_password: str, new_password: str) -> bool:
        """
        Change a user's password after verifying the old password.
        
        Args:
            username: Username/identifier
            old_password: Current password for verification
            new_password: New password to set
            
        Returns:
            True if password changed successfully, False otherwise
        """
        # Verify old password first
        if not self.authenticate_user(username, old_password):
            return False
        
        # Hash new password and save
        new_hashed = self.hash_password(new_password)
        return self.save_hashed_password(username, new_hashed)
    
    def setup_admin_password(self, password: str) -> bool:
        """
        Set up the initial admin password with admin role.
        
        Args:
            password: Admin password to hash and store
            
        Returns:
            True if setup successful, False otherwise
        """
        if len(password) < 8:
            print("Warning: Password should be at least 8 characters long")
        
        # Create admin user with full permissions
        return self.create_user(
            username='admin',
            password=password,
            role=UserRole.ADMIN,
            full_name='System Administrator',
            email='admin@abemigishaz.local',
            created_by='system'
        )
    
    def is_password_setup(self) -> bool:
        """
        Check if admin password has been set up.
        
        Returns:
            True if admin password exists, False otherwise
        """
        return self.load_hashed_password('admin') is not None
    
    # ============ MULTI-USER MANAGEMENT METHODS ============
    
    def create_user(self, username: str, password: str, role: UserRole, 
                   full_name: str = "", email: str = "", created_by: str = "admin") -> bool:
        """
        Create a new user with specified role.
        
        Args:
            username: Unique username
            password: Plain text password to hash
            role: User role (UserRole enum)
            full_name: User's full name
            email: User's email address
            created_by: Username of admin creating this user
            
        Returns:
            True if user created successfully, False otherwise
        """
        try:
            # Load existing config
            config = {}
            if os.path.exists(self.config_file):
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            
            if 'users' not in config:
                config['users'] = {}
            
            # Check if username already exists
            if username in config['users']:
                print(f"Error: Username '{username}' already exists")
                return False
            
            # Hash password
            hashed_password = self.hash_password(password)
            
            # Create user record
            user_id = str(uuid.uuid4())
            config['users'][username] = {
                'id': user_id,
                'password_hash': hashed_password,
                'role': role.value,
                'full_name': full_name,
                'email': email,
                'created_at': datetime.now().isoformat(),
                'created_by': created_by,
                'last_login': None,
                'is_active': True,
                'cost_factor': self.cost_factor
            }
            
            # Save config
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error creating user: {e}")
            return False
    
    def get_user_info(self, username: str) -> Optional[Dict]:
        """
        Get user information (excluding password hash).
        
        Args:
            username: Username to look up
            
        Returns:
            User information dictionary or None if not found
        """
        try:
            if not os.path.exists(self.config_file):
                return None
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            user_data = users.get(username, {})
            
            if not user_data:
                return None
            
            # Return user info without password hash
            return {
                'username': username,
                'id': user_data.get('id'),
                'role': user_data.get('role'),
                'full_name': user_data.get('full_name', ''),
                'email': user_data.get('email', ''),
                'created_at': user_data.get('created_at'),
                'created_by': user_data.get('created_by'),
                'last_login': user_data.get('last_login'),
                'is_active': user_data.get('is_active', True)
            }
            
        except Exception as e:
            print(f"Error getting user info: {e}")
            return None
    
    def get_all_users(self) -> List[Dict]:
        """
        Get information for all users (excluding password hashes).
        
        Returns:
            List of user information dictionaries
        """
        try:
            if not os.path.exists(self.config_file):
                return []
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            user_list = []
            
            for username, user_data in users.items():
                user_info = {
                    'username': username,
                    'id': user_data.get('id'),
                    'role': user_data.get('role'),
                    'full_name': user_data.get('full_name', ''),
                    'email': user_data.get('email', ''),
                    'created_at': user_data.get('created_at'),
                    'created_by': user_data.get('created_by'),
                    'last_login': user_data.get('last_login'),
                    'is_active': user_data.get('is_active', True)
                }
                user_list.append(user_info)
            
            return user_list
            
        except Exception as e:
            print(f"Error getting users: {e}")
            return []
    
    def update_user_role(self, username: str, new_role: UserRole) -> bool:
        """
        Update a user's role.
        
        Args:
            username: Username to update
            new_role: New role to assign
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            users[username]['role'] = new_role.value
            users[username]['updated_at'] = datetime.now().isoformat()
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error updating user role: {e}")
            return False
    
    def deactivate_user(self, username: str) -> bool:
        """
        Deactivate a user account (soft delete).
        
        Args:
            username: Username to deactivate
            
        Returns:
            True if deactivated successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            users[username]['is_active'] = False
            users[username]['deactivated_at'] = datetime.now().isoformat()
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error deactivating user: {e}")
            return False
    
    def activate_user(self, username: str) -> bool:
        """
        Activate a user account.
        
        Args:
            username: Username to activate
            
        Returns:
            True if activated successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            users[username]['is_active'] = True
            if 'deactivated_at' in users[username]:
                del users[username]['deactivated_at']
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error activating user: {e}")
            return False
    
    def reset_user_password(self, username: str, new_password: str) -> bool:
        """
        Reset a user's password (admin function).
        
        Args:
            username: Username to reset password for
            new_password: New password to set
            
        Returns:
            True if reset successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            # Hash new password
            hashed_password = self.hash_password(new_password)
            
            users[username]['password_hash'] = hashed_password
            users[username]['password_reset_at'] = datetime.now().isoformat()
            users[username]['cost_factor'] = self.cost_factor
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error resetting password: {e}")
            return False
    
    def update_user_details(self, username: str, full_name: str = None, email: str = None) -> bool:
        """
        Update user details like full name and email.
        
        Args:
            username: Username to update
            full_name: New full name (optional)
            email: New email (optional)
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            # Update provided fields
            if full_name is not None:
                users[username]['full_name'] = full_name
            if email is not None:
                users[username]['email'] = email
            
            users[username]['updated_at'] = datetime.now().isoformat()
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error updating user details: {e}")
            return False
    
    def update_last_login(self, username: str) -> bool:
        """
        Update user's last login timestamp.
        
        Args:
            username: Username to update
            
        Returns:
            True if updated successfully, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                return False
            
            with open(self.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            if username not in users:
                return False
            
            users[username]['last_login'] = datetime.now().isoformat()
            
            with open(self.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            return True
            
        except Exception as e:
            print(f"Error updating last login: {e}")
            return False
    
    # ============ PERMISSION MANAGEMENT METHODS ============
    
    def get_user_role(self, username: str) -> Optional[UserRole]:
        """
        Get a user's role.
        
        Args:
            username: Username to check
            
        Returns:
            UserRole enum or None if user not found
        """
        user_info = self.get_user_info(username)
        if not user_info or not user_info.get('role'):
            return None
        
        try:
            return UserRole(user_info['role'])
        except ValueError:
            return None
    
    def get_user_permissions(self, username: str) -> Set[Permission]:
        """
        Get all permissions for a user based on their role.
        
        Args:
            username: Username to check
            
        Returns:
            Set of Permission enums
        """
        role = self.get_user_role(username)
        if not role:
            return set()
        
        return self.role_permissions.get(role, set())
    
    def user_has_permission(self, username: str, permission: Permission) -> bool:
        """
        Check if a user has a specific permission.
        
        Args:
            username: Username to check
            permission: Permission to check for
            
        Returns:
            True if user has permission, False otherwise
        """
        user_permissions = self.get_user_permissions(username)
        return permission in user_permissions
    
    def get_role_permissions(self, role: UserRole) -> Set[Permission]:
        """
        Get all permissions for a specific role.
        
        Args:
            role: Role to check
            
        Returns:
            Set of Permission enums
        """
        return self.role_permissions.get(role, set())
    
    def get_role_description(self, role: UserRole) -> str:
        """
        Get a human-readable description of a role's capabilities.
        
        Args:
            role: Role to describe
            
        Returns:
            Description string
        """
        descriptions = {
            UserRole.ADMIN: "Full system access including user management and all features",
            UserRole.MANAGER: "Access to all financial features except user management",
            UserRole.USER: "Can add and view transactions, generate basic reports",
            UserRole.VIEWER: "Read-only access to view transactions and reports"
        }
        return descriptions.get(role, "Unknown role")
    
    def authenticate_user_with_info(self, username: str, password: str) -> Optional[Dict]:
        """
        Authenticate user and return user information if successful.
        
        Args:
            username: Username to authenticate
            password: Plain text password
            
        Returns:
            User information dictionary if authenticated, None otherwise
        """
        if not self.authenticate_user(username, password):
            return None
        
        user_info = self.get_user_info(username)
        if user_info and user_info.get('is_active', True):
            # Update last login
            self.update_last_login(username)
            return user_info
        
        return None
    
    def is_user_active(self, username: str) -> bool:
        """
        Check if a user account is active.
        
        Args:
            username: Username to check
            
        Returns:
            True if user is active, False otherwise
        """
        user_info = self.get_user_info(username)
        return user_info.get('is_active', False) if user_info else False


# Example usage and testing functions
def main():
    """Example usage of the AuthManager class."""
    print("ABEMIGISHAZ Authentication System with bcrypt")
    print("=" * 50)
    
    # Initialize auth manager with cost factor 12
    auth = AuthManager(cost_factor=12)
    
    # Display password strength info
    strength_info = auth.get_password_strength_info()
    print(f"Security Level: {strength_info['strength']}")
    print(f"Cost Factor: {strength_info['cost_factor']}")
    print(f"Iterations: {strength_info['iterations']:,}")
    print(f"Description: {strength_info['description']}")
    print()
    
    # Example password operations
    test_password = "SecurePassword123!"
    
    print("Testing bcrypt operations:")
    print(f"Original password: {test_password}")
    
    # Hash password
    start_time = datetime.now()
    hashed = auth.hash_password(test_password)
    hash_time = (datetime.now() - start_time).total_seconds()
    
    print(f"Hashed password: {hashed}")
    print(f"Hash time: {hash_time:.3f} seconds")
    
    # Verify password
    start_time = datetime.now()
    is_valid = auth.verify_password(test_password, hashed)
    verify_time = (datetime.now() - start_time).total_seconds()
    
    print(f"Password verification: {'✓ VALID' if is_valid else '✗ INVALID'}")
    print(f"Verify time: {verify_time:.3f} seconds")
    
    # Test wrong password
    wrong_valid = auth.verify_password("WrongPassword", hashed)
    print(f"Wrong password test: {'✗ FAILED (good!)' if not wrong_valid else '✓ FAILED (bad!)'}")


if __name__ == "__main__":
    main()
