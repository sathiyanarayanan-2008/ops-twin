"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { Box, Expand, GitBranch, Minimize2, Network, RefreshCw } from "lucide-react";
import { apiFetch } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useProjectWebSocket } from "@/lib/ws";
import {
  InfrastructureFlowGraph,
  TwinEdgeData,
  TwinNodeData,
} from "@/components/twin/InfrastructureFlowGraph";
import { Infrastructure3DScene } from "@/components/twin/Infrastructure3DScene";
import {
  ErrorBanner,
  formatMetric,
  LiquidGlassCard,
  SkeletonCard,
  StatusBadge,
} from "@/components/ui/Primitives";

interface PropagationResult {
  origin_service_ids: number[];
  impacted_services: Array<{
    service_id: number;
    slug: string;
    name: string;
    hop_distance: number;
    impact_level: string;
    reason: string;
  }>;
}

interface TwinResponse {
  nodes: TwinNodeData[];
  edges: TwinEdgeData[];
  propagation_summary: PropagationResult;
}

export default function DigitalTwinPage() {
  const { activeProject } = useAuth();
  const [graph, setGraph] = useState<TwinResponse | null>(null);
  const [viewMode, setViewMode] = useState<"2d" | "3d">("2d");
  const [depFilter, setDepFilter] = useState<string>("all");
  const [selectedNode, setSelectedNode] = useState<TwinNodeData | null>(null);
  const [simulatedOriginId, setSimulatedOriginId] = useState<number | null>(null);
  const [propagation, setPropagation] = useState<PropagationResult | null>(null);
  const [fullscreen, setFullscreen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadGraph = useCallback(async () => {
    if (!activeProject) return;
    try {
      setError(null);
      const data = await apiFetch<TwinResponse>(
        `/api/v1/twin/projects/${activeProject.id}/graph`
      );
      setGraph(data);
      if (!simulatedOriginId) {
        setPropagation(data.propagation_summary);
      }
      if (!selectedNode && data.nodes.length > 0) {
        setSelectedNode(data.nodes[0]);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load digital twin graph");
    } finally {
      setLoading(false);
    }
  }, [activeProject, simulatedOriginId, selectedNode]);

  useEffect(() => {
    void loadGraph();
  }, [loadGraph]);

  useProjectWebSocket(activeProject?.id, () => {
    void loadGraph();
  });

  const handleSimulatePropagation = async (originId: number | null) => {
    if (!activeProject) return;
    setSimulatedOriginId(originId);
    try {
      const query = originId ? `?origin_service_id=${originId}` : "";
      const res = await apiFetch<PropagationResult>(
        `/api/v1/twin/projects/${activeProject.id}/propagate${query}`
      );
      setPropagation(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Propagation query failed");
    }
  };

  const impactedIds = useMemo(() => {
    return new Set((propagation?.impacted_services || []).map((s) => s.service_id));
  }, [propagation]);

  if (loading) return <SkeletonCard lines={8} />;

  return (
    <div className={`space-y-5 ${fullscreen ? "fixed inset-0 z-50 bg-navy-950 p-6 overflow-y-auto" : ""}`}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <Network className="h-6 w-6 text-cyber-400" />
            Infrastructure Digital Twin
          </h1>
          <p className="text-sm text-slate-400">
            Configuration-derived dependency graph with live health & failure blast-radius analysis.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="inline-flex rounded-xl border border-white/15 bg-white/5 p-1">
            <button
              onClick={() => setViewMode("2d")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                viewMode === "2d" ? "bg-electric-600 text-white" : "text-slate-300"
              }`}
            >
              <GitBranch className="h-3.5 w-3.5" /> 2D Topology
            </button>
            <button
              onClick={() => setViewMode("3d")}
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold ${
                viewMode === "3d" ? "bg-aurora-600 text-white" : "text-slate-300"
              }`}
            >
              <Box className="h-3.5 w-3.5" /> 3D Twin
            </button>
          </div>

          <select
            aria-label="Dependency filter"
            value={depFilter}
            onChange={(e) => setDepFilter(e.target.value)}
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          >
            <option value="all">All Dependencies</option>
            <option value="http">HTTP Calls</option>
            <option value="sql_http">SQL / Data Calls</option>
          </select>

          <select
            aria-label="Blast radius origin"
            value={simulatedOriginId ?? ""}
            onChange={(e) =>
              void handleSimulatePropagation(e.target.value ? Number(e.target.value) : null)
            }
            className="rounded-xl border border-white/15 bg-navy-900 px-3 py-2 text-xs text-white"
          >
            <option value="">Live Fault Propagation</option>
            {(graph?.nodes || []).map((n) => (
              <option key={n.id} value={n.service_id}>
                What-if failure: {n.name}
              </option>
            ))}
          </select>

          <button
            onClick={() => void loadGraph()}
            className="rounded-xl border border-white/15 p-2 hover:bg-white/10"
            title="Refresh graph"
          >
            <RefreshCw className="h-4 w-4" />
          </button>
          <button
            onClick={() => setFullscreen((f) => !f)}
            className="rounded-xl border border-white/15 p-2 hover:bg-white/10"
            title="Toggle fullscreen"
          >
            {fullscreen ? <Minimize2 className="h-4 w-4" /> : <Expand className="h-4 w-4" />}
          </button>
        </div>
      </div>

      {error && <ErrorBanner message={error} onRetry={loadGraph} />}

      <div className="grid gap-5 lg:grid-cols-3">
        <div className="lg:col-span-2">
          {viewMode === "2d" ? (
            <InfrastructureFlowGraph
              nodesData={graph?.nodes || []}
              edgesData={graph?.edges || []}
              impactedIds={impactedIds}
              dependencyFilter={depFilter}
              onSelectNode={(n) => setSelectedNode(n)}
            />
          ) : (
            <Infrastructure3DScene
              nodesData={graph?.nodes || []}
              edgesData={graph?.edges || []}
              impactedIds={impactedIds}
            />
          )}
        </div>

        <div className="space-y-4">
          <LiquidGlassCard>
            <h2 className="text-sm font-semibold mb-3">Selected Service Inspector</h2>
            {selectedNode ? (
              <div className="space-y-2.5 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-sm">{selectedNode.name}</span>
                  <StatusBadge value={selectedNode.status} />
                </div>
                <div className="text-slate-400">
                  Slug: <code className="text-cyber-400">{selectedNode.slug}</code> • Type:{" "}
                  {selectedNode.service_type}
                </div>
                <div className="grid grid-cols-2 gap-2 pt-2 border-t border-white/10">
                  <div>
                    <div className="text-slate-400">Latency</div>
                    <div className="font-semibold">
                      {formatMetric(selectedNode.latest_metrics.latency_ms, " ms")}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">Error Rate</div>
                    <div className="font-semibold">
                      {formatMetric(selectedNode.latest_metrics.error_rate_pct, "%")}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">CPU</div>
                    <div className="font-semibold">
                      {formatMetric(selectedNode.latest_metrics.cpu_pct, "%")}
                    </div>
                  </div>
                  <div>
                    <div className="text-slate-400">Open Alerts</div>
                    <div className="font-semibold">{selectedNode.open_alerts}</div>
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-slate-400">Click any node in the graph to inspect details.</p>
            )}
          </LiquidGlassCard>

          <LiquidGlassCard>
            <h2 className="text-sm font-semibold mb-2">Failure Propagation Blast Radius</h2>
            {!propagation?.impacted_services.length ? (
              <p className="text-xs text-emerald-400">
                No active failure propagation detected. Select a node in &quot;What-if failure&quot; to test upstream impact.
              </p>
            ) : (
              <div className="space-y-2 max-h-56 overflow-y-auto">
                {propagation.impacted_services.map((item) => (
                  <div
                    key={item.service_id}
                    className="rounded-xl border border-rose-500/25 bg-rose-500/10 p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span>{item.name}</span>
                      <span className="text-[10px] uppercase text-rose-300">
                        Hop {item.hop_distance} ({item.impact_level})
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-300 mt-0.5">{item.reason}</div>
                  </div>
                ))}
              </div>
            )}
          </LiquidGlassCard>
        </div>
      </div>
    </div>
  );
}
