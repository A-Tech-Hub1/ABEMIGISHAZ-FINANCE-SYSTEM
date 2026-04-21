#!/usr/bin/env python3

import sys
import os
import sqlite3
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
import sqlite3

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from transaction_manager import TransactionManager
from receipt_printer import ReceiptPrinter
from report_generator import ReportGenerator
from budget_manager import BudgetManager
from auth import AuthManager, UserRole, Permission
from secure_config import secure_config
from session_manager import SessionManager
from logging_config import log_app, log_security, log_error, log_user_action
from backup_manager import backup_manager
from qr_code_manager import qr_code_manager

app = Flask(__name__)
# Use secure configuration for secret key
app.secret_key = secure_config.get_secret_key()

# Configure session cookies - improved for better session handling
# Extended session lifetime for better user experience - 7 days persistent sessions
app.config['SESSION_COOKIE_MAX_AGE'] = int(timedelta(days=7).total_seconds())  # 7 days persistent cookie
app.config['SESSION_COOKIE_HTTPONLY'] = True  # Prevent JavaScript access for security
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # CSRF protection
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)  # For permanent sessions

# Make sessions permanent by default for better user experience
app.config['SESSION_PERMANENT'] = False

# Get configuration from secure config
web_config = secure_config.get_web_config()
security_config = secure_config.get_security_config()
session_config = secure_config.get_dynamic_session_config()

# Authentication configuration
SESSION_TIMEOUT = session_config['default_timeout_minutes']
WEB_SESSION_TIMEOUT = session_config['web_regular_timeout_minutes']
BCRYPT_COST_FACTOR = web_config['bcrypt_cost_factor']

# Initialize system components
transaction_manager = TransactionManager()
receipt_printer = ReceiptPrinter()
report_generator = ReportGenerator()
budget_manager = BudgetManager()
auth_manager = AuthManager(config_file="config/auth.json", cost_factor=BCRYPT_COST_FACTOR)

# Log system startup with session config info
print(f"🔧 Session Configuration Loaded:")
print(f"   - Default Timeout: {SESSION_TIMEOUT} minutes")
print(f"   - Web Regular Timeout: {WEB_SESSION_TIMEOUT} minutes ({WEB_SESSION_TIMEOUT/60:.1f} hours)")
print(f"   - Cookie Max Age: {app.config.get('SESSION_COOKIE_MAX_AGE')} seconds ({app.config.get('SESSION_COOKIE_MAX_AGE', 0)/86400:.1f} days)")
print(f"   - Permanent Session Lifetime: {app.config.get('PERMANENT_SESSION_LIFETIME')}")
log_app("ABEMIGISHAZ web interface starting", "info", version="1.0")

