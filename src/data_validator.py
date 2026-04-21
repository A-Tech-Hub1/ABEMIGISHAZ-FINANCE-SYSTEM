#!/usr/bin/env python3

import re
import json
import sqlite3
from datetime import datetime, date
from decimal import Decimal, InvalidOperation
from typing import Any, Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum

from logging_config import log_app, log_error, log_security

class ValidationSeverity(Enum):
    INFO = "info"
    WARNING = "warning" 
    ERROR = "error"
    CRITICAL = "critical"

@dataclass
class ValidationResult:
    is_valid: bool
    severity: ValidationSeverity
    message: str
    field: str = ""
    sanitized_value: Any = None
    suggestions: List[str] = None
    
    def __post_init__(self):
        if self.suggestions is None:
            self.suggestions = []

class DataValidator:
    """Comprehensive data validation and sanitization system for ABEMIGISHAZ"""
    
    def __init__(self):
        self.currency_symbols = ['UGX', 'USD', 'EUR', 'GBP', '₹', '$', '€', '£']
        self.suspicious_patterns = [
            r'<script.*?>.*?</script>',  # Script injection
            r'javascript:',              # JavaScript protocol
            r'on\w+\s*=',               # Event handlers
            r'<iframe.*?>',             # Iframes
            r'DROP\s+TABLE',            # SQL injection
            r'DELETE\s+FROM',           # SQL injection
            r'UPDATE.*SET',             # SQL injection
            r'\.\./.*',                 # Directory traversal
        ]
        
        # Common financial categories for validation
        self.valid_categories = [
            'salary', 'business', 'investment', 'food', 'transport', 'healthcare',
            'entertainment', 'utilities', 'shopping', 'education', 'miscellaneous',
            'loan', 'rent', 'insurance', 'savings'
        ]
    
    def validate_amount(self, amount: Union[str, int, float], field_name: str = "amount", 
                       min_value: float = 0.01, max_value: float = 100000000) -> ValidationResult:
        """Validate monetary amounts with comprehensive checks"""
        
        if amount is None or amount == "":
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} is required and cannot be empty",
                field=field_name
            )
        
        # Convert string to float if needed
        sanitized_amount = amount
        if isinstance(amount, str):
            # Remove currency symbols and clean up
            sanitized_str = amount.strip()
            
            # Remove common currency symbols
            for symbol in self.currency_symbols:
                sanitized_str = sanitized_str.replace(symbol, '').strip()
            
            # Remove commas and spaces
            sanitized_str = sanitized_str.replace(',', '').replace(' ', '')
            
            # Check for negative sign
            is_negative = sanitized_str.startswith('-')
            if is_negative:
                sanitized_str = sanitized_str[1:]
            
            try:
                sanitized_amount = float(sanitized_str)
                if is_negative:
                    sanitized_amount = -sanitized_amount
            except ValueError:
                return ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    message=f"Invalid {field_name} format. Please enter a valid number.",
                    field=field_name,
                    suggestions=["Use only numbers and decimal points", "Example: 50000 or 50,000"]
                )
        
        # Validate numeric type
        if not isinstance(sanitized_amount, (int, float, Decimal)):
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} must be a numeric value",
                field=field_name
            )
        
        # Convert to Decimal for precise calculations
        try:
            decimal_amount = Decimal(str(sanitized_amount))
        except (InvalidOperation, ValueError):
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"Invalid {field_name} - cannot convert to decimal",
                field=field_name
            )
        
        # Check for reasonable range
        if decimal_amount < min_value:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} must be at least {min_value:,.2f}",
                field=field_name,
                suggestions=[f"Enter an amount of {min_value:,.2f} or higher"]
            )
        
        if decimal_amount > max_value:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.WARNING,
                message=f"{field_name} seems unusually high ({decimal_amount:,.2f}). Please confirm.",
                field=field_name,
                sanitized_value=float(decimal_amount),
                suggestions=["Double-check the amount", "Consider if this should be split into multiple transactions"]
            )
        
        # Check for suspicious amounts (too many decimal places)
        if decimal_amount.as_tuple().exponent < -2:
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.WARNING,
                message=f"{field_name} has more than 2 decimal places - will be rounded",
                field=field_name,
                sanitized_value=float(round(decimal_amount, 2)),
                suggestions=["Amounts are typically rounded to 2 decimal places"]
            )
        
        return ValidationResult(
            is_valid=True,
            severity=ValidationSeverity.INFO,
            message=f"Valid {field_name}",
            field=field_name,
            sanitized_value=float(decimal_amount)
        )
    
    def validate_description(self, description: str, field_name: str = "description", 
                           max_length: int = 500, min_length: int = 0) -> ValidationResult:
        """Validate and sanitize text descriptions"""
        
        if description is None:
            description = ""
        
        if not isinstance(description, str):
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} must be text",
                field=field_name
            )
        
        # Check for security threats
        description_lower = description.lower()
        for pattern in self.suspicious_patterns:
            if re.search(pattern, description_lower, re.IGNORECASE):
                log_security(f"Suspicious pattern detected in {field_name}: {pattern}")
                return ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.CRITICAL,
                    message=f"Invalid characters detected in {field_name}",
                    field=field_name,
                    suggestions=["Use only letters, numbers, and basic punctuation"]
                )
        
        # Basic sanitization
        sanitized_desc = description.strip()
        
        # Remove excessive whitespace
        sanitized_desc = re.sub(r'\s+', ' ', sanitized_desc)
        
        # Check length constraints
        if len(sanitized_desc) < min_length and min_length > 0:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} must be at least {min_length} characters long",
                field=field_name
            )
        
        if len(sanitized_desc) > max_length:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} cannot exceed {max_length} characters",
                field=field_name,
                sanitized_value=sanitized_desc[:max_length],
                suggestions=[f"Consider shortening to {max_length} characters or less"]
            )
        
        # Check for meaningful content
        if min_length == 0 and len(sanitized_desc) == 0:
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.INFO,
                message=f"Empty {field_name} (optional)",
                field=field_name,
                sanitized_value=sanitized_desc
            )
        
        # Check for only special characters or numbers
        if sanitized_desc and not re.search(r'[a-zA-Z]', sanitized_desc):
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.WARNING,
                message=f"{field_name} contains no letters - consider adding more detail",
                field=field_name,
                sanitized_value=sanitized_desc,
                suggestions=["Add descriptive text to help categorize this transaction"]
            )
        
        return ValidationResult(
            is_valid=True,
            severity=ValidationSeverity.INFO,
            message=f"Valid {field_name}",
            field=field_name,
            sanitized_value=sanitized_desc
        )
    
    def validate_date(self, date_input: Union[str, date, datetime], field_name: str = "date",
                     allow_future: bool = False, max_past_years: int = 10) -> ValidationResult:
        """Validate date inputs with flexible parsing"""
        
        if date_input is None or date_input == "":
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} is required",
                field=field_name
            )
        
        # Convert to date object
        parsed_date = None
        
        if isinstance(date_input, datetime):
            parsed_date = date_input.date()
        elif isinstance(date_input, date):
            parsed_date = date_input
        elif isinstance(date_input, str):
            # Try multiple date formats
            date_formats = [
                '%Y-%m-%d',    # 2025-01-15
                '%d/%m/%Y',    # 15/01/2025
                '%m/%d/%Y',    # 01/15/2025
                '%Y/%m/%d',    # 2025/01/15
                '%d-%m-%Y',    # 15-01-2025
                '%d.%m.%Y',    # 15.01.2025
                '%Y-%m-%d %H:%M:%S',  # With time
            ]
            
            date_str = date_input.strip()
            
            for fmt in date_formats:
                try:
                    parsed_date = datetime.strptime(date_str, fmt).date()
                    break
                except ValueError:
                    continue
            
            if parsed_date is None:
                return ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    message=f"Invalid {field_name} format",
                    field=field_name,
                    suggestions=[
                        "Use format: YYYY-MM-DD (e.g., 2025-01-15)",
                        "Or DD/MM/YYYY (e.g., 15/01/2025)"
                    ]
                )
        
        if parsed_date is None:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"Unable to parse {field_name}",
                field=field_name
            )
        
        # Validate date range
        today = date.today()
        
        # Check future dates
        if parsed_date > today and not allow_future:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} cannot be in the future",
                field=field_name,
                sanitized_value=today.isoformat(),
                suggestions=["Use today's date or an earlier date"]
            )
        
        # Check very old dates
        min_date = date(today.year - max_past_years, 1, 1)
        if parsed_date < min_date:
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.WARNING,
                message=f"{field_name} is more than {max_past_years} years old",
                field=field_name,
                sanitized_value=parsed_date.isoformat(),
                suggestions=["Verify this date is correct", "Consider if this is historical data"]
            )
        
        # Warn about weekend dates for business transactions
        if parsed_date.weekday() >= 5:  # Saturday = 5, Sunday = 6
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.INFO,
                message=f"{field_name} is on a weekend",
                field=field_name,
                sanitized_value=parsed_date.isoformat()
            )
        
        return ValidationResult(
            is_valid=True,
            severity=ValidationSeverity.INFO,
            message=f"Valid {field_name}",
            field=field_name,
            sanitized_value=parsed_date.isoformat()
        )
    
    def validate_category(self, category_input: Union[str, int], field_name: str = "category",
                         available_categories: List[Dict] = None) -> ValidationResult:
        """Validate category selection"""
        
        if category_input is None or category_input == "":
            return ValidationResult(
                is_valid=False,
                severity=ValidationSeverity.ERROR,
                message=f"{field_name} is required",
                field=field_name
            )
        
        # If numeric ID provided
        if isinstance(category_input, (int, str)) and str(category_input).isdigit():
            category_id = int(category_input)
            
            # Validate against available categories if provided
            if available_categories:
                valid_ids = [cat.get('id') for cat in available_categories]
                if category_id not in valid_ids:
                    return ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.ERROR,
                        message=f"Invalid {field_name} ID: {category_id}",
                        field=field_name,
                        suggestions=[f"Choose from available category IDs: {valid_ids}"]
                    )
            
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.INFO,
                message=f"Valid {field_name} ID",
                field=field_name,
                sanitized_value=category_id
            )
        
        # If string category name provided
        if isinstance(category_input, str):
            category_name = category_input.strip().lower()
            
            # Check against common categories
            if category_name in self.valid_categories:
                return ValidationResult(
                    is_valid=True,
                    severity=ValidationSeverity.INFO,
                    message=f"Valid {field_name} name",
                    field=field_name,
                    sanitized_value=category_name
                )
            
            # Suggest similar categories
            suggestions = []
            for valid_cat in self.valid_categories:
                if category_name in valid_cat or valid_cat in category_name:
                    suggestions.append(valid_cat)
            
            return ValidationResult(
                is_valid=True,
                severity=ValidationSeverity.WARNING,
                message=f"Unknown {field_name}: '{category_input}'",
                field=field_name,
                sanitized_value=category_input.strip(),
                suggestions=suggestions[:5] if suggestions else ["Check available categories"]
            )
        
        return ValidationResult(
            is_valid=False,
            severity=ValidationSeverity.ERROR,
            message=f"Invalid {field_name} format",
            field=field_name
        )
    
    def validate_transaction(self, transaction_data: Dict) -> List[ValidationResult]:
        """Validate a complete transaction with all fields"""
        
        results = []
        
        # Validate amount
        if 'amount' in transaction_data:
            amount_result = self.validate_amount(transaction_data['amount'])
            results.append(amount_result)
        
        # Validate description
        if 'description' in transaction_data:
            desc_result = self.validate_description(transaction_data['description'])
            results.append(desc_result)
        
        # Validate date
        if 'date' in transaction_data:
            date_result = self.validate_date(transaction_data['date'])
            results.append(date_result)
        
        # Validate category
        if 'category' in transaction_data or 'category_id' in transaction_data:
            category_input = transaction_data.get('category') or transaction_data.get('category_id')
            category_result = self.validate_category(category_input)
            results.append(category_result)
        
        # Validate transaction type
        if 'type' in transaction_data:
            transaction_type = transaction_data['type']
            if transaction_type not in ['income', 'expense']:
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    message="Transaction type must be 'income' or 'expense'",
                    field='type'
                ))
        
        # Cross-field validation
        self._validate_cross_fields(transaction_data, results)
        
        return results
    
    def _validate_cross_fields(self, transaction_data: Dict, results: List[ValidationResult]):
        """Validate relationships between fields"""
        
        # Check amount vs description consistency
        if 'amount' in transaction_data and 'description' in transaction_data:
            amount = transaction_data['amount']
            description = str(transaction_data['description']).lower()
            
            try:
                amount_value = float(amount)
                
                # Check for inconsistent large amounts with simple descriptions
                if amount_value > 100000 and len(description.strip()) < 10:
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.WARNING,
                        message="Large amount with brief description",
                        field='consistency',
                        suggestions=["Consider adding more detail for large transactions"]
                    ))
                
                # Check for small amounts with overly detailed descriptions
                if amount_value < 1000 and len(description.strip()) > 100:
                    results.append(ValidationResult(
                        is_valid=True,
                        severity=ValidationSeverity.INFO,
                        message="Small amount with detailed description",
                        field='consistency'
                    ))
            
            except (ValueError, TypeError):
                pass  # Amount validation will catch this
    
    def sanitize_for_database(self, value: Any, field_type: str = "text") -> Any:
        """Sanitize values before database insertion"""
        
        if value is None:
            return None
        
        if field_type == "text":
            if not isinstance(value, str):
                value = str(value)
            
            # Remove potential SQL injection characters
            sanitized = value.replace("'", "''")  # Escape single quotes
            sanitized = re.sub(r'[^\w\s\-.,!?@#$%&*()+=:;/]', '', sanitized)
            return sanitized.strip()
        
        elif field_type == "amount":
            try:
                return round(float(value), 2)
            except (ValueError, TypeError):
                return 0.0
        
        elif field_type == "date":
            if isinstance(value, str):
                try:
                    return datetime.strptime(value, '%Y-%m-%d').date()
                except ValueError:
                    return date.today()
            return value
        
        elif field_type == "integer":
            try:
                return int(value)
            except (ValueError, TypeError):
                return 0
        
        return value
    
    def generate_validation_report(self, results: List[ValidationResult]) -> Dict:
        """Generate a comprehensive validation report"""
        
        report = {
            'overall_valid': all(r.is_valid for r in results),
            'error_count': sum(1 for r in results if r.severity == ValidationSeverity.ERROR),
            'warning_count': sum(1 for r in results if r.severity == ValidationSeverity.WARNING),
            'critical_count': sum(1 for r in results if r.severity == ValidationSeverity.CRITICAL),
            'results': [],
            'suggestions': []
        }
        
        for result in results:
            report['results'].append({
                'field': result.field,
                'is_valid': result.is_valid,
                'severity': result.severity.value,
                'message': result.message,
                'sanitized_value': result.sanitized_value
            })
            
            if result.suggestions:
                report['suggestions'].extend(result.suggestions)
        
        # Remove duplicate suggestions
        report['suggestions'] = list(set(report['suggestions']))
        
        return report
    
    def validate_budget_data(self, budget_data: Dict) -> List[ValidationResult]:
        """Validate budget-specific data"""
        
        results = []
        
        # Validate budget amount
        if 'budget_amount' in budget_data:
            budget_result = self.validate_amount(
                budget_data['budget_amount'], 
                'budget_amount',
                min_value=100,  # Minimum budget
                max_value=10000000  # Maximum budget
            )
            results.append(budget_result)
        
        # Validate year and month
        if 'year' in budget_data:
            year = budget_data['year']
            try:
                year_int = int(year)
                current_year = datetime.now().year
                if year_int < current_year - 5 or year_int > current_year + 5:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.WARNING,
                        message=f"Year {year_int} seems unusual",
                        field='year',
                        suggestions=["Verify the year is correct"]
                    ))
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    message="Invalid year format",
                    field='year'
                ))
        
        if 'month' in budget_data:
            month = budget_data['month']
            try:
                month_int = int(month)
                if month_int < 1 or month_int > 12:
                    results.append(ValidationResult(
                        is_valid=False,
                        severity=ValidationSeverity.ERROR,
                        message="Month must be between 1 and 12",
                        field='month'
                    ))
            except (ValueError, TypeError):
                results.append(ValidationResult(
                    is_valid=False,
                    severity=ValidationSeverity.ERROR,
                    message="Invalid month format",
                    field='month'
                ))
        
        return results
