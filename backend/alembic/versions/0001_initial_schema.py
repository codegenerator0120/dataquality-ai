"""Initial schema

Revision ID: 0001
Revises: 
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'data_sources',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('connection_string', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )

    op.create_table(
        'table_metadata',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('data_source_id', sa.String(), nullable=False),
        sa.Column('table_name', sa.String(255), nullable=False),
        sa.Column('schema_name', sa.String(255), nullable=False, server_default='public'),
        sa.Column('row_count', sa.Integer(), nullable=True),
        sa.Column('column_count', sa.Integer(), nullable=True),
        sa.Column('columns_info', sa.JSON(), nullable=True),
        sa.Column('sample_data', sa.JSON(), nullable=True),
        sa.Column('stats', sa.JSON(), nullable=True),
        sa.Column('last_profiled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_table_metadata_data_source_id', 'table_metadata', ['data_source_id'])

    op.create_table(
        'quality_rules',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('data_source_id', sa.String(), nullable=False),
        sa.Column('table_metadata_id', sa.String(), nullable=False),
        sa.Column('table_name', sa.String(255), nullable=False),
        sa.Column('column_name', sa.String(255), nullable=True),
        sa.Column('rule_type', sa.String(100), nullable=False),
        sa.Column('expectation_type', sa.String(200), nullable=False),
        sa.Column('expectation_kwargs', sa.JSON(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('reasoning', sa.Text(), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('status', sa.Enum('suggested', 'accepted', 'rejected', 'edited', name='rulestatus'), nullable=False, server_default='suggested'),
        sa.Column('source', sa.Enum('ai_generated', 'natural_language', 'manual', name='rulesource'), nullable=False, server_default='ai_generated'),
        sa.Column('natural_language_input', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['table_metadata_id'], ['table_metadata.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_quality_rules_data_source_id', 'quality_rules', ['data_source_id'])
    op.create_index('ix_quality_rules_table_metadata_id', 'quality_rules', ['table_metadata_id'])

    op.create_table(
        'validation_runs',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('data_source_id', sa.String(), nullable=False),
        sa.Column('table_name', sa.String(255), nullable=False),
        sa.Column('status', sa.Enum('pending', 'running', 'completed', 'failed', name='runstatus'), nullable=False, server_default='pending'),
        sa.Column('total_rules', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('passed_rules', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('failed_rules', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('success_rate', sa.Float(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('summary', sa.JSON(), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['data_source_id'], ['data_sources.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_validation_runs_data_source_id', 'validation_runs', ['data_source_id'])

    op.create_table(
        'validation_results',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('run_id', sa.String(), nullable=False),
        sa.Column('quality_rule_id', sa.String(), nullable=False),
        sa.Column('table_name', sa.String(255), nullable=False),
        sa.Column('column_name', sa.String(255), nullable=True),
        sa.Column('expectation_type', sa.String(200), nullable=False),
        sa.Column('success', sa.Boolean(), nullable=False),
        sa.Column('observed_value', sa.JSON(), nullable=True),
        sa.Column('unexpected_count', sa.Integer(), nullable=True),
        sa.Column('unexpected_percent', sa.JSON(), nullable=True),
        sa.Column('unexpected_values', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('result_detail', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(['run_id'], ['validation_runs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['quality_rule_id'], ['quality_rules.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_validation_results_run_id', 'validation_results', ['run_id'])
    op.create_index('ix_validation_results_quality_rule_id', 'validation_results', ['quality_rule_id'])


def downgrade() -> None:
    op.drop_table('validation_results')
    op.drop_table('validation_runs')
    op.drop_table('quality_rules')
    op.drop_table('table_metadata')
    op.drop_table('data_sources')
    op.execute("DROP TYPE IF EXISTS rulestatus")
    op.execute("DROP TYPE IF EXISTS rulesource")
    op.execute("DROP TYPE IF EXISTS runstatus")
