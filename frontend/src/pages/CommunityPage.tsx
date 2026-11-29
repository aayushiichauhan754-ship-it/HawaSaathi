import { useEffect, useState, type ReactElement } from "react";
import {
  Award,
  CheckCircle2,
  Circle,
  Flame,
  FlaskConical,
  Info,
  Leaf,
  Sparkles,
  TrainFront,
  Users,
} from "lucide-react";
import { api } from "../services/api";
import { translations, type Language } from "../i18n/translations";
import type { CommunityChallenge, CommunityOverviewResponse, LocationResult } from "../types";
import { useLocalStorage } from "../hooks/useLocalStorage";
import { ErrorState } from "../components/common/ErrorState";
import { LoadingCard } from "../components/common/LoadingCard";

/** Number of skeleton lines shown while loading community challenges. */
const LOADING_SKELETON_LINES = 5;

/** Scale factor for converting fraction into percentage (0–100). */
const PERCENTAGE_SCALE = 100;

/** Minimum percentage bound for progress bar ARIA metadata. */
const MIN_PROGRESS_PERCENT = 0;

/**
 * Community challenge enriched with localized air-quality impact context.
 */
interface EnrichedChallenge extends CommunityChallenge {
  pm_impact_metric: string;
  co2_metric_badge: string;
  indian_context_tag: string;
}

/**
 * Seasonal festival pledge definition tracked in local household storage.
 */
interface FestivalPledge {
  id: string;
  festival: string;
  title: string;
  pledgeStatement: string;
  impactDetail: string;
  metricTag: string;
}

/** Built-in India-specific weekly clean-air challenges. */
const INDIA_SPECIFIC_CHALLENGES: EnrichedChallenge[] = [
  {
    id: "say-no-to-crackers",
    title: "Say No to Firecrackers — Zero-Smoke Celebrations",
    category: "festival_clean_air",
    description:
      "Celebrate Diwali, weddings, and local festivities with diyas, rangoli, and LED lights instead of smoke-emitting firecrackers.",
    weekly_target: "100% cracker-free household",
    estimated_co2e_saving_hint: "Avoids ~4–12 kg CO2e + acute toxic PM2.5/metal aerosol bursts per family",
    difficulty: "Easy",
    pm_impact_metric: "Prevents localized 300–900 µg/m³ overnight PM2.5 bursts",
    co2_metric_badge: "Zero Cracker Smoke",
    indian_context_tag: "Diwali & Wedding Season",
  },
  {
    id: "carpool-2-days",
    title: "Carpool or Metro 2+ Days This Week",
    category: "commute_carpool",
    description:
      "Replace solo petrol/diesel car or two-wheeler trips with metro rail, city bus, or a 2–3 person office/school carpool.",
    weekly_target: "2+ shared/metro commute days",
    estimated_co2e_saving_hint: "~6–9 kg CO2e saved per week on a 20 km round-trip",
    difficulty: "Moderate",
    pm_impact_metric: "Cuts tailpipe NO2 & brake/exhaust PM2.5 along rush-hour corridors",
    co2_metric_badge: "~6–9 kg CO2e / week",
    indian_context_tag: "Metro & Office Corridors",
  },
  {
    id: "public-transport-week",
    title: "Public Transport First for Market & City Errands",
    category: "public_transit",
    description:
      "Use Metro, DTC/BEST/BMTC city buses, or shared e-rickshaws for weekend shopping and local errands instead of taking out a private car.",
    weekly_target: "3 transit errands / week",
    estimated_co2e_saving_hint: "~4.5–7.5 kg CO2e saved weekly vs. solo car",
    difficulty: "Moderate",
    pm_impact_metric: "Reduces congestion idling and roadside NOx hotspots",
    co2_metric_badge: "~4.5–7.5 kg CO2e / week",
    indian_context_tag: "Urban Last-Mile Transit",
  },
  {
    id: "zero-leaf-waste-burning",
    title: "Zero Dry-Leaf & Garden Waste Burning (RWA Drive)",
    category: "waste_diversion",
    description:
      "Ensure dry leaves, puja flowers, and garden trimmings in your society/mohalla go into leaf-compost pits rather than open evening bonfires.",
    weekly_target: "5+ kg biomass composted",
    estimated_co2e_saving_hint: "~6.8 kg CO2e avoided per 5 kg diverted from open burning",
    difficulty: "High Impact",
    pm_impact_metric: "Eliminates dense local black carbon & smoke plumes at dusk",
    co2_metric_badge: "~6.8 kg CO2e / 5 kg waste",
    indian_context_tag: "RWAs & Neighborhood Parks",
  },
  {
    id: "red-light-engine-off",
    title: "Red Light On, Gaadi Off & Valid PUC Check",
    category: "traffic_hygiene",
    description:
      "Switch off your vehicle engine at traffic signals longer than 20 seconds and keep your Pollution Under Control (PUC) certificate current.",
    weekly_target: "Every commute trip",
    estimated_co2e_saving_hint: "~1.5–3 kg CO2e + 10–15% urban fuel savings weekly",
    difficulty: "Easy",
    pm_impact_metric: "Lowers intersection CO and NO2 accumulation",
    co2_metric_badge: "~2 kg CO2e / week",
    indian_context_tag: "Traffic Junctions",
  },
];

