// Shared helpers for CrickIQ pages.
const CrickIQ = {
    async post(url, body) {
        let res;
        try {
            res = await fetch(url, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
            });
        } catch {
            throw new Error("Could not reach the CrickIQ server. Check that it is running, then try again.");
        }
        const data = await res.json().catch(() => ({}));
        if (!res.ok && !data.reason) throw new Error(data.error || `Request failed (${res.status}).`);
        return data;
    },
    async get(url) {
        const res = await fetch(url).catch(() => null);
        if (!res) throw new Error("Could not reach the CrickIQ server.");
        return res.json();
    },
    pct: (v, d = 1) => `${Number(v).toFixed(d)}%`,
    signed: (v, d = 1) => `${v > 0 ? "+" : v < 0 ? "\u2212" : ""}${Math.abs(v).toFixed(d)}`,
    oversText(balls) { return `${Math.floor(balls / 6)}.${balls % 6}`; },
    esc(s) {
        return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
    },
    icon: name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`,
    ball(r, extra = "") { return `<span class="ball ${extra}" data-r="${r}" aria-label="${r === "W" ? "wicket" : r + " run" + (r === 1 ? "" : "s")}">${r === 0 ? "&middot;" : r}</span>`; },
};
