"use client";

import React, { useMemo } from "react";
import {
  Background,
  Controls,
  Edge,
  MarkerType,
  MiniMap,
  Node,
  Position,
  ReactFlow,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

export interface TwinNodeData {
  id: string;
  service_id: number;
  slug: string;
  name: string;
  service_type: string;
  status: string;
  is_lab_service: boolean;
  open_alerts: number;
  latest_metrics: {
    is_up: boolean | null;
    latency_ms: number | null;
    error_rate_pct: number | null;
    cpu_pct: number | null;
  };
}

export interface TwinEdgeData {
  id: string;
  source: string;
  target: string;
  dependency_type: string;
  source_of_truth: string;
  criticality: string;
}

const STATUS_COLOR: Record<string, string> = {
  healthy: "#10b981",
  degraded: "#f59e0b",
  down: "#f43f5e",
  unknown: "#64748b",
};

export function InfrastructureFlowGraph({
  nodesData,
  edgesData,
  impactedIds,
  dependencyFilter,
  onSelectNode,
}: {
  nodesData: TwinNodeData[];
  edgesData: TwinEdgeData[];
  impactedIds: Set<number>;
  dependencyFilter: string;
  onSelectNode: (node: TwinNodeData) => void;
}) {
  const nodes: Node[] = useMemo(() => {
    const tierX: Record<string, number> = {
      frontend: 40,
      api: 380,
      worker: 720,
      database: 1060,
    };
    const tierCounts: Record<string, number> = {};

    return nodesData.map((n) => {
      const idx = tierCounts[n.service_type] || 0;
      tierCounts[n.service_type] = idx + 1;
      const borderColor = impactedIds.has(n.service_id)
        ? "#f43f5e"
        : STATUS_COLOR[n.status] || "#64748b";

      return {
        id: n.id,
        position: { x: tierX[n.service_type] ?? 320, y: 70 + idx * 150 },
        sourcePosition: Position.Right,
        targetPosition: Position.Left,
        data: {
          label: (
            <div className="text-left min-w-[170px]">
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-white truncate">{n.name}</span>
                <span
                  className="h-2.5 w-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: borderColor }}
                />
              </div>
              <div className="mt-1 flex items-center justify-between text-[10px] text-slate-300">
                <span className="uppercase">{n.service_type}</span>
                <span>{n.status}</span>
              </div>
              <div className="mt-1 text-[10px] text-cyber-400">
                Latency:{" "}
                {n.latest_metrics.latency_ms !== null
                  ? `${n.latest_metrics.latency_ms.toFixed(1)} ms`
                  : "N/A"}
              </div>
            </div>
          ),
          raw: n,
        },
        style: {
          background: "rgba(10, 19, 44, 0.92)",
          border: `2px solid ${borderColor}`,
          borderRadius: "14px",
          padding: "10px 12px",
          boxShadow: impactedIds.has(n.service_id)
            ? "0 0 22px rgba(244, 63, 94, 0.45)"
            : "0 8px 20px rgba(2, 6, 23, 0.45)",
        },
      };
    });
  }, [nodesData, impactedIds]);

  const edges: Edge[] = useMemo(() => {
    return edgesData
      .filter((e) => dependencyFilter === "all" || e.dependency_type === dependencyFilter)
      .map((e) => {
        const isCritical = e.criticality === "critical";
        return {
          id: e.id,
          source: e.source,
          target: e.target,
          animated: true,
          label: `${e.dependency_type} (${e.source_of_truth})`,
          labelStyle: { fill: "#cbd5e1", fontSize: 10 },
          labelBgStyle: { fill: "#0b132b", fillOpacity: 0.85 },
          markerEnd: { type: MarkerType.ArrowClosed, color: isCritical ? "#f43f5e" : "#22d3ee" },
          style: {
            stroke: isCritical ? "#f43f5e" : "#22d3ee",
            strokeWidth: isCritical ? 2.4 : 1.8,
          },
        };
      });
  }, [edgesData, dependencyFilter]);

  return (
    <div className="h-[460px] w-full rounded-2xl overflow-hidden border border-white/10 bg-navy-950/90">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        colorMode="dark"
        fitView
        onNodeClick={(_, node) => {
          const raw = (node.data as { raw?: TwinNodeData })?.raw;
          if (raw) onSelectNode(raw);
        }}
      >
        <Background color="#1e293b" gap={22} />
        <Controls />
        <MiniMap
          nodeColor={(n) => {
            const raw = (n.data as { raw?: TwinNodeData })?.raw;
            return STATUS_COLOR[raw?.status || "unknown"] || "#64748b";
          }}
          style={{ background: "#060d1f" }}
        />
      </ReactFlow>
    </div>
  );
}
