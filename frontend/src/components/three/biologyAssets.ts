import * as THREE from "three";

export type BacteriaSceneMode =
  | "splash"
  | "overview"
  | "sample"
  | "genomic"
  | "reliability"
  | "patterns";

let cachedTextures: { albedo: THREE.CanvasTexture; bump: THREE.CanvasTexture } | null = null;

export function getSharedMembraneTextures(): {
  albedo: THREE.CanvasTexture;
  bump: THREE.CanvasTexture;
} {
  if (cachedTextures) return cachedTextures;

  const size = 512;
  const albedoCanvas = document.createElement("canvas");
  albedoCanvas.width = size;
  albedoCanvas.height = size;
  const aCtx = albedoCanvas.getContext("2d")!;

  const bumpCanvas = document.createElement("canvas");
  bumpCanvas.width = size;
  bumpCanvas.height = size;
  const bCtx = bumpCanvas.getContext("2d")!;

  aCtx.fillStyle = "#122a3f";
  aCtx.fillRect(0, 0, size, size);
  bCtx.fillStyle = "#808080";
  bCtx.fillRect(0, 0, size, size);

  let seed = 1337;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };

  for (let i = 0; i < 2000; i++) {
    const x = rand() * size;
    const y = rand() * size;
    const rx = 4 + rand() * 16;
    const ry = 2 + rand() * 7;
    const angle = (rand() - 0.5) * 0.6;
    const bright = rand();

    aCtx.save();
    aCtx.translate(x, y);
    aCtx.rotate(angle);
    aCtx.fillStyle =
      bright > 0.88
        ? "rgba(53, 214, 197, 0.11)"
        : bright > 0.5
          ? "rgba(25, 65, 92, 0.24)"
          : "rgba(8, 20, 34, 0.30)";
    aCtx.beginPath();
    aCtx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
    aCtx.fill();
    aCtx.restore();

    bCtx.save();
    bCtx.translate(x, y);
    bCtx.rotate(angle);
    const gray = Math.floor(96 + bright * 72);
    bCtx.fillStyle = `rgba(${gray},${gray},${gray},0.26)`;
    bCtx.beginPath();
    bCtx.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
    bCtx.fill();
    bCtx.restore();
  }

  for (let y = 0; y < size; y += 6) {
    aCtx.fillStyle = "rgba(183, 243, 74, 0.018)";
    aCtx.fillRect(0, y, size, 1.5);
  }

  const albedo = new THREE.CanvasTexture(albedoCanvas);
  albedo.wrapS = THREE.RepeatWrapping;
  albedo.wrapT = THREE.RepeatWrapping;
  albedo.repeat.set(2, 2);

  const bump = new THREE.CanvasTexture(bumpCanvas);
  bump.wrapS = THREE.RepeatWrapping;
  bump.wrapT = THREE.RepeatWrapping;
  bump.repeat.set(2, 2);

  cachedTextures = { albedo, bump };
  return cachedTextures;
}

export interface FlagellumHandle {
  mesh: THREE.Mesh;
  anchor: THREE.Vector3;
  dir: THREE.Vector3;
  phase: number;
  length: number;
  amp: number;
}

export function buildFlagellumCurve(
  anchor: THREE.Vector3,
  dir: THREE.Vector3,
  len: number,
  amp: number,
  phase: number,
  t: number,
): THREE.CatmullRomCurve3 {
  const pts: THREE.Vector3[] = [];
  const dNorm = dir.clone().normalize();
  const perp1 = new THREE.Vector3(-dNorm.y, dNorm.x, 0.3).normalize();
  const perp2 = new THREE.Vector3().crossVectors(dNorm, perp1).normalize();
  const segs = 12;
  for (let s = 0; s <= segs; s++) {
    const u = s / segs;
    const wave = u * 7.2 - t * 2.1 + phase;
    const envelope = Math.sin(u * Math.PI * 0.85) * amp * (0.4 + 0.8 * u);
    pts.push(
      anchor
        .clone()
        .addScaledVector(dNorm, u * len)
        .addScaledVector(perp1, Math.sin(wave) * envelope)
        .addScaledVector(perp2, Math.cos(wave) * envelope * 0.7),
    );
  }
  return new THREE.CatmullRomCurve3(pts);
}

export function createFresnelRimMaterial(
  tealHex = 0x35d6c5,
  limeHex = 0xb7f34a,
  intensity = 0.6,
): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.FrontSide,
    uniforms: {
      uTeal: { value: new THREE.Color(tealHex) },
      uLime: { value: new THREE.Color(limeHex) },
      uIntensity: { value: intensity },
    },
    vertexShader: `
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        vec4 mvPosition = modelViewMatrix * vec4(position, 1.0);
        vNormal = normalize(normalMatrix * normal);
        vViewPos = -mvPosition.xyz;
        gl_Position = projectionMatrix * mvPosition;
      }
    `,
    fragmentShader: `
      uniform vec3 uTeal;
      uniform vec3 uLime;
      uniform float uIntensity;
      varying vec3 vNormal;
      varying vec3 vViewPos;
      void main() {
        float ndotv = clamp(dot(normalize(vNormal), normalize(vViewPos)), 0.0, 1.0);
        float fresnel = pow(1.0 - ndotv, 2.7);
        vec3 col = mix(uTeal, uLime, fresnel * 0.25);
        gl_FragColor = vec4(col, fresnel * uIntensity);
      }
    `,
  });
}

export function createPiliInstancedMesh(count: number): THREE.InstancedMesh {
  const pilusGeo = new THREE.CylinderGeometry(0.008, 0.015, 0.22, 5);
  pilusGeo.translate(0, 0.11, 0);
  const pilusMat = new THREE.MeshStandardMaterial({
    color: 0x5ae2d4,
    roughness: 0.5,
    transparent: true,
    opacity: 0.52,
  });
  const mesh = new THREE.InstancedMesh(pilusGeo, pilusMat, count);
  const dummy = new THREE.Object3D();
  const upVec = new THREE.Vector3(0, 1, 0);

  let seed = 9001;
  const rand = () => {
    seed = (seed * 1664525 + 1013904223) % 4294967296;
    return seed / 4294967296;
  };
  for (let i = 0; i < count; i++) {
    const theta = rand() * Math.PI * 2;
    const xAxial = (rand() - 0.5) * 2.3;
    const r = 0.63;
    const pos = new THREE.Vector3(xAxial, Math.cos(theta) * r, Math.sin(theta) * r);
    const normal = new THREE.Vector3(0, Math.cos(theta), Math.sin(theta)).normalize();
    normal.x += (rand() - 0.5) * 0.35;
    normal.normalize();
    dummy.position.copy(pos);
    dummy.quaternion.setFromUnitVectors(upVec, normal);
    dummy.scale.set(1, 0.6 + rand() * 0.65, 1);
    dummy.updateMatrix();
    mesh.setMatrixAt(i, dummy.matrix);
  }
  mesh.instanceMatrix.needsUpdate = true;
  return mesh;
}
