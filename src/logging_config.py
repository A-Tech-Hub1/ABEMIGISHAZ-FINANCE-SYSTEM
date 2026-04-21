#!/usr/bin/env python3

import os
import logging
import logging.handlers
from datetime import datetime
from typing import Optional
import json

class ABEMIGISHAZLogger:
    """Comprehensive logging system for ABEMIGISHAZ Financial Management System"""
    
    def __init__(self, log_dir: str = "logs"):
        self.log_dir = log_dir
        self.ensure_log_directory()
        self._loggers = {}
        self.setup_loggers()
    
    def ensure_log_directory(self):
        """Ensure log directory exists"""
        if not os.path.exists(self.log_dir):
            os.makedirs(self.log_dir)
    
    def setup_loggers(self):
        """Set up different loggers for different purposes"""
        
        # Main application logger
        self.app_logger = self._create_logger(
            'abemigishaz.app',
            os.path.join(self.log_dir, 'app.log'),
            logging.INFO
        )
        
        # Security events logger
        self.security_logger = self._create_logger(
            'abemigishaz.security',
            os.path.join(self.log_dir, 'security.log'),
            logging.WARNING,
            separate_handler=True
        )
        
        # Financial transactions logger (audit trail)
        self.audit_logger = self._create_logger(
            'abemigishaz.audit',
            os.path.join(self.log_dir, 'audit.log'),
            logging.INFO,
            separate_handler=True
        )
        
        # Error logger
        self.error_logger = self._create_logger(
            'abemigishaz.error',
            os.path.join(self.log_dir, 'error.log'),
            logging.ERROR,
            separate_handler=True
        )
        
        # Database operations logger
        self.db_logger = self._create_logger(
            'abemigishaz.database',
            os.path.join(self.log_dir, 'database.log'),
            logging.INFO,
            separate_handler=True
        )
    
    def _create_logger(self, name: str, log_file: str, level: int, separate_handler: bool = False) -> logging.Logger:
        """Create a logger with rotating file handler"""
        
        logger = logging.getLogger(name)
        logger.setLevel(level)
        
        # Avoid duplicate handlers
        if logger.handlers:
            return logger
        
        # Create rotating file handler (10MB max, keep 5 backups)
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=10*1024*1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        
        # Create console handler for errors and warnings
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        
        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s | %(name)s | %(levelname)s | %(funcName)s:%(lineno)d | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        simple_formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        
        # Apply formatters
        file_handler.setFormatter(detailed_formatter)
        console_handler.setFormatter(simple_formatter)
        
        # Add handlers
        logger.addHandler(file_handler)
        if not separate_handler:  # Only add console handler to main app logger
            logger.addHandler(console_handler)
        
        return logger
    
    # Convenience methods for different types of logging
    
    def log_app_event(self, message: str, level: str = 'info', **kwargs):
        """Log general application events"""
        extra_info = f" | {json.dumps(kwargs)}" if kwargs else ""
        getattr(self.app_logger, level.lower())(f"{message}{extra_info}")
    
    def log_security_event(self, event_type: str, username: str = None, ip_address: str = None, 
                          success: bool = True, details: str = None):
        """Log security-related events"""
        event_data = {
            'event_type': event_type,
            'username': username,
            'ip_address': ip_address,
            'success': success,
            'timestamp': datetime.now().isoformat(),
            'details': details
        }
        
        level = 'info' if success else 'warning'
        self.security_logger.log(
            getattr(logging, level.upper()),
            f"SECURITY_EVENT | {json.dumps(event_data)}"
        )
    
    def log_financial_transaction(self, action: str, transaction_id: int = None, 
                                amount: float = None, transaction_type: str = None,
                                username: str = None, **kwargs):
        """Log financial transaction operations for audit trail"""
        audit_data = {
            'action': action,
            'transaction_id': transaction_id,
            'amount': amount,
            'transaction_type': transaction_type,
            'username': username,
            'timestamp': datetime.now().isoformat(),
            **kwargs
        }
        
        self.audit_logger.info(f"FINANCIAL_AUDIT | {json.dumps(audit_data)}")
    
    def log_database_operation(self, operation: str, table: str = None, 
                             record_id: int = None, details: str = None):
        """Log database operations"""
        db_data = {
            'operation': operation,
            'table': table,
            'record_id': record_id,
            'details': details,
            'timestamp': datetime.now().isoformat()
        }
        
        self.db_logger.info(f"DB_OPERATION | {json.dumps(db_data)}")
    
    def log_error(self, error: Exception, context: str = None, **kwargs):
        """Log errors with full context"""
        error_data = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'context': context,
            'timestamp': datetime.now().isoformat(),
            **kwargs
        }
        
        self.error_logger.error(f"ERROR | {json.dumps(error_data)}", exc_info=True)
    
    def log_user_action(self, action: str, username: str = None, **kwargs):
        """Log user actions for audit purposes"""
        action_data = {
            'action': action,
            'username': username,
            'timestamp': datetime.now().isoformat(),
            **kwargs
        }
        
        self.audit_logger.info(f"USER_ACTION | {json.dumps(action_data)}")
    
    def log_system_startup(self, component: str, version: str = None):
        """Log system component startup"""
        startup_data = {
            'component': component,
            'version': version,
            'timestamp': datetime.now().isoformat(),
            'startup': True
        }
        
        self.app_logger.info(f"SYSTEM_STARTUP | {json.dumps(startup_data)}")
    
    def log_system_shutdown(self, component: str):
        """Log system component shutdown"""
        shutdown_data = {
            'component': component,
            'timestamp': datetime.now().isoformat(),
            'shutdown': True
        }
        
        self.app_logger.info(f"SYSTEM_SHUTDOWN | {json.dumps(shutdown_data)}")
    
    def get_recent_logs(self, log_type: str = 'app', lines: int = 50) -> list:
        """Get recent log entries for monitoring"""
        log_files = {
            'app': 'app.log',
            'security': 'security.log',
            'audit': 'audit.log',
            'error': 'error.log',
            'database': 'database.log'
        }
        
        log_file = os.path.join(self.log_dir, log_files.get(log_type, 'app.log'))
        
        try:
            with open(log_file, 'r', encoding='utf-8') as f:
                return f.readlines()[-lines:]
        except FileNotFoundError:
            return []
        except Exception as e:
            self.log_error(e, f"Failed to read log file: {log_file}")
            return []

# Global logger instance
abemigishaz_logger = ABEMIGISHAZLogger()

# Convenience functions for easy access
def log_app(message: str, level: str = 'info', **kwargs):
    """Quick access to app logging"""
    abemigishaz_logger.log_app_event(message, level, **kwargs)

def log_security(event_type: str, username: str = None, ip_address: str = None, 
                success: bool = True, details: str = None):
    """Quick access to security logging"""
    abemigishaz_logger.log_security_event(event_type, username, ip_address, success, details)

def log_audit(action: str, transaction_id: int = None, amount: float = None, 
              transaction_type: str = None, username: str = None, **kwargs):
    """Quick access to audit logging"""
    abemigishaz_logger.log_financial_transaction(action, transaction_id, amount, 
                                               transaction_type, username, **kwargs)

def log_error(error: Exception, context: str = None, **kwargs):
    """Quick access to error logging"""
    abemigishaz_logger.log_error(error, context, **kwargs)

def log_user_action(action: str, username: str = None, **kwargs):
    """Quick access to user action logging"""
    abemigishaz_logger.log_user_action(action, username, **kwargs)