/** Seasonal festival clean-air pledges available for local household sign-off. */
const FESTIVAL_PLEDGES: FestivalPledge[] = [
  {
    id: "pledge-green-diwali",
    festival: "Diwali & Post-Harvest Season",
    title: "Green Diwali — Say No to Firecrackers",
    pledgeStatement:
      "I pledge to celebrate Diwali with earthen diyas, flowers, and warm lighting while keeping my lane smoke-free for children, elders, and pets.",
    impactDetail:
      "Skipping even 1 kg of mixed crackers avoids heavy-metal particulates (barium, strontium, sulfur) that linger in calm October–November nights.",
    metricTag: "High PM2.5 Prevention",
  },
  {
    id: "pledge-eco-puja-compost",
    festival: "Navratri, Ganesh Chaturthi & Puja Weeks",
    title: "Zero-Burning Puja Flower & Nirmalya Composting",
    pledgeStatement:
      "I pledge to segregate marigold/floral offerings and organic festive waste for community composting rather than open burning or dumping.",
    impactDetail:
      "Diverting 5 kg of organic festive waste from open smoldering prevents ~7 kg CO2e and dense evening smoke.",
    metricTag: "~7 kg CO2e Avoided / 5 kg",
  },
  {
    id: "pledge-lohri-makar-clean",
    festival: "Lohri, Holi & Winter Gatherings",
    title: "Clean Community Bonfire & No Plastic/Rubber Fuel",
    pledgeStatement:
      "I pledge never to burn plastic, treated wood, dry leaves, or waste tires in winter bonfires or Holika pyres.",
    impactDetail:
      "Prevents toxic dioxins, furans, and ultrafine soot from entering neighborhood bedrooms during cold winter inversions.",
    metricTag: "Zero Toxic Soot",
  },
  {
    id: "pledge-carpool-festive-visiting",
    festival: "Wedding & Festive Shopping Rush",
    title: "Carpool & Metro for Festive Markets",
    pledgeStatement:
      "I pledge to use Metro, carpool, or shared autos when visiting crowded festive markets to cut parking congestion and tailpipe smog.",
    impactDetail:
      "Every shared 20 km festive market trip cuts solo-car emissions by 50–67% and reduces traffic idling.",
    metricTag: "50–67% Trip Emission Cut",
  },
];

/** Lookup mapping backend challenge identifiers to Indian context metadata. */
const CHALLENGE_IMPACT_LOOKUP: Record<
  string,
  { pm_impact_metric: string; co2_metric_badge: string; indian_context_tag: string }
> = {
  "carpool-2-days": {
    pm_impact_metric: "Cuts tailpipe NO2 & brake/exhaust PM2.5 along rush-hour corridors",
    co2_metric_badge: "~6–9 kg CO2e / week",
    indian_context_tag: "Metro & Office Corridors",
  },
  "zero-waste-burning": {
    pm_impact_metric: "Eliminates dense local black carbon & smoke plumes at dusk",
    co2_metric_badge: "~7 kg CO2e / 5 kg waste",
    indian_context_tag: "RWAs & Parks",
  },
  "clean-indoor-week": {
    pm_impact_metric: "Lowers indoor cooking & incense PM2.5 spikes by 40–70%",
    co2_metric_badge: "Indoor Exposure Cut",
    indian_context_tag: "Indian Kitchens & Homes",
  },
};

/**
 * Props accepted by the `CommunityPage` component.
 */
export interface CommunityPageProps {
  location: LocationResult;
  language?: Language;
}

/**
 * Renders the Community Action Center with weekly clean-air challenges, festival
 * pledges, local progress tracking, and clearly labeled sample neighborhood benchmarks.
 *
 * @param props - Active location context and UI display language.
 * @returns The rendered community hub element, loading card, error card, or `null`.
 */
