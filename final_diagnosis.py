#!/usr/bin/env python3
"""
Final diagnostic tool for ABEMIGISHAZ web app filtering issues.

This comprehensive test will help identify exactly where the problem occurs.
"""

import sys
import os
sys.path.insert(0, 'src')
sys.path.insert(0, 'web')

def test_permissions():
    """Test user permissions"""
    print("="*60)
    print("TESTING USER PERMISSIONS")
    print("="*60)
    
    try:
        from auth import AuthManager, Permission
        auth_manager = AuthManager(config_file="config/auth.json")
        
        print("\n1. Available users:")
        users = auth_manager.get_all_users()
        for user in users:
            print(f"   - {user['username']} (Role: {user['role']}, Active: {user['is_active']})")
        
        print("\n2. Admin user permissions:")
        admin_permissions = auth_manager.get_user_permissions('admin')
        for perm in admin_permissions:
            print(f"   - {perm.value}")
            
        print(f"\n3. Can view transactions: {Permission.VIEW_TRANSACTIONS in admin_permissions}")
        
        return True
        
    except Exception as e:
        print(f"❌ Permission test failed: {e}")
        return False

def test_database_access():
    """Test direct database access"""
    print("\n" + "="*60)
    print("TESTING DATABASE ACCESS")
    print("="*60)
    
    try:
        from database import Database
        db = Database()
        
        with db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM transactions")
            total_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE type = 'income'")
            income_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM transactions WHERE type = 'expense'")
            expense_count = cursor.fetchone()[0]
            
        print(f"✅ Database accessible")
        print(f"   - Total transactions: {total_count}")
        print(f"   - Income transactions: {income_count}")
        print(f"   - Expense transactions: {expense_count}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database test failed: {e}")
        return False

def test_web_app_methods():
    """Test transaction manager methods in web context"""
    print("\n" + "="*60)
    print("TESTING WEB APP CONTEXT")
    print("="*60)
    
    try:
        # Simulate web app imports
        from transaction_manager import TransactionManager
        transaction_manager = TransactionManager()
        
        # Test the exact same calls the web app makes
        print("\n1. Testing get_income_transactions(None, None):")
        income_txns = transaction_manager.get_income_transactions(None, None)
        print(f"   Result: {len(income_txns)} transactions")
        
        print("\n2. Testing get_expense_transactions(None, None):")
        expense_txns = transaction_manager.get_expense_transactions(None, None)
        print(f"   Result: {len(expense_txns)} transactions")
        
        print("\n3. Testing get_all_transactions(None, None):")
        all_txns = transaction_manager.get_all_transactions(None, None)
        print(f"   Result: {len(all_txns)} transactions")
        
        if not all_txns:
            print("❌ No transactions returned - this could be the issue!")
            return False
        else:
            print("✅ Transaction manager working correctly")
            print(f"   Sample transaction: ID:{all_txns[0]['id']}, Type:{all_txns[0]['type']}, Amount:{all_txns[0]['amount']}")
            return True
        
    except Exception as e:
        print(f"❌ Web app context test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_template_data_format():
    """Test if transaction data is in the expected format for templates"""
    print("\n" + "="*60)
    print("TESTING TEMPLATE DATA FORMAT")
    print("="*60)
    
    try:
        from transaction_manager import TransactionManager
        transaction_manager = TransactionManager()
        
        transactions = transaction_manager.get_all_transactions()
        
        if not transactions:
            print("❌ No transactions to test format")
            return False
            
        print(f"✅ Testing format of {len(transactions)} transactions")
        
        # Check required fields for template
        sample = transactions[0]
        required_fields = ['id', 'date', 'type', 'amount', 'receipt_number']
        
        print("\nSample transaction fields:")
        for field in required_fields:
            if field in sample:
                print(f"   ✅ {field}: {sample[field]} ({type(sample[field])})")
            else:
                print(f"   ❌ Missing {field}")
                return False
                
        # Check optional fields
        optional_fields = ['description', 'category_name']
        for field in optional_fields:
            if field in sample:
                print(f"   ✅ {field}: {sample[field]}")
            else:
                print(f"   ⚠️  Optional {field}: Not present")
                
        return True
        
    except Exception as e:
        print(f"❌ Template data format test failed: {e}")
        return False

def main():
    """Run all diagnostic tests"""
    print("🔧 ABEMIGISHAZ WEB APP DIAGNOSTIC TOOL")
    print("=" * 60)
    print("This tool will help identify why filtering isn't working in the web interface.")
    print("=" * 60)
    
    tests = [
        ("Database Access", test_database_access),
        ("User Permissions", test_permissions), 
        ("Web App Methods", test_web_app_methods),
        ("Template Data Format", test_template_data_format),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n🧪 Running: {test_name}")
        try:
            results[test_name] = test_func()
        except Exception as e:
            print(f"❌ Test '{test_name}' crashed: {e}")
            results[test_name] = False
    
    # Summary
    print("\n" + "="*60)
    print("DIAGNOSTIC SUMMARY")
    print("="*60)
    
    passed = sum(1 for result in results.values() if result)
    total = len(results)
    
    print(f"Tests passed: {passed}/{total}")
    print()
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} {test_name}")
    
    if all(results.values()):
        print("\n🎉 ALL TESTS PASSED!")
        print("\nThe backend appears to be working correctly.")
        print("The issue is likely in the web interface itself.")
        print("\n💡 RECOMMENDATIONS:")
        print("1. Start the web server: cd web && python app.py")
        print("2. Check browser console for JavaScript errors")
        print("3. Look at the web server console for the debug messages I added")
        print("4. Try accessing: http://localhost:5000/transactions?type=income")
        print("5. Check if the transactions are loading but not displaying")
    else:
        print("\n⚠️ SOME TESTS FAILED!")
        print("This indicates a backend issue that needs to be resolved first.")
        
    print("\n" + "="*60)

if __name__ == "__main__":
    main()
