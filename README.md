# ERP-SMES
ERP modular para pymes (monolito modular) con **FastAPI + PostgreSQL + SQLAlchemy + Alembic + Celery/Redis** y **React + Vite + TypeScript**.

## Módulos incluidos (backend)
- **Auth & Usuarios**: JWT, OAuth2 Password, RBAC por roles/permiso, multi-tenant por `organization_id`.
- **Tenants/Organizaciones**: gestión básica de empresas/clientes.
- **Finanzas**: plan de cuentas, asientos, centros de costo, presupuestos.
- **Contabilidad**: asientos contables, libros (mayor, diario), balances.
- **Ventas**: clientes, oportunidades (mini-CRM), cotizaciones, pedidos, facturas.
- **Operaciones**: órdenes de trabajo/servicio, seguimiento de estados.
- **Logística**: órdenes de compra, proveedores, recepciones, despachos.
- **Inventario**: productos/SKU, bodegas, stock, movimientos (entrada/salida/transferencias).
- **Reportes**: endpoints listos para BI/export.

> Diseño **modular**: cada módulo en `backend/app/modules/<modulo>` con modelos, esquemas, rutas y servicios.

## Cómo arrancar (con Docker)
Requisitos: Docker + Docker Compose.
```bash
cp backend/.env.example backend/.env
docker compose up --build -d
# Primera vez: aplicar migraciones y crear superusuario
docker compose exec backend alembic upgrade head
docker compose exec backend python -m app.scripts.create_superuser --email admin@demo.cl --password admin --org "Demo SpA"
```
Backend: http://localhost:8000  | Docs: http://localhost:8000/docs  
Frontend: http://localhost:5173

## Arranque local (sin Docker)
```bash
python -m venv .venv && source .venv/bin/activate  # en Windows: .venv\Scripts\activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
# BBDD
docker run --name erp-pg -e POSTGRES_PASSWORD=postgres -e POSTGRES_DB=erp -p 5432:5432 -d postgres:16
```
Frontend:
```bash
cd frontend
npm install
npm run dev
```

## Multi-tenant
Todas las tablas referencian `organization_id`. El middleware inyecta la org activa desde el **header** `X-Org-ID` (o la del usuario).

## Seguridad
- Hash de contraseñas con `argon2-cffi`.
- Acceso con Bearer JWT y refresh simple.
- Permisos por `role -> permissions` cargados vía seeds.

## Estructura
```
erp-smes/
  backend/
    app/
      core/ (config, db, security, deps, middleware)
      modules/
        accounting/ finance/ sales/ logistics/ inventory/ operations/
        users/ auth/ tenants/ reports/
    alembic/ (migraciones)
  frontend/ (React + Vite + TS)
  docker-compose.yml
```

## Licencia
MIT.

## Nuevas funciones clave
- **Ciclo de ventas**: Cotización → Pedido de venta → Factura. Generación de **PDF** de cotización (`/sales-extended/quotes/{id}/pdf`).
- **Impuestos**: catálogo de impuestos por organización.
- **Notas de crédito/débito** (estructura mínima).
- **Logística**: recepción de OC → genera movimiento de **Kardex**.
- **Centros de costo** y **Presupuestos**.
- **Reportes**: EBITDA (`/finance-extended/ebitda`) y Flujo de caja (placeholder), export **CSV/Excel**.
- **Auditoría**: tabla `audit_logs` automática por request.

### Seeds (Plan de Cuentas Chile IFRS PYMES)
```bash
docker compose exec backend python -m app.scripts.seed_accounts_cl
```

### CI/CD
Se añade `.github/workflows/ci-backend.yml` para build y lint básico del backend.

> Recuerda volver a correr migraciones tras actualizar:
```bash
docker compose exec backend alembic upgrade head
```

## Producción (compose.prod.yml + GHCR)
1) Actions publica en `ghcr.io/<owner>/erp-smes-{backend|frontend}:latest`.
2) En servidor:
```bash
export GITHUB_OWNER=<owner>; export TAG=latest
export VITE_API_URL="https://tu-backend"
docker compose -f compose.prod.yml up -d
```
## RBAC
`require_permissions([...])` en rutas. Ver `app/core/permissions.py`.
## Valorización
FIFO: `/inventory-valuation/fifo/{product_id}`; Promedio: `/inventory-valuation/wavg/{product_id}` (usa `reason="receipt@1000"` para costo demo).
## Facturación y AP/GRNI
- Post factura: `POST /billing/invoices/{id}/post`
- Nota de crédito: `POST /billing/invoices/{id}/credit-note?amount=...&reason=...`
- PDF factura: `GET /pdf/invoice/{id}`
- Vendor Invoice: `POST /ap/vendor-invoice?po_id=...&amount=...`

