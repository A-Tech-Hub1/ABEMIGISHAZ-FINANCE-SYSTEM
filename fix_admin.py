#!/usr/bin/env python3

import sys
import os
import json
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole

def fix_admin_account():
    """Fix the admin account to work with the new multi-user system."""
    
    print("=" * 60)
    print("     FIX ADMIN ACCOUNT FOR MULTI-USER SYSTEM")
    print("=" * 60)
    print()
    
    auth_file = "config/auth.json"
    
    print("This will fix your admin account to work with the new system.")
    print("You'll set a new password that will definitely work.")
    print()
    
    # Get desired password
    print("Enter your desired admin password:")
    new_password = input("Password (will be visible): ").strip()
    
    if len(new_password) < 8:
        print("❌ Password should be at least 8 characters for security.")
        use_anyway = input("Use this password anyway? (y/N): ").strip().lower()
        if use_anyway != 'y':
            print("Operation cancelled.")
            return
    
    print(f"\nPassword set to: '{new_password}'")
    print(f"Length: {len(new_password)} characters")
    
    try:
        # Initialize auth manager
        auth = AuthManager(cost_factor=12)
        
        print("\nStep 1: Hashing password with bcrypt...")
        start_time = datetime.now()
        hashed_password = auth.hash_password(new_password)
        hash_time = (datetime.now() - start_time).total_seconds()
        
        print(f"✅ Password hashed in {hash_time:.3f} seconds")
        
        print("\nStep 2: Creating proper admin user structure...")
        
        # Create new admin structure
        admin_user = {
            'id': 'admin-001',
            'password_hash': hashed_password,
            'role': UserRole.ADMIN.value,  # This is the key fix!
            'full_name': 'System Administrator',
            'email': 'admin@abemigishaz.local',
            'created_at': datetime.now().isoformat(),
            'created_by': 'fix_script',
            'last_login': None,
            'is_active': True,
            'cost_factor': 12
        }
        
        # Prepare config structure
        config = {
            'users': {
                'admin': admin_user
            }
        }
        
        # Save configuration
        os.makedirs('config', exist_ok=True)
        with open(auth_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print("✅ Admin user structure created")
        
        print("\nStep 3: Testing authentication...")
        
        # Test authentication
        auth_result = auth.authenticate_user('admin', new_password)
        user_info = auth.get_user_info('admin')
        
        if auth_result and user_info:
            print("✅ Authentication test PASSED!")
            print(f"   Username: {user_info['username']}")
            print(f"   Role: {user_info['role']}")
            print(f"   Full Name: {user_info['full_name']}")
            print(f"   Active: {user_info['is_active']}")
            
            # Test permissions
            has_manage_users = auth.user_has_permission('admin', auth.role_permissions[UserRole.ADMIN])
            print(f"   Has Admin Permissions: {'✅ Yes' if has_manage_users else '❌ No'}")
            
            print()
            print("🎉 SUCCESS! Your admin account is now fixed!")
            print()
            print("You can now:")
            print(f"   • Login with username: admin")
            print(f"   • Login with password: {new_password}")
            print(f"   • Start web app: python web/app.py")
            print(f"   • Manage users: python manage_users.py")
            
        else:
            print("❌ Authentication test FAILED!")
            print("Debug information:")
            print(f"   Auth result: {auth_result}")
            print(f"   User info: {user_info}")
            
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    fix_admin_account()
