"""Add username, body metrics, fitness goal, medical conditions, and scan health report.

Revision ID: 0002_user_health_profile
Revises: 0001_initial_schema
Create Date: 2026-12-12
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_user_health_profile"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("username", sa.String(length=50), nullable=True))
    op.add_column("users", sa.Column("gender", sa.String(length=32), nullable=False, server_default="prefer_not_to_say"))
    op.add_column("users", sa.Column("weight_kg", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("height_cm", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("fitness_goal", sa.String(length=60), nullable=False, server_default="general_wellness"))
    op.add_column("users", sa.Column("medical_conditions_json", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("users", sa.Column("custom_health_notes", sa.Text(), nullable=False, server_default=""))
    op.create_index("ix_users_username", "users", ["username"], unique=True)

    op.add_column("scans", sa.Column("health_report_json", sa.JSON(), nullable=False, server_default="{}"))


def downgrade() -> None:
    op.drop_column("scans", "health_report_json")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_column("users", "custom_health_notes")
    op.drop_column("users", "medical_conditions_json")
    op.drop_column("users", "fitness_goal")
    op.drop_column("users", "height_cm")
    op.drop_column("users", "weight_kg")
    op.drop_column("users", "gender")
    op.drop_column("users", "username")
