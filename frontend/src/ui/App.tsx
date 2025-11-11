import React, { useEffect, useMemo, useState } from 'react'
import axios from 'axios'
import './App.css'

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000'
const TOKEN_KEY = 'erp-smes-token'
const EMAIL_KEY = 'erp-smes-email'

type PageKey = 'dashboard' | 'products' | 'customers' | 'suppliers' | 'accounts' | 'ai'
type HeadersMap = Record<string, string>
type ToastTone = 'success' | 'error'
type Toast = { message: string; tone: ToastTone }

const NAVIGATION: Array<{ key: PageKey; label: string; caption: string }> = [
  { key: 'dashboard', label: 'Panel', caption: 'Resumen contable' },
  { key: 'products', label: 'Inventario', caption: 'Productos y stock' },
  { key: 'customers', label: 'Clientes', caption: 'CRM liviano' },
  { key: 'suppliers', label: 'Proveedores', caption: 'Compras y logística' },
  { key: 'accounts', label: 'Contabilidad', caption: 'Plan de cuentas' },
  { key: 'ai', label: 'IA Assist', caption: 'OCR y automatizaciones' },
]

const SAMPLE_ACCOUNT_CSV = encodeURIComponent(
  [
    'code,name,type',
    '1000,Caja y Bancos,asset',
    '1100,Cuentas por Cobrar,asset',
    '2100,Proveedores,liability',
    '4100,Ingresos por Servicios,income',
    '5100,Gastos Operacionales,expense',
  ].join('\n'),
)

const extractErrorMessage = (error: unknown, fallback = 'Ocurrió un error inesperado') => {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as { detail?: string | string[] } | undefined
    if (Array.isArray(data?.detail)) return data.detail.join(', ')
    if (typeof data?.detail === 'string') return data.detail
    return error.message || fallback
  }
  if (error instanceof Error) return error.message || fallback
  return fallback
}

