#!/usr/bin/env python3

import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from decimal import Decimal

from database import Database
from logging_config import log_app, log_error, log_user_action

class BudgetManager:
    """Advanced budget management system for ABEMIGISHAZ"""
    
    def __init__(self, db_path: str = "data/abemigishaz.db"):
        self.db_path = db_path
        self.db = Database(db_path)
        self.init_budget_tables()
    
    def init_budget_tables(self):
        """Initialize budget-related database tables"""
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Monthly budgets table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS monthly_budgets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year INTEGER NOT NULL,
                    month INTEGER NOT NULL,
                    category_id INTEGER NOT NULL,
                    budget_amount DECIMAL(10,2) NOT NULL,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_by TEXT,
                    UNIQUE(year, month, category_id),
                    FOREIGN KEY (category_id) REFERENCES categories (id)
                )
            ''')
            
            # Budget alerts/thresholds table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budget_alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category_id INTEGER NOT NULL,
                    alert_threshold DECIMAL(3,2) DEFAULT 0.80,  -- Alert at 80% by default
                    warning_threshold DECIMAL(3,2) DEFAULT 0.90,  -- Warning at 90%
                    email_notifications BOOLEAN DEFAULT FALSE,
                    sms_notifications BOOLEAN DEFAULT FALSE,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories (id)
                )
            ''')
            
            # Budget history for tracking changes
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budget_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    budget_id INTEGER NOT NULL,
                    old_amount DECIMAL(10,2),
                    new_amount DECIMAL(10,2),
                    changed_by TEXT,
                    change_reason TEXT,
                    changed_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (budget_id) REFERENCES monthly_budgets (id)
                )
            ''')
            
            # Budget goals table for yearly/quarterly planning
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS budget_goals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year INTEGER NOT NULL,
                    quarter INTEGER CHECK(quarter IN (1,2,3,4)),
                    goal_type TEXT CHECK(goal_type IN ('savings', 'expense_reduction', 'income_increase')),
                    category_id INTEGER,
                    target_amount DECIMAL(10,2) NOT NULL,
                    current_progress DECIMAL(10,2) DEFAULT 0,
                    description TEXT,
                    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (category_id) REFERENCES categories (id)
                )
            ''')
            
            conn.commit()
            log_app("Budget management tables initialized successfully")
    
    def set_monthly_budget(self, year: int, month: int, category_id: int, 
                          budget_amount: float, created_by: str = None) -> bool:
        """Set or update monthly budget for a specific category"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Check if budget already exists
                cursor.execute('''
                    SELECT id, budget_amount FROM monthly_budgets 
                    WHERE year = ? AND month = ? AND category_id = ?
                ''', (year, month, category_id))
                
                existing = cursor.fetchone()
                
                if existing:
                    # Update existing budget and log history
                    old_id, old_amount = existing
                    
                    cursor.execute('''
                        UPDATE monthly_budgets 
                        SET budget_amount = ?, updated_date = CURRENT_TIMESTAMP 
                        WHERE id = ?
                    ''', (budget_amount, old_id))
                    
                    # Log budget history
                    cursor.execute('''
                        INSERT INTO budget_history (budget_id, old_amount, new_amount, changed_by, change_reason)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (old_id, old_amount, budget_amount, created_by, "Budget updated"))
                    
                    log_app(f"Updated monthly budget for category {category_id}: {old_amount} → {budget_amount}")
                else:
                    # Create new budget
                    cursor.execute('''
                        INSERT INTO monthly_budgets (year, month, category_id, budget_amount, created_by)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (year, month, category_id, budget_amount, created_by))
                    
                    log_app(f"Created new monthly budget for category {category_id}: {budget_amount}")
                
                conn.commit()
                log_user_action("set_monthly_budget", category_id=category_id, 
                              amount=budget_amount, year=year, month=month)
                
                return True
                
        except Exception as e:
            log_error(e, f"Failed to set monthly budget for category {category_id}")
            return False
    
    def get_monthly_budget(self, year: int, month: int, category_id: int = None) -> List[Dict]:
        """Get monthly budget(s) for specified period"""
        try:
            with self.db.get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                if category_id:
                    cursor.execute('''
                        SELECT mb.*, c.name as category_name, c.type as category_type
                        FROM monthly_budgets mb
                        JOIN categories c ON mb.category_id = c.id
                        WHERE mb.year = ? AND mb.month = ? AND mb.category_id = ?
                    ''', (year, month, category_id))
                else:
                    cursor.execute('''
                        SELECT mb.*, c.name as category_name, c.type as category_type
                        FROM monthly_budgets mb
                        JOIN categories c ON mb.category_id = c.id
                        WHERE mb.year = ? AND mb.month = ?
                        ORDER BY c.type, c.name
                    ''', (year, month))
                
                return [dict(row) for row in cursor.fetchall()]
                
        except Exception as e:
            log_error(e, f"Failed to get monthly budget for {year}-{month}")
            return []
    
    def get_budget_vs_actual(self, year: int, month: int) -> List[Dict]:
        """Get budget vs actual spending comparison"""
        try:
            with self.db.get_connection() as conn:
                conn.row_factory = sqlite3.Row
                cursor = conn.cursor()
                
                # Get budget vs actual spending
                cursor.execute('''
                    SELECT 
                        c.id as category_id,
                        c.name as category_name,
                        c.type as category_type,
                        COALESCE(mb.budget_amount, 0) as budget_amount,
                        COALESCE(actual.actual_amount, 0) as actual_amount,
                        CASE 
                            WHEN mb.budget_amount > 0 THEN 
                                (COALESCE(actual.actual_amount, 0) / mb.budget_amount) * 100
                            ELSE 0 
                        END as percentage_used
                    FROM categories c
                    LEFT JOIN monthly_budgets mb ON c.id = mb.category_id 
                        AND mb.year = ? AND mb.month = ?
                    LEFT JOIN (
                        SELECT 
                            category_id,
                            SUM(amount) as actual_amount
                        FROM transactions 
                        WHERE strftime('%Y', date) = ? 
                        AND strftime('%m', date) = ?
                        AND type = 'expense'
                        GROUP BY category_id
                    ) actual ON c.id = actual.category_id
                    WHERE c.type = 'expense'
                    ORDER BY c.name
                ''', (year, month, str(year), f"{month:02d}"))
                
                results = []
                for row in cursor.fetchall():
                    row_dict = dict(row)
                    
                    # Add status indicators
                    percentage = row_dict['percentage_used']
                    if percentage >= 100:
                        row_dict['status'] = 'over_budget'
                        row_dict['status_icon'] = '🔴'
                    elif percentage >= 90:
                        row_dict['status'] = 'warning'
                        row_dict['status_icon'] = '🟡'
                    elif percentage >= 80:
                        row_dict['status'] = 'alert'
                        row_dict['status_icon'] = '🟠'
                    else:
                        row_dict['status'] = 'ok'
                        row_dict['status_icon'] = '🟢'
                    
                    # Calculate remaining budget
                    row_dict['remaining_budget'] = max(0, 
                        row_dict['budget_amount'] - row_dict['actual_amount'])
                    
                    results.append(row_dict)
                
                return results
                
        except Exception as e:
            log_error(e, f"Failed to get budget vs actual for {year}-{month}")
            return []
    
    def get_budget_alerts(self, year: int, month: int) -> List[Dict]:
        """Get budget alerts for categories exceeding thresholds"""
        try:
            budget_comparison = self.get_budget_vs_actual(year, month)
            alerts = []
            
            for category in budget_comparison:
                if category['budget_amount'] > 0:  # Only check categories with budgets
                    percentage = category['percentage_used']
                    
                    if percentage >= 100:
                        alerts.append({
                            'category_id': category['category_id'],
                            'category_name': category['category_name'],
                            'alert_type': 'over_budget',
                            'percentage_used': percentage,
                            'budget_amount': category['budget_amount'],
                            'actual_amount': category['actual_amount'],
                            'over_amount': category['actual_amount'] - category['budget_amount'],
                            'message': f"🔴 OVER BUDGET: {category['category_name']} is {percentage:.1f}% of budget",
                            'priority': 'high'
                        })
                    elif percentage >= 90:
                        alerts.append({
                            'category_id': category['category_id'],
                            'category_name': category['category_name'],
                            'alert_type': 'warning',
                            'percentage_used': percentage,
                            'budget_amount': category['budget_amount'],
                            'actual_amount': category['actual_amount'],
                            'remaining_amount': category['remaining_budget'],
                            'message': f"🟡 WARNING: {category['category_name']} is {percentage:.1f}% of budget",
                            'priority': 'medium'
                        })
                    elif percentage >= 80:
                        alerts.append({
                            'category_id': category['category_id'],
                            'category_name': category['category_name'],
                            'alert_type': 'alert',
                            'percentage_used': percentage,
                            'budget_amount': category['budget_amount'],
                            'actual_amount': category['actual_amount'],
                            'remaining_amount': category['remaining_budget'],
                            'message': f"🟠 ALERT: {category['category_name']} is {percentage:.1f}% of budget",
                            'priority': 'low'
                        })
            
            return alerts
            
        except Exception as e:
            log_error(e, f"Failed to get budget alerts for {year}-{month}")
            return []
    
    def set_budget_goal(self, year: int, goal_type: str, target_amount: float,
                       description: str, quarter: int = None, category_id: int = None) -> bool:
        """Set a financial goal for the year or quarter"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO budget_goals 
                    (year, quarter, goal_type, category_id, target_amount, description)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (year, quarter, goal_type, category_id, target_amount, description))
                
                conn.commit()
                log_app(f"Created budget goal: {goal_type} - {target_amount}")
                log_user_action("set_budget_goal", goal_type=goal_type, target=target_amount)
                
                return True
                
        except Exception as e:
            log_error(e, f"Failed to set budget goal: {goal_type}")
            return False
    
    def get_budget_summary(self, year: int, month: int) -> Dict:
        """Get comprehensive budget summary"""
        try:
            budget_vs_actual = self.get_budget_vs_actual(year, month)
            alerts = self.get_budget_alerts(year, month)
            
            total_budgeted = sum(cat['budget_amount'] for cat in budget_vs_actual)
            total_spent = sum(cat['actual_amount'] for cat in budget_vs_actual)
            total_remaining = total_budgeted - total_spent
            
            # Calculate statistics
            categories_over_budget = len([cat for cat in budget_vs_actual 
                                        if cat['percentage_used'] >= 100])
            categories_at_warning = len([cat for cat in budget_vs_actual 
                                       if 90 <= cat['percentage_used'] < 100])
            categories_on_track = len([cat for cat in budget_vs_actual 
                                     if cat['percentage_used'] < 80])
            
            overall_percentage = (total_spent / total_budgeted * 100) if total_budgeted > 0 else 0
            
            return {
                'year': year,
                'month': month,
                'total_budgeted': total_budgeted,
                'total_spent': total_spent,
                'total_remaining': total_remaining,
                'overall_percentage': overall_percentage,
                'categories_over_budget': categories_over_budget,
                'categories_at_warning': categories_at_warning,
                'categories_on_track': categories_on_track,
                'total_categories': len(budget_vs_actual),
                'alerts': alerts,
                'budget_vs_actual': budget_vs_actual
            }
            
        except Exception as e:
            log_error(e, f"Failed to get budget summary for {year}-{month}")
            return {}
    
    def copy_monthly_budgets(self, from_year: int, from_month: int, to_year: int, to_month: int, created_by: str = None) -> bool:
        """Copy budgets from one month to another"""
        try:
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get source budgets
                cursor.execute('''
                    SELECT category_id, budget_amount FROM monthly_budgets 
                    WHERE year = ? AND month = ?
                ''', (from_year, from_month))
                
                source_budgets = cursor.fetchall()
                
                if not source_budgets:
                    log_app(f"No budgets found to copy from {from_year}-{from_month:02d}")
                    return False
                
                # Copy each budget to the target month
                copied_count = 0
                for category_id, budget_amount in source_budgets:
                    # Check if budget already exists for target month
                    cursor.execute('''
                        SELECT id FROM monthly_budgets 
                        WHERE year = ? AND month = ? AND category_id = ?
                    ''', (to_year, to_month, category_id))
                    
                    existing = cursor.fetchone()
                    
                    if existing:
                        # Update existing budget
                        cursor.execute('''
                            UPDATE monthly_budgets 
                            SET budget_amount = ?, updated_date = CURRENT_TIMESTAMP 
                            WHERE year = ? AND month = ? AND category_id = ?
                        ''', (budget_amount, to_year, to_month, category_id))
                    else:
                        # Create new budget
                        cursor.execute('''
                            INSERT INTO monthly_budgets (year, month, category_id, budget_amount, created_by)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (to_year, to_month, category_id, budget_amount, created_by))
                    
                    copied_count += 1
                
                conn.commit()
                log_app(f"Copied {copied_count} budgets from {from_year}-{from_month:02d} to {to_year}-{to_month:02d}")
                log_user_action("copy_monthly_budgets", from_period=f"{from_year}-{from_month:02d}", 
                              to_period=f"{to_year}-{to_month:02d}", copied_count=copied_count)
                
                return True
                
        except Exception as e:
            log_error(e, f"Failed to copy budgets from {from_year}-{from_month} to {to_year}-{to_month}")
            return False
    
    def generate_budget_report(self, year: int, month: int) -> str:
        """Generate formatted budget report"""
        try:
            summary = self.get_budget_summary(year, month)
            
            if not summary:
                return "Unable to generate budget report"
            
            report_lines = [
                "=" * 60,
                f"         BUDGET REPORT - {year}-{month:02d}",
                "=" * 60,
                "",
                "BUDGET OVERVIEW:",
                "-" * 30,
                f"Total Budgeted:     UGX {summary['total_budgeted']:>12,.2f}",
                f"Total Spent:        UGX {summary['total_spent']:>12,.2f}",
                f"Remaining Budget:   UGX {summary['total_remaining']:>12,.2f}",
                f"Overall Usage:      {summary['overall_percentage']:>12.1f}%",
                "",
                "CATEGORY STATUS:",
                "-" * 30,
                f"Categories Over Budget:  {summary['categories_over_budget']}",
                f"Categories at Warning:   {summary['categories_at_warning']}",
                f"Categories On Track:     {summary['categories_on_track']}",
                ""
            ]
            
            # Add alerts section
            if summary['alerts']:
                report_lines.extend([
                    "🚨 BUDGET ALERTS:",
                    "-" * 30
                ])
                for alert in summary['alerts']:
                    report_lines.append(f"  {alert['message']}")
                report_lines.append("")
            
            # Add detailed breakdown
            report_lines.extend([
                "DETAILED BREAKDOWN:",
                "-" * 60,
                f"{'Category':<20} {'Budget':<12} {'Spent':<12} {'Remaining':<12} {'Status'}"
            ])
            report_lines.append("-" * 60)
            
            for cat in summary['budget_vs_actual']:
                if cat['budget_amount'] > 0:  # Only show categories with budgets
                    category_name = cat['category_name'][:19]
                    budget_str = f"UGX {cat['budget_amount']:,.0f}"
                    spent_str = f"UGX {cat['actual_amount']:,.0f}"
                    remaining_str = f"UGX {cat['remaining_budget']:,.0f}"
                    status_str = f"{cat['status_icon']} {cat['percentage_used']:.0f}%"
                    
                    report_lines.append(
                        f"{category_name:<20} {budget_str:<12} {spent_str:<12} {remaining_str:<12} {status_str}"
                    )
            
            report_lines.extend([
                "=" * 60,
                f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                "ABEMIGISHAZ Budget Management System",
                "=" * 60
            ])
            
            return "\n".join(report_lines)
            
        except Exception as e:
            log_error(e, f"Failed to generate budget report for {year}-{month}")
            return f"Error generating budget report: {str(e)}"
    
    def copy_budget_to_next_month(self, from_year: int, from_month: int, 
                                 to_year: int, to_month: int, created_by: str = None) -> bool:
        """Copy budget from one month to another"""
        try:
            source_budgets = self.get_monthly_budget(from_year, from_month)
            
            if not source_budgets:
                return False
            
            success_count = 0
            for budget in source_budgets:
                if self.set_monthly_budget(to_year, to_month, budget['category_id'], 
                                         budget['budget_amount'], created_by):
                    success_count += 1
            
            log_app(f"Copied {success_count} budgets from {from_year}-{from_month} to {to_year}-{to_month}")
            return success_count > 0
            
        except Exception as e:
            log_error(e, f"Failed to copy budget from {from_year}-{from_month} to {to_year}-{to_month}")
            return False
