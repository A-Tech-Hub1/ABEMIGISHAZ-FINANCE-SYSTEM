#!/usr/bin/env python3

import sys
import os
import getpass
from datetime import datetime

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from auth import AuthManager

def setup_admin_password():
    """Set up the admin password for ABEMIGISHAZ system using bcrypt."""
    
    print("=" * 60)
    print("         ABEMIGISHAZ PASSWORD SETUP UTILITY")
    print("=" * 60)
    print()
    
    # Initialize authentication manager
    print("Initializing secure authentication system...")
    auth = AuthManager(cost_factor=12)  # Use cost factor 12 for good security
    
    # Display security information
    strength_info = auth.get_password_strength_info()
    print(f"Security Configuration:")
    print(f"  • Cost Factor: {strength_info['cost_factor']}")
    print(f"  • Security Level: {strength_info['strength']}")
    print(f"  • Hash Iterations: {strength_info['iterations']:,}")
    print(f"  • {strength_info['description']}")
    print()
    
    # Check if password is already set up
    if auth.is_password_setup():
        print("⚠️  Admin password is already configured.")
        print()
        choice = input("Do you want to change the existing password? (y/N): ").strip().lower()
        
        if choice != 'y' and choice != 'yes':
            print("Password setup cancelled.")
            return
        
        # Get current password for verification
        print("\nPlease enter your current password to proceed:")
        current_password = getpass.getpass("Current Password: ")
        
        if not auth.authenticate_user('admin', current_password):
            print("❌ Current password is incorrect. Setup cancelled.")
            return
        
        print("✅ Current password verified.")
    
    print("\nSetting up new admin password...")
    print("Password Requirements:")
    print("  • Minimum 8 characters (12+ recommended)")
    print("  • Mix of uppercase, lowercase, numbers, and symbols")
    print("  • Avoid common words or personal information")
    print()
    
    # Get new password
    while True:
        password = getpass.getpass("Enter new admin password: ")
        
        if len(password) < 8:
            print("❌ Password must be at least 8 characters long.")
            continue
        
        # Confirm password
        confirm_password = getpass.getpass("Confirm new admin password: ")
        
        if password != confirm_password:
            print("❌ Passwords do not match. Please try again.")
            continue
        
        break
    
    # Hash and save the password
    print("\nHashing password with bcrypt...")
    print("This may take a moment due to the secure hashing process...")
    
    start_time = datetime.now()
    
    try:
        success = auth.setup_admin_password(password)
        
        if success:
            hash_time = (datetime.now() - start_time).total_seconds()
            print(f"✅ Admin password set up successfully!")
            print(f"   Hash time: {hash_time:.3f} seconds")
            print(f"   Configuration saved to: {auth.config_file}")
            print()
            print("🔐 Your ABEMIGISHAZ system is now secured with bcrypt!")
            print("   You can now start the web application and login safely.")
        else:
            print("❌ Failed to set up password. Please check permissions and try again.")
            
    except Exception as e:
        print(f"❌ Error setting up password: {e}")

def change_cost_factor():
    """Change the bcrypt cost factor for future password operations."""
    print("\n" + "=" * 50)
    print("         CHANGE SECURITY COST FACTOR")
    print("=" * 50)
    print()
    
    print("Current cost factor recommendations:")
    for factor in range(10, 16):
        auth_temp = AuthManager(cost_factor=factor)
        info = auth_temp.get_password_strength_info()
        print(f"  {factor}: {info['strength']} - {info['iterations']:,} iterations")
    
    print()
    
    while True:
        try:
            new_cost = int(input("Enter new cost factor (10-15): "))
            if 10 <= new_cost <= 15:
                break
            else:
                print("Cost factor must be between 10 and 15.")
        except ValueError:
            print("Please enter a valid number.")
    
    # Test the new cost factor
    auth = AuthManager(cost_factor=new_cost)
    info = auth.get_password_strength_info()
    
    print(f"\nNew security configuration:")
    print(f"  • Cost Factor: {info['cost_factor']}")
    print(f"  • Security Level: {info['strength']}")
    print(f"  • Hash Iterations: {info['iterations']:,}")
    
    print(f"\nNote: This will only affect newly created passwords.")
    print(f"Existing passwords will maintain their original security level.")

def main():
    """Main function to run the password setup utility."""
    
    if len(sys.argv) > 1:
        if sys.argv[1] == '--cost-factor':
            change_cost_factor()
            return
        elif sys.argv[1] == '--help':
            print("ABEMIGISHAZ Password Setup Utility")
            print("Usage:")
            print("  python setup_password.py              Set up admin password")
            print("  python setup_password.py --cost-factor Change cost factor")
            print("  python setup_password.py --help       Show this help")
            return
    
    try:
        setup_admin_password()
    except KeyboardInterrupt:
        print("\n\nPassword setup cancelled by user.")
    except Exception as e:
        print(f"\nUnexpected error: {e}")
        print("Please report this issue if it persists.")

if __name__ == "__main__":
    main()
