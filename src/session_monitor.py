#!/usr/bin/env python3

"""
Session Monitoring and Analytics for ABEMIGISHAZ

This module provides monitoring and analytics capabilities for session management,
helping administrators understand usage patterns and optimize timeout values.
"""

import os
import sqlite3
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from logging_config import log_app, log_user_action
from secure_config import secure_config

@dataclass
class SessionMetrics:
    """Data class for session metrics"""
    total_sessions: int
    active_sessions: int
    expired_sessions: int
    timeout_sessions: int
    average_duration: float
    peak_concurrent_users: int
    most_active_hours: List[int]
    user_activity_patterns: Dict[str, Any]

class SessionMonitor:
    """
    Session monitoring and analytics system
    """
    
    def __init__(self, log_db_path: str = "logs/session_analytics.db"):
        """
        Initialize session monitor
        
        Args:
            log_db_path: Path to session analytics database
        """
        self.log_db_path = log_db_path
        self.ensure_analytics_database()
        
    def ensure_analytics_database(self):
        """Create analytics database tables if they don't exist"""
        try:
            os.makedirs(os.path.dirname(self.log_db_path), exist_ok=True)
            
            with sqlite3.connect(self.log_db_path) as conn:
                cursor = conn.cursor()
                
                # Session events table
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS session_events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        username TEXT NOT NULL,
                        event_type TEXT NOT NULL,  -- login, logout, timeout, extend, warning
                        timestamp DATETIME NOT NULL,
                        session_duration INTEGER,  -- in seconds
                        ip_address TEXT,
                        user_agent TEXT,
                        timeout_minutes INTEGER,
                        extensions_used INTEGER DEFAULT 0,
                        details TEXT  -- JSON string with additional details
                    )
                """)
                
                # Daily session statistics
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS daily_session_stats (
                        date DATE PRIMARY KEY,
                        total_logins INTEGER DEFAULT 0,
                        total_timeouts INTEGER DEFAULT 0,
                        total_extensions INTEGER DEFAULT 0,
                        unique_users INTEGER DEFAULT 0,
                        avg_session_duration REAL DEFAULT 0,
                        peak_concurrent_users INTEGER DEFAULT 0
                    )
                """)
                
                # User session patterns
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS user_session_patterns (
                        username TEXT,
                        date DATE,
                        login_count INTEGER DEFAULT 0,
                        total_session_time INTEGER DEFAULT 0,
                        timeout_count INTEGER DEFAULT 0,
                        extension_count INTEGER DEFAULT 0,
                        last_activity DATETIME,
                        PRIMARY KEY (username, date)
                    )
                """)
                
                # Create indexes for better performance
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_events_timestamp ON session_events(timestamp)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_events_username ON session_events(username)")
                cursor.execute("CREATE INDEX IF NOT EXISTS idx_session_events_type ON session_events(event_type)")
                
                conn.commit()
                
        except Exception as e:
            print(f"Error creating analytics database: {e}")
    
    def log_session_event(self, username: str, event_type: str, **kwargs):
        """
        Log a session event for analytics
        
        Args:
            username: Username of the user
            event_type: Type of event (login, logout, timeout, extend, warning)
            **kwargs: Additional event details
        """
        try:
            with sqlite3.connect(self.log_db_path) as conn:
                cursor = conn.cursor()
                
                details = {k: v for k, v in kwargs.items() if k not in 
                          ['session_duration', 'ip_address', 'user_agent', 'timeout_minutes', 'extensions_used']}
                
                cursor.execute("""
                    INSERT INTO session_events (
                        username, event_type, timestamp, session_duration, 
                        ip_address, user_agent, timeout_minutes, extensions_used, details
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    username,
                    event_type,
                    datetime.now().isoformat(),
                    kwargs.get('session_duration'),
                    kwargs.get('ip_address'),
                    kwargs.get('user_agent'),
                    kwargs.get('timeout_minutes'),
                    kwargs.get('extensions_used', 0),
                    json.dumps(details) if details else None
                ))
                
                conn.commit()
                
                # Update daily statistics
                self._update_daily_stats(username, event_type, kwargs.get('session_duration', 0))
                
        except Exception as e:
            print(f"Error logging session event: {e}")
    
    def _update_daily_stats(self, username: str, event_type: str, session_duration: int = 0):
        """Update daily session statistics"""
        try:
            today = datetime.now().date()
            
            with sqlite3.connect(self.log_db_path) as conn:
                cursor = conn.cursor()
                
                # Get or create today's stats
                cursor.execute("""
                    INSERT OR IGNORE INTO daily_session_stats (date) VALUES (?)
                """, (today,))
                
                # Update stats based on event type
                if event_type == 'login':
                    cursor.execute("""
                        UPDATE daily_session_stats 
                        SET total_logins = total_logins + 1
                        WHERE date = ?
                    """, (today,))
                    
                elif event_type == 'timeout':
                    cursor.execute("""
                        UPDATE daily_session_stats 
                        SET total_timeouts = total_timeouts + 1
                        WHERE date = ?
                    """, (today,))
                    
                elif event_type == 'extend':
                    cursor.execute("""
                        UPDATE daily_session_stats 
                        SET total_extensions = total_extensions + 1
                        WHERE date = ?
                    """, (today,))
                
                # Update user patterns
                cursor.execute("""
                    INSERT OR REPLACE INTO user_session_patterns (
                        username, date, login_count, total_session_time, 
                        timeout_count, extension_count, last_activity
                    ) VALUES (
                        ?, ?, 
                        COALESCE((SELECT login_count FROM user_session_patterns WHERE username = ? AND date = ?), 0) + 
                            CASE WHEN ? = 'login' THEN 1 ELSE 0 END,
                        COALESCE((SELECT total_session_time FROM user_session_patterns WHERE username = ? AND date = ?), 0) + ?,
                        COALESCE((SELECT timeout_count FROM user_session_patterns WHERE username = ? AND date = ?), 0) + 
                            CASE WHEN ? = 'timeout' THEN 1 ELSE 0 END,
                        COALESCE((SELECT extension_count FROM user_session_patterns WHERE username = ? AND date = ?), 0) + 
                            CASE WHEN ? = 'extend' THEN 1 ELSE 0 END,
                        ?
                    )
                """, (
                    username, today, username, today, event_type,
                    username, today, session_duration,
                    username, today, event_type,
                    username, today, event_type,
                    datetime.now().isoformat()
                ))
                
                conn.commit()
                
        except Exception as e:
            print(f"Error updating daily stats: {e}")
    
    def get_session_analytics(self, days: int = 30) -> SessionMetrics:
        """
        Get comprehensive session analytics
        
        Args:
            days: Number of days to analyze (default 30)
            
        Returns:
            SessionMetrics object with analytics data
        """
        try:
            start_date = (datetime.now() - timedelta(days=days)).date()
            
            with sqlite3.connect(self.log_db_path) as conn:
                cursor = conn.cursor()
                
                # Get basic session counts
                cursor.execute("""
                    SELECT 
                        COUNT(CASE WHEN event_type = 'login' THEN 1 END) as total_sessions,
                        COUNT(CASE WHEN event_type = 'timeout' THEN 1 END) as timeout_sessions,
                        COUNT(CASE WHEN event_type = 'logout' THEN 1 END) as normal_logouts
                    FROM session_events 
                    WHERE DATE(timestamp) >= ?
                """, (start_date,))
                
                session_counts = cursor.fetchone()
                total_sessions = session_counts[0] if session_counts else 0
                timeout_sessions = session_counts[1] if session_counts else 0
                
                # Get average session duration
                cursor.execute("""
                    SELECT AVG(session_duration) 
                    FROM session_events 
                    WHERE event_type IN ('logout', 'timeout') 
                    AND session_duration IS NOT NULL
                    AND DATE(timestamp) >= ?
                """, (start_date,))
                
                avg_duration_result = cursor.fetchone()
                avg_duration = avg_duration_result[0] if avg_duration_result and avg_duration_result[0] else 0
                
                # Get peak concurrent users (approximation)
                cursor.execute("""
                    SELECT MAX(total_logins) as peak_logins
                    FROM daily_session_stats
                    WHERE date >= ?
                """, (start_date,))
                
                peak_result = cursor.fetchone()
                peak_concurrent = peak_result[0] if peak_result and peak_result[0] else 0
                
                # Get most active hours
                cursor.execute("""
                    SELECT 
                        CAST(strftime('%H', timestamp) AS INTEGER) as hour,
                        COUNT(*) as activity_count
                    FROM session_events 
                    WHERE DATE(timestamp) >= ?
                    GROUP BY hour
                    ORDER BY activity_count DESC
                    LIMIT 5
                """, (start_date,))
                
                active_hours = [row[0] for row in cursor.fetchall()]
                
                # Get user activity patterns
                cursor.execute("""
                    SELECT 
                        username,
                        SUM(login_count) as total_logins,
                        SUM(total_session_time) as total_time,
                        SUM(timeout_count) as total_timeouts,
                        SUM(extension_count) as total_extensions,
                        MAX(last_activity) as last_seen
                    FROM user_session_patterns
                    WHERE date >= ?
                    GROUP BY username
                    ORDER BY total_logins DESC
                """, (start_date,))
                
                user_patterns = {}
                for row in cursor.fetchall():
                    user_patterns[row[0]] = {
                        'total_logins': row[1],
                        'total_session_time': row[2],
                        'total_timeouts': row[3],
                        'total_extensions': row[4],
                        'last_seen': row[5],
                        'avg_session_time': row[2] / row[1] if row[1] > 0 else 0
                    }
                
                return SessionMetrics(
                    total_sessions=total_sessions,
                    active_sessions=0,  # Would need real-time tracking
                    expired_sessions=timeout_sessions,
                    timeout_sessions=timeout_sessions,
                    average_duration=avg_duration,
                    peak_concurrent_users=peak_concurrent,
                    most_active_hours=active_hours,
                    user_activity_patterns=user_patterns
                )
                
        except Exception as e:
            print(f"Error getting session analytics: {e}")
            return SessionMetrics(
                total_sessions=0,
                active_sessions=0,
                expired_sessions=0,
                timeout_sessions=0,
                average_duration=0,
                peak_concurrent_users=0,
                most_active_hours=[],
                user_activity_patterns={}
            )
    
    def get_timeout_optimization_report(self) -> Dict[str, Any]:
        """
        Generate recommendations for timeout optimization
        
        Returns:
            Dictionary with optimization recommendations
        """
        try:
            analytics = self.get_session_analytics(30)  # Last 30 days
            
            recommendations = []
            
            # Analyze timeout patterns
            timeout_rate = (analytics.timeout_sessions / analytics.total_sessions * 100) if analytics.total_sessions > 0 else 0
            
            if timeout_rate > 30:
                recommendations.append({
                    'type': 'high_timeout_rate',
                    'message': f'High timeout rate ({timeout_rate:.1f}%). Consider increasing session timeout.',
                    'priority': 'high'
                })
            elif timeout_rate < 5:
                recommendations.append({
                    'type': 'low_timeout_rate',
                    'message': f'Very low timeout rate ({timeout_rate:.1f}%). Session timeout might be too long.',
                    'priority': 'low'
                })
            
            # Analyze session durations
            if analytics.average_duration > 0:
                avg_minutes = analytics.average_duration / 60
                
                if avg_minutes > 120:  # 2 hours
                    recommendations.append({
                        'type': 'long_sessions',
                        'message': f'Average session duration is {avg_minutes:.0f} minutes. Consider longer timeouts or session extension features.',
                        'priority': 'medium'
                    })
                elif avg_minutes < 15:
                    recommendations.append({
                        'type': 'short_sessions',
                        'message': f'Average session duration is {avg_minutes:.0f} minutes. Current timeout might be appropriate.',
                        'priority': 'info'
                    })
            
            # Analyze user patterns
            heavy_users = [u for u, p in analytics.user_activity_patterns.items() if p['total_logins'] > 20]
            if heavy_users:
                recommendations.append({
                    'type': 'heavy_users',
                    'message': f'{len(heavy_users)} users have >20 sessions. Consider user-specific timeout settings.',
                    'priority': 'medium'
                })
            
            # Peak hour analysis
            if analytics.most_active_hours:
                peak_hour = analytics.most_active_hours[0]
                recommendations.append({
                    'type': 'peak_hours',
                    'message': f'Peak activity at {peak_hour:02d}:00. Monitor session load during this time.',
                    'priority': 'info'
                })
            
            return {
                'analysis_period': '30 days',
                'total_sessions_analyzed': analytics.total_sessions,
                'timeout_rate_percent': round(timeout_rate, 2),
                'average_session_minutes': round(analytics.average_duration / 60, 2) if analytics.average_duration > 0 else 0,
                'peak_concurrent_users': analytics.peak_concurrent_users,
                'recommendations': recommendations,
                'user_patterns_summary': {
                    'total_unique_users': len(analytics.user_activity_patterns),
                    'most_active_user': max(analytics.user_activity_patterns.items(), 
                                          key=lambda x: x[1]['total_logins'])[0] if analytics.user_activity_patterns else None,
                    'users_with_timeouts': len([u for u, p in analytics.user_activity_patterns.items() if p['total_timeouts'] > 0])
                }
            }
            
        except Exception as e:
            print(f"Error generating timeout optimization report: {e}")
            return {
                'error': str(e),
                'recommendations': []
            }
    
    def export_session_report(self, format: str = 'json', days: int = 30) -> Optional[str]:
        """
        Export session analytics report
        
        Args:
            format: Export format ('json', 'csv')
            days: Number of days to include in report
            
        Returns:
            Path to exported file or None if failed
        """
        try:
            analytics = self.get_session_analytics(days)
            optimization_report = self.get_timeout_optimization_report()
            
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            if format.lower() == 'json':
                export_data = {
                    'export_info': {
                        'generated_at': datetime.now().isoformat(),
                        'analysis_period_days': days,
                        'system': 'ABEMIGISHAZ Session Analytics'
                    },
                    'session_metrics': {
                        'total_sessions': analytics.total_sessions,
                        'timeout_sessions': analytics.timeout_sessions,
                        'average_duration_seconds': analytics.average_duration,
                        'average_duration_minutes': analytics.average_duration / 60 if analytics.average_duration > 0 else 0,
                        'peak_concurrent_users': analytics.peak_concurrent_users,
                        'most_active_hours': analytics.most_active_hours
                    },
                    'user_patterns': analytics.user_activity_patterns,
                    'optimization_report': optimization_report
                }
                
                filename = f'session_analytics_{timestamp}.json'
                filepath = os.path.join('logs', filename)
                
                with open(filepath, 'w') as f:
                    json.dump(export_data, f, indent=2, default=str)
                
                return filepath
                
            elif format.lower() == 'csv':
                import csv
                from io import StringIO
                
                output = StringIO()
                
                # Write header
                output.write(f"# ABEMIGISHAZ Session Analytics Report\n")
                output.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                output.write(f"# Analysis Period: {days} days\n\n")
                
                # Session metrics
                output.write("## Session Metrics\n")
                output.write("Metric,Value\n")
                output.write(f"Total Sessions,{analytics.total_sessions}\n")
                output.write(f"Timeout Sessions,{analytics.timeout_sessions}\n")
                output.write(f"Average Duration (minutes),{analytics.average_duration / 60:.2f}\n")
                output.write(f"Peak Concurrent Users,{analytics.peak_concurrent_users}\n")
                output.write(f"Most Active Hours,\"{','.join(map(str, analytics.most_active_hours))}\"\n")
                output.write("\n")
                
                # User patterns
                output.write("## User Activity Patterns\n")
                output.write("Username,Total Logins,Total Session Time,Timeouts,Extensions,Average Session Time\n")
                for username, patterns in analytics.user_activity_patterns.items():
                    output.write(f"{username},{patterns['total_logins']},{patterns['total_session_time']},"
                               f"{patterns['total_timeouts']},{patterns['total_extensions']},"
                               f"{patterns['avg_session_time']:.2f}\n")
                output.write("\n")
                
                # Recommendations
                output.write("## Optimization Recommendations\n")
                output.write("Priority,Type,Message\n")
                for rec in optimization_report.get('recommendations', []):
                    output.write(f"{rec['priority']},{rec['type']},\"{rec['message']}\"\n")
                
                filename = f'session_analytics_{timestamp}.csv'
                filepath = os.path.join('logs', filename)
                
                with open(filepath, 'w') as f:
                    f.write(output.getvalue())
                
                output.close()
                return filepath
            
        except Exception as e:
            print(f"Error exporting session report: {e}")
            return None
    
    def cleanup_old_analytics(self, days_to_keep: int = 90):
        """
        Clean up old analytics data
        
        Args:
            days_to_keep: Number of days of data to keep
        """
        try:
            cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).date()
            
            with sqlite3.connect(self.log_db_path) as conn:
                cursor = conn.cursor()
                
                # Clean up old session events
                cursor.execute("""
                    DELETE FROM session_events 
                    WHERE DATE(timestamp) < ?
                """, (cutoff_date,))
                
                # Clean up old daily stats
                cursor.execute("""
                    DELETE FROM daily_session_stats 
                    WHERE date < ?
                """, (cutoff_date,))
                
                # Clean up old user patterns
                cursor.execute("""
                    DELETE FROM user_session_patterns 
                    WHERE date < ?
                """, (cutoff_date,))
                
                conn.commit()
                
                log_app(f"Session analytics cleanup completed", "info", 
                       cutoff_date=cutoff_date.isoformat(),
                       days_kept=days_to_keep)
                
        except Exception as e:
            print(f"Error cleaning up analytics data: {e}")

