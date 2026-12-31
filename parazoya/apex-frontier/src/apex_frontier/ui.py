import copy
import json
from pathlib import Path

from . import CONTRACT_VERSION, INTEROP_VERSION, __version__
from .common import canonical_json, sha256_text
from .contracts import contract_manifest
from .convergence import run_convergence_chain, run_convergence_suite
from .simulator import CAMPAIGNS, run_campaign, run_campaign_suite


def evidence_dossier(report: dict) -> dict:
    return {
        "dossier_schema": "parazoya.apex.frontier.evidence-dossier.v1",
        "product": "PARAZOYA APEX Frontier",
        "version": __version__,
        "architecture_contract": CONTRACT_VERSION,
        "interop_contract": INTEROP_VERSION,
        "simulated": True,
        "report_sha256": sha256_text(canonical_json(report)),
        "contract_manifest": contract_manifest(),
        "assurance_boundary": "Offline synthetic demonstrator; process isolation only; no hardware isolation, formal proof, certification, or flight readiness.",
        "report": copy.deepcopy(report),
    }


def _report_summary(report: dict) -> dict:
    return {
        "scenario": report.get("scenario"),
        "status": report.get("status"),
        "expected_status": report.get("expected_status"),
        "seed": report.get("seed"),
        "checks": report.get("checks", {}),
        "reproducibility_hash": report.get("reproducibility_hash"),
    }


def build_command_center(campaign: str | None = None, verification_mode: str = "frontier", seed: int = 1001, include_suite: bool = True) -> dict:
    if campaign is not None and campaign not in CAMPAIGNS:
        raise ValueError(f"unknown campaign: {campaign}")
    selected = run_campaign(campaign or "normal_execution", verification_mode, seed)
    if include_suite:
        suite = run_campaign_suite(verification_mode, seed)
        reports = {report["scenario"]: report for report in suite["campaigns"]}
        reports[selected["scenario"]] = selected
        campaign_summaries = [_report_summary(report) for report in suite["campaigns"]]
        all_expected = suite["all_expected"]
    else:
        reports = {selected["scenario"]: selected}
        campaign_summaries = [_report_summary(selected)]
        all_expected = selected["checks"]["expected_status_met"] and selected["checks"]["scenario_check"]
    convergence = run_convergence_suite(verification_mode) if include_suite else {"nominal": run_convergence_chain(verification_mode=verification_mode)}
    return {
        "product": "PARAZOYA APEX Frontier",
        "version": __version__,
        "architecture_contract": CONTRACT_VERSION,
        "interop_contract": INTEROP_VERSION,
        "simulated": True,
        "verification_mode": verification_mode,
        "seed": seed,
        "selected": selected,
        "campaigns": reports,
        "campaign_summaries": campaign_summaries,
        "campaigns_all_expected": all_expected,
        "convergence": convergence,
        "contract_manifest": contract_manifest(),
    }


def render_command_center(data: dict) -> str:
    payload = json.dumps(data, sort_keys=True, separators=(",", ":")).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PARAZOYA APEX Frontier — Mission Command Center</title>