# Authentication helpers
def login_required(f):
    """Decorator to require login for protected routes"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not is_authenticated():
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def permission_required(permission: Permission):
    """Decorator to require specific permission for routes"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not is_authenticated():
                return redirect(url_for('login'))
            
            username = session.get('username')
            if not username or not auth_manager.user_has_permission(username, permission):
                flash('You do not have permission to access this page.', 'error')
                return redirect(url_for('dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def get_current_user():
    """Get current user information from session"""
    if not is_authenticated():
        return None
    
    return {
        'username': session.get('username'),
        'user_id': session.get('user_id'),
        'role': session.get('user_role'),
        'full_name': session.get('user_full_name', '')
    }

def is_authenticated():
    """Check if user is authenticated and session is valid"""
    # Debug session state (reduced logging for better performance)
    # print(f"DEBUG: Session keys: {list(session.keys())}")
    # print(f"DEBUG: logged_in in session: {'logged_in' in session}")
    # print(f"DEBUG: session.permanent: {session.permanent}")
    
    if 'logged_in' not in session or not session.get('logged_in', False):
        # print("DEBUG: No logged_in key in session or logged_in is False, returning False")
        return False
    
    # Check session timeout based on last activity, not login time
    if 'last_activity' in session:
        last_activity = datetime.fromisoformat(session['last_activity'])
        # Since all sessions are now permanent (7-day default), use WEB_SESSION_TIMEOUT
        # which is now set to 7 days (10080 minutes)
        timeout_minutes = WEB_SESSION_TIMEOUT
        
        time_since_activity = datetime.now() - last_activity
        # print(f"DEBUG: Time since last activity: {time_since_activity.total_seconds()} seconds")
        # print(f"DEBUG: Timeout minutes: {timeout_minutes}")
        
        if time_since_activity > timedelta(minutes=timeout_minutes):
            print("DEBUG: Session expired, clearing session")
            session.clear()
            return False
        
        # Update last activity time for continued session
        session['last_activity'] = datetime.now().isoformat()
        # print("DEBUG: Updated last activity time")
    else:
        # print("DEBUG: No last_activity in session")
        # Initialize last_activity if missing
        session['last_activity'] = datetime.now().isoformat()
    
    # logged_in_value = session.get('logged_in', False)
    # print(f"DEBUG: Returning logged_in value: {logged_in_value}")
    return True  # If we get here, user is authenticated

def verify_user_login(username, password):
    """Verify user login and return user info if successful"""
    return auth_manager.authenticate_user_with_info(username, password)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page with multi-user support with enhanced security logging"""
    # If already logged in, redirect to dashboard
    if is_authenticated():
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        remember_me = request.form.get('remember_me') == 'on'
        client_ip = request.environ.get('HTTP_X_FORWARDED_FOR', request.environ.get('REMOTE_ADDR', 'unknown'))
        
        try:
            # Check if fields are provided
            if not username or not password:
                log_security('login_attempt', username=username, ip_address=client_ip, 
                           success=False, details='Missing username or password')
                flash('Please enter both username and password.', 'error')
                return render_template('login.html')
            
            # Authenticate user
            user_info = verify_user_login(username, password)
            
            if user_info:
                # Successful login
                log_security('login_success', username=username, ip_address=client_ip, 
                           success=True, details='User authenticated successfully')
                
                # Store user information in session
                session['logged_in'] = True
                session['username'] = username
                session['user_id'] = user_info['id']
                session['user_role'] = user_info['role']
                session['user_full_name'] = user_info['full_name']
                session['login_time'] = datetime.now().isoformat()
                session['last_activity'] = datetime.now().isoformat()
                
                # Configure session persistence - now default to 7 days for better user experience
                # Users stay logged in for 7 days regardless of remember_me checkbox
                session.permanent = True  # Always make sessions permanent (7 days)
                
                log_user_action('user_login', username=username, ip_address=client_ip, remember_me=remember_me)
                flash(f'Welcome back, {user_info.get("full_name") or username}!', 'success')
                
                # Redirect to next page if specified, otherwise dashboard
                next_page = request.args.get('next')
                return redirect(next_page) if next_page else redirect(url_for('dashboard'))
            else:
                # Failed login
                log_security('login_failure', username=username, ip_address=client_ip, 
                           success=False, details='Invalid credentials provided')
                flash('Invalid username or password. Please try again.', 'error')
                
        except Exception as e:
            # Log any unexpected errors during login
            log_error(e, 'Login process error', username=username, ip_address=client_ip)
            flash('An error occurred during login. Please try again.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('login'))

@app.route('/change_password', methods=['GET', 'POST'])
@login_required
def change_password():
    """Change current user's password"""
    current_user = get_current_user()
    username = current_user['username']
    
    if request.method == 'POST':
        current_password = request.form.get('current_password', '')
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validate inputs
        if not current_password or not new_password or not confirm_password:
            flash('All fields are required.', 'error')
            return render_template('change_password.html', current_user=current_user)
        
        if new_password != confirm_password:
            flash('New passwords do not match.', 'error')
            return render_template('change_password.html', current_user=current_user)
        
        # Use secure password validation
        is_valid, validation_message = secure_config.validate_password_strength(new_password)
        if not is_valid:
            flash(validation_message, 'error')
            return render_template('change_password.html', current_user=current_user)
        
        # Change password using bcrypt
        if auth_manager.change_password(username, current_password, new_password):
            flash('Password changed successfully! Please login again.', 'success')
            session.clear()  # Force re-login with new password
            return redirect(url_for('login'))
        else:
            flash('Current password is incorrect.', 'error')
    
    return render_template('change_password.html', current_user=current_user)

@app.route('/security_info')
@permission_required(Permission.VIEW_SECURITY_INFO)
def security_info():
    """Display security configuration information"""
    strength_info = auth_manager.get_password_strength_info()
    return render_template('security_info.html', security=strength_info)

@app.route('/api/session_status')
@login_required
def api_session_status():
    """API endpoint to get current session status and warning info"""
    try:
        if 'last_activity' not in session:
            return jsonify({
                'valid': False,
                'error': 'No session activity data'
            })
        
        last_activity = datetime.fromisoformat(session['last_activity'])
        
        # Use the correct timeout based on session type
        # Since all sessions are now permanent (7-day default), use WEB_SESSION_TIMEOUT
        if session.permanent:
            timeout_minutes = WEB_SESSION_TIMEOUT  # Now 7 days (10080 minutes)
        else:
            timeout_minutes = WEB_SESSION_TIMEOUT  # Fallback, but shouldn't be used
        
        warning_minutes = session_config.get('warning_before_expiry_minutes', 5)
        grace_minutes = session_config.get('grace_period_minutes', 2)
        
        time_since_activity = datetime.now() - last_activity
        timeout_delta = timedelta(minutes=timeout_minutes)
        warning_delta = timedelta(minutes=warning_minutes)
        grace_delta = timedelta(minutes=grace_minutes)
        
        time_until_timeout = timeout_delta - time_since_activity
        
        # Check if session has expired beyond grace period
        if time_since_activity > timeout_delta + grace_delta:
            session.clear()
            return jsonify({
                'valid': False,
                'expired': True,
                'reason': 'Session expired'
            })
        
        # Check if in grace period
        in_grace_period = time_since_activity > timeout_delta
        
        # Check if warning should be shown
        show_warning = time_until_timeout <= warning_delta and time_until_timeout > timedelta(0)
        
        return jsonify({
            'valid': True,
            'show_warning': show_warning,
            'in_grace_period': in_grace_period,
            'minutes_remaining': max(0, int(time_until_timeout.total_seconds() / 60)),
            'seconds_remaining': max(0, int(time_until_timeout.total_seconds())),
            'timeout_minutes': timeout_minutes,
            'warning_minutes': warning_minutes,
            'grace_minutes': grace_minutes,
            'session_type': 'permanent' if session.permanent else 'temporary',
            'can_extend': session_config.get('allow_extension', True)
        })
        
    except Exception as e:
        return jsonify({'valid': False, 'error': str(e)})

@app.route('/api/extend_session', methods=['POST'])
@login_required
def api_extend_session():
    """API endpoint to extend current session"""
    try:
        # Check if extensions are allowed
        if not session_config.get('allow_extension', True):
            return jsonify({
                'success': False,
                'error': 'Session extensions are not allowed'
            })
        
        # Update last activity to extend session
        session['last_activity'] = datetime.now().isoformat()
        
        # Get updated timeout info
        if session.permanent:
            timeout_minutes = SESSION_TIMEOUT
        else:
            timeout_minutes = WEB_SESSION_TIMEOUT
        
        # Log the extension
        current_user = get_current_user()
        if current_user:
            log_user_action('session_extended', username=current_user['username'],
                           timeout_minutes=timeout_minutes)
        
        return jsonify({
            'success': True,
            'new_timeout_minutes': timeout_minutes,
            'message': f'Session extended by {timeout_minutes} minutes'
        })
        
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/session_config')
@permission_required(Permission.MANAGE_USERS)
def session_configuration():
    """Session configuration management page (Admin only)"""
    current_user = get_current_user()
    current_config = session_config
    
    return render_template('session_config.html', 
                         current_user=current_user,
                         session_config=current_config)

@app.route('/api/update_session_config', methods=['POST'])
@permission_required(Permission.MANAGE_USERS)
def api_update_session_config():
    """API endpoint to update session configuration (Admin only)"""
    try:
        config_updates = {}
        
        # Get form data
        if 'default_timeout_minutes' in request.form:
            config_updates['default_timeout_minutes'] = int(request.form['default_timeout_minutes'])
        
        if 'web_regular_timeout_minutes' in request.form:
            config_updates['web_regular_timeout_minutes'] = int(request.form['web_regular_timeout_minutes'])
        
        if 'warning_before_expiry_minutes' in request.form:
            config_updates['warning_before_expiry_minutes'] = int(request.form['warning_before_expiry_minutes'])
        
        if 'grace_period_minutes' in request.form:
            config_updates['grace_period_minutes'] = int(request.form['grace_period_minutes'])
        
        if 'max_extension_count' in request.form:
            config_updates['max_extension_count'] = int(request.form['max_extension_count'])
        
        if 'allow_extension' in request.form:
            config_updates['allow_extension'] = request.form['allow_extension'] == 'true'
        
        # Validate the configuration
        if any(v < 1 for v in config_updates.values() if isinstance(v, int)):
            return jsonify({
                'success': False,
                'error': 'Timeout values must be at least 1 minute'
            })
        
        # Update configuration
        success = secure_config.update_session_config(config_updates)
        
        if success:
            current_user = get_current_user()
            log_user_action('session_config_updated', username=current_user['username'],
                           updates=list(config_updates.keys()))
            
            return jsonify({
                'success': True,
                'message': 'Session configuration updated successfully',
                'updates': config_updates
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to update session configuration'
            })
            
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

# ============ USER MANAGEMENT ROUTES ============

@app.route('/users')
@permission_required(Permission.VIEW_USERS)
def manage_users():
    """User management page"""
    users = auth_manager.get_all_users()
    current_user = get_current_user()
    
    return render_template('manage_users.html', 
                         users=users,
                         current_user=current_user,
                         roles=list(UserRole))

@app.route('/users/create', methods=['GET', 'POST'])
@permission_required(Permission.MANAGE_USERS)
def create_user():
    """Create new user"""
    current_user = get_current_user()
    
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        role_str = request.form.get('role', '')
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        
        # Validate inputs
        if not username or not password or not role_str:
            flash('Username, password, and role are required.', 'error')
            return render_template('create_user.html', roles=list(UserRole), current_user=current_user)
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('create_user.html', roles=list(UserRole), current_user=current_user)
        
        # Use secure password validation
        is_valid, validation_message = secure_config.validate_password_strength(password)
        if not is_valid:
            flash(validation_message, 'error')
            return render_template('create_user.html', roles=list(UserRole), current_user=current_user)
        
        # Validate role
        try:
            role = UserRole(role_str)
        except ValueError:
            flash('Invalid role selected.', 'error')
            return render_template('create_user.html', roles=list(UserRole), current_user=current_user)
        
        # Create user
        success = auth_manager.create_user(
            username=username,
            password=password,
            role=role,
            full_name=full_name,
            email=email,
            created_by=current_user['username']
        )
        
        if success:
            flash(f'User "{username}" created successfully with {role.value.upper()} role!', 'success')
            return redirect(url_for('manage_users'))
        else:
            flash('Failed to create user. Username may already exist.', 'error')
    
    return render_template('create_user.html', roles=list(UserRole), current_user=current_user)

@app.route('/users/<username>/edit', methods=['GET', 'POST'])
@permission_required(Permission.MANAGE_USERS)
def edit_user(username):
    """Edit user details and role"""
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        flash('User not found.', 'error')
        return redirect(url_for('manage_users'))
    
    current_user = get_current_user()
    
    if request.method == 'POST':
        new_role_str = request.form.get('role', '')
        new_full_name = request.form.get('full_name', '').strip()
        is_active = request.form.get('is_active') == '1'
        
        # Validate role
        try:
            new_role = UserRole(new_role_str)
        except ValueError:
            flash('Invalid role selected.', 'error')
            return render_template('edit_user.html', user_info=user_info, roles=list(UserRole), current_user=current_user)
        
        # Update user details
        updates_made = []
        
        # Update role if changed
        if new_role.value != user_info['role']:
            if auth_manager.update_user_role(username, new_role):
                updates_made.append(f"role to {new_role.value.upper()}")
            else:
                flash('Failed to update user role.', 'error')
                return render_template('edit_user.html', user_info=user_info, roles=list(UserRole), current_user=current_user)
        
        # Update full name if changed
        if new_full_name != (user_info.get('full_name') or ''):
            if auth_manager.update_user_details(username, full_name=new_full_name):
                updates_made.append("full name")
            else:
                flash('Failed to update user full name.', 'error')
        
        # Update active status if changed (except for admin)
        if username != 'admin' and is_active != user_info['is_active']:
            if is_active:
                if auth_manager.activate_user(username):
                    updates_made.append("activated user")
                else:
                    flash('Failed to activate user.', 'error')
            else:
                if auth_manager.deactivate_user(username):
                    updates_made.append("deactivated user")
                else:
                    flash('Failed to deactivate user.', 'error')
        
        # Provide feedback
        if updates_made:
            flash(f'User "{username}" updated: {', '.join(updates_made)}!', 'success')
        else:
            flash('No changes were made.', 'info')
        
        return redirect(url_for('manage_users'))
    
    return render_template('edit_user.html', user_info=user_info, roles=list(UserRole), current_user=current_user)

@app.route('/users/<username>/toggle_status', methods=['POST'])
@permission_required(Permission.MANAGE_USERS)
def toggle_user_status(username):
    """Activate or deactivate a user"""
    if username == 'admin':
        flash('Cannot deactivate the admin user.', 'error')
        return redirect(url_for('manage_users'))
    
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        flash('User not found.', 'error')
        return redirect(url_for('manage_users'))
    
    if user_info['is_active']:
        success = auth_manager.deactivate_user(username)
        action = 'deactivated'
    else:
        success = auth_manager.activate_user(username)
        action = 'activated'
    
    if success:
        flash(f'User "{username}" {action} successfully!', 'success')
    else:
        flash(f'Failed to {action[:-1]} user.', 'error')
    
    return redirect(url_for('manage_users'))

@app.route('/users/<username>/reset_password', methods=['GET', 'POST'])
@permission_required(Permission.RESET_USER_PASSWORD)
def reset_user_password(username):
    """Reset a user's password"""
    user_info = auth_manager.get_user_info(username)
    if not user_info:
        flash('User not found.', 'error')
        return redirect(url_for('manage_users'))
    
    current_user = get_current_user()
    
    if request.method == 'POST':
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        # Validate inputs
        if not new_password or not confirm_password:
            flash('Both password fields are required.', 'error')
            return render_template('reset_user_password.html', user_info=user_info, current_user=current_user)
        
        if new_password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('reset_user_password.html', user_info=user_info, current_user=current_user)
        
        # Use secure password validation
        is_valid, validation_message = secure_config.validate_password_strength(new_password)
        if not is_valid:
            flash(validation_message, 'error')
            return render_template('reset_user_password.html', user_info=user_info, current_user=current_user)
        
        # Reset password
        if auth_manager.reset_user_password(username, new_password):
            flash(f'Password reset successfully for "{username}". User must login with new password.', 'success')
            return redirect(url_for('manage_users'))
        else:
            flash('Failed to reset password.', 'error')
    
    return render_template('reset_user_password.html', user_info=user_info, current_user=current_user)

@app.route('/')
@login_required
def dashboard():
    """Dashboard home page"""
    try:
        # Get summary data
        summary = transaction_manager.get_balance_summary()
        recent_transactions = transaction_manager.get_all_transactions()[:5]  # Last 5 transactions
        
        # Get monthly data for current month
        now = datetime.now()
        monthly_summary = transaction_manager.get_monthly_summary(now.year, now.month)
        
        return render_template('dashboard.html', 
                             summary=summary, 
                             recent_transactions=recent_transactions,
                             monthly_summary=monthly_summary,
                             current_month=now.strftime('%B %Y'))
    except Exception as e:
        flash(f"Error loading dashboard: {e}", 'error')
        return render_template('dashboard.html', 
                             summary={'total_income': 0, 'total_expense': 0, 'balance': 0},
                             recent_transactions=[],
                             monthly_summary={'total_income': 0, 'total_expense': 0, 'balance': 0},
                             current_month=datetime.now().strftime('%B %Y'))

@app.route('/add_transaction', methods=['GET', 'POST'])
@permission_required(Permission.ADD_TRANSACTION)
def add_transaction():
    """Add new income or expense transaction"""
    if request.method == 'POST':
        try:
            transaction_type = request.form['type']
            amount = float(request.form['amount'])
            category_id = int(request.form['category_id'])
            description = request.form.get('description', '')
            date_str = request.form.get('date')
            
            if not date_str:
                date_str = datetime.now().strftime('%Y-%m-%d')
            
            if transaction_type == 'income':
                income_source_id = request.form.get('income_source_id')
                income_source_id = int(income_source_id) if income_source_id else None
                transaction = transaction_manager.add_income(amount, category_id, description, date_str, income_source_id)
            else:
                transaction = transaction_manager.add_expense(amount, category_id, description, date_str)
            
            flash(f'{transaction_type.title()} of UGX {amount:,.0f} added successfully! Receipt: {transaction["receipt_number"]}', 'success')
            return redirect(url_for('dashboard'))
            
        except Exception as e:
            flash(f'Error adding transaction: {e}', 'error')
    
    # Get categories and income sources for the form
    income_categories = transaction_manager.get_categories('income')
    expense_categories = transaction_manager.get_categories('expense')
    
    # Get income sources from the database
    income_sources = []
    try:
        with transaction_manager.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT id, name, is_debt FROM income_sources ORDER BY name')
            income_sources = [{'id': row[0], 'name': row[1], 'is_debt': row[2]} for row in cursor.fetchall()]
    except Exception as e:
        print(f"Error fetching income sources: {e}")
    
    return render_template('add_transaction.html',
                         income_categories=income_categories,
                         expense_categories=expense_categories,
                         income_sources=income_sources)

@app.route('/transactions')
@permission_required(Permission.VIEW_TRANSACTIONS)
def view_transactions():
    """View all transactions with filters"""
    # Get filter parameters and handle empty strings
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    transaction_type = request.args.get('type')
    search_term = request.args.get('search')
    
    # DEBUG: Print raw parameters
    print(f"\n=== TRANSACTION FILTER DEBUG ===")
    print(f"Raw parameters from request:")
    print(f"  start_date: '{start_date}' (type: {type(start_date)})")
    print(f"  end_date: '{end_date}' (type: {type(end_date)})")
    print(f"  transaction_type: '{transaction_type}' (type: {type(transaction_type)})")
    print(f"  search_term: '{search_term}' (type: {type(search_term)})")
    
    # Convert empty strings to None for proper filtering
    if start_date == '':
        start_date = None
    if end_date == '':
        end_date = None
    if transaction_type == '':
        transaction_type = None
    if search_term == '':
        search_term = None
        
    print(f"After conversion to None:")
    print(f"  start_date: {start_date}")
    print(f"  end_date: {end_date}")
    print(f"  transaction_type: {transaction_type}")
    print(f"  search_term: {search_term}")
    
    try:
        if search_term:
            print(f"Using search_transactions with: '{search_term}', {start_date}, {end_date}")
            transactions = transaction_manager.search_transactions(search_term, start_date, end_date)
            method_used = "search_transactions"
        else:
            # Use the correct method name from TransactionManager
            if transaction_type == 'income':
                print(f"Using get_income_transactions with: {start_date}, {end_date}")
                transactions = transaction_manager.get_income_transactions(start_date, end_date)
                method_used = "get_income_transactions"
            elif transaction_type == 'expense':
                print(f"Using get_expense_transactions with: {start_date}, {end_date}")
                transactions = transaction_manager.get_expense_transactions(start_date, end_date)
                method_used = "get_expense_transactions"
            else:
                print(f"Using get_all_transactions with: {start_date}, {end_date}")
                transactions = transaction_manager.get_all_transactions(start_date, end_date)
                method_used = "get_all_transactions"
        
        print(f"Method used: {method_used}")
        print(f"Results returned: {len(transactions) if transactions else 0} transactions")
        if transactions:
            print(f"First few results:")
            for i, txn in enumerate(transactions[:3]):
                print(f"  {i+1}. ID:{txn.get('id')}, Type:{txn.get('type')}, Date:{txn.get('date')}, Amount:{txn.get('amount')}")
        else:
            print(f"❌ NO TRANSACTIONS RETURNED - This is the web app issue!")
        
        # Get categories for filter dropdown
        categories = transaction_manager.get_categories()
        
        return render_template('transactions.html',
                             transactions=transactions,
                             categories=categories,
                             filters={
                                 'start_date': request.args.get('start_date', ''),  # Preserve original form values
                                 'end_date': request.args.get('end_date', ''),
                                 'type': request.args.get('type', ''),
                                 'search': request.args.get('search', '')
                             })
    except Exception as e:
        flash(f'Error loading transactions: {e}', 'error')
        return render_template('transactions.html', 
                             transactions=[], 
                             categories=[],
                             filters={
                                 'start_date': start_date,
                                 'end_date': end_date,
                                 'type': transaction_type,
                                 'search': search_term
                             })

@app.route('/reports')
@permission_required(Permission.VIEW_REPORTS)
def reports():
    """Reports dashboard"""
    # Get current date info for quick reports
    now = datetime.now()
    last_month = now.replace(day=1) - timedelta(days=1)
    
    return render_template('reports.html',
                         current_year=now.year,
                         current_month=now.month,
                         last_month_year=last_month.year,
                         last_month_month=last_month.month)

@app.route('/generate_report', methods=['POST'])
@permission_required(Permission.GENERATE_REPORTS)
def generate_report():
    """Generate specific report"""
    try:
        report_type = request.form['report_type']
        
        if report_type == 'summary':
            start_date = request.form.get('start_date') or None
            end_date = request.form.get('end_date') or None
            report_content = report_generator.generate_summary_report(start_date, end_date)
            
        elif report_type == 'monthly':
            year = int(request.form['year'])
            month = int(request.form['month'])
            report_content = report_generator.generate_monthly_report(year, month)
            
        elif report_type == 'yearly':
            year = int(request.form['year'])
            report_content = report_generator.generate_yearly_report(year)
        
        else:
            flash('Invalid report type', 'error')
            return redirect(url_for('reports'))
        
        # Save report and show it
        report_path = report_generator.save_report(report_content, f"{report_type}_report")
        
        return render_template('report_view.html', 
                             report_content=report_content,
                             report_type=report_type.title(),
                             report_path=os.path.basename(report_path))
        
    except Exception as e:
        flash(f'Error generating report: {e}', 'error')
        return redirect(url_for('reports'))


@app.route('/print_receipt/<int:transaction_id>')
@login_required
def print_receipt(transaction_id):
    """Save and download receipt"""
    try:
        receipt_path = receipt_printer.save_receipt(transaction_id)
        flash(f'Receipt saved to: {os.path.basename(receipt_path)}', 'success')
        return redirect(url_for('view_receipt', transaction_id=transaction_id))
    except Exception as e:
        flash(f'Error printing receipt: {e}', 'error')
        return redirect(url_for('view_transactions'))

@app.route('/delete_transaction/<int:transaction_id>', methods=['POST'])
@permission_required(Permission.DELETE_TRANSACTION)
def delete_transaction(transaction_id):
    """Delete a transaction"""
    try:
        if transaction_manager.delete_transaction(transaction_id):
            flash('Transaction deleted successfully!', 'success')
        else:
            flash('Error deleting transaction', 'error')
    except Exception as e:
        flash(f'Error deleting transaction: {e}', 'error')
    
    return redirect(url_for('view_transactions'))

@app.route('/api/balance_summary')
@login_required
def api_balance_summary():
    """API endpoint for balance summary (for AJAX calls)"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        summary = transaction_manager.get_balance_summary(start_date, end_date)
        return jsonify(summary)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/category_breakdown')
@login_required
def api_category_breakdown():
    """API endpoint for category breakdown (for charts)"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        transaction_type = request.args.get('type')
        categories = report_generator.get_category_breakdown(start_date, end_date)
        
        # Filter by type if specified
        if transaction_type:
            categories = [cat for cat in categories if cat['type'] == transaction_type]
        
        return jsonify(categories)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/monthly_trends')
@login_required
def api_monthly_trends():
    """API endpoint for monthly income/expense trends (for line charts)"""
    try:
        months = request.args.get('months', 12, type=int)  # Default to 12 months
        
        with transaction_manager.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get monthly data for the last N months
            cursor.execute('''
                SELECT 
                    strftime('%Y-%m', date) as month,
                    SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                    SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
                FROM transactions 
                WHERE date >= date('now', '-{} months')
                GROUP BY strftime('%Y-%m', date)
                ORDER BY month
            '''.format(months))
            
            results = cursor.fetchall()
            
            data = {
                'labels': [row[0] for row in results],
                'income': [float(row[1]) for row in results],
                'expenses': [float(row[2]) for row in results],
                'net': [float(row[1]) - float(row[2]) for row in results]
            }
            
            return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/spending_pattern')
@login_required
def api_spending_pattern():
    """API endpoint for daily/weekly spending patterns"""
    try:
        pattern_type = request.args.get('type', 'weekly')  # weekly or daily
        days = request.args.get('days', 30, type=int)  # Default to 30 days
        
        with transaction_manager.db.get_connection() as conn:
            cursor = conn.cursor()
            
            if pattern_type == 'weekly':
                # Weekly spending pattern (Sunday = 0, Monday = 1, etc.)
                cursor.execute('''
                    SELECT 
                        strftime('%w', date) as day_of_week,
                        CASE strftime('%w', date)
                            WHEN '0' THEN 'Sunday'
                            WHEN '1' THEN 'Monday'
                            WHEN '2' THEN 'Tuesday'
                            WHEN '3' THEN 'Wednesday'
                            WHEN '4' THEN 'Thursday'
                            WHEN '5' THEN 'Friday'
                            WHEN '6' THEN 'Saturday'
                        END as day_name,
                        AVG(amount) as avg_amount,
                        COUNT(*) as transaction_count
                    FROM transactions 
                    WHERE type = 'expense' AND date >= date('now', '-{} days')
                    GROUP BY strftime('%w', date)
                    ORDER BY day_of_week
                '''.format(days))
            else:
                # Daily spending for last N days
                cursor.execute('''
                    SELECT 
                        date,
                        SUM(amount) as total_amount,
                        COUNT(*) as transaction_count
                    FROM transactions 
                    WHERE type = 'expense' AND date >= date('now', '-{} days')
                    GROUP BY date
                    ORDER BY date
                '''.format(days))
            
            results = cursor.fetchall()
            
            if pattern_type == 'weekly':
                data = {
                    'labels': [row[1] for row in results],  # Day names
                    'amounts': [float(row[2]) for row in results],  # Average amounts
                    'counts': [int(row[3]) for row in results]  # Transaction counts
                }
            else:
                data = {
                    'labels': [row[0] for row in results],  # Dates
                    'amounts': [float(row[1]) for row in results],  # Total amounts
                    'counts': [int(row[2]) for row in results]  # Transaction counts
                }
            
            return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/financial_health')
@login_required
def api_financial_health():
    """API endpoint for financial health indicators"""
    try:
        with transaction_manager.db.get_connection() as conn:
            cursor = conn.cursor()
            
            # Get data for the last 6 months
            cursor.execute('''
                SELECT 
                    strftime('%Y-%m', date) as month,
                    SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                    SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
                FROM transactions 
                WHERE date >= date('now', '-6 months')
                GROUP BY strftime('%Y-%m', date)
                ORDER BY month DESC
                LIMIT 6
            ''')
            
            monthly_data = cursor.fetchall()
            
            if not monthly_data:
                return jsonify({
                    'savings_rate': 0,
                    'expense_ratio': 0,
                    'trend': 'neutral',
                    'health_score': 50
                })
            
            # Calculate metrics
            total_income = sum(row[1] for row in monthly_data)
            total_expenses = sum(row[2] for row in monthly_data)
            
            savings_rate = ((total_income - total_expenses) / total_income * 100) if total_income > 0 else 0
            expense_ratio = (total_expenses / total_income * 100) if total_income > 0 else 0
            
            # Calculate trend (comparing first 3 months vs last 3 months)
            if len(monthly_data) >= 6:
                recent_net = sum(row[1] - row[2] for row in monthly_data[:3])  # Last 3 months
                older_net = sum(row[1] - row[2] for row in monthly_data[3:6])  # Previous 3 months
                
                if recent_net > older_net:
                    trend = 'improving'
                elif recent_net < older_net:
                    trend = 'declining'
                else:
                    trend = 'stable'
            else:
                trend = 'neutral'
            
            # Calculate health score (0-100)
            health_score = max(0, min(100, savings_rate + 50))  # Base 50, +/- savings rate
            
            return jsonify({
                'savings_rate': round(savings_rate, 2),
                'expense_ratio': round(expense_ratio, 2),
                'trend': trend,
                'health_score': round(health_score, 0),
                'monthly_data': [
                    {
                        'month': row[0],
                        'income': float(row[1]),
                        'expense': float(row[2]),
                        'net': float(row[1] - row[2])
                    } for row in monthly_data
                ]
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analytics')
@permission_required(Permission.VIEW_REPORTS)
def analytics_dashboard():
    """Advanced analytics dashboard with charts"""
    return render_template('analytics.html')

@app.route('/export/analytics-data')
@permission_required(Permission.GENERATE_REPORTS)
def export_analytics_data():
    """Export analytics data in CSV format"""
    try:
        import csv
        from io import StringIO
        import json
        from datetime import datetime
        
        # Get all analytics data
        financial_health = None
        monthly_trends = None
        category_breakdown = None
        
        # Fetch financial health data
        try:
            with transaction_manager.db.get_connection() as conn:
                cursor = conn.cursor()
                
                # Get data for the last 6 months for health calculation
                cursor.execute('''
                    SELECT 
                        strftime('%Y-%m', date) as month,
                        SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                        SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
                    FROM transactions 
                    WHERE date >= date('now', '-6 months')
                    GROUP BY strftime('%Y-%m', date)
                    ORDER BY month DESC
                    LIMIT 6
                ''')
                
                monthly_health_data = cursor.fetchall()
                
                if monthly_health_data:
                    total_income = sum(row[1] for row in monthly_health_data)
                    total_expenses = sum(row[2] for row in monthly_health_data)
                    
                    savings_rate = ((total_income - total_expenses) / total_income * 100) if total_income > 0 else 0
                    expense_ratio = (total_expenses / total_income * 100) if total_income > 0 else 0
                    health_score = max(0, min(100, savings_rate + 50))
                    
                    financial_health = {
                        'savings_rate': round(savings_rate, 2),
                        'expense_ratio': round(expense_ratio, 2),
                        'health_score': round(health_score, 0)
                    }
                
                # Get monthly trends for last 12 months
                cursor.execute('''
                    SELECT 
                        strftime('%Y-%m', date) as month,
                        SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END) as income,
                        SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END) as expense
                    FROM transactions 
                    WHERE date >= date('now', '-12 months')
                    GROUP BY strftime('%Y-%m', date)
                    ORDER BY month
                ''')
                
                trend_results = cursor.fetchall()
                monthly_trends = [
                    {
                        'month': row[0],
                        'income': float(row[1]),
                        'expense': float(row[2]),
                        'net': float(row[1] - row[2])
                    } for row in trend_results
                ]
        
        except Exception as e:
            print(f"Error fetching analytics data: {e}")
        
        # Get category breakdown
        try:
            category_breakdown = report_generator.get_category_breakdown()
        except Exception as e:
            print(f"Error fetching category data: {e}")
            category_breakdown = []
        
        # Create CSV content
        output = StringIO()
        
        # Write export header
        output.write(f"# ABEMIGISHAZ Analytics Export\n")
        output.write(f"# Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        output.write(f"# Export Type: Complete Analytics Data\n\n")
        
        # Write financial health data
        if financial_health:
            output.write("## Financial Health Metrics\n")
            output.write("Metric,Value\n")
            output.write(f"Savings Rate,{financial_health['savings_rate']}%\n")
            output.write(f"Expense Ratio,{financial_health['expense_ratio']}%\n")
            output.write(f"Health Score,{financial_health['health_score']}/100\n\n")
        
        # Write monthly trends
        if monthly_trends:
            output.write("## Monthly Trends (Last 12 Months)\n")
            output.write("Month,Income,Expenses,Net Income\n")
            for trend in monthly_trends:
                output.write(f"{trend['month']},{trend['income']:.2f},{trend['expense']:.2f},{trend['net']:.2f}\n")
            output.write("\n")
        
        # Write category breakdown
        if category_breakdown:
            output.write("## Category Breakdown\n")
            output.write("Category,Type,Total Amount,Transaction Count\n")
            for cat in category_breakdown:
                output.write(f"{cat['category']},{cat['type']},{cat['total_amount']:.2f},{cat['transaction_count']}\n")
            output.write("\n")
        
        # Get all transactions for detailed export
        try:
            all_transactions = transaction_manager.get_all_transactions()
            if all_transactions:
                output.write("## All Transactions\n")
                output.write("Date,Type,Category,Amount,Description,Receipt Number\n")
                for txn in all_transactions:
                    category = txn.get('category_name', 'N/A')
                    description = (txn.get('description', '') or '').replace(',', ';')  # Replace commas to preserve CSV format
                    output.write(f"{txn['date']},{txn['type']},{category},{txn['amount']:.2f},{description},{txn.get('receipt_number', 'N/A')}\n")
        except Exception as e:
            output.write(f"# Error fetching transactions: {e}\n")
        
        csv_content = output.getvalue()
        output.close()
        
        # Log the export
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        log_user_action('export_analytics_data', username=username, export_type='csv')
        
        # Create response
        from flask import Response
        filename = f"abemigishaz_analytics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename={filename}',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )
    
    except Exception as e:
        log_error(e, "Analytics data export failed")
        flash(f'Error exporting analytics data: {e}', 'error')
        return redirect(url_for('analytics_dashboard'))

@app.route('/export/transactions-excel')
@permission_required(Permission.GENERATE_REPORTS)
def export_transactions_excel():
    """Export transactions to Excel format"""
    try:
        # This is a placeholder for Excel export functionality
        # For now, we'll create a CSV that can be opened in Excel
        import csv
        from io import StringIO
        from datetime import datetime
        
        output = StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([
            'Transaction ID', 'Date', 'Type', 'Category', 'Amount', 
            'Description', 'Receipt Number', 'Created Date'
        ])
        
        # Get all transactions
        transactions = transaction_manager.get_all_transactions()
        
        for txn in transactions:
            writer.writerow([
                txn.get('id', ''),
                txn.get('date', ''),
                txn.get('type', ''),
                txn.get('category_name', 'N/A'),
                txn.get('amount', 0),
                txn.get('description', ''),
                txn.get('receipt_number', ''),
                txn.get('created_date', '')
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        # Log the export
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        log_user_action('export_transactions_excel', username=username, export_type='csv')
        
        # Create response
        from flask import Response
        filename = f"abemigishaz_transactions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        
        return Response(
            csv_content,
            mimetype='text/csv',
            headers={
                'Content-Disposition': f'attachment; filename={filename}',
                'Content-Type': 'text/csv; charset=utf-8'
            }
        )
    
    except Exception as e:
        log_error(e, "Excel export failed")
        flash(f'Error exporting to Excel format: {e}', 'error')
        return redirect(url_for('analytics_dashboard'))

@app.route('/export/financial-summary')
@permission_required(Permission.GENERATE_REPORTS)
def export_financial_summary():
    """Export financial summary in JSON format"""
    try:
        import json
        from datetime import datetime
        
        # Get comprehensive financial data
        summary_data = {
            'export_info': {
                'generated_at': datetime.now().isoformat(),
                'system': 'ABEMIGISHAZ Financial Management System',
                'version': '1.0'
            }
        }
        
        # Get balance summary
        try:
            summary_data['balance_summary'] = transaction_manager.get_balance_summary()
        except Exception as e:
            summary_data['balance_summary'] = {'error': str(e)}
        
        # Get category breakdown
        try:
            summary_data['category_breakdown'] = report_generator.get_category_breakdown()
        except Exception as e:
            summary_data['category_breakdown'] = {'error': str(e)}
        
        # Get monthly summary for current month
        try:
            now = datetime.now()
            summary_data['current_month_summary'] = transaction_manager.get_monthly_summary(now.year, now.month)
        except Exception as e:
            summary_data['current_month_summary'] = {'error': str(e)}
        
        # Get recent transactions (last 50)
        try:
            recent_transactions = transaction_manager.get_all_transactions()[:50]
            summary_data['recent_transactions'] = recent_transactions
        except Exception as e:
            summary_data['recent_transactions'] = {'error': str(e)}
        
        json_content = json.dumps(summary_data, indent=2, default=str)
        
        # Log the export
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        log_user_action('export_financial_summary', username=username, export_type='json')
        
        # Create response
        from flask import Response
        filename = f"abemigishaz_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        return Response(
            json_content,
            mimetype='application/json',
            headers={
                'Content-Disposition': f'attachment; filename={filename}',
                'Content-Type': 'application/json; charset=utf-8'
            }
        )
    
    except Exception as e:
        log_error(e, "Financial summary export failed")
        flash(f'Error exporting financial summary: {e}', 'error')
        return redirect(url_for('analytics_dashboard'))

@app.route('/export/analytics-pdf')
@permission_required(Permission.GENERATE_REPORTS)
def export_analytics_pdf():
    """Export analytics data as PDF report"""
    try:
        from datetime import datetime
        from io import BytesIO
        
        # Try to use basic text-based PDF generation
        try:
            # Simple text-based PDF using reportlab (if available) or fall back to HTML-to-text
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib import colors
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import inch
            
            buffer = BytesIO()
            
            # Create the PDF document
            doc = SimpleDocTemplate(buffer, pagesize=A4,
                                  rightMargin=72, leftMargin=72,
                                  topMargin=72, bottomMargin=18)
            
            # Container for the 'Flowable' objects
            elements = []
            
            # Get styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.darkblue,
                spaceAfter=30,
                alignment=1  # Center alignment
            )
            
            # Title
            elements.append(Paragraph("ABEMIGISHAZ Financial Analytics Report", title_style))
            elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}", styles['Normal']))
            elements.append(Spacer(1, 20))
            
            # Get financial data
            try:
                summary = transaction_manager.get_balance_summary()
                elements.append(Paragraph("Financial Summary", styles['Heading2']))
                
                summary_data = [
                    ['Metric', 'Amount'],
                    ['Total Income', f"UGX {summary.get('total_income', 0):,.0f}"],
                    ['Total Expenses', f"UGX {summary.get('total_expense', 0):,.0f}"],
                    ['Net Balance', f"UGX {summary.get('balance', 0):,.0f}"]
                ]
                
                summary_table = Table(summary_data, colWidths=[2*inch, 2*inch])
                summary_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black)
                ]))
                elements.append(summary_table)
                elements.append(Spacer(1, 20))
            except Exception as e:
                elements.append(Paragraph(f"Error loading financial summary: {e}", styles['Normal']))
            
            # Get category breakdown
            try:
                categories = report_generator.get_category_breakdown()
                if categories:
                    elements.append(Paragraph("Category Breakdown", styles['Heading2']))
                    
                    cat_data = [['Category', 'Type', 'Amount', 'Transactions']]
                    for cat in categories[:15]:  # Limit to top 15 categories
                        cat_data.append([
                            cat.get('category', 'N/A'),
                            cat.get('type', 'N/A').title(),
                            f"UGX {cat.get('total_amount', 0):,.0f}",
                            str(cat.get('transaction_count', 0))
                        ])
                    
                    cat_table = Table(cat_data, colWidths=[1.5*inch, 1*inch, 1.5*inch, 1*inch])
                    cat_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 10),
                        ('FONTSIZE', (0, 1), (-1, -1), 9),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    elements.append(cat_table)
                    elements.append(Spacer(1, 20))
            except Exception as e:
                elements.append(Paragraph(f"Error loading categories: {e}", styles['Normal']))
            
            # Get recent transactions
            try:
                transactions = transaction_manager.get_all_transactions()[:20]  # Last 20 transactions
                if transactions:
                    elements.append(Paragraph("Recent Transactions", styles['Heading2']))
                    
                    txn_data = [['Date', 'Type', 'Amount', 'Category']]
                    for txn in transactions:
                        txn_data.append([
                            txn.get('date', 'N/A'),
                            txn.get('type', 'N/A').title(),
                            f"UGX {txn.get('amount', 0):,.0f}",
                            txn.get('category_name', 'N/A')[:20]  # Truncate long category names
                        ])
                    
                    txn_table = Table(txn_data, colWidths=[1.2*inch, 0.8*inch, 1.2*inch, 1.8*inch])
                    txn_table.setStyle(TableStyle([
                        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                        ('FONTSIZE', (0, 0), (-1, 0), 10),
                        ('FONTSIZE', (0, 1), (-1, -1), 8),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                        ('GRID', (0, 0), (-1, -1), 1, colors.black)
                    ]))
                    elements.append(txn_table)
            except Exception as e:
                elements.append(Paragraph(f"Error loading transactions: {e}", styles['Normal']))
            
            # Footer
            elements.append(Spacer(1, 30))
            elements.append(Paragraph(
                "This report was generated by ABEMIGISHAZ Financial Management System v1.0",
                styles['Normal']
            ))
            
            # Build PDF
            doc.build(elements)
            
            # Get the value of the BytesIO buffer and return as response
            pdf_data = buffer.getvalue()
            buffer.close()
            
            # Log the export
            current_user = get_current_user()
            username = current_user['username'] if current_user else 'system'
            log_user_action('export_analytics_pdf', username=username, export_type='pdf')
            
            # Create response
            from flask import Response
            filename = f"abemigishaz_analytics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
            
            return Response(
                pdf_data,
                mimetype='application/pdf',
                headers={
                    'Content-Disposition': f'attachment; filename={filename}',
                    'Content-Type': 'application/pdf'
                }
            )
        
        except ImportError:
            # Fallback: Create a simple text-based "PDF" (actually a text file with .pdf extension)
            # This is a temporary solution until proper PDF library is installed
            
            from io import StringIO
            
            output = StringIO()
            
            # Write PDF-like header (this creates a simple text file)
            output.write("ABEMIGISHAZ FINANCIAL ANALYTICS REPORT\n")
            output.write("=" * 50 + "\n\n")
            output.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Add financial summary
            try:
                summary = transaction_manager.get_balance_summary()
                output.write("FINANCIAL SUMMARY\n")
                output.write("-" * 20 + "\n")
                output.write(f"Total Income:    UGX {summary.get('total_income', 0):,.0f}\n")
                output.write(f"Total Expenses:  UGX {summary.get('total_expense', 0):,.0f}\n")
                output.write(f"Net Balance:     UGX {summary.get('balance', 0):,.0f}\n\n")
            except Exception as e:
                output.write(f"Error loading financial summary: {e}\n\n")
            
            # Add category breakdown
            try:
                categories = report_generator.get_category_breakdown()
                if categories:
                    output.write("CATEGORY BREAKDOWN\n")
                    output.write("-" * 20 + "\n")
                    for cat in categories[:10]:  # Top 10 categories
                        output.write(f"{cat.get('category', 'N/A'):<20} ({cat.get('type', 'N/A'):<8}): UGX {cat.get('total_amount', 0):>10,.0f}\n")
                    output.write("\n")
            except Exception as e:
                output.write(f"Error loading categories: {e}\n\n")
            
            # Add disclaimer
            output.write("NOTE: This is a text-based report. For proper PDF formatting,\n")
            output.write("please install reportlab: pip install reportlab\n\n")
            output.write("Generated by ABEMIGISHAZ Financial Management System v1.0\n")
            
            text_content = output.getvalue()
            output.close()
            
            # Log the export
            current_user = get_current_user()
            username = current_user['username'] if current_user else 'system'
            log_user_action('export_analytics_text', username=username, export_type='text')
            
            # Create response (as text file with .txt extension since reportlab is not available)
            from flask import Response
            filename = f"abemigishaz_analytics_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
            
            return Response(
                text_content,
                mimetype='text/plain',
                headers={
                    'Content-Disposition': f'attachment; filename={filename}',
                    'Content-Type': 'text/plain; charset=utf-8'
                }
            )
    
    except Exception as e:
        log_error(e, "PDF export failed")
        flash(f'Error exporting PDF: {e}', 'error')
        return redirect(url_for('analytics_dashboard'))

