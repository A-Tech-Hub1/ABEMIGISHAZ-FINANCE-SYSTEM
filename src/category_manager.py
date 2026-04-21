#!/usr/bin/env python3

import sqlite3
import os
from typing import List, Dict, Optional, Tuple
from datetime import datetime

from database import Database
from logging_config import log_app, log_error, log_user_action

class CategoryManager:
    """Enhanced category management system for ABEMIGISHAZ"""
    
    def __init__(self, db_path: str = "data/abemigishaz.db"):
        self.db_path = db_path
        self.db = Database(db_path)
        self.init_enhanced_categories()
    
    def init_enhanced_categories(self):
        """Initialize enhanced category tables with subcategories and metadata"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Enhanced categories table with additional metadata
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS enhanced_categories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    parent_id INTEGER,
                    type TEXT NOT NULL CHECK(type IN ('income', 'expense')),
                    description TEXT,
                    icon TEXT DEFAULT '📂',
                    color_code TEXT DEFAULT '#6c757d',
                    is_active BOOLEAN DEFAULT TRUE,
                    monthly_budget_default DECIMAL(10,2) DEFAULT 0,
                    priority_level INTEGER DEFAULT 3 CHECK(priority_level BETWEEN 1 AND 5),
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (parent_id) REFERENCES enhanced_categories (id),
                    UNIQUE(name, parent_id, type)
                )
            ''')
            
            # Category rules for automatic categorization
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS category_rules (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    rule_type TEXT CHECK(rule_type IN ('keyword', 'amount_range', 'description_pattern')),
                    rule_value TEXT NOT NULL,
                    confidence_score DECIMAL(3,2) DEFAULT 0.8,
                    is_active BOOLEAN DEFAULT TRUE,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES enhanced_categories (id)
                )
            ''')
            
            # Category usage statistics
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS category_stats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    year INTEGER NOT NULL,
                    month INTEGER NOT NULL,
                    transaction_count INTEGER DEFAULT 0,
                    total_amount DECIMAL(15,2) DEFAULT 0,
                    avg_amount DECIMAL(10,2) DEFAULT 0,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES enhanced_categories (id),
                    UNIQUE(category_id, year, month)
                )
            ''')
            
            conn.commit()
            self._create_enhanced_default_categories()
            log_app("Enhanced category management system initialized")
    
    def _create_enhanced_default_categories(self):
        """Create enhanced default categories with subcategories based on spending patterns"""
        enhanced_categories = [
            # Income Categories
            {
                'name': 'Employment Income',
                'type': 'income',
                'description': 'Regular employment and salary income',
                'icon': '💼',
                'color_code': '#28a745',
                'priority_level': 1,
                'subcategories': [
                    {'name': 'Base Salary', 'icon': '💰', 'description': 'Regular monthly salary'},
                    {'name': 'Overtime Pay', 'icon': '⏰', 'description': 'Additional overtime compensation'},
                    {'name': 'Bonuses', 'icon': '🎁', 'description': 'Performance bonuses and incentives'},
                    {'name': 'Allowances', 'icon': '📋', 'description': 'Transport, housing, and other allowances'},
                ]
            },
            {
                'name': 'Business Income',
                'type': 'income',
                'description': 'Income from business activities',
                'icon': '🏢',
                'color_code': '#007bff',
                'priority_level': 2,
                'subcategories': [
                    {'name': 'Service Income', 'icon': '🔧', 'description': 'Income from services provided'},
                    {'name': 'Product Sales', 'icon': '📦', 'description': 'Revenue from product sales'},
                    {'name': 'Consulting', 'icon': '💡', 'description': 'Consulting and advisory income'},
                ]
            },
            
            # Expense Categories - Breaking down large "Miscellaneous" category
            {
                'name': 'Personal Care & Health',
                'type': 'expense',
                'description': 'Health and personal maintenance expenses',
                'icon': '🏥',
                'color_code': '#dc3545',
                'priority_level': 1,
                'monthly_budget_default': 50000,  # Based on your UGX 27,000 healthcare spending
                'subcategories': [
                    {'name': 'Medical Expenses', 'icon': '💊', 'description': 'Doctor visits, medications, treatments'},
                    {'name': 'Personal Grooming', 'icon': '✂️', 'description': 'Hair care, personal maintenance'},
                    {'name': 'Health Products', 'icon': '🧴', 'description': 'Vitamins, supplements, health items'},
                ]
            },
            {
                'name': 'Food & Dining',
                'type': 'expense',
                'description': 'All food-related expenses',
                'icon': '🍽️',
                'color_code': '#fd7e14',
                'priority_level': 1,
                'monthly_budget_default': 100000,  # Based on your UGX 26,500 food spending
                'subcategories': [
                    {'name': 'Groceries', 'icon': '🛒', 'description': 'Grocery shopping and household food'},
                    {'name': 'Restaurants', 'icon': '🍽️', 'description': 'Dining out and takeaway'},
                    {'name': 'Beverages', 'icon': '🥤', 'description': 'Drinks, soda, water, etc.'},
                    {'name': 'Snacks', 'icon': '🍿', 'description': 'Snacks and quick bites'},
                ]
            },
            {
                'name': 'Transportation',
                'type': 'expense',
                'description': 'All transportation-related costs',
                'icon': '🚗',
                'color_code': '#6f42c1',
                'priority_level': 1,
                'monthly_budget_default': 50000,  # Based on your UGX 20,000 transport spending
                'subcategories': [
                    {'name': 'Fuel', 'icon': '⛽', 'description': 'Fuel for vehicles'},
                    {'name': 'Public Transport', 'icon': '🚌', 'description': 'Bus, taxi, boda fares'},
                    {'name': 'Vehicle Maintenance', 'icon': '🔧', 'description': 'Repairs, servicing, parts'},
                    {'name': 'Parking & Tolls', 'icon': '🅿️', 'description': 'Parking fees and road tolls'},
                ]
            },
            {
                'name': 'Financial Obligations',
                'type': 'expense',
                'description': 'Loans, contributions, and financial commitments',
                'icon': '🏦',
                'color_code': '#dc3545',
                'priority_level': 2,
                'monthly_budget_default': 500000,  # Based on large miscellaneous expenses
                'subcategories': [
                    {'name': 'Loan Payments', 'icon': '💳', 'description': 'Loan installments and repayments'},
                    {'name': 'Group Contributions', 'icon': '👥', 'description': 'SACCO, group savings, ekibiina'},
                    {'name': 'Family Support', 'icon': '👨‍👩‍👧‍👦', 'description': 'Money sent to family members'},
                    {'name': 'Welfare Contributions', 'icon': '🤝', 'description': 'Community welfare and support'},
                ]
            },
            {
                'name': 'Personal Development',
                'type': 'expense',
                'description': 'Investment in personal growth and welfare',
                'icon': '📚',
                'color_code': '#17a2b8',
                'priority_level': 3,
                'monthly_budget_default': 75000,
                'subcategories': [
                    {'name': 'Education & Training', 'icon': '🎓', 'description': 'Courses, books, training'},
                    {'name': 'Personal Welfare', 'icon': '😊', 'description': 'Personal improvement and welfare'},
                    {'name': 'Professional Development', 'icon': '💼', 'description': 'Career advancement expenses'},
                ]
            },
            {
                'name': 'Entertainment & Lifestyle',
                'type': 'expense',
                'description': 'Entertainment and lifestyle expenses',
                'icon': '🎮',
                'color_code': '#e83e8c',
                'priority_level': 4,
                'monthly_budget_default': 25000,  # Based on your UGX 2,151 entertainment
                'subcategories': [
                    {'name': 'Data & Communication', 'icon': '📱', 'description': 'Internet data, phone credit'},
                    {'name': 'Entertainment', 'icon': '🎬', 'description': 'Movies, games, leisure activities'},
                    {'name': 'Social Events', 'icon': '🎉', 'description': 'Parties, celebrations, social gatherings'},
                ]
            },
            {
                'name': 'Utilities & Bills',
                'type': 'expense',
                'description': 'Regular utility bills and services',
                'icon': '💡',
                'color_code': '#ffc107',
                'priority_level': 1,
                'monthly_budget_default': 100000,
                'subcategories': [
                    {'name': 'Electricity', 'icon': '⚡', 'description': 'Electrical power bills'},
                    {'name': 'Water', 'icon': '💧', 'description': 'Water utility bills'},
                    {'name': 'Internet & Phone', 'icon': '📞', 'description': 'Internet and phone services'},
                    {'name': 'Other Utilities', 'icon': '🏠', 'description': 'Gas, refuse collection, etc.'},
                ]
            },
            {
                'name': 'Miscellaneous',
                'type': 'expense',
                'description': 'Other uncategorized expenses',
                'icon': '📋',
                'color_code': '#6c757d',
                'priority_level': 5,
                'monthly_budget_default': 50000,
                'subcategories': [
                    {'name': 'Emergency Expenses', 'icon': '🚨', 'description': 'Unexpected urgent expenses'},
                    {'name': 'One-time Purchases', 'icon': '🛍️', 'description': 'Irregular one-time expenses'},
                    {'name': 'Uncategorized', 'icon': '❓', 'description': 'Expenses that need categorization'},
                ]
            }
        ]
        
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            for category in enhanced_categories:
                # Insert main category
                cursor.execute('''
                    INSERT OR IGNORE INTO enhanced_categories 
                    (name, type, description, icon, color_code, priority_level, monthly_budget_default)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    category['name'], category['type'], category['description'],
                    category['icon'], category['color_code'], category['priority_level'],
                    category.get('monthly_budget_default', 0)
                ))
                
                # Get parent category ID
                cursor.execute('''
                    SELECT id FROM enhanced_categories 
                    WHERE name = ? AND type = ? AND parent_id IS NULL
                ''', (category['name'], category['type']))
                
                parent_result = cursor.fetchone()
                if parent_result:
                    parent_id = parent_result[0]
                    
                    # Insert subcategories
                    for subcat in category.get('subcategories', []):
                        cursor.execute('''
                            INSERT OR IGNORE INTO enhanced_categories 
                            (name, parent_id, type, description, icon, color_code, priority_level)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        ''', (
                            subcat['name'], parent_id, category['type'],
                            subcat.get('description', ''), subcat.get('icon', '📂'),
                            category['color_code'], category['priority_level']
                        ))
            
            conn.commit()
            log_app("Enhanced default categories created successfully")
    
    def get_categories_hierarchical(self, category_type: str = None) -> List[Dict]:
        """Get categories in hierarchical structure with parent-child relationships"""
        with self.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = '''
                SELECT 
                    c.*,
                    parent.name as parent_name,
                    COUNT(sub.id) as subcategory_count
                FROM enhanced_categories c
                LEFT JOIN enhanced_categories parent ON c.parent_id = parent.id
                LEFT JOIN enhanced_categories sub ON c.id = sub.parent_id
                WHERE c.is_active = TRUE
            '''
            params = []
            
            if category_type:
                query += ' AND c.type = ?'
                params.append(category_type)
            
            query += '''
                GROUP BY c.id
                ORDER BY c.type, c.priority_level, c.name
            '''
            
            cursor.execute(query, params)
            categories = [dict(row) for row in cursor.fetchall()]
            
            # Organize into hierarchical structure
            main_categories = [cat for cat in categories if cat['parent_id'] is None]
            subcategories = [cat for cat in categories if cat['parent_id'] is not None]
            
            # Add subcategories to their parents
            for main_cat in main_categories:
                main_cat['subcategories'] = [
                    sub for sub in subcategories if sub['parent_id'] == main_cat['id']
                ]
            
            return main_categories
    
    def suggest_category(self, description: str, amount: float) -> List[Dict]:
        """Suggest categories based on transaction description and amount"""
        suggestions = []
        
        with self.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Get category rules for keyword matching
            cursor.execute('''
                SELECT cr.*, ec.name, ec.icon, ec.type
                FROM category_rules cr
                JOIN enhanced_categories ec ON cr.category_id = ec.id
                WHERE cr.is_active = TRUE AND ec.is_active = TRUE
                ORDER BY cr.confidence_score DESC
            ''')
            
            rules = cursor.fetchall()
            description_lower = description.lower()
            
            for rule in rules:
                if rule['rule_type'] == 'keyword':
                    keywords = rule['rule_value'].lower().split(',')
                    for keyword in keywords:
                        if keyword.strip() in description_lower:
                            suggestions.append({
                                'category_id': rule['category_id'],
                                'name': rule['name'],
                                'icon': rule['icon'],
                                'type': rule['type'],
                                'confidence': rule['confidence_score'],
                                'reason': f"Matched keyword: '{keyword.strip()}'"
                            })
                            break
            
            # If no rule-based suggestions, provide fallback suggestions
            if not suggestions:
                # Simple keyword-based fallback
                fallback_suggestions = self._get_fallback_suggestions(description_lower, amount)
                suggestions.extend(fallback_suggestions)
        
        # Remove duplicates and sort by confidence
        unique_suggestions = {}
        for sugg in suggestions:
            if sugg['category_id'] not in unique_suggestions or sugg['confidence'] > unique_suggestions[sugg['category_id']]['confidence']:
                unique_suggestions[sugg['category_id']] = sugg
        
        return sorted(unique_suggestions.values(), key=lambda x: x['confidence'], reverse=True)[:5]
    
    def _get_fallback_suggestions(self, description_lower: str, amount: float) -> List[Dict]:
        """Provide fallback category suggestions based on common keywords and amounts"""
        fallback_mapping = {
            'food': {'keywords': ['food', 'meal', 'lunch', 'dinner', 'eat', 'restaurant', 'groceries', 'potato', 'soda'], 'category': 'Food & Dining'},
            'transport': {'keywords': ['fuel', 'transport', 'taxi', 'bus', 'boda', 'motorcycle', 'repair'], 'category': 'Transportation'},
            'health': {'keywords': ['medical', 'doctor', 'medicine', 'health', 'hair', 'maintenance', 'water'], 'category': 'Personal Care & Health'},
            'entertainment': {'keywords': ['data', 'entertainment', 'movie', 'game', 'fun'], 'category': 'Entertainment & Lifestyle'},
            'financial': {'keywords': ['loan', 'contribution', 'welfare', 'installment', 'payment'], 'category': 'Financial Obligations'},
        }
        
        suggestions = []
        
        with self.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            for category_key, info in fallback_mapping.items():
                for keyword in info['keywords']:
                    if keyword in description_lower:
                        cursor.execute('''
                            SELECT id, name, icon, type FROM enhanced_categories
                            WHERE name = ? AND parent_id IS NULL AND is_active = TRUE
                        ''', (info['category'],))
                        
                        category = cursor.fetchone()
                        if category:
                            suggestions.append({
                                'category_id': category['id'],
                                'name': category['name'],
                                'icon': category['icon'],
                                'type': category['type'],
                                'confidence': 0.6,
                                'reason': f"Matched description pattern: '{keyword}'"
                            })
                        break
        
        return suggestions
    
    def add_category_rule(self, category_id: int, rule_type: str, rule_value: str, confidence_score: float = 0.8) -> bool:
        """Add a new categorization rule"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    INSERT INTO category_rules (category_id, rule_type, rule_value, confidence_score)
                    VALUES (?, ?, ?, ?)
                ''', (category_id, rule_type, rule_value, confidence_score))
                conn.commit()
                
                log_app(f"Added category rule: {rule_type} = {rule_value} for category {category_id}")
                return True
                
        except Exception as e:
            log_error(e, f"Failed to add category rule for category {category_id}")
            return False
    
    def update_category_stats(self, category_id: int, amount: float, transaction_date: str):
        """Update category usage statistics"""
        try:
            date_obj = datetime.strptime(transaction_date, '%Y-%m-%d')
            year = date_obj.year
            month = date_obj.month
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if stats record exists
                cursor.execute('''
                    SELECT transaction_count, total_amount FROM category_stats
                    WHERE category_id = ? AND year = ? AND month = ?
                ''', (category_id, year, month))
                
                existing = cursor.fetchone()
                
                if existing:
                    # Update existing stats
                    new_count = existing[0] + 1
                    new_total = existing[1] + amount
                    new_avg = new_total / new_count
                    
                    cursor.execute('''
                        UPDATE category_stats 
                        SET transaction_count = ?, total_amount = ?, avg_amount = ?, last_updated = CURRENT_TIMESTAMP
                        WHERE category_id = ? AND year = ? AND month = ?
                    ''', (new_count, new_total, new_avg, category_id, year, month))
                else:
                    # Create new stats record
                    cursor.execute('''
                        INSERT INTO category_stats (category_id, year, month, transaction_count, total_amount, avg_amount)
                        VALUES (?, ?, ?, 1, ?, ?)
                    ''', (category_id, year, month, amount, amount))
                
                conn.commit()
                
        except Exception as e:
            log_error(e, f"Failed to update category stats for category {category_id}")
    
    def get_category_insights(self, category_id: int, months: int = 6) -> Dict:
        """Get insights and trends for a specific category"""
        try:
            with self.db.get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Get recent statistics
                cursor.execute('''
                    SELECT * FROM category_stats
                    WHERE category_id = ?
                    ORDER BY year DESC, month DESC
                    LIMIT ?
                ''', (category_id, months))
                
                stats = [dict(row) for row in cursor.fetchall()]
                
                if not stats:
                    return {'error': 'No statistics available for this category'}
                
                # Calculate trends and insights
                total_transactions = sum(s['transaction_count'] for s in stats)
                total_amount = sum(s['total_amount'] for s in stats)
                avg_monthly_amount = total_amount / len(stats) if stats else 0
                avg_transaction_size = total_amount / total_transactions if total_transactions > 0 else 0
                
                # Trend analysis (comparing first half to second half)
                if len(stats) >= 4:
                    recent_half = stats[:len(stats)//2]
                    older_half = stats[len(stats)//2:]
                    
                    recent_avg = sum(s['total_amount'] for s in recent_half) / len(recent_half)
                    older_avg = sum(s['total_amount'] for s in older_half) / len(older_half)
                    
                    if older_avg > 0:
                        trend_percentage = ((recent_avg - older_avg) / older_avg) * 100
                        trend = 'increasing' if trend_percentage > 5 else 'decreasing' if trend_percentage < -5 else 'stable'
                    else:
                        trend = 'new_category'
                        trend_percentage = 0
                else:
                    trend = 'insufficient_data'
                    trend_percentage = 0
                
                return {
                    'category_id': category_id,
                    'months_analyzed': len(stats),
                    'total_transactions': total_transactions,
                    'total_amount': total_amount,
                    'avg_monthly_amount': avg_monthly_amount,
                    'avg_transaction_size': avg_transaction_size,
                    'trend': trend,
                    'trend_percentage': trend_percentage,
                    'monthly_stats': stats
                }
                
        except Exception as e:
            log_error(e, f"Failed to get category insights for category {category_id}")
            return {'error': str(e)}
    
    def create_smart_categories(self, transaction_descriptions: List[str]) -> List[Dict]:
        """Analyze transaction descriptions and suggest new categories"""
        # This is a placeholder for ML-based category creation
        # For now, we'll do basic keyword analysis
        
        from collections import Counter
        import re
        
        # Extract common words
        all_words = []
        for desc in transaction_descriptions:
            words = re.findall(r'\b\w+\b', desc.lower())
            all_words.extend([w for w in words if len(w) > 3])  # Filter short words
        
        common_words = Counter(all_words).most_common(10)
        
        suggested_categories = []
        for word, count in common_words:
            if count >= 3:  # Minimum 3 occurrences
                suggested_categories.append({
                    'suggested_name': word.title(),
                    'keyword': word,
                    'frequency': count,
                    'confidence': min(0.9, count / len(transaction_descriptions))
                })
        
        return suggested_categories
