import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { useParams, Link } from "react-router-dom";

type PolicyVersion = { id: number; lender_id: string; version: string; status: string; policy_json: any };

export default function PolicyEditorPage() {
  const { lenderId, policyVersionId } = useParams();
  const pvId = Number(policyVersionId);

  const [pv, setPv] = useState<PolicyVersion | null>(null);
  const [text, setText] = useState("");
  const [saving, setSaving] = useState(false);
  const [activating, setActivating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      const r = await api.get<PolicyVersion[]>(`/lenders/${lenderId}/policy_versions`);
      const found = r.data.find(x => x.id === pvId) || null;
      setPv(found);
      setText(found ? JSON.stringify(found.policy_json, null, 2) : "");
    })();
  }, [lenderId, pvId]);

  const parsed = useMemo(() => {
    try { return JSON.parse(text); } catch { return null; }
  }, [text]);

  const save = async () => {
    setError(null);
    if (!parsed) { setError("Invalid JSON."); return; }
    setSaving(true);
    try {
      const r = await api.put(`/policy_versions/${pvId}`, { policy_json: parsed });
      setPv(r.data);
    } catch (e: any) {
      setError(e?.response?.data?.detail || "Save failed.");
    } finally {
      setSaving(false);
    }
  };

  const activate = async () => {
    setError(null);
    setActivating(true);
    try {
      const r = await api.post(`/policy_versions/${pvId}/activate`);
      setPv(r.data);
    } catch (e: any) {
      setError(e?.response?.data?.detail || "Activate failed.");
    } finally {
      setActivating(false);
    }
  };

  if (!pv) return (
    <div className="space-y-3">
      <div className="text-sm">Policy not found.</div>
      <Link className="text-sm text-slate-600 hover:underline" to="/policies">Back</Link>
    </div>
  );

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <div>
          <div className="text-xl font-semibold">Policy Editor</div>
          <div className="text-xs text-slate-500">
            Lender: {pv.lender_id} • Version: {pv.version} • Status: {pv.status}
          </div>
        </div>
        <Link className="text-sm text-slate-600 hover:underline" to="/policies">Back</Link>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 text-rose-800 p-3 text-sm">
          {error}
        </div>
      )}

      <textarea
        className="w-full min-h-[420px] rounded-xl border bg-white p-3 font-mono text-xs"
        value={text}
        onChange={e => setText(e.target.value)}
      />

      <div className="flex gap-2">
        <button
          onClick={save}
          disabled={saving}
          className="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save"}
        </button>

        <button
          onClick={activate}
          disabled={activating}
          className="rounded-lg bg-emerald-700 text-white px-4 py-2 text-sm disabled:opacity-50"
        >
          {activating ? "Activating..." : "Activate"}
        </button>

        <div className="text-xs text-slate-500 self-center">
          Tip: edit thresholds, add rules, or add programs/tier blocks.
        </div>
      </div>
    </div>
  );
}