export function CommunityPage({
  location,
  language = "en",
}: CommunityPageProps): ReactElement | null {
  const t = translations[language];
  const [data, setData] = useState<CommunityOverviewResponse | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [completedIds, setCompletedIds] = useLocalStorage<string[]>(
    "hawasaathi_community_actions",
    []
  );
  const [pledgedIds, setPledgedIds] = useLocalStorage<string[]>(
    "hawasaathi_festival_pledges",
    []
  );

  useEffect(() => {
    api
      .getCommunityOverview()
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load community hub"))
      .finally(() => setLoading(false));
  }, []);

  /**
   * Toggles completion state for a weekly challenge and logs the action asynchronously.
   *
   * @param id - Challenge identifier to toggle.
   * @returns A promise resolving once local and optional remote state are updated.
   */
  const toggleChallenge = async (id: string): Promise<void> => {
    const nextDone = !completedIds.includes(id);
    setCompletedIds((prev) => (nextDone ? [...prev, id] : prev.filter((x) => x !== id)));
    try {
      await api.logCommunityAction(id, nextDone, location.name);
    } catch {
      // Local state still preserved gracefully
    }
  };

  /**
   * Toggles signature state for a seasonal festival clean-air pledge.
   *
   * @param id - Festival pledge identifier.
   * @returns Nothing.
   */
  const togglePledge = (id: string): void => {
    setPledgedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  if (loading) return <LoadingCard lines={LOADING_SKELETON_LINES} />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  const backendEnriched: EnrichedChallenge[] = data.challenges.map((c) => {
    const extra = CHALLENGE_IMPACT_LOOKUP[c.id];
    return {
      ...c,
      pm_impact_metric:
        extra?.pm_impact_metric ?? "Supports cleaner neighborhood air and lower daily fuel use",
      co2_metric_badge: extra?.co2_metric_badge ?? c.estimated_co2e_saving_hint,
      indian_context_tag: extra?.indian_context_tag ?? "Indian Urban Action",
    };
  });

  const existingIds = new Set(backendEnriched.map((c) => c.id));
  const mergedChallenges: EnrichedChallenge[] = [
    ...backendEnriched,
    ...INDIA_SPECIFIC_CHALLENGES.filter((c) => !existingIds.has(c.id)),
  ];

  const doneCount = mergedChallenges.filter((c) => completedIds.includes(c.id)).length;
  const pct =
    mergedChallenges.length > 0
      ? Math.round((doneCount / mergedChallenges.length) * PERCENTAGE_SCALE)
      : MIN_PROGRESS_PERCENT;
  const activePledgesCount = FESTIVAL_PLEDGES.filter((p) => pledgedIds.includes(p.id)).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">{t.community.title}</h1>
          <p className="text-sm text-slate-600">
            {t.community.subtitle} ({location.name})
          </p>
        </div>
        <div aria-live="polite" className="flex flex-wrap items-center gap-2">
          <div className="inline-flex items-center gap-2 rounded-xl border border-teal-200 bg-teal-50 px-4 py-2 text-sm font-bold text-teal-900">
            <Award className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>
              {t.community.progressLabel}: {doneCount} / {mergedChallenges.length} ({pct}%)
            </span>
          </div>
          <div className="inline-flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs font-bold text-amber-950">
            <Sparkles className="h-4 w-4 text-amber-800" aria-hidden="true" />
            <span>
              Festival Pledges: {activePledgesCount} / {FESTIVAL_PLEDGES.length}
            </span>
          </div>
        </div>
      </div>

      {/* Personal Challenges Tracker */}
      <section
        role="region"
        aria-labelledby="community-challenges-heading"
        className="card-surface p-6"
      >
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <TrainFront className="h-5 w-5 text-teal-700" aria-hidden="true" />
            <h2 id="community-challenges-heading" className="text-base font-bold text-slate-900">
              {t.community.weeklyChallengesHeading}
            </h2>
          </div>
          <div
            role="progressbar"
            aria-label="Weekly clean-air challenge completion"
            aria-valuenow={pct}
            aria-valuemin={MIN_PROGRESS_PERCENT}
            aria-valuemax={PERCENTAGE_SCALE}
            className="h-2.5 w-36 overflow-hidden rounded-full bg-slate-200"
          >
            <div className="h-full bg-teal-700 transition-all" style={{ width: `${pct}%` }} />
            <span className="sr-only">{pct}% completed</span>
          </div>
        </div>

        <div className="space-y-3">
          {mergedChallenges.map((challenge) => {
            const done = completedIds.includes(challenge.id);
            return (
              <div
                key={challenge.id}
                className={`rounded-xl border p-4 transition ${
                  done ? "border-teal-300 bg-teal-50/40" : "border-slate-200 bg-white"
                }`}
              >
                <button
                  type="button"
                  onClick={() => void toggleChallenge(challenge.id)}
                  className="flex w-full items-start gap-3 text-left"
                  aria-pressed={done}
                >
                  {done ? (
                    <CheckCircle2
                      className="mt-0.5 h-5 w-5 shrink-0 text-teal-700"
                      aria-hidden="true"
                    />
                  ) : (
                    <Circle className="mt-0.5 h-5 w-5 shrink-0 text-slate-500" aria-hidden="true" />
                  )}
                  <div className="flex-1">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="text-sm font-bold text-slate-900">
                        <span className="sr-only">{done ? "Completed: " : "Not completed: "}</span>
                        {challenge.title}
                      </span>
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                          {challenge.indian_context_tag}
                        </span>
                        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-semibold text-slate-700">
                          {challenge.weekly_target}
                        </span>
                        <span className="rounded-full bg-teal-50 px-2.5 py-0.5 text-[11px] font-semibold text-teal-900">
                          {challenge.difficulty}
                        </span>
                      </div>
                    </div>
                    <p className="mt-1 text-xs text-slate-600">{challenge.description}</p>

                    <div className="mt-2.5 grid gap-2 rounded-lg bg-slate-50/90 p-2.5 text-[11px] sm:grid-cols-2">
                      <div className="flex items-start gap-1.5 text-emerald-900">
                        <Leaf className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                        <span>
                          <strong>CO2e Impact:</strong> {challenge.estimated_co2e_saving_hint}
                        </span>
                      </div>
                      <div className="flex items-start gap-1.5 text-sky-900">
                        <Flame className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                        <span>
                          <strong>Air Quality Impact:</strong> {challenge.pm_impact_metric}
                        </span>
                      </div>
                    </div>
                  </div>
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* Festival-Specific Environmental Pledges */}
      <section
        role="region"
        aria-labelledby="festival-pledges-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="h-5 w-5 text-amber-700" aria-hidden="true" />
            <h2 id="festival-pledges-heading" className="text-base font-bold text-slate-900">
              {t.community.festivalPledgesHeading}
            </h2>
          </div>
          <span className="text-xs font-medium text-slate-600">
            Saved locally in your household action log
          </span>
        </div>

        <div className="mt-4 grid gap-4 md:grid-cols-2">
          {FESTIVAL_PLEDGES.map((pledge) => {
            const signed = pledgedIds.includes(pledge.id);
            return (
              <div
                key={pledge.id}
                className={`flex flex-col justify-between rounded-xl border p-4 transition ${
                  signed ? "border-amber-300 bg-amber-50/60" : "border-slate-200 bg-slate-50/50"
                }`}
              >
                <div>
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-[11px] font-bold uppercase tracking-wider text-amber-900">
                      {pledge.festival}
                    </span>
                    <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-bold text-teal-900 ring-1 ring-teal-200">
                      {pledge.metricTag}
                    </span>
                  </div>
                  <h3 className="mt-1.5 text-sm font-bold text-slate-900">{pledge.title}</h3>
                  <p className="mt-1.5 text-xs italic leading-relaxed text-slate-700">
                    &ldquo;{pledge.pledgeStatement}&rdquo;
                  </p>
                  <p className="mt-2 text-[11px] text-slate-600">
                    <strong>Measured Benefit:</strong> {pledge.impactDetail}
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => togglePledge(pledge.id)}
                  aria-pressed={signed}
                  className={`mt-4 inline-flex items-center justify-center gap-2 rounded-xl px-3.5 py-2 text-xs font-bold transition ${
                    signed
                      ? "bg-teal-700 text-white hover:bg-teal-800"
                      : "border border-slate-200 bg-white text-slate-800 hover:bg-slate-100"
                  }`}
                >
                  {signed ? (
                    <>
                      <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                      <span>Pledge Signed</span>
                    </>
                  ) : (
                    <>
                      <Circle className="h-4 w-4 text-slate-500" aria-hidden="true" />
                      <span>Take This Clean-Air Pledge</span>
                    </>
                  )}
                </button>
              </div>
            );
          })}
        </div>
      </section>

      {/* Transparent Sample Benchmarks */}
      <section
        role="region"
        aria-labelledby="community-benchmarks-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Users className="h-5 w-5 text-teal-700" aria-hidden="true" />
            <h2 id="community-benchmarks-heading" className="text-base font-bold text-slate-900">
              {t.community.benchmarksHeading}
            </h2>
          </div>
          <span className="inline-flex items-center gap-1 rounded-full border border-amber-300 bg-amber-50 px-3 py-1 text-xs font-semibold text-amber-950">
            <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{t.community.sampleOnly}</span>
          </span>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          {data.sample_benchmarks.map((item, idx) => (
            <div key={idx} className="rounded-xl border border-slate-200 bg-slate-50/70 p-4">
              <p className="text-xs font-bold text-slate-800">{item.label}</p>
              <p className="mt-1 text-xl font-extrabold text-teal-800">{item.value}</p>
              <p className="mt-1 text-[11px] text-slate-600">{item.note}</p>
            </div>
          ))}
        </div>

        <div className="mt-4 flex items-start gap-2 rounded-xl border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-700">
          <Info className="mt-0.5 h-4 w-4 shrink-0 text-slate-600" aria-hidden="true" />
          <span>{data.data_transparency_note}</span>
        </div>
      </section>
    </div>
  );
}