@app.route('/categories')
@permission_required(Permission.VIEW_CATEGORIES)
def view_categories():
    """View and manage categories"""
    categories = transaction_manager.get_categories()
    income_categories = [cat for cat in categories if cat['type'] == 'income']
    expense_categories = [cat for cat in categories if cat['type'] == 'expense']
    
    return render_template('categories.html',
                         income_categories=income_categories,
                         expense_categories=expense_categories)

# ============ BUDGET MANAGEMENT ROUTES ============

@app.route('/budget')
@permission_required(Permission.GENERATE_REPORTS)
def budget_management():
    """Budget management dashboard"""
    try:
        now = datetime.now()
        current_year = now.year
        current_month = now.month
        
        # Get current month's budgets
        current_budgets = budget_manager.get_monthly_budget(current_year, current_month)
        
        # Get budget vs actual for current month
        budget_comparison = budget_manager.get_budget_vs_actual(current_year, current_month)
        
        # Get budget alerts
        alerts = budget_manager.get_budget_alerts(current_year, current_month)
        
        # Calculate overall budget status
        total_budget = sum(b['budget_amount'] for b in current_budgets)
        total_actual = sum(b['actual_amount'] for b in budget_comparison)
        budget_utilization = (total_actual / total_budget * 100) if total_budget > 0 else 0
        
        budget_status = {
            'total_budget': total_budget,
            'total_actual': total_actual,
            'remaining': total_budget - total_actual,
            'utilization_percentage': budget_utilization
        }
        
        return render_template('budget_dashboard.html',
                             current_budgets=current_budgets,
                             budget_comparison=budget_comparison,
                             alerts=alerts,
                             budget_status=budget_status,
                             current_year=current_year,
                             current_month=current_month,
                             current_user=get_current_user())
                             
    except Exception as e:
        flash(f'Error loading budget information: {e}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/budget/set', methods=['GET', 'POST'])
