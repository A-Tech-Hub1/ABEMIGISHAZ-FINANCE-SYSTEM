# ABEMIGISHAZ Multi-User Authentication System

🔐 **Secure bcrypt-based authentication with role-based access control**

## Overview

Your ABEMIGISHAZ financial management system now supports multiple users with different permission levels, all secured using bcrypt password hashing with configurable cost factors.

## 🚀 Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Admin Password
```bash
python setup_password.py
```

### 3. Create Additional Users
```bash
python manage_users.py
```

### 4. Start Web Application
```bash
python web/app.py
```

## 👥 User Roles & Permissions

| Feature | ADMIN | MANAGER | USER | VIEWER |
|---------|:-----:|:-------:|:----:|:------:|
| **Transactions** |
| Add Transaction | ✅ | ✅ | ✅ | ❌ |
| View Transactions | ✅ | ✅ | ✅ | ✅ |
| Edit Transaction | ✅ | ✅ | ❌ | ❌ |
| Delete Transaction | ✅ | ✅ | ❌ | ❌ |
| Search Transactions | ✅ | ✅ | ✅ | ✅ |
| **Reports** |
| View Reports | ✅ | ✅ | ✅ | ✅ |
| Generate Reports | ✅ | ✅ | ❌ | ❌ |
| Export Reports | ✅ | ✅ | ❌ | ❌ |
| **Categories** |
| View Categories | ✅ | ✅ | ✅ | ✅ |
| Manage Categories | ✅ | ✅ | ❌ | ❌ |
| **Receipts** |
| Print Receipts | ✅ | ✅ | ✅ | ❌ |
| **User Management** |
| View Users | ✅ | ✅ | ❌ | ❌ |
| Manage Users | ✅ | ❌ | ❌ | ❌ |
| Reset User Password | ✅ | ❌ | ❌ | ❌ |
| **Security** |
| Change Own Password | ✅ | ✅ | ✅ | ✅ |
| View Security Info | ✅ | ❌ | ❌ | ❌ |

### Role Descriptions

- **🔴 ADMIN**: Full system access including user management and all features
- **🟡 MANAGER**: Access to all financial features except user management  
- **🟢 USER**: Can add and view transactions, generate basic reports
- **🔵 VIEWER**: Read-only access to view transactions and reports

## 🔐 Security Features

### bcrypt Configuration
- **Cost Factor**: 12 (4,096 iterations)
- **Security Level**: High
- **Hash Time**: ~0.1-0.3 seconds per operation
- **Salt Generation**: Unique salt per password

### Security Measures
- ✅ bcrypt password hashing with configurable cost
- ✅ Role-based access control (RBAC)
- ✅ Session timeout (30 minutes)
- ✅ Permission validation on every request
- ✅ Secure password storage in JSON config
- ✅ Password strength validation
- ✅ Account activation/deactivation

## 📁 File Structure

```
ABEMIGISHAZ/
├── src/
│   ├── auth.py                 # Authentication & authorization module
│   ├── transaction_manager.py  # Financial operations
│   ├── receipt_printer.py      # Receipt generation
│   └── report_generator.py     # Report generation
├── web/
│   └── app.py                  # Flask web application with RBAC
├── config/
│   └── auth.json              # User database (auto-created)
├── setup_password.py          # Initial admin password setup
├── manage_users.py            # User management utility
├── demo_multiuser.py          # Demo script
└── requirements.txt           # Dependencies including bcrypt
```

## 🛠️ Management Tools

### 1. Password Setup (`setup_password.py`)
```bash
# Set up initial admin password
python setup_password.py

# Change bcrypt cost factor
python setup_password.py --cost-factor
```

### 2. User Management (`manage_users.py`)
```bash
# Interactive user management
python manage_users.py

# Create user via command line
python manage_users.py create username role "Full Name"

# Available roles: admin, manager, user, viewer
python manage_users.py create john_doe user "John Doe"
```

