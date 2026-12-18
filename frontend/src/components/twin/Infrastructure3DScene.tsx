"use client";

import React, { useEffect, useRef } from "react";
import * as THREE from "three";
import type { TwinEdgeData, TwinNodeData } from "./InfrastructureFlowGraph";

const STATUS_HEX: Record<string, number> = {
  healthy: 0x10b981,
  degraded: 0xf59e0b,
  down: 0xf43f5e,
  unknown: 0x64748b,
};

export function Infrastructure3DScene({
  nodesData,
  edgesData,
  impactedIds,
}: {
  nodesData: TwinNodeData[];
  edgesData: TwinEdgeData[];
  impactedIds: Set<number>;
}) {
  const mountRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const container = mountRef.current;
    if (!container) return;

    const width = container.clientWidth || 720;
    const height = 460;

    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x030712);

    const camera = new THREE.PerspectiveCamera(48, width / height, 0.1, 100);
    camera.position.set(0, 3.8, 9.5);
    camera.lookAt(0, 0, 0);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(width, height);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    container.innerHTML = "";
    container.appendChild(renderer.domElement);

    const ambient = new THREE.AmbientLight(0xffffff, 0.65);
    scene.add(ambient);
    const point = new THREE.PointLight(0x22d3ee, 2.4, 30);
    point.position.set(4, 6, 6);
    scene.add(point);

    const grid = new THREE.GridHelper(16, 16, 0x1d4ed8, 0x0f172a);
    grid.position.y = -1.6;
    scene.add(grid);

    const group = new THREE.Group();
    scene.add(group);

    const nodePositions = new Map<string, THREE.Vector3>();
    const meshes: THREE.Mesh[] = [];

    const tierX: Record<string, number> = {
      frontend: -4.2,
      api: -1.4,
      worker: 1.4,
      database: 4.2,
    };
    const tierCount: Record<string, number> = {};

    nodesData.forEach((n) => {
      const idx = tierCount[n.service_type] || 0;
      tierCount[n.service_type] = idx + 1;
      const pos = new THREE.Vector3(
        tierX[n.service_type] ?? 0,
        (idx - 0.5) * 1.4,
        (idx % 2 === 0 ? 1 : -1) * 0.6
      );
      nodePositions.set(n.id, pos);

      const color = impactedIds.has(n.service_id)
        ? 0xf43f5e
        : STATUS_HEX[n.status] ?? 0x64748b;

      const geo =
        n.service_type === "database"
          ? new THREE.CylinderGeometry(0.52, 0.52, 0.9, 24)
          : new THREE.IcosahedronGeometry(0.55, 1);

      const mat = new THREE.MeshStandardMaterial({
        color,
        emissive: color,
        emissiveIntensity: impactedIds.has(n.service_id) ? 0.55 : 0.25,
        roughness: 0.25,
        metalness: 0.4,
      });
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.copy(pos);
      group.add(mesh);
      meshes.push(mesh);

      // Wireframe halo ring
      const ringGeo = new THREE.RingGeometry(0.7, 0.78, 32);
      const ringMat = new THREE.MeshBasicMaterial({
        color,
        side: THREE.DoubleSide,
        transparent: true,
        opacity: 0.5,
      });
      const ring = new THREE.Mesh(ringGeo, ringMat);
      ring.position.copy(pos);
      ring.rotation.x = Math.PI / 2;
      group.add(ring);
    });

    edgesData.forEach((e) => {
      const p1 = nodePositions.get(e.source);
      const p2 = nodePositions.get(e.target);
      if (!p1 || !p2) return;
      const lineGeo = new THREE.BufferGeometry().setFromPoints([p1, p2]);
      const lineMat = new THREE.LineBasicMaterial({
        color: e.criticality === "critical" ? 0xf43f5e : 0x22d3ee,
        transparent: true,
        opacity: 0.85,
      });
      const line = new THREE.Line(lineGeo, lineMat);
      group.add(line);
    });

    // Pointer drag orbit + zoom
    let dragging = false;
    let prevX = 0;
    let prevY = 0;
    const onPointerDown = (ev: PointerEvent) => {
      dragging = true;
      prevX = ev.clientX;
      prevY = ev.clientY;
    };
    const onPointerMove = (ev: PointerEvent) => {
      if (!dragging) return;
      group.rotation.y += (ev.clientX - prevX) * 0.008;
      group.rotation.x += (ev.clientY - prevY) * 0.005;
      prevX = ev.clientX;
      prevY = ev.clientY;
    };
    const onPointerUp = () => {
      dragging = false;
    };
    const onWheel = (ev: WheelEvent) => {
      ev.preventDefault();
      camera.position.z = Math.max(4.5, Math.min(16, camera.position.z + ev.deltaY * 0.005));
    };

    const dom = renderer.domElement;
    dom.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("pointerup", onPointerUp);
    dom.addEventListener("wheel", onWheel, { passive: false });

    let frameId = 0;
    const animate = () => {
      frameId = requestAnimationFrame(animate);
      if (!dragging) {
        group.rotation.y += 0.0022;
      }
      meshes.forEach((m, i) => {
        m.rotation.y += 0.01 + i * 0.002;
      });
      renderer.render(scene, camera);
    };
    animate();

    const handleResize = () => {
      if (!container) return;
      const w = container.clientWidth || 720;
      camera.aspect = w / height;
      camera.updateProjectionMatrix();
      renderer.setSize(w, height);
    };
    window.addEventListener("resize", handleResize);

    return () => {
      cancelAnimationFrame(frameId);
      dom.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerup", onPointerUp);
      dom.removeEventListener("wheel", onWheel);
      window.removeEventListener("resize", handleResize);
      renderer.dispose();
    };
  }, [nodesData, edgesData, impactedIds]);

  return (
    <div className="relative rounded-2xl overflow-hidden border border-white/10">
      <div ref={mountRef} className="h-[460px] w-full cursor-grab active:cursor-grabbing" />
      <div className="pointer-events-none absolute bottom-3 left-3 rounded-lg bg-navy-950/80 px-3 py-1.5 text-[11px] text-slate-300 border border-white/10">
        Interactive 3D Digital Twin — Drag to orbit • Scroll to zoom
      </div>
    </div>
  );
}
