import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional

class Database:
    def __init__(self, db_path: str = "data/abemigishaz.db"):
        self.db_path = db_path
        self.ensure_db_directory()
        self.init_database()
    
    def ensure_db_directory(self):
        """Ensure the database directory exists"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir)
    
    def init_database(self):
        """Initialize the database with required tables"""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Create categories table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create transactions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS transactions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    amount DECIMAL(10,2) NOT NULL,
                    category_id INTEGER,
                    income_source_id INTEGER,
                    description TEXT,
                    date DATE NOT NULL,
                    receipt_number TEXT UNIQUE,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories (id),
                    FOREIGN KEY (income_source_id) REFERENCES income_sources (id)
                )
            ''')
            
            # Create receipts table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS receipts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    transaction_id INTEGER NOT NULL,
                    receipt_path TEXT,
                    printed_date TIMESTAMP,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (transaction_id) REFERENCES transactions (id)
                )
            ''')
            
            # Create income_sources table for categorizing different types of income
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS income_sources (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    description TEXT,
                    color_code TEXT DEFAULT '#28a745',
                    is_debt BOOLEAN DEFAULT FALSE,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Insert default categories if they don't exist
            default_categories = [
                ('Salary', 'income'),
                ('Business Income', 'income'),
                ('Investment Returns', 'income'),
                ('Food & Dining', 'expense'),
                ('Transportation', 'expense'),
                ('Utilities', 'expense'),
                ('Healthcare', 'expense'),
                ('Entertainment', 'expense'),
                ('Shopping', 'expense'),
                ('Miscellaneous', 'expense')
            ]
            
            cursor.executemany('''
                INSERT OR IGNORE INTO categories (name, type) VALUES (?, ?)
            ''', default_categories)
            
            # Insert default income sources if they don't exist
            default_income_sources = [
                ('Employment/Salary', 'Regular employment income including salaries and wages', '#007bff', False),
                ('Business/Self-Employment', 'Income from business activities and self-employment', '#28a745', False),
                ('Investment Returns', 'Dividends, interest, and capital gains from investments', '#17a2b8', False),
                ('Rental Income', 'Income from property rentals and real estate', '#6f42c1', False),
                ('Freelance/Contract Work', 'Income from freelance and contract work', '#fd7e14', False),
                ('Government Benefits', 'Social security, unemployment benefits, grants', '#20c997', False),
                ('Gift/Inheritance', 'Money received as gifts or inheritance', '#e83e8c', False),
                ('Loan/Borrowing', 'Money borrowed from individuals, banks, or institutions', '#dc3545', True),
                ('Credit/Advance', 'Credit cards, cash advances, or salary advances', '#ffc107', True),
                ('Other Income', 'Any other source of income not listed above', '#6c757d', False)
            ]
            
            cursor.executemany('''
                INSERT OR IGNORE INTO income_sources (name, description, color_code, is_debt) 
                VALUES (?, ?, ?, ?)
            ''', default_income_sources)
            
            # Add income_source_id column to existing transactions table if it doesn't exist
            try:
                cursor.execute('ALTER TABLE transactions ADD COLUMN income_source_id INTEGER')
                cursor.execute('ALTER TABLE transactions ADD FOREIGN KEY (income_source_id) REFERENCES income_sources (id)')
                print("Added income_source_id column to existing transactions table")
            except sqlite3.OperationalError:
                # Column already exists
                pass
            
            conn.commit()
    
    def get_connection(self):
        """Get database connection"""
        return sqlite3.connect(self.db_path)
    
    def add_transaction(self, transaction_type: str, amount: float, category_id: int, 
                       description: str = "", date: str = None) -> int:
        """Add a new transaction and return its ID"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Generate receipt number
        receipt_number = self.generate_receipt_number()
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transactions (type, amount, category_id, description, date, receipt_number)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (transaction_type, amount, category_id, description, date, receipt_number))
            
            transaction_id = cursor.lastrowid
            conn.commit()
            return transaction_id
    
    def generate_receipt_number(self) -> str:
        """Generate unique receipt number"""
        import time
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        microseconds = str(int(time.time() * 1000000))[-6:]  # Get last 6 digits of microseconds
        return f"ABEM-{timestamp}-{microseconds}"
    
    def get_categories(self, category_type: str = None) -> List[Dict]:
        """Get all categories or categories of specific type"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if category_type:
                cursor.execute('SELECT * FROM categories WHERE type = ? ORDER BY name', (category_type,))
            else:
                cursor.execute('SELECT * FROM categories ORDER BY type, name')
            
            return [dict(row) for row in cursor.fetchall()]
    
    def get_transactions(self, start_date: str = None, end_date: str = None, 
                        transaction_type: str = None) -> List[Dict]:
        """Get transactions with optional filters"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = '''
                SELECT t.*, c.name as category_name, i.name as income_source_name, 
                       i.color_code as income_source_color, i.is_debt as income_source_is_debt
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                LEFT JOIN income_sources i ON t.income_source_id = i.id
                WHERE 1=1
            '''
            params = []
            
            if start_date:
                query += ' AND t.date >= ?'
                params.append(start_date)
            
            if end_date:
                query += ' AND t.date <= ?'
                params.append(end_date)
            
            if transaction_type:
                query += ' AND t.type = ?'
                params.append(transaction_type)
            
            query += ' ORDER BY t.date DESC, t.id DESC'
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_transaction_by_id(self, transaction_id: int) -> Optional[Dict]:
        """Get a specific transaction by ID"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT t.*, c.name as category_name, i.name as income_source_name, 
                       i.color_code as income_source_color, i.is_debt as income_source_is_debt
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                LEFT JOIN income_sources i ON t.income_source_id = i.id
                WHERE t.id = ?
            ''', (transaction_id,))
            
            row = cursor.fetchone()
            return dict(row) if row else None
    
    def delete_transaction(self, transaction_id: int) -> bool:
        """Delete a transaction"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM transactions WHERE id = ?', (transaction_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    def get_balance_summary(self, start_date: str = None, end_date: str = None) -> Dict:
        """Get income, expense, and balance summary"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            query_base = '''
                SELECT 
                    SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as total_income,
                    SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as total_expense
                FROM transactions
                WHERE 1=1
            '''
            params = []
            
            if start_date:
                query_base += ' AND date >= ?'
                params.append(start_date)
            
            if end_date:
                query_base += ' AND date <= ?'
                params.append(end_date)
            
            cursor.execute(query_base, params)
            result = cursor.fetchone()
            
            total_income = result[0] or 0
            total_expense = result[1] or 0
            balance = total_income - total_expense
            
            return {
                'total_income': total_income,
                'total_expense': total_expense,
                'balance': balance
            }
    
    def get_income_sources(self) -> List[Dict]:
        """Get all income sources"""
        with self.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM income_sources ORDER BY name')
            return [dict(row) for row in cursor.fetchall()]
    
    def add_income_source(self, name: str, description: str = "", color_code: str = "#28a745", is_debt: bool = False) -> int:
        """Add a new income source"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO income_sources (name, description, color_code, is_debt)
                VALUES (?, ?, ?, ?)
            ''', (name, description, color_code, is_debt))
            
            income_source_id = cursor.lastrowid
            conn.commit()
            return income_source_id
    
    def update_add_transaction(self, transaction_type: str, amount: float, category_id: int, 
                              income_source_id: Optional[int] = None, description: str = "", 
                              date: str = None) -> int:
        """Add a new transaction with income source support and return its ID"""
        if date is None:
            date = datetime.now().strftime('%Y-%m-%d')
        
        # Generate receipt number
        receipt_number = self.generate_receipt_number()
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO transactions (type, amount, category_id, income_source_id, description, date, receipt_number)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (transaction_type, amount, category_id, income_source_id, description, date, receipt_number))
            
            transaction_id = cursor.lastrowid
            conn.commit()
            return transaction_id