@permission_required(Permission.GENERATE_REPORTS)
def set_budget():
    """Set or update budget for a specific month and category"""
    if request.method == 'POST':
        try:
            year = int(request.form['year'])
            month = int(request.form['month'])
            category_id = int(request.form['category_id'])
            budget_amount = float(request.form['budget_amount'])
            
            current_user = get_current_user()
            created_by = current_user['username'] if current_user else 'system'
            
            success = budget_manager.set_monthly_budget(
                year=year,
                month=month, 
                category_id=category_id,
                budget_amount=budget_amount,
                created_by=created_by
            )
            
            if success:
                flash(f'Budget set successfully for {year}-{month:02d}!', 'success')
                return redirect(url_for('budget_management'))
            else:
                flash('Failed to set budget. Please try again.', 'error')
                
        except Exception as e:
            flash(f'Error setting budget: {e}', 'error')
    
    # GET request - show form
    categories = transaction_manager.get_categories('expense')  # Only expense categories for budgets
    now = datetime.now()
    
    return render_template('set_budget.html',
                         categories=categories,
                         current_year=now.year,
                         current_month=now.month,
                         current_user=get_current_user())

@app.route('/budget/report')
@permission_required(Permission.GENERATE_REPORTS)
def budget_report():
    """Generate budget vs actual report"""
    # Get year and month from query parameters
    year = request.args.get('year', datetime.now().year, type=int)
    month = request.args.get('month', datetime.now().month, type=int)
    
    try:
        # Get budget vs actual comparison
        budget_comparison = budget_manager.get_budget_vs_actual(year, month)
        
        # Get detailed budget information
        budgets = budget_manager.get_monthly_budget(year, month)
        
        return render_template('budget_report.html',
                             budget_comparison=budget_comparison,
                             budgets=budgets,
                             report_year=year,
                             report_month=month,
                             current_user=get_current_user())
                             
    except Exception as e:
        flash(f'Error generating budget report: {e}', 'error')
        return redirect(url_for('budget_management'))

