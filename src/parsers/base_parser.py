"""Abstract base class for PDF statement parsers."""
from abc import ABC, abstractmethod
from typing import Dict, List


class BaseParser(ABC):
    """Abstract parser interface for bank/credit card statements."""

    @abstractmethod
    def can_parse(self, pdf_path: str) -> bool:
        """Determine if this parser can handle the given PDF.

        Args:
            pdf_path: Path to PDF file

        Returns:
            bool: True if parser can handle this PDF
        """
        pass

    @abstractmethod
    def parse(self, pdf_path: str) -> Dict:
        """Parse PDF and extract statement data.

        Args:
            pdf_path: Path to PDF file

        Returns:
            Dict with keys:
                - account_type: 'credit' or 'checking'
                - account_number: Last 4 digits or full account number
                - statement_start: datetime object
                - statement_end: datetime object
                - transactions: List of transaction dicts with keys:
                    - transaction_date: datetime
                    - post_date: datetime (optional)
                    - description: str
                    - raw_description: str
                    - amount: float (negative=debit, positive=credit)
                    - transaction_type: str (optional)
        """
        pass

    def extract_merchant_name(self, description: str) -> str:
        """Extract merchant name from transaction description.

        Args:
            description: Raw transaction description

        Returns:
            str: Cleaned merchant name
        """
        # Remove common prefixes
        prefixes = ['TST*', 'TST ', 'SQ *', 'SQ ', 'AMZN*', 'AMZN ', 'DD *', 'DD ']
        desc = description
        for prefix in prefixes:
            if desc.startswith(prefix):
                desc = desc[len(prefix):]
                break

        # Split on common delimiters
        for delimiter in ['#', ' - ', '  ', ' CA', ' NY', ' TX', ' FL']:
            if delimiter in desc:
                desc = desc.split(delimiter)[0]
                break

        return desc.strip()
