"use client";

import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { type ReactNode, Suspense, useEffect, useState } from "react";
import { CustomersView } from "@/components/business/customers";
import { DataTab } from "@/components/business/data";
import { ForecastView } from "@/components/business/forecast";
import { OverviewView } from "@/components/business/overview";
import { PairsView } from "@/components/business/pairs";
import { Recommendations } from "@/components/business/recommendations";
import { ReorderPanel } from "@/components/business/reorder";
import { ScenarioPanel, ScenarioView } from "@/components/business/scenario";
import { Button } from "@/components/ui/button";
import { Card, CardHeader, EmptyState, PageHeader } from "@/components/ui/card";
import { ConfirmButton, ErrorNotice, Loading } from "@/components/ui/feedback";
import { UrlTabs } from "@/components/ui/tabs";
import { api, ApiError } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import { useAction, useApi } from "@/lib/hooks";
import { useI18n } from "@/lib/i18n";
import type { MessageKey } from "@/lib/i18n/en";
import type {
  AnalysisRun,
  AnalysisSummary,
  AssociationsResult,
  CustomersResult,
  Dataset,
  ForecastResult,
  OverviewResult,
  Page,
  Recommendation,
  ReorderResult,
  ScenarioResult,
  Workspace,
} from "@/lib/types";

const TABS = ["data", "analysis", "customers", "pairs", "forecast", "scenarios", "reorder"] as const;
type Tab = (typeof TABS)[number];
type Kind = AnalysisRun["kind"];
const TAB_FOR: Record<Kind, Tab> = {
  overview: "analysis",
  forecast: "forecast",
  scenario: "scenarios",
  customers: "customers",
  associations: "pairs",
  reorder: "reorder",
};

export default function WorkspacePage() {
  return (
    <Suspense fallback={<Loading />}>
      <WorkspaceView />
    </Suspense>
  );
}

