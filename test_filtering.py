#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')

from database import Database
from datetime import datetime, timedelta

def test_filtering():
    """Test transaction filtering functionality"""
    
    print("="*50)
    print("TESTING TRANSACTION FILTERING")
    print("="*50)
    
    try:
        db = Database()
        
        # Test 1: Basic transaction retrieval
        print("\n1. Basic transaction retrieval:")
        all_transactions = db.get_transactions()
        print(f"   Total transactions: {len(all_transactions)}")
        
        # Test 2: Filter by transaction type
        print("\n2. Filter by transaction type:")
        income_transactions = db.get_transactions(transaction_type='income')
        expense_transactions = db.get_transactions(transaction_type='expense')
        print(f"   Income transactions: {len(income_transactions)}")
        print(f"   Expense transactions: {len(expense_transactions)}")
        
        # Test 3: Date filtering
        print("\n3. Date filtering:")
        today = datetime.now().strftime('%Y-%m-%d')
        week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        month_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        
        recent_transactions = db.get_transactions(start_date=week_ago, end_date=today)
        monthly_transactions = db.get_transactions(start_date=month_ago, end_date=today)
        
        print(f"   Recent transactions (last 7 days): {len(recent_transactions)}")
        print(f"   Monthly transactions (last 30 days): {len(monthly_transactions)}")
        
        # Test 4: Combined filtering
        print("\n4. Combined filtering:")
        recent_income = db.get_transactions(start_date=week_ago, end_date=today, transaction_type='income')
        recent_expense = db.get_transactions(start_date=week_ago, end_date=today, transaction_type='expense')
        
        print(f"   Recent income transactions: {len(recent_income)}")
        print(f"   Recent expense transactions: {len(recent_expense)}")
        
        # Test 5: Show sample data structure
        if all_transactions:
            print("\n5. Sample transaction structure:")
            sample = all_transactions[0]
            print(f"   ID: {sample.get('id')}")
            print(f"   Type: {sample.get('type')}")
            print(f"   Date: {sample.get('date')}")
            print(f"   Amount: {sample.get('amount')}")
            print(f"   Category: {sample.get('category_name')}")
            print(f"   Description: {sample.get('description')}")
            print(f"   Keys available: {list(sample.keys())}")
        
        # Test 6: Test the actual query being used
        print("\n6. Testing actual query structure:")
        with db.get_connection() as conn:
            conn.row_factory = lambda cursor, row: dict(zip([col[0] for col in cursor.description], row))
            cursor = conn.cursor()
            
            # Test the exact query used in get_transactions
            query = '''
                SELECT t.*, c.name as category_name, i.name as income_source_name, 
                       i.color_code as income_source_color, i.is_debt as income_source_is_debt
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                LEFT JOIN income_sources i ON t.income_source_id = i.id
                WHERE 1=1
                ORDER BY t.date DESC, t.id DESC
                LIMIT 5
            '''
            
            cursor.execute(query)
            sample_results = cursor.fetchall()
            print(f"   Query returned {len(sample_results)} results")
            
            if sample_results:
                print(f"   Sample result keys: {list(sample_results[0].keys())}")
        
        print("\n" + "="*50)
        print("FILTERING TEST COMPLETE")
        print("="*50)
        
    except Exception as e:
        print(f"Error during testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_filtering()
