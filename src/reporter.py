"""Monthly budget report generation."""
from datetime import datetime, timedelta
from collections import defaultdict
from tabulate import tabulate
from utils import format_currency, format_date


class Reporter:
    """Generate monthly budget reports."""

    def __init__(self, db_manager):
        """Initialize reporter.

        Args:
            db_manager: DatabaseManager instance
        """
        self.db_manager = db_manager

    def generate_monthly_report(self, year: int, month: int, output_format: str = 'text') -> str:
        """Generate monthly budget report.

        Args:
            year: Year (e.g., 2026)
            month: Month (1-12)
            output_format: Output format ('text' or 'csv')

        Returns:
            str: Formatted report
        """
        # Calculate date range
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(days=1)

        # Get all transactions for period
        transactions = self.db_manager.get_transactions_for_period(start_date, end_date)

        # Get all categories
        categories = self.db_manager.get_categories()
        category_map = {cat.id: cat for cat in categories}

        # Aggregate by category
        income_by_category = defaultdict(float)
        expense_by_category = defaultdict(float)
        uncategorized_income = 0.0
        uncategorized_expense = 0.0

        for trans in transactions:
            if trans.category_id:
                category = category_map[trans.category_id]
                if category.category_type == 'income':
                    income_by_category[category.name] += trans.amount
                else:
                    expense_by_category[category.name] += abs(trans.amount)
            else:
                # Uncategorized
                if trans.amount > 0:
                    uncategorized_income += trans.amount
                else:
                    uncategorized_expense += abs(trans.amount)

        # Build report
        if output_format == 'text':
            return self._format_text_report(
                year, month,
                income_by_category, expense_by_category,
                uncategorized_income, uncategorized_expense
            )
        else:
            return self._format_csv_report(
                year, month,
                income_by_category, expense_by_category,
                uncategorized_income, uncategorized_expense
            )

    def _format_text_report(self, year, month, income_by_cat, expense_by_cat,
                           uncat_income, uncat_expense):
        """Format report as text table."""
        lines = []
        lines.append(f"\n{'='*60}")
        lines.append(f"Budget Report - {datetime(year, month, 1).strftime('%B %Y')}")
        lines.append(f"{'='*60}\n")

        # Income section
        lines.append("INCOME")
        lines.append("-" * 60)
        income_data = []
        total_income = 0.0

        for category, amount in sorted(income_by_cat.items()):
            income_data.append([category, format_currency(amount)])
            total_income += amount

        if uncat_income > 0:
            income_data.append(["Uncategorized", format_currency(uncat_income)])
            total_income += uncat_income

        if income_data:
            lines.append(tabulate(income_data, headers=["Category", "Amount"],
                                tablefmt="simple"))
        else:
            lines.append("No income transactions")

        lines.append("-" * 60)
        lines.append(f"Total Income: {format_currency(total_income)}\n")

        # Expense section
        lines.append("EXPENSES")
        lines.append("-" * 60)
        expense_data = []
        total_expense = 0.0

        for category, amount in sorted(expense_by_cat.items()):
            expense_data.append([category, format_currency(amount)])
            total_expense += amount

        if uncat_expense > 0:
            expense_data.append(["Uncategorized", format_currency(uncat_expense)])
            total_expense += uncat_expense

        if expense_data:
            lines.append(tabulate(expense_data, headers=["Category", "Amount"],
                                tablefmt="simple"))
        else:
            lines.append("No expense transactions")

        lines.append("-" * 60)
        lines.append(f"Total Expenses: {format_currency(total_expense)}\n")

        # Summary
        lines.append("=" * 60)
        lines.append("SUMMARY")
        lines.append("=" * 60)
        net = total_income - total_expense
        lines.append(f"Total Income:    {format_currency(total_income)}")
        lines.append(f"Total Expenses:  {format_currency(total_expense)}")
        lines.append(f"Net:             {format_currency(net)}")
        lines.append("=" * 60 + "\n")

        return "\n".join(lines)

    def _format_csv_report(self, year, month, income_by_cat, expense_by_cat,
                          uncat_income, uncat_expense):
        """Format report as CSV."""
        lines = []
        lines.append(f"Budget Report - {datetime(year, month, 1).strftime('%B %Y')}")
        lines.append("")

        # Income
        lines.append("INCOME")
        lines.append("Category,Amount")
        total_income = 0.0

        for category, amount in sorted(income_by_cat.items()):
            lines.append(f"{category},{amount:.2f}")
            total_income += amount

        if uncat_income > 0:
            lines.append(f"Uncategorized,{uncat_income:.2f}")
            total_income += uncat_income

        lines.append(f"Total Income,{total_income:.2f}")
        lines.append("")

        # Expenses
        lines.append("EXPENSES")
        lines.append("Category,Amount")
        total_expense = 0.0

        for category, amount in sorted(expense_by_cat.items()):
            lines.append(f"{category},{amount:.2f}")
            total_expense += amount

        if uncat_expense > 0:
            lines.append(f"Uncategorized,{uncat_expense:.2f}")
            total_expense += uncat_expense

        lines.append(f"Total Expenses,{total_expense:.2f}")
        lines.append("")

        # Summary
        lines.append("SUMMARY")
        lines.append(f"Total Income,{total_income:.2f}")
        lines.append(f"Total Expenses,{total_expense:.2f}")
        lines.append(f"Net,{total_income - total_expense:.2f}")

        return "\n".join(lines)
