"""SQLAlchemy ORM models for finance database."""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint, create_engine
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker

Base = declarative_base()


class Statement(Base):
    """Tracks processed PDF statements to avoid duplicates."""
    __tablename__ = 'statements'

    id = Column(Integer, primary_key=True)
    filename = Column(String, nullable=False)
    file_hash = Column(String(64), unique=True, nullable=False)  # SHA-256
    account_type = Column(String, nullable=False)  # 'credit', 'checking'
    account_number = Column(String, nullable=False)
    statement_start = Column(DateTime, nullable=False)
    statement_end = Column(DateTime, nullable=False)
    processed_date = Column(DateTime, default=datetime.now, nullable=False)

    transactions = relationship('Transaction', back_populates='statement', cascade='all, delete-orphan')


class Category(Base):
    """Hierarchical category system for income/expense tracking."""
    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False, unique=True)
    parent_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    category_type = Column(String, nullable=False)  # 'income' or 'expense'
    created_date = Column(DateTime, default=datetime.now, nullable=False)

    __table_args__ = (
        CheckConstraint("category_type IN ('income', 'expense')", name='valid_category_type'),
    )

    parent = relationship('Category', remote_side=[id], backref='subcategories')
    transactions = relationship('Transaction', back_populates='category')
    rules = relationship('CategoryRule', back_populates='category', cascade='all, delete-orphan')
    manual_categorizations = relationship('ManualCategorization', back_populates='category', cascade='all, delete-orphan')


class Transaction(Base):
    """Core transaction data from bank/credit card statements."""
    __tablename__ = 'transactions'

    id = Column(Integer, primary_key=True)
    statement_id = Column(Integer, ForeignKey('statements.id'), nullable=False)
    transaction_date = Column(DateTime, nullable=False)
    post_date = Column(DateTime, nullable=True)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)  # negative=debit, positive=credit
    transaction_type = Column(String, nullable=True)
    account_type = Column(String, nullable=False)
    account_number = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=True)
    raw_description = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint('transaction_date', 'description', 'amount', 'account_number',
                        name='unique_transaction'),
    )

    statement = relationship('Statement', back_populates='transactions')
    category = relationship('Category', back_populates='transactions')
    manual_categorization = relationship('ManualCategorization', back_populates='transaction',
                                        uselist=False, cascade='all, delete-orphan')


class CategoryRule(Base):
    """Learned patterns for automatic categorization."""
    __tablename__ = 'category_rules'

    id = Column(Integer, primary_key=True)
    pattern = Column(String, nullable=False)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=False)
    match_type = Column(String, nullable=False)  # exact, contains, starts_with, fuzzy, regex
    confidence = Column(Float, default=1.0, nullable=False)
    times_matched = Column(Integer, default=0, nullable=False)
    user_confirmed = Column(Integer, default=0, nullable=False)  # boolean as int

    __table_args__ = (
        CheckConstraint("match_type IN ('exact', 'contains', 'starts_with', 'fuzzy', 'regex')",
                       name='valid_match_type'),
        CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name='valid_confidence'),
    )

    category = relationship('Category', back_populates='rules')


class ManualCategorization(Base):
    """Audit trail for user-provided category assignments."""
    __tablename__ = 'manual_categorizations'

    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey('transactions.id'), nullable=False, unique=True)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=False)
    categorized_date = Column(DateTime, default=datetime.now, nullable=False)

    transaction = relationship('Transaction', back_populates='manual_categorization')
    category = relationship('Category', back_populates='manual_categorizations')
