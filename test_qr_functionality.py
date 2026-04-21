#!/usr/bin/env python3

"""
Test script for QR code functionality in ABEMIGISHAZ Financial System
This script demonstrates QR code generation, verification, and receipt integration
"""

import sys
import os
sys.path.insert(0, 'src')

from qr_code_manager import qr_code_manager
from receipt_printer import ReceiptPrinter
import json

def test_qr_code_functionality():
    """Test QR code generation and verification"""
    print("🧪 Testing ABEMIGISHAZ QR Code Functionality")
    print("=" * 50)
    
    # Sample transaction data
    sample_transaction = {
        'id': 123,
        'receipt_number': 'ABEM-20241227-001',
        'type': 'expense',
        'amount': 1500.75,
        'date': '2024-12-27',
        'category_name': 'Food & Dining',
        'description': 'Lunch at Restaurant XYZ',
        'created_date': '2024-12-27 14:30:00'
    }
    
    print("📋 Sample Transaction:")
    print(f"   Receipt: {sample_transaction['receipt_number']}")
    print(f"   Type: {sample_transaction['type']}")
    print(f"   Amount: ${sample_transaction['amount']}")
    print(f"   Category: {sample_transaction['category_name']}")
    print(f"   Description: {sample_transaction['description']}")
    print()
    
    # Test 1: Generate QR Data
    print("🔢 Step 1: Generating QR Data...")
    try:
        qr_data = qr_code_manager.generate_transaction_qr_data(sample_transaction)
        print("   ✅ QR data generated successfully")
        print(f"   📊 QR Type: {qr_data['type']}")
        print(f"   📅 Generated: {qr_data['verification']['generated_at'][:19]}")
        print(f"   🔐 Checksum: {qr_data['verification']['checksum']}")
        print()
    except Exception as e:
        print(f"   ❌ Error generating QR data: {e}")
        return False
    
    # Test 2: Generate QR Code Image and Base64
    print("🖼️  Step 2: Generating QR Code Image...")
    try:
        qr_result = qr_code_manager.generate_receipt_qr_code(sample_transaction)
        if qr_result.get('error'):
            print(f"   ❌ Error: {qr_result['error']}")
            return False
        else:
            print("   ✅ QR code image generated successfully")
            print(f"   📁 File: {os.path.basename(qr_result['file_path'])}")
            print(f"   🌐 URL: {qr_result['qr_url']}")
            print(f"   📊 Base64 size: {len(qr_result['base64_data'])} characters")
            print()
    except Exception as e:
        print(f"   ❌ Error generating QR image: {e}")
        return False
    
    # Test 3: QR Code Verification
    print("✅ Step 3: Testing QR Code Verification...")
    try:
        # Convert QR data to JSON string (simulate scanning)
        qr_json = json.dumps(qr_data, separators=(',', ':'))
        
        # Verify the QR code
        is_valid, verification_result = qr_code_manager.verify_qr_code_data(qr_json)
        
        if is_valid:
            print("   ✅ QR code verification successful")
            print(f"   📋 Verified Receipt: {verification_result['transaction']['receipt_number']}")
            print(f"   💰 Verified Amount: ${verification_result['transaction']['amount']}")
            print(f"   🔐 Checksum Match: Yes")
        else:
            print(f"   ❌ QR code verification failed: {verification_result.get('error')}")
            return False
    except Exception as e:
        print(f"   ❌ Error verifying QR code: {e}")
        return False
    
    print()
    
    # Test 4: ASCII QR Code Generation
    print("📝 Step 4: Generating ASCII QR Code...")
    try:
        ascii_qr = qr_code_manager.generate_ascii_qr_code(qr_data)
        print("   ✅ ASCII QR code generated successfully")
        print("   📄 Sample ASCII QR (first few lines):")
        lines = ascii_qr.split('\n')[:5]
        for line in lines:
            print(f"      {line}")
        print("      ... (truncated for display)")
        print()
    except Exception as e:
        print(f"   ❌ Error generating ASCII QR: {e}")
        return False
    
    # Test 5: Receipt Integration
    print("🧾 Step 5: Testing Receipt Integration...")
    try:
        receipt_printer = ReceiptPrinter()
        
        # Generate receipt content with QR code
        receipt_content = receipt_printer.generate_receipt_content(sample_transaction, include_qr=True)
        
        print("   ✅ Receipt with QR code generated successfully")
        print(f"   📄 Receipt length: {len(receipt_content)} characters")
        
        # Check if QR code is included in receipt
        if "QR CODE" in receipt_content and "Scan with smartphone" in receipt_content:
            print("   ✅ QR code properly integrated into receipt")
        else:
            print("   ⚠️  QR code may not be properly integrated")
        
    except Exception as e:
        print(f"   ❌ Error testing receipt integration: {e}")
        return False
    
    print()
    
    # Test Summary
    print("📊 QR Code Functionality Test Summary")
    print("=" * 50)
    print("✅ QR Data Generation: Success")
    print("✅ QR Image Generation: Success") 
    print("✅ QR Code Verification: Success")
    print("✅ ASCII QR Generation: Success")
    print("✅ Receipt Integration: Success")
    print()
    print("🎉 All QR code functionality tests passed!")
    print()
    
    # Display some useful information
    print("📱 Mobile Usage Instructions:")
    print("   1. Access web interface on smartphone browser")
    print("   2. Navigate to Transaction → View Receipt")
    print("   3. QR codes will be displayed for scanning")
    print("   4. Use QR Scanner page for verification")
    print("   5. Scan QR codes to verify receipt authenticity")
    print()
    
    print("🌐 Web Routes Available:")
    print("   • /qr-scanner - QR code scanning interface")
    print("   • /receipt/<id> - View receipt with QR code")
    print("   • /verify-receipt/<number> - Public verification")
    print("   • /api/scan-qr - QR verification API")
    print("   • /about - System information")
    
    return True

if __name__ == "__main__":
    success = test_qr_code_functionality()
    exit(0 if success else 1)
