"""Add dietary preferences, custom avoids, favorites, OFF metadata, family profiles, intake logs, and barcode cache.

Revision ID: 0003_enhanced_features
Revises: 0002_user_health_profile
Create Date: 2026-12-19
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003_enhanced_features"
down_revision: Union[str, Sequence[str], None] = "0002_user_health_profile"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("dietary_preferences_json", sa.JSON(), nullable=False, server_default="[]"))
    op.add_column("users", sa.Column("custom_avoid_json", sa.JSON(), nullable=False, server_default="[]"))

    op.add_column("scans", sa.Column("product_category", sa.String(length=32), nullable=False, server_default="general"))
    op.add_column("scans", sa.Column("off_meta_json", sa.JSON(), nullable=False, server_default="{}"))
    op.add_column("scans", sa.Column("is_favorite", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("scans", sa.Column("tags_json", sa.JSON(), nullable=False, server_default="[]"))
    with op.batch_alter_table("scans") as batch_op:
        batch_op.alter_column("score_numeric", existing_type=sa.Integer(), nullable=True)
        batch_op.alter_column("score_grade", existing_type=sa.String(length=2), type_=sa.String(length=4), nullable=False)

    op.create_table(
        "family_profiles",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("relationship_label", sa.String(length=40), nullable=False, server_default="Family"),
        sa.Column("gender", sa.String(length=32), nullable=False, server_default="prefer_not_to_say"),
        sa.Column("weight_kg", sa.Float(), nullable=True),
        sa.Column("height_cm", sa.Float(), nullable=True),
        sa.Column("fitness_goal", sa.String(length=60), nullable=False, server_default="general_wellness"),
        sa.Column("medical_conditions_json", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("dietary_preferences_json", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("custom_avoid_json", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("custom_health_notes", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_family_profiles_user_id", "family_profiles", ["user_id"])

    op.create_table(
        "intake_logs",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scan_id", sa.String(length=36), sa.ForeignKey("scans.id", ondelete="SET NULL"), nullable=True),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("day_key", sa.String(length=10), nullable=False),
        sa.Column("grams", sa.Float(), nullable=False, server_default="100.0"),
        sa.Column("calories_kcal", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("protein_g", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("sugars_g", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("sodium_mg", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("sat_fat_g", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("fibre_g", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("logged_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_intake_logs_user_id", "intake_logs", ["user_id"])
    op.create_index("ix_intake_logs_day_key", "intake_logs", ["day_key"])

    op.create_table(
        "barcode_cache",
        sa.Column("barcode", sa.String(length=20), primary_key=True),
        sa.Column("payload_json", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("barcode_cache")
    op.drop_index("ix_intake_logs_day_key", table_name="intake_logs")
    op.drop_index("ix_intake_logs_user_id", table_name="intake_logs")
    op.drop_table("intake_logs")
    op.drop_index("ix_family_profiles_user_id", table_name="family_profiles")
    op.drop_table("family_profiles")

    with op.batch_alter_table("scans") as batch_op:
        batch_op.alter_column("score_grade", existing_type=sa.String(length=4), type_=sa.String(length=2), nullable=False)
        batch_op.alter_column("score_numeric", existing_type=sa.Integer(), nullable=False)
    op.drop_column("scans", "tags_json")
    op.drop_column("scans", "is_favorite")
    op.drop_column("scans", "off_meta_json")
    op.drop_column("scans", "product_category")
    op.drop_column("users", "custom_avoid_json")
    op.drop_column("users", "dietary_preferences_json")
