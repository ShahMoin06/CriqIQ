(() => {
    const $ = id => document.getElementById(id);
    const { post, esc } = CrickIQ;
    const ROLE_ORDER = ["Wicket-keeper", "Batter", "All-rounder", "Bowler"];
    const locked = new Set(), excluded = new Set();

    $("budget").addEventListener("input", e => { $("budget-out").textContent = Number(e.target.value).toFixed(1).replace(/\.0$/, ""); });

    function updatePicksHint() {
        const parts = [];
        if (locked.size) parts.push(`${locked.size} locked in`);
        if (excluded.size) parts.push(`${excluded.size} left out`);
        $("picks-hint").textContent = parts.length ? `${parts.join(", ")}.` : "No players locked or left out.";
    }

    $("pool-table").addEventListener("click", e => {
        const btn = e.target.closest(".toggle");
        if (!btn) return;
        const row = btn.closest("tr"), name = row.dataset.name;
        const isLock = btn.classList.contains("toggle--lock");
        const [mine, other] = isLock ? [locked, excluded] : [excluded, locked];
        const otherBtn = row.querySelector(isLock ? ".toggle--ban" : ".toggle--lock");
        if (mine.has(name)) { mine.delete(name); btn.setAttribute("aria-pressed", "false"); }
        else {
            mine.add(name); other.delete(name);
            btn.setAttribute("aria-pressed", "true"); otherBtn.setAttribute("aria-pressed", "false");
        }
        row.classList.toggle("is-excluded", excluded.has(name));
        updatePicksHint();
    });

    $("role-filter").addEventListener("change", e => {
        const role = e.target.value;
        document.querySelectorAll("#pool-table tbody tr").forEach(tr => { tr.hidden = role && tr.dataset.role !== role; });
    });

    function render(res) {
        const body = $("xi-table").tBodies[0];
        if (!res.found) {
            body.innerHTML = `<tr><td colspan="5"><div class="empty">${CrickIQ.icon("alert")}<h3>No legal XI</h3><p>${esc(res.reason)}</p></div></td></tr>`;
            $("role-counts").innerHTML = "";
            $("xi-summary").textContent = "";
            $("search-facts").innerHTML = `<span><b>Nodes explored</b> ${res.nodes.toLocaleString()}</span>`;
            return;
        }
        $("xi-summary").textContent = `Rating ${res.total_rating} \u00b7 ${res.total_credits} credits \u00b7 ${res.overseas} overseas`;
        $("role-counts").innerHTML = ROLE_ORDER.map(r => `<div class="role-count"><b>${res.role_counts[r]}</b><span>${r}${res.role_counts[r] === 1 ? "" : "s"}</span></div>`).join("");
        body.innerHTML = res.team.map(p => `<tr>
            <td>${esc(p.name)}${locked.has(p.name) ? ' <span class="pill">Locked</span>' : ""}</td>
            <td>${esc(p.role)}</td>
            <td>${p.overseas ? '<span class="pill pill--amber">Overseas</span>' : ""}</td>
            <td class="num">${p.credits.toFixed(1)}</td>
            <td class="num">${p.rating}</td></tr>`).join("");
        $("search-facts").innerHTML = `<span><b>Nodes explored</b> ${res.nodes.toLocaleString()}</span>
            <span><b>Branches pruned</b> ${res.pruned.toLocaleString()}</span>
            <span><b>Search space</b> 2<sup>40</sup> &asymp; 1.1 trillion subsets</span>`;
    }

    async function pick() {
        $("team-error").textContent = "";
        $("pick-btn").disabled = true;
        try {
            const res = await post("/api/team", {
                budget: Number($("budget").value), max_overseas: Number($("overseas").value),
                locked: [...locked], excluded: [...excluded],
            });
            render(res);
        } catch (err) {
            $("team-error").textContent = err.message;
        } finally {
            $("pick-btn").disabled = false;
        }
    }

    $("team-form").addEventListener("submit", e => { e.preventDefault(); pick(); });
    pick();
})();