# Global session monitor instance
session_monitor = SessionMonitor()

def main():
    """Demo of session monitoring capabilities"""
    print("ABEMIGISHAZ Session Monitoring and Analytics")
    print("=" * 50)
    
    # Get current analytics
    analytics = session_monitor.get_session_analytics(30)
    
    print(f"\n📊 Session Analytics (Last 30 Days)")
    print(f"Total Sessions: {analytics.total_sessions}")
    print(f"Timeout Sessions: {analytics.timeout_sessions}")
    if analytics.total_sessions > 0:
        print(f"Timeout Rate: {analytics.timeout_sessions / analytics.total_sessions * 100:.1f}%")
    print(f"Average Duration: {analytics.average_duration / 60:.1f} minutes")
    print(f"Peak Concurrent Users: {analytics.peak_concurrent_users}")
    print(f"Most Active Hours: {analytics.most_active_hours}")
    
    # Get optimization report
    optimization = session_monitor.get_timeout_optimization_report()
    
    print(f"\n🔧 Optimization Recommendations:")
    for rec in optimization.get('recommendations', []):
        priority_icon = {'high': '🔴', 'medium': '🟡', 'low': '🟢', 'info': 'ℹ️'}.get(rec['priority'], '•')
        print(f"{priority_icon} {rec['message']}")
    
    # User patterns
    print(f"\n👥 User Activity Summary:")
    patterns = analytics.user_activity_patterns
    if patterns:
        print(f"Total Users: {len(patterns)}")
        most_active = max(patterns.items(), key=lambda x: x[1]['total_logins'])
        print(f"Most Active User: {most_active[0]} ({most_active[1]['total_logins']} logins)")
        
        users_with_timeouts = [u for u, p in patterns.items() if p['total_timeouts'] > 0]
        print(f"Users with Timeouts: {len(users_with_timeouts)}")
    else:
        print("No user activity data available")
    
    # Export example
    print(f"\n📤 Exporting analytics report...")
    json_file = session_monitor.export_session_report('json', 30)
    if json_file:
        print(f"✓ JSON report exported: {json_file}")
    
    csv_file = session_monitor.export_session_report('csv', 30)
    if csv_file:
        print(f"✓ CSV report exported: {csv_file}")

if __name__ == "__main__":
    main()
