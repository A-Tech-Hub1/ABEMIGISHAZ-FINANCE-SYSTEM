#!/usr/bin/env python3

import socket
import subprocess
import platform

def get_local_ip():
    """Get the local IP address"""
    try:
        # Connect to a remote address to get local IP
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
        return local_ip
    except:
        return "127.0.0.1"

def check_port_open(host, port):
    """Check if a port is open"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(3)
            result = s.connect_ex((host, port))
            return result == 0
    except:
        return False

def main():
    print("=" * 60)
    print("ABEMIGISHAZ MOBILE ACCESS DIAGNOSTIC")
    print("=" * 60)
    
    # Get local IP
    local_ip = get_local_ip()
    port = 5000
    
    print(f"🖥️  Computer IP Address: {local_ip}")
    print(f"🌐 Web Server Port: {port}")
    
    # Test local connectivity
    local_accessible = check_port_open("127.0.0.1", port)
    network_accessible = check_port_open(local_ip, port)
    
    print(f"\n📊 CONNECTIVITY TEST RESULTS:")
    print(f"   ✅ Local access (localhost): {'WORKING' if local_accessible else '❌ FAILED'}")
    print(f"   {'✅' if network_accessible else '❌'} Network access: {'WORKING' if network_accessible else 'FAILED'}")
    
    if local_accessible and network_accessible:
        print(f"\n📱 MOBILE ACCESS URLs:")
        print(f"   Primary: http://{local_ip}:{port}/login")
        print(f"   Dashboard: http://{local_ip}:{port}")
        
        print(f"\n🔧 TROUBLESHOOTING:")
        print(f"   1. Make sure your phone is on the same WiFi network")
        print(f"   2. If still not working, try disabling Windows Firewall temporarily")
        print(f"   3. Some routers block device-to-device communication")
        
    elif local_accessible and not network_accessible:
        print(f"\n🔥 FIREWALL ISSUE DETECTED!")
        print(f"   The server works locally but not over network.")
        print(f"   Solution: Add Windows Firewall rule for port {port}")
        print(f"   Run as Administrator:")
        print(f"   netsh advfirewall firewall add rule name=\"ABEMIGISHAZ\" dir=in action=allow protocol=TCP localport={port}")
        
    else:
        print(f"\n❌ SERVER NOT RUNNING!")
        print(f"   The ABEMIGISHAZ web server is not responding.")
        print(f"   Make sure to run: python start_web.py")
    
    print("\n" + "=" * 60)

if __name__ == "__main__":
    main()
