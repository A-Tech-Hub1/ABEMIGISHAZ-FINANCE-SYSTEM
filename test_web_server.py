#!/usr/bin/env python3

import sys
import os
import socket

# Add src directory to path first for our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
# Add web directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web'))

def get_local_ip():
    """Get the local IP address"""
    try:
        # Create a socket to get local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "192.168.142.180"  # Fallback to detected IP

def main():
    print("=" * 60)
    print("    ABEMIGISHAZ WEB SERVER TEST")
    print("=" * 60)
    
    try:
        # Test imports
        print("Testing imports...")
        from secure_config import secure_config
        print("✓ secure_config imported")
        
        from logging_config import log_app
        print("✓ logging_config imported")
        
        from backup_manager import backup_manager
        print("✓ backup_manager imported")
        
        from app import app
        print("✓ Flask app imported")
        
        # Get configuration
        web_config = secure_config.get_web_config()
        local_ip = get_local_ip()
        
        print("\n🔧 CONFIGURATION:")
        print(f"   Host: {web_config['host']}")
        print(f"   Port: {web_config['port']}")
        print(f"   Debug: {web_config['debug']}")
        print(f"   Local IP: {local_ip}")
        
        print("\n📍 CORRECT ACCESS URLS:")
        print(f"   🖥️  On this PC:")
        print(f"      http://localhost:{web_config['port']}")
        print(f"      http://127.0.0.1:{web_config['port']}")
        print(f"   📱 On smartphone (same WiFi):")
        print(f"      http://{local_ip}:{web_config['port']}")
        
        print("\n🚀 Starting web server...")
        print("   (Server will start in 3 seconds)")
        print("   Use Ctrl+C to stop the server")
        print("=" * 60)
        
        # Start the server
        app.run(
            debug=web_config['debug'], 
            host=web_config['host'], 
            port=web_config['port']
        )
        
    except ImportError as e:
        print(f"❌ Import Error: {e}")
        print("\nPossible solutions:")
        print("1. Make sure you're in the ABEMIGISHAZ directory")
        print("2. Check if all Python files exist in src/ folder")
        print("3. Verify Flask is installed: pip install Flask")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        print(f"Error type: {type(e).__name__}")

if __name__ == '__main__':
    main()
