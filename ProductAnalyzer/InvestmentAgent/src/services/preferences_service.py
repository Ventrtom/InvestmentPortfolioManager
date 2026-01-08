"""
User Preferences Service - Manages user investment preferences and settings.

This service provides CRUD operations for user preferences including risk tolerance,
investment goals, and display settings.
"""

from typing import Optional, Dict, List, Any
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from loguru import logger

from src.data.models import UserPreferences
from src.data.database import get_session


class PreferencesService:
    """
    Service for managing user preferences.

    Handles creation, retrieval, and updates of user investment preferences,
    risk tolerance settings, and display preferences.
    """

    def __init__(self, db: Optional[Session] = None):
        """
        Initialize PreferencesService.

        Args:
            db: Optional SQLAlchemy session. If None, uses get_session()
        """
        self.db = db or get_session()
        logger.info("PreferencesService initialized")

    def get_preferences(self, user_id: str = "default") -> Optional[UserPreferences]:
        """
        Get user preferences by user_id.

        Args:
            user_id: User identifier (defaults to "default" for single-user mode)

        Returns:
            UserPreferences object or None if not found
        """
        try:
            preferences = self.db.query(UserPreferences).filter(
                UserPreferences.user_id == user_id
            ).first()

            if preferences:
                logger.debug(f"Retrieved preferences for user: {user_id}")
            else:
                logger.warning(f"No preferences found for user: {user_id}")

            return preferences

        except Exception as e:
            logger.error(f"Error retrieving preferences for {user_id}: {e}")
            return None

    def get_or_create_preferences(self, user_id: str = "default") -> UserPreferences:
        """
        Get existing preferences or create default preferences if none exist.

        Args:
            user_id: User identifier

        Returns:
            UserPreferences object (either existing or newly created)
        """
        preferences = self.get_preferences(user_id)

        if preferences is None:
            logger.info(f"Creating default preferences for user: {user_id}")
            preferences = self.create_default_preferences(user_id)

        return preferences

    def create_default_preferences(self, user_id: str = "default") -> UserPreferences:
        """
        Create default preferences for a new user.

        Args:
            user_id: User identifier

        Returns:
            Newly created UserPreferences object
        """
        try:
            preferences = UserPreferences(
                user_id=user_id,
                risk_tolerance="balanced",
                investment_goals=["growth", "income"],
                time_horizon_years=10,
                base_currency="USD",
                benchmark_ticker="SPY",
                alert_threshold_percent=10.0,
                enable_notifications=1,
                decimal_places=2,
                date_format="%Y-%m-%d"
            )

            self.db.add(preferences)
            self.db.commit()
            self.db.refresh(preferences)

            logger.success(f"Created default preferences for user: {user_id}")
            return preferences

        except IntegrityError as e:
            self.db.rollback()
            logger.warning(f"Preferences already exist for {user_id}, retrieving existing")
            return self.get_preferences(user_id)

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to create default preferences: {e}")
            raise

    def update_preferences(
        self,
        user_id: str = "default",
        **kwargs
    ) -> Optional[UserPreferences]:
        """
        Update user preferences.

        Args:
            user_id: User identifier
            **kwargs: Fields to update (risk_tolerance, investment_goals, etc.)

        Returns:
            Updated UserPreferences object or None on error
        """
        try:
            preferences = self.get_or_create_preferences(user_id)

            # Update allowed fields
            allowed_fields = {
                'risk_tolerance', 'investment_goals', 'time_horizon_years',
                'base_currency', 'benchmark_ticker', 'alert_threshold_percent',
                'enable_notifications', 'decimal_places', 'date_format'
            }

            updated_fields = []
            for key, value in kwargs.items():
                if key in allowed_fields and hasattr(preferences, key):
                    setattr(preferences, key, value)
                    updated_fields.append(key)
                else:
                    logger.warning(f"Ignoring unknown preference field: {key}")

            if updated_fields:
                self.db.commit()
                self.db.refresh(preferences)
                logger.success(f"Updated preferences for {user_id}: {updated_fields}")
            else:
                logger.info(f"No valid fields to update for {user_id}")

            return preferences

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to update preferences for {user_id}: {e}")
            return None

    def get_risk_tolerance(self, user_id: str = "default") -> str:
        """
        Get user's risk tolerance setting.

        Args:
            user_id: User identifier

        Returns:
            Risk tolerance level: "conservative", "balanced", or "aggressive"
        """
        preferences = self.get_or_create_preferences(user_id)
        return preferences.risk_tolerance

    def get_investment_goals(self, user_id: str = "default") -> List[str]:
        """
        Get user's investment goals.

        Args:
            user_id: User identifier

        Returns:
            List of investment goals (e.g., ["growth", "income"])
        """
        preferences = self.get_or_create_preferences(user_id)
        return preferences.investment_goals or ["growth"]

    def get_base_currency(self, user_id: str = "default") -> str:
        """
        Get user's preferred base currency.

        Args:
            user_id: User identifier

        Returns:
            Currency code (e.g., "USD")
        """
        preferences = self.get_or_create_preferences(user_id)
        return preferences.base_currency

    def get_benchmark_ticker(self, user_id: str = "default") -> str:
        """
        Get user's preferred benchmark ticker for comparisons.

        Args:
            user_id: User identifier

        Returns:
            Benchmark ticker (e.g., "SPY")
        """
        preferences = self.get_or_create_preferences(user_id)
        return preferences.benchmark_ticker

    def get_preferences_dict(self, user_id: str = "default") -> Dict[str, Any]:
        """
        Get user preferences as a dictionary.

        Args:
            user_id: User identifier

        Returns:
            Dictionary of all preference settings
        """
        preferences = self.get_or_create_preferences(user_id)

        return {
            "user_id": preferences.user_id,
            "risk_tolerance": preferences.risk_tolerance,
            "investment_goals": preferences.investment_goals,
            "time_horizon_years": preferences.time_horizon_years,
            "base_currency": preferences.base_currency,
            "benchmark_ticker": preferences.benchmark_ticker,
            "alert_threshold_percent": preferences.alert_threshold_percent,
            "enable_notifications": bool(preferences.enable_notifications),
            "decimal_places": preferences.decimal_places,
            "date_format": preferences.date_format,
            "created_at": preferences.created_at,
            "updated_at": preferences.updated_at,
        }

    def delete_preferences(self, user_id: str) -> bool:
        """
        Delete user preferences.

        Args:
            user_id: User identifier

        Returns:
            True if deleted successfully, False otherwise
        """
        try:
            preferences = self.get_preferences(user_id)

            if preferences:
                self.db.delete(preferences)
                self.db.commit()
                logger.success(f"Deleted preferences for user: {user_id}")
                return True
            else:
                logger.warning(f"No preferences to delete for user: {user_id}")
                return False

        except Exception as e:
            self.db.rollback()
            logger.error(f"Failed to delete preferences for {user_id}: {e}")
            return False
