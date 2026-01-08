import React from "react";
import { Link, Route, Routes } from "react-router-dom";
import ApplicationsPage from "./pages/ApplicationsPage";
import ApplicationNewPage from "./pages/ApplicationNewPage";
import ApplicationDetailPage from "./pages/ApplicationDetailPage";
import PoliciesPage from "./pages/PoliciesPage";
import PolicyEditorPage from "./pages/PolicyEditorPage";

export default function App() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b bg-white">
        <div className="mx-auto max-w-5xl px-4 py-4 flex items-center justify-between">
          <Link to="/" className="font-semibold text-lg">Lender Matching</Link>
          <nav className="flex gap-4 text-sm">
            <Link to="/" className="hover:underline">Applications</Link>
            <Link to="/applications/new" className="hover:underline">New</Link>
            <Link to="/policies" className="hover:underline">Policies</Link>
          </nav>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-4 py-6">
        <Routes>
          <Route path="/" element={<ApplicationsPage />} />
          <Route path="/applications/new" element={<ApplicationNewPage />} />
          <Route path="/applications/:id" element={<ApplicationDetailPage />} />
          <Route path="/policies" element={<PoliciesPage />} />
          <Route path="/policies/:lenderId/:policyVersionId" element={<PolicyEditorPage />} />
        </Routes>
      </main>
    </div>
  );
}
