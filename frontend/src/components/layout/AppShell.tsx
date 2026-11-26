import { useState, type ReactNode } from "react";
import {
  Activity,
  Bell,
  Calculator,
  CalendarClock,
  Home,
  LayoutDashboard,
  MapPin,
  Menu,
  MessageSquareText,
  RefreshCw,
  Settings,
  Users,
  Wind,
  X,
} from "lucide-react";
import type { AirQualitySnapshot, LocationResult, PageId } from "../../types";
import { StatusBadge } from "../common/StatusBadge";

interface AppShellProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  location: LocationResult;
  onOpenLocationModal: () => void;
  snapshot: AirQualitySnapshot | null;
  loadingAq: boolean;
  onRefreshAq: () => void;
  children: ReactNode;
}

const NAV_ITEMS: Array<{ id: PageId; label: string; icon: typeof LayoutDashboard }> = [
  { id: "landing", label: "Overview", icon: Wind },
  { id: "dashboard", label: "Air Dashboard", icon: LayoutDashboard },
  { id: "routine", label: "AI Routine Planner", icon: CalendarClock },
  { id: "indoor", label: "Indoor Air Guide", icon: Home },
  { id: "calculator", label: "Impact Calculator", icon: Calculator },
  { id: "assistant", label: "AI Companion", icon: MessageSquareText },
  { id: "community", label: "Community Hub", icon: Users },
  { id: "settings", label: "Preferences", icon: Settings },
];

export function AppShell({
  currentPage,
  onNavigate,
  location,
  onOpenLocationModal,
  snapshot,
  loadingAq,
  onRefreshAq,
  children,
}: AppShellProps) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const alertCount = snapshot?.alerts?.length ?? 0;

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label={mobileMenuOpen ? "Close navigation menu" : "Open navigation menu"}
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("landing")}
              className="flex items-center gap-2.5 text-left"
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-600 text-white shadow-sm">
                <Wind className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <span className="block text-base font-extrabold tracking-tight text-slate-900">
                  HawaSaathi
                </span>
                <span className="hidden text-[11px] font-medium text-slate-500 sm:block">
                  Urban Air Quality Companion
                </span>
              </div>
            </button>
          </div>

          {/* City Pill + Quick AQI + Refresh */}
          <div className="flex items-center gap-2 sm:gap-3">
            <button
              type="button"
              onClick={onOpenLocationModal}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-slate-50 px-3 py-1.5 text-sm font-semibold text-slate-800 transition hover:border-teal-300 hover:bg-teal-50/60"
              aria-label={`Change selected city, currently ${location.name}`}
            >
              <MapPin className="h-4 w-4 text-teal-600" aria-hidden="true" />
              <span className="max-w-[120px] truncate sm:max-w-[180px]">{location.name}</span>
            </button>

            {snapshot && snapshot.indian_aqi !== null && (
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="hidden items-center gap-2 sm:inline-flex"
                title="Jump to Air Quality Dashboard"
              >
                <span className="inline-flex items-center gap-1 rounded-full bg-slate-900 px-2.5 py-1 text-xs font-bold text-white">
                  <Activity className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
                  AQI {snapshot.indian_aqi}
                </span>
                <StatusBadge
                  category={snapshot.category.category}
                  tone={snapshot.category.badge_tone}
                  size="sm"
                />
              </button>
            )}

            {alertCount > 0 && (
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="relative rounded-xl border border-slate-200 p-2 text-slate-600 hover:bg-slate-50"
                aria-label={`${alertCount} active air quality alerts`}
                title={`${alertCount} active alerts`}
              >
                <Bell className="h-4 w-4" aria-hidden="true" />
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-600 text-[10px] font-bold text-white">
                  {alertCount}
                </span>
              </button>
            )}

            <button
              type="button"
              onClick={onRefreshAq}
              disabled={loadingAq}
              className="rounded-xl border border-slate-200 p-2 text-slate-600 transition hover:bg-slate-50 disabled:opacity-50"
              aria-label="Refresh air quality data"
              title="Refresh air quality data"
            >
              <RefreshCw
                className={`h-4 w-4 ${loadingAq ? "animate-spin text-teal-600" : ""}`}
                aria-hidden="true"
              />
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl gap-6 px-4 py-6 sm:px-6">
        {/* Desktop Sidebar */}
        <aside className="hidden w-60 shrink-0 lg:block" aria-label="Primary navigation">
          <nav className="sticky top-24 space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              const active = currentPage === item.id;
              return (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => onNavigate(item.id)}
                  aria-current={active ? "page" : undefined}
                  className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-sm font-semibold transition ${
                    active
                      ? "bg-teal-600 text-white shadow-sm"
                      : "text-slate-600 hover:bg-white hover:text-slate-900"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{item.label}</span>
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div className="fixed inset-0 z-40 bg-slate-900/40 lg:hidden" onClick={() => setMobileMenuOpen(false)}>
            <nav
              aria-label="Mobile navigation"
              className="h-full w-72 bg-white p-4 shadow-xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                <span className="font-bold text-slate-900">HawaSaathi Menu</span>
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
                  aria-label="Close menu"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              <div className="space-y-1">
                {NAV_ITEMS.map((item) => {
                  const Icon = item.icon;
                  const active = currentPage === item.id;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onClick={() => {
                        onNavigate(item.id);
                        setMobileMenuOpen(false);
                      }}
                      aria-current={active ? "page" : undefined}
                      className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-sm font-semibold transition ${
                        active
                          ? "bg-teal-600 text-white"
                          : "text-slate-700 hover:bg-slate-100"
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            </nav>
          </div>
        )}

        {/* Main Content */}
        <main className="min-w-0 flex-1 pb-12">{children}</main>
      </div>
    </div>
  );
}

