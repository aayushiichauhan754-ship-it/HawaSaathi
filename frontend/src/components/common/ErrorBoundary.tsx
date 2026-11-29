import { Component, type ErrorInfo, type ReactNode } from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

/**
 * Props accepted by the `ErrorBoundary` component.
 */
export interface ErrorBoundaryProps {
  children: ReactNode;
  fallbackTitle?: string;
}

/**
 * Internal state tracked by the `ErrorBoundary` component.
 */
export interface ErrorBoundaryState {
  hasError: boolean;
  errorMessage: string;
}

/**
 * React error boundary that catches unexpected rendering errors in its subtree
 * and displays an accessible fallback alert with recovery controls.
 */
export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  /**
   * Initializes the error boundary with a clean, error-free state.
   *
   * @param props - Component props containing child elements and optional title.
   */
  public constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = {
      hasError: false,
      errorMessage: "",
    };
  }

  /**
   * Derives updated error state when a descendant component throws during render.
   *
   * @param error - Thrown error instance.
   * @returns Updated state enabling the fallback UI.
   */
  public static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return {
      hasError: true,
      errorMessage: error.message || "An unexpected rendering error occurred.",
    };
  }

  /**
   * Logs caught rendering errors and component stack traces for diagnostics.
   *
   * @param error - Caught error instance.
   * @param errorInfo - React component stack trace metadata.
   * @returns Nothing.
   */
  public componentDidCatch(error: Error, errorInfo: ErrorInfo): void {
    console.error("HawaSaathi ErrorBoundary caught an error:", error, errorInfo);
  }

  /**
   * Resets the boundary state to retry rendering child components.
   *
   * @returns Nothing.
   */
  private handleReset = (): void => {
    this.setState({
      hasError: false,
      errorMessage: "",
    });
  };

  /**
   * Reloads the current browser window to recover from unrecoverable state.
   *
   * @returns Nothing.
   */
  private handleReload = (): void => {
    window.location.reload();
  };

  /**
   * Renders either the wrapped subtree or an accessible error fallback alert.
   *
   * @returns The active React element tree.
   */
  public render(): ReactNode {
    const { hasError, errorMessage } = this.state;
    const { children, fallbackTitle = "Something went wrong in HawaSaathi" } = this.props;

    if (!hasError) {
      return children;
    }

    return (
      <div className="mx-auto flex min-h-screen max-w-2xl items-center justify-center p-6">
        <div
          role="alert"
          aria-live="assertive"
          className="card-surface w-full border-rose-300 bg-rose-50/80 p-6 text-slate-900"
        >
          <div className="flex items-start gap-4">
            <div className="rounded-xl bg-rose-100 p-3 text-rose-800">
              <AlertTriangle className="h-6 w-6" aria-hidden="true" />
            </div>
            <div className="min-w-0 flex-1">
              <h1 className="text-lg font-extrabold text-slate-900">{fallbackTitle}</h1>
              <p className="mt-1 text-sm text-slate-700">
                {errorMessage || "An unexpected error prevented this view from loading."}
              </p>
              <div className="mt-4 flex flex-wrap gap-3">
                <button
                  type="button"
                  onClick={this.handleReset}
                  className="btn-primary"
                  aria-label="Try rendering the page again"
                >
                  <RefreshCw className="h-4 w-4" aria-hidden="true" />
                  <span>Try Again</span>
                </button>
                <button
                  type="button"
                  onClick={this.handleReload}
                  className="btn-secondary"
                  aria-label="Reload the application page"
                >
                  <span>Reload Page</span>
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    );
  }
}
