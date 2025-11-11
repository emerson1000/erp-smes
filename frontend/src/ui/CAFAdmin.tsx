
import React, { useEffect, useState } from "react";

export default function CAFAdmin({API, headers}: any){
  const [list, setList] = useState<any[]>([]);
  const [stats, setStats] = useState<any[]>([]);
  const [selected, setSelected] = useState<number|null>(null);
  const [folios, setFolios] = useState<any[]>([]);
  const fetchAll = async ()=>{
    const r1 = await fetch(`${API}/caf/list`, {headers}); setList(await r1.json());
    const r2 = await fetch(`${API}/caf/usage-stats`, {headers}); setStats(await r2.json());
  };
  const openFolios = async (caf_id:number)=>{
    setSelected(caf_id);
    const r = await fetch(`${API}/caf/${caf_id}/folios`, {headers}); setFolios(await r.json());
  };
  useEffect(()=>{ fetchAll(); const t=setInterval(fetchAll,10000); return ()=> clearInterval(t); },[])
  return <div className="p-4">
    <h2 className="text-xl font-bold">CAF Admin</h2>
    <h3 className="font-semibold mt-2">Uso por tipo</h3>
    <table className="text-sm">
      <thead><tr><th>Tipo</th><th>Total</th><th>Usados</th><th>Libres</th></tr></thead>
      <tbody>{stats.map((s:any)=><tr key={s.tipo_dte}><td>{s.tipo_dte}</td><td>{s.total}</td><td>{s.used}</td><td>{s.free}</td></tr>)}</tbody>
    </table>
    <h3 className="font-semibold mt-4">CAFs</h3>
    <table className="text-sm w-full">
      <thead><tr><th>ID</th><th>Org</th><th>Tipo</th><th>Rango</th><th>Folios</th></tr></thead>
      <tbody>{list.map((c:any)=><tr key={c.id}><td>{c.id}</td><td>{c.organization_id}</td><td>{c.tipo_dte}</td><td>{c["from"]}–{c["to"]}</td><td><button onClick={()=>openFolios(c.id)}>Ver</button></td></tr>)}</tbody>
    </table>
    {selected && <div className="mt-4 border p-2 rounded">
      <div className="font-semibold">Folios de CAF #{selected}</div>
      <div className="grid" style={{display:"grid", gridTemplateColumns:"repeat(6,1fr)", gap:6, maxHeight:300, overflow:"auto"}}>
        {folios.map((f:any)=><span key={f.id} style={{padding:"2px 6px", borderRadius:4, background:f.used?"#fecaca":"#dcfce7"}}>{f.folio}</span>)}
      </div>
    </div>}
  </div>
}
