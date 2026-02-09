"""Parser for Wells Fargo credit card statements."""
import pdfplumber
import re
from datetime import datetime
from dateutil import parser as date_parser
from parsers.base_parser import BaseParser


class WellsCreditParser(BaseParser):
    """Parser for Wells Fargo credit card PDF statements."""

    def can_parse(self, pdf_path: str) -> bool:
        """Check if this is a Wells Fargo credit card statement."""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                first_page = pdf.pages[0].extract_text()
                return 'WELLS FARGO' in first_page.upper() and 'VISA' in first_page.upper()
        except Exception:
            return False

    def parse(self, pdf_path: str) -> dict:
        """Parse Wells Fargo credit card statement."""
        with pdfplumber.open(pdf_path) as pdf:
            # Extract metadata from first page
            first_page_text = pdf.pages[0].extract_text()

            # Extract account number
            account_match = re.search(r'Account ending in (\d{4})', first_page_text)
            if not account_match:
                raise ValueError("Could not find account number")
            account_number = account_match.group(1)

            # Extract statement period
            period_match = re.search(
                r'Statement Period\s+(\d{1,2}/\d{1,2}/\d{4})\s+to\s+(\d{1,2}/\d{1,2}/\d{4})',
                first_page_text
            )
            if not period_match:
                raise ValueError("Could not find statement period")

            statement_start = date_parser.parse(period_match.group(1))
            statement_end = date_parser.parse(period_match.group(2))

            # Extract transactions from all pages
            transactions = []
            current_section = None  # Track if in Payments/Credits or Purchases section

            for page in pdf.pages[1:]:  # Skip first page (summary)
                page_text = page.extract_text()
                lines = page_text.split('\n')

                for line in lines:
                    # Check for section headers
                    if 'Payments and Other Credits' in line or 'PAYMENTS AND CREDITS' in line.upper():
                        current_section = 'credit'
                        continue
                    elif 'Purchases and Adjustments' in line or 'PURCHASES' in line.upper():
                        current_section = 'charge'
                        continue

                    # Match transaction pattern: MM/DD MM/DD Description Amount
                    trans_match = re.match(
                        r'(\d{1,2}/\d{1,2})\s+(\d{1,2}/\d{1,2})\s+(.+?)\s+([\d,]+\.\d{2})$',
                        line.strip()
                    )

                    if trans_match:
                        trans_date_str = trans_match.group(1)
                        post_date_str = trans_match.group(2)
                        description = trans_match.group(3).strip()
                        amount_str = trans_match.group(4).replace(',', '')

                        # Parse dates
                        trans_date = self._parse_date_with_year(
                            trans_date_str, statement_start, statement_end
                        )
                        post_date = self._parse_date_with_year(
                            post_date_str, statement_start, statement_end
                        )

                        amount = float(amount_str)

                        # Credits are positive, charges are negative
                        if current_section == 'charge':
                            amount = -amount

                        transactions.append({
                            'transaction_date': trans_date,
                            'post_date': post_date,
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

        # If statement spans year boundary, handle edge case
        if start_date.year != end_date.year:
            if month >= start_date.month:
                return datetime(start_date.year, month, day)
            else:
                return datetime(end_date.year, month, day)

        return try_date
