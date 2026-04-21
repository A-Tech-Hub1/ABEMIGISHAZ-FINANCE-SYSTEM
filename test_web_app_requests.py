#!/usr/bin/env python3

import sys
import os
sys.path.insert(0, 'src')
sys.path.insert(0, 'web')

import requests
from datetime import datetime

def test_web_app_requests():
    """Test the actual Flask web app with HTTP requests"""
    
    print("="*60)
    print("TESTING ACTUAL WEB APP WITH HTTP REQUESTS")
    print("="*60)
    
    base_url = "http://localhost:5000"
    
    # Create a session to maintain cookies
    session = requests.Session()
    
    print("1. Testing if web server is running...")
    try:
        response = session.get(f"{base_url}/login")
        if response.status_code == 200:
            print("   ✅ Web server is running")
        else:
            print(f"   ❌ Web server returned status {response.status_code}")
            return
    except requests.exceptions.RequestException as e:
        print(f"   ❌ Cannot connect to web server: {e}")
        print("\n   💡 To test the web app, please:")
        print("      1. Open another terminal")
        print("      2. Navigate to the web directory: cd C:\\Users\\HomePC\\ABEMIGISHAZ\\web")
        print("      3. Run: python app.py")
        print("      4. Then run this test script again")
        return
    
    print("\n2. Login to the system...")
    try:
        # Get login page to see if we need CSRF token
        login_page = session.get(f"{base_url}/login")
        
        # Try to login (using default admin credentials)
        login_data = {
            'username': 'admin',
            'password': 'admin123'  # This might be different in your setup
        }
        
        login_response = session.post(f"{base_url}/login", data=login_data)
        
        if login_response.status_code == 200 and "dashboard" in login_response.url.lower():
            print("   ✅ Login successful")
        else:
            print("   ⚠️ Login may have failed or credentials need adjustment")
            print(f"      Status: {login_response.status_code}")
            print(f"      URL: {login_response.url}")
            # Continue anyway, might still work
        
    except Exception as e:
        print(f"   ❌ Login failed: {e}")
        return
    
    print("\n3. Testing transaction filtering...")
    
    # Test cases to simulate web form submissions
    test_cases = [
        {
            'name': 'Income filter only',
            'params': {
                'start_date': '',
                'end_date': '',
                'type': 'income',
                'search': ''
            }
        },
        {
            'name': 'Expense filter only', 
            'params': {
                'start_date': '',
                'end_date': '',
                'type': 'expense',
                'search': ''
            }
        },
        {
            'name': 'Date filter only',
            'params': {
                'start_date': '2025-08-01',
                'end_date': '2025-09-10',
                'type': '',
                'search': ''
            }
        },
        {
            'name': 'All empty (show all)',
            'params': {
                'start_date': '',
                'end_date': '',
                'type': '',
                'search': ''
            }
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n   {i}. {test_case['name']}:")
        print(f"      Parameters: {test_case['params']}")
        
        try:
            # Make GET request to transactions page with filter parameters
            response = session.get(f"{base_url}/transactions", params=test_case['params'])
            
            print(f"      HTTP Status: {response.status_code}")
            
            if response.status_code == 200:
                # Look for transaction data in the HTML response
                html_content = response.text
                
                # Count transaction rows in the HTML table
                # Look for transaction table rows (assuming table structure)
                import re
                
                # Look for transaction data patterns
                transaction_patterns = [
                    r'<tr[^>]*data-transaction-id',  # Table rows with transaction IDs
                    r'receipt-[A-Z0-9]+',  # Receipt numbers
                    r'UGX\s+[\d,]+',  # Currency amounts
                ]
                
                found_transactions = 0
                for pattern in transaction_patterns:
                    matches = re.findall(pattern, html_content, re.IGNORECASE)
                    if matches:
                        found_transactions = max(found_transactions, len(matches))
                        break
                
                print(f"      Transactions found in HTML: {found_transactions}")
                
                # Check for specific HTML content that indicates success
                if 'No transactions found' in html_content:
                    print("      ❌ 'No transactions found' message displayed")
                elif found_transactions > 0:
                    print("      ✅ Transactions displayed in page")
                else:
                    print("      ⚠️ Could not determine transaction count from HTML")
                    
                    # Look for error messages
                    if 'Error loading transactions' in html_content:
                        print("      ❌ Error message found in page")
                    elif 'transactions.html' in str(response.url):
                        print("      ✅ Correct template loaded")
            
            elif response.status_code == 302:
                print(f"      Redirected to: {response.headers.get('Location', 'Unknown')}")
            else:
                print(f"      ❌ Unexpected response status")
                
        except Exception as e:
            print(f"      ❌ Request failed: {e}")
    
    print(f"\n" + "="*60)
    print("Web app test completed!")
    print("="*60)

if __name__ == "__main__":
    test_web_app_requests()
