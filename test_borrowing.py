#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from database import Database
from transaction_manager import TransactionManager

def test_borrowing_setup():
    """Test the borrowing functionality setup"""
    print("🔧 TESTING BORROWING FUNCTIONALITY")
    print("="*50)
    
    # Test database connection and income sources
    print("\n1. Testing database and income sources:")
    try:
        db = Database()
        income_sources = db.get_income_sources()
        
        print(f"   Found {len(income_sources)} income sources:")
        debt_sources = []
        regular_sources = []
        
        for source in income_sources:
            if source['is_debt']:
                debt_sources.append(source)
                print(f"   🔴 DEBT: {source['name']} - {source['description']}")
            else:
                regular_sources.append(source)
                print(f"   ✅ REGULAR: {source['name']} - {source['description']}")
        
        print(f"\n   Summary: {len(regular_sources)} regular sources, {len(debt_sources)} debt sources")
        
    except Exception as e:
        print(f"   ❌ Database test failed: {e}")
        return False
    
    # Test transaction manager
    print("\n2. Testing transaction manager with income sources:")
    try:
        tm = TransactionManager()
        
        # Get some existing transactions to check structure
        transactions = tm.get_all_transactions()
        print(f"   Found {len(transactions)} existing transactions")
        
        if transactions:
            print("   Sample transaction fields:")
            sample = transactions[0]
            for key in ['id', 'type', 'amount', 'category_name', 'income_source_name', 'income_source_is_debt']:
                value = sample.get(key, 'N/A')
                print(f"     - {key}: {value}")
        
    except Exception as e:
        print(f"   ❌ Transaction manager test failed: {e}")
        return False
    
    # Test creating a borrowing transaction
    print("\n3. Testing borrowing transaction creation:")
    try:
        # Find a loan/borrowing income source
        loan_source = None
        for source in debt_sources:
            if 'loan' in source['name'].lower() or 'borrowing' in source['name'].lower():
                loan_source = source
                break
        
        if not loan_source:
            print("   ⚠️ No loan/borrowing source found, using first debt source")
            loan_source = debt_sources[0] if debt_sources else None
        
        if loan_source:
            print(f"   Using debt source: {loan_source['name']}")
            
            # Get an income category
            income_categories = tm.get_categories('income')
            if income_categories:
                category_id = income_categories[0]['id']
                
                print(f"   Creating test borrowing transaction...")
                print(f"   Amount: UGX 100,000")
                print(f"   Category: {income_categories[0]['name']}")
                print(f"   Source: {loan_source['name']} (Debt: {loan_source['is_debt']})")
                print(f"   Description: Test loan from testing script")
                
                # Create the transaction
                transaction = tm.add_income(
                    amount=100000,
                    category_id=category_id,
                    description="Test loan from testing script",
                    transaction_date="2025-09-10",
                    income_source_id=loan_source['id']
                )
                
                print(f"   ✅ Borrowing transaction created successfully!")
                print(f"   Transaction ID: {transaction['id']}")
                print(f"   Receipt Number: {transaction['receipt_number']}")
                print(f"   Is Debt: {transaction.get('income_source_is_debt', 'N/A')}")
                
                # Verify the transaction was recorded correctly
                saved_txn = tm.get_transaction_by_id(transaction['id'])
                if saved_txn and saved_txn.get('income_source_is_debt'):
                    print(f"   ✅ Transaction correctly marked as debt!")
                else:
                    print(f"   ⚠️ Transaction may not be properly marked as debt")
                
            else:
                print("   ❌ No income categories found")
                return False
        else:
            print("   ⚠️ No debt sources available - borrowing functionality may not be set up")
            
    except Exception as e:
        print(f"   ❌ Borrowing transaction test failed: {e}")
        return False
    
    print("\n" + "="*50)
    print("✅ BORROWING FUNCTIONALITY TEST COMPLETED!")
    print("\n💡 Next steps:")
    print("   1. Start the web server: cd web && python app.py") 
    print("   2. Navigate to: http://localhost:5000/add_transaction")
    print("   3. Select 'Income' and you'll see the income source dropdown")
    print("   4. Borrowing options will be marked with 🔴 BORROWING prefix")
    print("   5. Use the quick borrowing buttons for easy access")
    print("   6. Check transactions page to see debt tracking")
    
    return True

if __name__ == "__main__":
    test_borrowing_setup()
