import { useState, type ReactElement } from "react";
import { Bot, Cpu, Send, ShieldAlert, Sparkles } from "lucide-react";
import { api } from "../services/api";
import type {
  AirQualitySnapshot,
  LocationResult,
  RecommendationCard as RecommendationCardType,
  RoutinePreferences,
} from "../types";
import { RecommendationCard } from "../components/assistant/RecommendationCard";
import { StatusBadge } from "../components/common/StatusBadge";

/** Minimum trimmed character count required before sending a chat message. */
const MIN_MESSAGE_LENGTH = 2;

/** Maximum character length permitted in the chat input field. */
const MAX_MESSAGE_LENGTH = 1200;

/** Maximum number of recent non-welcome turns sent as conversation context. */
const MAX_CHAT_HISTORY_ENTRIES = 6;

/** Number of starter prompts surfaced as initial follow-up chips. */
const INITIAL_FOLLOW_UP_COUNT = 3;

/**
 * Props accepted by the `AssistantChatPage` component.
 */
export interface AssistantChatPageProps {
  location: LocationResult;
  snapshot: AirQualitySnapshot | null;
  preferences: RoutinePreferences;
  useDemoIfUnavailable: boolean;
}

/**
 * Individual message entry stored in the AI assistant conversation thread.
 */
interface ChatEntry {
  id: string;
  role: "user" | "assistant";
  content: string;
  cards?: RecommendationCardType[];
  uncertaintyNote?: string;
  generationMode?: "gemini_ai" | "rule_based_fallback";
  modelName?: string | null;
  followUps?: string[];
}

/** Pre-built starter prompts covering common Indian urban air-quality questions. */
const STARTER_PROMPTS: string[] = [
  "Is it a good time to go outside in my city?",
  "How can I improve my indoor air quality?",
  "What changes should my family make during winter smog?",
  "How can I reduce pollution from my daily commute?",
  "What does PM2.5 mean?",
  "Why is winter pollution worse?",
];

/**
 * Renders the HawaSaathi AI Companion conversational page grounded in the active
 * city's air-quality snapshot and household routine preferences.
 *
 * @param props - Active location, air-quality snapshot, user preferences, and demo fallback flag.
 * @returns The rendered AI assistant chat page element.
 */
