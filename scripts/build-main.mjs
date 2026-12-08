/**
 * Bundles the Electron main process and preload into dist-electron/, with Resonance's Supabase project
 * baked in from RESONANCE_SUPABASE_URL/BYTUNE_SUPABASE_URL and RESONANCE_SUPABASE_KEY/BYTUNE_SUPABASE_KEY:
 * the environment (CI secrets) or a local uncommitted .env (see .env.example).
 * Without them the app runs in full guest-only mode.
 */
import { build } from "esbuild";

try {
  process.loadEnvFile(".env"); // values already in the environment win
} catch {
  /* no .env: CI, or a build without remote project */
}
const url = process.env.VAYNE_SUPABASE_URL ?? process.env.RESONANCE_SUPABASE_URL ?? process.env.BYTUNE_SUPABASE_URL ?? "";
const key = process.env.VAYNE_SUPABASE_KEY ?? process.env.RESONANCE_SUPABASE_KEY ?? process.env.BYTUNE_SUPABASE_KEY ?? "";
if (!url || !key) {
  console.warn("[build-main] No Supabase project set (.env): this build runs guest-only.");
} else {
  console.log("[build-main] Configured Supabase project:", url);
}

await build({
  entryPoints: ["electron/main.ts", "electron/preload.ts"],
  bundle: true,
  platform: "node",
  format: "cjs",
  external: ["electron", "jsdom", "undici"],
  outdir: "dist-electron",
  define: {
    "process.env.BYTUNE_SUPABASE_URL": JSON.stringify(url),
    "process.env.BYTUNE_SUPABASE_KEY": JSON.stringify(key),
    "process.env.RESONANCE_SUPABASE_URL": JSON.stringify(url),
    "process.env.RESONANCE_SUPABASE_KEY": JSON.stringify(key),
    "process.env.VAYNE_SUPABASE_URL": JSON.stringify(url),
    "process.env.VAYNE_SUPABASE_KEY": JSON.stringify(key),
  },
  logLevel: "warning",
});
