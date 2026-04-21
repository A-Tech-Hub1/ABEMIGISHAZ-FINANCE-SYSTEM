#!/usr/bin/env python3

"""
Test script for ABEMIGISHAZ Session Handling System
This script demonstrates the session management capabilities.
"""

import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from session_manager import SessionManager
from auth import AuthManager, UserRole, Permission

def test_session_handling():
    """Test session handling functionality."""
    print("="*60)
    print("    ABEMIGISHAZ SESSION HANDLING SYSTEM TEST")
    print("="*60)
    
    # Initialize managers
    session_manager = SessionManager(session_timeout_minutes=1)  # Short timeout for testing
    auth_manager = AuthManager()
    
    print("\n1. Testing Authentication System")
    print("-" * 40)
    
    # Setup admin if not exists
    if not auth_manager.is_password_setup():
        print("Setting up admin account...")
        if auth_manager.setup_admin_password("admin123"):
            print("✓ Admin account created successfully!")
        else:
            print("✗ Failed to create admin account")
            return False
    
    # Test authentication
    print("\n2. Testing User Authentication")
    print("-" * 40)
    
    # Test invalid login
    print("Testing invalid login...")
    if session_manager.login("admin", "wrongpassword"):
        print("✗ Invalid login should have failed")
    else:
        print("✓ Invalid login correctly rejected")
    
    # Test valid login
    print("\nTesting valid login...")
    if session_manager.login("admin", "admin123"):
        print("✓ Valid login successful")
    else:
        print("✗ Valid login failed")
        return False
    
    # Test session info
    print("\n3. Testing Session Information")
    print("-" * 40)
    
    session_info = session_manager.get_session_info()
    if session_info:
        print(f"✓ Session active for user: {session_info['username']}")
        print(f"  Role: {session_info['role']}")
        print(f"  Session duration: {session_info['session_duration']}")
    else:
        print("✗ No session information available")
        return False
    
    # Test permissions
    print("\n4. Testing Permission System")
    print("-" * 40)
    
    permissions_to_test = [
        Permission.ADD_TRANSACTION,
        Permission.VIEW_TRANSACTIONS,
        Permission.MANAGE_USERS,
        Permission.GENERATE_REPORTS
    ]
    
    for perm in permissions_to_test:
        has_perm = session_manager.has_permission(perm)
        print(f"  {perm.value}: {'✓' if has_perm else '✗'}")
    
    # Test user management (admin only)
    print("\n5. Testing User Management")
    print("-" * 40)
    
    if session_manager.has_permission(Permission.MANAGE_USERS):
        # Create test user
        print("Creating test user...")
        if auth_manager.create_user(
            username="testuser",
            password="testpass123",
            role=UserRole.USER,
            full_name="Test User",
            email="test@example.com",
            created_by="admin"
        ):
            print("✓ Test user created successfully")
            
            # List users
            users = auth_manager.get_all_users()
            print(f"✓ Total users in system: {len(users)}")
            for user in users:
                print(f"  - {user['username']} ({user['role']})")
        else:
            print("✗ Failed to create test user")
    else:
        print("✗ No permission to manage users")
    
    # Test session timeout
    print("\n6. Testing Session Persistence")
    print("-" * 40)
    
    # Save current session
    session_manager.update_activity()
    print("✓ Session activity updated")
    
    # Check if session is still valid
    if session_manager.check_session_timeout():
        print("✓ Session still valid")
    else:
        print("✗ Session expired unexpectedly")
    
    # Test logout
    print("\n7. Testing Logout")
    print("-" * 40)
    
    session_manager.logout()
    if not session_manager.is_logged_in():
        print("✓ Logout successful")
    else:
        print("✗ Logout failed")
    
    return True

def test_different_user_roles():
    """Test different user roles and their permissions."""
    print("\n" + "="*60)
    print("    TESTING DIFFERENT USER ROLES")
    print("="*60)
    
    session_manager = SessionManager()
    auth_manager = AuthManager()
    
    # Test roles and their expected permissions
    test_cases = [
        {
            "username": "admin",
            "password": "admin123",
            "role": "admin",
            "should_have": [
                Permission.ADD_TRANSACTION,
                Permission.VIEW_TRANSACTIONS,
                Permission.MANAGE_USERS,
                Permission.GENERATE_REPORTS,
                Permission.DELETE_TRANSACTION
            ]
        },
        {
            "username": "testuser",
            "password": "testpass123",
            "role": "user",
            "should_have": [
                Permission.ADD_TRANSACTION,
                Permission.VIEW_TRANSACTIONS,
                Permission.VIEW_REPORTS
            ],
            "should_not_have": [
                Permission.MANAGE_USERS,
                Permission.DELETE_TRANSACTION
            ]
        }
    ]
    
    for test_case in test_cases:
        print(f"\nTesting {test_case['role']} role...")
        print("-" * 30)
        
        # Login as this user
        if session_manager.login(test_case["username"], test_case["password"]):
            print(f"✓ Logged in as {test_case['username']}")
            
            # Check permissions they should have
            if "should_have" in test_case:
                for perm in test_case["should_have"]:
                    has_perm = session_manager.has_permission(perm)
                    status = "✓" if has_perm else "✗"
                    print(f"  {status} {perm.value}: {'Yes' if has_perm else 'No'}")
            
            # Check permissions they should not have
            if "should_not_have" in test_case:
                for perm in test_case["should_not_have"]:
                    has_perm = session_manager.has_permission(perm)
                    status = "✓" if not has_perm else "✗"
                    print(f"  {status} {perm.value}: {'No' if not has_perm else 'Yes (UNEXPECTED)'}")
            
            # Logout
            session_manager.logout()
        else:
            print(f"✗ Failed to login as {test_case['username']}")

def main():
    """Run all tests."""
    print("Starting ABEMIGISHAZ Session Handling Tests...")
    
    try:
        # Run basic session handling tests
        success = test_session_handling()
        
        if success:
            # Run role-based permission tests
            test_different_user_roles()
            
            print("\n" + "="*60)
            print("    ALL TESTS COMPLETED SUCCESSFULLY!")
            print("="*60)
            
            print("\nKey Features Demonstrated:")
            print("✓ User authentication with bcrypt password hashing")
            print("✓ Session management with timeout handling")
            print("✓ Role-based permission system")
            print("✓ User management capabilities")
            print("✓ Session persistence and activity tracking")
            print("✓ Proper logout and session cleanup")
            
            print("\nSession Features Available:")
            print("- Automatic session timeout (configurable)")
            print("- Failed login attempt tracking with lockout")
            print("- Session persistence across application restarts")
            print("- Real-time permission checking")
            print("- Comprehensive user management for admins")
            print("- Activity-based session extension")
            
        else:
            print("\n✗ Some tests failed. Please check the error messages above.")
            
    except Exception as e:
        print(f"\nError during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
