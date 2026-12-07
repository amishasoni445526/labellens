"""Initial schema: users, scans, scan_ingredients, ingredient_knowledge, rate_limits.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-07
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.create_table(
        "scans",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("user_id", sa.String(length=36), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("product_name", sa.String(length=200), nullable=False),
        sa.Column("image_url", sa.Text(), nullable=False),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("ocr_confidence", sa.Float(), nullable=False),
        sa.Column("serving_size", sa.String(length=100), nullable=False),
        sa.Column("nutrition_json", sa.JSON(), nullable=False),
        sa.Column("score_numeric", sa.Integer(), nullable=False),
        sa.Column("score_grade", sa.String(length=2), nullable=False),
        sa.Column("score_breakdown_json", sa.JSON(), nullable=False),
        sa.Column("allergens_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_scans_user_id", "scans", ["user_id"])
    op.create_index("ix_scans_created_at", "scans", ["created_at"])

    op.create_table(
        "scan_ingredients",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("scan_id", sa.String(length=36), sa.ForeignKey("scans.id", ondelete="CASCADE"), nullable=False),
        sa.Column("raw_name", sa.String(length=255), nullable=False),
        sa.Column("normalized_name", sa.String(length=255), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
    )
    op.create_index("ix_scan_ingredients_scan_id", "scan_ingredients", ["scan_id"])
    op.create_index("ix_scan_ingredients_normalized_name", "scan_ingredients", ["normalized_name"])

    op.create_table(
        "ingredient_knowledge",
        sa.Column("normalized_name", sa.String(length=255), primary_key=True),
        sa.Column("display_name", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("explanation", sa.Text(), nullable=False),
        sa.Column("health_concerns", sa.Text(), nullable=False),
        sa.Column("source", sa.String(length=32), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "rate_limits",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("bucket_key", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_rate_limits_bucket_key", "rate_limits", ["bucket_key"])
    op.create_index("ix_rate_limits_created_at", "rate_limits", ["created_at"])


def downgrade() -> None:
    op.drop_table("rate_limits")
    op.drop_table("ingredient_knowledge")
    op.drop_table("scan_ingredients")
    op.drop_table("scans")
    op.drop_table("users")
