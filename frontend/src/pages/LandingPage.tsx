import type { ReactElement } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Calculator,
  CalendarClock,
  CloudFog,
  Flame,
  HeartPulse,
  Home,
  LayoutDashboard,
  MapPin,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Users,
  Wind,
  type LucideIcon,
} from "lucide-react";
import { translations, type Language } from "../i18n/translations";
import type { AirQualitySnapshot, LocationResult, PageId } from "../types";
import { DataSourcePill } from "../components/common/DataSourcePill";
import { StatusBadge } from "../components/common/StatusBadge";

/**
 * Props accepted by the `LandingPage` component.
 */
export interface LandingPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  onNavigate: (page: PageId) => void;
  onOpenLocationModal: () => void;
  language?: Language;
}

/**
 * Descriptor for a HawaSaathi product module entry card.
 */
interface FeatureModule {
  page: PageId;
  title: string;
  desc: string;
  icon: LucideIcon;
}

/**
 * Descriptor for a seasonal Indian urban air-pollution driver card.
 */
interface SeasonalCrisisDriver {
  icon: LucideIcon;
  badge: string;
  title: string;
  accent: string;
  iconColor: string;
  summary: string;
  impact: string;
}

/**
 * Descriptor for a key Indian air-quality benchmark statistic card.
 */
interface IndiaAqiStat {
  label: string;
  value: string;
  detail: string;
}

/**
 * Descriptor for a vulnerable population health-impact card.
 */
interface HealthAwarenessCard {
  group: string;
  risk: string;
  action: string;
}

/** Core workflow modules surfaced on the overview landing page. */
const FEATURES: FeatureModule[] = [
  {
    page: "dashboard",
    title: "Smart Air Quality Dashboard",
    desc: "Live pollutant readings, Indian NAQI category, weather dispersion context, and 24-hour forecasts.",
    icon: LayoutDashboard,
  },
  {
    page: "routine",
    title: "AI Daily Routine Planner",
    desc: "Morning, afternoon, and evening schedules adapted to your commute, household routine, and city smog.",
    icon: CalendarClock,
  },
  {
    page: "indoor",
    title: "Indoor Air Quality Assistant",
    desc: "Source control, cooking exhaust, ventilation timing, and dust-hygiene checklists without fake sensor claims.",
    icon: Home,
  },
  {
    page: "calculator",
    title: "Emission Impact Calculator",
    desc: "Transparent CO2e savings across metro/carpool shifts, household electricity, and waste diversion.",
    icon: Calculator,
  },
  {
    page: "assistant",
    title: "HawaSaathi AI Companion",
    desc: "Context-aware Gemini assistant grounded in your selected city's live air quality and forecasts.",
    icon: MessageSquareText,
  },
  {
    page: "community",
    title: "Community Action Center",
    desc: "Track weekly family clean-air pledges, carpool awareness, and zero-waste-burning goals.",
    icon: Users,
  },
];

/** Seasonal drivers behind India's autumn and winter pollution episodes. */
const SEASONAL_CRISIS_DRIVERS: SeasonalCrisisDriver[] = [
  {
    icon: Flame,
    badge: "Oct – Nov • Post-Monsoon",
    title: "Crop Residue (Parali) Burning Season",
    accent: "border-orange-200 bg-orange-50/60",
    iconColor: "bg-orange-100 text-orange-800",
    summary:
      "During October–November paddy harvest across Punjab, Haryana, and western Uttar Pradesh, thousands of farm fires release dense smoke plumes carried by north-westerly winds into Delhi-NCR and the Indo-Gangetic Plain.",
    impact:
      "Can contribute significantly to episodic PM2.5 spikes alongside local traffic and construction dust, pushing city AQI into the Very Poor (301–400) and Severe (401+) brackets.",
  },
  {
    icon: Sparkles,
    badge: "Oct – Nov • Festival Weeks",
    title: "Diwali & Festival Pollution Spikes",
    accent: "border-amber-200 bg-amber-50/60",
    iconColor: "bg-amber-100 text-amber-800",
    summary:
      "Firecracker bursts during Diwali and winter celebrations release sudden overnight spikes of PM2.5, sulfur dioxide, heavy-metal particulates, and dense smoke into already cooling night air.",
    impact:
      "Because autumn nights have calm wind speeds (<5 km/h), cracker smoke can linger close to ground level until midday, creating acute breathing discomfort for children, seniors, and asthma patients.",
  },
  {
    icon: CloudFog,
    badge: "Nov – Jan • Peak Winter",
    title: "Winter Smog & Thermal Inversion Crisis",
    accent: "border-rose-200 bg-rose-50/60",
    iconColor: "bg-rose-100 text-rose-800",
    summary:
      "In winter, cold air near the ground gets trapped beneath a warmer upper air layer (temperature inversion). Without strong winds or rain, emissions from vehicles, road dust, DG sets, and open waste/biomass burning accumulate in a shallow bowl.",
    impact:
      "Early mornings (06:00–09:30) and late evenings (19:00–23:30) typically show the worst ground-level smog, while midday warmth (12:00–16:00) often improves vertical dispersion.",
  },
];

