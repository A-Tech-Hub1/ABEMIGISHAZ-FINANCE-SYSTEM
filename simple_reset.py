#!/usr/bin/env python3

import sys
import os
import json
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole

def simple_reset_with_visible_input():
    """Reset admin password with visible input (easier for troubleshooting)."""
    
    print("=" * 60)
    print("     SIMPLE ADMIN PASSWORD RESET")
    print("=" * 60)
    print()
    
    print("This tool will reset your admin password using VISIBLE input.")
    print("Your password will be shown on screen - make sure nobody is watching!")
    print()
    
    # Get new password with visible input
    while True:
        password = input("New admin password (visible): ").strip()
        
        if not password:
            print("❌ Password cannot be empty.")
            continue
            
        if len(password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        # Confirm password
        confirm_password = input("Confirm admin password (visible): ").strip()
        
        if password != confirm_password:
            print("❌ Passwords do not match. Please try again.")
            continue
        
        break
    
    print(f"\nYou entered: '{password}'")
    print(f"Length: {len(password)} characters")
    
    # Initialize auth manager
    auth = AuthManager(cost_factor=12)
    
    print("\nCreating secure admin account...")
    
    try:
        # Force update the admin password
        config = {}
        if os.path.exists(auth.config_file):
            with open(auth.config_file, 'r') as f:
                config = json.load(f)
        
        if 'users' not in config:
            config['users'] = {}
        
        # Hash new password
        print("Hashing password with bcrypt...")
        start_time = datetime.now()
        hashed_password = auth.hash_password(password)
        hash_time = (datetime.now() - start_time).total_seconds()
        
        print(f"✅ Password hashed successfully in {hash_time:.3f} seconds")
        print(f"Hash preview: {hashed_password[:30]}...")
        
        # Update admin user with proper format
        config['users']['admin'] = {
            'id': 'admin-001',
            'password_hash': hashed_password,
            'role': UserRole.ADMIN.value,
            'full_name': 'System Administrator',
            'email': 'admin@abemigishaz.local',
            'created_at': datetime.now().isoformat(),
            'created_by': 'simple_reset',
            'last_login': None,
            'is_active': True,
            'cost_factor': 12
        }
        
        # Save updated config
        with open(auth.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print("✅ Configuration saved successfully!")
        
        # Test the new password immediately
        print("\nTesting new password...")
        test_result = auth.authenticate_user('admin', password)
        
        if test_result:
            print("✅ Password test SUCCESSFUL!")
            print(f"   Username: admin")
            print(f"   Password: {password}")
            print(f"   Role: ADMIN")
            print()
            print("🎉 Admin password reset complete!")
            print("You can now login to your system.")
        else:
            print("❌ Password test FAILED!")
            print("There might be an issue with the authentication system.")
            
    except Exception as e:
        print(f"❌ Error during reset: {e}")
        import traceback
        traceback.print_exc()

def quick_test_auth():
    """Quick test of the authentication system."""
    
    print("=" * 60)
    print("     AUTHENTICATION SYSTEM TEST")
    print("=" * 60)
    print()
    
    auth = AuthManager()
    
    # Test with a known password
    test_passwords = ["admin", "ABEMIGISHAZ2024", "password", "admin123"]
    
    print("Testing common passwords...")
    for test_pass in test_passwords:
        print(f"Testing password: '{test_pass}'")
        result = auth.authenticate_user('admin', test_pass)
        print(f"  Result: {'✅ SUCCESS' if result else '❌ Failed'}")
    
    print()
    print("If none worked, run:")
    print("  python simple_reset.py")

def main():
    """Main function."""
    
    if len(sys.argv) > 1 and sys.argv[1] == '--test':
        quick_test_auth()
    elif len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("Simple Password Reset Tool")
        print("\nUsage:")
        print("  python simple_reset.py       Reset admin password (visible input)")
        print("  python simple_reset.py --test   Test authentication")
        print("  python simple_reset.py --help   Show this help")
    else:
        simple_reset_with_visible_input()

if __name__ == "__main__":
    main()
