"""Initial TrendSense MySQL schema."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("users", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("name", sa.String(120), nullable=False), sa.Column("email", sa.String(255), nullable=False), sa.Column("password_hash", sa.String(255), nullable=False), sa.Column("role", sa.String(20), nullable=False), sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"), sa.Column("industry", sa.String(20), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_users_email", "users", ["email"], unique=True)
    op.create_table("keywords", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("value", sa.String(255), nullable=False), sa.Column("normalized", sa.String(255), nullable=False), sa.Column("industry", sa.String(20), nullable=False), sa.Column("is_active", sa.Boolean(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False), sa.Column("deleted_at", sa.DateTime(timezone=True)))
    op.create_unique_constraint("uq_keyword_user_normalized", "keywords", ["user_id", "normalized"])
    op.create_index("ix_keyword_user_active", "keywords", ["user_id", "is_active"])
    op.create_table("forecast_runs", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("industry", sa.String(20), nullable=False), sa.Column("status", sa.String(20), nullable=False), sa.Column("overall_decision", sa.String(20)), sa.Column("analysis_days", sa.Integer(), nullable=False), sa.Column("test_days", sa.Integer(), nullable=False), sa.Column("horizon_days", sa.Integer(), nullable=False), sa.Column("keyword_snapshot", sa.JSON(), nullable=False), sa.Column("error_message", sa.Text()), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False), sa.Column("started_at", sa.DateTime(timezone=True)), sa.Column("completed_at", sa.DateTime(timezone=True)))
    op.create_index("ix_run_user_created", "forecast_runs", ["user_id", "created_at"])
    op.create_table("keyword_forecasts", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("run_id", sa.Integer(), sa.ForeignKey("forecast_runs.id", ondelete="CASCADE"), nullable=False), sa.Column("keyword_id", sa.Integer(), sa.ForeignKey("keywords.id", ondelete="SET NULL")), sa.Column("keyword", sa.String(255), nullable=False), sa.Column("direction", sa.String(24), nullable=False), sa.Column("decision", sa.String(20)), sa.Column("historical_values", sa.JSON()), sa.Column("forecast_values", sa.JSON()), sa.Column("forecast_date", sa.DateTime(timezone=True)), sa.Column("model_name", sa.String(120)), sa.Column("confidence_lower", sa.Float()), sa.Column("confidence_upper", sa.Float()), sa.Column("metrics", sa.JSON()), sa.Column("result", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_forecast_run_keyword", "keyword_forecasts", ["run_id", "keyword"])
    op.create_table("evidence", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("forecast_id", sa.Integer(), sa.ForeignKey("keyword_forecasts.id", ondelete="CASCADE"), nullable=False), sa.Column("source", sa.String(120)), sa.Column("url", sa.Text()), sa.Column("text", sa.Text()), sa.Column("relevance_score", sa.Float()), sa.Column("published_at", sa.DateTime(timezone=True)), sa.Column("payload", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_evidence_forecast_id", "evidence", ["forecast_id"])
    op.create_table("reports", sa.Column("id", sa.Integer(), primary_key=True), sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False), sa.Column("run_id", sa.Integer(), sa.ForeignKey("forecast_runs.id", ondelete="CASCADE"), nullable=False), sa.Column("report_type", sa.String(40), nullable=False), sa.Column("storage_key", sa.String(500), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_reports_user_id", "reports", ["user_id"])
    op.create_index("ix_reports_run_id", "reports", ["run_id"])

def downgrade():
    op.drop_table("reports")
    op.drop_table("evidence")
    op.drop_table("keyword_forecasts")
    op.drop_table("forecast_runs")
    op.drop_table("keywords")
    op.drop_table("users")
