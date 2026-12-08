/** Typed access to the preload bridge, with a friendly error in plain-browser dev. */
import type { ByTuneApi } from "../../electron/preload";

declare global {
  interface Window {
    vayne?: ByTuneApi;
    resonance?: ByTuneApi;
    bytune?: ByTuneApi;
  }
}

export function hasBridge(): boolean {
  return typeof window !== "undefined" && !!(window.vayne ?? window.resonance ?? window.bytune);
}

export function requireBridge(): ByTuneApi {
  const bridge = typeof window !== "undefined" ? (window.vayne ?? window.resonance ?? window.bytune) : undefined;
  if (!bridge) {
    throw new Error("Not running inside the VAYNE desktop shell.");
  }
  return bridge;
}
