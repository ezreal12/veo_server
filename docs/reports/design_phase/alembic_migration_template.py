"""
Alembic Migration Template for Veo Server Database

Usage:
1. Create migration: alembic revision --autogenerate -m "description"
2. Edit the created file in alembic/versions/
3. Apply migration: alembic upgrade head
4. Rollback migration: alembic downgrade -1

Template structure:
- upgrade(): Apply changes (forward migration)
- downgrade(): Revert changes (backward migration)
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# Revision identifiers
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Forward migration: Create users table
    
    Migration Strategy:
    1. Create table with all constraints
    2. Create indexes separately (better for large tables)
    3. Add triggers
    """
    
    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), 
                  server_default=sa.text('gen_random_uuid()'), 
                  nullable=False),
        sa.Column('email', sa.VARCHAR(255), nullable=False),
        sa.Column('password_hash', sa.VARCHAR(255), nullable=False),
        sa.Column('username', sa.VARCHAR(100), nullable=False),
        sa.Column('role', sa.VARCHAR(20), nullable=False, server_default='user'),
        sa.Column('full_name', sa.VARCHAR(255), nullable=True),
        sa.Column('phone', sa.VARCHAR(20), nullable=True),
        sa.Column('status', sa.VARCHAR(20), nullable=False, server_default='active'),
        sa.Column('email_verified', sa.Boolean, nullable=False, server_default='false'),
        sa.Column('email_verified_at', sa.TIMESTAMPTZ(), nullable=True),
        sa.Column('last_login_at', sa.TIMESTAMPTZ(), nullable=True),
        sa.Column('last_login_ip', sa.VARCHAR(45), nullable=True),
        sa.Column('login_count', sa.Integer, nullable=False, server_default='0'),
        sa.Column('created_at', sa.TIMESTAMPTZ(), 
                  server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMPTZ(), 
                  server_default=sa.text('NOW()'), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMPTZ(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('username'),
        sa.CheckConstraint("role IN ('user', 'admin')"),
        sa.CheckConstraint("status IN ('active', 'suspended', 'deleted')")
    )
    
    # Create indexes
    op.create_index('idx_users_email', 'users', ['email'])
    op.create_index('idx_users_username', 'users', ['username'])
    op.create_index('idx_users_status', 'users', ['status'], 
                    postgresql_where=sa.text("status != 'deleted'"))
    op.create_index('idx_users_role', 'users', ['role'])
    op.create_index('idx_users_created_at', 'users', ['created_at'], 
                    postgresql_order_by='created_at DESC')
    
    # Create trigger function
    op.execute("""
    CREATE OR REPLACE FUNCTION update_updated_at_column()
    RETURNS TRIGGER AS $$
    BEGIN
        NEW.updated_at = NOW();
        RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;
    """)
    
    # Create trigger
    op.execute("""
    CREATE TRIGGER users_update_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();
    """)


def downgrade() -> None:
    """
    Backward migration: Drop users table and related objects
    
    Note: Downgrade should be the reverse of upgrade
    """
    
    # Drop trigger
    op.execute('DROP TRIGGER IF EXISTS users_update_updated_at ON users')
    
    # Drop function
    op.execute('DROP FUNCTION IF EXISTS update_updated_at_column()')
    
    # Drop table (cascade drops indexes and constraints)
    op.drop_table('users')


# ============================================================================
# Example 2: Add Credits Table (Depends on Users)
# ============================================================================

"""
revision = '002'
down_revision = '001'

def upgrade() -> None:
    op.create_table(
        'credits',
        sa.Column('id', postgresql.UUID(as_uuid=True), 
                  server_default=sa.text('gen_random_uuid()'), 
                  nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('total_balance', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('available_balance', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('reserved_balance', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('total_purchased', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('total_used', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('total_refunded', sa.BIGINT, nullable=False, server_default='0'),
        sa.Column('created_at', sa.TIMESTAMPTZ(), 
                  server_default=sa.text('NOW()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMPTZ(), 
                  server_default=sa.text('NOW()'), nullable=False),
        sa.Column('last_transaction_at', sa.TIMESTAMPTZ(), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id'),
        sa.CheckConstraint('total_balance >= 0'),
        sa.CheckConstraint('available_balance >= 0'),
        sa.CheckConstraint('reserved_balance >= 0'),
        sa.CheckConstraint('total_balance = available_balance + reserved_balance')
    )
    
    op.create_index('idx_credits_user_id', 'credits', ['user_id'])
    op.create_index('idx_credits_available_balance', 'credits', ['available_balance'],
                    postgresql_where=sa.text('available_balance > 0'))
    
    # Apply same trigger as users
    op.execute('''CREATE TRIGGER credits_update_updated_at
    BEFORE UPDATE ON credits
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();''')

def downgrade() -> None:
    op.drop_trigger('credits_update_updated_at', 'credits')
    op.drop_table('credits')
"""

# ============================================================================
# Example 3: Add Column Migration
# ============================================================================

"""
revision = '003'
down_revision = '002'

def upgrade() -> None:
    # Add new column
    op.add_column('users', 
                  sa.Column('tier', sa.VARCHAR(20), 
                           server_default='free', nullable=False))
    
    # Create index for new column
    op.create_index('idx_users_tier', 'users', ['tier'])

def downgrade() -> None:
    op.drop_index('idx_users_tier')
    op.drop_column('users', 'tier')
"""

# ============================================================================
# Migration Best Practices
# ============================================================================

"""
✓ DO:
  - One table/feature per migration
  - Include rollback logic
  - Test upgrade AND downgrade
  - Name migrations descriptively
  - Use server defaults where possible
  - Create indexes separately from CREATE TABLE
  - Use CHECK constraints for data validity

✗ DON'T:
  - Mix multiple unrelated changes
  - Omit downgrade logic
  - Use large transactions without testing rollback
  - Rename columns without careful planning
  - Delete data without backup
  - Assume old data format
  - Create indexes on tables with large data without CONCURRENTLY

⚠ CAUTION:
  - ALTER TABLE on large tables can lock table
  - Use CONCURRENTLY flag for adding indexes in production
  - Foreign key changes may require CASCADE settings
  - UNIQUE constraints on existing columns need careful validation
"""
