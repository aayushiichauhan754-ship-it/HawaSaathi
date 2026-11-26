import { useEffect, useState } from "react";
import { Award, CheckCircle2, Circle, FlaskConical, Info, Users } from "lucide-react";
import { api } from "../services/api";
import type { CommunityOverviewResponse, LocationResult } from "../types";
import { useLocalStorage } from "../hooks/useLocalStorage";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";

export function CommunityPage({ location }: { location: LocationResult }) {
  const [data, setData] = useState<CommunityOverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [completedIds, setCompletedIds] = useLocalStorage<string[]>(
    "hawasaathi_community_actions",
    []
  );

  useEffect(() => {
    api
      .getCommunityOverview()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load community hub"))
      .finally(() => setLoading(false));
  }, []);

  const toggleChallenge = async (id: string) => {
    const nextDone = !completedIds.includes(id);
    setCompletedIds((prev) => (nextDone ? [...prev, id] : prev.filter((x) => x !== id)));
    try {
      await api.logCommunityAction(id, nextDone, location.name);
    } catch {
      // Local state still preserved gracefully
    }
  };

  if (loading) return <LoadingCard lines={5} />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  const doneCount = data.challenges.filter((c) => completedIds.includes(c.id)).length;
  const pct = data.challenges.length > 0 ? Math.round((doneCount / data.challenges.length) * 100) : 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">Community Action Center</h1>
          <p className="text-sm text-slate-600">
            Weekly sustainability pledges, carpool &amp; transit habits, and waste-burning
            prevention for {location.name}.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 px-4 py-2 text-sm font-bold text-teal-900">
          <Award className="h-4 w-4 text-teal-700" aria-hidden="true" />
          <span>
            Personal Weekly Progress: {doneCount} / {data.challenges.length} ({pct}%)
          </span>
        </div>
      </div>

      {/* Personal Challenges Tracker */}
      <section className="card-surface p-6">
        <div className="mb-4 flex items-center justify-between gap-2">
          <h2 className="text-base font-bold text-slate-900">
            Weekly Clean-Air &amp; Sustainability Challenges
          </h2>
          <div className="h-2.5 w-36 overflow-hidden rounded-full bg-slate-100" aria-hidden="true">
            <div className="h-full bg-teal-600 transition-all" style={{ width: `${pct}%` }} />
          </div>
        </div>

        <div className="space-y-3">
          {data.challenges.map((challenge) => {
            const done = completedIds.includes(challenge.id);
            return (
              <div
                key={challenge.id}
                className={`rounded-xl border p-4 transition ${
                  done ? "border-teal-200 bg-teal-50/40" : "border-slate-200 bg-white"
                }`}
              >
                <button
                  type="button"
                  onClick={() => void toggleChallenge(challenge.id)}
                  className="flex w-full items-start gap-3 text-left"
                  aria-pressed={done}
                >
                  {done ? (
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-teal-600" aria-hidden="true" />
                  ) : (
                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-400" aria-hidden="true" />
                  )}
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-bold text-slate-900">{challenge.title}</span>
                      <div className="flex items-center gap-2">
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                          {challenge.weekly_target}
                        </span>
                        <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-semibold text-teal-800">
                          {challenge.difficulty}
                        </span>
                      </div>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{challenge.description}</p>
                    <p className="mt-1.5 text-[11px] font-semibold text-emerald-700">
                      Impact Hint: {challenge.estimated_co2e_saving_hint}
                    </p>
                  </div>
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* Transparent Sample Benchmarks */}
      <section className="card-surface p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-teal-600" aria-hidden="true" />
            <h2 className="text-base font-bold text-slate-900">
              Illustrative Neighborhood Benchmarks
            </h2>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-200 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-900">
            <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Sample Scenarios Only</span>
          </span>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {data.sample_benchmarks.map((item, idx) => (
            <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-xs font-bold text-slate-800">{item.label}</p>
              <p className="mt-1 text-xl font-extrabold text-teal-700">{item.value}</p>
              <p className="mt-1 text-[11px] text-slate-500">{item.note}</p>
            </div>
          ))}
        </div>

        <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-500" aria-hidden="true" />
          <span>{data.data_transparency_note}</span>
        </div>
      </section>
    </div>
  );
}

