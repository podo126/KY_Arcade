// Basic Auth gate for the KY Arcade static site.
// - /share, /share.html: public (no auth)
// - everything else: requires Basic Auth (SITE_USER / SITE_PASSWORD)
// - if SITE_PASSWORD is not set, every non-public request is blocked
// - AUTH_ENABLED = false 이면 로그인 없이 전부 공개 (잠시 끌 때)

// 웹 로그인(Basic Auth) 켜기/끄기 — 잠시 끄는 중. 다시 켜려면 true 로 바꾸고 배포
const AUTH_ENABLED = false;

const PUBLIC_PATHS = new Set(["/share", "/share.html"]);
const encoder = new TextEncoder();

// Hash both sides first so timingSafeEqual always gets equal-length buffers
// (it throws on length mismatch, which would otherwise leak length info).
async function safeEqual(a, b) {
  const [ha, hb] = await Promise.all([
    crypto.subtle.digest("SHA-256", encoder.encode(a)),
    crypto.subtle.digest("SHA-256", encoder.encode(b)),
  ]);
  return crypto.subtle.timingSafeEqual(ha, hb);
}

function parseBasicAuth(header) {
  if (!header) return null;
  const [scheme, encoded] = header.split(" ");
  if (!scheme || scheme.toLowerCase() !== "basic" || !encoded) return null;
  let decoded;
  try {
    decoded = new TextDecoder().decode(
      Uint8Array.from(atob(encoded), (c) => c.charCodeAt(0))
    );
  } catch {
    return null;
  }
  const idx = decoded.indexOf(":");
  if (idx === -1) return null;
  return { user: decoded.slice(0, idx), pass: decoded.slice(idx + 1) };
}

// Login is forgiving: case-insensitive, and text typed with the Korean (2-beolsik)
// keyboard layout is mapped back to the same QWERTY keys (e.g. "ㅏㅛ" -> "ky").
const KO_KEY = {
  ㅂ: "q", ㅈ: "w", ㄷ: "e", ㄱ: "r", ㅅ: "t", ㅛ: "y", ㅕ: "u", ㅑ: "i", ㅐ: "o", ㅔ: "p",
  ㅁ: "a", ㄴ: "s", ㅇ: "d", ㄹ: "f", ㅎ: "g", ㅗ: "h", ㅓ: "j", ㅏ: "k", ㅣ: "l",
  ㅋ: "z", ㅌ: "x", ㅊ: "c", ㅍ: "v", ㅠ: "b", ㅜ: "n", ㅡ: "m",
  ㅃ: "q", ㅉ: "w", ㄸ: "e", ㄲ: "r", ㅆ: "t", ㅒ: "o", ㅖ: "p",
  ㅘ: "hk", ㅙ: "ho", ㅚ: "hl", ㅝ: "nj", ㅞ: "np", ㅟ: "nl", ㅢ: "ml",
  ㄳ: "rt", ㄵ: "sw", ㄶ: "sg", ㄺ: "fr", ㄻ: "fa", ㄼ: "fq", ㄽ: "ft", ㄾ: "fx", ㄿ: "fv", ㅀ: "fg", ㅄ: "qt",
};
const CHO = "ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ";
const JUNG = "ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ";
const JONG = " ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ";

function normalizeLogin(s) {
  let out = "";
  for (let c of s.normalize("NFC").trim()) {
    const k = c.charCodeAt(0) - 0xac00;
    if (k >= 0 && k < 11172) {
      c = CHO[Math.floor(k / 588)] + JUNG[Math.floor((k % 588) / 28)] + (k % 28 ? JONG[k % 28] : "");
    }
    for (const j of c) out += KO_KEY[j] || j;
  }
  return out.toLowerCase();
}

function unauthorized() {
  return new Response("Authentication required", {
    status: 401,
    headers: {
      "WWW-Authenticate": 'Basic realm="KY Arcade", charset="UTF-8"',
      "Cache-Control": "no-store",
    },
  });
}

export default {
  async fetch(request, env) {
    const { pathname } = new URL(request.url);

    // 로그인 꺼짐: 모든 페이지를 로그인 없이 그대로 보여 줌
    if (!AUTH_ENABLED) {
      return env.ASSETS.fetch(request);
    }

    if (PUBLIC_PATHS.has(pathname)) {
      return env.ASSETS.fetch(request);
    }

    const expectedPass = env.SITE_PASSWORD;
    if (!expectedPass) {
      return new Response("Site is locked (SITE_PASSWORD not configured)", {
        status: 503,
        headers: { "Cache-Control": "no-store" },
      });
    }
    const expectedUser = env.SITE_USER || "ky";

    const creds = parseBasicAuth(request.headers.get("Authorization"));
    if (!creds) return unauthorized();

    // Evaluate both comparisons (no short-circuit) to keep timing uniform.
    const [userOk, passOk] = await Promise.all([
      safeEqual(normalizeLogin(creds.user), normalizeLogin(expectedUser)),
      safeEqual(normalizeLogin(creds.pass), normalizeLogin(expectedPass)),
    ]);
    if (!(userOk && passOk)) return unauthorized();

    const response = await env.ASSETS.fetch(request);
    // Keep authenticated content out of shared caches.
    const headers = new Headers(response.headers);
    headers.set("Cache-Control", "private, no-store");
    return new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
  },
};
