#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from flask import Flask, request
from transaction_manager import TransactionManager

# Simulate the web app filtering behavior
def debug_view_transactions():
    """Debug version of the view_transactions route"""
    
    print("="*60)
    print("DEBUGGING WEB APP FILTER PROCESSING")
    print("="*60)
    
    try:
        transaction_manager = TransactionManager()
        
        # Simulate different query parameter scenarios that might occur in web requests
        test_scenarios = [
            {
                'name': 'Empty form submission',
                'params': {}
            },
            {
                'name': 'Type filter only - income',
                'params': {'type': 'income'}
            },
            {
                'name': 'Type filter only - expense', 
                'params': {'type': 'expense'}
            },
            {
                'name': 'Date range only',
                'params': {'start_date': '2025-08-01', 'end_date': '2025-09-10'}
            },
            {
                'name': 'Type + Date range',
                'params': {'type': 'income', 'start_date': '2025-08-01', 'end_date': '2025-09-10'}
            },
            {
                'name': 'Search only',
                'params': {'search': 'health'}
            },
            {
                'name': 'Empty strings (form with blank values)',
                'params': {'start_date': '', 'end_date': '', 'type': '', 'search': ''}
            },
            {
                'name': 'Mixed empty and valid values',
                'params': {'start_date': '', 'end_date': '', 'type': 'income', 'search': ''}
            }
        ]
        
        for i, scenario in enumerate(test_scenarios, 1):
            print(f"\n{i}. {scenario['name']}:")
            params = scenario['params']
            print(f"   Input params: {params}")
            
            # Extract parameters as they would be in the web app
            start_date = params.get('start_date')
            end_date = params.get('end_date') 
            transaction_type = params.get('type')
            search_term = params.get('search')
            
            # Handle empty strings (convert to None as web app should)
            if start_date == '':
                start_date = None
            if end_date == '':
                end_date = None
            if transaction_type == '':
                transaction_type = None
            if search_term == '':
                search_term = None
            
            print(f"   Processed params: start_date={start_date}, end_date={end_date}, type={transaction_type}, search={search_term}")
            
            try:
                # Apply the same logic as in the web app
                if search_term:
                    transactions = transaction_manager.search_transactions(search_term, start_date, end_date)
                    print(f"   Using search_transactions() method")
                else:
                    if transaction_type == 'income':
                        transactions = transaction_manager.get_income_transactions(start_date, end_date)
                        print(f"   Using get_income_transactions() method")
                    elif transaction_type == 'expense':
                        transactions = transaction_manager.get_expense_transactions(start_date, end_date)
                        print(f"   Using get_expense_transactions() method")
                    else:
                        transactions = transaction_manager.get_all_transactions(start_date, end_date)
                        print(f"   Using get_all_transactions() method")
                
                # Results
                print(f"   Results: {len(transactions)} transactions found")
                
                if transactions:
                    income_count = len([t for t in transactions if t['type'] == 'income'])
                    expense_count = len([t for t in transactions if t['type'] == 'expense'])
                    print(f"   Breakdown: {income_count} income, {expense_count} expense")
                    
                    dates = [t['date'] for t in transactions]
                    print(f"   Date range: {min(dates)} to {max(dates)}")
                    
                    # Show first few transactions for verification
                    print(f"   Sample results:")
                    for j, txn in enumerate(transactions[:3]):
                        print(f"     {j+1}. ID:{txn['id']}, Type:{txn['type']}, Date:{txn['date']}, Amount:{txn['amount']}, Category:{txn.get('category_name', 'N/A')}")
                
            except Exception as e:
                print(f"   ERROR: {e}")
                import traceback
                traceback.print_exc()
        
        print("\n" + "="*60)
        print("DEBUG COMPLETE")
        print("="*60)
        
        # Additional diagnostic info
        print(f"\nADDITIONAL DIAGNOSTIC INFO:")
        print(f"Database path: {transaction_manager.db.db_path}")
        
        # Check if database file exists
        if os.path.exists(transaction_manager.db.db_path):
            print(f"Database file exists: YES")
            print(f"Database file size: {os.path.getsize(transaction_manager.db.db_path)} bytes")
        else:
            print(f"Database file exists: NO")
        
        # Quick sanity check
        all_txns = transaction_manager.get_all_transactions()
        print(f"Total transactions in database: {len(all_txns)}")
        
        if all_txns:
            types_count = {}
            for txn in all_txns:
                txn_type = txn['type']
                types_count[txn_type] = types_count.get(txn_type, 0) + 1
            print(f"Transaction type distribution: {types_count}")
            
            # Check for any potential data issues
            dates = [txn['date'] for txn in all_txns]
            print(f"Date range in database: {min(dates)} to {max(dates)}")
            
            # Check for null/empty values that might affect filtering
            null_dates = len([txn for txn in all_txns if not txn.get('date')])
            null_types = len([txn for txn in all_txns if not txn.get('type')])
            print(f"Transactions with null dates: {null_dates}")
            print(f"Transactions with null types: {null_types}")
        
    except Exception as e:
        print(f"Error during debugging: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_view_transactions()