<style>
:root{color-scheme:dark;--bg:#08111f;--panel:#101e31;--line:#29415e;--text:#e6eef8;--muted:#9fb2c8;--ok:#55d6a5;--warn:#ffc857;--bad:#ff6b6b;--accent:#7cc7ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 system-ui,-apple-system,Segoe UI,sans-serif}header{padding:22px 28px;border-bottom:1px solid var(--line);background:#0c1829}header h1{margin:0 0 6px;font-size:22px}header p{margin:3px 0;color:var(--muted)}nav{display:flex;gap:8px;flex-wrap:wrap;padding:12px 28px;border-bottom:1px solid var(--line)}button,select{background:#162b45;color:var(--text);border:1px solid var(--line);border-radius:6px;padding:8px 11px;cursor:pointer}button:hover,select:hover{border-color:var(--accent)}main{padding:20px 28px;max-width:1500px;margin:auto}.view{display:none}.view.active{display:block}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}.card{background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:14px;margin-bottom:14px}.card h2,.card h3{margin:0 0 10px;font-size:16px}.metric{font-size:25px;font-weight:700;margin:5px 0}.muted{color:var(--muted)}.ok{color:var(--ok)}.warn{color:var(--warn)}.bad{color:var(--bad)}table{border-collapse:collapse;width:100%;margin-top:8px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}th{color:var(--muted);font-weight:600}td.num,th.num{text-align:right}.bar{height:8px;background:#24384e;border-radius:5px;overflow:hidden;margin:5px 0}.bar>span{display:block;height:100%;background:var(--accent)}pre{white-space:pre-wrap;word-break:break-word;background:#091422;border:1px solid var(--line);border-radius:6px;padding:10px;max-height:420px;overflow:auto}.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin:10px 0}.pill{display:inline-block;border:1px solid var(--line);border-radius:20px;padding:3px 9px;margin:2px}.chain{display:flex;gap:7px;flex-wrap:wrap}.chain .step{border:1px solid var(--line);border-radius:6px;padding:8px;min-width:145px}.step .status{font-weight:700;margin-top:4px}.record{cursor:pointer}.record:hover{background:#172b43}.hidden{display:none!important}footer{padding:18px 28px;color:var(--muted);border-top:1px solid var(--line)}a{color:var(--accent)}
</style>
</head>
<body>
<header><h1>PARAZOYA APEX Frontier <span class="pill">4.0.0</span></h1><p>Mission Command Center · offline synthetic digital twin · <strong>not flight software</strong></p><p id="subtitle"></p></header>
<nav><button data-view="overview">Overview</button><button data-view="campaigns">Fault campaigns</button><button data-view="evidence">Evidence provenance</button><button data-view="timeline">Audit & replay</button><button data-view="convergence">Recovery workflow</button><button data-view="dossier">Evidence dossier</button></nav>
<main>
<section id="overview" class="view active"><div class="grid" id="metrics"></div><div class="card"><h2>Synthetic mission state</h2><div id="state"></div></div><div class="grid"><div class="card"><h2>Adaptive trust dimensions</h2><div id="trust"></div></div><div class="card"><h2>Independent verifier quorum</h2><div id="quorum"></div></div></div><div class="card"><h2>Mission objectives</h2><div id="objectives"></div></div></section>
<section id="campaigns" class="view"><div class="card"><h2>Executed adversarial campaigns</h2><p class="muted">Each selection replays an actual offline execution report. Fault injection is synthetic and never controls hardware.</p><div class="row"><select id="campaign-select"></select><button id="load-campaign">Load report</button></div><div id="campaign-summary"></div></div><div class="card"><h2>Campaign result matrix</h2><div id="campaign-matrix"></div></div></section>
<section id="evidence" class="view"><div class="card"><h2>Hash-chained evidence provenance</h2><p class="muted">Select a record to inspect its payload, causal parent, and hash chain. Quarantine records remain visible in history.</p><div id="evidence-list"></div></div><div class="card"><h2>Record inspector</h2><pre id="record-inspector">Select an evidence record.</pre></div></section>
<section id="timeline" class="view"><div class="card"><h2>Decision and authority audit</h2><div class="row"><button id="replay">Replay audit</button><span id="replay-status" class="muted"></span></div><div id="timeline-list"></div></div><div class="card"><h2>Authority-state trace</h2><div id="authority-trace"></div></div></section>
<section id="convergence" class="view"><div class="card"><h2>Cross-product recovery chain</h2><p class="muted">NOVA observation → DIAMOND obligation → APEX replanning → independent verification → controlled restoration. Mocks only; TITAN remains sole orchestrator.</p><div id="convergence-chain"></div></div><div class="card"><h2>Injected transition failures</h2><div id="convergence-failures"></div></div></section>
<section id="dossier" class="view"><div class="card"><h2>Exportable enterprise evidence dossier</h2><p class="muted">The export contains the selected actual report, its SHA-256, versioned contract manifest, and explicit assurance boundaries.</p><div class="row"><select id="dossier-select"></select><button id="export-dossier">Export JSON dossier</button></div><pre id="dossier-preview"></pre></div><div class="card"><h2>Assurance boundary</h2><p>OS-process verifier separation is implemented. Hardware isolation, safety-computer independence, formal verification, aerospace certification, independent qualification, and flight readiness are <strong>not claimed</strong>.</p></div></section>
</main>
<footer>PARAZOYA APEX Frontier · standard-library offline demonstrator · all metrics originate from embedded executed reports.</footer>
<script id="frontier-data" type="application/json">__PAYLOAD__</script>
<script>
const DATA=JSON.parse(document.getElementById('frontier-data').textContent);
const $=id=>document.getElementById(id);let selected=DATA.selected;let replayTimer=null;
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const statusClass=s=>(['VERIFIED','RECOVERY_VERIFIED'].includes(s)?'ok':(['BLOCKED'].includes(s)?'bad':'warn'));
function table(headers,rows){return '<table><thead><tr>'+headers.map(h=>'<th>'+esc(h)+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map(c=>'<td>'+c+'</td>').join('')+'</tr>').join('')+'</tbody></table>';}
function showView(id){document.querySelectorAll('.view').forEach(v=>v.classList.toggle('active',v.id===id));document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('active',b.dataset.view===id));}
document.querySelectorAll('nav button').forEach(b=>b.addEventListener('click',()=>showView(b.dataset.view)));
function renderOverview(){const r=selected,s=r.final_state,a=r.authority,t=r.trust,v=r.verifier;$('subtitle').textContent=`${DATA.product} ${DATA.version} · mode=${DATA.verification_mode} · seed=${DATA.seed} · simulated=true`;$('metrics').innerHTML=[['Mission status',r.status],['Authority',`${a.level} / epoch ${a.epoch}`],['Trust ceiling',`${t.ceiling} (${t.level})`],['Verifier quorum',`${v.available??0}/${v.count??0} available · q=${v.quorum??0}`],['Evidence records',r.evidence.records.length],['Timeline events',r.timeline.events.length]].map(([k,val])=>`<div class="card"><h3>${esc(k)}</h3><div class="metric ${statusClass(r.status)}">${esc(val)}</div></div>`).join('');$('state').innerHTML=table(['Field','Value'],Object.entries(s).map(([k,val])=>[esc(k),esc(typeof val==='object'?JSON.stringify(val):val)]));$('trust').innerHTML=Object.entries(t.dimensions||{}).map(([k,val])=>`<div>${esc(k)} <span class="muted">${val}</span><div class="bar"><span style="width:${Math.round(val*100)}%"></span></div></div>`).join('')||'<span class="muted">No adaptive dimensions in this reference mode.</span>';$('quorum').innerHTML=v.history&&v.history.length?table(['Request','Allowed','Quorum','Reasons'],v.history.map(h=>[esc(h.request_id||''),esc(h.allowed),esc(h.quorum??''),esc((h.reasons||[]).join(', '))])):'<span class="muted">No continuity request in this report.</span>';$('objectives').innerHTML=table(['Objective','Status'],Object.entries(r.objectives.objectives||{}).map(([k,val])=>[esc(k),`<span class="${statusClass(val)}">${esc(val)}</span>`]))||'<span class="muted">No objective assessment recorded.</span>';}
function renderCampaigns(){$('campaign-select').innerHTML=DATA.campaign_summaries.map(c=>`<option value="${esc(c.scenario)}">${esc(c.scenario)} — ${esc(c.status)}</option>`).join('');$('campaign-select').value=selected.scenario;$('dossier-select').innerHTML=$('campaign-select').innerHTML;$('dossier-select').value=selected.scenario;$('campaign-matrix').innerHTML=table(['Scenario','Expected','Actual','Seed','Checks'],DATA.campaign_summaries.map(c=>[esc(c.scenario),esc(c.expected_status),`<span class="${statusClass(c.status)}">${esc(c.status)}</span>`,esc(c.seed),esc(Object.entries(c.checks||{}).map(([k,v])=>`${k}:${v}`).join('; '))]));loadCampaign($('campaign-select').value);}
function loadCampaign(name){selected=DATA.campaigns[name]||DATA.selected;renderOverview();renderEvidence();renderTimeline();renderConvergence();renderDossier();$('campaign-summary').innerHTML=`<h3>${esc(selected.scenario)}</h3><p>Expected <strong>${esc(selected.expected_status)}</strong>; actual <span class="${statusClass(selected.status)}">${esc(selected.status)}</span>; seed ${esc(selected.seed)}.</p><pre>${esc(JSON.stringify(selected.checks,null,2))}</pre>`;}
$('load-campaign').addEventListener('click',()=>loadCampaign($('campaign-select').value));
$('dossier-select').addEventListener('change',()=>{$('campaign-select').value=$('dossier-select').value;loadCampaign($('dossier-select').value);});
function renderEvidence(){const records=selected.evidence.records;$('evidence-list').innerHTML=table(['Seq','Subject','Status','Tick','Record / previous hash'],records.map((r,i)=>`<tr class="record" data-index="${i}"><td>${r.sequence}</td><td>${esc(r.subject)}</td><td class="${statusClass(r.status)}">${esc(r.status)}</td><td>${r.observed_tick}</td><td><code>${esc(r.record_id)}</code><br><span class="muted">prev ${esc((r.previous_hash||'').slice(0,16))}…</span></td></tr>`).join(''));document.querySelectorAll('.record').forEach(row=>row.addEventListener('click',()=>{$('record-inspector').textContent=JSON.stringify(records[Number(row.dataset.index)],null,2);}));}
function renderTimeline(){const events=selected.timeline.events;$('timeline-list').innerHTML=table(['Seq','Tick','Type','Actor','Status','Epoch / level'],events.map((e,i)=>`<tr data-event="${i}"><td>${e.sequence}</td><td>${e.tick}</td><td>${esc(e.type)}</td><td>${esc(e.actor)}</td><td class="${statusClass(e.status)}">${esc(e.status)}</td><td>${e.authority_epoch} / ${esc(e.authority_level)}</td></tr>`).join(''));$('authority-trace').innerHTML=table(['Seq','Tick','Epoch','Level','Status'],selected.timeline.authority_trace.map(e=>[e.sequence,e.tick,e.authority_epoch,esc(e.authority_level),`<span class="${statusClass(e.status)}">${esc(e.status)}</span>`]));}
$('replay').addEventListener('click',()=>{if(replayTimer)clearInterval(replayTimer);let i=0;document.querySelectorAll('#timeline-list tr[data-event]').forEach(r=>r.style.background='');replayTimer=setInterval(()=>{const rows=document.querySelectorAll('#timeline-list tr[data-event]');rows.forEach(r=>r.style.background='');if(i<rows.length){rows[i].style.background='#21415f';$('replay-status').textContent=`Replaying event ${i+1} of ${rows.length}: ${eventsSafe(i)}`;}else{clearInterval(replayTimer);replayTimer=null;$('replay-status').textContent='Replay complete; audit hashes remain unchanged.';}i++;},350);});function eventsSafe(i){return selected.timeline.events[i]?.type||'';}
function renderConvergence(){const c=DATA.convergence;const nominal=c.nominal;$('convergence-chain').innerHTML=nominal.chain&&nominal.chain.length?`<div class="chain">${nominal.chain.map(s=>`<div class="step">${esc(s.step)}<div class="status ${statusClass(s.status)}">${esc(s.status)}</div></div>`).join('')}</div><pre>${esc(JSON.stringify(nominal.checks,null,2))}</pre>`:'<span class="muted">No convergence chain in this view.</span>';$('convergence-failures').innerHTML=(c.failure_variants||[]).map(r=>`<div class="card"><strong>${esc(r.scenario)}</strong> — <span class="${statusClass(r.status)}">${esc(r.status)}</span><div class="muted">${esc(r.chain?.map(s=>s.step).join(' → ')||'')}</div></div>`).join('')||'<span class="muted">Single-chain mode.</span>';}
function renderDossier(){$('dossier-preview').textContent=JSON.stringify({product:DATA.product,version:DATA.version,selected:selected.scenario,report_sha256:selected.reproducibility_hash,contracts:DATA.contract_manifest},null,2);}
$('export-dossier').addEventListener('click',()=>{const dossier={dossier_schema:'parazoya.apex.frontier.evidence-dossier.v1',product:DATA.product,version:DATA.version,architecture_contract:DATA.architecture_contract,interop_contract:DATA.interop_contract,simulated:true,report_sha256:selected.reproducibility_hash,contract_manifest:DATA.contract_manifest,assurance_boundary:'Offline synthetic demonstrator; process isolation only; no hardware isolation, formal proof, certification, or flight readiness.',report:selected};const blob=new Blob([JSON.stringify(dossier,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`apex-frontier-${selected.scenario}-dossier.json`;a.click();URL.revokeObjectURL(url);});
renderOverview();renderCampaigns();renderEvidence();renderTimeline();renderConvergence();renderDossier();
</script>
</body>
</html>
""".replace("__PAYLOAD__", payload)


def write_command_center(path: str | Path, campaign: str | None = None, verification_mode: str = "frontier", seed: int = 1001, include_suite: bool = True) -> Path:
    data = build_command_center(campaign, verification_mode, seed, include_suite)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_command_center(data), encoding="utf-8")
    return destination
