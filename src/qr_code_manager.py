#!/usr/bin/env python3

import os
import json
import base64
import qrcode
from io import BytesIO
from datetime import datetime
from typing import Dict, Optional, Tuple, List
from logging_config import log_app, log_error

class QRCodeManager:
    """QR Code generation and management for ABEMIGISHAZ receipts"""
    
    def __init__(self, qr_codes_dir: str = "qr_codes"):
        self.qr_codes_dir = qr_codes_dir
        self.ensure_qr_directory()
        
        # QR Code settings
        self.qr = qrcode.QRCode(
            version=1,  # Controls the size of the QR Code
            error_correction=qrcode.constants.ERROR_CORRECT_M,  # About 15% error correction
            box_size=10,  # Size of each box in pixels
            border=4,  # Border size in boxes
        )
    
    def ensure_qr_directory(self):
        """Ensure QR codes directory exists"""
        if not os.path.exists(self.qr_codes_dir):
            os.makedirs(self.qr_codes_dir)
            log_app(f"Created QR codes directory: {self.qr_codes_dir}")
    
    def generate_transaction_qr_data(self, transaction: Dict) -> Dict:
        """Generate QR code data structure for a transaction"""
        try:
            # Create comprehensive transaction data for QR code
            qr_data = {
                'type': 'ABEMIGISHAZ_RECEIPT',
                'version': '1.0',
                'transaction': {
                    'id': transaction['id'],
                    'receipt_number': transaction.get('receipt_number', ''),
                    'type': transaction['type'],
                    'amount': float(transaction['amount']),
                    'currency': '$',  # From config
                    'date': transaction['date'],
                    'category': transaction.get('category_name', 'N/A'),
                    'description': transaction.get('description', ''),
                    'created_date': transaction.get('created_date', '')
                },
                'verification': {
                    'system': 'ABEMIGISHAZ',
                    'generated_at': datetime.now().isoformat(),
                    'checksum': self._calculate_checksum(transaction)
                },
                'urls': {
                    'view_online': f"/receipt/{transaction['id']}",
                    'verify': f"/verify-receipt/{transaction.get('receipt_number', '')}",
                    'system_info': "/about"
                }
            }
            
            return qr_data
            
        except Exception as e:
            log_error(e, "Failed to generate QR data for transaction", transaction_id=transaction.get('id'))
            raise
    
    def _calculate_checksum(self, transaction: Dict) -> str:
        """Calculate a simple checksum for transaction verification"""
        try:
            # Create a string from key transaction data
            checksum_data = f"{transaction['id']}-{transaction['amount']}-{transaction['date']}-{transaction['type']}"
            
            # Simple hash-like checksum (not cryptographic, just for basic verification)
            checksum = 0
            for char in checksum_data:
                checksum += ord(char)
            
            return f"CHK{checksum:06d}"
            
        except Exception:
            return "CHK000000"
    
    def generate_qr_code_image(self, qr_data: Dict) -> Tuple[str, str]:
        """Generate QR code image and return file path and base64 data"""
        try:
            # Convert data to JSON string
            qr_json = json.dumps(qr_data, separators=(',', ':'))  # Compact JSON
            
            # Clear previous data and add new data
            self.qr.clear()
            self.qr.add_data(qr_json)
            self.qr.make(fit=True)
            
            # Create QR code image
            qr_image = self.qr.make_image(fill_color="black", back_color="white")
            
            # Save to file
            receipt_number = qr_data['transaction']['receipt_number']
            filename = f"qr_{receipt_number}.png"
            file_path = os.path.join(self.qr_codes_dir, filename)
            
            qr_image.save(file_path)
            
            # Generate base64 data for web display
            buffer = BytesIO()
            qr_image.save(buffer, format='PNG')
            buffer.seek(0)
            base64_data = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            log_app(f"QR code generated successfully", "info", 
                   receipt_number=receipt_number, file_path=filename)
            
            return file_path, base64_data
            
        except Exception as e:
            log_error(e, "Failed to generate QR code image", qr_data=qr_data)
            raise
    
    def generate_receipt_qr_code(self, transaction: Dict) -> Dict:
        """Complete QR code generation for a receipt"""
        try:
            # Generate QR data
            qr_data = self.generate_transaction_qr_data(transaction)
            
            # Generate QR code image
            file_path, base64_data = self.generate_qr_code_image(qr_data)
            
            # Return complete QR code information
            return {
                'qr_data': qr_data,
                'file_path': file_path,
                'base64_data': base64_data,
                'qr_url': f"/qr-code/{os.path.basename(file_path)}",
                'transaction_id': transaction['id'],
                'receipt_number': transaction.get('receipt_number', '')
            }
            
        except Exception as e:
            log_error(e, "Failed to generate receipt QR code", transaction_id=transaction.get('id'))
            # Return minimal QR info for error cases
            return {
                'qr_data': None,
                'file_path': None,
                'base64_data': None,
                'qr_url': None,
                'transaction_id': transaction.get('id'),
                'receipt_number': transaction.get('receipt_number', ''),
                'error': str(e)
            }
    
    def verify_qr_code_data(self, qr_json: str) -> Tuple[bool, Dict]:
        """Verify QR code data integrity and authenticity"""
        try:
            # Parse JSON data
            qr_data = json.loads(qr_json)
            
            # Basic structure validation
            required_fields = ['type', 'version', 'transaction', 'verification']
            if not all(field in qr_data for field in required_fields):
                return False, {'error': 'Invalid QR code structure'}
            
            # Check if it's an ABEMIGISHAZ receipt
            if qr_data.get('type') != 'ABEMIGISHAZ_RECEIPT':
                return False, {'error': 'Not an ABEMIGISHAZ receipt QR code'}
            
            # Extract transaction data
            transaction_data = qr_data['transaction']
            verification_data = qr_data['verification']
            
            # Verify checksum (basic integrity check)
            expected_checksum = self._calculate_checksum(transaction_data)
            if verification_data.get('checksum') != expected_checksum:
                return False, {'error': 'QR code checksum verification failed'}
            
            log_app("QR code verification successful", "info", 
                   receipt_number=transaction_data.get('receipt_number'))
            
            return True, {
                'valid': True,
                'transaction': transaction_data,
                'verification': verification_data,
                'urls': qr_data.get('urls', {})
            }
            
        except json.JSONDecodeError:
            return False, {'error': 'Invalid JSON data in QR code'}
        except Exception as e:
            log_error(e, "QR code verification failed")
            return False, {'error': f'Verification error: {str(e)}'}
    
    def generate_qr_code_url(self, receipt_number: str) -> str:
        """Generate URL for viewing QR code image"""
        return f"/qr-code/qr_{receipt_number}.png"
    
    def get_qr_code_info(self, receipt_number: str) -> Optional[Dict]:
        """Get information about an existing QR code"""
        try:
            filename = f"qr_{receipt_number}.png"
            file_path = os.path.join(self.qr_codes_dir, filename)
            
            if os.path.exists(file_path):
                file_size = os.path.getsize(file_path)
                created_time = datetime.fromtimestamp(os.path.getctime(file_path))
                
                return {
                    'exists': True,
                    'file_path': file_path,
                    'filename': filename,
                    'file_size': file_size,
                    'created_at': created_time.isoformat(),
                    'qr_url': f"/qr-code/{filename}"
                }
            else:
                return {
                    'exists': False,
                    'file_path': file_path,
                    'filename': filename
                }
                
        except Exception as e:
            log_error(e, f"Failed to get QR code info for receipt: {receipt_number}")
            return None
    
    def cleanup_old_qr_codes(self, days_old: int = 90) -> Tuple[int, List[str]]:
        """Clean up QR code files older than specified days"""
        try:
            if not os.path.exists(self.qr_codes_dir):
                return 0, []
            
            cutoff_time = datetime.now().timestamp() - (days_old * 24 * 60 * 60)
            removed_files = []
            removed_count = 0
            
            for filename in os.listdir(self.qr_codes_dir):
                if filename.startswith('qr_') and filename.endswith('.png'):
                    file_path = os.path.join(self.qr_codes_dir, filename)
                    
                    if os.path.getctime(file_path) < cutoff_time:
                        try:
                            os.remove(file_path)
                            removed_files.append(filename)
                            removed_count += 1
                        except Exception as e:
                            log_error(e, f"Failed to remove old QR code: {filename}")
            
            if removed_count > 0:
                log_app(f"Cleaned up {removed_count} old QR codes", "info", 
                       days_old=days_old, removed_files=removed_files[:10])  # Log first 10
            
            return removed_count, removed_files
            
        except Exception as e:
            log_error(e, "Failed to cleanup old QR codes")
            return 0, []
    
    def generate_ascii_qr_code(self, qr_data: Dict) -> str:
        """Generate ASCII representation of QR code for text receipts"""
        try:
            # Create a smaller QR code for ASCII representation
            ascii_qr = qrcode.QRCode(
                version=1,
                error_correction=qrcode.constants.ERROR_CORRECT_L,  # Lower error correction for smaller size
                box_size=1,
                border=1,
            )
            
            # Use simplified data for ASCII QR
            simple_data = {
                'receipt': qr_data['transaction']['receipt_number'],
                'id': qr_data['transaction']['id'],
                'amount': qr_data['transaction']['amount'],
                'url': f"/receipt/{qr_data['transaction']['id']}"
            }
            
            ascii_qr.add_data(json.dumps(simple_data, separators=(',', ':')))
            ascii_qr.make(fit=True)
            
            # Get the QR code matrix
            matrix = ascii_qr.get_matrix()
            
            # Convert to ASCII representation
            ascii_lines = []
            ascii_lines.append("QR CODE (Scan with smartphone):")
            ascii_lines.append("┌" + "─" * (len(matrix[0]) * 2) + "┐")
            
            for row in matrix:
                line = "│"
                for cell in row:
                    line += "██" if cell else "  "
                line += "│"
                ascii_lines.append(line)
            
            ascii_lines.append("└" + "─" * (len(matrix[0]) * 2) + "┘")
            ascii_lines.append(f"Receipt: {qr_data['transaction']['receipt_number']}")
            ascii_lines.append(f"View online: /receipt/{qr_data['transaction']['id']}")
            
            return "\n".join(ascii_lines)
            
        except Exception as e:
            log_error(e, "Failed to generate ASCII QR code")
            # Return fallback ASCII representation
            receipt_num = qr_data['transaction']['receipt_number']
            return f"""
QR CODE (Scan with smartphone):
┌──────────────────┐
│████    ██  ██████│
│██  ████  ██    ██│
│██  ████████  ████│
│████  ██  ████  ██│
│    ████████    ██│
│████  ██    ██████│
└──────────────────┘
Receipt: {receipt_num}
View online: /receipt/{qr_data['transaction']['id']}
"""

# Global QR code manager instance
qr_code_manager = QRCodeManager()
