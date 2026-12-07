import React, { useEffect, useRef } from "react";
import * as THREE from "three";
import {
  type BacteriaSceneMode,
  type FlagellumHandle,
  buildFlagellumCurve,
  createFresnelRimMaterial,
  createPiliInstancedMesh,
  getSharedMembraneTextures,
} from "./biologyAssets";

export interface BacteriaSceneProps {
  mode: BacteriaSceneMode;
  interactive?: boolean;
  showMembrane?: boolean;
  showSurfacePili?: boolean;
  highlightRegion?: boolean;
  reliabilityTint?: "reliable" | "needs_review" | "ood" | "data_quality";
  zoomLevel?: number;
  resetSignal?: number;
  onWebglError?: () => void;
}

const RELIABILITY_HEX: Record<NonNullable<BacteriaSceneProps["reliabilityTint"]>, number> = {
  reliable: 0x35d6c5,
  needs_review: 0xfbbf24,
  ood: 0xc084fc,
  data_quality: 0xfb923c,
};

export const BacteriaScene: React.FC<BacteriaSceneProps> = ({
  mode,
  interactive = false,
  showMembrane = true,
  showSurfacePili = true,
  highlightRegion = false,
  reliabilityTint = "reliable",
  zoomLevel = 1,
  resetSignal = 0,
  onWebglError,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const stateRef = useRef({
    showMembrane,
    showSurfacePili,
    highlightRegion,
    reliabilityTint,
    zoomLevel,
    userRotX: 0.24,
    userRotY: -0.35,
    dragging: false,
    lastX: 0,
    lastY: 0,
  });

  useEffect(() => {
    stateRef.current.showMembrane = showMembrane;
    stateRef.current.showSurfacePili = showSurfacePili;
    stateRef.current.highlightRegion = highlightRegion;
    stateRef.current.reliabilityTint = reliabilityTint;
    stateRef.current.zoomLevel = zoomLevel;
  }, [showMembrane, showSurfacePili, highlightRegion, reliabilityTint, zoomLevel]);

  useEffect(() => {
    stateRef.current.userRotX = 0.24;
    stateRef.current.userRotY = -0.35;
  }, [resetSignal]);

  useEffect(() => {
    const container = containerRef.current;
    if (!container) return;

    const prefersReducedMotion =
      typeof window !== "undefined" &&
      window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;

    let renderer: THREE.WebGLRenderer | null = null;
    let rafId = 0;
    let isVisible = true;
    const disposables: Array<{ dispose: () => void }> = [];

    try {
      const width = container.clientWidth || 400;
      const height = container.clientHeight || 300;

      const scene = new THREE.Scene();
      scene.fog = new THREE.FogExp2(0x0b1220, mode === "splash" ? 0.052 : 0.065);

      const baseZ = mode === "splash" ? 7.6 : mode === "sample" ? 6.0 : 6.5;
      const camera = new THREE.PerspectiveCamera(40, width / height, 0.1, 100);
      camera.position.set(mode === "splash" ? 0.3 : 0, mode === "splash" ? 0.35 : 0.2, baseZ);

      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: "high-performance",
      });
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(width, height);
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.08;
      container.innerHTML = "";
      container.appendChild(renderer.domElement);

      // Lighting
      scene.add(new THREE.AmbientLight(0x1a3049, 1.35));
      const rimTeal = new THREE.DirectionalLight(0x35d6c5, 3.0);
      rimTeal.position.set(-4.5, 3.2, -3.5);
      scene.add(rimTeal);
      const keyLime = new THREE.DirectionalLight(0xb7f34a, 1.15);
      keyLime.position.set(4.0, 2.5, 4.2);
      scene.add(keyLime);
      const fillLight = new THREE.PointLight(0x1e6091, 2.0, 15);
      fillLight.position.set(1.2, -3.0, 2.5);
      scene.add(fillLight);

      const rootGroup = new THREE.Group();
      rootGroup.rotation.set(0.24, -0.35, -0.2);
      scene.add(rootGroup);

      const { albedo, bump } = getSharedMembraneTextures();

      // Core rod bacillus
      const bodyGeo = new THREE.CapsuleGeometry(0.65, 2.3, mode === "splash" ? 32 : 20, mode === "splash" ? 56 : 36);
      const bodyMat = new THREE.MeshPhysicalMaterial({
        map: albedo,
        bumpMap: bump,
        bumpScale: 0.04,
        roughness: 0.44,
        metalness: 0.06,
        clearcoat: 0.42,
        clearcoatRoughness: 0.35,
        emissive: new THREE.Color(0x0a2334),
        emissiveIntensity: 0.6,
        transparent: mode === "genomic",
        opacity: mode === "genomic" ? 0.52 : 1.0,
      });
      disposables.push(bodyGeo, bodyMat);
      const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
      bodyMesh.rotation.z = Math.PI / 2;
      rootGroup.add(bodyMesh);

      // Fresnel Rim Envelope
      const rimGeo = new THREE.CapsuleGeometry(0.69, 2.34, 20, 36);
      const rimMat = createFresnelRimMaterial(0x35d6c5, 0xb7f34a, mode === "splash" ? 0.62 : 0.48);
      disposables.push(rimGeo, rimMat);
      const rimMesh = new THREE.Mesh(rimGeo, rimMat);
      rimMesh.rotation.z = Math.PI / 2;
      rootGroup.add(rimMesh);

      // Conceptual highlighted region ring (used in Sample Analysis & Genomic Evidence)
      const regionGeo = new THREE.TorusGeometry(0.73, 0.032, 12, 48);
      const regionMat = new THREE.MeshStandardMaterial({
        color: 0xb7f34a,
        emissive: 0xb7f34a,
        emissiveIntensity: 0.7,
        transparent: true,
        opacity: 0.8,
      });
      disposables.push(regionGeo, regionMat);
      const regionRing = new THREE.Mesh(regionGeo, regionMat);
      regionRing.rotation.y = Math.PI / 2;
      regionRing.position.x = 0.28;
      regionRing.visible = highlightRegion || mode === "genomic";
      rootGroup.add(regionRing);

      // Genomic DNA-inspired helical rings inside translucent cell for genomic mode
      let dnaGroup: THREE.Group | null = null;
      if (mode === "genomic") {
        dnaGroup = new THREE.Group();
        const nodeGeo = new THREE.SphereGeometry(0.06, 12, 12);
        const tealMat = new THREE.MeshStandardMaterial({ color: 0x35d6c5, emissive: 0x35d6c5, emissiveIntensity: 0.6 });
        const limeMat = new THREE.MeshStandardMaterial({ color: 0xb7f34a, emissive: 0xb7f34a, emissiveIntensity: 0.65 });
        disposables.push(nodeGeo, tealMat, limeMat);
        for (let i = 0; i < 16; i++) {
          const x = -0.95 + (i / 15) * 1.9;
          const angle = i * 0.72;
          const n1 = new THREE.Mesh(nodeGeo, i % 3 === 0 ? limeMat : tealMat);
          n1.position.set(x, Math.sin(angle) * 0.22, Math.cos(angle) * 0.22);
          const n2 = new THREE.Mesh(nodeGeo, tealMat);
          n2.position.set(x, -Math.sin(angle) * 0.22, -Math.cos(angle) * 0.22);
          dnaGroup.add(n1, n2);
        }
        rootGroup.add(dnaGroup);
      }

      // Surface pili (instanced)
      const pilusCount = mode === "splash" ? 150 : 90;
      const piliMesh = createPiliInstancedMesh(pilusCount);
      disposables.push(piliMesh.geometry, piliMesh.material as THREE.Material);
      rootGroup.add(piliMesh);

      // Flagella
      const flagellaSpecs: FlagellumHandle[] = [];
      const flagConfigs =
        mode === "splash"
          ? [
              { anchor: new THREE.Vector3(-1.6, 0.15, 0.1), dir: new THREE.Vector3(-1, 0.22, 0.18), phase: 0.0, len: 2.8, amp: 0.24 },
              { anchor: new THREE.Vector3(-1.55, -0.22, -0.18), dir: new THREE.Vector3(-1, -0.28, -0.2), phase: 1.4, len: 2.5, amp: 0.22 },
              { anchor: new THREE.Vector3(-1.35, 0.42, -0.25), dir: new THREE.Vector3(-0.9, 0.5, -0.25), phase: 2.6, len: 2.3, amp: 0.19 },
              { anchor: new THREE.Vector3(-0.7, -0.58, 0.24), dir: new THREE.Vector3(-0.8, -0.62, 0.35), phase: 3.9, len: 2.1, amp: 0.18 },
              { anchor: new THREE.Vector3(1.52, 0.25, -0.15), dir: new THREE.Vector3(0.95, 0.35, -0.2), phase: 0.8, len: 2.2, amp: 0.18 },
              { anchor: new THREE.Vector3(1.25, -0.42, 0.32), dir: new THREE.Vector3(0.85, -0.45, 0.3), phase: 4.8, len: 2.0, amp: 0.16 },
            ]
          : [
              { anchor: new THREE.Vector3(-1.58, 0.14, 0.1), dir: new THREE.Vector3(-1, 0.22, 0.18), phase: 0.0, len: 2.3, amp: 0.2 },
              { anchor: new THREE.Vector3(-1.5, -0.2, -0.16), dir: new THREE.Vector3(-1, -0.25, -0.18), phase: 1.8, len: 2.1, amp: 0.18 },
              { anchor: new THREE.Vector3(-1.25, 0.38, -0.2), dir: new THREE.Vector3(-0.9, 0.42, -0.2), phase: 3.4, len: 1.9, amp: 0.16 },
            ];

      const flagMat = new THREE.MeshStandardMaterial({
        color: 0x35d6c5,
        emissive: 0x104a4f,
        emissiveIntensity: 0.6,
        roughness: 0.35,
        transparent: true,
        opacity: 0.7,
      });
      disposables.push(flagMat);

      flagConfigs.forEach((cfg) => {
        const curve = buildFlagellumCurve(cfg.anchor, cfg.dir, cfg.len, cfg.amp, cfg.phase, 0);
        const geo = new THREE.TubeGeometry(curve, 24, 0.02, 6, false);
        const mesh = new THREE.Mesh(geo, flagMat);
        rootGroup.add(mesh);
        flagellaSpecs.push({
          mesh,
          anchor: cfg.anchor,
          dir: cfg.dir,
          phase: cfg.phase,
          length: cfg.len,
          amp: cfg.amp,
        });
      });

      // Floating microscopic / conceptual uncertainty particles
      const particleCount = mode === "splash" ? 210 : mode === "reliability" ? 160 : 95;
      const pPositions = new Float32Array(particleCount * 3);
      const pColors = new Float32Array(particleCount * 3);
      const cTeal = new THREE.Color(mode === "reliability" ? RELIABILITY_HEX[reliabilityTint] : 0x35d6c5);
      const cLime = new THREE.Color(0xb7f34a);

      let pSeed = 4242;
      const pRand = () => {
        pSeed = (pSeed * 1664525 + 1013904223) % 4294967296;
        return pSeed / 4294967296;
      };
      for (let i = 0; i < particleCount; i++) {
        if (mode === "reliability") {
          const theta = pRand() * Math.PI * 2;
          const phi = Math.acos(2 * pRand() - 1);
          const rad = 1.65 + pRand() * 1.1;
          pPositions[i * 3] = rad * Math.sin(phi) * Math.cos(theta) * 1.4;
          pPositions[i * 3 + 1] = rad * Math.sin(phi) * Math.sin(theta) * 0.9;
          pPositions[i * 3 + 2] = rad * Math.cos(phi) * 0.9;
        } else {
          pPositions[i * 3] = (pRand() - 0.5) * 14;
          pPositions[i * 3 + 1] = (pRand() - 0.5) * 8;
          pPositions[i * 3 + 2] = (pRand() - 0.5) * 7 - 1.2;
        }
        const c = mode === "reliability" ? cTeal : pRand() > 0.78 ? cLime : cTeal;
        pColors[i * 3] = c.r;
        pColors[i * 3 + 1] = c.g;
        pColors[i * 3 + 2] = c.b;
      }
      const particleGeo = new THREE.BufferGeometry();
      particleGeo.setAttribute("position", new THREE.BufferAttribute(pPositions, 3));
      particleGeo.setAttribute("color", new THREE.BufferAttribute(pColors, 3));
      const particleMat = new THREE.PointsMaterial({
        size: mode === "reliability" ? 0.055 : 0.042,
        vertexColors: true,
        transparent: true,
        opacity: mode === "reliability" ? 0.55 : 0.42,
        depthWrite: false,
      });
      disposables.push(particleGeo, particleMat);
      const particles = new THREE.Points(particleGeo, particleMat);
      scene.add(particles);

      // Extra distant rod silhouettes in patterns mode
      if (mode === "patterns") {
        const bgGeo = new THREE.CapsuleGeometry(0.28, 1.0, 10, 16);
        const bgMat = new THREE.MeshStandardMaterial({
          color: 0x17324b,
          transparent: true,
          opacity: 0.35,
          roughness: 0.7,
        });
        disposables.push(bgGeo, bgMat);
        [
          [-3.2, 1.4, -2.5, 0.5],
          [3.1, -1.3, -2.2, -0.7],
          [-2.6, -1.6, -3.0, 1.1],
        ].forEach(([x, y, z, rz]) => {
          const m = new THREE.Mesh(bgGeo, bgMat);
          m.position.set(x, y, z);
          m.rotation.z = rz;
          scene.add(m);
        });
      }

      const updateSize = () => {
        if (!container || !renderer) return;
        const w = container.clientWidth || 400;
        const h = container.clientHeight || 300;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
        if (mode === "splash") {
          rootGroup.position.set(w >= 1024 ? 1.55 : 0.0, w >= 1024 ? 0.05 : -0.85, 0);
          rootGroup.scale.setScalar(w >= 1024 ? 1.0 : 0.78);
        }
      };
      updateSize();

      const ro = new ResizeObserver(updateSize);
      ro.observe(container);

      const io = new IntersectionObserver(
        (entries) => {
          isVisible = entries[0]?.isIntersecting ?? true;
        },
        { threshold: 0.05 },
      );
      io.observe(container);

      const clock = new THREE.Clock();
      let frameTick = 0;

      const renderFrame = () => {
        if (!isVisible && !prefersReducedMotion) {
          rafId = window.requestAnimationFrame(renderFrame);
          return;
        }
        const elapsed = clock.getElapsedTime();
        const st = stateRef.current;

        // Live state updates from props
        rimMesh.visible = st.showMembrane;
        bodyMat.wireframe = !st.showMembrane;
        piliMesh.visible = st.showSurfacePili;
        regionRing.visible = st.highlightRegion || mode === "genomic";
        camera.position.z = baseZ / Math.max(0.6, Math.min(1.8, st.zoomLevel));

        if (mode === "reliability") {
          const targetCol = new THREE.Color(RELIABILITY_HEX[st.reliabilityTint]);
          particleMat.color.copy(targetCol);
          rimMat.uniforms.uTeal.value.copy(targetCol);
        }

        if (!prefersReducedMotion) {
          if (interactive) {
            rootGroup.rotation.y = st.userRotY + (st.dragging ? 0 : Math.sin(elapsed * 0.25) * 0.08);
            rootGroup.rotation.x = st.userRotX;
          } else {
            rootGroup.rotation.y = -0.35 + elapsed * (mode === "splash" ? 0.14 : 0.18);
            rootGroup.rotation.x = 0.24 + Math.cos(elapsed * 0.24) * 0.08;
          }
          if (dnaGroup) {
            dnaGroup.rotation.x = elapsed * 0.45;
          }
          particles.rotation.y = elapsed * (mode === "reliability" ? 0.08 : 0.02);

          if (mode === "splash") {
            camera.position.x = 0.3 + Math.sin(elapsed * 0.18) * 0.16;
            camera.lookAt(rootGroup.position.x * 0.35, 0, 0);
          } else {
            camera.lookAt(0, 0, 0);
          }

          frameTick += 1;
          if (frameTick % 2 === 0) {
            for (const f of flagellaSpecs) {
              const nextCurve = buildFlagellumCurve(
                f.anchor,
                f.dir,
                f.length,
                f.amp,
                f.phase,
                elapsed,
              );
              const nextGeo = new THREE.TubeGeometry(nextCurve, 22, 0.02, 6, false);
              f.mesh.geometry.dispose();
              f.mesh.geometry = nextGeo;
            }
          }
        } else {
          camera.lookAt(mode === "splash" ? rootGroup.position.x * 0.35 : 0, 0, 0);
        }

        renderer!.render(scene, camera);
        if (!prefersReducedMotion) {
          rafId = window.requestAnimationFrame(renderFrame);
        }
      };

      renderFrame();

      return () => {
        window.cancelAnimationFrame(rafId);
        ro.disconnect();
        io.disconnect();
        disposables.forEach((d) => d.dispose());
        flagellaSpecs.forEach((f) => f.mesh.geometry.dispose());
        renderer?.dispose();
      };
    } catch {
      onWebglError?.();
    }
  }, [mode]);

  const handlePointerDown = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!interactive) return;
    stateRef.current.dragging = true;
    stateRef.current.lastX = e.clientX;
    stateRef.current.lastY = e.clientY;
  };

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    if (!interactive || !stateRef.current.dragging) return;
    const dx = e.clientX - stateRef.current.lastX;
    const dy = e.clientY - stateRef.current.lastY;
    stateRef.current.lastX = e.clientX;
    stateRef.current.lastY = e.clientY;
    stateRef.current.userRotY += dx * 0.01;
    stateRef.current.userRotX = Math.max(-1.2, Math.min(1.2, stateRef.current.userRotX + dy * 0.01));
  };

  const handlePointerUp = () => {
    stateRef.current.dragging = false;
  };

  return (
    <div
      ref={containerRef}
      onPointerDown={handlePointerDown}
      onPointerMove={handlePointerMove}
      onPointerUp={handlePointerUp}
      onPointerLeave={handlePointerUp}
      className={`w-full h-full ${interactive ? "cursor-grab active:cursor-grabbing" : ""}`}
      aria-hidden="true"
    />
  );
};

export default BacteriaScene;
