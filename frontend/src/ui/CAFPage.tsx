
import React, { useState } from "react";

export default function CAFPage({API, headers}: any){
  const [org, setOrg] = useState(1);
  const [tipo, setTipo] = useState(33);
  const [file, setFile] = useState<File|null>(null);
  const [msg, setMsg] = useState<string>("");

  const upload = async () => {
    if(!file){ setMsg("Selecciona un CAF.xml"); return; }
    const form = new FormData();
    form.append("organization_id", String(org));
    form.append("tipo_dte", String(tipo));
    form.append("caf_xml", file);
    const r = await fetch(`${API}/e-invoice-real/upload`, { method:"POST", body: form, headers: { ...headers } as any });
    const j = await r.json();
    setMsg(JSON.stringify(j));
  };

  const nextFolio = async () => {
    const r = await fetch(`${API}/caf/next-folio?organization_id=${org}&tipo_dte=${tipo}`, { headers });
    const j = await r.json();
    setMsg(JSON.stringify(j));
  };

  return <div className="p-4">
    <h2 className="text-xl font-bold">CAF & Folios</h2>
    <div className="flex gap-2 items-center">
      <input type="number" value={org} onChange={e=>setOrg(parseInt(e.target.value))} />
      <input type="number" value={tipo} onChange={e=>setTipo(parseInt(e.target.value))} />
      <input type="file" onChange={e=> setFile(e.target.files?.[0] || null)} />
      <button onClick={upload}>Subir CAF</button>
      <button onClick={nextFolio}>Ver próximo folio</button>
    </div>
    <pre className="mt-4 text-sm">{msg}</pre>
  </div>
}
