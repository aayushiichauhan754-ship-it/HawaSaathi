import { Suspense, lazy, useState, type ReactElement } from "react";
import { ErrorBoundary } from "./components/common/ErrorBoundary";
import { LoadingCard } from "./components/common/LoadingCard";
import { AppShell } from "./components/layout/AppShell";
import { LocationSearchModal } from "./components/layout/LocationSearchModal";
import { DEFAULT_INDIAN_CITY, useAirQuality } from "./hooks/useAirQuality";
import { useLocalStorage } from "./hooks/useLocalStorage";
import type { Language } from "./i18n/translations";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";
import type {
  HouseholdProfileSettings,
  LocationResult,
  PageId,
  RoutinePreferences,
} from "./types";

/** Default round-trip daily commute duration in minutes for new profiles. */
const DEFAULT_COMMUTE_DURATION_MINUTES = 45;

/** Default Indian NAQI threshold above which in-app advisories highlight elevated risk. */
const DEFAULT_AQI_ALERT_THRESHOLD = 200;

/** Number of skeleton lines displayed while lazy-loaded route modules resolve. */
const SUSPENSE_FALLBACK_LINES = 5;

const RoutinePlannerPage = lazy(() =>
  import("./pages/RoutinePlannerPage").then((m) => ({ default: m.RoutinePlannerPage }))
);
const IndoorAssistantPage = lazy(() =>
  import("./pages/IndoorAssistantPage").then((m) => ({ default: m.IndoorAssistantPage }))
);
const ImpactCalculatorPage = lazy(() =>
  import("./pages/ImpactCalculatorPage").then((m) => ({ default: m.ImpactCalculatorPage }))
);
const AssistantChatPage = lazy(() =>
  import("./pages/AssistantChatPage").then((m) => ({ default: m.AssistantChatPage }))
);
const CommunityPage = lazy(() =>
  import("./pages/CommunityPage").then((m) => ({ default: m.CommunityPage }))
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage }))
);

const DEFAULT_PREFERENCES: RoutinePreferences = {
  role: "working_professional",
  commute_mode: "metro_rail",
  commute_duration_minutes: DEFAULT_COMMUTE_DURATION_MINUTES,
  activity_preference: "balanced",
  household_routine: "Morning breakfast cooking, daytime office/study, evening family walk",
  sensitive_household_members: false,
};

const DEFAULT_HOUSEHOLD_PROFILE: HouseholdProfileSettings = {
  familyGroups: [],
  childrenCount: 0,
  elderlyCount: 0,
  healthConditions: ["none"],
  notifications: {
    aqiAlertThreshold: DEFAULT_AQI_ALERT_THRESHOLD,
    morningCommuteAdvisory: true,
    schoolOutdoorAlerts: true,
    seasonalSmogWarnings: true,
    inAppSoundBanner: false,
  },
};

/**
 * Root HawaSaathi application component managing active page navigation,
 * persisted city, routine, household, and language preferences, live air-quality
 * fetching, and a global error boundary.
 *
 * @returns The rendered HawaSaathi application shell and active view.
 */
export function App(): ReactElement {
  const [currentPage, setCurrentPage] = useState<PageId>("landing");
  const [location, setLocation] = useLocalStorage<LocationResult>(
    "hawasaathi_location",
    DEFAULT_INDIAN_CITY
  );
  const [preferences, setPreferences] = useLocalStorage<RoutinePreferences>(
    "hawasaathi_preferences",
    DEFAULT_PREFERENCES
  );
  const [householdProfile, setHouseholdProfile] = useLocalStorage<HouseholdProfileSettings>(
    "hawasaathi_household_profile",
    DEFAULT_HOUSEHOLD_PROFILE
  );
  const [language, setLanguage] = useLocalStorage<Language>("hawasaathi_language", "en");
  const [useDemoIfUnavailable, setUseDemoIfUnavailable] = useLocalStorage<boolean>(
    "hawasaathi_demo_fallback",
    false
  );
  const [locationModalOpen, setLocationModalOpen] = useState<boolean>(false);

  const { snapshot, loading, error, refresh } = useAirQuality(location, useDemoIfUnavailable);

  return (
    <ErrorBoundary>
      <AppShell
        currentPage={currentPage}
        onNavigate={setCurrentPage}
        location={location}
        onOpenLocationModal={() => setLocationModalOpen(true)}
        snapshot={snapshot}
        loadingAq={loading}
        onRefreshAq={() => void refresh()}
        language={language}
      >
        {currentPage === "landing" && (
          <LandingPage
            location={location}
            snapshot={snapshot}
            onNavigate={setCurrentPage}
            onOpenLocationModal={() => setLocationModalOpen(true)}
            language={language}
          />
        )}

        {currentPage === "dashboard" && (
          <DashboardPage
            location={location}
            snapshot={snapshot}
            loading={loading}
            error={error}
            onToggleDemoFallback={setUseDemoIfUnavailable}
            onRefresh={() => void refresh()}
            onOpenLocationModal={() => setLocationModalOpen(true)}
            onNavigate={setCurrentPage}
            language={language}
            householdProfile={householdProfile}
          />
        )}

        <Suspense fallback={<LoadingCard lines={SUSPENSE_FALLBACK_LINES} />}>
          {currentPage === "routine" && (
            <RoutinePlannerPage
              location={location}
              snapshot={snapshot}
              preferences={preferences}
              onUpdatePreferences={setPreferences}
              useDemoIfUnavailable={useDemoIfUnavailable}
            />
          )}

          {currentPage === "indoor" && <IndoorAssistantPage snapshot={snapshot} />}

          {currentPage === "calculator" && <ImpactCalculatorPage />}

          {currentPage === "assistant" && (
            <AssistantChatPage
              location={location}
              snapshot={snapshot}
              preferences={preferences}
              useDemoIfUnavailable={useDemoIfUnavailable}
            />
          )}

          {currentPage === "community" && (
            <CommunityPage location={location} language={language} />
          )}

          {currentPage === "settings" && (
            <SettingsPage
              location={location}
              onOpenLocationModal={() => setLocationModalOpen(true)}
              preferences={preferences}
              onUpdatePreferences={setPreferences}
              useDemoIfUnavailable={useDemoIfUnavailable}
              onToggleDemoFallback={setUseDemoIfUnavailable}
              language={language}
              onChangeLanguage={setLanguage}
              householdProfile={householdProfile}
              onUpdateHouseholdProfile={setHouseholdProfile}
            />
          )}
        </Suspense>

        <LocationSearchModal
          open={locationModalOpen}
          onClose={() => setLocationModalOpen(false)}
          onSelectLocation={(loc) => {
            setLocation(loc);
            if (currentPage === "landing") {
              setCurrentPage("dashboard");
            }
          }}
        />
      </AppShell>
    </ErrorBoundary>
  );
}

export default App;