/** Reference Indian NAAQS and NAQI scale highlights. */
const INDIA_AQI_STATS: IndiaAqiStat[] = [
  {
    label: "India 24h PM2.5 Standard (CPCB NAAQS)",
    value: "60 µg/m³",
    detail:
      "Compared to WHO 24-hour guideline of 15 µg/m³ — winter peaks in North India frequently exceed 180–300+ µg/m³.",
  },
  {
    label: "CPCB NAQI Classification Bands",
    value: "6 Tiers (0–500)",
    detail:
      "Good (0–50), Satisfactory (51–100), Moderate (101–200), Poor (201–300), Very Poor (301–400), and Severe (401–500).",
  },
  {
    label: "Peak Smog Risk Months",
    value: "Oct – Jan",
    detail:
      "Over 100 days of elevated PM2.5 across the Indo-Gangetic Plain where GRAP stages and school outdoor advisories become critical.",
  },
  {
    label: "Indoor Cooking & Smoke Amplification",
    value: "2x – 5x",
    detail:
      "Unvented frying/tadka, agarbatti, dhoop, and mosquito coils inside closed winter rooms can rapidly spike indoor PM2.5.",
  },
];

/** Health impact and prevention tips across vulnerable household groups. */
const HEALTH_AWARENESS_CARDS: HealthAwarenessCard[] = [
  {
    group: "Children & School-Age Students",
    risk: "Higher breathing rate per kg body weight and developing lungs increase susceptibility during morning school commutes and outdoor PT.",
    action:
      "Check morning AQI before outdoor assembly; shift sports indoors when AQI exceeds 200 and consider well-fitted N95/KN95 masks above 300.",
  },
  {
    group: "Senior Citizens (60+ Years)",
    risk: "Ultrafine PM2.5 particles enter the bloodstream, elevating cardiovascular strain, blood pressure fluctuations, and breathlessness.",
    action:
      "Avoid dawn walks during winter inversions; move light stretching indoors or shift short strolls to cleaner afternoon hours (13:00–16:00).",
  },
  {
    group: "Asthma, COPD & Heart Conditions",
    risk: "Pollution spikes and cold dry air trigger airway inflammation, wheezing, and acute flare-ups even from short roadside exposure.",
    action:
      "Keep prescribed reliever inhalers accessible, avoid high-traffic corridors, run kitchen exhausts, and seek medical care promptly if symptoms worsen.",
  },
];

/**
 * Renders the HawaSaathi landing page featuring the hero value proposition, live city
 * air-quality snapshot, Indian seasonal smog crisis overview, NAQI benchmarks, health
 * awareness guidance, and workflow entry cards.
 *
 * @param props - Active location, air-quality snapshot, navigation handlers, and display language.
 * @returns The rendered landing page element.
 */
