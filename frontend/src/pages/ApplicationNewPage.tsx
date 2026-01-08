import React, { useState } from "react";
import { api } from "../api";
import { useNavigate } from "react-router-dom";
import Field from "../components/Field";

export default function ApplicationNewPage() {
  const nav = useNavigate();
  const [saving, setSaving] = useState(false);

  const [form, setForm] = useState<any>({
    status: "submitted",
    business: {
      name: "",
      industry: "construction",
      state: "TX",
      time_in_business_months: 36,
      annual_revenue: 500000,
      industry_experience_years: 5,
      fleet_size: 0
    },
    guarantor: {
      fico: 700,
      is_us_citizen: true,
      has_bankruptcy: false,
      bankruptcy_discharge_years_ago: null,
      has_tax_lien: false,
      recent_collections_or_chargeoffs_years: 10
    },
    business_credit: {
      paynet_score: 660,
      num_tradelines: 3,
      comparable_installment_percent: 70
    },
    equipment: {
      type: "construction",
      year: 2021,
      mileage: null,
      hours: 1200,
      purchase_type: "dealer",
      is_titled_asset: false
    },
    loan_request: {
      amount: 60000,
      term_months: 48,
      down_payment_percent: 10,
      soft_cost_percent: 0
    }
  });

  const set = (path: string, value: any) => {
    const parts = path.split(".");
    setForm((prev: any) => {
      const next = structuredClone(prev);
      let cur = next;
      for (let i = 0; i < parts.length - 1; i++) cur = cur[parts[i]];
      cur[parts[parts.length - 1]] = value;
      return next;
    });
  };

  const submit = async () => {
    setSaving(true);
    try {
      const res = await api.post("/applications", form);
      nav(`/applications/${res.data.id}`);
    } finally {
      setSaving(false);
    }
  };

  const input = "w-full rounded-lg border px-3 py-2 text-sm bg-white";

  return (
    <div className="space-y-6">
      <h1 className="text-xl font-semibold">New Application</h1>

      <div className="grid md:grid-cols-2 gap-4">
        <div className="rounded-xl border bg-white p-4 space-y-3">
          <div className="font-medium">Business</div>
          <Field label="Name">
            <input className={input} value={form.business.name} onChange={e => set("business.name", e.target.value)} />
          </Field>
          <Field label="Industry (string enum)">
            <input className={input} value={form.business.industry} onChange={e => set("business.industry", e.target.value)} />
          </Field>
          <Field label="State">
            <input className={input} value={form.business.state} onChange={e => set("business.state", e.target.value.toUpperCase())} />
          </Field>
          <Field label="Time in Business (months)">
            <input type="number" className={input} value={form.business.time_in_business_months}
              onChange={e => set("business.time_in_business_months", Number(e.target.value))} />
          </Field>
          <Field label="Annual Revenue">
            <input type="number" className={input} value={form.business.annual_revenue}
              onChange={e => set("business.annual_revenue", Number(e.target.value))} />
          </Field>
          <Field label="Industry Experience (years)">
            <input type="number" className={input} value={form.business.industry_experience_years ?? ""}
              onChange={e => set("business.industry_experience_years", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Fleet Size (trucking)">
            <input type="number" className={input} value={form.business.fleet_size ?? ""}
              onChange={e => set("business.fleet_size", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
        </div>

        <div className="rounded-xl border bg-white p-4 space-y-3">
          <div className="font-medium">Guarantor</div>
          <Field label="FICO">
            <input type="number" className={input} value={form.guarantor.fico} onChange={e => set("guarantor.fico", Number(e.target.value))} />
          </Field>
          <Field label="US Citizen">
            <select className={input} value={String(form.guarantor.is_us_citizen)} onChange={e => set("guarantor.is_us_citizen", e.target.value === "true")}>
              <option value="true">true</option>
              <option value="false">false</option>
            </select>
          </Field>
          <Field label="Has Bankruptcy">
            <select className={input} value={String(form.guarantor.has_bankruptcy)} onChange={e => set("guarantor.has_bankruptcy", e.target.value === "true")}>
              <option value="false">false</option>
              <option value="true">true</option>
            </select>
          </Field>
          <Field label="Bankruptcy Discharge (years ago)">
            <input type="number" className={input} value={form.guarantor.bankruptcy_discharge_years_ago ?? ""}
              onChange={e => set("guarantor.bankruptcy_discharge_years_ago", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Has Tax Lien">
            <select className={input} value={String(form.guarantor.has_tax_lien)} onChange={e => set("guarantor.has_tax_lien", e.target.value === "true")}>
              <option value="false">false</option>
              <option value="true">true</option>
            </select>
          </Field>
          <Field label="Recent Collections/Chargeoffs (years ago)">
            <input type="number" className={input} value={form.guarantor.recent_collections_or_chargeoffs_years ?? ""}
              onChange={e => set("guarantor.recent_collections_or_chargeoffs_years", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
        </div>

        <div className="rounded-xl border bg-white p-4 space-y-3">
          <div className="font-medium">Business Credit</div>
          <Field label="PayNet Score">
            <input type="number" className={input} value={form.business_credit.paynet_score ?? ""}
              onChange={e => set("business_credit.paynet_score", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Tradelines">
            <input type="number" className={input} value={form.business_credit.num_tradelines ?? ""}
              onChange={e => set("business_credit.num_tradelines", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Comparable Installment %">
            <input type="number" className={input} value={form.business_credit.comparable_installment_percent ?? ""}
              onChange={e => set("business_credit.comparable_installment_percent", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
        </div>

        <div className="rounded-xl border bg-white p-4 space-y-3">
          <div className="font-medium">Equipment & Loan</div>
          <Field label="Equipment Type">
            <input className={input} value={form.equipment.type} onChange={e => set("equipment.type", e.target.value)} />
          </Field>
          <Field label="Equipment Year">
            <input type="number" className={input} value={form.equipment.year ?? ""}
              onChange={e => set("equipment.year", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Mileage">
            <input type="number" className={input} value={form.equipment.mileage ?? ""}
              onChange={e => set("equipment.mileage", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
          <Field label="Purchase Type (dealer/private_party/sale_leaseback)">
            <input className={input} value={form.equipment.purchase_type ?? ""} onChange={e => set("equipment.purchase_type", e.target.value)} />
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Amount">
              <input type="number" className={input} value={form.loan_request.amount} onChange={e => set("loan_request.amount", Number(e.target.value))} />
            </Field>
            <Field label="Term (months)">
              <input type="number" className={input} value={form.loan_request.term_months} onChange={e => set("loan_request.term_months", Number(e.target.value))} />
            </Field>
          </div>

          <Field label="Down Payment %">
            <input type="number" className={input} value={form.loan_request.down_payment_percent ?? ""}
              onChange={e => set("loan_request.down_payment_percent", e.target.value === "" ? null : Number(e.target.value))} />
          </Field>
        </div>
      </div>

      <button
        onClick={submit}
        disabled={saving}
        className="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm disabled:opacity-50"
      >
        {saving ? "Saving..." : "Create"}
      </button>
    </div>
  );
}
