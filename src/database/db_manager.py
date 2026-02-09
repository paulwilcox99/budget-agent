"""Database operations and session management."""
import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base, Category, Statement, Transaction, CategoryRule, ManualCategorization


class DatabaseManager:
    """Manages database connection and operations."""

    def __init__(self, db_path='data/finance.db'):
        """Initialize database connection.

        Args:
            db_path: Path to SQLite database file
        """
        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

        self.db_path = db_path
        self.engine = create_engine(f'sqlite:///{db_path}')
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def get_session(self):
        """Get a new database session."""
        return self.Session()

    def initialize_categories(self, categories_config):
        """Initialize default categories from config.

        Args:
            categories_config: Dict with 'income' and 'expenses' lists
        """
        session = self.get_session()
        try:
            # Check if categories already exist
            if session.query(Category).count() > 0:
                return

            # Add income categories
            for name in categories_config.get('income', []):
                category = Category(name=name, category_type='income')
                session.add(category)

            # Add expense categories
            for name in categories_config.get('expenses', []):
                category = Category(name=name, category_type='expense')
                session.add(category)

            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def is_statement_processed(self, file_hash):
        """Check if statement with given hash already processed.

        Args:
            file_hash: SHA-256 hash of PDF file

        Returns:
            bool: True if already processed
        """
        session = self.get_session()
        try:
            return session.query(Statement).filter_by(file_hash=file_hash).count() > 0
        finally:
            session.close()

    def add_statement(self, statement_data):
        """Add a new statement to database.

        Args:
            statement_data: Dict with statement fields

        Returns:
            Statement: Created statement object
        """
        session = self.get_session()
        try:
            statement = Statement(**statement_data)
            session.add(statement)
            session.commit()
            session.refresh(statement)
            return statement
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def add_transactions(self, transactions_data):
        """Add transactions to database with duplicate detection.

        Args:
            transactions_data: List of transaction dicts

        Returns:
            Tuple[int, int]: (added_count, skipped_count)
        """
        session = self.get_session()
        added = 0
        skipped = 0

        try:
            for trans_data in transactions_data:
                # Check for duplicate
                existing = session.query(Transaction).filter_by(
                    transaction_date=trans_data['transaction_date'],
                    description=trans_data['description'],
                    amount=trans_data['amount'],
                    account_number=trans_data['account_number']
                ).first()

                if existing:
                    skipped += 1
                    continue

                transaction = Transaction(**trans_data)
                session.add(transaction)
                added += 1

            session.commit()
            return (added, skipped)
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_uncategorized_transactions(self):
        """Get all transactions without category assignment.

        Returns:
            List[Transaction]: Uncategorized transactions
        """
        session = self.get_session()
        try:
            return session.query(Transaction).filter(
                Transaction.category_id.is_(None)
            ).order_by(Transaction.transaction_date).all()
        finally:
            session.close()

    def get_categories(self, category_type=None):
        """Get all categories, optionally filtered by type.

        Args:
            category_type: 'income' or 'expense', or None for all

        Returns:
            List[Category]: Category objects
        """
        session = self.get_session()
        try:
            query = session.query(Category)
            if category_type:
                query = query.filter_by(category_type=category_type)
            return query.order_by(Category.name).all()
        finally:
            session.close()

    def add_category(self, name, category_type, parent_id=None):
        """Add a new category.

        Args:
            name: Category name
            category_type: 'income' or 'expense'
            parent_id: Optional parent category ID

        Returns:
            Category: Created category object
        """
        session = self.get_session()
        try:
            category = Category(name=name, category_type=category_type, parent_id=parent_id)
            session.add(category)
            session.commit()
            session.refresh(category)
            return category
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def categorize_transaction(self, transaction_id, category_id):
        """Assign category to transaction and record manual categorization.

        Args:
            transaction_id: Transaction ID
            category_id: Category ID
        """
        session = self.get_session()
        try:
            transaction = session.query(Transaction).get(transaction_id)
            transaction.category_id = category_id

            # Record manual categorization
            manual_cat = ManualCategorization(
                transaction_id=transaction_id,
                category_id=category_id
            )
            session.add(manual_cat)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_category_rules(self):
        """Get all category rules ordered by confidence.

        Returns:
            List[CategoryRule]: Rule objects
        """
        session = self.get_session()
        try:
            return session.query(CategoryRule).order_by(
                CategoryRule.confidence.desc()
            ).all()
        finally:
            session.close()

    def add_category_rule(self, pattern, category_id, match_type, confidence=1.0):
        """Add or update a category rule.

        Args:
            pattern: Pattern to match
            category_id: Category ID
            match_type: Type of match (exact, contains, etc.)
            confidence: Confidence score (0.0-1.0)
        """
        session = self.get_session()
        try:
            # Check if rule already exists
            existing = session.query(CategoryRule).filter_by(
                pattern=pattern,
                match_type=match_type
            ).first()

            if existing:
                if existing.category_id == category_id:
                    # Same category - increase confidence
                    existing.confidence = min(1.0, existing.confidence + 0.1)
                    existing.user_confirmed += 1
                else:
                    # Different category - decrease old confidence and create new
                    existing.confidence = max(0.0, existing.confidence - 0.2)
                    if existing.confidence < 0.3:
                        session.delete(existing)

                    new_rule = CategoryRule(
                        pattern=pattern,
                        category_id=category_id,
                        match_type=match_type,
                        confidence=confidence,
                        user_confirmed=1
                    )
                    session.add(new_rule)
            else:
                rule = CategoryRule(
                    pattern=pattern,
                    category_id=category_id,
                    match_type=match_type,
                    confidence=confidence,
                    user_confirmed=1
                )
                session.add(rule)

            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def update_rule_stats(self, rule_id):
        """Increment times_matched for a rule.

        Args:
            rule_id: Rule ID
        """
        session = self.get_session()
        try:
            rule = session.query(CategoryRule).get(rule_id)
            if rule:
                rule.times_matched += 1
                session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_transactions_for_period(self, start_date, end_date, category_id=None):
        """Get transactions for a date range.

        Args:
            start_date: Start datetime
            end_date: End datetime
            category_id: Optional category filter

        Returns:
            List[Transaction]: Transaction objects
        """
        session = self.get_session()
        try:
            from sqlalchemy.orm import joinedload
            query = session.query(Transaction).options(joinedload(Transaction.category)).filter(
                Transaction.transaction_date >= start_date,
                Transaction.transaction_date <= end_date
            )
            if category_id:
                query = query.filter_by(category_id=category_id)
            # Eagerly load the category relationship
            results = query.order_by(Transaction.transaction_date).all()
            # Access the category to load it while session is open
            for trans in results:
                _ = trans.category
            return results
        finally:
            session.close()