@app.route('/budget/alerts')
@permission_required(Permission.GENERATE_REPORTS)
def budget_alerts():
    """View budget alerts for current month"""
    try:
        now = datetime.now()
        alerts = budget_manager.get_budget_alerts(now.year, now.month)
        
        return render_template('budget_alerts.html',
                             alerts=alerts,
                             alert_year=now.year,
                             alert_month=now.month,
                             current_user=get_current_user())
                             
    except Exception as e:
        flash(f'Error loading budget alerts: {e}', 'error')
        return redirect(url_for('budget_management'))

@app.route('/budget/copy', methods=['POST'])
@permission_required(Permission.GENERATE_REPORTS)
def copy_budget():
    """Copy budget from one month to another"""
    try:
        from_year = int(request.form['from_year'])
        from_month = int(request.form['from_month'])
        to_year = int(request.form['to_year'])
        to_month = int(request.form['to_month'])
        
        current_user = get_current_user()
        created_by = current_user['username'] if current_user else 'system'
        
        success = budget_manager.copy_monthly_budgets(
            from_year=from_year,
            from_month=from_month,
            to_year=to_year,
            to_month=to_month,
            created_by=created_by
        )
        
        if success:
            flash(f'Budget copied successfully from {from_year}-{from_month:02d} to {to_year}-{to_month:02d}!', 'success')
        else:
            flash('Failed to copy budget. Please try again.', 'error')
            
    except Exception as e:
        flash(f'Error copying budget: {e}', 'error')
    
    return redirect(url_for('budget_management'))