### 3. Demo System (`demo_multiuser.py`)
```bash
# Run full demonstration
python demo_multiuser.py

# Show role comparison chart
python demo_multiuser.py --roles
```

## 🔧 API Usage Examples

### Basic Authentication
```python
from auth import AuthManager, UserRole, Permission

# Initialize auth manager
auth = AuthManager(cost_factor=12)

# Create user
auth.create_user(
    username="john_doe", 
    password="SecurePass123!",
    role=UserRole.USER,
    full_name="John Doe"
)

# Authenticate user
user_info = auth.authenticate_user_with_info("john_doe", "SecurePass123!")

# Check permissions
has_permission = auth.user_has_permission("john_doe", Permission.ADD_TRANSACTION)
```

### Password Operations
```python
# Hash password with custom cost factor
hashed = auth.hash_password("MyPassword123!", cost_factor=14)

# Verify password
is_valid = auth.verify_password("MyPassword123!", hashed)

# Change password
success = auth.change_password("john_doe", "old_pass", "new_pass")
```

### User Management
```python
# Get all users
users = auth.get_all_users()

# Update user role
auth.update_user_role("john_doe", UserRole.MANAGER)

# Deactivate user
auth.deactivate_user("john_doe")
```

## 🌐 Web Interface

### Login
- Multi-user login with username/password
- Session management with timeout
- "Remember me" functionality

### User Management (Admin Only)
- Create new users with roles
- Edit user roles and information
- Activate/deactivate user accounts
- Reset user passwords
- View user details and permissions

### Role-Based Navigation
- Menu items automatically show/hide based on permissions
- Unauthorized access attempts redirect to dashboard
- Clear permission error messages

## ⚙️ Configuration

### bcrypt Cost Factors
- **10**: Medium security (1,024 iterations) - Fast
- **12**: High security (4,096 iterations) - **Recommended**
- **14**: Very high security (16,384 iterations) - Slower
- **15**: Maximum security (32,768 iterations) - Slowest

### Session Configuration
- **Timeout**: 30 minutes (configurable in `web/app.py`)
- **Remember Me**: 7 days
- **Security**: Session data encrypted

## 🔒 Security Best Practices

### For Administrators
1. Use strong admin passwords (12+ characters)
2. Regularly review user accounts and permissions
3. Deactivate unused accounts
4. Monitor login activity
5. Keep bcrypt cost factor updated as hardware improves

### For Users
1. Use unique, strong passwords
2. Don't share login credentials
3. Log out after each session
4. Report suspicious activity

## 🆘 Troubleshooting

### Common Issues

**Problem**: "Admin password not configured" error
```bash
# Solution: Set up admin password first
python setup_password.py
```

**Problem**: "Permission denied" errors
```bash
# Check user role and permissions
python manage_users.py
# Select option 6 to view user details
```

**Problem**: bcrypt import errors
```bash
# Install/reinstall bcrypt
pip install --force-reinstall bcrypt==4.0.1
```

**Problem**: Forgot admin password
```bash
# Reset by deleting config file (CAUTION: Removes all users!)
# Then run setup_password.py again
```

## 🔄 Upgrading from Single-User

If you were using the old single-user system:

1. **Backup your data** (database files, etc.)
2. Run `python setup_password.py` to convert admin to new format
3. Create additional users with `python manage_users.py`
4. Update any custom templates to use new user context variables

## 📊 Usage Statistics

Track your system usage:
- User login times stored in `config/auth.json`
- Last login timestamps for each user
- Password creation and update history
- Role assignment audit trail

## 🔮 Future Enhancements

Possible future improvements:
- Two-factor authentication (2FA)
- Password expiration policies
- Account lockout after failed attempts
- Audit logging for user actions
- API key authentication for integrations
- LDAP/Active Directory integration

---

**Congratulations!** Your ABEMIGISHAZ system now has enterprise-grade security with multi-user support and role-based access control! 🎉
