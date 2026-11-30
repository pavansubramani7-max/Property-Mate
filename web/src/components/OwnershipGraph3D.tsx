"use client";

import React, { useMemo, useState } from "react";
import { Canvas } from "@react-three/fiber";
import { Line, OrbitControls, Text } from "@react-three/drei";
import type { GraphEdge, GraphNode } from "@/lib/types";

const CATEGORY_COLOR: Record<string, string> = {
  Property: "#D4AF37",
  Document: "#38BDF8",
  Person: "#10B981",
  Seller: "#F59E0B",
  Buyer: "#34D399",
  SurveyNumber: "#14B8A6",
  Mortgage: "#EF4444",
  Discrepancy: "#DC2626",
  Event: "#A855F7",
};

function layoutNodes(nodes: GraphNode[]) {
  const coords = new Map<string, [number, number, number]>();
  const total = Math.max(1, nodes.length);
  nodes.forEach((n, idx) => {
    if (idx === 0 || n.category === "Property") {
      coords.set(n.id, [0, 0, 0]);
      return;
    }
    const ring = idx <= 8 ? 2.1 : 3.45;
    const phi = Math.acos(1 - (2 * idx) / total);
    const theta = Math.PI * (1 + Math.sqrt(5)) * idx;
    coords.set(n.id, [
      ring * Math.sin(phi) * Math.cos(theta),
      ring * Math.cos(phi) * 0.72,
      ring * Math.sin(phi) * Math.sin(theta),
    ]);
  });
  return coords;
}

export default function OwnershipGraph3D({
  nodes,
  edges,
  isLight = false,
}: {
  nodes: GraphNode[];
  edges: GraphEdge[];
  isLight?: boolean;
}) {
  const [selected, setSelected] = useState<GraphNode | null>(nodes[0] || null);
  const positions = useMemo(() => layoutNodes(nodes), [nodes]);

  if (!nodes.length) {
    return (
      <div className="rounded-xl border border-gold-500/20 p-6 text-sm text-slate-400">
        No relationship graph nodes available for this view yet.
      </div>
    );
  }

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px] rounded-xl border border-amber-500/25 bg-navy-900/60 dark:bg-navy-900/70 p-3">
      <div className="h-[360px] w-full rounded-lg overflow-hidden bg-slate-100 dark:bg-[#070B14] border border-slate-200 dark:border-amber-500/15">
        <Canvas camera={{ position: [0, 1.8, 6.2], fov: 46 }} dpr={[1, 1.5]}>
          <ambientLight intensity={0.9} />
          <pointLight position={[6, 6, 6]} intensity={1.1} />
          <OrbitControls enableDamping dampingFactor={0.08} />

          {edges.map((e, i) => {
            const p1 = positions.get(e.source);
            const p2 = positions.get(e.target);
            if (!p1 || !p2) return null;
            return (
              <Line
                key={i}
                points={[p1, p2]}
                color={isLight ? "#9E7316" : "#D4AF37"}
                transparent
                opacity={0.42}
                lineWidth={1.2}
              />
            );
          })}

          {nodes.map((n) => {
            const pos = positions.get(n.id) || [0, 0, 0];
            const isSel = selected?.id === n.id;
            const col = CATEGORY_COLOR[n.category] || "#60A5FA";
            const radius = n.category === "Property" ? 0.24 : n.category === "Document" ? 0.17 : 0.12;
            return (
              <group key={n.id} position={pos}>
                <mesh onClick={() => setSelected(n)}>
                  <sphereGeometry args={[isSel ? radius * 1.3 : radius, 18, 18]} />
                  <meshStandardMaterial color={col} roughness={0.35} metalness={0.25} />
                </mesh>
                {(isSel || n.category === "Property" || n.category === "Document") && (
                  <Text
                    position={[0, radius + 0.16, 0]}
                    fontSize={0.14}
                    color={isLight ? "#0F172A" : "#F8FAFC"}
                    anchorX="center"
                    anchorY="bottom"
                  >
                    {n.label.slice(0, 22)}
                  </Text>
                )}
              </group>
            );
          })}
        </Canvas>
      </div>

      <div className="flex flex-col justify-between rounded-lg border border-slate-200 dark:border-amber-500/20 bg-white dark:bg-navy-950/90 p-4 text-sm">
        <div>
          <p className="text-xs font-bold uppercase tracking-widest text-amber-600 dark:text-amber-400">
            3D Node Inspector
          </p>
          {selected ? (
            <div className="mt-3 space-y-2">
              <span className="inline-block rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-semibold text-amber-700 dark:text-amber-300">
                {selected.category}
              </span>
              <h4 className="text-base font-bold text-slate-900 dark:text-white">
                {selected.label}
              </h4>
              <p className="text-xs text-slate-600 dark:text-slate-300">
                Source: <span className="font-semibold">{selected.document || "Workspace"}</span>
                {selected.page ? ` (Page ${selected.page})` : ""}
              </p>
            </div>
          ) : (
            <p className="mt-3 text-xs text-slate-500">Click any 3D sphere to inspect provenance.</p>
          )}
        </div>
        <p className="text-[11px] text-slate-500 dark:text-slate-400 pt-3 border-t border-slate-200 dark:border-slate-800">
          Drag to rotate · Scroll to zoom · {nodes.length} nodes · {edges.length} evidence links
        </p>
      </div>
    </div>
  );
}
