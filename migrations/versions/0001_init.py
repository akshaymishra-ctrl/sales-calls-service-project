from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision = '0001'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    bind = op.get_bind()
    dialect_name = bind.dialect.name

    op.create_table(
        'calls',
        sa.Column('id', sa.Integer, primary_key=True),
        sa.Column('call_id', sa.String(64), unique=True, nullable=False, index=True),
        sa.Column('agent_id', sa.String(64), index=True, nullable=False),
        sa.Column('customer_id', sa.String(64), nullable=False),
        sa.Column('language', sa.String(16), nullable=False),
        sa.Column('start_time', sa.DateTime(timezone=True), index=True, nullable=False),
        sa.Column('duration_seconds', sa.Integer, nullable=False),
        sa.Column('transcript', sa.Text, nullable=False),
        sa.Column('agent_words', sa.Integer, nullable=False, server_default='0'),
        sa.Column('total_words', sa.Integer, nullable=False, server_default='0'),
        sa.Column('agent_talk_ratio', sa.Float, nullable=False, server_default='0'),
        sa.Column('customer_sentiment', sa.Float, nullable=False, server_default='0'),
        sa.Column('embedding', sa.LargeBinary, nullable=True),
        sa.Column('meta', JSONB if dialect_name == 'postgresql' else sa.JSON, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Full-text search index choice:
    # - On PostgreSQL we prefer pg_trgm GIN index for LIKE/ILIKE and similarity,
    #   which works well for short noisy fragments common in transcripts.
    # - Alternatively, tsvector GIN index is great for linguistic search; uncomment if needed.
    if dialect_name == 'postgresql':
        op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")
        op.execute("CREATE INDEX ix_calls_transcript_trgm ON calls USING gin (transcript gin_trgm_ops)")
        # Example tsvector alternative:
        # op.execute("CREATE INDEX ix_calls_transcript_tsv ON calls USING gin (to_tsvector('english', transcript))")

def downgrade():
    bind = op.get_bind()
    dialect_name = bind.dialect.name
    if dialect_name == 'postgresql':
        op.execute("DROP INDEX IF EXISTS ix_calls_transcript_trgm")
    op.drop_table('calls')
