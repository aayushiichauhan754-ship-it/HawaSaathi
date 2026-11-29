import { useEffect, useRef, useState, type ReactElement, type ReactNode } from "react";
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
  type LucideIcon,
} from "lucide-react";
import { translations, type Language } from "../../i18n/translations";
import type { AirQualitySnapshot, LocationResult, PageId } from "../../types";
import { StatusBadge } from "../common/StatusBadge";

/** Selector matching focusable interactive controls inside the mobile drawer. */
const DRAWER_FOCUSABLE_SELECTOR =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * Props accepted by the `AppShell` layout component.
 */
export interface AppShellProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  location: LocationResult;
  onOpenLocationModal: () => void;
  snapshot: AirQualitySnapshot | null;
  loadingAq: boolean;
  onRefreshAq: () => void;
  language?: Language;
  children: ReactNode;
}

/** Ordered sidebar and mobile drawer navigation items mapped to Lucide icons. */
const NAV_ICONS: Array<{ id: PageId; icon: LucideIcon }> = [
  { id: "landing", icon: Wind },
  { id: "dashboard", icon: LayoutDashboard },
  { id: "routine", icon: CalendarClock },
  { id: "indoor", icon: Home },
  { id: "calculator", icon: Calculator },
  { id: "assistant", icon: MessageSquareText },
  { id: "community", icon: Users },
  { id: "settings", icon: Settings },
];

/**
 * Primary application shell providing the skip-to-content link, top status bar,
 * desktop sidebar navigation, focus-trapped mobile drawer, and main content region.
 *
 * @param props - Navigation state, active city, live AQI snapshot, localization code, and view content.
 * @returns The rendered application shell wrapping `children`.
 */
