"""initial schema with TimescaleDB hypertables

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-25

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


# Enum types reused across tables — created once at the top.
MARKET_CATEGORY = sa.Enum("politics", "sports", "crypto", "macro", name="market_category")
PLATFORM = sa.Enum("polymarket", "kalshi", "multi", name="platform")
RISK_LEVEL = sa.Enum("conservative", "moderate", "aggressive", name="risk_level")
STRATEGY_STATUS = sa.Enum("pending", "probation", "live", "paused", "retired", name="strategy_status")
TX_STATUS = sa.Enum("pending", "confirmed", "failed", name="tx_status")
TRADE_SIDE = sa.Enum("buy", "sell", name="trade_side")


def upgrade() -> None:
    # ---------- Extensions ----------
    op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb;")

    # ---------- Enum types (create once, reuse) ----------
    bind = op.get_bind()
    MARKET_CATEGORY.create(bind, checkfirst=True)
    PLATFORM.create(bind, checkfirst=True)
    RISK_LEVEL.create(bind, checkfirst=True)
    STRATEGY_STATUS.create(bind, checkfirst=True)
    TX_STATUS.create(bind, checkfirst=True)
    TRADE_SIDE.create(bind, checkfirst=True)

    # ---------- users ----------
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("wallet_address", sa.String(42), unique=True, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_users_wallet_address", "users", ["wallet_address"])

    # ---------- strategies ----------
    op.create_table(
        "strategies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.String(120), unique=True, nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("market_category", MARKET_CATEGORY, nullable=False),
        sa.Column("platform", PLATFORM, nullable=False),
        sa.Column("risk_level", RISK_LEVEL, nullable=False),
        sa.Column("vault_address", sa.String(42), unique=True, nullable=True),
        sa.Column("bot_docker_image", sa.String(255), nullable=False, server_default=""),
        sa.Column("aum_cap", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("current_aum", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("creator_stake_amount", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("status", STRATEGY_STATUS, nullable=False, server_default="pending"),
        sa.Column("sharpe_ratio", sa.Numeric(20, 8), nullable=True),
        sa.Column("max_drawdown", sa.Numeric(20, 8), nullable=True),
        sa.Column("total_return", sa.Numeric(20, 8), nullable=True),
        sa.Column("win_rate", sa.Numeric(20, 8), nullable=True),
        sa.Column("creator_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_strategies_creator_id", "strategies", ["creator_id"])
    op.create_index("ix_strategies_vault_address", "strategies", ["vault_address"])

    # ---------- vaults ----------
    op.create_table(
        "vaults",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id"), nullable=False, unique=True),
        sa.Column("vault_contract_address", sa.String(42), unique=True, nullable=False),
        sa.Column("total_deposits", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("total_withdrawals", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("current_value", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("high_water_mark", sa.Numeric(38, 18), nullable=False, server_default="1"),
        sa.Column("fee_tier_pct", sa.Numeric(10, 4), nullable=False, server_default="10"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_vaults_strategy_id", "vaults", ["strategy_id"])
    op.create_index("ix_vaults_vault_contract_address", "vaults", ["vault_contract_address"])

    # ---------- deposits ----------
    op.create_table(
        "deposits",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("vault_id", sa.Integer(), sa.ForeignKey("vaults.id"), nullable=False),
        sa.Column("amount", sa.Numeric(38, 18), nullable=False),
        sa.Column("shares_received", sa.Numeric(38, 18), nullable=False),
        sa.Column("tx_hash", sa.String(66), unique=True, nullable=True),
        sa.Column("status", TX_STATUS, nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_deposits_user_id", "deposits", ["user_id"])
    op.create_index("ix_deposits_vault_id", "deposits", ["vault_id"])
    op.create_index("ix_deposits_tx_hash", "deposits", ["tx_hash"])

    # ---------- withdrawals ----------
    op.create_table(
        "withdrawals",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("vault_id", sa.Integer(), sa.ForeignKey("vaults.id"), nullable=False),
        sa.Column("shares_burned", sa.Numeric(38, 18), nullable=False),
        sa.Column("amount_received", sa.Numeric(38, 18), nullable=False),
        sa.Column("tx_hash", sa.String(66), unique=True, nullable=True),
        sa.Column("status", TX_STATUS, nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_withdrawals_user_id", "withdrawals", ["user_id"])
    op.create_index("ix_withdrawals_vault_id", "withdrawals", ["vault_id"])
    op.create_index("ix_withdrawals_tx_hash", "withdrawals", ["tx_hash"])

    # ---------- trades (will become hypertable) ----------
    op.create_table(
        "trades",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id"), nullable=False),
        sa.Column("market_name", sa.String(255), nullable=False),
        sa.Column("market_id", sa.String(128), nullable=False),
        sa.Column("side", TRADE_SIDE, nullable=False),
        sa.Column("price", sa.Numeric(20, 8), nullable=False),
        sa.Column("size", sa.Numeric(38, 18), nullable=False),
        sa.Column("pnl", sa.Numeric(38, 18), nullable=True),
        sa.Column("platform", PLATFORM, nullable=False),
        sa.PrimaryKeyConstraint("executed_at", "id"),  # time column must be in PK for Timescale
    )
    op.create_index("ix_trades_strategy_executed", "trades", ["strategy_id", "executed_at"])

    # ---------- performance_snapshots (will become hypertable) ----------
    op.create_table(
        "performance_snapshots",
        sa.Column("id", sa.BigInteger(), nullable=False, autoincrement=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("strategy_id", sa.Integer(), sa.ForeignKey("strategies.id"), nullable=False),
        sa.Column("vault_value", sa.Numeric(38, 18), nullable=False),
        sa.Column("cumulative_return", sa.Numeric(20, 8), nullable=False, server_default="0"),
        sa.Column("sharpe_ratio", sa.Numeric(20, 8), nullable=True),
        sa.Column("drawdown_from_peak", sa.Numeric(20, 8), nullable=True),
        sa.PrimaryKeyConstraint("timestamp", "id"),
    )
    op.create_index("ix_perf_strategy_time", "performance_snapshots", ["strategy_id", "timestamp"])

    # ---------- fees ----------
    op.create_table(
        "fees",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("vault_id", sa.Integer(), sa.ForeignKey("vaults.id"), nullable=False),
        sa.Column("period_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("period_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("gross_pnl", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("creator_fee", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("platform_fee", sa.Numeric(38, 18), nullable=False, server_default="0"),
        sa.Column("creator_fee_tx_hash", sa.String(66), nullable=True),
        sa.Column("platform_fee_tx_hash", sa.String(66), nullable=True),
        sa.Column("settled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_fees_vault_id", "fees", ["vault_id"])

    # ---------- Convert to hypertables ----------
    # Daily chunks for trades, hourly for snapshots (more granular).
    op.execute(
        "SELECT create_hypertable('trades', 'executed_at', "
        "chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE);"
    )
    op.execute(
        "SELECT create_hypertable('performance_snapshots', 'timestamp', "
        "chunk_time_interval => INTERVAL '1 day', if_not_exists => TRUE);"
    )


def downgrade() -> None:
    # Hypertables are dropped via the underlying table drop
    op.drop_index("ix_fees_vault_id", table_name="fees")
    op.drop_table("fees")

    op.drop_index("ix_perf_strategy_time", table_name="performance_snapshots")
    op.drop_table("performance_snapshots")

    op.drop_index("ix_trades_strategy_executed", table_name="trades")
    op.drop_table("trades")

    for ix in ("ix_withdrawals_tx_hash", "ix_withdrawals_vault_id", "ix_withdrawals_user_id"):
        op.drop_index(ix, table_name="withdrawals")
    op.drop_table("withdrawals")

    for ix in ("ix_deposits_tx_hash", "ix_deposits_vault_id", "ix_deposits_user_id"):
        op.drop_index(ix, table_name="deposits")
    op.drop_table("deposits")

    for ix in ("ix_vaults_vault_contract_address", "ix_vaults_strategy_id"):
        op.drop_index(ix, table_name="vaults")
    op.drop_table("vaults")

    for ix in ("ix_strategies_vault_address", "ix_strategies_creator_id"):
        op.drop_index(ix, table_name="strategies")
    op.drop_table("strategies")

    op.drop_index("ix_users_wallet_address", table_name="users")
    op.drop_table("users")

    bind = op.get_bind()
    TRADE_SIDE.drop(bind, checkfirst=True)
    TX_STATUS.drop(bind, checkfirst=True)
    STRATEGY_STATUS.drop(bind, checkfirst=True)
    RISK_LEVEL.drop(bind, checkfirst=True)
    PLATFORM.drop(bind, checkfirst=True)
    MARKET_CATEGORY.drop(bind, checkfirst=True)
