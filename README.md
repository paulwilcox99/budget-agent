# Personal Finance Budgeting Tool

A Python CLI tool to parse bank/credit card statements (PDFs), automatically categorize transactions with machine learning, and generate monthly budget reports.

## Features

- **PDF Statement Parsing**: Automatically extract transactions from Wells Fargo (credit & checking) and Bank of America credit card statements
- **Smart Categorization**: Multi-tier matching system (exact, starts-with, contains, fuzzy, regex) with confidence scoring
- **Learning System**: Learns from your categorizations to automatically categorize future transactions
- **Duplicate Prevention**: SHA-256 file hashing and transaction deduplication
- **Monthly Reports**: Generate detailed income/expense breakdowns by category
- **Interactive CLI**: User-friendly command-line interface with colored output

## Installation

See [INSTALL.md](INSTALL.md) for detailed installation instructions.

**Quick start:**

```bash
# Install dependencies (requires pip/venv)
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Or use system Python if dependencies are installed
python3 src/main.py --help
```

**Initial setup:**

1. Place your PDF statements in the `statements/` directory
2. Run initial scan: `python3 src/main.py scan`
3. Categorize transactions: `python3 src/main.py categorize`

## Usage

### Import Statements
```bash
python src/main.py scan
```
Scans `statements/` directory for new PDFs and imports transactions into the database.

### Categorize Transactions
```bash
python src/main.py categorize
```
Interactively categorize uncategorized transactions. The system learns from your choices and auto-categorizes similar transactions in the future.

### Generate Monthly Report
```bash
# Current month
python src/main.py report

# Specific month
python src/main.py report 2026-01

# CSV format
python src/main.py report 2026-01 --format csv
```

### Manage Categories
```bash
# List all categories
python src/main.py list-categories

# Add new category
python src/main.py add-category "New Category" --type expense
```

### View Transactions
```bash
# Recent transactions
python src/main.py transactions

# Filter by date range
python src/main.py transactions --start 01/01/2026 --end 01/31/2026

# Filter by category
python src/main.py transactions --category "Food"
```

### Statistics
```bash
python src/main.py stats
```

## Project Structure

```
fin/
├── statements/              # PDF storage
├── src/
│   ├── main.py             # CLI entry point
│   ├── scanner.py          # PDF discovery & duplicate detection
│   ├── parsers/
│   │   ├── base_parser.py  # Abstract parser interface
│   │   ├── wells_credit.py # Wells Fargo credit card parser
│   │   ├── wells_checking.py # Wells Fargo checking parser
│   │   └── bofa_credit.py  # Bank of America credit parser
│   ├── database/
│   │   ├── models.py       # SQLAlchemy ORM models
│   │   └── db_manager.py   # Database operations
│   ├── categorizer.py      # Multi-tier matching + learning system
│   ├── reporter.py         # Monthly report generation
│   └── utils.py            # Utility functions
├── data/
│   └── finance.db          # SQLite database
├── config/
│   └── categories.yaml     # Default categories
├── requirements.txt
└── README.md
```

## How It Works

### Statement Parsing
Each statement type has a custom parser that extracts:
- Account information
- Statement period
- Transaction details (date, description, amount)

### Categorization Algorithm
Multi-tier matching in priority order:
1. **Exact match**: Full description match
2. **Starts-with**: Description begins with pattern (longest wins)
3. **Contains**: Merchant name extraction + pattern matching
4. **Fuzzy match**: 85% similarity threshold
5. **Regex patterns**: Custom regex rules
6. **Manual**: Interactive user prompt

### Learning System
When you categorize a transaction:
1. System extracts the merchant name (e.g., "SAFEWAY #3251" → "SAFEWAY")
2. Creates a "contains" rule with 0.8 confidence
3. Increases confidence on repeated matches
4. Decreases confidence on conflicts (category changes)

## Default Categories

**Income**: Payroll, Retirement, Investment Income, Refunds, Other Income

**Expenses**: Mortgage, Utilities, Healthcare, Property Tax/Insurance, Charity, Taxes, Car, Housing Support, Food, Travel, Entertainment, Home and Health, Clothing

Customize by editing `config/categories.yaml` or using `add-category` command.

## Database Schema

- **statements**: Tracks processed PDFs (file hash, account info, period)
- **transactions**: Core transaction data with unique constraint for duplicates
- **categories**: Hierarchical category system (income/expense)
- **category_rules**: Learned patterns with confidence scores
- **manual_categorizations**: Audit trail for user assignments

## Tips

- **Initial Setup**: Run `scan` then `categorize` to train the system
- **Monthly Workflow**: Add new statements → `scan` → `categorize` new transactions → `report`
- **Batch Processing**: The categorizer auto-applies learned rules first, then prompts for manual categorization
- **Duplicate Safety**: Safe to re-run `scan` - duplicates are automatically detected and skipped

## Supported Statement Formats

- Wells Fargo Credit Card
- Wells Fargo Checking
- Bank of America Credit Card

To add support for new statement types, create a new parser in `src/parsers/` implementing the `BaseParser` interface.

## License

MIT
