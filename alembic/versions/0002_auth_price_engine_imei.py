"""auth, price engine fields, imei checks, subscriptions

Revision ID: 0002
Revises: 0001
Create Date: 2026-08-28

"""

import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=32), nullable=True),
        sa.Column("default_city", sa.String(length=128), nullable=True),
        sa.Column("role", sa.String(length=16), nullable=False, server_default="user"),
        sa.Column("telegram_chat_id", sa.String(length=64), nullable=True),
        sa.Column("notify_email_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("notify_telegram_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("notify_frequency", sa.String(length=16), nullable=False, server_default="instant"),
        sa.Column("notifications_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"])

    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("plan", sa.String(length=16), nullable=False, server_default="free"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("current_period_end", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("user_id", name="uq_subscriptions_user_id"),
    )
    op.create_index("ix_subscriptions_user_id", "subscriptions", ["user_id"])

    op.create_table(
        "imei_checks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("listing_id", sa.Integer(), sa.ForeignKey("listings.id"), nullable=True),
        sa.Column("imei", sa.String(length=32), nullable=False),
        sa.Column("tier", sa.String(length=16), nullable=False, server_default="free"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("result", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_imei_checks_user_id", "imei_checks", ["user_id"])

    with op.batch_alter_table("listings") as batch_op:
        batch_op.add_column(sa.Column("brand", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("condition_key", sa.String(length=16), nullable=True))
    op.create_index("ix_listings_brand", "listings", ["brand"])

    with op.batch_alter_table("saved_filters") as batch_op:
        batch_op.alter_column(
            "user_id",
            existing_type=sa.String(length=128),
            type_=sa.Integer(),
            postgresql_using="user_id::integer",
        )
        batch_op.create_foreign_key("fk_saved_filters_user_id", "users", ["user_id"], ["id"])

    with op.batch_alter_table("alerts") as batch_op:
        batch_op.alter_column(
            "user_id",
            existing_type=sa.String(length=128),
            type_=sa.Integer(),
            postgresql_using="user_id::integer",
        )
        batch_op.create_foreign_key("fk_alerts_user_id", "users", ["user_id"], ["id"])
        batch_op.add_column(sa.Column("consent", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("last_notified_at", sa.DateTime(timezone=True), nullable=True))

    with op.batch_alter_table("collection_jobs") as batch_op:
        batch_op.alter_column(
            "user_id",
            existing_type=sa.String(length=128),
            type_=sa.Integer(),
            nullable=True,
            postgresql_using="user_id::integer",
        )
        batch_op.create_foreign_key("fk_collection_jobs_user_id", "users", ["user_id"], ["id"])


def downgrade() -> None:
    with op.batch_alter_table("collection_jobs") as batch_op:
        batch_op.drop_constraint("fk_collection_jobs_user_id", type_="foreignkey")
        batch_op.alter_column("user_id", existing_type=sa.Integer(), type_=sa.String(length=128))

    with op.batch_alter_table("alerts") as batch_op:
        batch_op.drop_column("last_notified_at")
        batch_op.drop_column("consent")
        batch_op.drop_constraint("fk_alerts_user_id", type_="foreignkey")
        batch_op.alter_column("user_id", existing_type=sa.Integer(), type_=sa.String(length=128))

    with op.batch_alter_table("saved_filters") as batch_op:
        batch_op.drop_constraint("fk_saved_filters_user_id", type_="foreignkey")
        batch_op.alter_column("user_id", existing_type=sa.Integer(), type_=sa.String(length=128))

    op.drop_index("ix_listings_brand", table_name="listings")
    with op.batch_alter_table("listings") as batch_op:
        batch_op.drop_column("condition_key")
        batch_op.drop_column("brand")

    op.drop_table("imei_checks")
    op.drop_table("subscriptions")
    op.drop_table("users")
