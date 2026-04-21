from datetime import datetime, date
from typing import List, Dict, Optional
from database import Database
from logging_config import log_audit, log_error, log_user_action, log_app

class TransactionManager:
    def __init__(self):
        try:
            self.db = Database()
            log_app("TransactionManager initialized successfully")
        except Exception as e:
            log_error(e, "Failed to initialize TransactionManager")
            raise
    
    def add_income(self, amount: float, category_id: int, description: str = "", 
                   transaction_date: str = None, income_source_id: Optional[int] = None, 
                   username: str = None) -> Dict:
        """Add an income transaction with comprehensive error handling and logging"""
        try:
            # Validate input
            if amount <= 0:
                raise ValueError("Amount must be positive")
            
            if not self.validate_transaction_data(amount, category_id):
                raise ValueError("Invalid transaction data")
            
            log_app(f"Adding income transaction", "info", 
                   amount=amount, category_id=category_id, username=username)
            
            # Use the new method that supports income sources
            transaction_id = self.db.update_add_transaction(
                transaction_type='income',
                amount=amount,
                category_id=category_id,
                income_source_id=income_source_id,
                description=description,
                date=transaction_date
            )
            
            transaction = self.db.get_transaction_by_id(transaction_id)
            
            # Log audit trail
            log_audit('add_income', transaction_id=transaction_id, amount=amount, 
                     transaction_type='income', username=username, 
                     description=description, date=transaction_date)
            
            log_app(f"Income transaction added successfully", "info", 
                   transaction_id=transaction_id, receipt_number=transaction.get('receipt_number'))
            
            return transaction
            
        except Exception as e:
            log_error(e, "Failed to add income transaction", 
                     amount=amount, category_id=category_id, username=username)
            raise
    
    def add_expense(self, amount: float, category_id: int, description: str = "", 
                    transaction_date: str = None, username: str = None) -> Dict:
        """Add an expense transaction with comprehensive error handling and logging"""
        try:
            # Validate input
            if amount <= 0:
                raise ValueError("Amount must be positive")
            
            if not self.validate_transaction_data(amount, category_id):
                raise ValueError("Invalid transaction data")
            
            log_app(f"Adding expense transaction", "info", 
                   amount=amount, category_id=category_id, username=username)
            
            transaction_id = self.db.add_transaction(
                transaction_type='expense',
                amount=amount,
                category_id=category_id,
                description=description,
                date=transaction_date
            )
            
            transaction = self.db.get_transaction_by_id(transaction_id)
            
            # Log audit trail
            log_audit('add_expense', transaction_id=transaction_id, amount=amount, 
                     transaction_type='expense', username=username, 
                     description=description, date=transaction_date)
            
            log_app(f"Expense transaction added successfully", "info", 
                   transaction_id=transaction_id, receipt_number=transaction.get('receipt_number'))
            
            return transaction
            
        except Exception as e:
            log_error(e, "Failed to add expense transaction", 
                     amount=amount, category_id=category_id, username=username)
            raise
    
    def get_all_transactions(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get all transactions within date range"""
        return self.db.get_transactions(start_date, end_date)
    
    def get_income_transactions(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get only income transactions"""
        return self.db.get_transactions(start_date, end_date, 'income')
    
    def get_expense_transactions(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get only expense transactions"""
        return self.db.get_transactions(start_date, end_date, 'expense')
    
    def delete_transaction(self, transaction_id: int, username: str = None) -> bool:
        """Delete a transaction by ID with audit logging"""
        try:
            # Get transaction details before deletion for audit
            transaction = self.db.get_transaction_by_id(transaction_id)
            
            if not transaction:
                log_app(f"Transaction not found for deletion", "warning", 
                       transaction_id=transaction_id, username=username)
                return False
            
            log_app(f"Deleting transaction", "info", 
                   transaction_id=transaction_id, username=username)
            
            success = self.db.delete_transaction(transaction_id)
            
            if success:
                # Log audit trail
                log_audit('delete_transaction', transaction_id=transaction_id, 
                         amount=transaction.get('amount'), 
                         transaction_type=transaction.get('type'), 
                         username=username, receipt_number=transaction.get('receipt_number'))
                
                log_app(f"Transaction deleted successfully", "info", 
                       transaction_id=transaction_id)
            else:
                log_app(f"Failed to delete transaction", "warning", 
                       transaction_id=transaction_id)
            
            return success
            
        except Exception as e:
            log_error(e, "Failed to delete transaction", 
                     transaction_id=transaction_id, username=username)
            raise
    
    def get_transaction_by_id(self, transaction_id: int) -> Optional[Dict]:
        """Get transaction details by ID"""
        return self.db.get_transaction_by_id(transaction_id)
    
    def get_categories(self, category_type: str = None) -> List[Dict]:
        """Get categories (all, income, or expense)"""
        return self.db.get_categories(category_type)
    
    def get_income_sources(self) -> List[Dict]:
        """Get all income sources"""
        return self.db.get_income_sources()
    
    def add_income_source(self, name: str, description: str = "", color_code: str = "#28a745", is_debt: bool = False) -> int:
        """Add a new income source"""
        return self.db.add_income_source(name, description, color_code, is_debt)
    
    def get_balance_summary(self, start_date: str = None, end_date: str = None) -> Dict:
        """Get financial summary with totals and balance"""
        return self.db.get_balance_summary(start_date, end_date)
    
    def get_monthly_summary(self, year: int, month: int) -> Dict:
        """Get summary for a specific month"""
        start_date = f"{year}-{month:02d}-01"
        
        # Calculate last day of month
        if month == 12:
            next_month_start = f"{year + 1}-01-01"
        else:
            next_month_start = f"{year}-{month + 1:02d}-01"
        
        from datetime import datetime, timedelta
        next_month_date = datetime.strptime(next_month_start, '%Y-%m-%d')
        last_day = (next_month_date - timedelta(days=1)).strftime('%Y-%m-%d')
        
        return self.get_balance_summary(start_date, last_day)
    
    def get_yearly_summary(self, year: int) -> Dict:
        """Get summary for a specific year"""
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"
        return self.get_balance_summary(start_date, end_date)
    
    def get_category_summary(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get summary grouped by categories"""
        transactions = self.get_all_transactions(start_date, end_date)
        
        category_totals = {}
        for transaction in transactions:
            category = transaction.get('category_name', 'Uncategorized')
            transaction_type = transaction['type']
            amount = transaction['amount']
            
            key = f"{category} ({transaction_type})"
            if key not in category_totals:
                category_totals[key] = {
                    'category': category,
                    'type': transaction_type,
                    'total_amount': 0,
                    'transaction_count': 0
                }
            
            category_totals[key]['total_amount'] += amount
            category_totals[key]['transaction_count'] += 1
        
        return list(category_totals.values())
    
    def search_transactions(self, search_term: str, start_date: str = None, 
                           end_date: str = None) -> List[Dict]:
        """Search transactions by description or receipt number"""
        transactions = self.get_all_transactions(start_date, end_date)
        
        search_term = search_term.lower()
        filtered_transactions = []
        
        for transaction in transactions:
            description = (transaction.get('description') or '').lower()
            receipt_number = (transaction.get('receipt_number') or '').lower()
            category_name = (transaction.get('category_name') or '').lower()
            
            if (search_term in description or 
                search_term in receipt_number or 
                search_term in category_name):
                filtered_transactions.append(transaction)
        
        return filtered_transactions
    
    def validate_transaction_data(self, amount: float, category_id: int) -> bool:
        """Validate transaction data before adding"""
        if amount <= 0:
            return False
        
        categories = self.get_categories()
        category_ids = [cat['id'] for cat in categories]
        
        return category_id in category_ids
    
    def format_currency(self, amount: float) -> str:
        """Format amount as currency"""
        return f"${amount:,.2f}"
    
    def parse_date(self, date_str: str) -> str:
        """Parse and validate date string"""
        try:
            # Try to parse the date to ensure it's valid
            parsed_date = datetime.strptime(date_str, '%Y-%m-%d')
            return parsed_date.strftime('%Y-%m-%d')
        except ValueError:
            try:
                # Try alternative format
                parsed_date = datetime.strptime(date_str, '%m/%d/%Y')
                return parsed_date.strftime('%Y-%m-%d')
            except ValueError:
                # Return today's date if parsing fails
                return datetime.now().strftime('%Y-%m-%d')