@app.route('/api/budget/comparison')
@login_required
def api_budget_comparison():
    """API endpoint for budget comparison data (for charts)"""
    try:
        year = request.args.get('year', datetime.now().year, type=int)
        month = request.args.get('month', datetime.now().month, type=int)
        
        budget_comparison = budget_manager.get_budget_vs_actual(year, month)
        
        # Format data for charts
        chart_data = {
            'labels': [item['category_name'] for item in budget_comparison],
            'budget_amounts': [float(item['budget_amount']) for item in budget_comparison],
            'actual_amounts': [float(item['actual_amount']) for item in budget_comparison],
            'percentages': [float(item['percentage_used']) for item in budget_comparison]
        }
        
        return jsonify(chart_data)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/search')
@permission_required(Permission.SEARCH_TRANSACTIONS)
def search():
    """Search page"""
    search_term = request.args.get('q', '')
    results = []
    
    if search_term:
        try:
            results = transaction_manager.search_transactions(search_term)
        except Exception as e:
            flash(f'Search error: {e}', 'error')
    
    return render_template('search.html', 
                         search_term=search_term, 
                         results=results)

# ============ BACKUP MANAGEMENT ROUTES ============

@app.route('/backup')
@permission_required(Permission.VIEW_SECURITY_INFO)
def backup_management():
    """Backup management dashboard"""
    try:
        backup_status = backup_manager.get_backup_status()
        backups = backup_manager.list_backups()
        
        return render_template('backup_management.html', 
                             backup_status=backup_status,
                             backups=backups,
                             current_user=get_current_user())
    except Exception as e:
        log_error(e, "Failed to load backup management page")
        flash(f'Error loading backup information: {e}', 'error')
        return redirect(url_for('dashboard'))

