"""Transaction categorization with learning system."""
import re
from rapidfuzz import fuzz
from typing import Optional, Tuple
from utils import extract_merchant_name


class Categorizer:
    """Multi-tier categorization system with learning."""

    def __init__(self, db_manager):
        """Initialize categorizer.

        Args:
            db_manager: DatabaseManager instance
        """
        self.db_manager = db_manager
        self._rules_cache = None

    def _load_rules(self):
        """Load category rules from database and cache them."""
        if self._rules_cache is None:
            self._rules_cache = self.db_manager.get_category_rules()
        return self._rules_cache

    def categorize(self, transaction) -> Optional[Tuple[int, str, float]]:
        """Attempt to categorize a transaction using learned rules.

        Args:
            transaction: Transaction object

        Returns:
            Optional tuple: (category_id, match_reason, confidence) or None
        """
        description = transaction.description.upper()
        merchant = extract_merchant_name(description)
        rules = self._load_rules()

        # 1. Exact match
        for rule in rules:
            if rule.match_type == 'exact' and rule.pattern.upper() == description:
                if rule.confidence >= 0.7:
                    return (rule.category_id, f"Exact match: {rule.pattern}", rule.confidence)

        # 2. Starts-with match (longest wins)
        starts_matches = []
        for rule in rules:
            if rule.match_type == 'starts_with' and description.startswith(rule.pattern.upper()):
                starts_matches.append((rule, len(rule.pattern)))

        if starts_matches:
            # Sort by pattern length (longest first)
            starts_matches.sort(key=lambda x: x[1], reverse=True)
            best_rule = starts_matches[0][0]
            if best_rule.confidence >= 0.7:
                return (best_rule.category_id, f"Starts with: {best_rule.pattern}", best_rule.confidence)

        # 3. Contains match (check merchant name)
        for rule in rules:
            if rule.match_type == 'contains':
                if rule.pattern.upper() in merchant:
                    if rule.confidence >= 0.7:
                        return (rule.category_id, f"Contains: {rule.pattern}", rule.confidence)

        # 4. Fuzzy match
        for rule in rules:
            if rule.match_type == 'fuzzy':
                score = fuzz.ratio(rule.pattern.upper(), merchant)
                if score >= 85 and rule.confidence >= 0.7:
                    return (rule.category_id, f"Fuzzy match: {rule.pattern} ({score}%)", rule.confidence)

        # 5. Regex match
        for rule in rules:
            if rule.match_type == 'regex':
                try:
                    if re.search(rule.pattern, description, re.IGNORECASE):
                        if rule.confidence >= 0.7:
                            return (rule.category_id, f"Regex match: {rule.pattern}", rule.confidence)
                except re.error:
                    continue

        return None

    def learn_from_categorization(self, transaction, category_id):
        """Learn a new rule from user categorization.

        Args:
            transaction: Transaction object
            category_id: Category ID assigned by user
        """
        # Extract merchant name
        merchant = extract_merchant_name(transaction.description)

        # Create a "contains" rule for the merchant
        if len(merchant) > 3:  # Only create rule if merchant name is meaningful
            self.db_manager.add_category_rule(
                pattern=merchant,
                category_id=category_id,
                match_type='contains',
                confidence=0.8
            )

            # Invalidate cache
            self._rules_cache = None

    def apply_rules_to_uncategorized(self, batch_size: int = 50) -> int:
        """Apply learned rules to uncategorized transactions.

        Args:
            batch_size: Number of transactions to process

        Returns:
            int: Number of transactions categorized
        """
        uncategorized = self.db_manager.get_uncategorized_transactions()
        categorized_count = 0

        for transaction in uncategorized[:batch_size]:
            result = self.categorize(transaction)
            if result:
                category_id, reason, confidence = result
                # Auto-categorize if confidence is high enough
                if confidence >= 0.8:
                    self.db_manager.categorize_transaction(transaction.id, category_id)
                    categorized_count += 1

        return categorized_count
