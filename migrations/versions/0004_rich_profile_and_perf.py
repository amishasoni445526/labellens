"""Add expanded health profile fields, family age/medications, scan barcode, and intake composite index.

Revision ID: 0004_rich_profile_and_perf
Revises: 0003_enhanced_features
Create Date: 2026-12-19
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0004_rich_profile_and_perf"
down_revision: Union[str, Sequence[str], None] = "0003_enhanced_features"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("age", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("target_weight_kg", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("activity_level", sa.String(length=32), nullable=False, server_default="lightly_active"))
    op.add_column("users", sa.Column("daily_calorie_override", sa.Integer(), nullable=True))
    op.add_column("users", sa.Column("stress_level", sa.String(length=20), nullable=False, server_default="moderate"))
    op.add_column("users", sa.Column("sleep_hours", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("water_target_l", sa.Float(), nullable=True))
    op.add_column("users", sa.Column("medications", sa.Text(), nullable=False, server_default=""))
    op.add_column("users", sa.Column("preferred_language", sa.String(length=16), nullable=False, server_default="en"))

    op.add_column("family_profiles", sa.Column("age", sa.Integer(), nullable=True))
    op.add_column("family_profiles", sa.Column("medications", sa.Text(), nullable=False, server_default=""))

    op.add_column("scans", sa.Column("barcode", sa.String(length=20), nullable=True))
    op.create_index("ix_scans_barcode", "scans", ["barcode"])
    op.create_index("ix_intake_logs_user_day", "intake_logs", ["user_id", "day_key"])


def downgrade() -> None:
    op.drop_index("ix_intake_logs_user_day", table_name="intake_logs")
    op.drop_index("ix_scans_barcode", table_name="scans")
    op.drop_column("scans", "barcode")

    op.drop_column("family_profiles", "medications")
    op.drop_column("family_profiles", "age")

    op.drop_column("users", "preferred_language")
    op.drop_column("users", "medications")
    op.drop_column("users", "water_target_l")
    op.drop_column("users", "sleep_hours")
    op.drop_column("users", "stress_level")
    op.drop_column("users", "daily_calorie_override")
    op.drop_column("users", "activity_level")
    op.drop_column("users", "target_weight_kg")
    op.drop_column("users", "age")
