#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from transaction_manager import TransactionManager

def simulate_web_request():
    """Simulate exactly what happens in the web request"""
    
    print("="*60)
    print("SIMULATING WEB REQUEST PROCESSING")
    print("="*60)
    
    transaction_manager = TransactionManager()
    
    # Simulate different form submissions
    test_cases = [
        {
            'name': 'Income filter only',
            'form_data': {
                'start_date': '',
                'end_date': '', 
                'type': 'income',
                'search': ''
            }
        },
        {
            'name': 'Expense filter only',
            'form_data': {
                'start_date': '',
                'end_date': '', 
                'type': 'expense',
                'search': ''
            }
        },
        {
            'name': 'Date filter only',
            'form_data': {
                'start_date': '2025-08-01',
                'end_date': '2025-09-10', 
                'type': '',
                'search': ''
            }
        },
        {
            'name': 'All empty (should show all)',
            'form_data': {
                'start_date': '',
                'end_date': '', 
                'type': '',
                'search': ''
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{i}. {test_case['name']}:")
        form_data = test_case['form_data']
        
        # Extract parameters exactly as the web app does
        start_date = form_data.get('start_date')
        end_date = form_data.get('end_date')
        transaction_type = form_data.get('type') 
        search_term = form_data.get('search')
        
        print(f"   Raw form data: {form_data}")
        print(f"   Extracted: start_date='{start_date}', end_date='{end_date}', type='{transaction_type}', search='{search_term}'")
        
        # Apply the web app's empty string to None conversion
        if start_date == '':
            start_date = None
        if end_date == '':
            end_date = None
        if transaction_type == '':
            transaction_type = None
        if search_term == '':
            search_term = None
            
        print(f"   After conversion: start_date={start_date}, end_date={end_date}, type={transaction_type}, search={search_term}")
        
        # Apply the web app's logic
        try:
            if search_term:
                transactions = transaction_manager.search_transactions(search_term, start_date, end_date)
                method_used = "search_transactions"
            else:
                if transaction_type == 'income':
                    transactions = transaction_manager.get_income_transactions(start_date, end_date)
                    method_used = "get_income_transactions"
                elif transaction_type == 'expense':
                    transactions = transaction_manager.get_expense_transactions(start_date, end_date)
                    method_used = "get_expense_transactions"
                else:
                    transactions = transaction_manager.get_all_transactions(start_date, end_date)
                    method_used = "get_all_transactions"
            
            print(f"   Method used: {method_used}")
            print(f"   Results: {len(transactions)} transactions found")
            
            if transactions:
                print(f"   Sample results:")
                for j, txn in enumerate(transactions[:3]):
                    print(f"     {j+1}. ID:{txn['id']}, Type:{txn['type']}, Date:{txn['date']}, Amount:{txn['amount']}")
            else:
                print(f"   ❌ NO TRANSACTIONS FOUND - This is the problem!")
                
        except Exception as e:
            print(f"   ❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    # Additional debugging - let's check what happens with None parameters
    print(f"\n" + "="*40)
    print("TESTING WITH NONE PARAMETERS DIRECTLY")
    print("="*40)
    
    print("\nTesting transaction_manager methods with None parameters:")
    try:
        result1 = transaction_manager.get_income_transactions(None, None)
        print(f"get_income_transactions(None, None): {len(result1)} transactions")
        
        result2 = transaction_manager.get_expense_transactions(None, None)  
        print(f"get_expense_transactions(None, None): {len(result2)} transactions")
        
        result3 = transaction_manager.get_all_transactions(None, None)
        print(f"get_all_transactions(None, None): {len(result3)} transactions")
        
    except Exception as e:
        print(f"❌ ERROR with None parameters: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    simulate_web_request()
