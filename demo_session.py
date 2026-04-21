#!/usr/bin/env python3

"""
Session Handling Demonstration for ABEMIGISHAZ
This script demonstrates the comprehensive session management capabilities.
"""

import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from session_manager import SessionManager
from auth import AuthManager, UserRole, Permission

def demo_session_features():
    """Demonstrate session handling features without requiring login."""
    print("="*70)
    print("         ABEMIGISHAZ SESSION HANDLING SYSTEM DEMO")
    print("="*70)
    
    # Initialize managers
    session_manager = SessionManager(session_timeout_minutes=30)
    auth_manager = AuthManager()
    
    print("\n📋 CURRENT SYSTEM STATUS")
    print("-" * 50)
    
    # Show existing users
    users = auth_manager.get_all_users()
    print(f"Total users in system: {len(users)}")
    
    print("\nExisting users:")
    for user in users:
        status = "✓ Active" if user.get('is_active', False) else "✗ Inactive"
        last_login = user.get('last_login', 'Never')[:19] if user.get('last_login') else 'Never'
        print(f"  • {user['username']} ({user['role']}) - {status}")
        print(f"    Full Name: {user.get('full_name') or 'N/A'}")
        print(f"    Last Login: {last_login}")
        print()
    
    print("\n🔐 AUTHENTICATION SYSTEM FEATURES")
    print("-" * 50)
    
    # Show authentication features
    print("✓ bcrypt password hashing with configurable cost factor")
    print("✓ Failed login attempt tracking and account lockout")
    print("✓ User account activation/deactivation")
    print("✓ Password reset functionality")
    print("✓ Role-based permission system")
    
    # Show password strength info
    strength_info = auth_manager.get_password_strength_info()
    print(f"\nPassword Security:")
    print(f"  • Cost Factor: {strength_info['cost_factor']}")
    print(f"  • Hash Iterations: {strength_info['iterations']:,}")
    print(f"  • Security Level: {strength_info['strength']}")
    print(f"  • Description: {strength_info['description']}")
    
    print("\n🔄 SESSION MANAGEMENT FEATURES")
    print("-" * 50)
    
    print("✓ Automatic session timeout (configurable)")
    print("✓ Session persistence across application restarts")
    print("✓ Real-time activity tracking")
    print("✓ Session extension capabilities")
    print("✓ Secure session cleanup on logout")
    print(f"✓ Current timeout setting: {session_manager.session_timeout_minutes} minutes")
    
    print("\n👥 USER ROLES AND PERMISSIONS")
    print("-" * 50)
    
    roles = [UserRole.ADMIN, UserRole.MANAGER, UserRole.USER, UserRole.VIEWER]
    
    for role in roles:
        permissions = auth_manager.get_role_permissions(role)
        description = auth_manager.get_role_description(role)
        
        print(f"\n{role.value.upper()} Role:")
        print(f"  Description: {description}")
        print(f"  Permissions ({len(permissions)}):")
        
        for perm in permissions:
            print(f"    • {perm.value.replace('_', ' ').title()}")
    
    print("\n🛡️ SECURITY FEATURES")
    print("-" * 50)
    
    print("✓ Login attempt monitoring and account lockout")
    print(f"✓ Maximum login attempts: {session_manager.max_login_attempts}")
    print(f"✓ Lockout duration: {session_manager.lockout_duration_minutes} minutes")
    print("✓ Session timeout protection")
    print("✓ Permission checking on every action")
    print("✓ Secure password storage (never stored in plain text)")
    print("✓ Activity-based session management")
    
    print("\n📊 SESSION PERSISTENCE")
    print("-" * 50)
    
    session_file = session_manager.session_file
    session_exists = os.path.exists(session_file)
    
    print(f"Session file location: {session_file}")
    print(f"Session auto-save: {'Enabled' if session_manager.auto_save_session else 'Disabled'}")
    print(f"Existing session: {'Found' if session_exists else 'None'}")
    
    if session_exists:
        try:
            import json
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            print(f"Session user: {session_data.get('current_user', {}).get('username', 'Unknown')}")
        except:
            print("Session file exists but couldn't read details")
    
    print("\n🎛️ MENU SYSTEM INTEGRATION")
    print("-" * 50)
    
    print("The main application now includes:")
    print("✓ Login required before system access")
    print("✓ Permission-based menu filtering")
    print("✓ Session timeout checks before each action")
    print("✓ Activity tracking on user interactions")
    print("✓ Graceful logout and session cleanup")
    print("✓ Admin-only user management interface")
    print("✓ Session information display")
    print("✓ Password change functionality")
    
    print("\n📱 NEW MENU OPTIONS")
    print("-" * 50)
    
    print("The application now includes these session-related options:")
    print("  10. User Management (Admin only)")
    print("      • List all users")
    print("      • Create new users")
    print("      • Activate/deactivate accounts")
    print("      • Reset passwords")
    print("      • Update user roles")
    print()
    print("  11. Session Info")
    print("      • Current user information")
    print("      • Session duration")
    print("      • Time until timeout")
    print("      • Permission list")
    print()
    print("  12. Change Password")
    print("      • Secure password change")
    print("      • Current password verification")
    print()
    print("  13. Logout")
    print("      • Clean session termination")
    print("      • Return to login screen")