export default function App() {
  const [email, setEmail] = useState('admin@demo.cl')
  const [password, setPassword] = useState('admin')
  const [token, setToken] = useState<string | null>(null)
  const [page, setPage] = useState<PageKey>('dashboard')
  const [isLoggingIn, setIsLoggingIn] = useState(false)
  const [toast, setToast] = useState<Toast | null>(null)

  useEffect(() => {
    const savedToken = localStorage.getItem(TOKEN_KEY)
    const savedEmail = localStorage.getItem(EMAIL_KEY)
    if (savedToken) setToken(savedToken)
    if (savedEmail) setEmail(savedEmail)
  }, [])

  useEffect(() => {
    if (!toast) return
    const timer = setTimeout(() => setToast(null), 4000)
    return () => clearTimeout(timer)
  }, [toast])

  const headers = useMemo<HeadersMap | undefined>(() => {
    if (!token) return undefined
    return {
      Authorization: `Bearer ${token}`,
      'X-Org-ID': '1',
    }
  }, [token])

  const notify = (tone: ToastTone, message: string) => setToast({ tone, message })

  const handleLogin = async (event: React.FormEvent) => {
    event.preventDefault()
    try {
      setIsLoggingIn(true)
      const response = await axios.post(`${API}/auth/login`, null, { params: { email, password } })
      setToken(response.data.access_token)
      localStorage.setItem(TOKEN_KEY, response.data.access_token)
      localStorage.setItem(EMAIL_KEY, email)
      notify('success', 'Sesión iniciada correctamente')
    } catch (error) {
      notify('error', extractErrorMessage(error, 'Credenciales inválidas'))
    } finally {
      setIsLoggingIn(false)
    }
  }

  const handleLogout = () => {
    setToken(null)
    localStorage.removeItem(TOKEN_KEY)
    notify('success', 'Sesión cerrada')
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="brand">
          <h1>ERP-SMES</h1>
          <p className="brand-tagline">La suite modular para pymes: ventas, compras, inventario y contabilidad integrados.</p>
        </div>
        {token && (
          <div className="session-pill">
            <span className="session-label">Usuario</span>
            <strong>{email}</strong>
          </div>
        )}
      </header>

      <main className="app-body">
        {!token ? (
          <section className="login-card">
            <h2>Inicia sesión</h2>
            <p className="muted">Prueba el panel con el administrador generado automáticamente.</p>
            <form className="login-form" onSubmit={handleLogin}>
              <label>
                <span>Email</span>
                <input value={email} onChange={(event) => setEmail(event.target.value)} type="email" placeholder="admin@demo.cl" required />
              </label>
              <label>
                <span>Contraseña</span>
                <input value={password} onChange={(event) => setPassword(event.target.value)} type="password" placeholder="********" required />
              </label>
              <button className="btn btn-primary" type="submit" disabled={isLoggingIn}>
                {isLoggingIn ? 'Ingresando…' : 'Entrar al panel'}
              </button>
            </form>
            <small className="muted">Guardamos las credenciales localmente para agilizar futuras sesiones.</small>
          </section>
        ) : (
          <div className="layout">
            <aside className="sidebar">
              {NAVIGATION.map((item) => (
                <button
                  key={item.key}
                  className={`sidebar-button ${page === item.key ? 'is-active' : ''}`}
                  onClick={() => setPage(item.key)}
                >
                  <span>{item.label}</span>
                  <small>{item.caption}</small>
                </button>
              ))}
              <button className="sidebar-button logout" onClick={handleLogout}>
                <span>Cerrar sesión</span>
                <small>Salir del panel</small>
              </button>
            </aside>
            <section className="content-area">
              {page === 'dashboard' && <Dashboard API={API} headers={headers} />}
              {page === 'products' && <Products API={API} headers={headers} onNotify={notify} />}
              {page === 'customers' && <Customers API={API} headers={headers} onNotify={notify} />}
              {page === 'suppliers' && <Suppliers API={API} headers={headers} onNotify={notify} />}
              {page === 'accounts' && <Accounts API={API} headers={headers} onNotify={notify} />}
              {page === 'ai' && <AIWorkspace API={API} headers={headers} onNotify={notify} />}
            </section>
          </div>
        )}
      </main>

      <footer className="app-footer">
        <span>ERP-SMES · FastAPI + React · Multi-tenant listo para producción</span>
        <small>Incluye DTE SII, Kardex, reportes financieros y plan IFRS PYMES.</small>
      </footer>

      {toast && <div className={`toast toast-${toast.tone}`}>{toast.message}</div>}
    </div>
  )
}

type OCRItem = {
  description?: string | null
  quantity?: number | null
  unit_price?: number | null
  total?: number | null
}

type OCRStructured = {
  supplier_name?: string | null
  tax_id?: string | null
  invoice_number?: string | null
  issue_date?: string | null
  due_date?: string | null
  currency?: string | null
  subtotal?: number | null
  tax?: number | null
  total?: number | null
  items?: OCRItem[]
  raw_fields?: Record<string, string>
}

type OCRResponse = {
  text: string
  structured: OCRStructured
  warnings: string[]
}

