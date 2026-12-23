(() => {
    const $ = id => document.getElementById(id);
    const { post, pct, signed, oversText, ball, esc } = CrickIQ;
    const TOTAL_BALLS = 120;

    const form = $("chase-form");
    let state = null;          // { runs_needed, balls, wickets } at the last analysis
    let sim = null;            // live simulator state
    let advice = null;         // recommended intent from the last analysis
    let chart = null;
    let busy = false;

    // ---------- reading the form ----------
    function readSituation() {
        const v = id => Number($(id).value);
        const target = v("target"), current = v("current"), down = v("wkts"), overs = v("overs"), extra = v("extra");
        const fields = [["target", 1, 300], ["current", 0, 306], ["wkts", 0, 10], ["overs", 0, 20], ["extra", 0, 5]];
        for (const [id, lo, hi] of fields) {
            const x = $(id).value.trim() === "" ? NaN : v(id);
            if (!Number.isInteger(x) || x < lo || x > hi) {
                return { error: `${$(id).labels[0].textContent} must be a whole number from ${lo} to ${hi}.`, field: id };
            }
        }
        const bowled = overs * 6 + extra;
        if (bowled > TOTAL_BALLS) return { error: "A T20 innings has 20 overs. Check overs bowled.", field: "overs" };
        return { runs_needed: Math.max(target - current, 0), balls: TOTAL_BALLS - bowled, wickets: 10 - down, target, current };
    }

    function updateHint() {
        const s = readSituation();
        $("situation-hint").textContent = s.error ? "20-over chase."
            : s.runs_needed === 0 ? "Target reached."
            : `20-over chase. ${s.runs_needed} needed off ${s.balls} ball${s.balls === 1 ? "" : "s"}.`;
    }

    // ---------- rendering ----------
    function renderScoreboard(st, prob) {
        $("sb-prob").textContent = pct(prob);
        $("sb-bar").style.width = `${prob}%`;
        $("sb-runs").textContent = st.runs_needed;
        $("sb-balls").textContent = st.balls;
        $("sb-overs").textContent = `${oversText(st.balls)} overs`;
        $("sb-rrr").textContent = st.balls ? (st.runs_needed * 6 / st.balls).toFixed(2) : "\u2013";
        $("sb-wkts").textContent = st.wickets;
    }

    function renderIntents(data) {
        const body = $("intent-table").tBodies[0];
        const a = data.analysis;
        if (a.status !== "in_progress") {
            body.innerHTML = `<tr><td colspan="6" class="muted">${a.status === "won" ? "The target is reached. Nothing left to decide." : "No balls or wickets left. The chase is over."}</td></tr>`;
            return;
        }
        body.innerHTML = Object.entries(a.intent_values).map(([intent, v]) => {
            const m = data.intent_model[intent], best = intent === a.recommended_intent;
            return `<tr class="${best ? "is-best" : ""}">
                <td><b>${esc(intent)}</b>${best ? ' <span class="pill">Recommended</span>' : ""}</td>
                <td style="width:32%"><div class="bar"><span style="width:${v}%"></span></div></td>
                <td class="num"><b>${pct(v)}</b></td>
                <td class="num">${m.runs_per_over.toFixed(1)}</td>
                <td class="num">${pct(m.wicket_chance)}</td>
                <td><span class="pill pill--plain">${esc(m.bowling_reply)}</span></td>
            </tr>`;
        }).join("");
    }

    function renderWhatIf(data) {
        $("whatif-table").tBodies[0].innerHTML = data.scenarios.map(s => {
            const cls = s.delta > 0.05 ? "delta-up" : s.delta < -0.05 ? "delta-down" : "muted";
            return `<tr><td>${esc(s.label)}</td><td class="num">${pct(s.win_probability)}</td><td class="num ${cls}">${signed(s.delta)}</td></tr>`;
        }).join("");
    }

    function renderRoute(plan, st) {
        const box = $("route-overs"), facts = $("route-facts");
        if (st.runs_needed === 0) { box.innerHTML = '<p class="muted">Target reached.</p>'; facts.innerHTML = ""; return; }
        if (!plan.found) {
            box.innerHTML = `<p class="error-text">${CrickIQ.icon("alert")} No route: ${st.runs_needed} runs cannot be scored in ${st.balls} balls even with a six every ball.</p>`;
            facts.innerHTML = "";
            return;
        }
        const overs = [];
        const offset = (TOTAL_BALLS - st.balls) % 6;          // balls already bowled in the current over
        let i = 0, overNo = Math.floor((TOTAL_BALLS - st.balls) / 6) + 1;
        while (i < plan.shots.length) {
            const take = overs.length === 0 && offset ? 6 - offset : 6;
            overs.push({ n: overNo++, shots: plan.shots.slice(i, i + take) });
            i += take;
        }
        box.innerHTML = overs.map(o => `<div class="over"><span class="over__n">Over ${o.n}</span>
            <span class="over__balls">${o.shots.map(s => ball(s)).join("")}</span>
            <span class="over__sum">${o.shots.reduce((a, b) => a + b, 0)} runs</span></div>`).join("");
        const counts = {};
        plan.shots.forEach(s => counts[s] = (counts[s] || 0) + 1);
        const mix = [6, 4, 2, 1].filter(s => counts[s]).map(s => `${counts[s]} &times; ${s}`).join(", ");
        const odds = plan.probability > 0 ? Math.round(100 / plan.probability) : null;
        facts.innerHTML = `<span><b>Shot mix</b> ${mix}</span>
            <span><b>All come off</b> ${plan.probability >= 1 ? pct(plan.probability) : odds ? `1 in ${odds.toLocaleString()}` : "under 1 in a million"}</span>
            <span><b>Nodes expanded</b> ${plan.nodes_expanded.toLocaleString()}</span>`;
    }

    function setLoading(on) {
        busy = on;
        $("analyze-btn").disabled = on;
        $("results").setAttribute("aria-busy", on ? "true" : "false");
    }

    // ---------- analysis ----------
    async function analyse() {
        const s = readSituation();
        $("form-error").textContent = "";
        if (s.error) { $("form-error").textContent = s.error; $(s.field).focus(); return; }
        setLoading(true);
        try {
            const body = { runs_needed: s.runs_needed, balls: s.balls, wickets: s.wickets };
            const [chase, whatIf] = await Promise.all([post("/api/chase", body), post("/api/what-if", body)]);
            state = { runs_needed: s.runs_needed, balls: s.balls, wickets: s.wickets };
            advice = chase.analysis.recommended_intent;
            renderScoreboard(state, chase.analysis.win_probability);
            renderIntents(chase);
            renderWhatIf(whatIf);
            renderRoute(chase.plan, state);
            resetSim(chase.analysis.win_probability);
        } catch (err) {
            $("form-error").textContent = err.message;
        } finally {
            setLoading(false);
            toggleSim();
        }
    }

    // ---------- simulator ----------
    function chartReady() { return typeof Chart !== "undefined"; }

    function drawChart() {
        if (!chartReady()) return;
        const labels = sim.points.map(p => p.label);
        const data = sim.points.map(p => p.prob);
        const wicketPts = sim.points.map(p => p.wicket ? 4 : 0);
        if (!chart) {
            chart = new Chart($("sim-chart"), {
                type: "line",
                data: { labels, datasets: [{ data, borderColor: "#1d6b52", backgroundColor: "rgba(29,107,82,.08)", fill: true,
                    tension: .25, borderWidth: 2, pointRadius: wicketPts, pointBackgroundColor: "#b4232a", pointBorderColor: "#b4232a" }] },
                options: {
                    responsive: true, maintainAspectRatio: false, animation: { duration: 250 },
                    plugins: { legend: { display: false },
                        tooltip: { callbacks: { label: c => `Win ${c.parsed.y.toFixed(1)}%${sim.points[c.dataIndex].wicket ? " (wicket)" : ""}` } } },
                    scales: {
                        y: { min: 0, max: 100, ticks: { callback: v => `${v}%`, color: "#5f6d66" }, grid: { color: "#ebeae2" } },
                        x: { ticks: { color: "#5f6d66", maxTicksLimit: 12 }, grid: { display: false }, title: { display: true, text: "Overs", color: "#5f6d66" } },
                    },
                },
            });
        } else {
            chart.data.labels = labels;
            chart.data.datasets[0].data = data;
            chart.data.datasets[0].pointRadius = wicketPts;
            chart.update();
        }
    }

    function resetSim(prob) {
        if (!state) return;
        sim = { ...state, points: [{ label: oversText(TOTAL_BALLS - state.balls), prob, wicket: false }], finished: state.runs_needed === 0 || state.balls === 0 || state.wickets === 0 };
        $("ball-log").innerHTML = "";
        const st = $("sim-status");
        st.className = "sim-status";
        st.textContent = sim.finished ? "This chase is already decided." : "Bowl a ball to start the simulation from the current situation.";
        toggleSim();
        drawChart();
    }

    function toggleSim() {
        const off = !sim || sim.finished || busy;
        $("ball-btn").disabled = off;
        $("over-btn").disabled = off;
    }

    function currentIntent() {
        if ($("follow-advice").checked && advice) return advice;
        return document.querySelector('input[name="intent"]:checked').value;
    }

    async function bowl() {
        const r = await post("/api/simulate", { runs_needed: sim.runs_needed, balls: sim.balls, wickets: sim.wickets, intent: currentIntent() });
        sim.runs_needed = r.runs_needed; sim.balls = r.balls_left; sim.wickets = r.wickets_left; sim.finished = r.finished;
        sim.points.push({ label: oversText(TOTAL_BALLS - sim.balls), prob: r.win_probability, wicket: r.outcome === "W" });
        $("ball-log").insertAdjacentHTML("beforeend", ball(r.outcome, "is-new"));
        const st = $("sim-status");
        if (r.finished) {
            const won = r.runs_needed === 0;
            st.className = `sim-status ${won ? "is-won" : "is-lost"}`;
            const margin = r.runs_needed - 1;      // runs short of a tie
            st.textContent = won ? `Chase won with ${sim.balls} ball${sim.balls === 1 ? "" : "s"} to spare.`
                : margin === 0 ? "Scores level: the match is tied, so the chase is not won."
                : `Chase lost by ${margin} run${margin === 1 ? "" : "s"}.`;
        } else {
            st.className = "sim-status";
            st.textContent = `${r.runs_needed} needed off ${r.balls_left}, ${r.wickets_left} wicket${r.wickets_left === 1 ? "" : "s"} in hand. Win probability ${pct(r.win_probability)}. Bowler went with ${r.bowling_plan.toLowerCase()}.`;
        }
        if (r.over_complete && $("follow-advice").checked && !r.finished) {
            const a = await post("/api/chase", { runs_needed: sim.runs_needed, balls: sim.balls, wickets: sim.wickets });
            advice = a.analysis.recommended_intent;
        }
        return r;
    }

    async function run(n) {
        if (!sim || sim.finished) return;
        busy = true; toggleSim();
        try {
            for (let i = 0; i < n && !sim.finished; i++) {
                const r = await bowl();
                if (n > 1 && r.over_complete) break;
            }
            drawChart();
        } catch (err) {
            $("sim-status").className = "sim-status is-lost";
            $("sim-status").textContent = err.message;
        } finally {
            busy = false; toggleSim();
        }
    }

    form.addEventListener("submit", e => { e.preventDefault(); analyse(); });
    form.addEventListener("input", updateHint);
    $("ball-btn").addEventListener("click", () => run(1));
    $("over-btn").addEventListener("click", () => run(6));
    $("reset-btn").addEventListener("click", () => sim && resetSim(sim.points[0].prob));
    updateHint();
    analyse();
})();
