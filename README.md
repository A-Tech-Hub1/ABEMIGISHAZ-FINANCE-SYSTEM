# ABEMIGISHAZ Financial Management System

A simple, yet powerful financial management system for tracking income, expenses, generating receipts, and creating financial reports.

## Features

✅ **Transaction Management**
- Add income and expense transactions
- Categorize transactions (Salary, Food, Transportation, etc.)
- Edit and delete transactions
- Search transactions by description, receipt number, or category

✅ **Receipt System**
- Auto-generate unique receipt numbers
- Print formatted receipts to console
- Save receipts as text files
- Reprint receipts by transaction ID or receipt number

✅ **Reporting System**
- Summary reports with financial overview
- Monthly reports with daily breakdown
- Yearly reports with monthly breakdown
- Category-wise spending analysis
- Custom date range reports

✅ **Data Management**
- SQLite database for reliable storage
- Automatic backup support
- Data validation and error handling

## Quick Start

### 1. Test the System
```bash
python test_system.py
```

### 2. Run the Application
```bash
cd src
python main.py
```

## File Structure

```
ABEMIGISHAZ/
├── src/                    # Source code
│   ├── main.py            # Main application interface
│   ├── database.py        # Database management
│   ├── transaction_manager.py  # Transaction operations
│   ├── receipt_printer.py # Receipt generation
│   └── report_generator.py    # Report creation
├── data/                  # Database files
├── reports/               # Generated reports
├── receipts/              # Printed receipts
├── config/                # Configuration files
│   └── config.json        # System settings
├── requirements.txt       # Python dependencies
├── test_system.py         # System test script
└── README.md             # This file
```

## Usage Guide

### Main Menu Options

1. **Add Income** - Record money received
2. **Add Expense** - Record money spent  
3. **View Transactions** - View transaction history
4. **View Balance Summary** - See financial overview
5. **Generate Reports** - Create detailed reports
6. **Print Receipt** - Reprint transaction receipts
7. **Search Transactions** - Find specific transactions
8. **Delete Transaction** - Remove transactions
9. **View Categories** - See available categories
0. **Exit** - Close the application

### Adding Transactions

1. Select "Add Income" or "Add Expense"
2. Enter the amount (must be positive)
3. Choose a category from the list
4. Add a description (optional)
5. Enter date (YYYY-MM-DD format) or use today's date
6. Choose whether to print receipt immediately

### Generating Reports

The system can generate several types of reports:

- **Summary Report**: Overall financial overview
- **Monthly Report**: Detailed breakdown for a specific month
- **Yearly Report**: Annual summary with monthly breakdown
- **Category Report**: Spending analysis by category

All reports can be viewed on screen and saved as text files.

### Receipt System

- Every transaction gets a unique receipt number (format: ABEM-YYYYMMDDHHMMSS)
- Receipts are automatically saved to the `receipts/` folder
- Receipts can be reprinted at any time using transaction ID or receipt number

## Database Schema

### Tables

1. **categories** - Income and expense categories
2. **transactions** - All financial transactions
3. **receipts** - Receipt printing history

### Default Categories

**Income Categories:**
- Salary
- Business Income  
- Investment Returns

**Expense Categories:**
- Food & Dining
- Transportation
- Utilities
- Healthcare
- Entertainment
- Shopping
- Miscellaneous

## Configuration

Edit `config/config.json` to customize:

- Currency symbol
- Date format
- Auto-save settings
- Report preferences
- Receipt settings

## Technical Requirements

- Python 3.6 or higher
- SQLite (included with Python)
- Windows/Linux/macOS compatible

## Troubleshooting

### Common Issues

1. **"Module not found" error**
   - Make sure you're running from the correct directory
   - Run `python test_system.py` first to verify setup

2. **Database permission errors**
   - Ensure the `data/` directory has write permissions
   - Try running as administrator if needed

3. **Date format errors**
   - Use YYYY-MM-DD format (e.g., 2024-08-29)
   - Leave empty to use current date

### Getting Help

1. Run the test script: `python test_system.py`
2. Check the console output for specific error messages
3. Verify all files are in the correct directories

## Future Enhancements

Potential improvements you can add:

- [ ] PDF receipt generation
- [ ] Excel report export
- [ ] Data visualization with charts
- [ ] Web-based interface
- [ ] Mobile app integration
- [ ] Cloud backup
- [ ] Multi-user support
- [ ] Budget planning features

---

**ABEMIGISHAZ Financial Management System v1.0**  
*Simple. Reliable. Effective.*
