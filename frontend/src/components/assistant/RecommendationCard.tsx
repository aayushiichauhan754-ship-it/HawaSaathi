import { CheckCircle2 } from "lucide-react";
import type { RecommendationCard as RecommendationCardType } from "../../types";

export function RecommendationCard({ card }: { card: RecommendationCardType }) {
  return (
    <div className="rounded-xl border border-teal-100 bg-teal-50/50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-sm font-bold text-slate-900">{card.title}</h4>
        <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-semibold text-teal-800 ring-1 ring-teal-200">
          Confidence: {card.confidence}
        </span>
      </div>
      <ul className="mt-2.5 space-y-1.5">
        {card.action_steps.map((step, i) => (
          <li key={i} className="flex items-start gap-2 text-xs text-slate-700">
            <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" aria-hidden="true" />
            <span>{step}</span>
          </li>
        ))}
      </ul>
      <p className="mt-2.5 border-t border-teal-100 pt-2 text-[11px] text-slate-600">
        <span className="font-semibold">Reasoning:</span> {card.rationale}
      </p>
    </div>
  );
}