export function AssistantChatPage({
  location,
  snapshot,
  preferences,
  useDemoIfUnavailable,
}: AssistantChatPageProps): ReactElement {
  const [messages, setMessages] = useState<ChatEntry[]>([
    {
      id: "welcome",
      role: "assistant",
      content: `Namaste! I am HawaSaathi, your air-quality and sustainability companion for ${location.name}. Ask me about outdoor timing, winter smog precautions, indoor air hygiene, PM2.5, or low-emission commuting.`,
      followUps: STARTER_PROMPTS.slice(0, INITIAL_FOLLOW_UP_COUNT),
    },
  ]);
  const [input, setInput] = useState<string>("");
  const [sending, setSending] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  /**
   * Sends a user prompt to the backend assistant endpoint and appends the grounded reply.
   *
   * @param text - Prompt text submitted from the input form or starter chip.
   * @returns A promise resolving once the assistant response or error is handled.
   */
  const sendMessage = async (text: string): Promise<void> => {
    const trimmed = text.trim();
    if (trimmed.length < MIN_MESSAGE_LENGTH || sending) return;

    const userMsg: ChatEntry = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
    };

    const nextHistory = [...messages, userMsg]
      .filter((m) => m.id !== "welcome")
      .slice(-MAX_CHAT_HISTORY_ENTRIES)
      .map((m) => ({ role: m.role, content: m.content }));

    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setSending(true);
    setError(null);

    try {
      const res = await api.sendChatMessage({
        message: trimmed,
        latitude: location.latitude,
        longitude: location.longitude,
        city_name: location.name,
        preferences,
        history: nextHistory,
        use_demo_if_unavailable: useDemoIfUnavailable,
      });

      setMessages((prev) => [
        ...prev,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: res.reply,
          cards: res.cards,
          uncertaintyNote: res.uncertainty_note,
          generationMode: res.generation_mode,
          modelName: res.model_name,
          followUps: res.suggested_follow_ups,
        },
      ]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reach HawaSaathi assistant.");
    } finally {
      setSending(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-extrabold text-slate-900">HawaSaathi AI Assistant</h1>
          <p className="text-sm text-slate-600">
            Grounded in {location.name}&apos;s latest air-quality context and your routine
            preferences.
          </p>
        </div>
        {snapshot && snapshot.indian_aqi !== null && (
          <StatusBadge
            category={`${location.name}: AQI ${snapshot.indian_aqi}`}
            tone={snapshot.category.badge_tone}
          />
        )}
      </div>

      {/* Starter Questions */}
      <section role="region" aria-label="Suggested starter questions" className="flex flex-wrap gap-2">
        {STARTER_PROMPTS.map((prompt) => (
          <button
            key={prompt}
            type="button"
            onClick={() => void sendMessage(prompt)}
            disabled={sending}
            className="rounded-full border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 transition hover:border-teal-400 hover:bg-teal-50 disabled:opacity-50"
          >
            {prompt}
          </button>
        ))}
      </section>

      {/* Chat Thread */}
      <section
        role="region"
        aria-labelledby="chat-thread-heading"
        className="card-surface flex flex-col p-5"
      >
        <h2 id="chat-thread-heading" className="sr-only">
          Assistant Conversation
        </h2>
        <div
          role="log"
          aria-live="polite"
          aria-relevant="additions text"
          aria-label="Conversation messages"
          className="max-h-[540px] space-y-5 overflow-y-auto pr-1"
        >
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex flex-col ${msg.role === "user" ? "items-end" : "items-start"}`}
            >
              <div
                className={`max-w-3xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === "user"
                    ? "bg-teal-700 text-white"
                    : "border border-slate-200 bg-slate-50/90 text-slate-800"
                }`}
              >
                <span className="sr-only">
                  {msg.role === "user" ? "You said: " : "HawaSaathi replied: "}
                </span>
                {msg.role === "assistant" && msg.generationMode && (
                  <div className="mb-2 flex items-center gap-1.5 text-[11px] font-semibold text-slate-600">
                    {msg.generationMode === "gemini_ai" ? (
                      <>
                        <Bot className="h-3.5 w-3.5 text-teal-700" aria-hidden="true" />
                        <span>Gemini AI ({msg.modelName})</span>
                      </>
                    ) : (
                      <>
                        <Cpu className="h-3.5 w-3.5 text-amber-700" aria-hidden="true" />
                        <span>Rule-Based Grounded Fallback</span>
                      </>
                    )}
                  </div>
                )}

                <p className="whitespace-pre-line">{msg.content}</p>

                {msg.cards && msg.cards.length > 0 && (
                  <div className="mt-3 space-y-3">
                    {msg.cards.map((card, i) => (
                      <RecommendationCard key={i} card={card} />
                    ))}
                  </div>
                )}

                {msg.uncertaintyNote && (
                  <p className="mt-3 flex items-start gap-1.5 border-t border-slate-200 pt-2 text-[11px] text-slate-600">
                    <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                    <span>{msg.uncertaintyNote}</span>
                  </p>
                )}

                {msg.followUps && msg.followUps.length > 0 && (
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {msg.followUps.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => void sendMessage(q)}
                        disabled={sending}
                        className="rounded-lg border border-teal-300 bg-white px-2.5 py-1 text-[11px] font-semibold text-teal-900 hover:bg-teal-50"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          ))}

          {sending && (
            <div
              role="status"
              aria-live="polite"
              className="inline-flex items-center gap-2 rounded-xl bg-slate-100 px-3.5 py-2 text-xs font-semibold text-slate-700"
            >
              <Sparkles className="h-3.5 w-3.5 animate-pulse text-teal-700" aria-hidden="true" />
              <span>Analyzing {location.name} air-quality context...</span>
            </div>
          )}
        </div>

        {error && (
          <p
            className="mt-3 rounded-xl bg-rose-50 px-3 py-2 text-xs text-rose-800"
            role="alert"
            aria-live="assertive"
          >
            {error}
          </p>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void sendMessage(input);
          }}
          className="mt-4 flex gap-2 border-t border-slate-100 pt-4"
        >
          <label htmlFor="assistant-chat-input" className="sr-only">
            Ask HawaSaathi about air quality
          </label>
          <input
            id="assistant-chat-input"
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={`Ask about ${location.name}'s air quality, indoor air, or commutes...`}
            maxLength={MAX_MESSAGE_LENGTH}
            className="flex-1 rounded-xl border border-slate-200 bg-slate-50 px-4 py-2.5 text-sm text-slate-900 placeholder:text-slate-500 focus:border-teal-600 focus:bg-white"
          />
          <button
            type="submit"
            disabled={sending || input.trim().length < MIN_MESSAGE_LENGTH}
            className="btn-primary"
            aria-label="Send message to HawaSaathi AI assistant"
          >
            <Send className="h-4 w-4" aria-hidden="true" />
            <span>Send</span>
          </button>
        </form>
      </section>
    </div>
  );
}
