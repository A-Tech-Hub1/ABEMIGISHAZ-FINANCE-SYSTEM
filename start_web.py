#!/usr/bin/env python3

import sys
import os

# Add src directory to path first for our modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
# Add web directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'web'))

def check_flask_installed():
    """Check if Flask is installed"""
    try:
        import flask
        print(f"✓ Flask {flask.__version__} is installed")
        return True
    except ImportError:
        print("❌ Flask is not installed!")
        print("\nTo install Flask, run:")
        print("pip install Flask==2.3.3")
        print("\nOr install all requirements:")
        print("pip install -r requirements.txt")
        return False

def main():
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='ABEMIGISHAZ Web Interface Launcher')
    parser.add_argument('--no-browser', action='store_true', help='Don\'t auto-open browser')
    parser.add_argument('--quiet', '-q', action='store_true', help='Minimal output')
    args = parser.parse_args()
    
    if not args.quiet:
        print("="*60)
        print("    ABEMIGISHAZ WEB INTERFACE LAUNCHER")
        print("="*60)
    
    # Check dependencies
    if not check_flask_installed():
        return
    
    if not args.quiet:
        print("\nStarting ABEMIGISHAZ Web Interface...")
        print("Features: Dashboard • Transactions • Reports • Analytics • QR Codes")
    
    try:
        # Import secure config and logging
        from secure_config import secure_config
        from logging_config import log_app
        from backup_manager import backup_manager
        
        # Import and run the Flask app
        from app import app
        
        # Get web configuration
        web_config = secure_config.get_web_config()
        
        # Perform auto backup before starting
        if not args.quiet:
            print("Checking for automatic backup...")
        backup_success, backup_message = backup_manager.auto_backup()
        if not args.quiet:
            if backup_success:
                print(f"✓ {backup_message}")
            else:
                print(f"⚠ Backup warning: {backup_message}")
        
        # Determine the main URL
        main_url = f"http://localhost:{web_config['port']}"
        
        if not args.quiet:
            print("\nWeb server starting...")
            print(f"\n🌐 PRIMARY ACCESS: {main_url}")
            print("\n📱 For mobile access, use your computer's IP address")
            print("\n⚠️  Note: Only open ONE browser tab to avoid confusion")
            print("\nPress Ctrl+C to stop the server")
            print("="*60)
        else:
            print(f"ABEMIGISHAZ Web Interface: {main_url}")
        
        # Auto-open browser if requested
        if not args.no_browser:
            try:
                import webbrowser
                import threading
                import time
                
                def open_browser():
                    # Wait a moment for server to start
                    time.sleep(2)
                    try:
                        # Open only the main URL in the default browser
                        webbrowser.open(main_url, new=0)  # new=0 uses existing browser window/tab if possible
                        if not args.quiet:
                            print(f"\n🌐 Opened {main_url} in your default browser")
                    except Exception as e:
                        if not args.quiet:
                            print(f"\n⚠️  Could not auto-open browser: {e}")
                            print(f"Please manually open: {main_url}")
                
                # Start browser opener in background
                browser_thread = threading.Thread(target=open_browser)
                browser_thread.daemon = True
                browser_thread.start()
                
            except ImportError:
                if not args.quiet:
                    print(f"\n⚠️  Auto-browser opening not available")
                    print(f"Please manually open: {main_url}")
        
        # Log startup
        log_app("Web server starting", "info", 
               host=web_config['host'], 
               port=web_config['port'], 
               debug=web_config['debug'])
        
        # Start the Flask app
        app.run(
            debug=web_config['debug'], 
            host=web_config['host'], 
            port=web_config['port'],
            use_reloader=False  # Disable reloader to prevent duplicate processes
        )
        
    except ImportError as e:
        print(f"❌ Error importing Flask app: {e}")
        print("Please make sure all files are in place and Flask is installed.")
    except Exception as e:
        print(f"❌ Error starting web server: {e}")

if __name__ == '__main__':
    main()
