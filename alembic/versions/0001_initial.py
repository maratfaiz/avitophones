"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-28

"""

import sqlalchemy as sa

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "sellers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("avito_seller_id", sa.String(length=64), nullable=False),
        sa.Column("seller_type", sa.String(length=16), nullable=False, server_default="individual"),
        sa.Column("name", sa.String(length=255), nullable=True),
        sa.Column("registration_date", sa.Date(), nullable=True),
        sa.Column("rating", sa.Numeric(3, 2), nullable=True),
        sa.Column("reviews_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("avito_seller_id", name="uq_sellers_avito_seller_id"),
    )
    op.create_index("ix_sellers_avito_seller_id", "sellers", ["avito_seller_id"])

    op.create_table(
        "listings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("avito_id", sa.String(length=64), nullable=False),
        sa.Column("url", sa.String(length=1024), nullable=False),
        sa.Column("title", sa.String(length=512), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("category", sa.String(length=255), nullable=True),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("currency", sa.String(length=8), nullable=False, server_default="RUB"),
        sa.Column("city", sa.String(length=128), nullable=True),
        sa.Column("region", sa.String(length=128), nullable=True),
        sa.Column("seller_id", sa.Integer(), sa.ForeignKey("sellers.id"), nullable=True),
        sa.Column("model", sa.String(length=128), nullable=True),
        sa.Column("storage_gb", sa.Integer(), nullable=True),
        sa.Column("color", sa.String(length=64), nullable=True),
        sa.Column("condition", sa.String(length=64), nullable=True),
        sa.Column("has_photos", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("delivery_available", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("images", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("raw_data", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
        sa.Column("posted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scraped_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("avito_id", name="uq_listings_avito_id"),
    )
    op.create_index("ix_listings_avito_id", "listings", ["avito_id"])
    op.create_index("ix_listings_city", "listings", ["city"])
    op.create_index("ix_listings_model", "listings", ["model"])

    op.create_table(
        "price_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("listing_id", sa.Integer(), sa.ForeignKey("listings.id"), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_price_history_listing_id", "price_history", ["listing_id"])

    op.create_table(
        "listing_checks",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("listing_id", sa.Integer(), sa.ForeignKey("listings.id"), nullable=False),
        sa.Column("has_photos", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("imei_valid", sa.Boolean(), nullable=True),
        sa.Column("icloud_locked", sa.Boolean(), nullable=True),
        sa.Column("screen_original", sa.Boolean(), nullable=True),
        sa.Column("battery_health", sa.Integer(), nullable=True),
        sa.Column("face_id_ok", sa.Boolean(), nullable=True),
        sa.Column("camera_ok", sa.Boolean(), nullable=True),
        sa.Column("network_ok", sa.Boolean(), nullable=True),
        sa.Column("seller_ok", sa.Boolean(), nullable=True),
        sa.Column("score", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("critical_fail", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("issues", sa.JSON(), nullable=False, server_default="[]"),
        sa.Column("market_price_estimate", sa.Numeric(10, 2), nullable=True),
        sa.Column("max_buy_price", sa.Numeric(10, 2), nullable=True),
        sa.Column("expected_profit", sa.Numeric(10, 2), nullable=True),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("listing_id", name="uq_listing_checks_listing_id"),
    )
    op.create_index("ix_listing_checks_listing_id", "listing_checks", ["listing_id"])

    op.create_table(
        "saved_filters",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("params", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_saved_filters_user_id", "saved_filters", ["user_id"])

    op.create_table(
        "alerts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("filter_id", sa.Integer(), sa.ForeignKey("saved_filters.id"), nullable=False),
        sa.Column("user_id", sa.String(length=128), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False),
        sa.Column("destination", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_alerts_filter_id", "alerts", ["filter_id"])
    op.create_index("ix_alerts_user_id", "alerts", ["user_id"])

    op.create_table(
        "collection_jobs",
        sa.Column("id", sa.String(length=32), primary_key=True),
        sa.Column("user_id", sa.String(length=128), nullable=False, server_default="anonymous"),
        sa.Column("params", sa.JSON(), nullable=False, server_default="{}"),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("result_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_collection_jobs_user_id", "collection_jobs", ["user_id"])


def downgrade() -> None:
    op.drop_table("collection_jobs")
    op.drop_table("alerts")
    op.drop_table("saved_filters")
    op.drop_table("listing_checks")
    op.drop_table("price_history")
    op.drop_table("listings")
    op.drop_table("sellers")