function AIWorkspace({ API, headers, onNotify }: { API: string; headers?: HeadersMap; onNotify: (tone: ToastTone, message: string) => void }) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [result, setResult] = useState<OCRResponse | null>(null)
  const [loading, setLoading] = useState(false)

  const handleUpload = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!headers || !selectedFile) {
      onNotify('error', 'Selecciona un PDF o imagen de factura para procesar.')
      return
    }
    try {
      setLoading(true)
      const formData = new FormData()
      formData.append('file', selectedFile)
      const response = await axios.post<OCRResponse>(`${API}/ai/ocr/invoices`, formData, {
        headers: {
          ...headers,
          'Content-Type': 'multipart/form-data',
        },
      })
      setResult(response.data)
      onNotify('success', 'Factura analizada con éxito')
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo procesar el documento'))
      setResult(null)
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Asistente OCR de Facturas</h2>
          <p className="card-subtitle">Carga facturas en PDF/JPG y deja que la IA extraiga proveedor, totales e ítems.</p>
        </div>
      </header>
      <div className="card-body">
        <form className="form-grid" onSubmit={handleUpload}>
          <label className="dropzone">
            <input
              type="file"
              accept=".pdf,.png,.jpg,.jpeg"
              onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)}
            />
            <span>{selectedFile ? selectedFile.name : 'Arrastra o selecciona un PDF / imagen de factura'}</span>
          </label>
          <div className="action-group">
            <button className="btn btn-primary" type="submit" disabled={loading}>
              {loading ? 'Analizando…' : 'Ejecutar OCR'}
            </button>
            <button
              className="btn btn-ghost"
              type="button"
              onClick={() => {
                setSelectedFile(null)
                setResult(null)
              }}
            >
              Limpiar
            </button>
          </div>
        </form>
        {result && (
          <div className="ai-results">
            <div className="ai-grid">
              <div className="ai-card">
                <h3>Datos principales</h3>
                <ul className="list">
                  <li><strong>Proveedor:</strong> {result.structured.supplier_name || '—'}</li>
                  <li><strong>RUT:</strong> {result.structured.tax_id || '—'}</li>
                  <li><strong>N° factura:</strong> {result.structured.invoice_number || '—'}</li>
                  <li><strong>Fecha emisión:</strong> {result.structured.issue_date || '—'}</li>
                  <li><strong>Fecha vencimiento:</strong> {result.structured.due_date || '—'}</li>
                  <li><strong>Moneda:</strong> {result.structured.currency || '—'}</li>
                  <li><strong>Subtotal:</strong> {result.structured.subtotal ? `$${result.structured.subtotal}` : '—'}</li>
                  <li><strong>Impuestos:</strong> {result.structured.tax ? `$${result.structured.tax}` : '—'}</li>
                  <li><strong>Total:</strong> {result.structured.total ? `$${result.structured.total}` : '—'}</li>
                </ul>
              </div>
              <div className="ai-card">
                <h3>Ítems detectados</h3>
                {result.structured.items && result.structured.items.length > 0 ? (
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Descripción</th>
                        <th className="text-right">Cantidad</th>
                        <th className="text-right">Precio</th>
                        <th className="text-right">Total</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.structured.items.map((item, index) => (
                        <tr key={index}>
                          <td>{item.description || '—'}</td>
                          <td className="text-right">{item.quantity ?? '—'}</td>
                          <td className="text-right">{item.unit_price ?? '—'}</td>
                          <td className="text-right">{item.total ?? '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                ) : (
                  <div className="empty-state">No se identificaron ítems individualizados.</div>
                )}
              </div>
            </div>
            <div className="ai-card">
              <h3>Texto extraído</h3>
              <pre className="ocr-text">{result.text}</pre>
            </div>
            {result.warnings.length > 0 && (
              <div className="ai-card warning">
                <h3>Observaciones</h3>
                <ul>
                  {result.warnings.map((warning, index) => (
                    <li key={index}>{warning}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  )
}

function Dashboard({ API, headers }: { API: string; headers?: HeadersMap }) {
  const [trial, setTrial] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!headers) return
    const fetchData = async () => {
      try {
        setLoading(true)
        const response = await axios.get(`${API}/reports/trial-balance`, { headers })
        setTrial(response.data)
        setError(null)
      } catch (err) {
        setError(extractErrorMessage(err, 'No se pudo cargar el balance'))
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [API, headers])

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Panel financiero</h2>
          <p className="card-subtitle">Balance de comprobación con el detalle de cuentas.</p>
        </div>
        <a className="btn btn-ghost" href={`${API}/reports/export/accounts.xlsx`} target="_blank" rel="noreferrer">
          Descargar Excel
        </a>
      </header>
      <div className="card-body">
        {loading && <div className="empty-state">Cargando información…</div>}
        {error && <div className="empty-state error">{error}</div>}
        {!loading && !error && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Código</th>
                <th>Cuenta</th>
                <th className="text-right">Débito</th>
                <th className="text-right">Crédito</th>
              </tr>
            </thead>
            <tbody>
              {trial.map((row: any, index: number) => (
                <tr key={index}>
                  <td>{row.code}</td>
                  <td>{row.name}</td>
                  <td className="text-right">${Number(row.debit || 0).toLocaleString('es-CL')}</td>
                  <td className="text-right">${Number(row.credit || 0).toLocaleString('es-CL')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  )
}

function Products({ API, headers, onNotify }: { API: string; headers?: HeadersMap; onNotify: (tone: ToastTone, message: string) => void }) {
  const [items, setItems] = useState<any[]>([])
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [form, setForm] = useState({ sku: '', name: '', unit: 'ea', price: '0' })
  const [loading, setLoading] = useState(false)
  const pageSize = 10

  const load = async () => {
    if (!headers) return
    try {
      setLoading(true)
      const response = await axios.get(`${API}/inventory/products`, { headers })
      setItems(response.data)
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo cargar el inventario'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [API, headers])

  const filtered = useMemo(() => {
    const query = search.trim().toLowerCase()
    if (!query) return items
    return items.filter((item) =>
      (item.sku || '').toLowerCase().includes(query) ||
      (item.name || '').toLowerCase().includes(query)
    )
  }, [items, search])

  const createProduct = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!headers) return
    try {
      await axios.post(`${API}/inventory/products`, {
        sku: form.sku,
        name: form.name,
        unit: form.unit,
        price: Number(form.price) || 0,
      }, { headers })
      setForm({ sku: '', name: '', unit: 'ea', price: '0' })
      setPage(1)
      onNotify('success', 'Producto creado correctamente')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo crear el producto'))
    }
  }

  const deleteProduct = async (id: number) => {
    if (!headers) return
    if (!window.confirm('¿Eliminar este producto?')) return
    try {
      await axios.delete(`${API}/inventory/products/${id}`, { headers })
      onNotify('success', 'Producto eliminado')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo eliminar el producto'))
    }
  }

  const paginated = filtered.slice((page - 1) * pageSize, page * pageSize)

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Inventario</h2>
          <p className="card-subtitle">Productos, unidades de medida y precios de venta.</p>
        </div>
        <span className="badge">{items.length} productos</span>
      </header>
      <div className="card-body grid-two">
        <form className="form-grid" onSubmit={createProduct}>
          <h3 className="form-title">Nuevo producto</h3>
          <label>
            <span>SKU</span>
            <input value={form.sku} onChange={(event) => setForm({ ...form, sku: event.target.value })} placeholder="SKU-001" required />
          </label>
          <label>
            <span>Nombre</span>
            <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Nombre comercial" required />
          </label>
          <div className="form-inline">
            <label>
              <span>Unidad</span>
              <input value={form.unit} onChange={(event) => setForm({ ...form, unit: event.target.value })} placeholder="ea" required />
            </label>
            <label>
              <span>Precio</span>
              <input value={form.price} onChange={(event) => setForm({ ...form, price: event.target.value })} type="number" min="0" step="0.01" required />
            </label>
          </div>
          <button className="btn btn-primary" type="submit">Guardar producto</button>
        </form>

        <div className="list-panel">
          <div className="list-toolbar">
            <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Buscar por SKU o nombre" />
          </div>
          {loading ? (
            <div className="empty-state">Cargando inventario…</div>
          ) : paginated.length === 0 ? (
            <div className="empty-state">No hay productos registrados.</div>
          ) : (
            <table className="data-table">
              <thead>
                <tr>
                  <th>SKU</th>
                  <th>Nombre</th>
                  <th>Unidad</th>
                  <th className="text-right">Precio</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {paginated.map((item: any) => (
                  <tr key={item.id}>
                    <td>{item.sku}</td>
                    <td>{item.name}</td>
                    <td>{item.unit}</td>
                    <td className="text-right">${Number(item.price || 0).toLocaleString('es-CL')}</td>
                    <td className="text-right">
                      <button className="btn btn-ghost danger" type="button" onClick={() => deleteProduct(item.id)}>
                        Eliminar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {filtered.length > pageSize && (
            <div className="pager">
              <button className="btn btn-ghost" type="button" onClick={() => setPage(Math.max(1, page - 1))}>
                Anterior
              </button>
              <span>Página {page}</span>
              <button className="btn btn-ghost" type="button" onClick={() => setPage(page + 1)}>
                Siguiente
              </button>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}

function Customers({ API, headers, onNotify }: { API: string; headers?: HeadersMap; onNotify: (tone: ToastTone, message: string) => void }) {
  const [items, setItems] = useState<any[]>([])
  const [form, setForm] = useState({ name: '', email: '' })
  const [loading, setLoading] = useState(false)

  const load = async () => {
    if (!headers) return
    try {
      setLoading(true)
      const response = await axios.get(`${API}/sales/customers`, { headers })
      setItems(response.data)
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudieron cargar los clientes'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [API, headers])

  const createCustomer = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!headers) return
    try {
      await axios.post(`${API}/sales/customers`, { name: form.name, email: form.email || null }, { headers })
      setForm({ name: '', email: '' })
      onNotify('success', 'Cliente creado')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo crear el cliente'))
    }
  }

  const deleteCustomer = async (id: number) => {
    if (!headers) return
    if (!window.confirm('¿Eliminar este cliente?')) return
    try {
      await axios.delete(`${API}/sales/customers/${id}`, { headers })
      onNotify('success', 'Cliente eliminado')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo eliminar el cliente'))
    }
  }

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Clientes</h2>
          <p className="card-subtitle">Gestiona tu cartera y automatiza campañas.</p>
        </div>
        <span className="badge">{items.length} clientes</span>
      </header>
      <div className="card-body grid-two">
        <form className="form-grid" onSubmit={createCustomer}>
          <h3 className="form-title">Nuevo cliente</h3>
          <label>
            <span>Nombre</span>
            <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Razón social o nombre" required />
          </label>
          <label>
            <span>Email</span>
            <input value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="cliente@empresa.cl" type="email" />
          </label>
          <button className="btn btn-primary" type="submit">Guardar cliente</button>
        </form>
        <div className="list-panel">
          {loading ? (
            <div className="empty-state">Cargando clientes…</div>
          ) : items.length === 0 ? (
            <div className="empty-state">Aún no registras clientes.</div>
          ) : (
            <ul className="list">
              {items.map((item: any) => (
                <li key={item.id} className="list-item">
                  <div>
                    <strong>{item.name}</strong>
                    {item.email && <span className="muted">{item.email}</span>}
                  </div>
                  <button className="btn btn-ghost danger" type="button" onClick={() => deleteCustomer(item.id)}>
                    Eliminar
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}

function Suppliers({ API, headers, onNotify }: { API: string; headers?: HeadersMap; onNotify: (tone: ToastTone, message: string) => void }) {
  const [items, setItems] = useState<any[]>([])
  const [form, setForm] = useState({ name: '', email: '' })
  const [loading, setLoading] = useState(false)

  const load = async () => {
    if (!headers) return
    try {
      setLoading(true)
      const response = await axios.get(`${API}/logistics/suppliers`, { headers })
      setItems(response.data)
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudieron cargar los proveedores'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [API, headers])

  const createSupplier = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!headers) return
    try {
      await axios.post(`${API}/logistics/suppliers`, { name: form.name, email: form.email || null }, { headers })
      setForm({ name: '', email: '' })
      onNotify('success', 'Proveedor creado')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo crear el proveedor'))
    }
  }

  const deleteSupplier = async (id: number) => {
    if (!headers) return
    if (!window.confirm('¿Eliminar este proveedor?')) return
    try {
      await axios.delete(`${API}/logistics/suppliers/${id}`, { headers })
      onNotify('success', 'Proveedor eliminado')
      load()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo eliminar el proveedor'))
    }
  }

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Proveedores</h2>
          <p className="card-subtitle">Centraliza contactos y condiciones comerciales.</p>
        </div>
        <span className="badge">{items.length} proveedores</span>
      </header>
      <div className="card-body grid-two">
        <form className="form-grid" onSubmit={createSupplier}>
          <h3 className="form-title">Nuevo proveedor</h3>
          <label>
            <span>Nombre</span>
            <input value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} placeholder="Proveedor SPA" required />
          </label>
          <label>
            <span>Email</span>
            <input value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="contacto@proveedor.cl" type="email" />
          </label>
          <button className="btn btn-primary" type="submit">Guardar proveedor</button>
        </form>
        <div className="list-panel">
          {loading ? (
            <div className="empty-state">Cargando proveedores…</div>
          ) : items.length === 0 ? (
            <div className="empty-state">Aún no registras proveedores.</div>
          ) : (
            <ul className="list">
              {items.map((item: any) => (
                <li key={item.id} className="list-item">
                  <div>
                    <strong>{item.name}</strong>
                    {item.email && <span className="muted">{item.email}</span>}
                  </div>
                  <button className="btn btn-ghost danger" type="button" onClick={() => deleteSupplier(item.id)}>
                    Eliminar
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </section>
  )
}

function Accounts({ API, headers, onNotify }: { API: string; headers?: HeadersMap; onNotify: (tone: ToastTone, message: string) => void }) {
  const [items, setItems] = useState<any[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)

  useEffect(() => {
    if (!headers) return
    const fetchData = async () => {
      try {
        setLoading(true)
        const response = await axios.get(`${API}/finance/accounts`, { headers })
        setItems(response.data)
      } catch (err) {
        setError(extractErrorMessage(err, 'No se pudieron cargar las cuentas'))
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [API, headers])

  const handleImport = async (event: React.FormEvent) => {
    event.preventDefault()
    if (!headers || !selectedFile) {
      onNotify('error', 'Selecciona un archivo CSV o Excel.')
      return
    }
    try {
      setUploading(true)
      const formData = new FormData()
      formData.append('file', selectedFile)
      const response = await axios.post(`${API}/finance/accounts/import`, formData, {
        headers: {
          ...headers,
          'Content-Type': 'multipart/form-data',
        },
      })
      onNotify('success', `Importadas ${response.data.imported} cuentas. Omitidas: ${response.data.skipped}`)
      setSelectedFile(null)
      ;(event.target as HTMLFormElement).reset()
      const fetchData = async () => {
        try {
          setLoading(true)
          const refreshed = await axios.get(`${API}/finance/accounts`, { headers })
          setItems(refreshed.data)
          setError(null)
        } catch (err) {
          setError(extractErrorMessage(err, 'No se pudieron cargar las cuentas'))
        } finally {
          setLoading(false)
        }
      }
      fetchData()
    } catch (error) {
      onNotify('error', extractErrorMessage(error, 'No se pudo importar el plan de cuentas'))
    } finally {
      setUploading(false)
    }
  }

  return (
    <section className="card">
      <header className="card-header">
        <div>
          <h2 className="card-title">Plan de cuentas</h2>
          <p className="card-subtitle">Estructura IFRS PYMES lista para los reportes.</p>
        </div>
        <div className="action-group">
          <a className="btn btn-ghost" href={`${API}/reports/export/accounts.csv`} target="_blank" rel="noreferrer">
            Exportar CSV
          </a>
          <a className="btn btn-ghost" href={`${API}/reports/export/accounts.xlsx`} target="_blank" rel="noreferrer">
            Exportar Excel
          </a>
        </div>
      </header>
      <div className="card-body">
        <form className="form-grid" onSubmit={handleImport} style={{ marginBottom: 12 }}>
          <h3 className="form-title">Importar plan de cuentas</h3>
          <p className="muted">Acepta CSV o Excel con columnas <strong>code, name, type</strong>.</p>
          <input type="file" accept=".csv,.xls,.xlsx" onChange={(event) => setSelectedFile(event.target.files?.[0] ?? null)} />
          <div className="action-group">
            <button className="btn btn-primary" type="submit" disabled={uploading}>
              {uploading ? 'Importando…' : 'Subir archivo'}
            </button>
            <a
              className="btn btn-ghost"
              href={`data:text/csv;charset=utf-8,${SAMPLE_ACCOUNT_CSV}`}
              download="accounts_sample.csv"
            >
              Descargar plantilla
            </a>
          </div>
        </form>
        {loading && <div className="empty-state">Cargando plan de cuentas…</div>}
        {error && <div className="empty-state error">{error}</div>}
        {!loading && !error && (
          <table className="data-table">
            <thead>
              <tr>
                <th>Código</th>
                <th>Nombre</th>
                <th>Tipo</th>
              </tr>
            </thead>
            <tbody>
              {items.map((item: any) => (
                <tr key={item.id}>
                  <td>{item.code}</td>
                  <td>{item.name}</td>
                  <td><span className="badge badge-muted">{item.type}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </section>
  )
}

