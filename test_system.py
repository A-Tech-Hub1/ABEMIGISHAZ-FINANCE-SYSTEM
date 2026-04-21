#!/usr/bin/env python3

import sys
import os

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from transaction_manager import TransactionManager
from receipt_printer import ReceiptPrinter
from report_generator import ReportGenerator
from datetime import datetime

def test_system():
    """Test basic functionality of ABEMIGISHAZ system"""
    print("="*60)
    print("    ABEMIGISHAZ SYSTEM TEST")
    print("="*60)
    
    # Initialize components
    try:
        print("1. Initializing system components...")
        tm = TransactionManager()
        rp = ReceiptPrinter()
        rg = ReportGenerator()
        print("✓ All components initialized successfully!")
        
        # Test database and categories
        print("\\n2. Testing database and categories...")
        categories = tm.get_categories()
        print(f"✓ Found {len(categories)} categories")
        
        income_cats = tm.get_categories('income')
        expense_cats = tm.get_categories('expense')
        print(f"✓ Income categories: {len(income_cats)}")
        print(f"✓ Expense categories: {len(expense_cats)}")
        
        # Test adding transactions
        print("\\n3. Testing transaction management...")
        
        # Add sample income
        income_cat_id = income_cats[0]['id'] if income_cats else 1
        income_transaction = tm.add_income(
            amount=5000.00,
            category_id=income_cat_id,
            description="Test salary payment",
            transaction_date="2024-08-29"
        )
        print(f"✓ Added income transaction: {income_transaction['receipt_number']}")
        
        # Add sample expense
        expense_cat_id = expense_cats[0]['id'] if expense_cats else 4
        expense_transaction = tm.add_expense(
            amount=150.75,
            category_id=expense_cat_id,
            description="Test grocery shopping",
            transaction_date="2024-08-29"
        )
        print(f"✓ Added expense transaction: {expense_transaction['receipt_number']}")
        
        # Test receipt printing
        print("\\n4. Testing receipt functionality...")
        receipt_path = rp.save_receipt(income_transaction['id'])
        print(f"✓ Receipt saved to: {receipt_path}")
        
        # Test balance summary
        print("\\n5. Testing balance summary...")
        summary = tm.get_balance_summary()
        print(f"✓ Total Income: ${summary['total_income']:,.2f}")
        print(f"✓ Total Expenses: ${summary['total_expense']:,.2f}")
        print(f"✓ Balance: ${summary['balance']:,.2f}")
        
        # Test reporting
        print("\\n6. Testing report generation...")
        report_content = rg.generate_summary_report()
        print("✓ Summary report generated successfully!")
        
        # Save test report
        report_path = rg.save_report(report_content, "test_report")
        print(f"✓ Test report saved to: {report_path}")
        
        # Test search functionality
        print("\\n7. Testing search functionality...")
        search_results = tm.search_transactions("test")
        print(f"✓ Search found {len(search_results)} transactions containing 'test'")
        
        print("\\n" + "="*60)
        print("    ALL TESTS PASSED! SYSTEM IS READY TO USE!")
        print("="*60)
        print("\\nTo start the system, run:")
        print("cd src && python main.py")
        print("\\nSystem Features:")
        print("• Add income and expense transactions")
        print("• Generate and print receipts")
        print("• Create financial reports (summary, monthly, yearly)")
        print("• Search and filter transactions")
        print("• View balance summaries")
        print("• Category-wise transaction management")
        
        return True
        
    except Exception as e:
        print(f"\\n❌ Test failed with error: {e}")
        print("\\nPlease check the system setup and try again.")
        return False

if __name__ == "__main__":
    test_system()
