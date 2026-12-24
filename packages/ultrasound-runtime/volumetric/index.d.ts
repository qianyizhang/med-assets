export type Vec3 = [number, number, number];
export type ImageWindow = [number, number, number, number];
export interface Pose {
  contact: Vec3;
  beam: Vec3;
  width: Vec3;
  fieldWidthMm: number;
  fieldDepthMm: number;
  lensRadiusMm?: number;
  sectorHalfAngleDeg?: number;
  compression?: number;
  gelFilmMm?: number;
  seatingMm?: number;
  free?: boolean;
  facesBody?: boolean;
  valid: boolean;
}
export interface ConsoleSettings {
  frequency: number;
  gain: number;
  dynamicRange: number;
  speckleMix: number;
  tgc: number;
  elevation: number;
  mode: number;
}
export interface ContactProfile {
  data: Float32Array;
  film: number;
  loaded: number;
  apertureFraction: number;
}
export interface SkinHit {contact: Vec3; normal: Vec3; distance: number}
export interface PackedMesh {positions: Float32Array; indices: Uint32Array}
export type SkinMesh = PackedMesh | {attributes: {position: {array: ArrayLike<number>}}; index: {array: ArrayLike<number>}};
export interface DisplayMesh extends PackedMesh {role: string; color?: string; patchId?: string}
export interface Tissue {id: number; impedance: number; attenuation: number; scatter: number; color: string}
export interface Volume {
  data: Uint8Array;
  meta: {
    dims: Vec3; origin: Vec3; spacing: Vec3; tissues: Tissue[];
    impedanceLut: number[]; attenuationLut: number[]; glandRemap?: boolean;
    sha256: string; id?: string; label?: number;
  };
}
export interface Lesion {type: number; center: Vec3; size: Vec3; patchId?: string}
export interface Benchmark {
  renderer: string; viewport: number[]; devicePixelRatio: number; grid: number[]; scanSize: number[];
  elevationSamples: number; status: 'passed' | 'failed' | 'unverified';
  reason?: string; samples?: number; disjoint?: boolean; p50?: number; p95?: number; times?: number[];
}
export const grid: [320, 384];
export const breastGrid: [320, 448];
export const scanSize: [500, 350];
export function orient(pose: Pose, adjustments?: {tilt?: number; rock?: number; rotate?: number}): Pose;
export function point(pose: Pose, u: number, depth: number, elevation?: number): Vec3;
export function polar(pose: Pose, position: Vec3): {u: number; d: number; e: number};
export function halfElevation(depth: number, totalDepth: number, width: number): number;
export function cross(a: Vec3, b: Vec3): Vec3;
export function dot(a: Vec3, b: Vec3): number;
export function unit(v: Vec3): Vec3;
export function scale(v: Vec3, scalar: number): Vec3;
export function seeded(seed: number): () => number;
export function gelThickness(compression: number): number;
export function imageDepth(native: number, entry: number, film: number, loaded: number): number;
export function nativeDepth(depth: number, entry: number, film: number, loaded: number): number;
export function entryAt(profile: ContactProfile, u: number, elevation: number): number;
export function parsePackedMesh(bytes: ArrayBuffer | ArrayBufferView, mmPerUnit?: number, translation?: Vec3): PackedMesh;
export function cartesian(pose: Pose): ImageWindow;
export function defaultConsole(frequency: number, linear?: boolean): ConsoleSettings;
export function loadVolume(stem: string, signal?: AbortSignal): Promise<Volume>;
export function loadGovernedPatch(entry: {stem: string; id: string; sha256: string; label: number}): Promise<Volume>;
export class ContactSurface {
  constructor(meshes: readonly SkinMesh[]);
  hit(origin: Vec3, direction: Vec3, near?: number, far?: number): SkinHit | null;
  seat(pose: Pose): Pose;
  profile(pose: Pose): ContactProfile;
}
type AcousticProgram = {program: WebGLProgram; locations: Map<string, WebGLUniformLocation | null>};
export class AcousticEngine {
  constructor(canvas: HTMLCanvasElement);
  protected readonly programs: {samples: AcousticProgram; [name: string]: AcousticProgram};
  protected compile(fragment: string): AcousticProgram;
  protected volumeTexture(volume: Volume, filter: number): {tex: WebGLTexture; target: number};
  readonly gl: WebGL2RenderingContext;
  readonly profile: ContactProfile;
  readonly grid: [number, number];
  install(id: string, base: Volume, patch: Volume | null, meshes: readonly SkinMesh[],
    governedPatches?: Record<string, Volume>, placement?: {axes: [Vec3, Vec3, Vec3]; referenceSize: Vec3}): void;
  setSeed(seed: number): void;
  draw(id: string, pose: Pose, console: ConsoleSettings, lesion?: Lesion,
    options?: {gland?: boolean; fine?: boolean; windowMm?: ImageWindow}): Pose;
  present(mode: number): void;
  readImage(): Uint8Array;
  readPaths(): Float32Array;
  readRegistration(): Float32Array;
  resources(): {regions: number; targetSets: number; disposed: boolean};
  benchmark(draw: () => void, frames?: number): Promise<Benchmark>;
  uninstall(id: string): void;
  dispose(): void;
}
export type ThreeModule = Record<string, unknown>;
export class AnatomyScene {
  yaw: number;
  pitch: number;
  camera: {up: {fromArray(values: number[]): unknown}};
  draw(): void;
  constructor(three: ThreeModule, canvas: HTMLCanvasElement, onDrag: (hit: SkinHit) => void);
  install(id: string, meshes: DisplayMesh[], surface: ContactSurface, cameraCenter: Vec3, cameraDistance: number): void;
  select(id: string): void;
  update(pose: Pose, profile: ContactProfile, lesion: Lesion, visibilityAt?: (u: number, depth: number) => number): void;
  uninstallRegion(id: string): void;
  dispose(): void;
}