export function LandingPage({
  location,
  snapshot,
  onNavigate,
  onOpenLocationModal,
  language = "en",
}: LandingPageProps): ReactElement {
  const t = translations[language];

  return (
    <div className="space-y-8">
      {/* Hero */}
      <section
        role="region"
        aria-labelledby="landing-hero-heading"
        className="card-surface overflow-hidden p-6 sm:p-10"
      >
        <div className="grid gap-8 lg:grid-cols-12 lg:items-center">
          <div className="lg:col-span-7">
            <div className="inline-flex items-center gap-2 rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-bold text-teal-900">
              <Wind className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{t.landing.badge}</span>
            </div>
            <h1
              id="landing-hero-heading"
              className="mt-4 text-3xl font-extrabold tracking-tight text-slate-900 sm:text-4xl"
            >
              {t.landing.heroTitlePrefix}{" "}
              <span className="text-teal-700">{t.landing.heroTitleHighlight}</span>
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-slate-700">
              {t.landing.heroSubtitle}
            </p>

            <div className="mt-6 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="btn-primary"
              >
                <span>{t.common.openDashboard}</span>
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                onClick={() => onNavigate("routine")}
                className="btn-secondary"
              >
                <CalendarClock className="h-4 w-4 text-teal-700" aria-hidden="true" />
                <span>{t.common.planRoutine}</span>
              </button>
              <button
                type="button"
                onClick={onOpenLocationModal}
                className="btn-secondary"
              >
                <MapPin className="h-4 w-4 text-slate-600" aria-hidden="true" />
                <span>
                  {t.common.changeCity} ({location.name})
                </span>
              </button>
            </div>
          </div>

          {/* Live Snapshot Card */}
          <div className="lg:col-span-5">
            <div
              aria-live="polite"
              aria-label={`Live air quality snapshot for ${location.name}`}
              className="rounded-2xl border border-slate-200 bg-slate-50/80 p-5"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-600">
                  {t.landing.selectedCitySnapshot}
                </span>
                <span className="text-xs font-semibold text-slate-800">{location.name}</span>
              </div>

              {snapshot && snapshot.status === "ok" ? (
                <div className="mt-4 space-y-4">
                  <div className="flex items-end justify-between gap-4">
                    <div>
                      <p className="text-xs font-medium text-slate-600">
                        {t.landing.estimatedNaqi}
                      </p>
                      <p className="text-5xl font-extrabold tracking-tight text-slate-900">
                        {snapshot.indian_aqi !== null ? (
                          snapshot.indian_aqi
                        ) : (
                          <>
                            <span aria-hidden="true">—</span>
                            <span className="sr-only">Unavailable</span>
                          </>
                        )}
                      </p>
                    </div>
                    <StatusBadge
                      category={snapshot.category.category}
                      tone={snapshot.category.badge_tone}
                    />
                  </div>
                  <p className="text-sm text-slate-700">{snapshot.category.short_guidance}</p>
                  <div className="grid grid-cols-3 gap-2 border-t border-slate-200 pt-3 text-center">
                    <div>
                      <p className="text-[11px] font-medium text-slate-600">PM2.5</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.pollutants.pm2_5 !== null ? (
                          snapshot.pollutants.pm2_5
                        ) : (
                          <>
                            <span aria-hidden="true">—</span>
                            <span className="sr-only">Unavailable</span>
                          </>
                        )}{" "}
                        <span className="text-[10px] font-normal">µg/m³</span>
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-600">Temp</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.weather.temperature_c !== null ? (
                          `${snapshot.weather.temperature_c}°C`
                        ) : (
                          <>
                            <span aria-hidden="true">—°C</span>
                            <span className="sr-only">Temperature unavailable</span>
                          </>
                        )}
                      </p>
                    </div>
                    <div>
                      <p className="text-[11px] font-medium text-slate-600">Wind</p>
                      <p className="text-sm font-bold text-slate-900">
                        {snapshot.weather.wind_speed_kmh !== null ? (
                          snapshot.weather.wind_speed_kmh
                        ) : (
                          <>
                            <span aria-hidden="true">—</span>
                            <span className="sr-only">Unavailable</span>
                          </>
                        )}{" "}
                        <span className="text-[10px] font-normal">km/h</span>
                      </p>
                    </div>
                  </div>
                  <DataSourcePill provenance={snapshot.provenance} />
                </div>
              ) : (
                <div className="mt-4 space-y-2 text-sm text-slate-700" role="status">
                  <p>Air-quality snapshot is loading or currently offline.</p>
                  <button
                    type="button"
                    onClick={() => onNavigate("dashboard")}
                    className="text-xs font-semibold text-teal-800 underline"
                  >
                    Inspect status in Dashboard
                  </button>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* India Seasonal Pollution Crisis Context */}
      <section
        role="region"
        aria-labelledby="india-crisis-heading"
        className="space-y-4"
      >
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="india-crisis-heading" className="text-xl font-extrabold text-slate-900">
              {t.landing.indianCrisisHeading}
            </h2>
            <p className="text-sm text-slate-600">{t.landing.indianCrisisSubheading}</p>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-rose-50 px-3 py-1 text-xs font-semibold text-rose-900">
            <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
            <span>North India &amp; Metro Corridors</span>
          </span>
        </div>

        <div className="grid gap-4 lg:grid-cols-3">
          {SEASONAL_CRISIS_DRIVERS.map((item) => {
            const Icon = item.icon;
            return (
              <article
                key={item.title}
                className={`card-surface flex flex-col justify-between border p-5 ${item.accent}`}
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <div className={`rounded-xl p-2.5 ${item.iconColor}`}>
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <span className="rounded-full bg-white/90 px-2.5 py-0.5 text-[11px] font-bold text-slate-800 ring-1 ring-slate-200">
                      {item.badge}
                    </span>
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-900">{item.title}</h3>
                  <p className="mt-2 text-xs leading-relaxed text-slate-700">{item.summary}</p>
                </div>
                <p className="mt-3 border-t border-slate-200/70 pt-3 text-xs font-medium text-slate-800">
                  <strong>Household Impact:</strong> {item.impact}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      {/* India-Specific AQI Statistics */}
      <section
        role="region"
        aria-labelledby="india-stats-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-5 w-5 text-teal-700" aria-hidden="true" />
            <h2 id="india-stats-heading" className="text-lg font-extrabold text-slate-900">
              {t.landing.indiaStatsHeading}
            </h2>
          </div>
          <span className="text-xs font-medium text-slate-600">
            Reference: CPCB NAQI &amp; NAAQS Benchmarks
          </span>
        </div>

        <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {INDIA_AQI_STATS.map((stat) => (
            <div
              key={stat.label}
              className="rounded-xl border border-slate-200 bg-slate-50/80 p-4"
            >
              <p className="text-xs font-semibold text-slate-600">{stat.label}</p>
              <p className="mt-1.5 text-2xl font-extrabold text-teal-800">{stat.value}</p>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{stat.detail}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Health Impact Awareness Section */}
      <section
        role="region"
        aria-labelledby="health-impact-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <HeartPulse className="h-5 w-5 text-rose-700" aria-hidden="true" />
            <h2 id="health-impact-heading" className="text-lg font-extrabold text-slate-900">
              {t.landing.healthImpactHeading}
            </h2>
          </div>
          <button
            type="button"
            onClick={() => onNavigate("settings")}
            className="text-xs font-bold text-teal-800 hover:underline"
          >
            Configure family sensitivity profile <span aria-hidden="true">→</span>
          </button>
        </div>
        <p className="mt-1 text-sm text-slate-600">
          Fine particulates (PM2.5) are roughly 30x thinner than a human hair—allowing them to
          bypass nasal filters and affect lungs, heart health, and daily energy.
        </p>

        <div className="mt-4 grid gap-4 md:grid-cols-3">
          {HEALTH_AWARENESS_CARDS.map((card) => (
            <div
              key={card.group}
              className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm"
            >
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-rose-700" aria-hidden="true" />
                <h3 className="text-sm font-bold text-slate-900">{card.group}</h3>
              </div>
              <p className="mt-2 text-xs leading-relaxed text-slate-600">
                <strong className="text-slate-800">Why it matters:</strong> {card.risk}
              </p>
              <p className="mt-2 rounded-lg bg-teal-50/70 p-2.5 text-xs leading-relaxed text-teal-950">
                <strong>Practical step:</strong> {card.action}
              </p>
            </div>
          ))}
        </div>
      </section>

      {/* Complete Journey Modules */}
      <section role="region" aria-labelledby="modules-heading">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h2 id="modules-heading" className="text-xl font-extrabold text-slate-900">
              {t.landing.modulesHeading}
            </h2>
            <p className="text-sm text-slate-600">{t.landing.modulesSubheading}</p>
          </div>
          <div className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-600">
            <ShieldCheck className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>Transparent model vs. official data labels</span>
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <button
                key={feat.page}
                type="button"
                onClick={() => onNavigate(feat.page)}
                className="card-surface group flex flex-col justify-between p-5 text-left transition hover:border-teal-300 hover:shadow-card"
              >
                <div>
                  <div className="inline-flex rounded-xl bg-teal-50 p-2.5 text-teal-800 transition group-hover:bg-teal-700 group-hover:text-white">
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <h3 className="mt-4 text-base font-bold text-slate-900">{feat.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{feat.desc}</p>
                </div>
                <span className="mt-4 inline-flex items-center gap-1 text-xs font-bold text-teal-800">
                  {t.common.openModule} <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </span>
              </button>
            );
          })}
        </div>
      </section>
    </div>
  );
}
