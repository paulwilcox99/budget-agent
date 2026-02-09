"""Parser for Wells Fargo checking account statements."""
import pdfplumber
import re
from datetime import datetime
from dateutil import parser as date_parser
from parsers.base_parser import BaseParser


class WellsCheckingParser(BaseParser):
    """Parser for Wells Fargo checking account PDF statements."""

    def can_parse(self, pdf_path: str) -> bool:
        """Check if this is a Wells Fargo checking statement."""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                first_page = pdf.pages[0].extract_text()
                return ('Wells Fargo' in first_page and 'Checking' in first_page)
        except Exception:
            return False

    def parse(self, pdf_path: str) -> dict:
        """Parse Wells Fargo checking account statement."""
        with pdfplumber.open(pdf_path) as pdf:
            # Get text from first two pages
            first_page_text = pdf.pages[0].extract_text()
            second_page_text = pdf.pages[1].extract_text() if len(pdf.pages) > 1 else ""

            # Extract account number from second page (where it appears)
            account_match = re.search(r'Account number:\s*(\d+)', second_page_text)
            if not account_match:
                raise ValueError("Could not find account number")
            account_number = account_match.group(1)[-4:]  # Last 4 digits

            # Extract statement period from balance section
            period_match = re.search(
                r'Beginning balance on (\d{1,2}/\d{1,2}).*?Ending balance on (\d{1,2}/\d{1,2})',
                second_page_text,
                re.DOTALL
            )
            if not period_match:
                raise ValueError("Could not find statement period")

            # Get year from statement date
            year_match = re.search(r'(\d{4})', first_page_text)
            year = int(year_match.group(1)) if year_match else datetime.now().year

            # Parse dates
            start_str = period_match.group(1) + '/' + str(year)
            end_str = period_match.group(2) + '/' + str(year)
            statement_start = date_parser.parse(start_str)
            statement_end = date_parser.parse(end_str)

            # Extract transactions from all pages
            transactions = []
            for page in pdf.pages[1:]:  # Skip first page (cover page)
                page_text = page.extract_text()

                # Look for transaction history section
                if 'Transaction history' not in page_text:
                    continue

                lines = page_text.split('\n')

                for line in lines:
                    # Match transaction pattern
                    # Format: MM/DD Description [CheckNum] Amount [Amount] Balance
                    # Examples:
                    # "12/1 St Tchrs Ret Sys Ret Benft 111725 xxxxx3081 Elsa Amboy 2,452.03"
                    # "12/1 Venmo Payment 251129 1046551670946 Elsa Amboy 4.00"
                    # "12/1 List Sotheby's I Web Pmts 120125 B73Wwd Paul Wilcox 1,950.00 12,963.23"

                    trans_match = re.match(r'^(\d{1,2}/\d{1,2})\s+(.+)', line.strip())
                    if not trans_match:
                        continue

                    date_str = trans_match.group(1)
                    rest = trans_match.group(2)

                    # Extract amounts (one or two numbers at the end)
                    amounts = re.findall(r'[\d,]+\.\d{2}', rest)
                    if not amounts:
                        continue

                    # Description is everything before the first amount
                    amount_pattern = r'\s+' + re.escape(amounts[0]) + r'.*$'
                    description = re.sub(amount_pattern, '', rest).strip()

                    # Parse date with year
                    trans_date = self._parse_date_with_year(
                        date_str, statement_start, statement_end
                    )

                    # Determine transaction amount and type
                    # If two amounts, first is transaction, second is balance
                    # If one amount, it could be deposit or withdrawal
                    trans_amount_str = amounts[0].replace(',', '')
                    amount = float(trans_amount_str)

                    # Determine if deposit or withdrawal from description keywords
                    desc_upper = description.upper()
                    is_deposit = any(keyword in desc_upper for keyword in [
                        'DEPOSIT', 'TRANSFER FROM', 'ZELLE FROM', 'PAYROLL',
                        'MOBILE DEPOSIT', 'ONLINE TRANSFER REF', 'BENFT',
                        'BENEFIT', 'RETIREMENT', 'RET SYS', 'INTEREST EARNED',
                        'DIVIDEND', 'REFUND', 'REIMBURSEMENT', 'CREDIT'
                    ])

                    if not is_deposit:
                        amount = -amount

                    # Determine transaction type
                    if 'CHECK' in desc_upper or re.search(r'^\d{3,4}\s+Check', description):
                        transaction_type = 'check'
                    elif 'ATM' in desc_upper:
                        transaction_type = 'atm'
                    elif 'ZELLE' in desc_upper or 'VENMO' in desc_upper:
                        transaction_type = 'transfer'
                    else:
                        transaction_type = 'debit'

                    transactions.append({
                        'transaction_date': trans_date,
                        'post_date': None,
                        'description': description,
                        'raw_description': description,
                        'amount': amount,
                        'transaction_type': transaction_type
                    })

            return {
                'account_type': 'checking',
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