@app.route('/backup/create', methods=['POST'])
@permission_required(Permission.MANAGE_USERS)  # Admin-level permission for backups
def create_backup():
    """Create a new backup"""
    try:
        backup_type = request.form.get('backup_type', 'full')
        include_logs = request.form.get('include_logs') == 'on'
        
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        
        if backup_type == 'database':
            success, result = backup_manager.create_database_backup()
        else:
            success, result = backup_manager.create_full_backup(include_logs=include_logs)
        
        if success:
            log_user_action('create_backup', username=username, backup_type=backup_type, backup_path=result)
            flash(f'Backup created successfully: {os.path.basename(result)}', 'success')
        else:
            flash(f'Backup failed: {result}', 'error')
    
    except Exception as e:
        log_error(e, "Manual backup creation failed")
        flash(f'Error creating backup: {e}', 'error')
    
    return redirect(url_for('backup_management'))

@app.route('/backup/restore', methods=['POST'])
@permission_required(Permission.MANAGE_USERS)  # Admin-level permission for restore
def restore_backup():
    """Restore from a backup file"""
    try:
        backup_name = request.form.get('backup_name')
        
        if not backup_name:
            flash('Please select a backup to restore.', 'error')
            return redirect(url_for('backup_management'))
        
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        
        # Find the backup file
        backups = backup_manager.list_backups()
        backup_file = None
        
        for backup in backups:
            if backup['name'] == backup_name:
                backup_file = backup['path']
                break
        
        if not backup_file:
            flash('Backup file not found.', 'error')
            return redirect(url_for('backup_management'))
        
        # Verify backup integrity first
        is_valid, verify_message = backup_manager.verify_backup_integrity(backup_file)
        if not is_valid:
            flash(f'Backup verification failed: {verify_message}', 'error')
            return redirect(url_for('backup_management'))
        
        # Perform restore
        success, result = backup_manager.restore_from_backup(backup_file)
        
        if success:
            log_user_action('restore_backup', username=username, backup_name=backup_name, backup_path=backup_file)
            flash(f'System restored successfully from: {backup_name}', 'success')
            flash('Please restart the application to ensure all changes take effect.', 'info')
        else:
            flash(f'Restore failed: {result}', 'error')
    
    except Exception as e:
        log_error(e, "Backup restore failed")
        flash(f'Error restoring backup: {e}', 'error')
    
    return redirect(url_for('backup_management'))

@app.route('/backup/verify/<backup_name>')
@permission_required(Permission.VIEW_SECURITY_INFO)
def verify_backup(backup_name):
    """Verify backup file integrity"""
    try:
        # Find the backup file
        backups = backup_manager.list_backups()
        backup_file = None
        
        for backup in backups:
            if backup['name'] == backup_name:
                backup_file = backup['path']
                break
        
        if not backup_file:
            flash('Backup file not found.', 'error')
            return redirect(url_for('backup_management'))
        
        is_valid, verify_message = backup_manager.verify_backup_integrity(backup_file)
        
        if is_valid:
            flash(f'✅ Backup verification passed: {verify_message}', 'success')
        else:
            flash(f'❌ Backup verification failed: {verify_message}', 'error')
    
    except Exception as e:
        log_error(e, f"Backup verification failed for: {backup_name}")
        flash(f'Error verifying backup: {e}', 'error')
    
    return redirect(url_for('backup_management'))

@app.route('/backup/export_json')
@permission_required(Permission.GENERATE_REPORTS)
def export_data_json():
    """Export data to JSON format"""
    try:
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'system'
        
        success, result = backup_manager.export_data_json()
        
        if success:
            log_user_action('export_data_json', username=username, export_path=result)
            flash(f'Data exported successfully: {os.path.basename(result)}', 'success')
        else:
            flash(f'Export failed: {result}', 'error')
    
    except Exception as e:
        log_error(e, "JSON data export failed")
        flash(f'Error exporting data: {e}', 'error')
    
    return redirect(url_for('backup_management'))

# ============ QR CODE ROUTES ============

@app.route('/qr-code/<filename>')
def serve_qr_code(filename):
    """Serve QR code image files"""
    try:
        qr_file_path = os.path.join(qr_code_manager.qr_codes_dir, filename)
        
        if not os.path.exists(qr_file_path):
            flash('QR code image not found.', 'error')
            return redirect(url_for('dashboard'))
        
        return send_file(qr_file_path, mimetype='image/png')
    
    except Exception as e:
        log_error(e, f"Failed to serve QR code: {filename}")
        flash('Error loading QR code.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/receipt/<int:transaction_id>')
