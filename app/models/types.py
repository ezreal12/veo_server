"""
VEO Server - Custom SQLAlchemy Types

Platform-independent types for cross-database compatibility.
"""

from uuid import UUID
from sqlalchemy import String, TypeDecorator
from sqlalchemy.dialects.postgresql import UUID as PostgresUUID


class GUID(TypeDecorator):
    """Platform-independent GUID type.

    Uses PostgreSQL's UUID type when using PostgreSQL,
    otherwise uses String(36) for other databases (e.g., SQLite for testing).
    """

    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        """Load the appropriate type based on the database dialect."""
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PostgresUUID(as_uuid=True))
        else:
            return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        """Convert UUID to string when storing."""
        if value is None:
            return value
        elif dialect.name == "postgresql":
            return str(value) if not isinstance(value, UUID) else value
        else:
            return str(value) if isinstance(value, UUID) else value

    def process_result_value(self, value, dialect):
        """Convert string to UUID when retrieving."""
        if value is None:
            return value
        if isinstance(value, UUID):
            return value
        try:
            return UUID(value) if value else None
        except (ValueError, AttributeError):
            return value
