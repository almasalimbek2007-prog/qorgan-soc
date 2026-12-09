"""Telegram message language (follows the admin's UI language)

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-09
"""
import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notification_settings",
                  sa.Column("language", sa.String(2), nullable=False, server_default="kk"))
    op.create_check_constraint("ck_notification_language", "notification_settings", "language IN ('kk', 'en')")


def downgrade() -> None:
    op.drop_constraint("ck_notification_language", "notification_settings")
    op.drop_column("notification_settings", "language")
