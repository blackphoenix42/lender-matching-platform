import React, { useEffect, useState } from "react";
import { api } from "../api";
import { Link } from "react-router-dom";

type Lender = { id: string; name: string; active: boolean };
type PolicyVersion = { id: number; lender_id: string; version: string; status: string; policy_json: any };

export default function PoliciesPage() {
  const [lenders, setLenders] = useState<Lender[]>([]);
  const [versions, setVersions] = useState<Record<string, PolicyVersion[]>>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      const ls = await api.get<Lender[]>("/lenders");
      setLenders(ls.data);
      const map: Record<string, PolicyVersion[]> = {};
      for (const l of ls.data) {
        const pv = await api.get<PolicyVersion[]>(`/lenders/${l.id}/policy_versions`);
        map[l.id] = pv.data;
      }
      setVersions(map);
      setLoading(false);
    })();
  }, []);

  if (loading) return <div>Loading…</div>;

  return (
    <div className="space-y-4">
      <h1 className="text-xl font-semibold">Policies</h1>
      <div className="grid gap-3">
        {lenders.map(l => {
          const pvs = versions[l.id] || [];
          const active = pvs.find(x => x.status === "active");
          return (
            <div key={l.id} className="rounded-xl border bg-white p-4">
              <div className="flex items-start justify-between">
                <div>
                  <div className="font-medium">{l.name}</div>
                  <div className="text-xs text-slate-500">ID: {l.id}</div>
                </div>
                <div className="text-xs">
                  <span className={"px-2 py-1 rounded-full " + (active ? "bg-emerald-100 text-emerald-800" : "bg-slate-100 text-slate-700")}>
                    {active ? `Active: ${active.version}` : "No active version"}
                  </span>
                </div>
              </div>

              <div className="mt-3 text-sm">
                <div className="text-xs text-slate-500 mb-1">Versions</div>
                <div className="flex flex-wrap gap-2">
                  {pvs.map(p => (
                    <Link
                      key={p.id}
                      to={`/policies/${l.id}/${p.id}`}
                      className="rounded-lg border px-2 py-1 text-xs hover:bg-slate-50"
                    >
                      {p.version} • {p.status}
                    </Link>
                  ))}
                  {pvs.length === 0 && <div className="text-xs text-slate-600">None</div>}
                </div>
              </div>

              <NewVersion l={l} onCreated={(pv) => {
                setVersions(prev => ({ ...prev, [l.id]: [pv, ...(prev[l.id] || [])] }));
              }} />
            </div>
          );
        })}
      </div>
    </div>
  );
}

function NewVersion({ l, onCreated }: { l: Lender; onCreated: (pv: any) => void }) {
  const [version, setVersion] = useState("");
  const [creating, setCreating] = useState(false);

  const create = async () => {
    setCreating(true);
    try {
      const blank = { lender_id: l.id, version, programs: [] };
      const r = await api.post(`/lenders/${l.id}/policy_versions`, { version, policy_json: blank });
      onCreated(r.data);
      setVersion("");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="mt-4 flex items-center gap-2">
      <input
        className="rounded-lg border px-3 py-2 text-sm w-40"
        placeholder="new version"
        value={version}
        onChange={e => setVersion(e.target.value)}
      />
      <button
        className="rounded-lg bg-slate-900 text-white px-3 py-2 text-sm disabled:opacity-50"
        disabled={!version || creating}
        onClick={create}
      >
        {creating ? "Creating..." : "Create Draft"}
      </button>
    </div>
  );
}
