#!/usr/bin/env python3

import sys
import os
import getpass
import json
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole

def emergency_reset():
    """Emergency reset of admin password when locked out."""
    
    print("=" * 60)
    print("     ABEMIGISHAZ EMERGENCY PASSWORD RESET")
    print("=" * 60)
    print()
    print("⚠️  WARNING: This will reset the admin password!")
    print("   Use this only if you're locked out of your system.")
    print()
    
    confirm = input("Are you sure you want to reset the admin password? (yes/NO): ").strip()
    if confirm.lower() != 'yes':
        print("Reset cancelled.")
        return
    
    print()
    print("Setting up new admin password...")
    
    # Get new password
    while True:
        password = getpass.getpass("New admin password: ")
        
        if len(password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        # Confirm password
        confirm_password = getpass.getpass("Confirm new admin password: ")
        
        if password != confirm_password:
            print("❌ Passwords do not match. Please try again.")
            continue
        
        break
    
    # Initialize auth manager
    auth = AuthManager(cost_factor=12)
    
    print("\nCreating secure admin account...")
    print("This may take a moment due to bcrypt hashing...")
    
    start_time = datetime.now()
    
    try:
        # Remove existing admin if present and create new one
        success = auth.create_user(
            username='admin',
            password=password,
            role=UserRole.ADMIN,
            full_name='System Administrator',
            email='admin@abemigishaz.local',
            created_by='emergency_reset'
        )
        
        if not success:
            # If user exists, force update the password
            print("Admin user exists, updating password...")
            
            # Load config and update admin directly
            config = {}
            if os.path.exists(auth.config_file):
                with open(auth.config_file, 'r') as f:
                    config = json.load(f)
            
            if 'users' not in config:
                config['users'] = {}
            
            # Hash new password and update admin
            hashed_password = auth.hash_password(password)
            
            config['users']['admin'] = {
                'id': config['users'].get('admin', {}).get('id', 'admin-001'),
                'password_hash': hashed_password,
                'role': UserRole.ADMIN.value,
                'full_name': 'System Administrator',
                'email': 'admin@abemigishaz.local',
                'created_at': datetime.now().isoformat(),
                'created_by': 'emergency_reset',
                'last_login': None,
                'is_active': True,
                'cost_factor': 12
            }
            
            # Save updated config
            with open(auth.config_file, 'w') as f:
                json.dump(config, f, indent=2)
            
            success = True
        
        hash_time = (datetime.now() - start_time).total_seconds()
        
        if success:
            print(f"✅ Admin password reset successfully!")
            print(f"   Hash time: {hash_time:.3f} seconds")
            print(f"   Username: admin")
            print(f"   Role: ADMIN (full access)")
            print()
            print("🔐 You can now login to your system!")
            print("   • Web interface: python web/app.py")
            print("   • User management: python manage_users.py")
        else:
            print("❌ Failed to reset password.")
            
    except Exception as e:
        print(f"❌ Error during reset: {e}")

def show_current_config():
    """Show current authentication configuration."""
    
    print("=" * 60)
    print("     CURRENT AUTHENTICATION CONFIG")
    print("=" * 60)
    
    auth = AuthManager()
    
    try:
        if os.path.exists(auth.config_file):
            with open(auth.config_file, 'r') as f:
                config = json.load(f)
            
            users = config.get('users', {})
            
            if not users:
                print("No users found in configuration.")
                return
            
            print(f"Configuration file: {auth.config_file}")
            print(f"Number of users: {len(users)}")
            print()
            
            for username, user_data in users.items():
                print(f"User: {username}")
                print(f"  Role: {user_data.get('role', 'unknown')}")
                print(f"  Full Name: {user_data.get('full_name', 'Not set')}")
                print(f"  Created: {user_data.get('created_at', 'Unknown')}")
                print(f"  Last Login: {user_data.get('last_login', 'Never')}")
                print(f"  Active: {user_data.get('is_active', True)}")
                print(f"  Has Password: {'Yes' if user_data.get('password_hash') else 'No'}")
                print()
        else:
            print("No authentication configuration file found.")
            print("Run 'python setup_password.py' to create initial setup.")
            
    except Exception as e:
        print(f"Error reading configuration: {e}")

def test_password_input():
    """Test password input functionality."""
    
    print("=" * 60)
    print("     PASSWORD INPUT TEST")
    print("=" * 60)
    print()
    
    print("Testing getpass module (hidden password input)...")
    
    try:
        # Test getpass
        test_password = getpass.getpass("Enter a test password (hidden): ")
        print(f"✅ getpass working - captured {len(test_password)} characters")
        
        # Test regular input
        print("\nTesting regular input (visible)...")
        visible_password = input("Enter test password (visible): ")
        print(f"✅ Regular input working - captured {len(visible_password)} characters")
        
        print("\n🔧 Input methods are working correctly.")
        print("The issue might be with the stored password or authentication logic.")
        
    except Exception as e:
        print(f"❌ Error with password input: {e}")
        print("\nThis suggests an issue with the getpass module.")
        print("Try using regular input instead.")

def main():
    """Main function for password reset utility."""
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--config':
            show_current_config()
            return
        elif sys.argv[1] == '--test-input':
            test_password_input()
            return
        elif sys.argv[1] == '--help':
            print("ABEMIGISHAZ Emergency Password Reset Utility")
            print("\nUsage:")
            print("  python reset_admin.py              Reset admin password")
            print("  python reset_admin.py --config     Show current config")
            print("  python reset_admin.py --test-input Test password input")
            print("  python reset_admin.py --help       Show this help")
            return
    
    try:
        emergency_reset()
    except KeyboardInterrupt:
        print("\n\nReset cancelled by user.")
    except Exception as e:
        print(f"\nUnexpected error: {e}")

if __name__ == "__main__":
    main()
