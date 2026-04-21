#!/usr/bin/env python3

import sys
import os
from datetime import timedelta

# Add src directory to path to import our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from secure_config import secure_config

def test_session_configuration():
    """Test current session configuration"""
    print("Testing ABEMIGISHAZ Session Configuration")
    print("=" * 50)
    
    # Get session config
    session_config = secure_config.get_dynamic_session_config()
    
    print("Current Session Configuration:")
    for key, value in session_config.items():
        print(f"  {key}: {value}")
    
    print("\nKey Values:")
    print(f"  Web Regular Timeout: {session_config['web_regular_timeout_minutes']} minutes ({session_config['web_regular_timeout_minutes']/60:.1f} hours)")
    if session_config['web_regular_timeout_minutes'] == 10080:
        print("  ✅ 7-day session timeout is correctly configured")
    else:
        print("  ❌ Session timeout is NOT set to 7 days")
    
    # Test Flask cookie configuration
    print(f"\nFlask Cookie Max Age: {int(timedelta(days=7).total_seconds())} seconds ({int(timedelta(days=7).total_seconds())/86400:.1f} days)")
    
    # Check if session config file exists
    session_config_file = os.path.join("config", "session_config.json")
    if os.path.exists(session_config_file):
        print(f"✅ Session config file exists: {session_config_file}")
        with open(session_config_file, 'r') as f:
            content = f.read()
            print(f"File contents:\n{content}")
    else:
        print(f"❌ Session config file not found: {session_config_file}")

if __name__ == "__main__":
    test_session_configuration()
