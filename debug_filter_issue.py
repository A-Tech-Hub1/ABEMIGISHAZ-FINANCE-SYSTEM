#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from transaction_manager import TransactionManager
from database import Database

def debug_filter_issue():
    """Debug the specific filter issue"""
    
    print("="*60)
    print("DEBUGGING FILTER ISSUE - 0 TRANSACTIONS FOUND")
    print("="*60)
    
    try:
        # Initialize components
        transaction_manager = TransactionManager()
        db = Database()
        
        print("\n1. Testing direct database queries:")
        
        # Test raw database queries
        with db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Count all transactions
            cursor.execute("SELECT COUNT(*) FROM transactions")
            total_count = cursor.fetchone()[0]
            print(f"   Total transactions in database: {total_count}")
            
            # Count by type
            cursor.execute("SELECT type, COUNT(*) FROM transactions GROUP BY type")
            type_counts = cursor.fetchall()
            for type_name, count in type_counts:
                print(f"   {type_name} transactions: {count}")
            
            # Show sample transactions with dates
            cursor.execute("SELECT id, type, date, amount FROM transactions LIMIT 5")
            samples = cursor.fetchall()
            print(f"\n   Sample transactions:")
            for txn in samples:
                print(f"     ID: {txn[0]}, Type: {txn[1]}, Date: {txn[2]}, Amount: {txn[3]}")
        
        print("\n2. Testing transaction manager methods:")
        
        # Test get_all_transactions
        all_txns = transaction_manager.get_all_transactions()
        print(f"   get_all_transactions(): {len(all_txns)} transactions")
        
        # Test get_income_transactions with no date filter
        income_txns = transaction_manager.get_income_transactions()
        print(f"   get_income_transactions(): {len(income_txns)} transactions")
        
        # Test get_expense_transactions with no date filter
        expense_txns = transaction_manager.get_expense_transactions()
        print(f"   get_expense_transactions(): {len(expense_txns)} transactions")
        
        print("\n3. Testing with date filters:")
        
        # Test with a very broad date range
        broad_start = "2020-01-01"
        broad_end = "2030-12-31"
        
        all_with_dates = transaction_manager.get_all_transactions(broad_start, broad_end)
        income_with_dates = transaction_manager.get_income_transactions(broad_start, broad_end)
        expense_with_dates = transaction_manager.get_expense_transactions(broad_start, broad_end)
        
        print(f"   get_all_transactions(2020-2030): {len(all_with_dates)} transactions")
        print(f"   get_income_transactions(2020-2030): {len(income_with_dates)} transactions")
        print(f"   get_expense_transactions(2020-2030): {len(expense_with_dates)} transactions")
        
        print("\n4. Testing direct database method:")
        
        # Test the database get_transactions method directly
        db_all = db.get_transactions()
        db_income = db.get_transactions(transaction_type='income')
        db_expense = db.get_transactions(transaction_type='expense')
        
        print(f"   db.get_transactions(): {len(db_all)} transactions")
        print(f"   db.get_transactions(type='income'): {len(db_income)} transactions") 
        print(f"   db.get_transactions(type='expense'): {len(db_expense)} transactions")
        
        print("\n5. Inspecting the get_transactions query:")
        
        # Let's see what the actual query looks like
        with db.get_connection() as conn:
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            # Test the exact query from get_transactions
            query = '''
                SELECT t.*, c.name as category_name, i.name as income_source_name, 
                       i.color_code as income_source_color, i.is_debt as income_source_is_debt
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                LEFT JOIN income_sources i ON t.income_source_id = i.id
                WHERE 1=1
                ORDER BY t.date DESC, t.id DESC
            '''
            
            print(f"   Testing query: {query}")
            cursor.execute(query)
            results = cursor.fetchall()
            print(f"   Query returned: {len(results)} transactions")
            
            if results:
                print(f"   Sample result keys: {list(results[0].keys())}")
                print(f"   First transaction: {results[0]}")
        
        print("\n6. Testing with type filter in query:")
        
        with db.get_connection() as conn:
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            # Test with income filter
            query_income = '''
                SELECT t.*, c.name as category_name, i.name as income_source_name, 
                       i.color_code as income_source_color, i.is_debt as income_source_is_debt
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                LEFT JOIN income_sources i ON t.income_source_id = i.id
                WHERE 1=1 AND t.type = ?
                ORDER BY t.date DESC, t.id DESC
            '''
            
            cursor.execute(query_income, ('income',))
            income_results = cursor.fetchall()
            print(f"   Income query returned: {len(income_results)} transactions")
            
            cursor.execute(query_income, ('expense',))
            expense_results = cursor.fetchall()
            print(f"   Expense query returned: {len(expense_results)} transactions")
        
        print("\n" + "="*60)
        print("DEBUG COMPLETE")
        print("="*60)
        
    except Exception as e:
        print(f"Error during debugging: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    debug_filter_issue()