## Auto-posting & COGS
- Recepción → asiento **Inventarios (1.1.3) / GRNI (2.1.3)**: `POST /logistics-auto/receipt/post?stockmove_id=...` (usa `reason='receipt@<costo_unit>'`).
- COGS en factura cliente: `POST /billing-cogs/invoices/{id}/post-cogs?method=wavg`
  - Crea **StockMove** negativo por ítem y asiento **COGS (5.1.1) / Inventarios (1.1.3)**.

## PDFs bonitos
- Cotización: `GET /pdfx/quote/{id}`
- Factura: `GET /pdf/invoice/{id}`

## E-Factura (stub Chile SII)
- Vista previa de payload DTE: `GET /e-invoice/payload/{id}`
  - Ajusta RUT de Emisor/Receptor, tasas e impuestos según tu integración.


## DTE Chile (Integración – Scaffold con Celery)
- Variables: `SII_ENV={cert|prod}`, `SII_CERT_PFX_PATH`, `SII_CERT_PASS`, `REDIS_URL`.
- Cola Celery: `dte`. Servicios `worker` y `beat` incluidos en compose.
- Endpoints:
  - `POST /e-invoice/issue/{invoice_id}` → encola emisión de DTE (33) y crea `DTERecord` (status ENVIADO).
  - `GET  /e-invoice/status/{dte_id}` → devuelve estado.
- Tareas:
  - `issue_dte(invoice_id)` → construye XML (stub), firma (stub) y envía (stub) → track_id.
  - `poll_status(dte_id)` → consulta estado (stub) y actualiza `DTERecord`.
> Para producción: reemplaza funciones *stub* en `app/integrations/sii_dte/__init__.py` por implementación real (firma XAdES/CAF/folios y endpoints SII).

## Folios/CAF
Tablas: `caf`, `folios`, `dte_records`. Carga CAFs y genera folios libres por tipo de DTE para producción.

## Compose
Incluye servicios `worker` y `beat` para Celery.

## DTE Chile – Integración real (firmado y envío)
- Requiere: `signxml`, `lxml`, `cryptography` y un **PFX** con certificado válido.
- Variables: `SII_ENV`, `SII_CERT_PFX_PATH`, `SII_CERT_PASS`.
- Endpoints:
  - Subir CAF: `POST /e-invoice-real/upload` (multipart: organization_id, tipo_dte, caf_xml)
  - Próximo folio: `GET /caf/next-folio?organization_id=1&tipo_dte=33`
  - Emitir DTE: `POST /e-invoice-real/issue/{invoice_id}?organization_id=1`
  - Estado DTE: `GET /e-invoice-real/status/{dte_id}`
- Tareas Celery: `issue_dte_real`, `poll_status_real`.
> Nota: Endpoints SII en `adapter.py`. En entorno real valida esquema/firmas exigidas por SII.

## Monitor DTE (Frontend)
- Página `DTEMonitor` con polling cada 5s, badges de estado y acción para refrescar estado por DTE.
- Se alimenta de `GET /e-invoice-real/records` y `GET /e-invoice-real/status/{dte_id}`.

## Factura PDF con TED/QR
- PDF incluye un **TED (placeholder)** y un **QR** que apunta a una URL de consulta (simulada).
- Ajusta el formato de TED y la URL según tu integración con SII.

## DTE PRO (cert env por defecto)
- Tipos soportados: **33** (Factura), **39** (Boleta), **61** (Nota de Crédito).
- Emitir: `POST /e-invoice-real/issue/{invoice_id}?organization_id=1&tipo_dte=33|39|61[&ref_invoice_folio=FOLIO]`
- Estado: `GET /e-invoice-real/status/{dte_id}`
- Monitor: Front `DTEMonitor` con columnas **tipo** y **folio**, link a PDF.
- CAF Admin: Front `CAFAdmin` con lista de CAFs, estadísticas y folios en vivo.
- Alembic: `tipo_dte` y `folio` agregados a `dte_records` (patch en versión inicial).
- Recomendado: **SII_ENV=cert** en `backend/.env` para pruebas.

## DTE PRO+ (TED real persistido)
- Config: `RUT_EMISOR=65.165.441-6` (editable en `.env`).
- Persistimos: `ted_hash`, `qr_url`, `xml_signed` en `dte_records`.
- Descargar XML firmado: `GET /e-invoice-real/xml/{dte_id}`
- Celery Beat: `poll_dte_pending` cada 10 min.
- PDF usa TED/QR desde BD; QR apunta al endpoint oficial SII con TED (hash base64).

## Reintentos DTE
- Endpoint: `POST /e-invoice-real/retry/{dte_id}` → reenvía **el mismo XML firmado** (mismo folio/TED) al SII.
- Historial: tabla `dte_retry_logs` guarda `attempted_at`, `track_id`, `status` por cada intento.
- Metadatos en `dte_records`: `last_retry_at`, `last_track_id`.
- UI: en **DTEMonitor**, verás botones **PDF**, **XML** y **Reintentar** (visible si estado es RECHAZADO/REPARO).
