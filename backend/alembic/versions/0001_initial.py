
from alembic import op
import sqlalchemy as sa

revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table('organizations',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(length=255), nullable=False, unique=True),
    )
    op.create_table('users',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('email', sa.String(length=255), nullable=False, unique=True),
        sa.Column('hashed_password', sa.String(length=255), nullable=False),
        sa.Column('full_name', sa.String(length=255)),
        sa.Column('is_active', sa.Boolean(), default=True),
        sa.Column('role', sa.String(length=50), default='admin'),
        sa.Column('organization_id', sa.Integer(), sa.ForeignKey('organizations.id')),
    )
    op.create_table('accounts',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('code', sa.String(length=32), index=True),
        sa.Column('name', sa.String(length=255)),
        sa.Column('type', sa.String(length=32)),
    )
    op.create_table('products',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('sku', sa.String(length=64), index=True),
        sa.Column('name', sa.String(length=255)),
        sa.Column('unit', sa.String(length=16)),
        sa.Column('price', sa.Numeric(12,2), default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    op.create_table('warehouses',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('code', sa.String(length=32), index=True),
        sa.Column('name', sa.String(length=255)),
    )
    op.create_table('stock_moves',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('product_id', sa.Integer(), sa.ForeignKey('products.id')),
        sa.Column('warehouse_id', sa.Integer(), sa.ForeignKey('warehouses.id')),
        sa.Column('qty', sa.Numeric(14,4)),
        sa.Column('reason', sa.String(length=64)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    op.create_table('customers',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('name', sa.String(length=255)),
        sa.Column('email', sa.String(length=255)),
    )
    op.create_table('invoices',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('customer_id', sa.Integer(), sa.ForeignKey('customers.id')),
        sa.Column('total', sa.Numeric(12,2), default=0),
        sa.Column('status', sa.String(length=32), default='draft'),
        sa.Column('issued_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    op.create_table('suppliers',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('name', sa.String(length=255)),
        sa.Column('email', sa.String(length=255)),
    )
    op.create_table('purchase_orders',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('supplier_id', sa.Integer(), sa.ForeignKey('suppliers.id')),
        sa.Column('total', sa.Numeric(12,2), default=0),
        sa.Column('status', sa.String(length=32), default='draft'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    op.create_table('journal_entries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('description', sa.String(length=255)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    op.create_table('journal_lines',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('entry_id', sa.Integer(), sa.ForeignKey('journal_entries.id')),
        sa.Column('account_id', sa.Integer(), sa.ForeignKey('accounts.id')),
        sa.Column('debit', sa.Numeric(12,2), default=0),
        sa.Column('credit', sa.Numeric(12,2), default=0)
    )
def downgrade() -> None:
    op.drop_table('journal_lines')
    op.drop_table('journal_entries')
    op.drop_table('purchase_orders')
    op.drop_table('suppliers')
    op.drop_table('invoices')
    op.drop_table('customers')
    op.drop_table('stock_moves')
    op.drop_table('warehouses')
    op.drop_table('products')
    op.drop_table('accounts')
    op.drop_table('users')
    op.drop_table('organizations')

    op.create_table('audit_logs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_email', sa.String(length=255)),
        sa.Column('method', sa.String(length=8)),
        sa.Column('path', sa.String(length=512)),
        sa.Column('org_id', sa.Integer()),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )
    # Taxes
    op.create_table('taxes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('name', sa.String(length=64)),
        sa.Column('rate', sa.Numeric(6,4))  # 0.1900 = 19%
    )
    # Sales cycle
    op.create_table('quotes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('customer_id', sa.Integer()),
        sa.Column('status', sa.String(length=32), default='draft')
    )
    op.create_table('quote_lines',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('quote_id', sa.Integer()),
        sa.Column('product_id', sa.Integer()),
        sa.Column('qty', sa.Numeric(14,4)),
        sa.Column('price', sa.Numeric(12,2)),
        sa.Column('tax_id', sa.Integer(), nullable=True)
    )
    op.create_table('sales_orders',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('customer_id', sa.Integer()),
        sa.Column('status', sa.String(length=32), default='draft')
    )
    op.create_table('so_lines',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('order_id', sa.Integer()),
        sa.Column('product_id', sa.Integer()),
        sa.Column('qty', sa.Numeric(14,4)),
        sa.Column('price', sa.Numeric(12,2)),
        sa.Column('tax_id', sa.Integer(), nullable=True)
    )
    # Credit/Debit notes
    op.create_table('credit_notes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('invoice_id', sa.Integer()),
        sa.Column('amount', sa.Numeric(12,2)),
        sa.Column('reason', sa.String(length=255))
    )
    op.create_table('debit_notes',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('invoice_id', sa.Integer()),
        sa.Column('amount', sa.Numeric(12,2)),
        sa.Column('reason', sa.String(length=255))
    )
    # Budgets & Cost Centers
    op.create_table('cost_centers',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('code', sa.String(length=32), index=True),
        sa.Column('name', sa.String(length=255))
    )
    op.create_table('budgets',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('cost_center_id', sa.Integer()),
        sa.Column('account_id', sa.Integer()),
        sa.Column('year', sa.Integer()),
        sa.Column('amount', sa.Numeric(14,2))
    )

    op.create_table('caf',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('tipo_dte', sa.Integer()),
        sa.Column('from_folio', sa.Integer()),
        sa.Column('to_folio', sa.Integer()),
        sa.Column('xml', sa.String())
    )
    op.create_table('folios',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('organization_id', sa.Integer(), index=True),
        sa.Column('tipo_dte', sa.Integer()),
        sa.Column('folio', sa.Integer(), index=True),
        sa.Column('used', sa.Boolean(), default=False)
    )
    op.create_table('dte_records',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('invoice_id', sa.Integer(), index=True),
        sa.Column('track_id', sa.String(length=64)),
        sa.Column('status', sa.String(length=32)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now())
    )

    # PRO+ patch: persist TED/QR/XML
    op.add_column('dte_records', sa.Column('ted_hash', sa.String(length=512), nullable=True))
    op.add_column('dte_records', sa.Column('qr_url', sa.String(length=1024), nullable=True))
    op.add_column('dte_records', sa.Column('xml_signed', sa.Text(), nullable=True))

    # MONITOR v2: retry logs and metadata
    op.create_table('dte_retry_logs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('dte_id', sa.Integer(), nullable=False, index=True),
        sa.Column('attempted_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('track_id', sa.String(length=64)),
        sa.Column('status', sa.String(length=32))
    )
    op.add_column('dte_records', sa.Column('last_retry_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('dte_records', sa.Column('last_track_id', sa.String(length=64), nullable=True))
