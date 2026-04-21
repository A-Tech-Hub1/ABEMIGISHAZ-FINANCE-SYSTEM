#!/usr/bin/env python3

import sys
import os
import getpass
from datetime import datetime
from transaction_manager import TransactionManager
from receipt_printer import ReceiptPrinter
from report_generator import ReportGenerator
from session_manager import SessionManager
from auth import AuthManager, UserRole, Permission
from budget_manager import BudgetManager

class ABEMIGISHAZApp:
    def __init__(self):
        self.transaction_manager = TransactionManager()
        self.receipt_printer = ReceiptPrinter()
        self.report_generator = ReportGenerator()
        self.budget_manager = BudgetManager()
        # SECURITY FIX: Disable session persistence to prevent auto-login vulnerability
        self.session_manager = SessionManager(session_timeout_minutes=30, auto_save_session=False)
        self.auth_manager = AuthManager()
    
    def display_main_menu(self):
        """Display the main menu with permission-based filtering"""
        user = self.session_manager.get_current_user()
        if not user:
            return
        
        print("\n" + "="*50)
        print("    ABEMIGISHAZ FINANCIAL MANAGEMENT SYSTEM")
        print("="*50)
        print(f"Logged in as: {user['full_name'] or user['username']} ({user['role'].title()})")
        print("-"*50)
        
        menu_options = []
        
        # Basic transaction options (most users have these)
        if self.session_manager.has_permission(Permission.ADD_TRANSACTION):
            menu_options.extend([
                "1. Add Income",
                "2. Add Expense"
            ])
        
        if self.session_manager.has_permission(Permission.VIEW_TRANSACTIONS):
            menu_options.extend([
                "3. View Transactions",
                "4. View Balance Summary"
            ])
        
        if self.session_manager.has_permission(Permission.GENERATE_REPORTS):
            menu_options.append("5. Generate Reports")
        
        if self.session_manager.has_permission(Permission.PRINT_RECEIPTS):
            menu_options.append("6. Print Receipt")
        
        if self.session_manager.has_permission(Permission.SEARCH_TRANSACTIONS):
            menu_options.append("7. Search Transactions")
        
        if self.session_manager.has_permission(Permission.DELETE_TRANSACTION):
            menu_options.append("8. Delete Transaction")
        
        if self.session_manager.has_permission(Permission.VIEW_CATEGORIES):
            menu_options.append("9. View Categories")
        
        # Budget management (for users with report generation permission)
        if self.session_manager.has_permission(Permission.GENERATE_REPORTS):
            menu_options.append("10. Budget Management")
        
        # Admin and manager features
        if self.session_manager.has_permission(Permission.MANAGE_USERS):
            menu_options.append("11. User Management")
        
        # Session management options
        menu_options.extend([
            "12. Session Info",
            "13. Change Password",
            "14. Logout",
            "0. Exit"
        ])
        
        # Show budget alerts if there are any for current month
        current_month = datetime.now().month
        current_year = datetime.now().year
        alerts = self.budget_manager.get_budget_alerts(current_year, current_month)
        if alerts:
            print(f"\n🚨 {len(alerts)} Budget Alert(s) for {current_year}-{current_month:02d}:")
            for alert in alerts[:3]:  # Show max 3 alerts
                print(f"  {alert['message']}")
            if len(alerts) > 3:
                print(f"  ... and {len(alerts) - 3} more. Check Budget Management for details.")
        
        for option in menu_options:
            print(option)
        
        print("="*50)
    
    def get_user_input(self, prompt: str, input_type: type = str):
        """Get validated user input"""
        while True:
            try:
                user_input = input(f"{prompt}: ").strip()
                if input_type == int:
                    return int(user_input)
                elif input_type == float:
                    return float(user_input)
                else:
                    return user_input
            except ValueError:
                print(f"Invalid input. Please enter a valid {input_type.__name__}.")
    
    def select_category(self, transaction_type: str):
        """Let user select a category"""
        categories = self.transaction_manager.get_categories(transaction_type)
        
        if not categories:
            print(f"No {transaction_type} categories found!")
            return None
        
        print(f"\\nSelect {transaction_type.title()} Category:")
        print("-" * 30)
        
        for i, cat in enumerate(categories, 1):
            print(f"{i}. {cat['name']}")
        
        while True:
            try:
                choice = int(input("Enter category number: "))
                if 1 <= choice <= len(categories):
                    return categories[choice - 1]['id']
                else:
                    print(f"Please enter a number between 1 and {len(categories)}")
            except ValueError:
                print("Please enter a valid number")
    
    def add_income(self):
        """Add income transaction"""
        print("\\n--- ADD INCOME ---")
        
        amount = self.get_user_input("Enter income amount", float)
        if amount <= 0:
            print("Amount must be positive!")
            return
        
        category_id = self.select_category('income')
        if category_id is None:
            return
        
        description = self.get_user_input("Enter description (optional)")
        date_str = self.get_user_input("Enter date (YYYY-MM-DD) or press Enter for today")
        
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        try:
            transaction = self.transaction_manager.add_income(amount, category_id, description, date_str)
            print(f"\\n✓ Income added successfully!")
            print(f"Receipt Number: {transaction['receipt_number']}")
            
            # Ask if user wants to print receipt
            print_receipt = input("\\nPrint receipt? (y/n): ").lower().startswith('y')
            if print_receipt:
                self.receipt_printer.print_receipt(transaction['id'])
                
        except Exception as e:
            print(f"Error adding income: {e}")
    
    def add_expense(self):
        """Add expense transaction"""
        print("\\n--- ADD EXPENSE ---")
        
        amount = self.get_user_input("Enter expense amount", float)
        if amount <= 0:
            print("Amount must be positive!")
            return
        
        category_id = self.select_category('expense')
        if category_id is None:
            return
        
        description = self.get_user_input("Enter description (optional)")
        date_str = self.get_user_input("Enter date (YYYY-MM-DD) or press Enter for today")
        
        if not date_str:
            date_str = datetime.now().strftime('%Y-%m-%d')
        
        try:
            transaction = self.transaction_manager.add_expense(amount, category_id, description, date_str)
            print(f"\\n✓ Expense added successfully!")
            print(f"Receipt Number: {transaction['receipt_number']}")
            
            # Ask if user wants to print receipt
            print_receipt = input("\\nPrint receipt? (y/n): ").lower().startswith('y')
            if print_receipt:
                self.receipt_printer.print_receipt(transaction['id'])
                
        except Exception as e:
            print(f"Error adding expense: {e}")
    
    def view_transactions(self):
        """View transactions with filters"""
        print("\\n--- VIEW TRANSACTIONS ---")
        print("1. View All Transactions")
        print("2. View Income Only")
        print("3. View Expenses Only")
        print("4. View by Date Range")
        
        choice = self.get_user_input("Select option", int)
        
        start_date = None
        end_date = None
        
        if choice == 4:
            start_date = self.get_user_input("Start date (YYYY-MM-DD) or press Enter for no limit")
            end_date = self.get_user_input("End date (YYYY-MM-DD) or press Enter for no limit")
            
            if not start_date:
                start_date = None
            if not end_date:
                end_date = None
        
        # Get transactions based on choice
        if choice == 1 or choice == 4:
            transactions = self.transaction_manager.get_all_transactions(start_date, end_date)
        elif choice == 2:
            transactions = self.transaction_manager.get_income_transactions(start_date, end_date)
        elif choice == 3:
            transactions = self.transaction_manager.get_expense_transactions(start_date, end_date)
        else:
            print("Invalid choice!")
            return
        
        if not transactions:
            print("No transactions found!")
            return
        
        # Display transactions
        print(f"\\n{'ID':<5} {'Date':<12} {'Type':<8} {'Amount':<12} {'Category':<15} {'Description'}")
        print("-" * 75)
        
        for t in transactions:
            amount_str = f"${t['amount']:,.2f}"
            category = (t.get('category_name') or 'N/A')[:14]
            description = (t.get('description') or '')[:20]
            
            print(f"{t['id']:<5} {t['date']:<12} {t['type'].title():<8} {amount_str:<12} {category:<15} {description}")
    
    def view_balance_summary(self):
        """View balance summary"""
        print("\\n--- BALANCE SUMMARY ---")
        
        start_date = self.get_user_input("Start date (YYYY-MM-DD) or press Enter for all time")
        end_date = self.get_user_input("End date (YYYY-MM-DD) or press Enter for all time")
        
        if not start_date:
            start_date = None
        if not end_date:
            end_date = None
        
        summary = self.transaction_manager.get_balance_summary(start_date, end_date)
        
        print("\\n" + "="*40)
        print("FINANCIAL SUMMARY")
        print("="*40)
        
        if start_date or end_date:
            print(f"Period: {start_date or 'Beginning'} to {end_date or 'Present'}")
        else:
            print("Period: All Time")
        
        print("-"*40)
        print(f"Total Income:    ${summary['total_income']:>12,.2f}")
        print(f"Total Expenses:  ${summary['total_expense']:>12,.2f}")
        print("-"*40)
        
        if summary['balance'] >= 0:
            print(f"Net Balance:     ${summary['balance']:>12,.2f}")
        else:
            print(f"Net Loss:        ${abs(summary['balance']):>12,.2f}")
        
        print("="*40)
    
    def generate_reports_menu(self):
        """Generate reports menu"""
        print("\\n--- GENERATE REPORTS ---")
        print("1. Summary Report")
        print("2. Monthly Report")
        print("3. Yearly Report")
        print("4. Category Report")
        
        choice = self.get_user_input("Select report type", int)
        
        if choice == 1:
            start_date = self.get_user_input("Start date (YYYY-MM-DD) or press Enter for all time")
            end_date = self.get_user_input("End date (YYYY-MM-DD) or press Enter for all time")
            
            if not start_date:
                start_date = None
            if not end_date:
                end_date = None
            
            report_content = self.report_generator.generate_summary_report(start_date, end_date)
            print("\\n" + report_content)
            
            save = input("\\nSave report to file? (y/n): ").lower().startswith('y')
            if save:
                filepath = self.report_generator.generate_and_save_summary_report(start_date, end_date)
                print(f"Report saved to: {filepath}")
        
        elif choice == 2:
            year = self.get_user_input("Enter year (YYYY)", int)
            month = self.get_user_input("Enter month (1-12)", int)
            
            if not (1 <= month <= 12):
                print("Invalid month! Please enter 1-12")
                return
            
            report_content = self.report_generator.generate_monthly_report(year, month)
            print("\\n" + report_content)
            
            save = input("\\nSave report to file? (y/n): ").lower().startswith('y')
            if save:
                filepath = self.report_generator.generate_and_save_monthly_report(year, month)
                print(f"Report saved to: {filepath}")
        
        elif choice == 3:
            year = self.get_user_input("Enter year (YYYY)", int)
            
            report_content = self.report_generator.generate_yearly_report(year)
            print("\\n" + report_content)
            
            save = input("\\nSave report to file? (y/n): ").lower().startswith('y')
            if save:
                filepath = self.report_generator.generate_and_save_yearly_report(year)
                print(f"Report saved to: {filepath}")
        
        elif choice == 4:
            start_date = self.get_user_input("Start date (YYYY-MM-DD) or press Enter for all time")
            end_date = self.get_user_input("End date (YYYY-MM-DD) or press Enter for all time")
            
            if not start_date:
                start_date = None
            if not end_date:
                end_date = None
            
            categories = self.report_generator.get_category_breakdown(start_date, end_date)
            
            print("\\nCATEGORY BREAKDOWN")
            print("-" * 50)
            print(f"{'Category':<20} {'Type':<8} {'Amount':<12} {'Count'}")
            print("-" * 50)
            
            for cat in categories:
                cat_name = cat['category'][:19]
                cat_type = cat['type'].title()
                amount = f"${cat['total_amount']:,.2f}"
                count = cat['transaction_count']
                print(f"{cat_name:<20} {cat_type:<8} {amount:<12} {count}")
        
        else:
            print("Invalid choice!")
    
    def print_receipt_menu(self):
        """Print receipt menu"""
        print("\\n--- PRINT RECEIPT ---")
        print("1. Print by Transaction ID")
        print("2. Print by Receipt Number")
        
        choice = self.get_user_input("Select option", int)
        
        try:
            if choice == 1:
                transaction_id = self.get_user_input("Enter transaction ID", int)
                self.receipt_printer.print_receipt(transaction_id)
            elif choice == 2:
                receipt_number = self.get_user_input("Enter receipt number")
                self.receipt_printer.print_receipt_by_receipt_number(receipt_number)
            else:
                print("Invalid choice!")
        except Exception as e:
            print(f"Error printing receipt: {e}")
    
    def search_transactions(self):
        """Search transactions"""
        print("\\n--- SEARCH TRANSACTIONS ---")
        
        search_term = self.get_user_input("Enter search term")
        if not search_term:
            print("Search term cannot be empty!")
            return
        
        start_date = self.get_user_input("Start date (YYYY-MM-DD) or press Enter for no limit")
        end_date = self.get_user_input("End date (YYYY-MM-DD) or press Enter for no limit")
        
        if not start_date:
            start_date = None
        if not end_date:
            end_date = None
        
        results = self.transaction_manager.search_transactions(search_term, start_date, end_date)
        
        if not results:
            print("No transactions found matching your search!")
            return
        
        print(f"\\nFound {len(results)} transaction(s):")
        print(f"{'ID':<5} {'Date':<12} {'Type':<8} {'Amount':<12} {'Category':<15} {'Description'}")
        print("-" * 75)
        
        for t in results:
            amount_str = f"${t['amount']:,.2f}"
            category = (t.get('category_name') or 'N/A')[:14]
            description = (t.get('description') or '')[:20]
            
            print(f"{t['id']:<5} {t['date']:<12} {t['type'].title():<8} {amount_str:<12} {category:<15} {description}")
    
    def delete_transaction(self):
        """Delete a transaction"""
        print("\\n--- DELETE TRANSACTION ---")
        
        transaction_id = self.get_user_input("Enter transaction ID to delete", int)
        
        # Show transaction details first
        transaction = self.transaction_manager.get_transaction_by_id(transaction_id)
        if not transaction:
            print("Transaction not found!")
            return
        
        print("\\nTransaction to delete:")
        print(f"ID: {transaction['id']}")
        print(f"Date: {transaction['date']}")
        print(f"Type: {transaction['type'].title()}")
        print(f"Amount: ${transaction['amount']:,.2f}")
        print(f"Category: {transaction.get('category_name', 'N/A')}")
        print(f"Description: {transaction.get('description', 'No description')}")
        
        confirm = input("\\nAre you sure you want to delete this transaction? (y/n): ").lower().startswith('y')
        
        if confirm:
            if self.transaction_manager.delete_transaction(transaction_id):
                print("✓ Transaction deleted successfully!")
            else:
                print("Error deleting transaction!")
        else:
            print("Deletion cancelled.")
    
    def view_categories(self):
        """View all categories"""
        print("\\n--- CATEGORIES ---")
        
        categories = self.transaction_manager.get_categories()
        
        income_cats = [cat for cat in categories if cat['type'] == 'income']
        expense_cats = [cat for cat in categories if cat['type'] == 'expense']
        
        print("\\nINCOME CATEGORIES:")
        print("-" * 20)
        for cat in income_cats:
            print(f"{cat['id']:>3}. {cat['name']}")
        
        print("\\nEXPENSE CATEGORIES:")
        print("-" * 20)
        for cat in expense_cats:
            print(f"{cat['id']:>3}. {cat['name']}")
    
    def user_management_menu(self):
        """User management menu (admin only)"""
        if not self.session_manager.has_permission(Permission.MANAGE_USERS):
            print("Access denied. You don't have permission to manage users.")
            return
        
        print("\\n--- USER MANAGEMENT ---")
        print("1. List All Users")
        print("2. Create New User")
        print("3. Deactivate User")
        print("4. Activate User")
        print("5. Reset User Password")
        print("6. Update User Role")
        print("0. Back to Main Menu")
        
        choice = self.get_user_input("Select option", int)
        
        if choice == 1:
            self.list_all_users()
        elif choice == 2:
            self.create_new_user()
        elif choice == 3:
            self.deactivate_user()
        elif choice == 4:
            self.activate_user()
        elif choice == 5:
            self.reset_user_password()
        elif choice == 6:
            self.update_user_role()
        elif choice == 0:
            return
        else:
            print("Invalid choice!")
    
    def list_all_users(self):
        """List all users in the system"""
        users = self.auth_manager.get_all_users()
        if not users:
            print("No users found.")
            return
        
        print("\\n--- ALL USERS ---")
        print(f"{'Username':<15} {'Full Name':<25} {'Role':<10} {'Active':<8} {'Last Login'}")
        print("-" * 80)
        
        for user in users:
            status = "✓" if user.get('is_active', False) else "✗"
            last_login = user.get('last_login', 'Never')[:19] if user.get('last_login') else 'Never'
            full_name = (user.get('full_name') or 'N/A')[:24]
            
            print(f"{user['username']:<15} {full_name:<25} {user['role']:<10} {status:<8} {last_login}")
    
    def create_new_user(self):
        """Create a new user"""
        print("\\n--- CREATE NEW USER ---")
        
        username = self.get_user_input("Enter username").strip()
        if not username:
            print("Username cannot be empty!")
            return
        
        # Check if username already exists
        if self.auth_manager.get_user_info(username):
            print(f"Username '{username}' already exists!")
            return
        
        full_name = self.get_user_input("Enter full name").strip()
        email = self.get_user_input("Enter email (optional)").strip()
        
        print("\\nAvailable roles:")
        print("1. Admin - Full system access")
        print("2. Manager - Most features except user management")
        print("3. User - Basic operations")
        print("4. Viewer - Read-only access")
        
        role_choice = self.get_user_input("Select role", int)
        role_map = {
            1: UserRole.ADMIN,
            2: UserRole.MANAGER,
            3: UserRole.USER,
            4: UserRole.VIEWER
        }
        
        if role_choice not in role_map:
            print("Invalid role selection!")
            return
        
        role = role_map[role_choice]
        password = getpass.getpass("Enter password for new user: ")
        
        if len(password) < 8:
            print("Password must be at least 8 characters long!")
            return
        
        current_user = self.session_manager.get_current_username()
        if self.auth_manager.create_user(username, password, role, full_name, email, current_user):
            print(f"\\n✓ User '{username}' created successfully!")
        else:
            print("Error creating user!")
    
    def deactivate_user(self):
        """Deactivate a user account"""
        username = self.get_user_input("Enter username to deactivate").strip()
        if not username:
            return
        
        current_user = self.session_manager.get_current_username()
        if username == current_user:
            print("You cannot deactivate your own account!")
            return
        
        user_info = self.auth_manager.get_user_info(username)
        if not user_info:
            print(f"User '{username}' not found!")
            return
        
        if not user_info.get('is_active', False):
            print(f"User '{username}' is already deactivated.")
            return
        
        confirm = input(f"Are you sure you want to deactivate user '{username}'? (y/n): ")
        if confirm.lower().startswith('y'):
            if self.auth_manager.deactivate_user(username):
                print(f"✓ User '{username}' deactivated successfully.")
            else:
                print("Error deactivating user!")
    
    def activate_user(self):
        """Activate a user account"""
        username = self.get_user_input("Enter username to activate").strip()
        if not username:
            return
        
        user_info = self.auth_manager.get_user_info(username)
        if not user_info:
            print(f"User '{username}' not found!")
            return
        
        if user_info.get('is_active', False):
            print(f"User '{username}' is already active.")
            return
        
        if self.auth_manager.activate_user(username):
            print(f"✓ User '{username}' activated successfully.")
        else:
            print("Error activating user!")
    
    def reset_user_password(self):
        """Reset a user's password"""
        username = self.get_user_input("Enter username to reset password").strip()
        if not username:
            return
        
        user_info = self.auth_manager.get_user_info(username)
        if not user_info:
            print(f"User '{username}' not found!")
            return
        
        new_password = getpass.getpass(f"Enter new password for '{username}': ")
        if len(new_password) < 8:
            print("Password must be at least 8 characters long!")
            return
        
        confirm_password = getpass.getpass("Confirm new password: ")
        if new_password != confirm_password:
            print("Passwords do not match!")
            return
        
        if self.auth_manager.reset_user_password(username, new_password):
            print(f"✓ Password reset successfully for user '{username}'.")
        else:
            print("Error resetting password!")
    
    def update_user_role(self):
        """Update a user's role"""
        username = self.get_user_input("Enter username to update role").strip()
        if not username:
            return
        
        user_info = self.auth_manager.get_user_info(username)
        if not user_info:
            print(f"User '{username}' not found!")
            return
        
        current_user = self.session_manager.get_current_username()
        if username == current_user:
            print("You cannot change your own role!")
            return
        
        print(f"\\nCurrent role for '{username}': {user_info['role'].title()}")
        print("\\nAvailable roles:")
        print("1. Admin - Full system access")
        print("2. Manager - Most features except user management")
        print("3. User - Basic operations")
        print("4. Viewer - Read-only access")
        
        role_choice = self.get_user_input("Select new role", int)
        role_map = {
            1: UserRole.ADMIN,
            2: UserRole.MANAGER,
            3: UserRole.USER,
            4: UserRole.VIEWER
        }
        
        if role_choice not in role_map:
            print("Invalid role selection!")
            return
        
        new_role = role_map[role_choice]
        if self.auth_manager.update_user_role(username, new_role):
            print(f"✓ Role updated successfully for user '{username}'.")
        else:
            print("Error updating user role!")
    
    def show_session_info(self):
        """Show current session information"""
        info = self.session_manager.get_session_info()
        if not info:
            print("No active session.")
            return
        
        print("\\n--- SESSION INFO ---")
        print(f"Username: {info['username']}")
        print(f"Full Name: {info['full_name'] or 'N/A'}")
        print(f"Role: {info['role'].title()}")
        print(f"Session Started: {info['session_start'][:19]}")
        print(f"Last Activity: {info['last_activity'][:19]}")
        print(f"Session Duration: {info['session_duration']}")
        print(f"Time Until Timeout: {info['time_until_timeout']}")
        
        # Show permissions
        print("\\nPermissions:")
        permissions = [
            ("Add Transactions", Permission.ADD_TRANSACTION),
            ("View Transactions", Permission.VIEW_TRANSACTIONS),
            ("Edit Transactions", Permission.EDIT_TRANSACTION),
            ("Delete Transactions", Permission.DELETE_TRANSACTION),
            ("Generate Reports", Permission.GENERATE_REPORTS),
            ("Manage Users", Permission.MANAGE_USERS),
            ("Print Receipts", Permission.PRINT_RECEIPTS)
        ]
        
        for perm_name, perm in permissions:
            status = "✓" if self.session_manager.has_permission(perm) else "✗"
            print(f"  {perm_name}: {status}")
    
    def budget_management_menu(self):
        """Budget management menu"""
        if not self.session_manager.has_permission(Permission.GENERATE_REPORTS):
            print("Access denied. You don't have permission to manage budgets.")
            return
        
        print("\\n--- 📊 BUDGET MANAGEMENT ---")
        print("1. View Current Month Budget Status")
        print("2. Set/Update Monthly Budget")
        print("3. Budget vs Actual Report")
        print("4. Copy Budget to Next Month")
        print("5. Budget Alerts")
        print("6. Generate Budget Report")
        print("0. Back to Main Menu")
        
        choice = self.get_user_input("Select option", int)
        
        if choice == 1:
            self.view_budget_status()
        elif choice == 2:
            self.set_monthly_budget()
        elif choice == 3:
            self.budget_vs_actual_report()
        elif choice == 4:
            self.copy_budget_to_next_month()
        elif choice == 5:
            self.view_budget_alerts()
        elif choice == 6:
            self.generate_budget_report()
        elif choice == 0:
            return
        else:
            print("Invalid choice!")
    
    def view_budget_status(self):
        """View current month budget status"""
        current_month = datetime.now().month
        current_year = datetime.now().year
        
        print(f"\\n--- BUDGET STATUS FOR {current_year}-{current_month:02d} ---")
        
        summary = self.budget_manager.get_budget_summary(current_year, current_month)
        
        if not summary or summary['total_budgeted'] == 0:
            print("No budgets set for this month. Set budgets to start tracking!")
            return
        
        print(f"\\nOVERALL STATUS:")
        print(f"Total Budgeted:     UGX {summary['total_budgeted']:,.2f}")
        print(f"Total Spent:        UGX {summary['total_spent']:,.2f}")
        print(f"Remaining Budget:   UGX {summary['total_remaining']:,.2f}")
        print(f"Overall Usage:      {summary['overall_percentage']:.1f}%")
        
        print(f"\\nCATEGORY SUMMARY:")
        print(f"🟢 On Track:        {summary['categories_on_track']} categories")
        print(f"🟠 At Warning:      {summary['categories_at_warning']} categories")
        print(f"🔴 Over Budget:     {summary['categories_over_budget']} categories")
        
        if summary['alerts']:
            print(f"\\n🚨 CURRENT ALERTS:")
            for alert in summary['alerts']:
                print(f"  {alert['message']}")
    
    def set_monthly_budget(self):
        """Set or update monthly budget for categories"""
        print("\\n--- SET MONTHLY BUDGET ---")
        
        year = self.get_user_input("Enter year (YYYY) or press Enter for current year")
        if not year:
            year = datetime.now().year
        else:
            year = int(year)
        
        month = self.get_user_input("Enter month (1-12) or press Enter for current month")
        if not month:
            month = datetime.now().month
        else:
            month = int(month)
            if not (1 <= month <= 12):
                print("Invalid month! Please enter 1-12")
                return
        
        # Get expense categories
        categories = self.transaction_manager.get_categories('expense')
        if not categories:
            print("No expense categories found!")
            return
        
        print(f"\\nSetting budgets for {year}-{month:02d}")
        print("\\nExpense Categories:")
        for i, cat in enumerate(categories, 1):
            print(f"{i}. {cat['name']}")
        
        while True:
            choice = self.get_user_input("\\nSelect category to budget (0 to finish)")
            choice = int(choice)
            
            if choice == 0:
                break
            
            if 1 <= choice <= len(categories):
                category = categories[choice - 1]
                current_budget = self.budget_manager.get_monthly_budget(year, month, category['id'])
                
                if current_budget:
                    print(f"Current budget for {category['name']}: UGX {current_budget[0]['budget_amount']:,.2f}")
                
                budget_amount = self.get_user_input(f"Enter budget amount for {category['name']} (UGX)", float)
                
                if budget_amount <= 0:
                    print("Budget amount must be positive!")
                    continue
                
                username = self.session_manager.get_current_username()
                if self.budget_manager.set_monthly_budget(year, month, category['id'], budget_amount, username):
                    print(f"✓ Budget set for {category['name']}: UGX {budget_amount:,.2f}")
                else:
                    print(f"❌ Error setting budget for {category['name']}")
            else:
                print(f"Please enter a number between 1 and {len(categories)}")
    
    def budget_vs_actual_report(self):
        """Show budget vs actual spending report"""
        print("\\n--- BUDGET VS ACTUAL REPORT ---")
        
        year = self.get_user_input("Enter year (YYYY) or press Enter for current year")
        if not year:
            year = datetime.now().year
        else:
            year = int(year)
        
        month = self.get_user_input("Enter month (1-12) or press Enter for current month")
        if not month:
            month = datetime.now().month
        else:
            month = int(month)
            if not (1 <= month <= 12):
                print("Invalid month! Please enter 1-12")
                return
        
        budget_vs_actual = self.budget_manager.get_budget_vs_actual(year, month)
        
        if not budget_vs_actual:
            print("No budget data found for this period.")
            return
        
        print(f"\\nBUDGET VS ACTUAL - {year}-{month:02d}")
        print("=" * 70)
        print(f"{'Category':<20} {'Budget':<12} {'Actual':<12} {'Remaining':<12} {'Status'}")
        print("-" * 70)
        
        for item in budget_vs_actual:
            if item['budget_amount'] > 0:  # Only show categories with budgets
                category_name = item['category_name'][:19]
                budget_str = f"UGX {item['budget_amount']:,.0f}"
                actual_str = f"UGX {item['actual_amount']:,.0f}"
                remaining_str = f"UGX {item['remaining_budget']:,.0f}"
                status_str = f"{item['status_icon']} {item['percentage_used']:.0f}%"
                
                print(f"{category_name:<20} {budget_str:<12} {actual_str:<12} {remaining_str:<12} {status_str}")
    
    def copy_budget_to_next_month(self):
        """Copy current month's budget to next month"""
        print("\\n--- COPY BUDGET TO NEXT MONTH ---")
        
        from_year = self.get_user_input("From year (YYYY) or press Enter for current year")
        if not from_year:
            from_year = datetime.now().year
        else:
            from_year = int(from_year)
        
        from_month = self.get_user_input("From month (1-12) or press Enter for current month")
        if not from_month:
            from_month = datetime.now().month
        else:
            from_month = int(from_month)
            if not (1 <= from_month <= 12):
                print("Invalid month! Please enter 1-12")
                return
        
        # Calculate next month
        if from_month == 12:
            to_month = 1
            to_year = from_year + 1
        else:
            to_month = from_month + 1
            to_year = from_year
        
        confirm = input(f"Copy budgets from {from_year}-{from_month:02d} to {to_year}-{to_month:02d}? (y/n): ")
        if not confirm.lower().startswith('y'):
            print("Copy cancelled.")
            return
        
        username = self.session_manager.get_current_username()
        if self.budget_manager.copy_budget_to_next_month(from_year, from_month, to_year, to_month, username):
            print(f"✓ Budgets copied successfully from {from_year}-{from_month:02d} to {to_year}-{to_month:02d}!")
        else:
            print("❌ No budgets found to copy or copy failed.")
    
    def view_budget_alerts(self):
        """View budget alerts for current or specified month"""
        print("\\n--- 🚨 BUDGET ALERTS ---")
        
        year = self.get_user_input("Enter year (YYYY) or press Enter for current year")
        if not year:
            year = datetime.now().year
        else:
            year = int(year)
        
        month = self.get_user_input("Enter month (1-12) or press Enter for current month")
        if not month:
            month = datetime.now().month
        else:
            month = int(month)
            if not (1 <= month <= 12):
                print("Invalid month! Please enter 1-12")
                return
        
        alerts = self.budget_manager.get_budget_alerts(year, month)
        
        if not alerts:
            print(f"✅ No budget alerts for {year}-{month:02d}. All categories are within budget!")
            return
        
        print(f"\\nBudget Alerts for {year}-{month:02d}:")
        print("=" * 50)
        
        # Group by priority
        high_priority = [a for a in alerts if a['priority'] == 'high']
        medium_priority = [a for a in alerts if a['priority'] == 'medium']
        low_priority = [a for a in alerts if a['priority'] == 'low']
        
        if high_priority:
            print("\\n🔴 HIGH PRIORITY (Over Budget):")
            for alert in high_priority:
                over_amount = alert['over_amount']
                print(f"  • {alert['category_name']}: Over by UGX {over_amount:,.2f} ({alert['percentage_used']:.1f}%)")
        
        if medium_priority:
            print("\\n🟡 MEDIUM PRIORITY (90%+ of Budget):")
            for alert in medium_priority:
                remaining = alert['remaining_amount']
                print(f"  • {alert['category_name']}: UGX {remaining:,.2f} remaining ({alert['percentage_used']:.1f}%)")
        
        if low_priority:
            print("\\n🟠 LOW PRIORITY (80%+ of Budget):")
            for alert in low_priority:
                remaining = alert['remaining_amount']
                print(f"  • {alert['category_name']}: UGX {remaining:,.2f} remaining ({alert['percentage_used']:.1f}%)")
    
    def generate_budget_report(self):
        """Generate and display detailed budget report"""
        print("\\n--- GENERATE BUDGET REPORT ---")
        
        year = self.get_user_input("Enter year (YYYY) or press Enter for current year")
        if not year:
            year = datetime.now().year
        else:
            year = int(year)
        
        month = self.get_user_input("Enter month (1-12) or press Enter for current month")
        if not month:
            month = datetime.now().month
        else:
            month = int(month)
            if not (1 <= month <= 12):
                print("Invalid month! Please enter 1-12")
                return
        
        report = self.budget_manager.generate_budget_report(year, month)
        print(report)
        
        save = input("\\nSave report to file? (y/n): ").lower().startswith('y')
        if save:
            filename = f"budget_report_{year}_{month:02d}.txt"
            try:
                os.makedirs("reports", exist_ok=True)
                filepath = os.path.join("reports", filename)
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(report)
                print(f"✓ Budget report saved to: {filepath}")
            except Exception as e:
                print(f"❌ Error saving report: {e}")
    
    def change_password(self):
        """Change current user's password"""
        print("\\n--- CHANGE PASSWORD ---")
        
        current_password = getpass.getpass("Enter current password: ")
        new_password = getpass.getpass("Enter new password: ")
        confirm_password = getpass.getpass("Confirm new password: ")
        
        if len(new_password) < 8:
            print("New password must be at least 8 characters long!")
            return
        
        if new_password != confirm_password:
            print("New passwords do not match!")
            return
        
        username = self.session_manager.get_current_username()
        if self.auth_manager.change_password(username, current_password, new_password):
            print("✓ Password changed successfully!")
        else:
            print("Error changing password. Please check your current password.")
    
    def login_screen(self):
        """Display login screen and handle authentication"""
        print("\n" + "="*50)
        print("    ABEMIGISHAZ FINANCIAL MANAGEMENT SYSTEM")
        print("                  LOGIN REQUIRED")
        print("="*50)
        
        # Check if admin password is set up
        if not self.auth_manager.is_password_setup():
            print("\n⚠️  First-time setup required!")
            print("Please set up the admin password.")
            
            admin_password = getpass.getpass("Set admin password (min 8 characters): ")
            confirm_password = getpass.getpass("Confirm admin password: ")
            
            if len(admin_password) < 8:
                print("Password must be at least 8 characters long!")
                return False
            
            if admin_password != confirm_password:
                print("Passwords do not match!")
                return False
            
            if self.auth_manager.setup_admin_password(admin_password):
                print("✓ Admin account created successfully!")
                print("You can now login with username 'admin'")
            else:
                print("Error setting up admin account!")
                return False
        
        max_attempts = 3
        attempts = 0
        
        while attempts < max_attempts:
            print(f"\nLogin attempt {attempts + 1} of {max_attempts}")
            
            username = input("Username: ").strip()
            if not username:
                print("Username cannot be empty!")
                continue
            
            password = getpass.getpass("Password: ")
            if not password:
                print("Password cannot be empty!")
                continue
            
            if self.session_manager.login(username, password):
                return True
            
            attempts += 1
            if attempts < max_attempts:
                retry = input("\nTry again? (y/n): ").lower().startswith('y')
                if not retry:
                    break
        
        print("\nMaximum login attempts exceeded or login cancelled.")
        return False
    
    def run(self):
        """Main application loop with authentication"""
        print("\nWelcome to ABEMIGISHAZ Financial Management System!")
        
        # Login required before using the system
        while not self.session_manager.is_logged_in():
            if not self.login_screen():
                print("\nExiting application.")
                return
        
        # Main application loop
        while True:
            try:
                # Check session timeout before showing menu
                if not self.session_manager.check_session_timeout():
                    # Session expired, need to login again
                    if not self.login_screen():
                        print("\nExiting application.")
                        break
                    continue
                
                self.display_main_menu()
                choice = self.get_user_input("Select an option", int)
                
                # Update activity timestamp
                self.session_manager.update_activity()
                
                if choice == 0:
                    self.session_manager.logout()
                    print("\nThank you for using ABEMIGISHAZ!")
                    print("Goodbye! 👋")
                    break
                elif choice == 1 and self.session_manager.has_permission(Permission.ADD_TRANSACTION):
                    self.add_income()
                elif choice == 2 and self.session_manager.has_permission(Permission.ADD_TRANSACTION):
                    self.add_expense()
                elif choice == 3 and self.session_manager.has_permission(Permission.VIEW_TRANSACTIONS):
                    self.view_transactions()
                elif choice == 4 and self.session_manager.has_permission(Permission.VIEW_TRANSACTIONS):
                    self.view_balance_summary()
                elif choice == 5 and self.session_manager.has_permission(Permission.GENERATE_REPORTS):
                    self.generate_reports_menu()
                elif choice == 6 and self.session_manager.has_permission(Permission.PRINT_RECEIPTS):
                    self.print_receipt_menu()
                elif choice == 7 and self.session_manager.has_permission(Permission.SEARCH_TRANSACTIONS):
                    self.search_transactions()
                elif choice == 8 and self.session_manager.has_permission(Permission.DELETE_TRANSACTION):
                    self.delete_transaction()
                elif choice == 9 and self.session_manager.has_permission(Permission.VIEW_CATEGORIES):
                    self.view_categories()
                elif choice == 10 and self.session_manager.has_permission(Permission.GENERATE_REPORTS):
                    self.budget_management_menu()
                elif choice == 11 and self.session_manager.has_permission(Permission.MANAGE_USERS):
                    self.user_management_menu()
                elif choice == 12:
                    self.show_session_info()
                elif choice == 13:
                    self.change_password()
                elif choice == 14:
                    self.session_manager.logout()
                    print("\nLogged out successfully.")
                    # After logout, require login again
                    while not self.session_manager.is_logged_in():
                        if not self.login_screen():
                            print("\nExiting application.")
                            return
                else:
                    print("Invalid choice or insufficient permissions!")
                
                # Wait for user to continue (except for logout)
                if choice != 14 and choice != 0:
                    input("\nPress Enter to continue...")
                
            except KeyboardInterrupt:
                print("\n\nExiting ABEMIGISHAZ...")
                self.session_manager.logout()
                break
            except Exception as e:
                print(f"An error occurred: {e}")
                input("Press Enter to continue...")

if __name__ == "__main__":
    app = ABEMIGISHAZApp()
    app.run()
