#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from transaction_manager import TransactionManager
from datetime import datetime, timedelta

def test_web_filtering():
    """Test the web application filtering logic"""
    
    print("="*50)
    print("TESTING WEB APP FILTERING LOGIC")
    print("="*50)
    
    try:
        # Initialize transaction manager (same as in web app)
        transaction_manager = TransactionManager()
        
        # Simulate different filter scenarios
        test_cases = [
            {
                'name': 'No filters (all transactions)',
                'start_date': None,
                'end_date': None,
                'transaction_type': None,
                'search_term': None
            },
            {
                'name': 'Filter by income type only',
                'start_date': None,
                'end_date': None,
                'transaction_type': 'income',
                'search_term': None
            },
            {
                'name': 'Filter by expense type only',
                'start_date': None,
                'end_date': None,
                'transaction_type': 'expense',
                'search_term': None
            },
            {
                'name': 'Filter by date range (last 30 days)',
                'start_date': (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
                'end_date': datetime.now().strftime('%Y-%m-%d'),
                'transaction_type': None,
                'search_term': None
            },
            {
                'name': 'Filter by date + type (income last 30 days)',
                'start_date': (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'),
                'end_date': datetime.now().strftime('%Y-%m-%d'),
                'transaction_type': 'income',
                'search_term': None
            },
            {
                'name': 'Search functionality test',
                'start_date': None,
                'end_date': None,
                'transaction_type': None,
                'search_term': 'health'
            }
        ]
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n{i}. {test_case['name']}:")
            print(f"   Filters: start_date={test_case['start_date']}, end_date={test_case['end_date']}, type={test_case['transaction_type']}, search={test_case['search_term']}")
            
            # Simulate the web app logic
            start_date = test_case['start_date']
            end_date = test_case['end_date']
            transaction_type = test_case['transaction_type']
            search_term = test_case['search_term']
            
            try:
                if search_term:
                    # Search functionality
                    transactions = transaction_manager.search_transactions(search_term, start_date, end_date)
                else:
                    # Regular filtering
                    if transaction_type == 'income':
                        transactions = transaction_manager.get_income_transactions(start_date, end_date)
                    elif transaction_type == 'expense':
                        transactions = transaction_manager.get_expense_transactions(start_date, end_date)
                    else:
                        transactions = transaction_manager.get_all_transactions(start_date, end_date)
                
                print(f"   Results: {len(transactions)} transactions found")
                
                # Show breakdown by type
                income_count = len([t for t in transactions if t['type'] == 'income'])
                expense_count = len([t for t in transactions if t['type'] == 'expense'])
                print(f"   Breakdown: {income_count} income, {expense_count} expense")
                
                if transactions:
                    # Show date range of results
                    dates = [t['date'] for t in transactions]
                    print(f"   Date range: {min(dates)} to {max(dates)}")
                
            except Exception as e:
                print(f"   ERROR: {e}")
                import traceback
                traceback.print_exc()
        
        # Test specific edge cases
        print(f"\n7. Edge case testing:")
        
        # Test empty string filters
        print("   Testing empty string filters:")
        empty_filters = transaction_manager.get_all_transactions('', '')
        print(f"   Empty strings result: {len(empty_filters)} transactions")
        
        # Test invalid date formats
        print("   Testing invalid date handling:")
        try:
            invalid_date = transaction_manager.get_all_transactions('invalid-date', '2023-12-31')
            print(f"   Invalid date result: {len(invalid_date)} transactions")
        except Exception as e:
            print(f"   Invalid date error (expected): {e}")
        
        # Test case sensitivity in search
        print("   Testing case sensitivity in search:")
        upper_search = transaction_manager.search_transactions('HEALTH')
        lower_search = transaction_manager.search_transactions('health')
        print(f"   Upper case search: {len(upper_search)} transactions")
        print(f"   Lower case search: {len(lower_search)} transactions")
        
        print("\n" + "="*50)
        print("WEB APP FILTERING TEST COMPLETE")
        print("="*50)
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_web_filtering()
