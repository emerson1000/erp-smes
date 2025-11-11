
import React, { useEffect, useState } from "react";

function StatusPill({s}:{s:string}){
  const color = s?.toUpperCase().includes("ACEPT") ? "#16a34a" : s?.toUpperCase().includes("RECHAZ") ? "#dc2626" : "#2563eb";
  return <span style={{background:color, color:"#fff", padding:"2px 8px", borderRadius:999}}>{s||"PENDING"}</span>;
}

export default function DTEMonitor({API, headers}: any){
  const [rows, setRows] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const fetchRows = async ()=>{
    setLoading(true);
    const r = await fetch(`${API}/e-invoice-real/records?limit=100`, {headers});
    const j = await r.json();
    setRows(j);
    setLoading(false);
  };
  useEffect(()=>{ fetchRows(); const t = setInterval(fetchRows, 5000); return ()=> clearInterval(t); }, []);
  const refreshStatus = async (id:number)=>{
    await fetch(`${API}/e-invoice-real/status/${id}`, {headers});
    await fetchRows();
  };
  return <div className="p-4">
    <h2 className="text-xl font-bold">DTE Monitor</h2>
    <button onClick={fetchRows} disabled={loading}>{loading? "Cargando..." : "Actualizar"}</button>
    <table className="mt-3 w-full text-sm">
      <thead><tr><th style={{textAlign:"left"}}>DTE ID</th><th>Tipo</th><th>Folio</th><th>Invoice</th><th>Track</th><th>Status</th><th>Acciones</th></tr></thead>
      <tbody>
        {rows.map(r=>(
          <tr key={r.id}>
            <td>{r.id}</td>
            <td>{r.tipo_dte||33}</td>
            <td>{r.folio||'-'}</td>
            <td>{r.invoice_id}</td>
            <td style={{fontFamily:"monospace"}}>{r.track_id}</td>
            <td><StatusPill s={r.status}/></td>
            <td>
              <button onClick={()=>refreshStatus(r.id)}>Refrescar</button>
              <a style={{marginLeft:8}} href={`${API}/pdf/invoice/${r.invoice_id}`} target="_blank" rel="noreferrer">PDF</a>
              <a style={{marginLeft:8}} href={`${API}/e-invoice-real/xml/${r.id}`} target="_blank" rel="noreferrer">XML</a>
            
              {(r.status||'').toUpperCase().includes('RECHAZ') || (r.status||'').toUpperCase().includes('REPARO') ? (
                <button style={{marginLeft:8}} onClick={async ()=>{ await fetch(`${API}/e-invoice-real/retry/${r.id}`, {method:'POST', headers}); await fetchRows(); }}>Reintentar</button>
              ) : null}
</td>
          </tr>
        ))}
      </tbody>
    </table>
  </div>
}
