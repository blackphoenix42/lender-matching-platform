import React, { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import { useParams, Link } from "react-router-dom";
import RuleBadge from "../components/RuleBadge";

type AppOut = any;

type RuleEval = {
  rule_id: string;
  passed: boolean;
  fact_value: any;
  expected: any;
  message: string;
};

type MatchResult = {
  lender_id: string;
  lender_name: string;
  eligible: boolean;
  selected_program_id: string | null;
  fit_score: number;
  rejection_reasons: string[];
  rule_evaluations: RuleEval[];
};

export default function ApplicationDetailPage() {
  const { id } = useParams();
  const appId = Number(id);
  const [appData, setAppData] = useState<AppOut | null>(null);
  const [runId, setRunId] = useState<number | null>(null);
  const [results, setResults] = useState<MatchResult[] | null>(null);
  const [loading, setLoading] = useState(true);
  const [underwriting, setUnderwriting] = useState(false);

  useEffect(() => {
    setLoading(true);
    api.get(`/applications/${appId}`).then(r => {
      setAppData(r.data);
      setLoading(false);
    });
  }, [appId]);

  const startUnderwrite = async () => {
    setUnderwriting(true);
    try {
      const r = await api.post(`/applications/${appId}/underwrite`);
      setRunId(r.data.run_id);
      const rr = await api.get(`/underwriting_runs/${r.data.run_id}/results`);
      setResults(rr.data);
    } finally {
      setUnderwriting(false);
    }
  };

  const { eligible, ineligible } = useMemo(() => {
    const rs = results || [];
    return {
      eligible: rs.filter(x => x.eligible),
      ineligible: rs.filter(x => !x.eligible)
    };
  }, [results]);

  if (loading) return <div>Loading…</div>;
  if (!appData) return <div>Not found.</div>;

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Application #{appData.id}</h1>
        <Link to="/" className="text-sm text-slate-600 hover:underline">Back</Link>
      </div>

      <div className="rounded-xl border bg-white p-4">
        <div className="text-sm text-slate-700 grid md:grid-cols-3 gap-2">
          <div><span className="text-slate-500">Industry:</span> {appData.business.industry}</div>
          <div><span className="text-slate-500">State:</span> {appData.business.state}</div>
          <div><span className="text-slate-500">TIB (months):</span> {appData.business.time_in_business_months}</div>
          <div><span className="text-slate-500">FICO:</span> {appData.guarantor.fico}</div>
          <div><span className="text-slate-500">PayNet:</span> {appData.business_credit.paynet_score ?? "—"}</div>
          <div><span className="text-slate-500">Amount:</span> ${appData.loan_request.amount.toLocaleString()}</div>
          <div><span className="text-slate-500">Term:</span> {appData.loan_request.term_months} months</div>
          <div><span className="text-slate-500">Equipment:</span> {appData.equipment.type} ({appData.equipment.year ?? "—"})</div>
          <div><span className="text-slate-500">Purchase type:</span> {appData.equipment.purchase_type ?? "—"}</div>
        </div>
      </div>

      <button
        onClick={startUnderwrite}
        disabled={underwriting}
        className="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm disabled:opacity-50"
      >
        {underwriting ? "Running..." : "Run Underwriting"}
      </button>

      {runId && (
        <div className="text-xs text-slate-500">Run ID: {runId}</div>
      )}

      {results && (
        <div className="space-y-6">
          <section className="space-y-3">
            <h2 className="font-semibold">Matched Lenders</h2>
            {eligible.length === 0 ? <div className="text-sm text-slate-600">None</div> : (
              <div className="grid gap-3">
                {eligible.map(r => (
                  <ResultCard key={r.lender_id} r={r} />
                ))}
              </div>
            )}
          </section>

          <section className="space-y-3">
            <h2 className="font-semibold">Unmatched Lenders</h2>
            {ineligible.length === 0 ? <div className="text-sm text-slate-600">None</div> : (
              <div className="grid gap-3">
                {ineligible.map(r => (
                  <ResultCard key={r.lender_id} r={r} />
                ))}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}

function ResultCard({ r }: { r: MatchResult }) {
  return (
    <div className="rounded-xl border bg-white p-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="font-medium">{r.lender_name}</div>
          <div className="text-xs text-slate-500">
            {r.eligible ? `Eligible • Program: ${r.selected_program_id} • Score: ${r.fit_score}` : "Ineligible"}
          </div>
        </div>
        <span className={"text-xs px-2 py-1 rounded-full " + (r.eligible ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800")}>
          {r.eligible ? "MATCH" : "NO MATCH"}
        </span>
      </div>

      {!r.eligible && r.rejection_reasons?.length > 0 && (
        <div className="mt-2 text-sm text-rose-700">
          <div className="font-medium text-xs text-slate-500">Top reason</div>
          <div>{r.rejection_reasons[0]}</div>
        </div>
      )}

      <details className="mt-3">
        <summary className="cursor-pointer text-sm text-slate-700 hover:underline">View rule breakdown</summary>
        <div className="mt-2 space-y-2">
          {r.rule_evaluations.map((e, idx) => (
            <div key={idx} className="flex items-start justify-between gap-3 border rounded-lg p-2">
              <div className="text-sm">
                <div className="font-medium text-xs text-slate-500">{e.rule_id}</div>
                <div className="text-slate-800">{e.message}</div>
                <div className="text-xs text-slate-500 mt-1">
                  fact={JSON.stringify(e.fact_value)} expected={JSON.stringify(e.expected)}
                </div>
              </div>
              <RuleBadge passed={e.passed} />
            </div>
          ))}
        </div>
      </details>
    </div>
  );
}
