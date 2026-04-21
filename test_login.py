#!/usr/bin/env python3

import sys
import os

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole, Permission

def test_login():
    """Test the login system with your current credentials."""
    
    print("=" * 60)
    print("     LOGIN SYSTEM TEST")
    print("=" * 60)
    print()
    
    auth = AuthManager()
    
    print("Your admin account details:")
    user_info = auth.get_user_info('admin')
    
    if user_info:
        print(f"   Username: {user_info['username']}")
        print(f"   Role: {user_info['role']}")
        print(f"   Full Name: {user_info['full_name']}")
        print(f"   Active: {user_info['is_active']}")
        print()
    else:
        print("❌ Admin user not found!")
        return
    
    print("Testing login with your credentials...")
    print("Username: admin")
    print("Password: ABEMIGISHA2025")
    
    # Test authentication
    auth_result = auth.authenticate_user('admin', 'ABEMIGISHA2025')
    
    if auth_result:
        print("✅ LOGIN SUCCESSFUL!")
        
        # Test permissions
        permissions = auth.get_user_permissions('admin')
        print(f"\\nYour permissions ({len(permissions)} total):")
        
        key_permissions = [
            Permission.MANAGE_USERS,
            Permission.ADD_TRANSACTION,
            Permission.VIEW_TRANSACTIONS,
            Permission.GENERATE_REPORTS,
            Permission.DELETE_TRANSACTION
        ]
        
        for perm in key_permissions:
            has_perm = auth.user_has_permission('admin', perm)
            status = "✅" if has_perm else "❌"
            perm_name = perm.value.replace('_', ' ').title()
            print(f"   {status} {perm_name}")
        
        print()
        print("🎉 Everything is working correctly!")
        print()
        print("To start using your system:")
        print("   1. Web interface: python web/app.py")
        print("   2. User management: python manage_users.py")
        print("   3. When prompted, use:")
        print("      Username: admin")
        print("      Password: ABEMIGISHA2025")
        
    else:
        print("❌ LOGIN FAILED!")
        print()
        print("Troubleshooting steps:")
        print("   1. Make sure you use exact username: admin (lowercase)")
        print("   2. Make sure you use exact password: ABEMIGISHA2025")
        print("   3. Check for any extra spaces")

if __name__ == "__main__":
    test_login()
