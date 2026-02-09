# Quick Start Guide

This guide will get you up and running with the Personal Finance Budgeting Tool.

## Step 1: Install Dependencies

You have a few options:

### Option A: Virtual Environment (Recommended)
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Option B: System-wide Installation
```bash
pip3 install --user -r requirements.txt
```

### Option C: On Ubuntu/Debian (if you need pip)
```bash
sudo apt-get install python3-pip python3-venv
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Step 2: Verify Installation

```bash
python3 -c "import click, pdfplumber, sqlalchemy; print('Ready to go!')"
```

## Step 3: Import Your First Statements

Place your PDF bank statements in the `statements/` directory (you already have 3 PDFs there).

```bash
# Scan and import all PDFs
python3 src/main.py scan
```

You should see output like:
```
Scanning statements/ for PDF statements...
Found 3 new statement(s)

Importing Wells123125.pdf...
  Account: credit ending in 1234
  Period: 01/01/2026 to 01/25/2026
  Transactions: 42
  Added: 42, Skipped: 0
...
```

## Step 4: Categorize Transactions

```bash
# Start interactive categorization
python3 src/main.py categorize
```

The tool will:
1. Auto-categorize transactions it can match with learned rules
2. Prompt you to categorize remaining transactions
3. Learn from your choices to auto-categorize similar future transactions

Example interaction:
```
Transaction 1/15
Date: 01/15/2026
Description: SAFEWAY #3251
Amount: -$45.67
Account: credit ending in 1234

Expense Categories:
  1. Mortgage
  2. Cell Phone
  3. Food
  ...

Select category: 3
Categorized as 'Food'
```

## Step 5: Generate Reports

```bash
# Current month report
python3 src/main.py report

# Specific month
python3 src/main.py report 2026-01

# CSV format
python3 src/main.py report 2026-01 --format csv
```

## Additional Commands

### View Statistics
```bash
python3 src/main.py stats
```

### List All Categories
```bash
python3 src/main.py list-categories
```

### Add a New Category
```bash
python3 src/main.py add-category "Subscriptions" --type expense
```

### View Transactions
```bash
# Recent transactions
python3 src/main.py transactions

# Filter by date
python3 src/main.py transactions --start 01/01/2026 --end 01/31/2026

# Filter by category
python3 src/main.py transactions --category Food
```

## Monthly Workflow

Once set up, your monthly workflow is simple:

1. **Download** new bank statements as PDFs
2. **Drop** them in the `statements/` directory
3. **Scan**: `python3 src/main.py scan`
4. **Categorize**: `python3 src/main.py categorize` (only new transactions)
5. **Report**: `python3 src/main.py report`

The categorization gets smarter over time as the system learns from your choices!

## Tips

- **First Time**: Expect to categorize many transactions manually - the system needs to learn
- **After Training**: The system will auto-categorize 80%+ of transactions
- **Duplicates**: Safe to re-scan - duplicates are automatically detected and skipped
- **New Merchants**: When you see a new merchant, categorize it once - future transactions will be auto-categorized
- **Errors**: If a transaction is miscategorized, re-run `categorize` to fix it

## Supported Statement Types

Currently supports:
- Wells Fargo Credit Card
- Wells Fargo Checking
- Bank of America Credit Card

If you have other statement types, you can add parsers in `src/parsers/`.

## Database Location

All data is stored in `data/finance.db` (SQLite database). You can:
- Back it up by copying the file
- Query it directly with any SQLite tool
- Reset everything by deleting it and re-running `scan`

## Need Help?

Run any command with `--help`:
```bash
python3 src/main.py --help
python3 src/main.py scan --help
python3 src/main.py categorize --help
```