@login_required
def view_receipt_online(transaction_id):
    """View receipt online with QR code"""
    try:
        transaction = transaction_manager.db.get_transaction_by_id(transaction_id)
        if not transaction:
            flash('Receipt not found.', 'error')
            return redirect(url_for('dashboard'))
        
        # Generate QR code for this receipt
        qr_result = qr_code_manager.generate_receipt_qr_code(transaction)
        
        current_user = get_current_user()
        
        return render_template('receipt_view.html', 
                             transaction=transaction,
                             qr_result=qr_result,
                             current_user=current_user)
    
    except Exception as e:
        log_error(e, f"Failed to view receipt online: {transaction_id}")
        flash('Error loading receipt.', 'error')
        return redirect(url_for('dashboard'))

@app.route('/verify-receipt/<receipt_number>')
def verify_receipt_public(receipt_number):
    """Public receipt verification endpoint"""
    try:
        # Get transaction by receipt number
        with transaction_manager.db.get_connection() as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute('''
                SELECT t.*, c.name as category_name 
                FROM transactions t
                LEFT JOIN categories c ON t.category_id = c.id
                WHERE t.receipt_number = ?
            ''', (receipt_number,))
            
            row = cursor.fetchone()
            if not row:
                return render_template('receipt_verification.html', 
                                     verified=False, 
                                     error='Receipt not found',
                                     receipt_number=receipt_number)
            
            transaction = dict(row)
        
        # Generate QR data for verification
        qr_data = qr_code_manager.generate_transaction_qr_data(transaction)
        
        return render_template('receipt_verification.html', 
                             verified=True,
                             transaction=transaction,
                             qr_data=qr_data,
                             receipt_number=receipt_number)
    
    except Exception as e:
        log_error(e, f"Receipt verification failed: {receipt_number}")
        return render_template('receipt_verification.html', 
                             verified=False, 
                             error='Verification system error',
                             receipt_number=receipt_number)

@app.route('/api/scan-qr', methods=['POST'])
@login_required
def scan_qr_code():
    """API endpoint for QR code scanning verification"""
    try:
        qr_data = request.json.get('qr_data', '')
        
        if not qr_data:
            return jsonify({'success': False, 'error': 'No QR data provided'})
        
        # Verify the QR code data
        is_valid, result = qr_code_manager.verify_qr_code_data(qr_data)
        
        current_user = get_current_user()
        username = current_user['username'] if current_user else 'unknown'
        
        log_user_action('qr_code_scan', username=username, 
                       success=is_valid, 
                       receipt_number=result.get('transaction', {}).get('receipt_number', 'N/A'))
        
        return jsonify({
            'success': is_valid,
            'data': result if is_valid else None,
            'error': result.get('error') if not is_valid else None
        })
    
    except Exception as e:
        log_error(e, "QR code scan API failed")
        return jsonify({'success': False, 'error': 'Internal server error'})

@app.route('/qr-scanner')
@login_required
def qr_scanner():
    """QR code scanner interface"""
    current_user = get_current_user()
    return render_template('qr_scanner.html', current_user=current_user)

@app.route('/generate-qr/<int:transaction_id>')
@login_required
def generate_qr_for_transaction(transaction_id):
    """Generate QR code for a specific transaction"""
    try:
        transaction = transaction_manager.db.get_transaction_by_id(transaction_id)
        if not transaction:
            return jsonify({'success': False, 'error': 'Transaction not found'})
        
        qr_result = qr_code_manager.generate_receipt_qr_code(transaction)
        
        if qr_result.get('error'):
            return jsonify({'success': False, 'error': qr_result['error']})
        
        return jsonify({
            'success': True,
            'qr_url': qr_result.get('qr_url'),
            'receipt_number': qr_result.get('receipt_number'),
            'base64_data': qr_result.get('base64_data')
        })
    
    except Exception as e:
        log_error(e, f"QR generation failed for transaction: {transaction_id}")
        return jsonify({'success': False, 'error': 'QR generation failed'})

@app.route('/about')
def about():
    """System information and feature showcase page"""
    # Get current user info if logged in
    current_user = None
    user_role = None
    can_view_users = False
    can_manage_users = False
    can_view_security_info = False
    
    if is_authenticated():
        current_user = get_current_user()
        username = current_user['username']
        permissions = auth_manager.get_user_permissions(username)
        user_role = auth_manager.get_user_role(username)
        
        # Check specific permissions
        can_view_users = Permission.VIEW_USERS in permissions
        can_manage_users = Permission.MANAGE_USERS in permissions
        can_view_security_info = Permission.VIEW_SECURITY_INFO in permissions
        
        user_role = user_role.value if user_role else None
    
    return render_template('about.html', 
                         current_user=current_user,
                         user_role=user_role,
                         can_view_users=can_view_users,
                         can_manage_users=can_manage_users,
                         can_view_security_info=can_view_security_info)

@app.template_filter('currency')
def currency_filter(amount):
    """Template filter to format currency in UGX"""
    return f"UGX {amount:,.0f}"

@app.template_filter('date_format')
def date_format_filter(date_string):
    """Template filter to format dates"""
    try:
        date_obj = datetime.strptime(date_string, '%Y-%m-%d')
        return date_obj.strftime('%B %d, %Y')
    except:
        return date_string

@app.context_processor
def inject_datetime():
    """Inject datetime into template context"""
    return {'datetime': datetime}

@app.context_processor
def inject_user_context():
    """Inject user information and permissions into template context"""
    if not is_authenticated():
        return {}
    
    current_user = get_current_user()
    username = current_user['username'] if current_user else None
    
    if not username:
        return {}
    
    # Get user permissions
    permissions = auth_manager.get_user_permissions(username)
    user_role = auth_manager.get_user_role(username)
    
    # Create permission flags for templates
    permission_flags = {}
    for perm in Permission:
        flag_name = f"can_{perm.value}"
        permission_flags[flag_name] = perm in permissions
    
    return {
        'current_user': current_user,
        'user_role': user_role.value if user_role else None,
        'user_permissions': [p.value for p in permissions],
        **permission_flags
    }

# Security check function
def check_password_setup():
    """Check if admin password is set up before starting the server"""
    if not auth_manager.is_password_setup():
        print("\n" + "="*60)
        print("⚠️  SECURITY WARNING: Admin password not configured!")
        print("="*60)
        print("Before starting the web server, you must set up an admin password.")
        print("\nTo set up your password, run:")
        print("    python setup_password.py")
        print("\nThis will create a secure bcrypt-hashed password for your system.")
        print("="*60)
        return False
    return True

def get_local_ip():
    """Get the local IP address for network access"""
    import socket
    try:
        # Connect to a remote server to get local IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except Exception:
        return "localhost"

def display_access_info(local_ip, port=5000):
    """Display comprehensive access information for all devices"""
    print("\n" + "="*80)
    print("🌐 ABEMIGISHAZ FINANCIAL MANAGEMENT SYSTEM")
    print("="*80)
    print("✅ Server started successfully!")
    print("\n📱 ACCESS FROM ANY DEVICE:")
    print(f"   • This PC:        http://localhost:{port}")
    print(f"   • Phone/Tablet:   http://{local_ip}:{port}")
    print(f"   • Other PCs:      http://{local_ip}:{port}")
    
    print("\n📋 MOBILE ACCESS INSTRUCTIONS:")
    print("   1. Connect your phone to the same WiFi network as this PC")
    print(f"   2. Open your phone's web browser (Chrome, Safari, etc.)")
    print(f"   3. Type this address: http://{local_ip}:{port}")
    print("   4. Bookmark it for easy access!")
    
    print("\n🔒 SECURITY NOTE:")
    print("   • Only devices on your WiFi network can access the system")
    print("   • All data stays on your PC - nothing goes to the internet")
    print("   • Each device needs to login with your admin credentials")
    
    print("\n⚡ FEATURES:")
    print("   • Real-time sync across all devices")
    print("   • Mobile-optimized interface")
    print("   • Works offline on your local network")
    print("   • Automatic data backup and security")
    
    print("\n🛑 To stop the server: Press Ctrl+C")
    print("="*80)

if __name__ == '__main__':
    print("Starting ABEMIGISHAZ Web Interface...")
    
    # Check if password is set up
    if not check_password_setup():
        sys.exit(1)
    
    # Get local IP for network access
    local_ip = get_local_ip()
    
    # Display security information
    strength_info = auth_manager.get_password_strength_info()
    print(f"Security: {strength_info['strength']} (Cost Factor: {strength_info['cost_factor']})")
    
    # Display comprehensive access information
    display_access_info(local_ip, 5000)
    
    # Start server with network access enabled
    app.run(debug=False, host='0.0.0.0', port=5000, threaded=True)


