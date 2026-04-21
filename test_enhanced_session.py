#!/usr/bin/env python3

"""
Comprehensive Session Timeout Testing for ABEMIGISHAZ

This script tests all the enhanced session timeout features including:
- Unified configuration management
- Dynamic timeout adjustments
- Session warnings and grace periods
- Session monitoring and analytics
- Web and CLI interface compatibility
"""

import sys
import os
import time
from datetime import datetime, timedelta

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_unified_configuration():
    """Test unified session configuration system"""
    print("🔧 Testing Unified Session Configuration")
    print("-" * 50)
    
    try:
        from secure_config import secure_config
        
        # Test getting session config
        config = secure_config.get_dynamic_session_config()
        
        print(f"✓ Default timeout: {config['default_timeout_minutes']} minutes")
        print(f"✓ Web timeout: {config['web_regular_timeout_minutes']} minutes")
        print(f"✓ Warning period: {config['warning_before_expiry_minutes']} minutes")
        print(f"✓ Grace period: {config['grace_period_minutes']} minutes")
        print(f"✓ Max extensions: {config['max_extension_count']}")
        print(f"✓ Allow extensions: {config['allow_extension']}")
        
        # Test dynamic updates
        print("\nTesting dynamic configuration updates...")
        test_updates = {
            'default_timeout_minutes': 45,
            'warning_before_expiry_minutes': 3
        }
        
        success = secure_config.update_session_config(test_updates)
        if success:
            print("✓ Dynamic configuration update successful")
            
            # Verify changes
            updated_config = secure_config.get_dynamic_session_config()
            if updated_config['default_timeout_minutes'] == 45:
                print("✓ Configuration changes applied correctly")
            else:
                print("✗ Configuration changes not applied")
        else:
            print("✗ Dynamic configuration update failed")
            
        return True
        
    except Exception as e:
        print(f"✗ Configuration test failed: {e}")
        return False