export function AppShell({
  currentPage,
  onNavigate,
  location,
  onOpenLocationModal,
  snapshot,
  loadingAq,
  onRefreshAq,
  language = "en",
  children,
}: AppShellProps): ReactElement {
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);
  const mobileDrawerRef = useRef<HTMLElement | null>(null);
  const mobileCloseButtonRef = useRef<HTMLButtonElement | null>(null);
  const previousFocusRef = useRef<HTMLElement | null>(null);

  const alertCount = snapshot?.alerts?.length ?? 0;
  const t = translations[language];

  useEffect(() => {
    if (!mobileMenuOpen) {
      if (previousFocusRef.current) {
        previousFocusRef.current.focus();
        previousFocusRef.current = null;
      }
      return undefined;
    }

    previousFocusRef.current =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    mobileCloseButtonRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent): void => {
      if (event.key === "Escape") {
        event.preventDefault();
        setMobileMenuOpen(false);
        return;
      }
      if (event.key === "Tab" && mobileDrawerRef.current) {
        const focusables = Array.from(
          mobileDrawerRef.current.querySelectorAll<HTMLElement>(DRAWER_FOCUSABLE_SELECTOR)
        );
        if (focusables.length === 0) return;
        const first = focusables[0];
        const last = focusables[focusables.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    return (): void => {
      document.removeEventListener("keydown", handleKeyDown);
    };
  }, [mobileMenuOpen]);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:rounded-xl focus:bg-teal-700 focus:px-4 focus:py-2.5 focus:text-sm focus:font-bold focus:text-white focus:shadow-lg"
      >
        Skip to main content
      </a>

      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-slate-200/80 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="rounded-lg p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
              aria-label={mobileMenuOpen ? t.app.closeMenu : t.app.openMenu}
              aria-expanded={mobileMenuOpen}
              aria-controls="mobile-navigation-drawer"
            >
              {mobileMenuOpen ? (
                <X className="h-5 w-5" aria-hidden="true" />
              ) : (
                <Menu className="h-5 w-5" aria-hidden="true" />
              )}
            </button>
            <button
              type="button"
              onClick={() => onNavigate("landing")}
              className="flex items-center gap-2.5 text-left"
              aria-label={`Go to ${t.app.name} overview page`}
            >
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-700 text-white shadow-sm">
                <Wind className="h-5 w-5" aria-hidden="true" />
              </div>
              <div>
                <span className="block text-base font-extrabold tracking-tight text-slate-900">
                  {t.app.name}
                </span>
                <span className="hidden text-[11px] font-medium text-slate-600 sm:block">
                  {t.app.tagline}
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
              <MapPin className="h-4 w-4 text-teal-700" aria-hidden="true" />
              <span className="max-w-[120px] truncate sm:max-w-[180px]">{location.name}</span>
            </button>

            {snapshot && snapshot.indian_aqi !== null && (
              <button
                type="button"
                onClick={() => onNavigate("dashboard")}
                className="hidden items-center gap-2 sm:inline-flex"
                aria-label={`Jump to Air Quality Dashboard, ${t.app.aqiLabel} ${snapshot.indian_aqi} (${snapshot.category.category})`}
                title="Jump to Air Quality Dashboard"
              >
                <span
                  aria-live="polite"
                  className="inline-flex items-center gap-1 rounded-full bg-slate-900 px-2.5 py-1 text-xs font-bold text-white"
                >
                  <Activity className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
                  {t.app.aqiLabel} {snapshot.indian_aqi}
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
                className="relative rounded-xl border border-slate-200 p-2 text-slate-700 hover:bg-slate-50"
                aria-label={`${alertCount} active air quality alerts — open dashboard`}
                title={`${alertCount} active alerts`}
              >
                <Bell className="h-4 w-4" aria-hidden="true" />
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-700 text-[10px] font-bold text-white">
                  {alertCount}
                  <span className="sr-only"> active alerts</span>
                </span>
              </button>
            )}

            <button
              type="button"
              onClick={onRefreshAq}
              disabled={loadingAq}
              className="rounded-xl border border-slate-200 p-2 text-slate-700 transition hover:bg-slate-50 disabled:opacity-50"
              aria-label={loadingAq ? `${t.app.refreshData} in progress` : t.app.refreshData}
              title={t.app.refreshData}
            >
              <RefreshCw
                className={`h-4 w-4 ${loadingAq ? "animate-spin text-teal-700" : ""}`}
                aria-hidden="true"
              />
            </button>
          </div>
        </div>
      </header>

      <div className="mx-auto flex max-w-7xl gap-6 px-4 py-6 sm:px-6">
        {/* Desktop Sidebar */}
        <aside className="hidden w-60 shrink-0 lg:block" aria-label="Primary navigation">
          <nav role="navigation" aria-label="Primary sections" className="sticky top-24 space-y-1">
            {NAV_ICONS.map((item) => {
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
                      ? "bg-teal-700 text-white shadow-sm"
                      : "text-slate-700 hover:bg-white hover:text-slate-900"
                  }`}
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span>{t.nav[item.id]}</span>
                </button>
              );
            })}
          </nav>
        </aside>

        {/* Mobile Drawer */}
        {mobileMenuOpen && (
          <div
            className="fixed inset-0 z-40 bg-slate-900/40 lg:hidden"
            onClick={() => setMobileMenuOpen(false)}
          >
            <nav
              id="mobile-navigation-drawer"
              ref={mobileDrawerRef}
              role="navigation"
              aria-label="Mobile navigation"
              className="h-full w-72 bg-white p-4 shadow-xl"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="mb-4 flex items-center justify-between border-b border-slate-100 pb-3">
                <span className="font-bold text-slate-900">{t.app.menuTitle}</span>
                <button
                  ref={mobileCloseButtonRef}
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  className="rounded-lg p-1.5 text-slate-600 hover:bg-slate-100"
                  aria-label={t.app.closeMenu}
                >
                  <X className="h-5 w-5" aria-hidden="true" />
                </button>
              </div>
              <div className="space-y-1">
                {NAV_ICONS.map((item) => {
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
                          ? "bg-teal-700 text-white"
                          : "text-slate-700 hover:bg-slate-100"
                      }`}
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{t.nav[item.id]}</span>
                    </button>
                  );
                })}
              </div>
            </nav>
          </div>
        )}

        {/* Main Content */}
        <main id="main-content" tabIndex={-1} className="min-w-0 flex-1 pb-12 outline-none">
          {children}
        </main>
      </div>
    </div>
  );
}
