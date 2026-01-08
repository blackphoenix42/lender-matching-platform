import React, { useEffect, useState } from "react";
import { api } from "../api";
import { Link } from "react-router-dom";

type AppOut = {
  id: number;
  status: string;
  business: { industry: string; state: string; time_in_business_months: number; name?: string | null };
  guarantor: { fico: number };
  loan_request: { amount: number; term_months: number };
};

export default function ApplicationsPage() {
  const [apps, setApps] = useState<AppOut[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get<AppOut[]>("/applications").then(r => {
      setApps(r.data);
      setLoading(false);
    });
  }, []);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Applications</h1>
        <Link
          to="/applications/new"
          className="rounded-lg bg-slate-900 text-white px-3 py-2 text-sm"
        >
          New Application
        </Link>
      </div>

      {loading ? <div>Loading…</div> : (
        <div className="grid gap-3">
          {apps.map(a => (
            <Link key={a.id} to={`/applications/${a.id}`} className="block rounded-xl border bg-white p-4 hover:shadow-sm">
              <div className="flex items-center justify-between">
                <div className="font-medium">Application #{a.id}</div>
                <div className="text-xs text-slate-500">{a.status}</div>
              </div>
              <div className="mt-2 text-sm text-slate-700 grid grid-cols-2 gap-2">
                <div>Industry: <span className="font-medium">{a.business.industry}</span></div>
                <div>State: <span className="font-medium">{a.business.state}</span></div>
                <div>FICO: <span className="font-medium">{a.guarantor.fico}</span></div>
                <div>Amount: <span className="font-medium">${a.loan_request.amount.toLocaleString()}</span></div>
              </div>
            </Link>
          ))}
          {apps.length === 0 && (
            <div className="text-sm text-slate-600">No applications yet.</div>
          )}
        </div>
      )}
    </div>
  );
}
