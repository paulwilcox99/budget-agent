"""Parser for Bank of America credit card statements."""
import pdfplumber
import re
from datetime import datetime, timedelta
from dateutil import parser as date_parser
from parsers.base_parser import BaseParser


class BofACreditParser(BaseParser):
    """Parser for Bank of America credit card PDF statements."""

    def can_parse(self, pdf_path: str) -> bool:
        """Check if this is a Bank of America credit card statement."""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                first_page = pdf.pages[0].extract_text()
                return 'Bank of America' in first_page and 'Account#' in first_page
        except Exception:
            return False

    def parse(self, pdf_path: str) -> dict:
        """Parse Bank of America credit card statement."""
        with pdfplumber.open(pdf_path) as pdf:
            # Extract metadata from first page
            first_page_text = pdf.pages[0].extract_text()

            # Extract account number - format: "Account# 4147 3420 9543 2300"
            account_match = re.search(r'Account#\s*([\d\s]+)', first_page_text)
            if not account_match:
                raise ValueError("Could not find account number")
            account_number = account_match.group(1).replace(' ', '')[-4:]

            # Extract statement period - format: "December 22 - January 21, 2026"
            period_match = re.search(
                r'([A-Za-z]+\s+\d{1,2})\s*-\s*([A-Za-z]+\s+\d{1,2},\s*\d{4})',
                first_page_text
            )
            if period_match:
                # Parse end date first to get year
                end_date_str = period_match.group(2)
                statement_end = date_parser.parse(end_date_str)

                # Parse start date and add year
                start_date_str = period_match.group(1)
                statement_start = date_parser.parse(start_date_str + f", {statement_end.year}")

                # If start month > end month, subtract a year from start
                if statement_start.month > statement_end.month:
                    statement_start = statement_start.replace(year=statement_end.year - 1)
            else:
                raise ValueError("Could not find statement period")

            # Extract transactions from all pages
            transactions = []
            current_section = None  # Track if in Payments/Credits or Purchases section

            for page in pdf.pages[1:]:  # Skip first page
                page_text = page.extract_text()
                lines = page_text.split('\n')

                for line in lines:
                    # Check for section headers
                    line_upper = line.upper()
                    if 'PAYMENTS AND OTHER CREDITS' in line_upper or 'PAYMENTS AND CREDITS' in line_upper:
                        current_section = 'credit'
                        continue
                    elif 'PURCHASES AND ADJUSTMENTS' in line_upper or 'PURCHASE' in line_upper:
                        current_section = 'charge'
                        continue

                    # Match transaction pattern: MM/DD Description Amount
                    # Example: "01/15 AMAZON.COM*ABC123DEF 45.99"
                    trans_match = re.match(
                        r'(\d{1,2}/\d{1,2})\s+(.+?)\s+([\d,]+\.\d{2})$',
                        line.strip()
                    )

                    if trans_match:
                        trans_date_str = trans_match.group(1)
                        description = trans_match.group(2).strip()
                        amount_str = trans_match.group(3).replace(',', '')

                        # Parse dates
                        trans_date = self._parse_date_with_year(
                            trans_date_str, statement_start, statement_end
                        )

                        amount = float(amount_str)

                        # Credits are positive, charges are negative
                        if current_section == 'charge':
                            amount = -amount

                        transactions.append({
                            'transaction_date': trans_date,
                            'post_date': None,
                            'description': description,
                            'raw_description': description,
                            'amount': amount,
                            'transaction_type': current_section or 'unknown'
                        })

            return {
                'account_type': 'credit',
                'account_number': account_number,
                'statement_start': statement_start,
                'statement_end': statement_end,
                'transactions': transactions
            }

    def _parse_date_with_year(self, date_str: str, start_date: datetime, end_date: datetime) -> datetime:
        """Parse MM/DD date string with year inferred from statement period."""
        month, day = map(int, date_str.split('/'))

        # Try with end year first
        try_date = datetime(end_date.year, month, day)
        if start_date <= try_date <= end_date:
            return try_date

        # Try with start year
        try_date = datetime(start_date.year, month, day)
        if start_date <= try_date <= end_date:
            return try_date

        # Handle year boundary
        if start_date.year != end_date.year:
            if month >= start_date.month:
                return datetime(start_date.year, month, day)
            else:
                return datetime(end_date.year, month, day)

        return try_date
