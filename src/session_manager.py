#!/usr/bin/env python3

import time
import json
import os
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from auth import AuthManager, UserRole, Permission
from secure_config import secure_config

class SessionManager:
    """
    Manages user sessions, login/logout, session timeout, and current user context.
    Integrates with the existing AuthManager for authentication.
    """
    
    def __init__(self, session_timeout_minutes: int = None, auto_save_session: bool = None):
        """
        Initialize the session manager.
        
        Args:
            session_timeout_minutes: Session timeout in minutes (uses config if None)
            auto_save_session: Whether to save session to file for persistence (uses config if None)
        """
        self.auth_manager = AuthManager()
        
        # Load session configuration
        self.session_config = secure_config.get_dynamic_session_config()
        
        # Use provided values or fall back to config
        self.session_timeout_minutes = session_timeout_minutes or self.session_config['default_timeout_minutes']
        self.auto_save_session = auto_save_session if auto_save_session is not None else self.session_config['auto_save_sessions']
        self.session_file = "config/.current_session"
        
        # Current session data
        self.current_user = None
        self.session_start_time = None
        self.last_activity_time = None
        self.login_attempts = {}  # Track failed login attempts
        
        # Get security config for login attempts
        security_config = secure_config.get_security_config()
        self.max_login_attempts = security_config['max_login_attempts']
        self.lockout_duration_minutes = security_config['lockout_duration']
        
        # SECURITY: Session validation data
        self.session_id = None
        self.initial_user_agent = None  # For additional validation if needed
        
        # Session extension tracking
        self.extension_count = 0
        self.max_extensions = self.session_config['max_extension_count']
        self.warning_minutes = self.session_config['warning_before_expiry_minutes']
        self.grace_period_minutes = self.session_config['grace_period_minutes']
        
        # SECURITY FIX: Clear any existing session file on startup
        self._clear_session_file()
        
        # DO NOT auto-load sessions - always require fresh login
        # self._load_session()  # REMOVED for security
        
        # Initialize session monitoring
        try:
            from session_monitor import session_monitor
            self.session_monitor = session_monitor
        except ImportError:
            self.session_monitor = None
            print("Warning: Session monitoring not available")
    
    def _load_session(self):
        """Load existing session from file if available and valid."""
        if not self.auto_save_session or not os.path.exists(self.session_file):
            return
        
        try:
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            # Check if session is still valid
            session_start = datetime.fromisoformat(session_data.get('session_start_time', ''))
            last_activity = datetime.fromisoformat(session_data.get('last_activity_time', ''))
            
            # Check if session has expired
            if self._is_session_expired(last_activity):
                self._clear_session_file()
                return
            
            # Restore session
            self.current_user = session_data.get('current_user')
            self.session_start_time = session_start
            self.last_activity_time = last_activity
            
            print(f"Restored session for user: {self.current_user['username']}")
            
        except Exception as e:
            print(f"Error loading session: {e}")
            self._clear_session_file()
    
    def _save_session(self):
        """Save current session to file."""
        if not self.auto_save_session or not self.current_user:
            return
        
        try:
            session_data = {
                'current_user': self.current_user,
                'session_start_time': self.session_start_time.isoformat(),
                'last_activity_time': self.last_activity_time.isoformat()
            }
            
            # Ensure config directory exists
            os.makedirs(os.path.dirname(self.session_file), exist_ok=True)
            
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
                
        except Exception as e:
            print(f"Error saving session: {e}")
    
    def _clear_session_file(self):
        """Clear session file."""
        try:
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
        except Exception as e:
            print(f"Error clearing session file: {e}")
    
    def _is_session_expired(self, last_activity_time: datetime) -> bool:
        """Check if session has expired based on last activity."""
        timeout_delta = timedelta(minutes=self.session_timeout_minutes)
        return datetime.now() - last_activity_time > timeout_delta
    
    def _is_user_locked_out(self, username: str) -> bool:
        """Check if user is locked out due to failed login attempts."""
        if username not in self.login_attempts:
            return False
        
        attempts_data = self.login_attempts[username]
        if attempts_data['count'] < self.max_login_attempts:
            return False
        
        # Check if lockout period has expired
        lockout_time = datetime.fromisoformat(attempts_data['last_attempt'])
        lockout_duration = timedelta(minutes=self.lockout_duration_minutes)
        
        if datetime.now() - lockout_time > lockout_duration:
            # Reset attempts after lockout period
            self.login_attempts[username] = {'count': 0, 'last_attempt': None}
            return False
        
        return True
    
    def _record_failed_login(self, username: str):
        """Record a failed login attempt."""
        if username not in self.login_attempts:
            self.login_attempts[username] = {'count': 0, 'last_attempt': None}
        
        self.login_attempts[username]['count'] += 1
        self.login_attempts[username]['last_attempt'] = datetime.now().isoformat()
    
    def _reset_failed_login_attempts(self, username: str):
        """Reset failed login attempts for a user."""
        if username in self.login_attempts:
            self.login_attempts[username] = {'count': 0, 'last_attempt': None}
    
    def login(self, username: str, password: str) -> bool:
        """
        Authenticate user and start a new session.
        
        Args:
            username: Username to authenticate
            password: Password to verify
            
        Returns:
            True if login successful, False otherwise
        """
        try:
            # Check if user is locked out
            if self._is_user_locked_out(username):
                remaining_time = self.get_lockout_remaining_time(username)
                print(f"Account locked due to too many failed attempts. Try again in {remaining_time} minutes.")
                return False
            
            # Authenticate with AuthManager
            user_info = self.auth_manager.authenticate_user_with_info(username, password)
            
            if not user_info:
                self._record_failed_login(username)
                remaining_attempts = self.max_login_attempts - self.login_attempts[username]['count']
                if remaining_attempts > 0:
                    print(f"Invalid username or password. {remaining_attempts} attempts remaining.")
                else:
                    print(f"Account locked for {self.lockout_duration_minutes} minutes due to too many failed attempts.")
                return False
            
            # Check if user account is active
            if not user_info.get('is_active', False):
                print("Account is deactivated. Please contact an administrator.")
                return False
            
            # Successful login
            self._reset_failed_login_attempts(username)
            self.current_user = user_info
            self.session_start_time = datetime.now()
            self.last_activity_time = datetime.now()
            
            # Log session event for monitoring
            if self.session_monitor:
                self.session_monitor.log_session_event(
                    username=username,
                    event_type='login',
                    timeout_minutes=self.session_timeout_minutes,
                    role=user_info['role']
                )
            
            # Save session if enabled
            self._save_session()
            
            print(f"\n✓ Welcome, {user_info['full_name'] or username}!")
            print(f"Role: {user_info['role'].title()}")
            print(f"Session timeout: {self.session_timeout_minutes} minutes")
            
            return True
            
        except Exception as e:
            print(f"Login error: {e}")
            return False
    
    def logout(self):
        """Logout current user and clear session."""
        if self.current_user:
            username = self.current_user['username']
            session_duration = datetime.now() - self.session_start_time
            
            # Log session event for monitoring
            if self.session_monitor:
                self.session_monitor.log_session_event(
                    username=username,
                    event_type='logout',
                    session_duration=int(session_duration.total_seconds()),
                    extensions_used=self.extension_count
                )
            
            print(f"\n✓ Goodbye, {self.current_user['full_name'] or username}!")
            print(f"Session duration: {self._format_duration(session_duration)}")
            
            # Clear session data
            self.current_user = None
            self.session_start_time = None
            self.last_activity_time = None
            
            # Clear session file
            self._clear_session_file()
        else:
            print("No active session to logout.")
    
    def is_logged_in(self) -> bool:
        """Check if a user is currently logged in."""
        return self.current_user is not None
    
    def check_session_timeout(self) -> bool:
        """
        Check if current session has timed out.
        
        Returns:
            True if session is valid, False if timed out
        """
        if not self.is_logged_in():
            return False
        
        if self._is_session_expired(self.last_activity_time):
            # Log timeout event for monitoring
            if self.session_monitor and self.current_user:
                session_duration = datetime.now() - self.session_start_time
                self.session_monitor.log_session_event(
                    username=self.current_user['username'],
                    event_type='timeout',
                    session_duration=int(session_duration.total_seconds()),
                    timeout_minutes=self.session_timeout_minutes,
                    extensions_used=self.extension_count
                )
            
            print(f"\n⚠️ Session expired after {self.session_timeout_minutes} minutes of inactivity.")
            self.logout()
            return False
        
        return True
    
    def update_activity(self):
        """Update last activity time to prevent session timeout."""
        if self.is_logged_in():
            self.last_activity_time = datetime.now()
            if self.auto_save_session:
                self._save_session()
    
    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Get current logged-in user information."""
        if self.check_session_timeout():
            return self.current_user
        return None
    
    def get_current_username(self) -> Optional[str]:
        """Get current logged-in username."""
        user = self.get_current_user()
        return user['username'] if user else None
    
    def get_current_user_role(self) -> Optional[UserRole]:
        """Get current user's role."""
        user = self.get_current_user()
        if not user:
            return None
        
        try:
            return UserRole(user['role'])
        except ValueError:
            return None
    
    def has_permission(self, permission: Permission) -> bool:
        """
        Check if current user has a specific permission.
        
        Args:
            permission: Permission to check
            
        Returns:
            True if user has permission, False otherwise
        """
        username = self.get_current_username()
        if not username:
            return False
        
        return self.auth_manager.user_has_permission(username, permission)
    
    def get_session_info(self) -> Optional[Dict[str, Any]]:
        """Get current session information."""
        if not self.is_logged_in():
            return None
        
        session_duration = datetime.now() - self.session_start_time
        time_since_activity = datetime.now() - self.last_activity_time
        time_until_timeout = timedelta(minutes=self.session_timeout_minutes) - time_since_activity
        
        return {
            'username': self.current_user['username'],
            'full_name': self.current_user['full_name'],
            'role': self.current_user['role'],
            'session_start': self.session_start_time.isoformat(),
            'last_activity': self.last_activity_time.isoformat(),
            'session_duration': str(session_duration),
            'time_until_timeout': str(time_until_timeout) if time_until_timeout.total_seconds() > 0 else "Expired"
        }
    
    def get_lockout_remaining_time(self, username: str) -> int:
        """Get remaining lockout time in minutes for a user."""
        if username not in self.login_attempts:
            return 0
        
        attempts_data = self.login_attempts[username]
        if attempts_data['count'] < self.max_login_attempts:
            return 0
        
        last_attempt = datetime.fromisoformat(attempts_data['last_attempt'])
        lockout_end = last_attempt + timedelta(minutes=self.lockout_duration_minutes)
        remaining = lockout_end - datetime.now()
        
        return max(0, int(remaining.total_seconds() / 60))
    
    def _format_duration(self, duration: timedelta) -> str:
        """Format duration for display."""
        total_seconds = int(duration.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        if hours > 0:
            return f"{hours}h {minutes}m {seconds}s"
        elif minutes > 0:
            return f"{minutes}m {seconds}s"
        else:
            return f"{seconds}s"
    
    def change_session_timeout(self, new_timeout_minutes: int):
        """Change session timeout duration."""
        if new_timeout_minutes < 1:
            print("Timeout must be at least 1 minute.")
            return False
        
        self.session_timeout_minutes = new_timeout_minutes
        print(f"Session timeout changed to {new_timeout_minutes} minutes.")
        
        if self.auto_save_session:
            self._save_session()
        
        return True
    
    def extend_session(self, minutes: int = 30):
        """Extend current session by specified minutes."""
        if not self.is_logged_in():
            print("No active session to extend.")
            return False
        
        # Check if extensions are allowed
        if not self.session_config.get('allow_extension', True):
            print("Session extensions are not allowed.")
            return False
        
        # Check extension limit
        if self.extension_count >= self.max_extensions:
            print(f"Maximum number of extensions ({self.max_extensions}) reached.")
            return False
        
        # Update activity time to extend session
        self.last_activity_time = datetime.now()
        self.extension_count += 1
        
        # Log extension event for monitoring
        if self.session_monitor and self.current_user:
            self.session_monitor.log_session_event(
                username=self.current_user['username'],
                event_type='extend',
                timeout_minutes=self.session_timeout_minutes,
                extensions_used=self.extension_count
            )
        
        if self.auto_save_session:
            self._save_session()
        
        print(f"Session extended by {minutes} minutes. Extensions used: {self.extension_count}/{self.max_extensions}")
        return True
    
    def get_session_warning_info(self) -> Optional[Dict[str, Any]]:
        """Check if session is approaching timeout and return warning information."""
        if not self.is_logged_in():
            return None
        
        time_since_activity = datetime.now() - self.last_activity_time
        time_until_timeout = timedelta(minutes=self.session_timeout_minutes) - time_since_activity
        
        # Check if we're in the warning period
        if time_until_timeout.total_seconds() <= (self.warning_minutes * 60):
            return {
                'warning': True,
                'minutes_remaining': max(0, int(time_until_timeout.total_seconds() / 60)),
                'seconds_remaining': max(0, int(time_until_timeout.total_seconds())),
                'can_extend': (self.session_config.get('allow_extension', True) and 
                             self.extension_count < self.max_extensions),
                'extensions_used': self.extension_count,
                'max_extensions': self.max_extensions
            }
        
        return {
            'warning': False,
            'minutes_remaining': int(time_until_timeout.total_seconds() / 60),
            'can_extend': (self.session_config.get('allow_extension', True) and 
                         self.extension_count < self.max_extensions),
            'extensions_used': self.extension_count,
            'max_extensions': self.max_extensions
        }
    
    def check_session_timeout_with_grace(self) -> Dict[str, Any]:
        """
        Check session timeout with grace period and warning support.
        
        Returns:
            Dict with session status, warning info, and grace period data
        """
        if not self.is_logged_in():
            return {'valid': False, 'reason': 'not_logged_in'}
        
        time_since_activity = datetime.now() - self.last_activity_time
        timeout_delta = timedelta(minutes=self.session_timeout_minutes)
        grace_delta = timedelta(minutes=self.grace_period_minutes)
        
        if time_since_activity > timeout_delta + grace_delta:
            # Session expired beyond grace period
            print(f"\n⚠️ Session expired after {self.session_timeout_minutes} minutes of inactivity.")
            print(f"Grace period of {self.grace_period_minutes} minutes also expired.")
            self.logout()
            return {'valid': False, 'reason': 'expired_with_grace'}
        
        elif time_since_activity > timeout_delta:
            # In grace period
            grace_remaining = (timeout_delta + grace_delta) - time_since_activity
            return {
                'valid': True,
                'in_grace_period': True,
                'grace_seconds_remaining': int(grace_remaining.total_seconds()),
                'reason': 'grace_period'
            }
        
        # Session is valid
        return {'valid': True, 'in_grace_period': False, 'reason': 'active'}
    
    def update_session_config_dynamically(self, config_updates: Dict[str, Any]) -> bool:
        """Update session configuration dynamically (admin only)."""
        username = self.get_current_username()
        if not username or not self.has_permission(Permission.MANAGE_USERS):
            print("Only administrators can update session configuration.")
            return False
        
        try:
            # Update secure config
            success = secure_config.update_session_config(config_updates)
            
            if success:
                # Reload configuration
                self.session_config = secure_config.get_dynamic_session_config()
                
                # Update current instance values if they were changed
                if 'default_timeout_minutes' in config_updates:
                    self.session_timeout_minutes = config_updates['default_timeout_minutes']
                
                if 'max_extension_count' in config_updates:
                    self.max_extensions = config_updates['max_extension_count']
                
                if 'warning_before_expiry_minutes' in config_updates:
                    self.warning_minutes = config_updates['warning_before_expiry_minutes']
                
                if 'grace_period_minutes' in config_updates:
                    self.grace_period_minutes = config_updates['grace_period_minutes']
                
                print("✓ Session configuration updated successfully!")
                
                # Log the configuration change
                from logging_config import log_user_action
                log_user_action('session_config_update', username=username, 
                               details=f"Updated: {', '.join(config_updates.keys())}")
                
                return True
            else:
                print("✗ Failed to update session configuration.")
                return False
                
        except Exception as e:
            print(f"Error updating session configuration: {e}")
            return False
    
    def get_current_session_config(self) -> Dict[str, Any]:
        """Get current session configuration for display."""
        return {
            'timeout_minutes': self.session_timeout_minutes,
            'warning_minutes': self.warning_minutes,
            'grace_period_minutes': self.grace_period_minutes,
            'max_extensions': self.max_extensions,
            'allow_extension': self.session_config.get('allow_extension', True),
            'auto_save_sessions': self.auto_save_session,
            'current_extensions': self.extension_count,
            'max_login_attempts': self.max_login_attempts,
            'lockout_duration_minutes': self.lockout_duration_minutes
        }


# Example usage and testing
def main():
    """Example usage of SessionManager."""
    print("ABEMIGISHAZ Session Management System")
    print("=" * 50)
    
    session_manager = SessionManager(session_timeout_minutes=30)
    
    while True:
        if not session_manager.is_logged_in():
            print("\n--- LOGIN REQUIRED ---")
            username = input("Username: ").strip()
            password = input("Password: ").strip()
            
            if not username or not password:
                print("Username and password are required.")
                continue
            
            if session_manager.login(username, password):
                continue
            else:
                retry = input("\nTry again? (y/n): ").lower().startswith('y')
                if not retry:
                    break
                continue
        
        # User is logged in - show session menu
        print("\n--- SESSION MENU ---")
        print("1. View Session Info")
        print("2. Check Permissions")
        print("3. Extend Session")
        print("4. Change Timeout")
        print("5. Logout")
        print("0. Exit")
        
        try:
            choice = input("\nSelect option: ").strip()
            
            if choice == "0":
                session_manager.logout()
                break
            elif choice == "1":
                info = session_manager.get_session_info()
                if info:
                    print("\n--- SESSION INFO ---")
                    for key, value in info.items():
                        print(f"{key.replace('_', ' ').title()}: {value}")
                else:
                    print("No active session.")
            elif choice == "2":
                print("\n--- PERMISSION CHECK ---")
                print(f"Add Transaction: {'✓' if session_manager.has_permission(Permission.ADD_TRANSACTION) else '✗'}")
                print(f"Manage Users: {'✓' if session_manager.has_permission(Permission.MANAGE_USERS) else '✗'}")
                print(f"Generate Reports: {'✓' if session_manager.has_permission(Permission.GENERATE_REPORTS) else '✗'}")
            elif choice == "3":
                minutes = input("Extend by how many minutes? (default 30): ").strip()
                minutes = int(minutes) if minutes.isdigit() else 30
                session_manager.extend_session(minutes)
            elif choice == "4":
                new_timeout = input("New timeout in minutes: ").strip()
                if new_timeout.isdigit():
                    session_manager.change_session_timeout(int(new_timeout))
                else:
                    print("Invalid timeout value.")
            elif choice == "5":
                session_manager.logout()
            else:
                print("Invalid choice.")
            
            # Update activity
            session_manager.update_activity()
            
        except KeyboardInterrupt:
            print("\n\nExiting...")
            session_manager.logout()
            break


if __name__ == "__main__":
    main()
