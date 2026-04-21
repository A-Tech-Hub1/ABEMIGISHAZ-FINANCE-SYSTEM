import os
import sqlite3
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from database import Database

class ReportGenerator:
    def __init__(self):
        self.db = Database()
        self.reports_dir = "reports"
        self.ensure_reports_directory()
    
    def ensure_reports_directory(self):
        """Ensure reports directory exists"""
        if not os.path.exists(self.reports_dir):
            os.makedirs(self.reports_dir)
    
    def generate_summary_report(self, start_date: str = None, end_date: str = None) -> str:
        """Generate a comprehensive financial summary report"""
        summary = self.db.get_balance_summary(start_date, end_date)
        transactions = self.db.get_transactions(start_date, end_date)
        categories = self.get_category_breakdown(start_date, end_date)
        
        report = []
        report.append("ABEMIGISHAZ FINANCIAL SYSTEM - SUMMARY REPORT")
        report.append("="*60)
        report.append(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        if start_date or end_date:
            report.append(f"Period: {start_date or 'Beginning'} to {end_date or 'Present'}")
        else:
            report.append("Period: All Time")
        
        report.append("="*60)
        report.append("")
        
        # Financial Summary
        report.append("FINANCIAL SUMMARY")
        report.append("-"*30)
        report.append(f"Total Income:    ${summary['total_income']:>12,.2f}")
        report.append(f"Total Expenses:  ${summary['total_expense']:>12,.2f}")
        report.append("-"*30)
        
        balance_label = "Net Balance:" if summary['balance'] >= 0 else "Net Loss:"
        report.append(f"{balance_label}     ${abs(summary['balance']):>12,.2f}")
        report.append("")
        
        # Transaction Count
        report.append("TRANSACTION SUMMARY")
        report.append("-"*30)
        income_count = len([t for t in transactions if t['type'] == 'income'])
        expense_count = len([t for t in transactions if t['type'] == 'expense'])
        report.append(f"Income Transactions:  {income_count:>8}")
        report.append(f"Expense Transactions: {expense_count:>8}")
        report.append(f"Total Transactions:   {len(transactions):>8}")
        report.append("")
        
        # Category Breakdown
        if categories:
            report.append("CATEGORY BREAKDOWN")
            report.append("-"*50)
            report.append(f"{'Category':<20} {'Type':<8} {'Amount':<12} {'Count'}")
            report.append("-"*50)
            
            for cat in categories:
                cat_name = cat['category'][:19]  # Truncate long names
                cat_type = cat['type'].title()
                amount = f"${cat['total_amount']:,.2f}"
                count = cat['transaction_count']
                report.append(f"{cat_name:<20} {cat_type:<8} {amount:<12} {count}")
            report.append("")
        
        return "\n".join(report)
    
    def generate_monthly_report(self, year: int, month: int) -> str:
        """Generate monthly financial report"""
        start_date = f"{year}-{month:02d}-01"
        
        # Calculate last day of month
        if month == 12:
            next_month = datetime(year + 1, 1, 1)
        else:
            next_month = datetime(year, month + 1, 1)
        
        last_day = (next_month - timedelta(days=1)).strftime('%Y-%m-%d')
        
        month_name = datetime(year, month, 1).strftime('%B %Y')
        
        report = []
        report.append(f"ABEMIGISHAZ FINANCIAL SYSTEM - MONTHLY REPORT")
        report.append("="*60)
        report.append(f"Month: {month_name}")
        report.append(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("="*60)
        report.append("")
        
        # Get month's transactions
        transactions = self.db.get_transactions(start_date, last_day)
        summary = self.db.get_balance_summary(start_date, last_day)
        
        # Monthly Summary
        report.append("MONTHLY SUMMARY")
        report.append("-"*30)
        report.append(f"Total Income:    ${summary['total_income']:>12,.2f}")
        report.append(f"Total Expenses:  ${summary['total_expense']:>12,.2f}")
        report.append("-"*30)
        
        balance_label = "Net Savings:" if summary['balance'] >= 0 else "Net Loss:"
        report.append(f"{balance_label}     ${abs(summary['balance']):>12,.2f}")
        report.append("")
        
        # Daily breakdown
        report.append("DAILY BREAKDOWN")
        report.append("-"*40)
        daily_totals = self.get_daily_breakdown(start_date, last_day)
        
        if daily_totals:
            report.append(f"{'Date':<12} {'Income':<10} {'Expense':<10} {'Net'}")
            report.append("-"*40)
            
            for day_data in daily_totals[:10]:  # Show top 10 days
                date_str = day_data['date']
                income = f"${day_data['income']:.2f}" if day_data['income'] > 0 else "-"
                expense = f"${day_data['expense']:.2f}" if day_data['expense'] > 0 else "-"
                net = day_data['income'] - day_data['expense']
                net_str = f"${net:+.2f}"
                
                report.append(f"{date_str:<12} {income:<10} {expense:<10} {net_str}")
        
        return "\n".join(report)
    
    def generate_yearly_report(self, year: int) -> str:
        """Generate yearly financial report"""
        start_date = f"{year}-01-01"
        end_date = f"{year}-12-31"
        
        report = []
        report.append(f"ABEMIGISHAZ FINANCIAL SYSTEM - YEARLY REPORT")
        report.append("="*60)
        report.append(f"Year: {year}")
        report.append(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("="*60)
        report.append("")
        
        # Yearly summary
        summary = self.db.get_balance_summary(start_date, end_date)
        
        report.append("YEARLY SUMMARY")
        report.append("-"*30)
        report.append(f"Total Income:    ${summary['total_income']:>12,.2f}")
        report.append(f"Total Expenses:  ${summary['total_expense']:>12,.2f}")
        report.append("-"*30)
        
        balance_label = "Net Savings:" if summary['balance'] >= 0 else "Net Loss:"
        report.append(f"{balance_label}     ${abs(summary['balance']):>12,.2f}")
        report.append("")
        
        # Monthly breakdown
        report.append("MONTHLY BREAKDOWN")
        report.append("-"*50)
        report.append(f"{'Month':<12} {'Income':<12} {'Expense':<12} {'Net'}")
        report.append("-"*50)
        
        for month in range(1, 13):
            month_start = f"{year}-{month:02d}-01"
            if month == 12:
                month_end = f"{year}-12-31"
            else:
                next_month = datetime(year, month + 1, 1)
                month_end = (next_month - timedelta(days=1)).strftime('%Y-%m-%d')
            
            month_summary = self.db.get_balance_summary(month_start, month_end)
            month_name = datetime(year, month, 1).strftime('%b')
            
            income = f"${month_summary['total_income']:.2f}"
            expense = f"${month_summary['total_expense']:.2f}"
            net = month_summary['balance']
            net_str = f"${net:+.2f}"
            
            report.append(f"{month_name:<12} {income:<12} {expense:<12} {net_str}")
        
        return "\n".join(report)
    
    def get_category_breakdown(self, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get category-wise breakdown of transactions"""
        with self.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = '''
                SELECT 
                    c.name as category,
                    t.type,
                    SUM(t.amount) as total_amount,
                    COUNT(t.id) as transaction_count
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE 1=1
            '''
            params = []
            
            if start_date:
                query += ' AND t.date >= ?'
                params.append(start_date)
            
            if end_date:
                query += ' AND t.date <= ?'
                params.append(end_date)
            
            query += ' GROUP BY c.name, t.type ORDER BY total_amount DESC'
            
            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]
    
    def get_daily_breakdown(self, start_date: str, end_date: str) -> List[Dict]:
        """Get daily breakdown of income and expenses"""
        with self.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    date,
                    SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                    SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
                FROM transactions
                WHERE date >= ? AND date <= ?
                GROUP BY date
                ORDER BY date DESC
            ''', (start_date, end_date))
            
            return [dict(row) for row in cursor.fetchall()]
    
    def save_report(self, report_content: str, report_name: str) -> str:
        """Save report to file"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{report_name}_{timestamp}.txt"
        filepath = os.path.join(self.reports_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(report_content)
        
        return filepath
    
    def generate_and_save_summary_report(self, start_date: str = None, end_date: str = None) -> str:
        """Generate and save summary report"""
        report_content = self.generate_summary_report(start_date, end_date)
        return self.save_report(report_content, "summary_report")
    
    def generate_and_save_monthly_report(self, year: int, month: int) -> str:
        """Generate and save monthly report"""
        report_content = self.generate_monthly_report(year, month)
        month_name = datetime(year, month, 1).strftime('%B_%Y')
        return self.save_report(report_content, f"monthly_report_{month_name}")
    
    def generate_and_save_yearly_report(self, year: int) -> str:
        """Generate and save yearly report"""
        report_content = self.generate_yearly_report(year)
        return self.save_report(report_content, f"yearly_report_{year}")
    
    def get_top_expenses(self, limit: int = 10, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get top expenses by amount"""
        expenses = self.db.get_transactions(start_date, end_date, 'expense')
        
        # Sort by amount descending and limit
        expenses.sort(key=lambda x: x['amount'], reverse=True)
        return expenses[:limit]
    
    def get_top_income_sources(self, limit: int = 10, start_date: str = None, end_date: str = None) -> List[Dict]:
        """Get top income sources by amount"""
        income = self.db.get_transactions(start_date, end_date, 'income')
        
        # Sort by amount descending and limit
        income.sort(key=lambda x: x['amount'], reverse=True)
        return income[:limit]
