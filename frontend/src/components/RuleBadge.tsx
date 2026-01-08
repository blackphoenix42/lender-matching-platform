import React from "react";

export default function RuleBadge({ passed }: { passed: boolean }) {
  return (
    <span
      className={
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium " +
        (passed ? "bg-emerald-100 text-emerald-800" : "bg-rose-100 text-rose-800")
      }
    >
      {passed ? "PASS" : "FAIL"}
    </span>
  );
}
