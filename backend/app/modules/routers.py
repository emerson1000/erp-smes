
from .auth.routes import router as auth_router
from .users.routes import router as users_router
from .tenants.routes import router as tenants_router
from .inventory.routes import router as inventory_router
from .sales.routes import router as sales_router
from .logistics.routes import router as logistics_router
from .operations.routes import router as operations_router
from .finance.routes import router as finance_router
from .accounting.routes import router as accounting_router
from .reports.routes import router as reports_router

routers = [
    auth_router,
    users_router,
    tenants_router,
    inventory_router,
    sales_router,
    logistics_router,
    operations_router,
    finance_router,
    accounting_router,
    reports_router,
]

from .billing.routes import router as billing_router
from .logistics.ap_routes import router as ap_router
from .inventory.valuation_routes import router as valuation_router
from .reports.pdf_invoice import router as pdf_router
routers += [billing_router, ap_router, valuation_router, pdf_router]

from .logistics.auto_posting import router as logistics_auto_router
from .billing.cogs_routes import router as billing_cogs_router
from .reports.pdf_templates import router as pdfx_router
from .sales.einvoice_stub import router as einvoice_router
routers += [logistics_auto_router, billing_cogs_router, pdfx_router, einvoice_router]

from .sales.dte_routes import router as dte_router
routers += [dte_router]

from .sales.dte_routes_real import router as dte_router_real
routers += [dte_router_real]

from .sales.dte_routes_list import router as dte_router_list
routers += [dte_router_list]

from .sales.caf_extra_routes import router as caf_extra_router
routers += [caf_extra_router]
