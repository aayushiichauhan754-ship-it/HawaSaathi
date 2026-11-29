import { useEffect, useState, type ReactElement } from "react";
import {
  Baby,
  Bell,
  CheckCircle2,
  HeartPulse,
  Languages,
  MapPin,
  Server,
  Sliders,
  UserRound,
  Users,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import { api } from "../services/api";
import { translations, type Language } from "../i18n/translations";
import type {
  FamilyGroupKey,
  HealthConditionId,
  HealthStatus,
  HouseholdProfileSettings,
  LocationResult,
  NotificationPreferences,
  RoutinePreferences,
} from "../types";

/** Minimum numeric count for household children or elderly inputs. */
const MIN_HOUSEHOLD_COUNT = 0;

/** Maximum numeric count for household children or elderly inputs. */
const MAX_HOUSEHOLD_COUNT = 10;

/** Minimum increment count applied when selecting child or elderly family group tiles. */
const DEFAULT_SELECTED_MEMBER_COUNT = 1;

/** Decimal precision displayed for stored city coordinates. */
const COORDINATE_DISPLAY_DECIMALS = 4;

/** Supported Indian NAQI threshold choices for in-app alerts. */
const AQI_THRESHOLD_MODERATE = 100;
const AQI_THRESHOLD_POOR = 200;
const AQI_THRESHOLD_VERY_POOR = 300;
const AQI_THRESHOLD_SEVERE = 400;

/**
 * Props accepted by the `SettingsPage` component.
 */
export interface SettingsPageProps {
  location: LocationResult;
  onOpenLocationModal: () => void;
  preferences: RoutinePreferences;
  onUpdatePreferences: (prefs: RoutinePreferences) => void;
  useDemoIfUnavailable: boolean;
  onToggleDemoFallback: (val: boolean) => void;
  language: Language;
  onChangeLanguage: (lang: Language) => void;
  householdProfile: HouseholdProfileSettings;
  onUpdateHouseholdProfile: (profile: HouseholdProfileSettings) => void;
}

/**
 * Descriptor for a selectable household demographic group option.
 */
interface FamilyGroupOption {
  id: FamilyGroupKey;
  label: string;
  desc: string;
  icon: LucideIcon;
}

/**
 * Descriptor for a selectable respiratory or cardiovascular sensitivity option.
 */
interface HealthConditionOption {
  id: HealthConditionId;
  label: string;
  note: string;
}

/** Selectable household demographic groups tailored for air-quality advisories. */
const FAMILY_GROUP_OPTIONS: FamilyGroupOption[] = [
  {
    id: "child",
    label: "Children / School-Age Kids",
    desc: "Enables school outdoor & play-window advisories",
    icon: Baby,
  },
  {
    id: "elderly",
    label: "Elderly / Senior Citizens (60+)",
    desc: "Prioritizes safer midday walk windows & indoor air hygiene",
    icon: UserRound,
  },
  {
    id: "pregnant",
    label: "Pregnant Household Member",
    desc: "Heightened PM2.5 and indoor smoke avoidance precautions",
    icon: HeartPulse,
  },
  {
    id: "outdoor_commuter",
    label: "Daily Two-Wheeler / Outdoor Commuter",
    desc: "Highlights peak roadside traffic & N95 mask thresholds",
    icon: Users,
  },
];

/** Selectable health sensitivity profiles stored locally in browser preferences. */
const HEALTH_CONDITION_OPTIONS: HealthConditionOption[] = [
  {
    id: "asthma",
    label: "Asthma / Reactive Airways",
    note: "Triggers stricter outdoor exertion caution above AQI 100",
  },
  {
    id: "heart_disease",
    label: "Heart Disease / Hypertension",
    note: "Emphasizes avoiding cold dawn smog and heavy exertion",
  },
  {
    id: "copd_bronchitis",
    label: "COPD / Chronic Bronchitis",
    note: "Prioritizes indoor filtration and smoke-free cooking",
  },
  {
    id: "allergic_rhinitis",
    label: "Seasonal Allergies / Sinusitis",
    note: "Flags high PM10 dust and biomass/incense smoke",
  },
  {
    id: "none",
    label: "No Known Conditions",
    note: "Standard preventive air-quality guidance",
  },
];

/**
 * Renders the Preferences & System Status page allowing users to switch language,
 * configure family profiles and health sensitivities, manage notification thresholds,
 * toggle demo fallback mode, and inspect backend service health.
 *
 * @param props - Active location, routine/household profiles, language state, and update callbacks.
 * @returns The rendered settings and status page element.
 */
export function SettingsPage({
  location,
  onOpenLocationModal,
  preferences,
  onUpdatePreferences,
  useDemoIfUnavailable,
  onToggleDemoFallback,
  language,
  onChangeLanguage,
  householdProfile,
  onUpdateHouseholdProfile,
}: SettingsPageProps): ReactElement {
  const t = translations[language];
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [healthError, setHealthError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getHealth()
      .then(setHealth)
      .catch((err) => setHealthError(err instanceof Error ? err.message : "Backend unreachable"));
  }, []);

  /**
   * Synchronizes the shared `sensitive_household_members` flag from the configured
   * household member groups and respiratory/cardiac sensitivity selections.
   *
   * @param nextProfile - Updated household profile settings.
   * @returns Nothing.
   */
  const syncSensitiveFlag = (nextProfile: HouseholdProfileSettings): void => {
    const hasSensitive =
      nextProfile.familyGroups.some((g) => g === "child" || g === "elderly" || g === "pregnant") ||
      nextProfile.healthConditions.some((c) => c !== "none");
    if (hasSensitive !== preferences.sensitive_household_members) {
      onUpdatePreferences({
        ...preferences,
        sensitive_household_members: hasSensitive,
      });
    }
  };

  /**
   * Toggles membership in a household demographic group and updates member counts.
   *
   * @param group - Demographic group key to add or remove.
   * @returns Nothing.
   */
  const toggleFamilyGroup = (group: FamilyGroupKey): void => {
    const exists = householdProfile.familyGroups.includes(group);
    const nextGroups = exists
      ? householdProfile.familyGroups.filter((g) => g !== group)
      : [...householdProfile.familyGroups, group];
    const nextProfile: HouseholdProfileSettings = {
      ...householdProfile,
      familyGroups: nextGroups,
      childrenCount:
        group === "child" && !exists
          ? Math.max(DEFAULT_SELECTED_MEMBER_COUNT, householdProfile.childrenCount)
          : group === "child" && exists
            ? MIN_HOUSEHOLD_COUNT
            : householdProfile.childrenCount,
      elderlyCount:
        group === "elderly" && !exists
          ? Math.max(DEFAULT_SELECTED_MEMBER_COUNT, householdProfile.elderlyCount)
          : group === "elderly" && exists
            ? MIN_HOUSEHOLD_COUNT
            : householdProfile.elderlyCount,
    };
    onUpdateHouseholdProfile(nextProfile);
    syncSensitiveFlag(nextProfile);
  };

  /**
   * Toggles a household health condition sensitivity while keeping `"none"` mutually
   * exclusive with active clinical sensitivities.
   *
   * @param condId - Health condition identifier to toggle.
   * @returns Nothing.
   */
  const toggleHealthCondition = (condId: HealthConditionId): void => {
    let nextConditions: HealthConditionId[];
    if (condId === "none") {
      nextConditions = ["none"];
    } else {
      const withoutNone = householdProfile.healthConditions.filter((c) => c !== "none");
      const exists = withoutNone.includes(condId);
      nextConditions = exists ? withoutNone.filter((c) => c !== condId) : [...withoutNone, condId];
      if (nextConditions.length === 0) {
        nextConditions = ["none"];
      }
    }
    const nextProfile: HouseholdProfileSettings = {
      ...householdProfile,
      healthConditions: nextConditions,
    };
    onUpdateHouseholdProfile(nextProfile);
    syncSensitiveFlag(nextProfile);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-extrabold text-slate-900">{t.settings.title}</h1>
        <p className="text-sm text-slate-600">{t.settings.subtitle}</p>
      </div>

      {/* Language Toggle */}
      <section
        role="region"
        aria-labelledby="settings-language-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Languages className="h-5 w-5 text-teal-700" aria-hidden="true" />
              <h2 id="settings-language-heading" className="text-base font-bold text-slate-900">
                {t.settings.languageSectionTitle}
              </h2>
            </div>
            <p className="mt-1 text-xs text-slate-600">{t.settings.languageSectionDesc}</p>
          </div>
          <div className="flex items-center gap-2" role="group" aria-label={t.settings.languageLabel}>
            <button
              type="button"
              onClick={() => onChangeLanguage("en")}
              aria-pressed={language === "en"}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                language === "en"
                  ? "bg-teal-700 text-white shadow-sm"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {t.common.english}
            </button>
            <button
              type="button"
              onClick={() => onChangeLanguage("hi")}
              aria-pressed={language === "hi"}
              className={`rounded-xl px-4 py-2 text-xs font-bold transition ${
                language === "hi"
                  ? "bg-teal-700 text-white shadow-sm"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {t.common.hindi}
            </button>
          </div>
        </div>
      </section>

      {/* Family Member Profiles */}
      <section
        role="region"
        aria-labelledby="settings-family-heading"
        className="card-surface p-6"
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex items-center gap-2">
              <Users className="h-5 w-5 text-teal-700" aria-hidden="true" />
              <h2 id="settings-family-heading" className="text-base font-bold text-slate-900">
                {t.settings.familySectionTitle}
              </h2>
            </div>
            <p className="mt-1 text-xs text-slate-600">{t.settings.familySectionDesc}</p>
          </div>
          <span className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-700">
            {t.common.savedLocally}
          </span>
        </div>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          {FAMILY_GROUP_OPTIONS.map((item) => {
            const Icon = item.icon;
            const selected = householdProfile.familyGroups.includes(item.id);
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => toggleFamilyGroup(item.id)}
                aria-pressed={selected}
                className={`flex items-start gap-3 rounded-xl border p-4 text-left transition ${
                  selected
                    ? "border-teal-400 bg-teal-50/60 ring-1 ring-teal-200"
                    : "border-slate-200 bg-white hover:bg-slate-50"
                }`}
              >
                <div
                  className={`rounded-lg p-2 ${
                    selected ? "bg-teal-700 text-white" : "bg-slate-100 text-slate-700"
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                </div>
                <div className="flex-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-bold text-slate-900">{item.label}</span>
                    {selected && (
                      <CheckCircle2 className="h-4 w-4 text-teal-700" aria-hidden="true" />
                    )}
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{item.desc}</p>
                </div>
              </button>
            );
          })}
        </div>

        <div className="mt-4 grid gap-4 border-t border-slate-100 pt-4 sm:grid-cols-2">
          <div>
            <label htmlFor="fam-children-count" className="block text-xs font-semibold text-slate-700">
              Children in Household (under 14 yrs)
            </label>
            <input
              id="fam-children-count"
              type="number"
              min={MIN_HOUSEHOLD_COUNT}
              max={MAX_HOUSEHOLD_COUNT}
              value={householdProfile.childrenCount}
              onChange={(e) => {
                const count = Math.max(
                  MIN_HOUSEHOLD_COUNT,
                  Math.min(MAX_HOUSEHOLD_COUNT, Number(e.target.value) || MIN_HOUSEHOLD_COUNT)
                );
                const nextGroups =
                  count > MIN_HOUSEHOLD_COUNT && !householdProfile.familyGroups.includes("child")
                    ? [...householdProfile.familyGroups, "child" as FamilyGroupKey]
                    : count === MIN_HOUSEHOLD_COUNT
                      ? householdProfile.familyGroups.filter((g) => g !== "child")
                      : householdProfile.familyGroups;
                const nextProfile: HouseholdProfileSettings = {
                  ...householdProfile,
                  childrenCount: count,
                  familyGroups: nextGroups,
                };
                onUpdateHouseholdProfile(nextProfile);
                syncSensitiveFlag(nextProfile);
              }}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            />
          </div>
          <div>
            <label htmlFor="fam-elderly-count" className="block text-xs font-semibold text-slate-700">
              Elderly Members in Household (60+ yrs)
            </label>
            <input
              id="fam-elderly-count"
              type="number"
              min={MIN_HOUSEHOLD_COUNT}
              max={MAX_HOUSEHOLD_COUNT}
              value={householdProfile.elderlyCount}
              onChange={(e) => {
                const count = Math.max(
                  MIN_HOUSEHOLD_COUNT,
                  Math.min(MAX_HOUSEHOLD_COUNT, Number(e.target.value) || MIN_HOUSEHOLD_COUNT)
                );
                const nextGroups =
                  count > MIN_HOUSEHOLD_COUNT && !householdProfile.familyGroups.includes("elderly")
                    ? [...householdProfile.familyGroups, "elderly" as FamilyGroupKey]
                    : count === MIN_HOUSEHOLD_COUNT
                      ? householdProfile.familyGroups.filter((g) => g !== "elderly")
                      : householdProfile.familyGroups;
                const nextProfile: HouseholdProfileSettings = {
                  ...householdProfile,
                  elderlyCount: count,
                  familyGroups: nextGroups,
                };
                onUpdateHouseholdProfile(nextProfile);
                syncSensitiveFlag(nextProfile);
              }}
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            />
          </div>
        </div>
      </section>

      {/* Health Conditions Selector */}
      <section
        role="region"
        aria-labelledby="settings-health-heading"
        className="card-surface p-6"
      >
        <div className="flex items-center gap-2">
          <HeartPulse className="h-5 w-5 text-rose-700" aria-hidden="true" />
          <h2 id="settings-health-heading" className="text-base font-bold text-slate-900">
            {t.settings.healthConditionsTitle}
          </h2>
        </div>
        <p className="mt-1 text-xs text-slate-600">{t.settings.healthConditionsDesc}</p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {HEALTH_CONDITION_OPTIONS.map((cond) => {
            const active = householdProfile.healthConditions.includes(cond.id);
            return (
              <button
                key={cond.id}
                type="button"
                onClick={() => toggleHealthCondition(cond.id)}
                aria-pressed={active}
                className={`rounded-xl border p-3.5 text-left transition ${
                  active
                    ? "border-rose-300 bg-rose-50/70 ring-1 ring-rose-200"
                    : "border-slate-200 bg-white hover:bg-slate-50"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-bold text-slate-900">{cond.label}</span>
                  {active && (
                    <CheckCircle2 className="h-4 w-4 text-rose-700" aria-hidden="true" />
                  )}
                </div>
                <p className="mt-1 text-xs text-slate-600">{cond.note}</p>
              </button>
            );
          })}
        </div>
      </section>

      {/* Notification Preferences */}
      <section
        role="region"
        aria-labelledby="settings-notifications-heading"
        className="card-surface p-6"
      >
        <div className="flex items-center gap-2">
          <Bell className="h-5 w-5 text-teal-700" aria-hidden="true" />
          <h2 id="settings-notifications-heading" className="text-base font-bold text-slate-900">
            {t.settings.notificationsTitle}
          </h2>
        </div>
        <p className="mt-1 text-xs text-slate-600">{t.settings.notificationsDesc}</p>

        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="notif-threshold" className="block text-xs font-semibold text-slate-700">
              In-App AQI Alert Threshold
            </label>
            <select
              id="notif-threshold"
              value={householdProfile.notifications.aqiAlertThreshold}
              onChange={(e) =>
                onUpdateHouseholdProfile({
                  ...householdProfile,
                  notifications: {
                    ...householdProfile.notifications,
                    aqiAlertThreshold: Number(
                      e.target.value
                    ) as NotificationPreferences["aqiAlertThreshold"],
                  },
                })
              }
              className="mt-1.5 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            >
              <option value={AQI_THRESHOLD_MODERATE}>
                Moderate+ (AQI &gt; 100 — Sensitive groups)
              </option>
              <option value={AQI_THRESHOLD_POOR}>
                Poor+ (AQI &gt; 200 — General advisory)
              </option>
              <option value={AQI_THRESHOLD_VERY_POOR}>
                Very Poor+ (AQI &gt; 300 — High smog alert)
              </option>
              <option value={AQI_THRESHOLD_SEVERE}>
                Severe Only (AQI &gt; 400 — Emergency alert)
              </option>
            </select>
          </div>

          <div className="space-y-2.5 pt-1">
            <label
              htmlFor="notif-commute-advisory"
              className="flex cursor-pointer items-center gap-2.5 text-xs font-medium text-slate-700"
            >
              <input
                id="notif-commute-advisory"
                type="checkbox"
                checked={householdProfile.notifications.morningCommuteAdvisory}
                onChange={(e) =>
                  onUpdateHouseholdProfile({
                    ...householdProfile,
                    notifications: {
                      ...householdProfile.notifications,
                      morningCommuteAdvisory: e.target.checked,
                    },
                  })
                }
                className="h-4 w-4 rounded border-slate-300 text-teal-700"
              />
              <span>Show Morning Commute &amp; Mask Advisories</span>
            </label>

            <label
              htmlFor="notif-school-alerts"
              className="flex cursor-pointer items-center gap-2.5 text-xs font-medium text-slate-700"
            >
              <input
                id="notif-school-alerts"
                type="checkbox"
                checked={householdProfile.notifications.schoolOutdoorAlerts}
                onChange={(e) =>
                  onUpdateHouseholdProfile({
                    ...householdProfile,
                    notifications: {
                      ...householdProfile.notifications,
                      schoolOutdoorAlerts: e.target.checked,
                    },
                  })
                }
                className="h-4 w-4 rounded border-slate-300 text-teal-700"
              />
              <span>Show School &amp; Kids Outdoor Activity Alerts</span>
            </label>

            <label
              htmlFor="notif-seasonal-smog"
              className="flex cursor-pointer items-center gap-2.5 text-xs font-medium text-slate-700"
            >
              <input
                id="notif-seasonal-smog"
                type="checkbox"
                checked={householdProfile.notifications.seasonalSmogWarnings}
                onChange={(e) =>
                  onUpdateHouseholdProfile({
                    ...householdProfile,
                    notifications: {
                      ...householdProfile.notifications,
                      seasonalSmogWarnings: e.target.checked,
                    },
                  })
                }
                className="h-4 w-4 rounded border-slate-300 text-teal-700"
              />
              <span>Show Seasonal Harvest / Diwali Smog Context Banners</span>
            </label>
          </div>
        </div>
        <p className="mt-3 text-[11px] text-slate-600">
          Note: HawaSaathi delivers alerts in-app while you browse; background mobile push
          notifications are not enabled in this web client.
        </p>
      </section>

      {/* Location & Fallback Controls */}
      <section
        role="region"
        aria-labelledby="settings-location-heading"
        className="card-surface p-6"
      >
        <div className="flex items-center gap-2">
          <Sliders className="h-5 w-5 text-teal-700" aria-hidden="true" />
          <h2 id="settings-location-heading" className="text-base font-bold text-slate-900">
            {t.settings.locationSectionTitle}
          </h2>
        </div>

        <div className="mt-4 flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="text-sm font-semibold text-slate-900">
              Active City: {location.name}
              {location.state ? `, ${location.state}` : ""}
            </p>
            <p className="text-xs text-slate-600">
              Coordinates: {location.latitude.toFixed(COORDINATE_DISPLAY_DECIMALS)},{" "}
              {location.longitude.toFixed(COORDINATE_DISPLAY_DECIMALS)} (saved in local browser
              storage)
            </p>
          </div>
          <button type="button" onClick={onOpenLocationModal} className="btn-secondary">
            <MapPin className="h-4 w-4 text-teal-700" aria-hidden="true" />
            <span>{t.common.changeCity}</span>
          </button>
        </div>

        <div className="mt-5 border-t border-slate-100 pt-4">
          <label htmlFor="demo-fallback-toggle" className="flex cursor-pointer items-start gap-3">
            <input
              id="demo-fallback-toggle"
              type="checkbox"
              checked={useDemoIfUnavailable}
              onChange={(e) => onToggleDemoFallback(e.target.checked)}
              className="mt-1 h-4 w-4 rounded border-slate-300 text-teal-700"
            />
            <div>
              <span className="block text-sm font-semibold text-slate-900">
                Allow Sample Winter Smog Preview when live providers are offline
              </span>
              <span className="block text-xs text-slate-600">
                When disabled (default), HawaSaathi shows an honest Unavailable state if Open-Meteo
                cannot be reached. When enabled, a clearly labeled Demo banner is displayed.
              </span>
            </div>
          </label>
        </div>
      </section>

      {/* Saved Lifestyle Defaults */}
      <section
        role="region"
        aria-labelledby="settings-lifestyle-heading"
        className="card-surface p-6"
      >
        <h2 id="settings-lifestyle-heading" className="text-base font-bold text-slate-900">
          {t.settings.lifestyleSectionTitle}
        </h2>
        <p className="text-xs text-slate-600">
          Used automatically by the AI Routine Planner and HawaSaathi Assistant.
        </p>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="set-role" className="block text-xs font-semibold text-slate-700">
              Role
            </label>
            <select
              id="set-role"
              value={preferences.role}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  role: e.target.value as RoutinePreferences["role"],
                })
              }
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            >
              <option value="working_professional">Working Professional</option>
              <option value="student">Student</option>
              <option value="homemaker">Homemaker</option>
              <option value="outdoor_worker">Outdoor Worker</option>
            </select>
          </div>
          <div>
            <label htmlFor="set-commute" className="block text-xs font-semibold text-slate-700">
              Primary Commute Mode
            </label>
            <select
              id="set-commute"
              value={preferences.commute_mode}
              onChange={(e) =>
                onUpdatePreferences({
                  ...preferences,
                  commute_mode: e.target.value as RoutinePreferences["commute_mode"],
                })
              }
              className="mt-1 w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-900"
            >
              <option value="metro_rail">Metro Rail</option>
              <option value="public_bus">City Bus</option>
              <option value="carpool">Carpool</option>
              <option value="two_wheeler">Two-Wheeler</option>
              <option value="private_car">Private Car</option>
              <option value="walk_or_cycle">Walk or Cycle</option>
              <option value="work_from_home">Work From Home</option>
            </select>
          </div>
        </div>
      </section>

      {/* Backend Integration Readiness */}
      <section
        role="region"
        aria-labelledby="settings-backend-heading"
        className="card-surface p-6"
      >
        <div className="flex items-center gap-2">
          <Server className="h-5 w-5 text-teal-700" aria-hidden="true" />
          <h2 id="settings-backend-heading" className="text-base font-bold text-slate-900">
            {t.settings.backendStatusTitle}
          </h2>
        </div>

        {healthError && (
          <p className="mt-3 text-sm text-rose-800" role="alert" aria-live="assertive">
            Backend check failed: {healthError}
          </p>
        )}

        {health && (
          <div
            role="status"
            aria-live="polite"
            className="mt-4 grid gap-3 sm:grid-cols-3"
          >
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-600">FastAPI Backend</p>
              <p className="mt-1 flex items-center gap-1.5 text-sm font-bold text-emerald-800">
                <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                <span>Online (v{health.version})</span>
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-600">Gemini AI Key</p>
              <p
                className={`mt-1 flex items-center gap-1.5 text-sm font-bold ${
                  health.gemini_configured ? "text-emerald-800" : "text-amber-800"
                }`}
              >
                {health.gemini_configured ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    <span>Configured (Server-side)</span>
                  </>
                ) : (
                  <>
                    <XCircle className="h-4 w-4" aria-hidden="true" />
                    <span>Not set — Fallback active</span>
                  </>
                )}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
              <p className="text-xs font-semibold text-slate-600">Official CPCB Feed</p>
              <p
                className={`mt-1 flex items-center gap-1.5 text-sm font-bold ${
                  health.cpcb_configured ? "text-emerald-800" : "text-slate-700"
                }`}
              >
                {health.cpcb_configured ? (
                  <>
                    <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
                    <span>Configured (data.gov.in)</span>
                  </>
                ) : (
                  <span>Optional key not set (Open-Meteo active)</span>
                )}
              </p>
            </div>
          </div>
        )}
      </section>
    </div>
  );
}
