"""PDF parsers for various bank statement formats."""
from parsers.base_parser import BaseParser
from parsers.wells_credit import WellsCreditParser
from parsers.wells_checking import WellsCheckingParser
from parsers.bofa_credit import BofACreditParser

# Registry of available parsers
PARSERS = [
    WellsCreditParser(),
    WellsCheckingParser(),
    BofACreditParser(),
]

__all__ = ['BaseParser', 'PARSERS']