/** Latest run of `kind` for the dataset, or the run named in `?run=`. */
function useRun<R>(wsId: string, datasetId: string | undefined, kind: Kind, runId: string | null) {
  const [run, setRun] = useState<AnalysisRun<R> | null>();
  const [error, setError] = useState<ApiError>();
  useEffect(() => {
    if (!datasetId && !runId) return;
    let cancelled = false;
    (async () => {
      try {
        let id = runId;
        if (!id) {
          const page = await api<Page<AnalysisSummary>>(`/business/workspaces/${wsId}/analyses?kind=${kind}&limit=50`);
          id = page.items.find((r) => r.dataset_id === datasetId && r.status !== "failed")?.id ?? null;
        }
        const detail = id ? await api<AnalysisRun<R>>(`/business/analyses/${id}`) : null;
        if (!cancelled) {
          setRun(detail && detail.kind === kind ? detail : null);
          setError(undefined);
        }
      } catch (err) {
        if (!cancelled) setError(err as ApiError);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [wsId, datasetId, kind, runId]);
  return { run, setRun, error, loading: run === undefined && !error };
}

function WorkspaceView() {
  const { t, locale } = useI18n();
  const router = useRouter();
  const { ws: wsId } = useParams<{ ws: string }>();
  const params = useSearchParams();
  const requested = params.get("tab");
  const tab: Tab = (TABS as readonly string[]).includes(requested ?? "") ? (requested as Tab) : "analysis";
  const runId = params.get("run");

  const ws = useApi<Workspace>(`/business/workspaces/${wsId}`);
  const datasets = useApi<Dataset[]>(`/business/workspaces/${wsId}/datasets`);
  const ready = (datasets.data ?? []).filter((d) => d.status === "ready");
  const requestedDs = params.get("ds");
  const dataset = ready.find((d) => d.id === requestedDs) ?? ready[0];

  if (ws.loading || datasets.loading) return <Loading />;
  if (ws.error) return <ErrorNotice error={ws.error} onRetry={ws.reload} />;
  if (!ws.data) return null;
  const w = ws.data;
  const effectiveTab: Tab = !datasets.data?.length ? "data" : tab;

  const setDataset = (id: string) => {
    const next = new URLSearchParams(params.toString());
    next.set("ds", id);
    next.delete("run");
    router.replace(`/business/${wsId}?${next.toString()}`);
  };

  return (
    <>
      <nav className="mb-2 text-sm">
        <Link href="/business" className="text-ink-muted hover:text-primary">
          ← {t("biz.title")}
        </Link>
      </nav>
      <PageHeader
        title={w.name}
        lead={`${t(`biz.ind_${w.industry}` as MessageKey)} · ${w.currency} · ${t(`biz.ws_role_${w.role}` as MessageKey)}`}
        action={
          w.role === "owner" && (
            <ConfirmButton
              label={t("biz.delete_ws")}
              confirmText={t("biz.ws_delete_confirm")}
              onConfirm={async () => {
                await api(`/business/workspaces/${wsId}`, { method: "DELETE" });
                router.push("/business");
              }}
            />
          )
        }
      />
      <UrlTabs
        label={w.name}
        current={effectiveTab}
        tabs={[
          { key: "data", label: t("biz.tab_data") },
          { key: "analysis", label: t("biz.tab_analysis") },
          { key: "customers", label: t("biz.tab_customers") },
          { key: "pairs", label: t("biz.tab_pairs") },
          { key: "forecast", label: t("biz.tab_forecast") },
          { key: "scenarios", label: t("biz.tab_scenarios") },
          { key: "reorder", label: t("biz.tab_reorder") },
        ]}
      />
      {datasets.error && <ErrorNotice error={datasets.error} onRetry={datasets.reload} className="mb-4" />}
      {effectiveTab === "data" ? (
        <DataTab ws={w} datasets={datasets.data ?? []} onChanged={datasets.reload} />
      ) : !dataset ? (
        <EmptyState
          title={t("biz.need_ready")}
          action={
            <Link href={`/business/${wsId}?tab=data`} className="text-sm font-medium text-primary hover:underline">
              {t("biz.tab_data")}
            </Link>
          }
        />
      ) : (
        <>
          {ready.length > 1 && (
            <label className="mb-4 flex items-center gap-2 text-sm text-ink-muted">
              {t("biz.choose_dataset")}
              <select value={dataset.id} onChange={(e) => setDataset(e.target.value)} className="rounded-md border border-line-strong bg-raised px-2 py-1 text-ink">
                {ready.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_filename} · {fmtDate(d.created_at, locale)}
                  </option>
                ))}
              </select>
            </label>
          )}
          {effectiveTab === "analysis" && <AnalysisTab key={`${dataset.id}-${runId}`} ws={w} dataset={dataset} runId={runId} />}
          {effectiveTab === "forecast" && <ForecastTab key={`${dataset.id}-${runId}`} ws={w} dataset={dataset} runId={runId} />}
          {effectiveTab === "scenarios" && <ScenariosTab key={`${dataset.id}-${runId}`} ws={w} dataset={dataset} runId={runId} />}
          {effectiveTab === "customers" && (
            <RunTab<CustomersResult>
              key={`${dataset.id}-${runId}`}
              ws={w}
              dataset={dataset}
              runId={runId}
              kind="customers"
              path="customers"
              lead={t("cu.lead")}
              label={t("cu.run")}
              render={(r) => <CustomersView result={r} />}
            />
          )}
          {effectiveTab === "pairs" && (
            <RunTab<AssociationsResult>
              key={`${dataset.id}-${runId}`}
              ws={w}
              dataset={dataset}
              runId={runId}
              kind="associations"
              path="associations"
              lead={t("pa.lead")}
              label={t("pa.run")}
              render={(r) => <PairsView result={r} />}
            />
          )}
          {effectiveTab === "reorder" && <ReorderTab key={`${dataset.id}-${runId}`} ws={w} dataset={dataset} runId={runId} />}
        </>
      )}
    </>
  );
}

function RunBar({ label, pending, onRun, run, readOnly, dataset }: { label: string; pending: boolean; onRun: () => void; run?: AnalysisRun | null; readOnly: boolean; dataset: Dataset }) {
  const { t, locale } = useI18n();
  return (
    <div className="mb-5 flex flex-wrap items-center gap-3">
      {!readOnly && (
        <Button pending={pending} pendingLabel={t("biz.running")} onClick={onRun}>
          {label}
        </Button>
      )}
      {run && <p className="text-sm text-ink-muted">{t("biz.showing", { file: dataset.original_filename, date: fmtDate(run.created_at, locale, true) })}</p>}
    </div>
  );
}

function AnalysisTab({ ws, dataset, runId }: { ws: Workspace; dataset: Dataset; runId: string | null }) {
  const { t } = useI18n();
  const { run, setRun, error, loading } = useRun<OverviewResult>(ws.id, dataset.id, "overview", runId);
  const recs = useApi<Recommendation[]>(`/business/workspaces/${ws.id}/recommendations`);
  const history = useApi<Page<AnalysisSummary>>(`/business/workspaces/${ws.id}/analyses?limit=20`);
  const go = useAction(() => api<AnalysisRun<OverviewResult>>(`/business/datasets/${dataset.id}/analyses/overview`, { method: "POST" }));
  const readOnly = ws.role === "viewer";
  const forRun = (recs.data ?? []).filter((r) => r.analysis_run_id === run?.id);

  return (
    <div className="grid gap-5 xl:grid-cols-[minmax(0,1fr)_300px]">
      <div className="min-w-0">
        <RunBar
          label={t("biz.run_overview")}
          dataset={dataset}
          run={run}
          readOnly={readOnly}
          pending={go.pending}
          onRun={async () => {
            const r = await go.run();
            if (r) {
              setRun(r);
              await Promise.all([recs.reload(), history.reload()]);
            }
          }}
        />
        <ErrorNotice error={go.error ?? error} className="mb-4" />
        {loading ? <Loading /> : run ? <OverviewView result={run.result} /> : <EmptyState title={t("biz.history_empty")} body={t("biz.recs_empty")} />}
      </div>
      <aside className="space-y-5">
        {run && (
          <Recommendations
            items={forRun}
            readOnly={readOnly}
            onChange={(r) => recs.setData((recs.data ?? []).map((x) => (x.id === r.id ? r : x)))}
          />
        )}
        <History ws={ws} history={history} onCleared={() => setRun(null)} />
      </aside>
    </div>
  );
}

function History({ ws, history, onCleared }: { ws: Workspace; history: ReturnType<typeof useApi<Page<AnalysisSummary>>>; onCleared: () => void }) {
  const { t, locale } = useI18n();
  const items = history.data?.items ?? [];
  return (
    <Card>
      <CardHeader title={t("biz.history")} level={3} />
      <ErrorNotice error={history.error} onRetry={history.reload} />
      {items.length === 0 ? (
        <p className="text-sm text-ink-muted">{t("biz.history_empty")}</p>
      ) : (
        <ul className="space-y-1 text-sm">
          {items.map((r) => (
            <li key={r.id}>
              <Link
                href={`/business/${ws.id}?tab=${TAB_FOR[r.kind]}&ds=${r.dataset_id}&run=${r.id}`}
                className="flex justify-between gap-2 rounded px-2 py-1 text-ink-soft hover:bg-sunken hover:text-primary"
              >
                <span>{t(`biz.kind_${r.kind}` as MessageKey)}</span>
                <span className="num text-xs text-ink-muted">{fmtDate(r.created_at, locale, true)}</span>
              </Link>
            </li>
          ))}
        </ul>
      )}
      {ws.role === "owner" && items.length > 0 && (
        <div className="mt-3 border-t border-line pt-3">
          <ConfirmButton
            label={t("biz.history_clear")}
            confirmText={t("common.confirm_delete")}
            onConfirm={async () => {
              await api(`/business/workspaces/${ws.id}/analyses`, { method: "DELETE" });
              onCleared();
              await history.reload();
            }}
          />
        </div>
      )}
    </Card>
  );
}

function ForecastTab({ ws, dataset, runId }: { ws: Workspace; dataset: Dataset; runId: string | null }) {
  const { t } = useI18n();
  const { run, setRun, error, loading } = useRun<ForecastResult>(ws.id, dataset.id, "forecast", runId);
  const go = useAction(() => api<AnalysisRun<ForecastResult>>(`/business/datasets/${dataset.id}/analyses/forecast`, { method: "POST" }));
  return (
    <>
      <p className="mb-4 max-w-3xl text-ink-soft">{t("biz.fc_lead")}</p>
      <RunBar
        label={t("biz.run_forecast")}
        dataset={dataset}
        run={run}
        readOnly={ws.role === "viewer"}
        pending={go.pending}
        onRun={async () => {
          const r = await go.run();
          if (r) setRun(r);
        }}
      />
      <ErrorNotice error={go.error ?? error} className="mb-4" />
      {loading ? <Loading /> : run ? <ForecastView result={run.result} /> : <EmptyState title={t("biz.history_empty")} />}
    </>
  );
}

function ScenariosTab({ ws, dataset, runId }: { ws: Workspace; dataset: Dataset; runId: string | null }) {
  const scenario = useRun<ScenarioResult>(ws.id, dataset.id, "scenario", runId);
  const overview = useRun<OverviewResult>(ws.id, dataset.id, "overview", null);
  if (scenario.loading || overview.loading) return <Loading />;
  const products = overview.run?.result.status === "ok" ? (overview.run.result.products?.top.map((p) => p.name) ?? []) : [];
  if (ws.role === "viewer") return scenario.run ? <ScenarioPanelReadOnly run={scenario.run} /> : null;
  return <ScenarioPanel key={`${dataset.id}-${scenario.run?.id ?? "new"}`} datasetId={dataset.id} products={products} initial={scenario.run ?? undefined} />;
}

function ScenarioPanelReadOnly({ run }: { run: AnalysisRun<ScenarioResult> }) {
  return <ScenarioView result={run.result} />;
}

/** A tab for an analysis that takes no parameters: lead text, run button, latest result. */
function RunTab<R>({
  ws,
  dataset,
  runId,
  kind,
  path,
  lead,
  label,
  render,
}: {
  ws: Workspace;
  dataset: Dataset;
  runId: string | null;
  kind: Kind;
  path: string;
  lead: string;
  label: string;
  render: (result: R) => ReactNode;
}) {
  const { t } = useI18n();
  const { run, setRun, error, loading } = useRun<R>(ws.id, dataset.id, kind, runId);
  const go = useAction(() => api<AnalysisRun<R>>(`/business/datasets/${dataset.id}/analyses/${path}`, { method: "POST" }));
  return (
    <>
      <p className="mb-4 max-w-3xl text-ink-soft">{lead}</p>
      <RunBar
        label={label}
        dataset={dataset}
        run={run}
        readOnly={ws.role === "viewer"}
        pending={go.pending}
        onRun={async () => {
          const r = await go.run();
          if (r) setRun(r);
        }}
      />
      <ErrorNotice error={go.error ?? error} className="mb-4" />
      {loading ? <Loading /> : run ? render(run.result) : <EmptyState title={t("biz.history_empty")} />}
    </>
  );
}

function ReorderTab({ ws, dataset, runId }: { ws: Workspace; dataset: Dataset; runId: string | null }) {
  const { run, error, loading } = useRun<ReorderResult>(ws.id, dataset.id, "reorder", runId);
  if (loading) return <Loading />;
  return (
    <>
      <ErrorNotice error={error} className="mb-4" />
      <ReorderPanel key={run?.id ?? "new"} datasetId={dataset.id} currency={ws.currency} initial={run ?? undefined} readOnly={ws.role === "viewer"} />
    </>
  );
}
