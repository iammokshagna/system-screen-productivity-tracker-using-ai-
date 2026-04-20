let srv = "http://localhost:5050";
let agCache = [];
let sel = null;
let tmr = null;
let curFilter = "all";
let seenWarnings = new Set();

const el = id => document.getElementById(id);

document.getElementById("connBtn").addEventListener("click", () => {
  srv = el("srvUrl").value.trim();
  st();
});

function st() {
  if (tmr) clearInterval(tmr);
  fd();
  tmr = setInterval(fd, 4000);
}

async function fd() {
  try {
    let [sRes, aRes] = await Promise.all([
      fetch(srv + "/api/stats"),
      fetch(srv + "/api/agents")
    ]);

    if (!sRes.ok || !aRes.ok) throw new Error();

    let stats = await sRes.json();
    let agents = await aRes.json();

    agCache = agents;

    upStats(stats, agents);
    rAg();
    upSt(true);
    chkWarnings(agents);

    if (sel) ldEv(sel);

  } catch (e) {
    upSt(false);
  }
}

function upSt(ok) {
  let lbl = el("stLbl");
  lbl.textContent = ok ? "Live" : "Offline";
  lbl.className = ok ? "status-live" : "status-off";
}

function upStats(stats, agents) {
  let offline = stats.total_agents - stats.online;
  el("stTotal").textContent   = stats.total_agents;
  el("stOnline").textContent  = stats.online;
  el("stWarns").textContent   = stats.warnings_today;
  el("stOffline").textContent = offline;
}

function setFilter(f, btn) {
  curFilter = f;
  document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
  btn.classList.add("active");
  rAg();
}

function rAg() {
  let root = el("agBox");

  let list = curFilter === "all"
    ? agCache
    : agCache.filter(a => a.status === curFilter);

  if (!list.length) {
    root.innerHTML = "<p class='empty'>No machines found.</p>";
    return;
  }

  root.innerHTML = list.map(a => `
    <div class="agent ${a.status} ${sel === a.name ? 'selected' : ''}" onclick="pkAg('${a.name}')">
      <div class="agent-top">
        <div>
          <strong>${a.name}</strong>
          <small>${a.current_window || "No data"}</small>
        </div>
        <span class="pill ${a.status}">${a.status}</span>
      </div>
      <div class="agent-bot">
        <span class="wcnt">${a.warning_count} warnings</span>
        <span class="lseen">${fmtTime(a.last_seen)}</span>
      </div>
    </div>
  `).join("");
}

function pkAg(n) {
  sel = n;
  el("evTitle").textContent = n;
  rAg();
  ldEv(n);
}

async function ldEv(n) {
  try {
    let res = await fetch(`${srv}/api/agents/${encodeURIComponent(n)}/events?limit=60`);
    if (!res.ok) return;
    let data = await res.json();
    rEv(data);
  } catch (e) {}
}

function rEv(evs) {
  let root = el("evBox");

  if (!evs.length) {
    root.innerHTML = "<p class='empty'>No events yet.</p>";
    return;
  }

  root.innerHTML = evs.map(e => `
    <div class="ev-row">
      <span class="ev-time">${fmtTime(e.timestamp)}</span>
      <span class="badge ${e.type}">${e.type}</span>
      <span class="ev-win" title="${e.window}">${e.window}</span>
    </div>
  `).join("");
}

function chkWarnings(agents) {
  agents.forEach(a => {
    if (a.status === "warning") {
      let key = `${a.name}-${a.last_seen}`;
      if (!seenWarnings.has(key)) {
        seenWarnings.add(key);
        shPop(a);
      }
    }
  });
}

function shPop(agent) {
  el("popTitle").textContent = `Off-task: ${agent.name}`;
  el("popTxt").textContent = `"${agent.name}" is using:\n${agent.current_window}\n\nShould be in VS Code.`;
  el("popImg").style.display = "none";
  el("pop").classList.remove("hidden");
  fetchShot(agent.name);
}

async function fetchShot(name) {
  try {
    let res = await fetch(`${srv}/api/agents/${encodeURIComponent(name)}/events/0/screenshot`);
    let data = await res.json();
    if (data.screenshot) {
      el("popImg").src = "data:image/png;base64," + data.screenshot;
      el("popImg").style.display = "block";
    }
  } catch (e) {}
}

function hdPop() {
  el("pop").classList.add("hidden");
  el("popImg").src = "";
}

function fmtTime(iso) {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });
  } catch(e) { return iso; }
}

window.onload = st;
