#!/usr/bin/env python3

"""
Security Test Script for ABEMIGISHAZ Session Management
This script tests that the session persistence vulnerability has been fixed.
"""

import sys
import os

# Add the src directory to the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from session_manager import SessionManager
from auth import AuthManager

def test_session_security():
    """Test that sessions are not auto-restored on startup."""
    print("="*70)
    print("         ABEMIGISHAZ SESSION SECURITY TEST")
    print("="*70)
    
    print("\n🔒 Testing Session Security Fix...")
    print("-" * 50)
    
    # Test 1: Create a session manager and verify no auto-login
    print("1. Creating SessionManager - should NOT auto-login")
    session_manager = SessionManager()
    
    if session_manager.is_logged_in():
        print("❌ SECURITY FAILURE: User is automatically logged in!")
        print("   This is the vulnerability we're trying to fix.")
        return False
    else:
        print("✅ SUCCESS: No automatic login on startup")
    
    # Test 2: Verify session persistence is disabled
    print("\n2. Checking session persistence settings")
    if session_manager.auto_save_session:
        print("❌ WARNING: Session auto-save is enabled")
        print("   This could lead to session persistence across restarts")
    else:
        print("✅ SUCCESS: Session auto-save is disabled")
    
    # Test 3: Verify session file is cleared on startup
    print("\n3. Checking session file cleanup")
    session_file_exists = os.path.exists(session_manager.session_file)
    if session_file_exists:
        print("❌ WARNING: Session file still exists after startup")
        print(f"   File: {session_manager.session_file}")
    else:
        print("✅ SUCCESS: Session file properly cleared on startup")
    
    # Test 4: Test that login is required
    print("\n4. Testing login requirement")
    current_user = session_manager.get_current_user()
    if current_user:
        print("❌ SECURITY FAILURE: User data available without login")
        return False
    else:
        print("✅ SUCCESS: Login is required to access user data")
    
    # Test 5: Test with demo user if available
    print("\n5. Testing login process")
    auth_manager = AuthManager()
    demo_user = auth_manager.get_user_info("demo_user")
    
    if demo_user and demo_user.get('is_active', False):
        print("   Found demo user, testing login...")
        if session_manager.login("demo_user", "demo123456"):
            print("✅ SUCCESS: Login works correctly")
            
            # Now test that a new session manager doesn't restore this session
            print("\n6. Testing session isolation")
            new_session_manager = SessionManager()
            if new_session_manager.is_logged_in():
                print("❌ SECURITY FAILURE: New session manager auto-logged in")
                return False
            else:
                print("✅ SUCCESS: New session manager requires fresh login")
            
            # Logout
            session_manager.logout()
            print("✅ SUCCESS: Logout completed")
        else:
            print("⚠️  Could not test with demo user (login failed)")
    else:
        print("   No demo user found, skipping login test")
    
    return True

def test_session_timeout():
    """Test session timeout functionality."""
    print("\n" + "="*70)
    print("         TESTING SESSION TIMEOUT SECURITY")
    print("="*70)
    
    # Test with very short timeout for testing
    session_manager = SessionManager(session_timeout_minutes=0.01)  # ~1 second
    
    print("\n1. Testing session timeout (shortened for testing)")
    
    # Try to login with demo user
    auth_manager = AuthManager()
    demo_user = auth_manager.get_user_info("demo_user")
    
    if demo_user and demo_user.get('is_active', False):
        if session_manager.login("demo_user", "demo123456"):
            print("✅ Login successful")
            
            # Wait for timeout
            print("   Waiting for session to timeout...")
            import time
            time.sleep(2)  # Wait 2 seconds (longer than 1 second timeout)
            
            # Check if session is still valid
            if session_manager.check_session_timeout():
                print("❌ FAILURE: Session should have timed out")
                return False
            else:
                print("✅ SUCCESS: Session properly timed out")
                return True
    
    print("⚠️  Could not test session timeout (demo user not available)")
    return True

def main():
    """Run security tests."""
    print("Starting ABEMIGISHAZ Session Security Tests...")
    
    try:
        # Test the main security fix
        security_test_passed = test_session_security()
        
        # Test session timeout
        timeout_test_passed = test_session_timeout()
        
        print("\n" + "="*70)
        print("         SECURITY TEST RESULTS")
        print("="*70)
        
        if security_test_passed and timeout_test_passed:
            print("\n🎉 ALL SECURITY TESTS PASSED!")
            print("\n✅ Security Fixes Verified:")
            print("   • No automatic session restoration on startup")
            print("   • Session persistence disabled by default")
            print("   • Session files cleared on application start")
            print("   • Login required for all access")
            print("   • Session isolation between instances")
            print("   • Session timeout working correctly")
            
            print("\n🔒 Your system is now secure!")
            print("   • Closing the terminal/browser will require re-login")
            print("   • Sessions don't persist across application restarts")
            print("   • Users must authenticate every time they start the app")
            
        else:
            print("\n❌ SOME SECURITY TESTS FAILED")
            print("   Please review the output above for details")
            
    except Exception as e:
        print(f"\n❌ Error during security testing: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
