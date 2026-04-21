#!/usr/bin/env python3

import sys
import os
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole, Permission

def demo_authentication_system():
    """Demonstrate the multi-user authentication system with bcrypt."""
    
    print("=" * 70)
    print("     ABEMIGISHAZ MULTI-USER AUTHENTICATION DEMO")
    print("=" * 70)
    print()
    
    # Initialize auth manager with cost factor 12
    auth = AuthManager(config_file="demo_auth.json", cost_factor=12)
    
    # Display security information
    strength_info = auth.get_password_strength_info()
    print(f"🔐 Security Configuration:")
    print(f"   Cost Factor: {strength_info['cost_factor']}")
    print(f"   Security Level: {strength_info['strength']}")
    print(f"   Hash Iterations: {strength_info['iterations']:,}")
    print(f"   {strength_info['description']}")
    print()
    
    # Demo user creation with different roles
    print("👥 Creating Demo Users with Different Roles:")
    print("-" * 50)
    
    demo_users = [
        {
            'username': 'admin',
            'password': 'AdminPass123!',
            'role': UserRole.ADMIN,
            'full_name': 'System Administrator',
            'email': 'admin@abemigishaz.local'
        },
        {
            'username': 'manager1',
            'password': 'ManagerPass456!',
            'role': UserRole.MANAGER,
            'full_name': 'Finance Manager',
            'email': 'manager@abemigishaz.local'
        },
        {
            'username': 'user1',
            'password': 'UserPass789!',
            'role': UserRole.USER,
            'full_name': 'John Doe',
            'email': 'john@abemigishaz.local'
        },
        {
            'username': 'viewer1',
            'password': 'ViewerPass000!',
            'role': UserRole.VIEWER,
            'full_name': 'Jane Smith',
            'email': 'jane@abemigishaz.local'
        }
    ]
    
    # Create users
    for user_data in demo_users:
        print(f"Creating {user_data['role'].value.upper()} user: {user_data['username']}")
        
        start_time = datetime.now()
        success = auth.create_user(
            username=user_data['username'],
            password=user_data['password'],
            role=user_data['role'],
            full_name=user_data['full_name'],
            email=user_data['email'],
            created_by='demo_system'
        )
        hash_time = (datetime.now() - start_time).total_seconds()
        
        if success:
            print(f"   ✅ Created successfully (Hash time: {hash_time:.3f}s)")
        else:
            print(f"   ⚠️  Already exists or creation failed")
    
    print()
    
    # Demonstrate role permissions
    print("🔑 Role Permissions Summary:")
    print("-" * 50)
    
    for role in UserRole:
        permissions = auth.get_role_permissions(role)
        description = auth.get_role_description(role)
        
        print(f"\\n{role.value.upper()} ({len(permissions)} permissions):")
        print(f"   {description}")
        
        # Group permissions by category
        transaction_perms = [p for p in permissions if 'transaction' in p.value.lower()]
        report_perms = [p for p in permissions if 'report' in p.value.lower()]
        user_perms = [p for p in permissions if 'user' in p.value.lower()]
        other_perms = [p for p in permissions if p not in transaction_perms + report_perms + user_perms]
        
        if transaction_perms:
            print(f"   📊 Transactions: {', '.join([p.value.replace('_', ' ').title() for p in transaction_perms])}")
        if report_perms:
            print(f"   📈 Reports: {', '.join([p.value.replace('_', ' ').title() for p in report_perms])}")
        if user_perms:
            print(f"   👤 Users: {', '.join([p.value.replace('_', ' ').title() for p in user_perms])}")
        if other_perms:
            print(f"   ⚙️  Other: {', '.join([p.value.replace('_', ' ').title() for p in other_perms])}")
    
    print()
    
    # Demonstrate authentication
    print("🔓 Authentication Tests:")
    print("-" * 50)
    
    test_credentials = [
        ('admin', 'AdminPass123!', True),
        ('manager1', 'ManagerPass456!', True),
        ('user1', 'UserPass789!', True),
        ('viewer1', 'ViewerPass000!', True),
        ('admin', 'WrongPassword', False),
        ('nonexistent', 'AnyPassword', False)
    ]
    
    for username, password, should_succeed in test_credentials:
        start_time = datetime.now()
        user_info = auth.authenticate_user_with_info(username, password)
        auth_time = (datetime.now() - start_time).total_seconds()
        
        if user_info and should_succeed:
            print(f"   ✅ {username}: Authentication successful ({auth_time:.3f}s) - Role: {user_info['role'].upper()}")
        elif not user_info and not should_succeed:
            print(f"   ✅ {username}: Authentication correctly failed ({auth_time:.3f}s)")
        else:
            print(f"   ❌ {username}: Unexpected result!")
    
    print()
    
    # Demonstrate permission checking
    print("🛡️  Permission Check Examples:")
    print("-" * 50)
    
    permission_tests = [
        ('admin', Permission.MANAGE_USERS, True),
        ('manager1', Permission.ADD_TRANSACTION, True),
        ('manager1', Permission.MANAGE_USERS, False),
        ('user1', Permission.ADD_TRANSACTION, True),
        ('user1', Permission.DELETE_TRANSACTION, False),
        ('viewer1', Permission.VIEW_TRANSACTIONS, True),
        ('viewer1', Permission.ADD_TRANSACTION, False)
    ]
    
    for username, permission, expected in permission_tests:
        has_permission = auth.user_has_permission(username, permission)
        perm_name = permission.value.replace('_', ' ').title()
        
        if has_permission == expected:
            result = "✅" if has_permission else "🚫"
            print(f"   {result} {username} - {perm_name}: {'Allowed' if has_permission else 'Denied'}")
        else:
            print(f"   ❌ {username} - {perm_name}: Unexpected result!")
    
    print()
    
    # List all created users
    print("👤 Created Users:")
    print("-" * 50)
    
    users = auth.get_all_users()
    for user in users:
        status = "Active" if user['is_active'] else "Inactive"
        last_login = user['last_login'] or "Never"
        
        print(f"   {user['username']:<12} | {user['role']:<8} | {user['full_name']:<20} | {status}")
    
    print()
    print("=" * 70)
    print("🎉 Demo completed! Multi-user system with bcrypt is working.")
    print()
    print("Next Steps:")
    print("1. Run 'python setup_password.py' to set up your real admin password")
    print("2. Run 'python manage_users.py' to create additional users")
    print("3. Start the web app with 'python web/app.py'")
    print("4. Login with different users to see role-based access control")
    print("=" * 70)

