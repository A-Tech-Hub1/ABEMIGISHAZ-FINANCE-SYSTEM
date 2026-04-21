#!/usr/bin/env python3

import sys
import os
import getpass
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager, UserRole, Permission

def display_menu():
    """Display the user management menu."""
    print("\n" + "=" * 60)
    print("         ABEMIGISHAZ USER MANAGEMENT UTILITY")
    print("=" * 60)
    print("1. Create New User")
    print("2. List All Users")
    print("3. Update User Role")
    print("4. Reset User Password")
    print("5. Activate/Deactivate User")
    print("6. View User Details")
    print("7. View Role Permissions")
    print("8. Change My Password")
    print("0. Exit")
    print("=" * 60)

def authenticate_admin(auth_manager):
    """Authenticate admin user before allowing user management."""
    print("Admin authentication required for user management.")
    print()
    
    username = input("Username: ").strip()
    password = getpass.getpass("Password: ")
    
    user_info = auth_manager.authenticate_user_with_info(username, password)
    
    if not user_info:
        print("❌ Authentication failed.")
        return None
    
    if not auth_manager.user_has_permission(username, Permission.MANAGE_USERS):
        print("❌ You don't have permission to manage users.")
        return None
    
    print(f"✅ Welcome, {user_info.get('full_name') or username}!")
    return user_info

