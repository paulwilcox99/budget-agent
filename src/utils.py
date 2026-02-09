"""Utility functions for finance tool."""
import re


def extract_merchant_name(description: str) -> str:
    """Extract merchant name from transaction description.

    Args:
        description: Raw transaction description

    Returns:
        str: Cleaned merchant name
    """
    desc = description.upper()

    # Remove common prefixes
    prefixes = ['TST*', 'TST ', 'SQ *', 'SQ ', 'AMZN*', 'AMZN ', 'DD *', 'DD ', 'DEBIT CARD PURCHASE ']
    for prefix in prefixes:
        if desc.startswith(prefix):
            desc = desc[len(prefix):]
            break

    # Remove "WEB PMTS" pattern and everything after it
    desc = re.sub(r'\s+WEB PMTS.*$', '', desc, flags=re.IGNORECASE)

    # Remove "FROM" and everything after (for transfers)
    desc = re.sub(r'\s+FROM\s+.*$', '', desc, flags=re.IGNORECASE)

    # Remove "TO" and everything after (for Zelle/transfers)
    desc = re.sub(r'\s+TO\s+.*$', '', desc, flags=re.IGNORECASE)

    # Remove account numbers (xxxxx followed by digits)
    desc = re.sub(r'\s+X+\d+', '', desc, flags=re.IGNORECASE)

    # Remove common account holder name patterns at the end
    # Matches patterns like "PAUL WILCOX", "ELSA AMBOY", etc. (2-3 capitalized words at end)
    desc = re.sub(r'\s+[A-Z]+\s+[A-Z]+$', '', desc)
    desc = re.sub(r'\s+[A-Z]+\s+[A-Z]+\s+[A-Z]+$', '', desc)

    # Remove "authorized on" and everything after
    desc = re.sub(r'\s+AUTHORIZED\s+ON.*$', '', desc, flags=re.IGNORECASE)

    # Remove reference numbers and dates
    desc = re.sub(r'\s+\d{6,}', '', desc)  # Remove 6+ digit numbers
    desc = re.sub(r'\s+\d{2}/\d{2}(/\d{2,4})?', '', desc)  # Remove dates MM/DD or MM/DD/YY
    desc = re.sub(r'\s+REF\s*#?\s*\w+', '', desc, flags=re.IGNORECASE)  # Remove "REF #XXX"
    desc = re.sub(r'\s+ON\s+\d{2}/\d{2}', '', desc, flags=re.IGNORECASE)  # Remove "ON MM/DD"

    # Remove trailing single letters and common suffixes
    desc = re.sub(r'\s+[A-Z]$', '', desc)
    desc = re.sub(r',?\s+(INC|LLC|CORP|LTD|CO)\.?$', '', desc)

    # Split on common delimiters and take first meaningful part
    for delimiter in [' : ', '#', ' - ', '  ', ' CA ', ' NY ', ' TX ', ' FL ', ' WA ', ' OR ']:
        if delimiter in desc:
            parts = desc.split(delimiter)
            desc = parts[0]
            break

    # Remove extra whitespace and trim
    desc = ' '.join(desc.split()).strip()

    # Remove trailing punctuation
    desc = desc.rstrip('.,;:')

    return desc


def format_currency(amount: float) -> str:
    """Format amount as currency string.

    Args:
        amount: Dollar amount

    Returns:
        str: Formatted currency (e.g., "$1,234.56")
    """
    sign = '-' if amount < 0 else ''
    abs_amount = abs(amount)
    return f"{sign}${abs_amount:,.2f}"


def format_date(date) -> str:
    """Format datetime as MM/DD/YYYY string.

    Args:
        date: datetime object

    Returns:
        str: Formatted date
    """
    return date.strftime('%m/%d/%Y')
