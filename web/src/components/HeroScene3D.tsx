"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import * as THREE from "three";

function WireframeTower({
  position,
  scale,
  accent,
}: {
  position: [number, number, number];
  scale: [number, number, number];
  accent: string;
}) {
  const meshRef = useRef<THREE.Mesh>(null);
  return (
    <mesh ref={meshRef} position={position} scale={scale}>
      <boxGeometry args={[1, 1, 1]} />
      <meshBasicMaterial color={accent} wireframe transparent opacity={0.34} />
    </mesh>
  );
}

function ArchitecturalConstellation({ reducedMotion }: { reducedMotion: boolean }) {
  const groupRef = useRef<THREE.Group>(null);
  const ringRef = useRef<THREE.Mesh>(null);

  const nodes = useMemo(() => {
    const pts: [number, number, number][] = [];
    for (let i = 0; i < 24; i++) {
      const a = (i / 24) * Math.PI * 2;
      const r = 2.6 + (i % 3) * 0.45;
      pts.push([Math.cos(a) * r, ((i % 5) - 2) * 0.35, Math.sin(a) * r]);
    }
    return pts;
  }, []);

  useFrame((_, delta) => {
    if (reducedMotion) return;
    if (groupRef.current) {
      groupRef.current.rotation.y += delta * 0.14;
    }
    if (ringRef.current) {
      ringRef.current.rotation.z -= delta * 0.18;
    }
  });

  return (
    <group ref={groupRef} position={[0, -0.4, 0]}>
      <WireframeTower position={[0, 0.9, 0]} scale={[0.9, 2.5, 0.9]} accent="#D4AF37" />
      <WireframeTower position={[-1.4, 0.4, 0.5]} scale={[0.68, 1.55, 0.68]} accent="#9E7316" />
      <WireframeTower position={[1.4, 0.55, -0.4]} scale={[0.72, 1.8, 0.72]} accent="#D4AF37" />
      <WireframeTower position={[-0.7, 0.1, -1.2]} scale={[0.55, 1.1, 0.55]} accent="#60A5FA" />
      <WireframeTower position={[0.8, 0.15, 1.1]} scale={[0.55, 1.2, 0.55]} accent="#60A5FA" />

      <mesh ref={ringRef} rotation={[Math.PI / 2.6, 0.2, 0]}>
        <torusGeometry args={[2.35, 0.015, 12, 84]} />
        <meshBasicMaterial color="#D4AF37" transparent opacity={0.45} />
      </mesh>

      {nodes.map((pos, idx) => (
        <mesh key={idx} position={pos}>
          <sphereGeometry args={[0.04, 10, 10]} />
          <meshBasicMaterial
            color={idx % 4 === 0 ? "#60A5FA" : "#D4AF37"}
            transparent
            opacity={0.75}
          />
        </mesh>
      ))}
    </group>
  );
}

export default function HeroScene3D({ isLight = false }: { isLight?: boolean }) {
  const [mounted, setMounted] = useState(false);
  const [reducedMotion, setReducedMotion] = useState(false);

  useEffect(() => {
    setMounted(true);
    if (typeof window !== "undefined" && window.matchMedia) {
      setReducedMotion(window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    }
  }, []);

  if (!mounted) {
    return (
      <div
        className={`h-full w-full ${
          isLight ? "bg-gradient-to-br from-slate-50 to-amber-50/40" : "bg-[#070B14]"
        }`}
      />
    );
  }

  return (
    <div className="h-full w-full pointer-events-none select-none" aria-hidden="true">
      <Canvas
        camera={{ position: [4.2, 2.2, 5.2], fov: 42 }}
        dpr={[1, 1.5]}
        gl={{ alpha: true, antialias: true }}
      >
        <ambientLight intensity={0.7} />
        <ArchitecturalConstellation reducedMotion={reducedMotion} />
      </Canvas>
    </div>
  );
}