def demonstrate_user_creation():
    """Show how user creation works."""
    print("\n" + "="*70)
    print("         USER CREATION DEMONSTRATION")
    print("="*70)
    
    auth_manager = AuthManager()
    
    print("\nCreating a demo user to show the process...")
    print("-" * 50)
    
    # Create a demo user if it doesn't exist
    demo_username = "demo_user"
    existing_user = auth_manager.get_user_info(demo_username)
    
    if existing_user:
        print(f"✓ Demo user '{demo_username}' already exists")
        print(f"  Role: {existing_user['role']}")
        print(f"  Active: {existing_user.get('is_active', False)}")
    else:
        print(f"Creating new demo user '{demo_username}'...")
        
        success = auth_manager.create_user(
            username=demo_username,
            password="demo123456",  # 8+ characters required
            role=UserRole.USER,
            full_name="Demo User",
            email="demo@example.com",
            created_by="system"
        )
        
        if success:
            print(f"✓ Demo user '{demo_username}' created successfully!")
            print("  Username: demo_user")
            print("  Password: demo123456")
            print("  Role: User")
            print("  Permissions: Add/View transactions, Generate reports")
        else:
            print(f"✗ Failed to create demo user")
    
    print("\n📋 Updated user list:")
    users = auth_manager.get_all_users()
    for user in users:
        status = "✓" if user.get('is_active', False) else "✗"
        print(f"  {status} {user['username']} ({user['role']})")

def main():
    """Run the session handling demonstration."""
    print("ABEMIGISHAZ Session Handling System Demonstration")
    print("This demo shows the comprehensive session management features.")
    
    try:
        # Show session features
        demo_session_features()
        
        # Show user creation
        demonstrate_user_creation()
        
        print("\n" + "="*70)
        print("         DEMONSTRATION COMPLETED!")
        print("="*70)
        
        print(f"\n🚀 How to test the system:")
        print("1. Run 'python src/main.py' to start the application")
        print("2. Login with existing credentials:")
        print("   • admin (check with system administrator for password)")
        print("   • ADRIEL (check with system administrator for password)")
        print("   • ZAION (check with system administrator for password)")
        print("   • demo_user / demo123456 (if created above)")
        print()
        print("3. Explore different features based on your role:")
        print("   • Admin: Full access including user management")
        print("   • Manager: Most features except user management")
        print("   • User: Basic transaction operations")
        print("   • Viewer: Read-only access")
        print()
        print("4. Test session features:")
        print("   • View session info (option 11)")
        print("   • Change password (option 12)")
        print("   • Try accessing restricted features")
        print("   • Test logout and re-login (option 13)")
        
        print(f"\n💡 Key Improvements Made:")
        print("✅ Added comprehensive session management")
        print("✅ Integrated authentication with existing auth system")
        print("✅ Added permission-based menu filtering")
        print("✅ Implemented session timeout and auto-logout")
        print("✅ Added user management interface for admins")
        print("✅ Enhanced security with login attempt tracking")
        print("✅ Added session persistence across application restarts")
        print("✅ Integrated activity tracking for session extension")
        
    except Exception as e:
        print(f"\nError during demonstration: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
