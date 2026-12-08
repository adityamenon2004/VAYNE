/**
 * Raise Node/undici's HTTP response header limit above the 16 KB default.
 * YouTube endpoints (www.youtube.com, /iframe_api, /sw.js_data, music.youtube.com)
 * emit >16 KB of response headers (notably `connection-allowlist-report-only`),
 * which overflows Node 24's 16,384-byte parser cap (UND_ERR_HEADERS_OVERFLOW)
 * inside Electron unless the global dispatcher allows larger headers.
 */
let configured = false;

export function ensureLargeHttpHeaders(): void {
  if (configured) return;
  configured = true;
  try {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const undici = require("undici") as {
      Agent?: new (opts: { maxHeaderSize?: number }) => unknown;
      setGlobalDispatcher?: (dispatcher: unknown) => void;
    };
    if (typeof undici?.Agent === "function" && typeof undici?.setGlobalDispatcher === "function") {
      undici.setGlobalDispatcher(new undici.Agent({ maxHeaderSize: 131_072 }));
    }
  } catch (err) {
    console.warn("[bytune] failed to raise undici maxHeaderSize:", err instanceof Error ? err.message : err);
  }
}
