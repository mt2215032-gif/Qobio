"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { ResponseView, type OptionChoice } from "@/components/assistant/response-view";
import { Button } from "@/components/ui/button";
import { CubeMark } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Loading, Notice } from "@/components/ui/feedback";
import { api, ApiError } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useApi } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type { AssistantReply, Capabilities, Conversation, ConversationDetail, Message, Page, Workspace } from "@/lib/types";

const EXAMPLES: MessageKey[] = ["assistant.ex1", "assistant.ex2", "assistant.ex3", "assistant.ex4", "assistant.ex5", "assistant.ex6"];

export default function AssistantPage() {
  return (
    <Suspense fallback={<Loading />}>
      <Assistant />
    </Suspense>
  );
}

function Assistant() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const params = useSearchParams();
  const conversationId = params.get("c");
  const prefill = params.get("q");

  const list = useApi<Page<Conversation>>("/assistant/conversations?limit=50");
  const caps = useApi<Capabilities>("/assistant/capabilities");
  const workspaces = useApi<Workspace[]>("/business/workspaces");
  const [messages, setMessages] = useState<Message[]>([]);
  const [loadingConv, setLoadingConv] = useState(false);
  const [convError, setConvError] = useState<ApiError>();
  const [text, setText] = useState(prefill ?? "");
  const [workspaceId, setWorkspaceId] = useState("");
  const [sending, setSending] = useState(false);
  const [sendError, setSendError] = useState<ApiError>();
  const bottom = useRef<HTMLDivElement>(null);
  const input = useRef<HTMLTextAreaElement>(null);
  // Set when this page itself created the conversation, so we don't reload it.
  const justCreated = useRef<string | null>(null);

  useEffect(() => {
    if (!conversationId) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- clear the thread when the URL leaves a conversation
      setMessages([]);
      return;
    }
    if (justCreated.current === conversationId) return;
    let cancelled = false;
    setLoadingConv(true);
    setConvError(undefined);
    api<ConversationDetail>(`/assistant/conversations/${conversationId}`)
      .then((c) => {
        if (cancelled) return;
        setMessages(c.messages);
        setWorkspaceId(c.workspace_id ?? "");
      })
      .catch((err: ApiError) => !cancelled && setConvError(err))
      .finally(() => !cancelled && setLoadingConv(false));
    return () => {
      cancelled = true;
    };
  }, [conversationId]);

  useEffect(() => {
    bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" });
  }, [messages.length, sending]);

  const send = useCallback(
    async (message: string, extra: { role_key?: string; workspace_id?: string } = {}) => {
      const body = message.trim();
      if (!body || sending) return;
      setSending(true);
      setSendError(undefined);
      const optimistic: Message = { id: `tmp-${Date.now()}`, role: "user", content: body, payload: null, created_at: new Date().toISOString() };
      setMessages((m) => [...m, optimistic]);
      setText("");
      try {
        const reply = await api<AssistantReply>("/assistant/messages", {
          method: "POST",
          body: {
            message: body,
            locale,
            conversation_id: conversationId ?? undefined,
            workspace_id: extra.workspace_id ?? (workspaceId || undefined),
            role_key: extra.role_key,
          },
        });
        setMessages((m) => [...m.filter((x) => x.id !== optimistic.id), reply.user_message, reply.assistant_message]);
        if (reply.conversation.id !== conversationId) {
          justCreated.current = reply.conversation.id;
          router.replace(`/assistant?c=${reply.conversation.id}`, { scroll: false });
        }
        void list.reload();
      } catch (err) {
        setMessages((m) => m.filter((x) => x.id !== optimistic.id));
        setText(body);
        setSendError(err instanceof ApiError ? err : new ApiError(0, "unknown", String(err)));
      } finally {
        setSending(false);
        input.current?.focus();
      }
    },
    [sending, locale, conversationId, workspaceId, router, list],
  );

  const choose = (choice: OptionChoice) => {
    const lastUser = [...messages].reverse().find((m) => m.role === "user")?.content ?? choice.label;
    if (choice.workspace_id) {
      setWorkspaceId(choice.workspace_id);
      void send(lastUser, { workspace_id: choice.workspace_id });
    } else if (choice.role_key) void send(lastUser, { role_key: choice.role_key });
    else void send(choice.prompt ?? choice.label);
  };

  const provider = caps.data?.ai_provider;

  return (
    <div className="grid gap-6 lg:grid-cols-[260px_minmax(0,1fr)]">
      <aside className="order-2 lg:order-1" aria-label={t("assistant.history")}>
        <div className="mb-3 flex items-center justify-between gap-2">
          <h2 className="text-lg text-ink">{t("assistant.history")}</h2>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              justCreated.current = null;
              router.push("/assistant");
              input.current?.focus();
            }}
          >
            {t("assistant.new")}
          </Button>
        </div>
        {list.error && <ErrorNotice error={list.error} onRetry={list.reload} />}
        {list.data && list.data.items.length === 0 && <p className="text-sm text-ink-muted">{t("assistant.history_empty")}</p>}
        <ul className="space-y-1">
          {list.data?.items.map((c) => (
            <li key={c.id}>
              <button
                type="button"
                onClick={() => {
                  justCreated.current = null;
                  router.push(`/assistant?c=${c.id}`);
                }}
                aria-current={c.id === conversationId ? "page" : undefined}
                className={`w-full rounded-lg px-3 py-2 text-start text-sm transition-colors ${
                  c.id === conversationId ? "bg-primary-wash text-primary" : "text-ink-soft hover:bg-sunken"
                }`}
              >
                <span className="line-clamp-1">{c.title}</span>
                <span className="text-xs text-ink-muted">{fmtDate(c.updated_at, locale, true)}</span>
              </button>
            </li>
          ))}
        </ul>
        {list.data && list.data.items.length > 0 && (
          <div className="mt-4 border-t border-line pt-3">
            <ConfirmButton
              label={t("assistant.delete_all")}
              confirmText={t("common.confirm_delete")}
              onConfirm={async () => {
                await api("/assistant/conversations", { method: "DELETE" });
                setMessages([]);
                router.push("/assistant");
                await list.reload();
              }}
            />
          </div>
        )}
      </aside>

      <section className="order-1 flex min-h-[70dvh] flex-col rounded-[var(--radius-card)] border border-line bg-raised shadow-[var(--shadow-card)] lg:order-2" aria-label={t("assistant.title")}>
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-4 py-3">
          <h1 className="text-xl text-ink">{t("assistant.title")}</h1>
          {workspaces.data && workspaces.data.length > 0 && (
            <label className="ms-auto flex items-center gap-2 text-sm text-ink-muted">
              {t("assistant.workspace")}
              <select value={workspaceId} onChange={(e) => setWorkspaceId(e.target.value)} className="rounded-md border border-line-strong bg-raised px-2 py-1 text-ink">
                <option value="">{t("assistant.workspace_auto")}</option>
                {workspaces.data.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {conversationId && (
            <ConfirmButton
              label={t("assistant.delete_conv")}
              confirmText={t("common.confirm_delete")}
              onConfirm={async () => {
                await api(`/assistant/conversations/${conversationId}`, { method: "DELETE" });
                router.push("/assistant");
                await list.reload();
              }}
            />
          )}
        </div>

        {provider && !provider.available && <Notice className="mx-4 mt-3">{t("assistant.ai_off")}</Notice>}
        {provider?.provider === "mock" && (
          <Notice tone="warn" className="mx-4 mt-3">
            {t("assistant.ai_mock")}
          </Notice>
        )}

        <div className="flex-1 space-y-6 overflow-y-auto px-4 py-5" aria-live="polite" aria-busy={sending}>
          {loadingConv && <Loading />}
          {convError && <ErrorNotice error={convError} />}
          {!loadingConv && !convError && messages.length === 0 && (
            <div className="mx-auto flex max-w-xl flex-col items-center py-8 text-center">
              <CubeMark className="size-12" />
              <h2 className="mt-4 text-2xl text-ink">{t("assistant.empty_title")}</h2>
              <p className="mt-1 text-ink-muted">{t("assistant.empty_lead")}</p>
              <div className="mt-6 flex flex-wrap justify-center gap-2">
                {EXAMPLES.map((key) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => send(t(key))}
                    className="rounded-full border border-line-strong bg-surface px-4 py-2 text-sm text-ink-soft hover:border-primary hover:text-primary"
                  >
                    {t(key)}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((m) =>
            m.role === "user" ? (
              <div key={m.id} className="flex justify-end">
                <div className="max-w-[85%] rounded-2xl rounded-ee-sm bg-ink px-4 py-2.5 text-surface">
                  <span className="sr-only">{t("assistant.you")}: </span>
                  {m.content}
                </div>
              </div>
            ) : (
              <article key={m.id} className="flex gap-3">
                <CubeMark className="mt-1 size-7 shrink-0" />
                <div className="min-w-0 flex-1">
                  <span className="sr-only">{t("assistant.qubico")}: </span>
                  {m.payload ? <ResponseView response={m.payload} onChoose={choose} disabled={sending} /> : <p>{m.content}</p>}
                </div>
              </article>
            ),
          )}
          {sending && (
            <div className="flex items-center gap-3 text-sm text-ink-muted" role="status">
              <CubeMark className="size-7 animate-pulse" />
              {t("assistant.sending")}
            </div>
          )}
          <div ref={bottom} />
        </div>

        <form
          className="border-t border-line p-3"
          onSubmit={(e) => {
            e.preventDefault();
            void send(text);
          }}
        >
          {sendError && <ErrorNotice error={sendError} className="mb-2" />}
          <div className="flex items-end gap-2">
            <label htmlFor="assistant-input" className="sr-only">
              {t("assistant.placeholder")}
            </label>
            <textarea
              id="assistant-input"
              ref={input}
              rows={2}
              maxLength={2000}
              value={text}
              onChange={(e) => setText(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) {
                  e.preventDefault();
                  void send(text);
                }
              }}
              placeholder={t("assistant.placeholder")}
              className="min-h-12 flex-1 resize-none rounded-xl border border-line-strong bg-surface px-3.5 py-2.5 text-ink focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/25"
            />
            <Button type="submit" pending={sending} disabled={!text.trim()} className="h-12 px-5">
              {t("assistant.send")}
            </Button>
          </div>
        </form>
      </section>
    </div>
  );
}
