import { Suspense, lazy, useState } from "react";
import { LoadingCard } from "./components/common/LoadingCard";
import { AppShell } from "./components/layout/AppShell";
import { LocationSearchModal } from "./components/layout/LocationSearchModal";
import { DEFAULT_INDIAN_CITY, useAirQuality } from "./hooks/useAirQuality";
import { useLocalStorage } from "./hooks/useLocalStorage";
import { DashboardPage } from "./pages/DashboardPage";
import { LandingPage } from "./pages/LandingPage";
import type { LocationResult, PageId, RoutinePreferences } from "./types";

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
  commute_duration_minutes: 45,
  activity_preference: "balanced",
  household_routine: "Morning breakfast cooking, daytime office/study, evening family walk",
  sensitive_household_members: false,
};

export function App() {
  const [currentPage, setCurrentPage] = useState<PageId>("landing");
  const [location, setLocation] = useLocalStorage<LocationResult>(
    "hawasaathi_location",
    DEFAULT_INDIAN_CITY
  );
  const [preferences, setPreferences] = useLocalStorage<RoutinePreferences>(
    "hawasaathi_preferences",
    DEFAULT_PREFERENCES
  );
  const [useDemoIfUnavailable, setUseDemoIfUnavailable] = useLocalStorage<boolean>(
    "hawasaathi_demo_fallback",
    false
  );
  const [locationModalOpen, setLocationModalOpen] = useState(false);

  const { snapshot, loading, error, refresh } = useAirQuality(location, useDemoIfUnavailable);

  return (
    <AppShell
      currentPage={currentPage}
      onNavigate={setCurrentPage}
      location={location}
      onOpenLocationModal={() => setLocationModalOpen(true)}
      snapshot={snapshot}
      loadingAq={loading}
      onRefreshAq={refresh}
    >
      {currentPage === "landing" && (
        <LandingPage
          location={location}
          snapshot={snapshot}
          onNavigate={setCurrentPage}
          onOpenLocationModal={() => setLocationModalOpen(true)}
        />
      )}

      {currentPage === "dashboard" && (
        <DashboardPage
          location={location}
          snapshot={snapshot}
          loading={loading}
          error={error}
          onToggleDemoFallback={setUseDemoIfUnavailable}
          onRefresh={refresh}
          onOpenLocationModal={() => setLocationModalOpen(true)}
          onNavigate={setCurrentPage}
        />
      )}

      <Suspense fallback={<LoadingCard lines={5} />}>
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

        {currentPage === "community" && <CommunityPage location={location} />}

        {currentPage === "settings" && (
          <SettingsPage
            location={location}
            onOpenLocationModal={() => setLocationModalOpen(true)}
            preferences={preferences}
            onUpdatePreferences={setPreferences}
            useDemoIfUnavailable={useDemoIfUnavailable}
            onToggleDemoFallback={setUseDemoIfUnavailable}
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
  );
}

export default App;