def show_role_comparison():
    """Show a detailed comparison of what each role can do."""
    
    auth = AuthManager()
    
    print("\n" + "=" * 80)
    print("                    ROLE COMPARISON CHART")
    print("=" * 80)
    
    # Get all permissions
    all_permissions = list(Permission)
    
    # Create header
    print(f"{'Feature':<30} {'ADMIN':<8} {'MANAGER':<9} {'USER':<6} {'VIEWER':<8}")
    print("-" * 80)
    
    for permission in all_permissions:
        feature_name = permission.value.replace('_', ' ').title()
        
        # Check each role
        admin_has = permission in auth.get_role_permissions(UserRole.ADMIN)
        manager_has = permission in auth.get_role_permissions(UserRole.MANAGER)
        user_has = permission in auth.get_role_permissions(UserRole.USER)
        viewer_has = permission in auth.get_role_permissions(UserRole.VIEWER)
        
        admin_symbol = "✅" if admin_has else "❌"
        manager_symbol = "✅" if manager_has else "❌"
        user_symbol = "✅" if user_has else "❌"
        viewer_symbol = "✅" if viewer_has else "❌"
        
        print(f"{feature_name:<30} {admin_symbol:<8} {manager_symbol:<9} {user_symbol:<6} {viewer_symbol:<8}")
    
    print("=" * 80)
    print()
    print("Legend: ✅ = Allowed, ❌ = Denied")
    print()
    print("Role Descriptions:")
    for role in UserRole:
        print(f"• {role.value.upper()}: {auth.get_role_description(role)}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == '--roles':
        show_role_comparison()
    elif len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("ABEMIGISHAZ Multi-User Demo")
        print("\\nUsage:")
        print("  python demo_multiuser.py          Run full demo")
        print("  python demo_multiuser.py --roles  Show role comparison chart")
        print("  python demo_multiuser.py --help   Show this help")
    else:
        demo_authentication_system()