def create_user(auth_manager, admin_user):
    """Create a new user."""
    print("\n--- CREATE NEW USER ---")
    
    # Get user details
    username = input("Username: ").strip()
    if not username:
        print("❌ Username cannot be empty.")
        return
    
    # Check if username exists
    if auth_manager.get_user_info(username):
        print(f"❌ Username '{username}' already exists.")
        return
    
    full_name = input("Full Name: ").strip()
    email = input("Email (optional): ").strip()
    
    # Select role
    print("\nAvailable Roles:")
    roles = list(UserRole)
    for i, role in enumerate(roles, 1):
        description = auth_manager.get_role_description(role)
        print(f"{i}. {role.value.upper()}: {description}")
    
    while True:
        try:
            choice = int(input(f"\nSelect role (1-{len(roles)}): "))
            if 1 <= choice <= len(roles):
                selected_role = roles[choice - 1]
                break
            else:
                print(f"Please enter a number between 1 and {len(roles)}")
        except ValueError:
            print("Please enter a valid number")
    
    # Get password
    while True:
        password = getpass.getpass("Password: ")
        if len(password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        confirm_password = getpass.getpass("Confirm Password: ")
        if password != confirm_password:
            print("❌ Passwords do not match.")
            continue
        
        break
    
    # Create user
    print(f"\nCreating user '{username}' with role '{selected_role.value}'...")
    
    success = auth_manager.create_user(
        username=username,
        password=password,
        role=selected_role,
        full_name=full_name,
        email=email,
        created_by=admin_user['username']
    )
    
    if success:
        print(f"✅ User '{username}' created successfully!")
        
        # Show permissions
        permissions = auth_manager.get_user_permissions(username)
        print(f"\nPermissions granted:")
        for perm in sorted(permissions, key=lambda p: p.value):
            print(f"  • {perm.value.replace('_', ' ').title()}")
    else:
        print("❌ Failed to create user.")

def list_users(auth_manager):
    """List all users."""
    print("\n--- ALL USERS ---")
    
    users = auth_manager.get_all_users()
    if not users:
        print("No users found.")
        return
    
    print(f"{'Username':<15} {'Role':<10} {'Full Name':<25} {'Status':<8} {'Last Login'}")
    print("-" * 80)
    
    for user in users:
        status = "Active" if user['is_active'] else "Inactive"
        last_login = user['last_login']
        if last_login:
            try:
                last_login = datetime.fromisoformat(last_login).strftime('%Y-%m-%d %H:%M')
            except:
                last_login = "Unknown"
        else:
            last_login = "Never"
        
        print(f"{user['username']:<15} {user['role']:<10} {user['full_name']:<25} {status:<8} {last_login}")

def update_user_role(auth_manager):
    """Update a user's role."""
    print("\n--- UPDATE USER ROLE ---")
    
    username = input("Username to update: ").strip()
    
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        print(f"❌ User '{username}' not found.")
        return
    
    print(f"Current role: {user_info['role'].upper()}")
    
    # Select new role
    print("Available Roles:")
    roles = list(UserRole)
    for i, role in enumerate(roles, 1):
        description = auth_manager.get_role_description(role)
        current = " (CURRENT)" if role.value == user_info['role'] else ""
        print(f"{i}. {role.value.upper()}: {description}{current}")
    
    while True:
        try:
            choice = int(input(f"\nSelect new role (1-{len(roles)}): "))
            if 1 <= choice <= len(roles):
                new_role = roles[choice - 1]
                break
            else:
                print(f"Please enter a number between 1 and {len(roles)}")
        except ValueError:
            print("Please enter a valid number")
    
    if new_role.value == user_info['role']:
        print("❌ User already has this role.")
        return
    
    # Confirm change
    confirm = input(f"Change {username}'s role to {new_role.value.upper()}? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        print("Role change cancelled.")
        return
    
    # Update role
    if auth_manager.update_user_role(username, new_role):
        print(f"✅ User '{username}' role updated to '{new_role.value.upper()}'")
        
        # Show new permissions
        permissions = auth_manager.get_user_permissions(username)
        print(f"\nNew permissions:")
        for perm in sorted(permissions, key=lambda p: p.value):
            print(f"  • {perm.value.replace('_', ' ').title()}")
    else:
        print("❌ Failed to update user role.")

def reset_user_password(auth_manager):
    """Reset a user's password."""
    print("\n--- RESET USER PASSWORD ---")
    
    username = input("Username: ").strip()
    
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        print(f"❌ User '{username}' not found.")
        return
    
    print(f"Resetting password for: {user_info['full_name'] or username}")
    
    # Get new password
    while True:
        password = getpass.getpass("New Password: ")
        if len(password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        confirm_password = getpass.getpass("Confirm Password: ")
        if password != confirm_password:
            print("❌ Passwords do not match.")
            continue
        
        break
    
    # Reset password
    if auth_manager.reset_user_password(username, password):
        print(f"✅ Password reset successfully for '{username}'")
        print("   User will need to login with the new password.")
    else:
        print("❌ Failed to reset password.")

def toggle_user_status(auth_manager):
    """Activate or deactivate a user."""
    print("\n--- ACTIVATE/DEACTIVATE USER ---")
    
    username = input("Username: ").strip()
    
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        print(f"❌ User '{username}' not found.")
        return
    
    if username == 'admin':
        print("❌ Cannot deactivate the admin user.")
        return
    
    current_status = "Active" if user_info['is_active'] else "Inactive"
    action = "deactivate" if user_info['is_active'] else "activate"
    
    print(f"User: {user_info['full_name'] or username}")
    print(f"Current status: {current_status}")
    
    confirm = input(f"\n{action.title()} this user? (y/N): ").strip().lower()
    if confirm not in ['y', 'yes']:
        print("Operation cancelled.")
        return
    
    # Toggle status
    if user_info['is_active']:
        success = auth_manager.deactivate_user(username)
        action_msg = "deactivated"
    else:
        success = auth_manager.activate_user(username)
        action_msg = "activated"
    
    if success:
        print(f"✅ User '{username}' {action_msg} successfully.")
    else:
        print(f"❌ Failed to {action} user.")

def view_user_details(auth_manager):
    """View detailed information about a user."""
    print("\n--- USER DETAILS ---")
    
    username = input("Username: ").strip()
    
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        print(f"❌ User '{username}' not found.")
        return
    
    print(f"\nUser Information:")
    print(f"  Username: {user_info['username']}")
    print(f"  Full Name: {user_info['full_name'] or 'Not set'}")
    print(f"  Email: {user_info['email'] or 'Not set'}")
    print(f"  Role: {user_info['role'].upper()}")
    print(f"  Status: {'Active' if user_info['is_active'] else 'Inactive'}")
    print(f"  Created: {user_info['created_at']}")
    print(f"  Created By: {user_info['created_by']}")
    print(f"  Last Login: {user_info['last_login'] or 'Never'}")
    
    # Show permissions
    role = auth_manager.get_user_role(username)
    if role:
        permissions = auth_manager.get_role_permissions(role)
        print(f"\nPermissions ({len(permissions)} total):")
        for perm in sorted(permissions, key=lambda p: p.value):
            print(f"  • {perm.value.replace('_', ' ').title()}")

def view_role_permissions(auth_manager):
    """View permissions for all roles."""
    print("\n--- ROLE PERMISSIONS ---")
    
    for role in UserRole:
        permissions = auth_manager.get_role_permissions(role)
        description = auth_manager.get_role_description(role)
        
        print(f"\n{role.value.upper()} Role:")
        print(f"  Description: {description}")
        print(f"  Permissions ({len(permissions)} total):")
        
        for perm in sorted(permissions, key=lambda p: p.value):
            print(f"    • {perm.value.replace('_', ' ').title()}")

def change_own_password(auth_manager, current_user):
    """Change the current user's password."""
    print("\n--- CHANGE MY PASSWORD ---")
    
    username = current_user['username']
    
    # Get current password
    current_password = getpass.getpass("Current Password: ")
    
    # Get new password
    while True:
        new_password = getpass.getpass("New Password: ")
        if len(new_password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        confirm_password = getpass.getpass("Confirm New Password: ")
        if new_password != confirm_password:
            print("❌ Passwords do not match.")
            continue
        
        break
    
    # Change password
    if auth_manager.change_password(username, current_password, new_password):
        print(f"✅ Password changed successfully!")
    else:
        print("❌ Failed to change password. Check your current password.")

def main():
    """Main function for the user management utility."""
    
    # Initialize auth manager
    auth_manager = AuthManager(cost_factor=12)
    
    # Check if admin is set up
    if not auth_manager.is_password_setup():
        print("❌ Admin password not set up. Please run 'python setup_password.py' first.")
        return
    
    # Authenticate admin
    admin_user = authenticate_admin(auth_manager)
    if not admin_user:
        return
    
    try:
        while True:
            display_menu()
            
            try:
                choice = input("\nSelect option: ").strip()
                
                if choice == '0':
                    print("Goodbye!")
                    break
                elif choice == '1':
                    create_user(auth_manager, admin_user)
                elif choice == '2':
                    list_users(auth_manager)
                elif choice == '3':
                    update_user_role(auth_manager)
                elif choice == '4':
                    reset_user_password(auth_manager)
                elif choice == '5':
                    toggle_user_status(auth_manager)
                elif choice == '6':
                    view_user_details(auth_manager)
                elif choice == '7':
                    view_role_permissions(auth_manager)
                elif choice == '8':
                    change_own_password(auth_manager, admin_user)
                else:
                    print("❌ Invalid option. Please try again.")
                
                if choice != '0':
                    input("\nPress Enter to continue...")
                    
            except KeyboardInterrupt:
                print("\n\nOperation cancelled.")
                break
                
    except Exception as e:
        print(f"\nUnexpected error: {e}")

def create_user_cli():
    """Create user via command line arguments."""
    if len(sys.argv) < 4:
        print("Usage: python manage_users.py create <username> <role> [full_name]")
        print("Roles: admin, manager, user, viewer")
        return
    
    username = sys.argv[2]
    role_str = sys.argv[3].lower()
    full_name = sys.argv[4] if len(sys.argv) > 4 else ""
    
    # Validate role
    try:
        role = UserRole(role_str)
    except ValueError:
        print(f"❌ Invalid role '{role_str}'. Valid roles: admin, manager, user, viewer")
        return
    
    # Initialize auth manager
    auth_manager = AuthManager(cost_factor=12)
    
    # Get password
    password = getpass.getpass(f"Password for {username}: ")
    if len(password) < 8:
        print("❌ Password must be at least 8 characters long.")
        return
    
    # Create user
    success = auth_manager.create_user(
        username=username,
        password=password,
        role=role,
        full_name=full_name,
        created_by='cli'
    )
    
    if success:
        print(f"✅ User '{username}' created successfully with role '{role.value}'!")
    else:
        print("❌ Failed to create user.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == 'create':
        create_user_cli()
    elif len(sys.argv) > 1 and sys.argv[1] == '--help':
        print("ABEMIGISHAZ User Management Utility")
        print("\nUsage:")
        print("  python manage_users.py                    Interactive mode")
        print("  python manage_users.py create <user> <role> [name]  Create user")
        print("  python manage_users.py --help             Show this help")
        print("\nRoles: admin, manager, user, viewer")
    else:
        main()
