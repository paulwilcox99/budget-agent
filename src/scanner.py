"""PDF statement scanner with duplicate detection."""
import os
import hashlib
from typing import List, Tuple
from parsers import PARSERS


def calculate_file_hash(file_path: str) -> str:
    """Calculate SHA-256 hash of a file.

    Args:
        file_path: Path to file

    Returns:
        str: Hex digest of SHA-256 hash
    """
    sha256 = hashlib.sha256()
    with open(file_path, 'rb') as f:
        while chunk := f.read(8192):
            sha256.update(chunk)
    return sha256.hexdigest()


def scan_statements_directory(directory: str, db_manager) -> List[Tuple[str, str, dict]]:
    """Scan directory for PDF statements and identify new ones.

    Args:
        directory: Path to statements directory
        db_manager: DatabaseManager instance

    Returns:
        List of tuples: (file_path, file_hash, parsed_data) for new statements
    """
    new_statements = []

    # Find all PDF files
    pdf_files = [f for f in os.listdir(directory) if f.lower().endswith('.pdf')]

    for pdf_file in pdf_files:
        file_path = os.path.join(directory, pdf_file)

        # Calculate hash
        file_hash = calculate_file_hash(file_path)

        # Check if already processed
        if db_manager.is_statement_processed(file_hash):
            continue

        # Try to parse with available parsers
        parsed_data = None
        for parser in PARSERS:
            try:
                if parser.can_parse(file_path):
                    parsed_data = parser.parse(file_path)
                    parsed_data['filename'] = pdf_file
                    parsed_data['file_hash'] = file_hash
                    break
            except Exception as e:
                print(f"Warning: Parser {parser.__class__.__name__} failed for {pdf_file}: {e}")
                continue

        if parsed_data:
            new_statements.append((file_path, file_hash, parsed_data))
        else:
            print(f"Warning: No parser could handle {pdf_file}")

    return new_statements


def import_statement(db_manager, parsed_data: dict) -> Tuple[int, int]:
    """Import a statement and its transactions into database.

    Args:
        db_manager: DatabaseManager instance
        parsed_data: Parsed statement data from parser

    Returns:
        Tuple[int, int]: (transactions_added, transactions_skipped)
    """
    # Create statement record
    statement_data = {
        'filename': parsed_data['filename'],
        'file_hash': parsed_data['file_hash'],
        'account_type': parsed_data['account_type'],
        'account_number': parsed_data['account_number'],
        'statement_start': parsed_data['statement_start'],
        'statement_end': parsed_data['statement_end']
    }

    statement = db_manager.add_statement(statement_data)

    # Prepare transactions
    transactions_data = []
    for trans in parsed_data['transactions']:
        trans_data = {
            'statement_id': statement.id,
            'transaction_date': trans['transaction_date'],
            'post_date': trans.get('post_date'),
            'description': trans['description'],
            'raw_description': trans['raw_description'],
            'amount': trans['amount'],
            'transaction_type': trans.get('transaction_type'),
            'account_type': parsed_data['account_type'],
            'account_number': parsed_data['account_number'],
            'category_id': None
        }
        transactions_data.append(trans_data)

    # Add transactions
    added, skipped = db_manager.add_transactions(transactions_data)

    return (added, skipped)
