"""Main CLI entry point for personal finance tool."""
import os
import sys
import click
import yaml
from datetime import datetime
from colorama import init, Fore, Style
from tabulate import tabulate

# Initialize colorama
init(autoreset=True)

# Add src to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_manager import DatabaseManager
from scanner import scan_statements_directory, import_statement
from categorizer import Categorizer
from reporter import Reporter
from utils import format_currency, format_date


# Global database manager
db_manager = None


def get_db_manager():
    """Get or create database manager instance."""
    global db_manager
    if db_manager is None:
        # Determine project root (parent of src/)
        src_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(src_dir)
        db_path = os.path.join(project_root, 'data', 'finance.db')

        db_manager = DatabaseManager(db_path)

        # Initialize categories if needed
        config_path = os.path.join(project_root, 'config', 'categories.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                categories_config = yaml.safe_load(f)
            db_manager.initialize_categories(categories_config)

    return db_manager


@click.group()
def cli():
    """Personal Finance Budgeting Tool - Manage your finances from the command line."""
    pass


@cli.command()
@click.option('--force', is_flag=True, help='Re-scan all statements (ignore processed flag)')
def scan(force):
    """Scan statements/ directory for new PDFs and import transactions."""
    db = get_db_manager()

    # Determine statements directory
    src_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(src_dir)
    statements_dir = os.path.join(project_root, 'statements')

    if not os.path.exists(statements_dir):
        click.echo(f"{Fore.RED}Error: statements/ directory not found")
        return

    click.echo(f"{Fore.CYAN}Scanning {statements_dir} for PDF statements...")

    # Scan for new statements
    new_statements = scan_statements_directory(statements_dir, db)

    if not new_statements:
        click.echo(f"{Fore.GREEN}No new statements found")
        return

    click.echo(f"{Fore.YELLOW}Found {len(new_statements)} new statement(s)")

    # Import each statement
    total_added = 0
    total_skipped = 0

    for file_path, file_hash, parsed_data in new_statements:
        filename = parsed_data['filename']
        click.echo(f"\n{Fore.CYAN}Importing {filename}...")
        click.echo(f"  Account: {parsed_data['account_type']} ending in {parsed_data['account_number']}")
        click.echo(f"  Period: {format_date(parsed_data['statement_start'])} to {format_date(parsed_data['statement_end'])}")
        click.echo(f"  Transactions: {len(parsed_data['transactions'])}")

        added, skipped = import_statement(db, parsed_data)
        total_added += added
        total_skipped += skipped

        click.echo(f"  {Fore.GREEN}Added: {added}, Skipped: {skipped}")

    click.echo(f"\n{Fore.GREEN}Import complete!")
    click.echo(f"Total transactions added: {total_added}")
    click.echo(f"Total transactions skipped (duplicates): {total_skipped}")

    # Check for uncategorized transactions
    uncategorized = db.get_uncategorized_transactions()
    if uncategorized:
        click.echo(f"\n{Fore.YELLOW}{len(uncategorized)} transactions need categorization")
        click.echo(f"Run '{Fore.CYAN}fin categorize{Fore.YELLOW}' to categorize them")


@cli.command()
@click.option('--batch-size', default=50, help='Number of transactions to categorize')
def categorize(batch_size):
    """Interactively categorize uncategorized transactions."""
    db = get_db_manager()
    categorizer = Categorizer(db)

    # First, try to auto-categorize using learned rules
    click.echo(f"{Fore.CYAN}Applying learned categorization rules...")
    auto_categorized = categorizer.apply_rules_to_uncategorized(batch_size=100)
    if auto_categorized > 0:
        click.echo(f"{Fore.GREEN}Auto-categorized {auto_categorized} transactions")

    # Get remaining uncategorized transactions
    uncategorized = db.get_uncategorized_transactions()

    if not uncategorized:
        click.echo(f"{Fore.GREEN}All transactions are categorized!")
        return

    click.echo(f"\n{Fore.YELLOW}{len(uncategorized)} transactions need manual categorization")
    click.echo(f"Categorizing up to {batch_size} transactions...\n")

    # Get categories
    categories = db.get_categories()
    income_categories = [c for c in categories if c.category_type == 'income']
    expense_categories = [c for c in categories if c.category_type == 'expense']

    # Process transactions
    for i, transaction in enumerate(uncategorized[:batch_size]):
        click.echo(f"{Fore.CYAN}Transaction {i+1}/{min(batch_size, len(uncategorized))}")
        click.echo(f"Date: {format_date(transaction.transaction_date)}")
        click.echo(f"Description: {transaction.description}")
        click.echo(f"Amount: {format_currency(transaction.amount)}")
        click.echo(f"Account: {transaction.account_type} ending in {transaction.account_number}")

        # Suggest category based on rules
        suggestion = categorizer.categorize(transaction)
        if suggestion:
            cat_id, reason, confidence = suggestion
            suggested_cat = next((c for c in categories if c.id == cat_id), None)
            if suggested_cat:
                click.echo(f"{Fore.YELLOW}Suggested: {suggested_cat.name} ({reason}, {confidence:.0%} confidence)")

        click.echo("")

        # Determine which category list to show
        if transaction.amount > 0:
            click.echo(f"{Fore.GREEN}Income Categories:")
            cat_list = income_categories
        else:
            click.echo(f"{Fore.RED}Expense Categories:")
            cat_list = expense_categories

        # Display categories
        for idx, cat in enumerate(cat_list, 1):
            click.echo(f"  {idx}. {cat.name}")

        click.echo(f"  0. Skip")
        click.echo(f"  n. New category")
        click.echo(f"  q. Quit")

        # Get user input
        choice = click.prompt("\nSelect category", type=str)

        if choice.lower() == 'q':
            click.echo(f"\n{Fore.YELLOW}Exiting categorization...")
            remaining = len(uncategorized) - (i + 1)
            if remaining > 0:
                click.echo(f"{remaining} transactions still need categorization")
                click.echo(f"Run '{Fore.CYAN}fin categorize{Fore.YELLOW}' again to continue")
            break
        elif choice.lower() == 'n':
            # Create new category
            cat_name = click.prompt("Category name")
            cat_type = 'income' if transaction.amount > 0 else 'expense'

            # Check if category already exists
            existing = [c for c in categories if c.name.lower() == cat_name.lower()]
            if existing:
                category = existing[0]
                click.echo(f"{Fore.YELLOW}Category '{cat_name}' already exists, using it")
            else:
                try:
                    category = db.add_category(cat_name, cat_type)
                    click.echo(f"{Fore.GREEN}Created new category '{cat_name}'")
                except Exception as e:
                    click.echo(f"{Fore.RED}Error creating category: {e}")
                    click.echo(f"{Fore.YELLOW}Skipped")
                    click.echo("\n" + "-" * 60 + "\n")
                    continue

            db.categorize_transaction(transaction.id, category.id)
            categorizer.learn_from_categorization(transaction, category.id)
            click.echo(f"{Fore.GREEN}Categorized as '{category.name}'")
        elif choice == '0':
            click.echo(f"{Fore.YELLOW}Skipped")
        else:
            try:
                idx = int(choice)
                if 1 <= idx <= len(cat_list):
                    selected_cat = cat_list[idx - 1]
                    db.categorize_transaction(transaction.id, selected_cat.id)
                    categorizer.learn_from_categorization(transaction, selected_cat.id)
                    click.echo(f"{Fore.GREEN}Categorized as '{selected_cat.name}'")
                else:
                    click.echo(f"{Fore.RED}Invalid choice, skipped")
            except ValueError:
                click.echo(f"{Fore.RED}Invalid input, skipped")

        click.echo("\n" + "-" * 60 + "\n")

    # Show remaining count
    remaining = len(uncategorized) - batch_size
    if remaining > 0:
        click.echo(f"\n{Fore.YELLOW}{remaining} transactions still need categorization")
        click.echo(f"Run '{Fore.CYAN}fin categorize{Fore.YELLOW}' again to continue")
    else:
        click.echo(f"\n{Fore.GREEN}All uncategorized transactions processed!")


@cli.command()
@click.argument('month', required=False)
@click.option('--format', 'output_format', default='text', type=click.Choice(['text', 'csv']),
              help='Output format')
def report(month, output_format):
    """Generate monthly budget report. MONTH format: YYYY-MM (default: current month)."""
    db = get_db_manager()
    reporter = Reporter(db)

    # Parse month argument
    if month:
        try:
            year, month_num = map(int, month.split('-'))
        except ValueError:
            click.echo(f"{Fore.RED}Error: Month must be in YYYY-MM format (e.g., 2026-01)")
            return
    else:
        now = datetime.now()
        year = now.year
        month_num = now.month

    # Generate report
    try:
        report_text = reporter.generate_monthly_report(year, month_num, output_format)
        click.echo(report_text)
    except Exception as e:
        click.echo(f"{Fore.RED}Error generating report: {e}")


@cli.command()
@click.argument('name')
@click.option('--type', 'cat_type', required=True, type=click.Choice(['income', 'expense']),
              help='Category type')
def add_category(name, cat_type):
    """Add a new category."""
    db = get_db_manager()

    try:
        category = db.add_category(name, cat_type)
        click.echo(f"{Fore.GREEN}Created {cat_type} category: {name}")
    except Exception as e:
        click.echo(f"{Fore.RED}Error: {e}")


@cli.command()
def list_categories():
    """List all categories."""
    db = get_db_manager()
    categories = db.get_categories()

    income_cats = [c for c in categories if c.category_type == 'income']
    expense_cats = [c for c in categories if c.category_type == 'expense']

    click.echo(f"\n{Fore.GREEN}Income Categories:")
    for cat in sorted(income_cats, key=lambda c: c.name):
        click.echo(f"  {cat.name}")

    click.echo(f"\n{Fore.RED}Expense Categories:")
    for cat in sorted(expense_cats, key=lambda c: c.name):
        click.echo(f"  {cat.name}")

    click.echo("")


@cli.command()
@click.option('--start', help='Start date (MM/DD/YYYY)')
@click.option('--end', help='End date (MM/DD/YYYY)')
@click.option('--category', help='Category name filter')
@click.option('--limit', default=50, help='Maximum number of transactions to show')
def transactions(start, end, category, limit):
    """List transactions with optional filters."""
    db = get_db_manager()

    # Parse dates
    start_date = datetime.strptime(start, '%m/%d/%Y') if start else datetime(2000, 1, 1)
    end_date = datetime.strptime(end, '%m/%d/%Y') if end else datetime.now()

    # Get category ID if specified
    category_id = None
    if category:
        categories = db.get_categories()
        matching = [c for c in categories if c.name.lower() == category.lower()]
        if matching:
            category_id = matching[0].id
        else:
            click.echo(f"{Fore.RED}Error: Category '{category}' not found")
            return

    # Get transactions
    trans_list = db.get_transactions_for_period(start_date, end_date, category_id)

    if not trans_list:
        click.echo(f"{Fore.YELLOW}No transactions found")
        return

    # Format as table
    data = []
    for trans in trans_list[:limit]:
        cat_name = trans.category.name if trans.category else 'Uncategorized'
        data.append([
            format_date(trans.transaction_date),
            trans.description[:40],
            format_currency(trans.amount),
            cat_name,
            trans.account_type
        ])

    headers = ["Date", "Description", "Amount", "Category", "Account"]
    click.echo(f"\n{Fore.CYAN}Transactions ({len(trans_list)} total, showing {len(data)}):")
    click.echo(tabulate(data, headers=headers, tablefmt="simple"))

    if len(trans_list) > limit:
        click.echo(f"\n{Fore.YELLOW}Showing first {limit} of {len(trans_list)} transactions")
        click.echo(f"Use --limit to show more")


@cli.command()
def stats():
    """Show database statistics."""
    db = get_db_manager()
    session = db.get_session()

    try:
        from database.models import Statement, Transaction, Category, CategoryRule

        stmt_count = session.query(Statement).count()
        trans_count = session.query(Transaction).count()
        cat_count = session.query(Category).count()
        rule_count = session.query(CategoryRule).count()
        uncat_count = session.query(Transaction).filter(Transaction.category_id.is_(None)).count()

        click.echo(f"\n{Fore.CYAN}Database Statistics:")
        click.echo(f"  Statements imported: {stmt_count}")
        click.echo(f"  Total transactions: {trans_count}")
        click.echo(f"  Categories: {cat_count}")
        click.echo(f"  Learned rules: {rule_count}")
        click.echo(f"  Uncategorized transactions: {uncat_count}")

        if trans_count > 0:
            pct_categorized = ((trans_count - uncat_count) / trans_count) * 100
            click.echo(f"  Categorization rate: {pct_categorized:.1f}%")

        click.echo("")
    finally:
        session.close()


if __name__ == '__main__':
    cli()