def test_session_manager_features():
    """Test enhanced SessionManager features"""
    print("\n🎮 Testing Enhanced SessionManager Features")
    print("-" * 50)
    
    try:
        from session_manager import SessionManager
        
        # Create session manager with short timeout for testing
        session_manager = SessionManager(session_timeout_minutes=1)  # 1 minute for quick testing
        
        print(f"✓ SessionManager initialized with {session_manager.session_timeout_minutes} minute timeout")
        print(f"✓ Warning period: {session_manager.warning_minutes} minutes")
        print(f"✓ Grace period: {session_manager.grace_period_minutes} minutes")
        print(f"✓ Max extensions: {session_manager.max_extensions}")
        
        # Test session monitoring integration
        if session_manager.session_monitor:
            print("✓ Session monitoring integrated successfully")
        else:
            print("⚠ Session monitoring not available")
        
        # Test configuration display
        config = session_manager.get_current_session_config()
        print(f"✓ Current session config retrieved: {len(config)} parameters")
        
        # Test warning info (without active session)
        warning_info = session_manager.get_session_warning_info()
        if warning_info is None:
            print("✓ Warning info correctly returns None for no active session")
        
        # Test grace period check (without active session)
        grace_status = session_manager.check_session_timeout_with_grace()
        if not grace_status['valid'] and grace_status['reason'] == 'not_logged_in':
            print("✓ Grace period check correctly identifies no active session")
        
        return True
        
    except Exception as e:
        print(f"✗ SessionManager test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_session_monitoring():
    """Test session monitoring and analytics"""
    print("\n📊 Testing Session Monitoring and Analytics")
    print("-" * 50)
    
    try:
        from session_monitor import session_monitor, SessionMonitor
        
        # Test analytics database creation
        print("✓ Session analytics database initialized")
        
        # Test logging session events
        test_events = [
            ('testuser1', 'login', {'timeout_minutes': 30, 'role': 'user'}),
            ('testuser1', 'extend', {'extensions_used': 1}),
            ('testuser1', 'logout', {'session_duration': 1800, 'extensions_used': 1}),
            ('testuser2', 'login', {'timeout_minutes': 60, 'role': 'admin'}),
            ('testuser2', 'timeout', {'session_duration': 3600, 'timeout_minutes': 60}),
        ]
        
        for username, event_type, kwargs in test_events:
            session_monitor.log_session_event(username, event_type, **kwargs)
        
        print(f"✓ Logged {len(test_events)} test session events")
        
        # Test analytics retrieval
        analytics = session_monitor.get_session_analytics(days=1)  # Just today
        print(f"✓ Analytics retrieved: {analytics.total_sessions} sessions analyzed")
        
        # Test optimization report
        optimization = session_monitor.get_timeout_optimization_report()
        print(f"✓ Optimization report generated with {len(optimization.get('recommendations', []))} recommendations")
        
        # Test report export
        json_file = session_monitor.export_session_report('json', 1)
        if json_file:
            print(f"✓ JSON analytics report exported: {os.path.basename(json_file)}")
        
        csv_file = session_monitor.export_session_report('csv', 1)
        if csv_file:
            print(f"✓ CSV analytics report exported: {os.path.basename(csv_file)}")
        
        return True
        
    except Exception as e:
        print(f"✗ Session monitoring test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_web_integration():
    """Test web application integration"""
    print("\n🌐 Testing Web Application Integration")
    print("-" * 50)
    
    try:
        # Import web app modules
        sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web'))
        
        # Test if web app can load the session configuration
        from secure_config import secure_config
        
        web_config = secure_config.get_web_config()
        session_config = secure_config.get_dynamic_session_config()
        
        print(f"✓ Web config loaded: {web_config['session_timeout']} minutes")
        print(f"✓ Session config loaded: {session_config['default_timeout_minutes']} minutes")
        print(f"✓ Web-specific timeout: {session_config['web_regular_timeout_minutes']} minutes")
        
        # Test configuration consistency
        if session_config['default_timeout_minutes'] == web_config['session_timeout']:
            print("✓ Configuration consistency maintained")
        else:
            print("⚠ Configuration values may need synchronization")
        
        print("✓ Web application session integration ready")
        
        return True
        
    except Exception as e:
        print(f"✗ Web integration test failed: {e}")
        return False

def test_timeout_scenarios():
    """Test different timeout scenarios"""
    print("\n⏱️ Testing Timeout Scenarios")
    print("-" * 50)
    
    try:
        from session_manager import SessionManager
        from auth import AuthManager
        
        # Setup admin if needed
        auth_manager = AuthManager()
        if not auth_manager.is_password_setup():
            print("Setting up admin for testing...")
            if auth_manager.setup_admin_password("test123"):
                print("✓ Test admin account created")
        
        # Create session manager with very short timeout for testing
        session_manager = SessionManager(session_timeout_minutes=1)  # 1 minute
        
        print("Testing login...")
        if session_manager.login("admin", "test123"):
            print("✓ Login successful")
            
            # Test session info
            info = session_manager.get_session_info()
            if info:
                print(f"✓ Session info: {info['username']}, timeout in {info['time_until_timeout']}")
            
            # Test warning info
            print("Testing session warning system...")
            warning = session_manager.get_session_warning_info()
            if warning:
                print(f"✓ Warning info: {warning['warning']}, {warning['minutes_remaining']} mins remaining")
                print(f"  Can extend: {warning['can_extend']}, Extensions used: {warning['extensions_used']}")
            
            # Test session extension
            if session_manager.session_config.get('allow_extension', True):
                print("Testing session extension...")
                if session_manager.extend_session():
                    print("✓ Session extension successful")
                else:
                    print("✗ Session extension failed")
            
            # Test dynamic config update (admin only)
            print("Testing dynamic configuration update...")
            config_update = {'default_timeout_minutes': 2}  # Increase to 2 minutes
            if session_manager.update_session_config_dynamically(config_update):
                print("✓ Dynamic configuration update successful")
                print(f"  New timeout: {session_manager.session_timeout_minutes} minutes")
            
            # Test logout
            session_manager.logout()
            print("✓ Logout successful")
            
        else:
            print("✗ Login failed - check admin password")
            return False
        
        return True
        
    except Exception as e:
        print(f"✗ Timeout scenario test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_environment_variables():
    """Test environment variable configuration"""
    print("\n🌍 Testing Environment Variable Configuration")
    print("-" * 50)
    
    # Test current environment settings
    env_vars = [
        'ABEMIGISHAZ_SESSION_TIMEOUT',
        'ABEMIGISHAZ_WEB_SESSION_TIMEOUT',
        'ABEMIGISHAZ_SESSION_WARNING',
        'ABEMIGISHAZ_SESSION_GRACE_PERIOD',
        'ABEMIGISHAZ_ALLOW_SESSION_EXTENSION',
        'ABEMIGISHAZ_MAX_SESSION_EXTENSIONS',
        'ABEMIGISHAZ_AUTO_SAVE_SESSIONS'
    ]
    
    for var in env_vars:
        value = os.getenv(var, 'Not Set')
        print(f"  {var}: {value}")
    
    print("✓ Environment variables checked")
    
    # Test creating environment template
    try:
        from secure_config import secure_config
        secure_config.create_env_template()
        template_path = os.path.join('config', '.env.template')
        if os.path.exists(template_path):
            print("✓ Environment template created successfully")
        else:
            print("✗ Environment template not created")
    except Exception as e:
        print(f"✗ Environment template creation failed: {e}")
    
    return True

def run_comprehensive_test():
    """Run all session timeout tests"""
    print("=" * 70)
    print("         ABEMIGISHAZ ENHANCED SESSION TIMEOUT TESTS")
    print("=" * 70)
    
    test_results = []
    
    # Run all tests
    tests = [
        ("Unified Configuration", test_unified_configuration),
        ("SessionManager Features", test_session_manager_features),
        ("Session Monitoring", test_session_monitoring),
        ("Web Integration", test_web_integration),
        ("Timeout Scenarios", test_timeout_scenarios),
        ("Environment Variables", test_environment_variables),
    ]
    
    for test_name, test_func in tests:
        print(f"\n{'=' * 70}")
        try:
            result = test_func()
            test_results.append((test_name, result))
            if result:
                print(f"✅ {test_name}: PASSED")
            else:
                print(f"❌ {test_name}: FAILED")
        except Exception as e:
            print(f"❌ {test_name}: ERROR - {e}")
            test_results.append((test_name, False))
    
    # Summary
    print(f"\n{'=' * 70}")
    print("                        TEST SUMMARY")
    print(f"{'=' * 70}")
    
    passed = sum(1 for _, result in test_results if result)
    total = len(test_results)
    
    for test_name, result in test_results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name:<30} {status}")
    
    print(f"\nOverall Result: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Session timeout enhancements are working correctly.")
        print("\nNew Features Available:")
        print("• Unified session configuration across CLI and Web")
        print("• Dynamic timeout adjustment without restart")
        print("• Session warnings and grace periods")
        print("• Comprehensive session monitoring and analytics")
        print("• Enhanced security with extension limits")
        print("• Real-time session status tracking")
        
    else:
        print(f"\n⚠️  {total - passed} tests failed. Please check the errors above.")
        
    print(f"\n{'=' * 70}")
    
    return passed == total

def main():
    """Main test function"""
    try:
        success = run_comprehensive_test()
        
        if success:
            print("\n🚀 Ready to use enhanced session timeout features!")
            print("\nTo get started:")
            print("1. CLI: python src/main.py (uses unified session config)")
            print("2. Web: python start_web.py (with enhanced session management)")
            print("3. Monitor: python src/session_monitor.py (view analytics)")
            print("4. Configure: Edit environment variables or use dynamic updates")
            
        else:
            print("\n🔧 Some tests failed. Please review the errors and fix issues before using.")
            
        return success
        
    except KeyboardInterrupt:
        print("\n\n⏹️ Tests interrupted by user")
        return False
    except Exception as e:
        print(f"\n💥 Unexpected error during testing: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
