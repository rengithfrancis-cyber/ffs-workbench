import {plotAxes, studyPlotModel, studyPlotSvg, studyPlotDetail} from './study-plots.mjs';
import {needsA1, geometryBinding, withManualCoefficients, dataSession, applyCaseData, xiContext, withManualXi} from './study-data.mjs';
import {PROPERTY_PRESET_IDS, convertAssessmentExtras, convertAssessmentUnits, convertGrowthLaw, examplePropertyOptions, formatSignificant, parseCasePolynomial, pressureFactor, shiftDecimal, sifFactor} from './property-options.mjs';
import {MAX_CASES, LABEL_LIMIT, studyVariables, unitLabels, createStudy, baselineCase, parseCaseValues, variableNote, variableCases, addCase, replaceCase, renameCase, removeCase, caseCalculation, validateStudy, studyRequest, changedInputs, caseSummary, studyExport, describeValidationError, SAVED_PAGE_SIZE, saveCommand, retryKey, editableCopy, savedStudyExport, isOriginalPreviewNote, pageText, saveErrorMessage} from './studies.mjs';
const $ = (selector) => document.querySelector(selector);
const esc = (s) => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const fmt = (n, digits = 4) => Number(n).toLocaleString('en-US', {maximumFractionDigits:digits});
// P1-1 display policy (owner decision 2026-10-17): summaries show four significant figures with the exact
// value in the title; the stored value, payloads, records and exports keep full precision. K and Kmat
// display in ksi√in whenever the calculation unit is psi√in (the API contract stays psi√in).
const sig = (v, d = 4) => formatSignificant(v, d);
const exact = (v, d = 4, unit = '') => v == null ? '—' : `<span class="exact" title="${v}${unit ? ' ' + unit : ''}">${sig(v, d)}</span>`;
const kShow = (v, unit, d = 4) => v == null ? '—' : unit === 'psi√in' ? `<span class="exact" title="${v} psi√in">${sig(v / 1000, d)}</span>` : exact(v, d, unit);
const kLabel = (unit) => unit === 'psi√in' ? 'ksi√in' : unit;
// Tool editors: a [data-kfield] input displays/accepts ksi√in in US; the form state stays psi√in.
function toolValue(el, f) {
  const v = el.type === 'number' ? (el.value === '' ? null : Number(el.value)) : el.value;
  return el.dataset.kfield != null && v != null && (f.unit_system || state.inputs.unit_system) !== 'SI' ? Number(shiftDecimal(v, 3)) : v;
}
function kmatNum(prefix, f, label = 'Fracture toughness, Kmat') {
  const si = (f.unit_system || state.inputs.unit_system) === 'SI';
  const v = f.toughness == null ? '' : si ? f.toughness : shiftDecimal(f.toughness, -3);
  return `<div><label for="${prefix}-toughness">${esc(label)} (${si ? 'MPa√m' : 'ksi√in'})</label><input id="${prefix}-toughness" data-${prefix}="toughness" data-kfield="1" type="number" step="any" value="${v}"></div>`;
}
const clone = (v) => structuredClone(v);
// 0.99.59 (EDR-H96): the version this page was built with. The release bump changes it with APP_VERSION (tests/test_frontend_version.py
// holds them equal). Every server reply carries X-FFS-Version; a different value means the workbench was updated while this page was
// open, and the page says so and offers a reload instead of showing the server's version as its own.
const FRONTEND_VERSION='0.99.77';
const state = {session:{mode:'open',user:null}, audit:null, users:null, policy:null, policyChecks:null, policyDraft:null, materialReference:null, library:null, libraryDraft:null, loadCases:null, solutionGuide:null, solutionSelection:null, level3:null, tearing:null, level3Studies:null, catalog:null, example:null, inputs:null, result:null, tab:'assessment', generation:0, busy:false, mode:'home', workspace:{}, dev:null, devTab:'overview', showArchived:false, allProjects:[],
  projects:[], drafts:[], runs:[], draft:null, title:'', basis:{}, revisions:[], dirty:false, snapshot:null, selectedRuns:[], comparison:null, coefficients:{mode:'example'}, fad:null, fadCurve:null, teeJunction:null, lookup:null, pressureReference:'automatic', pressureSif:'example_g0', crackLength:'finite', crackType:'surface', circumferential:null, sphere:null, plate:null, embedded:null, nozzle:null, bar:null, ring:null, fillet:null, remainingLife:null, lbbOptions:null, characterization:null, characterizationPreview:null, material:{mode:'supplied'}, profiles:{residual:{mode:'uniform'},secondary:{mode:'none'}}, applicability:{declarations:{},reviews:{}}, screening:null,
  study:null, studyResult:null, studyGeneration:0, studyBusy:false, studyError:null, studyStale:false, studyCase:null, studyVariable:'pressure', studyPlotOptions:{axis:'case',unitSystem:'US',caseId:null},
  toolPreviews:{}, toolRuns:null, toolRunOpen:null, toolRunsProject:'',
  savedList:null, savedFilter:'', savedOffset:0, savedListGeneration:0, savedListBusy:false, savedListError:null,
  savedRecord:null, savedOpenGeneration:0, savedOpenBusy:false, studySaveBusy:false, studySaveError:null, studyPendingSave:null, studySavedAs:null};

async function api(path, options = {}) {
  // 0.99.31 (PE comment C-5): the browser's "Failed to fetch" means no response arrived; say so in the workbench's words.
  let response;
  try { response = await fetch(path, {headers:{'Content-Type':'application/json'}, ...options}); }
  catch { throw new Error('No response from the workbench server: the network connection was interrupted, the server is restarting, or the sign-in session has ended. Reload the page and try again.'); }
  noteServerVersion(headerVersion(response));                                                   // 0.99.59 (EDR-H96)
  let data;
  try { data = await response.json(); }
  catch { throw new Error(`The workbench server returned an unreadable response (HTTP ${response.status}). Reload the page and try again.`); }
  // P1-4: every tool calculate response carries its id and fingerprint; retain the exact request so
  // a later save sends what was previewed (the server recalculates and verifies the fingerprint).
  if (response.ok && data && data.tool && data.fingerprint && options.method === 'POST' && !path.startsWith('/api/tool-runs')) {
    try { state.toolPreviews[data.tool] = {request: JSON.parse(options.body), fingerprint: data.fingerprint}; } catch {}
  }
  if (!response.ok) {
    if (response.status === 401 && path !== '/api/auth/login' && typeof document !== 'undefined') { state.session.user = null; renderIdentity(); openSignIn(); }
    const message = typeof data.detail === 'string' ? data.detail : (data.detail || []).map(v => `${v.loc?.slice(1).join('.')}: ${v.msg}`).join('; ');
    throw new Error(message || 'The calculation service could not complete this request.');
  }
  return data;
}
function showError(error) {
  $('#error').hidden=false;$('#error').textContent=(error.message);
  const dialog=$('dialog[open]');
  if(dialog){
    let note=dialog.querySelector('.dialog-error');
    if(!note){
      note=document.createElement('p');note.className='dialog-error error-banner';note.setAttribute('role','alert');
      const heading=dialog.querySelector('h2');
      if(heading)heading.after(note);else dialog.querySelector('form').prepend(note);
    }
    note.hidden=false;note.textContent=(error.message);
    note.scrollIntoView({block:'nearest',inline:'nearest'});
  }
}
function clearError() { $('#error').hidden=true;document.querySelectorAll('.dialog-error').forEach(e=>e.hidden=true); }
function status(message) { $('#status').textContent=(message); queueBannerRefresh(); }
// 0.99.59 (EDR-H96): a stale page. The server's version arrives on every reply (and on /api/health when the tab becomes visible again);
// the first value that differs from this page's raises a non-blocking notice with a reload that keeps the work: an unsaved new
// assessment is already kept in this browser (savePending), and unsaved edits to a saved draft are saved first.
function versionLabel(){const short=v=>'v'+String(v||'').split('.').slice(0,2).join('.');return `<span title="This page runs ${esc(FRONTEND_VERSION)}">${short(FRONTEND_VERSION)}</span>${state.staleFrontend?` <span class="version-stale" title="The server runs ${esc(state.staleFrontend.server)}">· update available</span>`:''}`;}
function headerVersion(response){try{return response&&response.headers&&typeof response.headers.get==='function'?response.headers.get('X-FFS-Version'):null;}catch(e){return null;}}
function noteServerVersion(server){
  if(!server||server===FRONTEND_VERSION||(state.staleFrontend&&state.staleFrontend.server===server))return;
  state.staleFrontend={server,seen_at:new Date().toISOString()};state.staleFrontendDismissed=false;
  document.querySelectorAll('.status-strip .version').forEach(v=>{v.innerHTML=versionLabel();});
  renderUpdateBanner();
}
// 0.99.61 (Codex R-85/R-86): the notice lists what is unsaved on this page and what the reload does to each item, never a blanket
// assurance; it is refreshed as editing goes on (queueBannerRefresh from the edit listener, status() and render()). A save-and-reload is
// bound to the edit generation and the record it started from: anything typed or opened during the save keeps the page.
function unsavedWork(){
  const items=[];
  if(state.pending)items.push({what:'the unsaved new assessment',fate:'kept in this browser and offered again after the reload',kept:true});
  if(state.draft&&state.dirty)items.push({what:'unsaved edits to the saved draft',fate:'saved as a revision first by “Save the draft and reload”; lost by “Reload now”',save:true});
  if(state.study&&!studySavedCurrent())items.push({what:'the working study',fate:'lost on reload unless it is saved first'});
  if(typeof document!=='undefined')document.querySelectorAll('dialog[open]').forEach(d=>{if(!['about-dialog','confirm-dialog','signin-dialog'].includes(d.id))items.push({what:dialogLabel(d),fate:'closed and its entries lost on reload'});});
  items.push(...stagedByState());                                                                   // 0.99.64/0.99.65 (R-85): staged helper work, by its owner's state
  for(const tab of changedToolForms())items.push({what:`inputs changed or selected in the ${toolLabel(tab)} calculator`,fate:'not kept across a reload (a saved tool run is kept on the server)'});
  items.push(...editLedgerItems(items));                                                            // 0.99.65 (R-85): every other edited control, by what its edit changed
  return items;
}
// 0.99.65 (Codex R-85, fourth repair): a touched tab is never taken as covered by a dirty draft or a kept new assessment. Each edited
// control is recorded (recordEdit) with its owner (ownerOf: a staging helper, a card, a calculator, a dialog, or the assessment itself)
// and, once its handlers have run (settleEdits), with what the edit changed: the content a draft save or the kept assessment carries
// ("carried"), the owner's staging state ("staged": that state decides what the notice says), or nothing in state ("dom": the entry
// lives only in the control and is listed while the control still holds it). Nothing is inferred from the tab the control sits in.
function libraryDefaults(){
  return {material:{name:'',specification:'',product_form:'',material_group:'',material_class:'unknown',unit_system:'US',yield_rt:'',tensile_rt:'',modulus:'',modulus_note:'',provenance:{source:'',edition:'',reference:'',note:''},notes:''},
    procedure:{name:'',process:'SMAW',heat_input_bound:'average',arc_current:'',arc_voltage:'',travel_speed:'',unit_system:'US',pwht:false,pwht_note:'',weld_yield_strength:'',weld_yield_basis:'',provenance:{source:'',edition:'',reference:'',note:''},notes:''}};
}
// The staging owners the draft never saves: what the notice says, the fate, whether the owner's state holds staged work, and the owner's
// state snapshot used to classify an edit. Owners without `what` (study, comment, review, issuance) are listed by unsavedWork itself.
const STAGED={
  characterization:{what:'measured-flaw entries (9.3.6) not yet applied to a and c',fate:'not part of the draft; lost on reload unless applied first',
    staged:()=>{const d=state.characterizationDraft;return !!d&&JSON.stringify(d)!==JSON.stringify(state.characterization||characterizationDefaults());},snapshot:()=>JSON.stringify(state.characterizationDraft||null)},
  flaws:{what:'multiple-flaw rows (9.3.6.5) not yet grouped and used',fate:'not part of the draft; lost on reload unless grouped and applied first',
    staged:()=>{const rows=state.multipleFlaws||[],g=(state.characterization&&state.characterization.flaw_group&&state.characterization.flaw_group.flaws)||[];return !!rows.length&&JSON.stringify(rows)!==JSON.stringify(g);},snapshot:()=>JSON.stringify(state.multipleFlaws||null)},
  // 0.99.66 (Codex R-85): owners edited in place compare their complete editable state (fields) with the baseline taken when the object
  // was first seen (ownerChanged), so every field counts, a revert clears the item, and a recorded submit (clearSent) clears it too.
  profile:{what:'primary-stress profile points, source or choices (9B.2.2.3) not yet applied to σ0–σ4',fate:'not part of the draft; lost on reload unless fitted and applied first',
    object:()=>state.profileBuilder,fields:['method','x_basis','text','source','membrane_stress','bending_stress'],staged:()=>ownerChanged('profile')||!!(state.profileBuilder&&state.profileBuilder.result)},
  toughness:{what:'Charpy and temperature helper entries (9F.1–9F.4, T_local) not in the assessment',fate:'not part of the draft; lost on reload — note the converted values or set the temperature first',
    object:()=>state.toughnessHelper,fields:['cv','tt','t','tlocal'],staged:()=>{const h=state.toughnessHelper;return ownerChanged('toughness')||(!!h&&[h.cv,h.tt,h.t,h.tlocal].some(v=>String(v??'').trim()!==''));}},
  review:{what:'a review event being entered',fate:'lost on reload unless it is recorded first',object:()=>state.reviewDraft,fields:['state','reviewer_name','reviewer_role','notes','dispositions'],
    staged:()=>{const rd=state.reviewDraft;return ownerChanged('review')||(!!rd&&!!((rd.notes||'').trim()||Object.values(rd.dispositions||{}).some(d=>d&&(d.disposition||d.note))));}},
  comment:{what:'a comment being written',fate:'lost on reload unless it is added first',object:()=>state.commentDraft,fields:['body','author_name','author_role','anchor_step','anchor_label','parent_id','resolves'],
    staged:()=>ownerChanged('comment')},                                                        // 0.99.68: the baseline alone; a retained anchor after an add is clean
  issuance:{what:'an issuance being entered',fate:'lost on reload unless it is issued first',object:()=>state.issuanceDraft,fields:['conclusion','conclusion_text','firm_reference','issuer_name','supersede_reason'],
    staged:()=>{const d=state.issuanceDraft;return ownerChanged('issuance')||(!!d&&!!((d.conclusion_text||'').trim()||(d.firm_reference||'').trim()||(d.supersede_reason||'').trim()||(d.issuer_name||'').trim()));}},
  linear:{what:'first-order stress entries (σ0, σ1) not yet used',fate:'not part of the inputs; lost on reload unless “Use σ0 + σ1·x/t” is clicked first',staged:()=>false,snapshot:()=>null},   // held by the controls only
  policy:{what:'policy edits not yet saved as a revision',fate:'lost on reload unless saved first',
    staged:()=>{const pd=state.policyDraft,pp=state.policy&&state.policy.policy;return !!pd&&(!pp||JSON.stringify(pd)!==JSON.stringify({...pp,required_basis_fields:[...(pp.required_basis_fields||[])],procedure_steps:pp.procedure_steps||[]}));},snapshot:()=>JSON.stringify(state.policyDraft||null)},
  library:{what:'a reference-library entry being entered',fate:'lost on reload unless added first',
    staged:()=>!!state.libraryDraft&&JSON.stringify(state.libraryDraft)!==JSON.stringify(libraryDefaults()),snapshot:()=>JSON.stringify(state.libraryDraft||null)},   // 0.99.65: an untouched form equals the defaults
  study:{snapshot:()=>JSON.stringify(state.study||null)},                                           // complete by studySavedCurrent(), listed by unsavedWork
};
for(const s of Object.values(STAGED))if(s.fields&&!s.snapshot)s.snapshot=()=>{const o=s.object();return o?JSON.stringify(s.fields.map(k=>o[k]===undefined?null:o[k])):'';};
function stagedByState(){return Object.values(STAGED).filter(s=>s.staged&&s.staged()).map(s=>({what:s.what,fate:s.fate}));}
// The owner's editable state against its baseline. 0.99.67 (Codex R-85): the baseline is taken where the clean object is created, after
// the actor prefill and before any command (Reply, Resolve, cancel) or edit can mutate it (refreshReviewCard, refreshCommentsCard, the
// issuance card, #profile-open, bindToughnessHelpers); first observation remains the fallback, and recordEdit observes before handlers run.
function ownerChanged(owner){
  const s=STAGED[owner];if(!s||!s.object)return false;const obj=s.object();if(!obj)return false;
  const snap=s.snapshot(),base=state.ownerBase||(state.ownerBase={}),b=base[owner];
  if(!b||b.obj!==obj){base[owner]={obj,snap};return false;}
  return snap!==b.snap;
}
// After a successful submit the retained fields (an author name kept for the next comment) are on the server: the clean state is the
// given values, so only what was typed or chosen during the save stays listed.
// 0.99.68 (Codex R-85): bound to the object that started the submit (another record's draft is never rebaselined), and fed the values that
// were actually sent (captured before the await), so a name or role edited during the save stays listed.
function setOwnerBaseline(owner,values,obj){const s=STAGED[owner];if(!s||!s.object||!obj||s.object()!==obj)return;(state.ownerBase||(state.ownerBase={}))[owner]={obj,snap:JSON.stringify(s.fields.map(k=>values[k]===undefined?null:values[k]))};}
function ownerOf(el){
  const d=el.closest('dialog');if(d)return 'dialog:'+dialogLabel(d);
  if(el.matches('[data-linear]'))return 'linear';
  if(el.closest('#multiple-flaws'))return 'flaws';
  if(el.matches('[data-char]')||el.closest('#characterization-details'))return 'characterization';
  if(el.closest('#profile-builder'))return 'profile';
  if(el.closest('#toughness-helpers'))return 'toughness';
  if(el.closest('#issuance-block'))return 'issuance';if(el.closest('#comments-card'))return 'comment';if(el.closest('#review-card'))return 'review';
  if(el.closest('#dev-materials, #dev-procedures'))return 'library';if(el.closest('#dev-policy'))return 'policy';
  if(el.closest('#view'))return TOOL_TABS.includes(state.tab)?'tool:'+state.tab:state.tab==='studies'?'study':'assessment';
  return el.closest('#development')?'development':el.closest('#home')?'home':'page';
}
// What a draft save (draftContent) or the kept new assessment (savePending) carries. null: not computable now, so nothing is inferred.
function persistedSnapshot(){if(!state.example)return '';try{return JSON.stringify([state.title,state.basis,requestPayload()]);}catch(e){return null;}}
function ownerSnapshot(owner){try{if(owner.startsWith('tool:')){const key=Object.keys(TOOL_FORMS).find(k=>TOOL_FORMS[k]===owner.slice(5));return key&&state[key]?JSON.stringify(state[key]):'';}const s=STAGED[owner];return s&&s.snapshot?s.snapshot():null;}catch(e){return null;}}
const cssEsc=s=>typeof CSS!=='undefined'&&CSS.escape?CSS.escape(s):String(s).replace(/[^a-zA-Z0-9_-]/g,c=>'\\'+c);
function controlRef(el){
  if(el.id)return {sel:'#'+cssEsc(el.id)};
  const ds=Object.entries(el.dataset||{});
  if(ds.length)return {sel:el.tagName.toLowerCase()+ds.map(([k,v])=>`[data-${k.replace(/[A-Z]/g,m=>'-'+m.toLowerCase())}="${String(v).replace(/["\\]/g,'\\$&')}"]`).join('')};
  if(el.name)return {sel:`${el.tagName.toLowerCase()}[name="${String(el.name).replace(/["\\]/g,'\\$&')}"]`};
  const root=el.parentElement&&el.parentElement.closest('[id]');
  return {root:root?'#'+cssEsc(root.id):'',index:Array.prototype.indexOf.call((root||document).querySelectorAll('input, textarea, select'),el)};
}
function findControl(ref){try{if(ref.sel)return document.querySelector(ref.sel);const root=ref.root?document.querySelector(ref.root):document;return root?root.querySelectorAll('input, textarea, select')[ref.index]||null:null;}catch(e){return null;}}
const controlKey=ref=>ref.sel||`${ref.root}@${ref.index}`;
const controlValue=el=>el.type==='checkbox'||el.type==='radio'?String(!!el.checked):String(el.value);
let pendingEdits=[];
function recordEdit(el){
  const owner=ownerOf(el),ref=controlRef(el);
  const key=controlKey(ref),prev=(state.edits||(state.edits={}))[key];
  ownerChanged(owner);                                                                              // 0.99.66: the owner's baseline is taken before this edit's handlers run
  const rec={owner,surface:editSurface(el),ref,value:controlValue(el),kind:'dom',settled:false,generation:state.editGeneration,at:new Date().toISOString()};
  state.edits[key]=rec;
  pendingEdits.push({rec,key,prev,before:persistedSnapshot(),ownerBefore:ownerSnapshot(owner),epoch:state.navigationEpoch||0});
  setTimeout(settleEdits,0);                                                                        // after the control's own handlers have run
}
function settleEdits(){
  if(!pendingEdits.length)return;const batch=pendingEdits;pendingEdits=[];
  const after=persistedSnapshot();
  for(const {rec,key,prev,before,ownerBefore,epoch} of batch){
    let kind=before!==null&&after!==null&&after!==before?'carried':ownerBefore!==null&&ownerSnapshot(rec.owner)!==ownerBefore?'staged':'dom';
    if(kind==='dom'&&prev&&prev.settled&&prev.value===rec.value&&prev.kind!=='dom')kind=prev.kind;    // a change event after the input that carried it
    rec.kind=kind;rec.settled=true;
    if(kind==='dom'&&(state.navigationEpoch||0)!==epoch&&state.edits[key]===rec)delete state.edits[key];   // the view was rebuilt meanwhile: see dropRenderedEntries
  }
}
// A render rebuilds the view from state: an entry held only by a control is gone unless its owner's state now holds it (then it is
// staged or carried and listed by state). Dialogs are not rebuilt by render().
function dropRenderedEntries(){for(const [k,r] of Object.entries(state.edits||{}))if(r.kind==='dom'&&r.settled&&!r.owner.startsWith('dialog:'))delete state.edits[k];}
function editLedgerItems(items){
  if(typeof document==='undefined'||!state.edits)return [];
  settleEdits();
  const named=new Set(items.map(i=>i.what)),out=[],push=(what,fate)=>{if(!named.has(what)){named.add(what);out.push({what,fate});}};
  const covered=!!state.pending||!!(state.draft&&state.dirty),persistedAt=state.persistedAt||0,tools=new Set(changedToolForms());
  for(const [key,r] of Object.entries(state.edits)){
    if(r.kind==='carried'){if(r.generation<=persistedAt)delete state.edits[key];else if(!covered)push(`inputs typed or selected in ${r.surface}`,'not on the server unless you saved them; lost on reload');continue;}
    if(r.kind==='staged'){                                                                          // 0.99.66 (R-85): staged alone suppresses nothing
      const spec=STAGED[r.owner];                                                                   // listed above by the owner's predicate, or here when the
      if(spec&&spec.what&&!named.has(spec.what)&&ownerChanged(r.owner))push(spec.what,spec.fate);  // owner's state still differs from its baseline
      continue;
    }
    const el=findControl(r.ref);
    if(!el||controlValue(el)!==r.value){delete state.edits[key];continue;}                         // the entry is no longer on the page
    if(r.owner.startsWith('dialog:'))continue;                                                      // the open dialog is listed above
    const spec=STAGED[r.owner];
    if(spec&&spec.what)push(spec.what,spec.fate);
    else if(r.owner.startsWith('tool:')){if(!tools.has(r.owner.slice(5)))push(`inputs typed in ${r.surface} and not yet taken up by the calculator`,'not kept across a reload');}
    else push(`entries typed or selected in ${r.surface} that no save carries`,'lost on reload');
  }
  return out;
}
function renderUpdateBanner(){
  const host=$('#update-banner');if(!host)return;
  if(!state.staleFrontend||state.staleFrontendDismissed){host.hidden=true;host.innerHTML='';return;}
  const items=unsavedWork(),canSave=items.some(i=>i.save),lossy=items.some(i=>!i.save&&!i.kept);   // 0.99.65: the button says what it does not save
  const list=items.length?`<small>Unsaved on this page:</small><ul class="update-unsaved">${items.map(i=>`<li>${esc(i.what)} <span class="muted">· ${esc(i.fate)}</span></li>`).join('')}</ul>`
    :'<small>No unsaved work was found on this page (a new assessment, draft edits, the working study, a comment, review or issuance being written, open dialogs, helper entries not yet applied and every edited field are checked).</small>';
  host.innerHTML=`<b>The workbench was updated to ${esc(state.staleFrontend.server)} while this page was open.</b> This page is still running ${esc(FRONTEND_VERSION)}; reload it to use the new version.
    ${list}
    <div class="method-actions"><button type="button" class="button primary" id="update-reload">Reload now</button>${canSave?`<button type="button" class="button" id="update-save-reload">Save the draft and reload${lossy?' (the other listed work is lost)':''}</button>`:''}<button type="button" class="link-button" id="update-later">Later</button></div>`;
  host.hidden=false;
  $('#update-reload').onclick=()=>{if(state.pending)savePending();location.reload();};
  if($('#update-save-reload'))$('#update-save-reload').onclick=async()=>{
    const generation=state.editGeneration||0,epoch=state.navigationEpoch||0;
    try{await saveDraft();}catch(e){showError(e);return;}
    // R-86 (0.99.61, 0.99.62): reload only if nothing changed the assessment (typed or button-driven: editGeneration, advanced by every
    // input event and by invalidate()) and no view was rendered meanwhile (navigationEpoch, advanced by every render, so leaving and
    // returning counts); a later dirty state is never cleared by this completion.
    if((state.editGeneration||0)===generation&&(state.navigationEpoch||0)===epoch&&!state.dirty)location.reload();
    else{if((state.navigationEpoch||0)!==epoch&&!state.dirty)status('Draft saved; you moved on during the save, so the page was not reloaded — reload when ready');renderUpdateBanner();}
  };
  $('#update-later').onclick=()=>{state.staleFrontendDismissed=true;host.hidden=true;};
}
// 0.99.63 (Codex R-85): calculator inputs changed by any means (typed, a preset, an import, a reset) are inventoried by comparing each
// tool's form state with the baseline recorded when the form first appeared (after the render that created it); a preset handler
// replaces the form object without an input event, so the edit listener alone cannot see it.
const TOOL_FORMS={level1Form:'level1',growthForm:'growth',chForm:'charpy',teForm:'estimation',glForm:'laws',coaForm:'coa',lbbForm:'lbb',infiniteForm:'infinite',lcForm:'longitudinal',throughWallForm:'throughwall',circForm:'circumferential',rgForm:'ring',plForm:'plate',phForm:'hole',emForm:'embedded',sphForm:'sphere',nzForm:'nozzle',brForm:'bar',fwForm:'fillet',wfForm:'weightfn',saForm:'stressanalysis'};
function toolLabel(tab){const b=typeof document!=='undefined'&&document.querySelector(`[data-tab="${tab}"]`);return b?b.textContent.trim():tab;}
function noteToolBaselines(){const base=state.toolBaselines||(state.toolBaselines={});for(const key of Object.keys(TOOL_FORMS)){const f=state[key];if(f&&typeof f==='object'&&!(key in base))base[key]=JSON.stringify(f);}}
function changedToolForms(){const base=state.toolBaselines||{};return Object.entries(TOOL_FORMS).filter(([key])=>state[key]&&typeof state[key]==='object'&&key in base&&JSON.stringify(state[key])!==base[key]).map(([,tab])=>tab);}
function dialogLabel(d){const h=d.querySelector('h2');return `the “${(h?h.textContent:d.id).trim()}” dialog`;}
function editSurface(el){
  const d=el.closest('dialog');if(d)return dialogLabel(d);
  if(el.closest('#comments-card'))return 'the comments card';if(el.closest('#review-card'))return 'the review card';
  if(el.closest('#view')){const t=document.querySelector('.tabs [role="tab"][aria-selected="true"]');return t?`the ${t.textContent.trim()} tab`:'the workspace';}
  if(el.closest('#home'))return 'the home page';if(el.closest('#development'))return 'the verification pages';return 'this page';
}
let bannerRefreshQueued=false;
function queueBannerRefresh(){
  if(bannerRefreshQueued||!state.staleFrontend)return;bannerRefreshQueued=true;
  (typeof requestAnimationFrame==='function'?requestAnimationFrame:setTimeout)(()=>{bannerRefreshQueued=false;renderUpdateBanner();});
}
if(typeof document!=='undefined'&&typeof document.addEventListener==='function'){
  for(const kind of ['input','change'])document.addEventListener(kind,e=>{
    const el=e.target;if(!el||!el.matches||!el.matches('input, textarea, select')||el.closest('#update-banner'))return;
    state.editGeneration=(state.editGeneration||0)+1;
    recordEdit(el);                                                                                 // 0.99.65 (R-85): classified once its handlers have run
    queueBannerRefresh();
  },true);
  document.addEventListener('close',e=>{if(e.target&&e.target.tagName==='DIALOG'&&state.edits){const owner='dialog:'+dialogLabel(e.target);for(const [k,r] of Object.entries(state.edits))if(r.owner===owner)delete state.edits[k];queueBannerRefresh();}},true);
}
if(typeof document!=='undefined'&&typeof document.addEventListener==='function')document.addEventListener('visibilitychange',()=>{   // the unit harness stubs document
  if(document.visibilityState!=='visible'||state.staleFrontend)return;
  fetch('/api/health',{cache:'no-store'}).then(r=>noteServerVersion(headerVersion(r))).catch(()=>{});
});
function requestPayload() { return {example_id:state.example.id, inputs:clone(state.inputs),coefficients:clone(state.coefficients),fad:clone(state.fad),pressure_reference:state.pressureReference,pressure_sif:state.pressureSif,...(state.crackLength==='infinite'?{crack_length:'infinite'}:{}),...(state.crackType==='through_wall'?{crack_type:'through_wall'}:{}),...(state.circumferential?{circumferential:circPayload()}:{}),...(state.sphere?{sphere:sphPayload()}:{}),...(state.plate?{plate:pltPayload()}:{}),...(state.hole?{hole:holePayload()}:{}),...(state.arbitrary?{arbitrary:arbPayload()}:{}),...(state.embedded?{embedded:embPayload()}:{}),...(state.nozzle?{nozzle:nozPayload()}:{}),...(state.bar?{bar:barPayload()}:{}),...(state.ring?{ring:ringPayload()}:{}),...(state.fillet?{fillet:fwPayload()}:{}),...(state.teeJunction?{tee_junction:clone(state.teeJunction)}:{}),...(state.materialReference?{material_reference:clone(state.materialReference)}:{}),...(state.loadCases&&state.loadCases.cases.length?{load_cases:loadCasesPayload()}:{}),...(state.tearing?{ductile_tearing:tearingPayload()}:{}),...(state.limitingFlaw?{limiting_flaw:clone(state.limitingFlaw)}:{}),...(state.annex9i?{annex_9i:clone(state.annex9i)}:{}),...(state.level3?.method==='C'&&state.methodC?{method_c:methodCPayload()}:{}),...(state.level3?{level3:{...clone(state.level3),study_id:state.level3.study_id||null,tearing_fad:state.level3.method==='D'?(state.fadCurve?'B':'A'):null}}:{}),...(state.solutionSelection&&state.solutionSelection.chosen&&(state.solutionSelection.reason||'').trim()&&routeUnchanged()?{solution_selection:{declaration:clone(state.solutionSelection.declaration),chosen:state.solutionSelection.chosen,reason:state.solutionSelection.reason}}:{}),...(state.remainingLife?.enabled?{remaining_life:rlPayload()}:{}),...(state.lbbOptions?{lbb:clone(state.lbbOptions)}:{}),...(state.component?{component:clone(state.component)}:{}),...(state.primaryProfile?{primary_profile:clone(state.primaryProfile)}:{}),...(state.fadCurve?{fad_curve:fadCurvePayload()}:{}),characterization:clone(state.characterization),material:clone(state.material),stress_profiles:clone(state.profiles),applicability:clone(state.applicability)}; }

function outsideExample() { return state.example?.surface==='outside'; }
// The outside report reproductions (Demethanizer AB/CD outside cases) keep fixed geometry and methods; the outside families (0.99.5) are general.
function outsideReproduction() { return outsideExample()&&!state.example?.generic; }
function crackedSurfaceLabel() { return state.example?.surface==='outside'?'outside (cracked) surface':'inside surface'; }
const isCirc=()=>!!state.circumferential;
const isSph=()=>!!state.sphere;
const isPlt=()=>!!state.plate;
const isHole=()=>!!state.hole;
const isArb=()=>!!state.arbitrary;                                // 0.99.9: the 9B.14 arbitrary-stress solutions                                    // 0.99.8: a crack at a hole in a plate (9B.4)
const isEmb=()=>!!state.embedded;
const isNoz=()=>!!state.nozzle;
const isBar=()=>!!state.bar;
const isRng=()=>!!state.ring;
const isFwj=()=>!!state.fillet;
const altCrack=()=>isCirc()||isSph()||isPlt()||isHole()||isArb()||isEmb()||isNoz()||isBar()||isRng()||isFwj();
// Only the fields of the fillet form are submitted (models.FilletOptions).
function fwPayload() {
  const c=state.fillet;
  return {...(c.half_width?{half_width:c.half_width}:{}),weld_toe_radius:c.weld_toe_radius,weld_angle_degrees:c.weld_angle_degrees,attachment_length:c.attachment_length,
    membrane_stress:c.membrane_stress??0,bending_stress:c.bending_stress??0,crack_face_pressure:c.crack_face_pressure??0,restraint:c.restraint,stress_source:c.stress_source||''};
}
const rngMethod=()=>state.ring.cracks==='both'?'KRCSCCL2':'KRCSCCL1';
function activeMethod(){return isFwj()?'KFWSCE1':isRng()?rngMethod():isBar()?barMethod():isNoz()?nozMethod():isEmb()?embMethod():isArb()?arbMethod():isHole()?holeMethod():isPlt()?pltMethod():isSph()?sphMethod():isCirc()?circMethod():state.crackType==='through_wall'?'KCTCL':state.crackLength==='infinite'?(state.example.method==='KCSCLE1'?'KCSCLL1':'KCSCLL2'):state.example.method;}
// Only the fields of the selected ring form are submitted (models.RingOptions).
function ringPayload() {
  const c=state.ring;
  return {cracks:c.cracks,ring_area:c.ring_area,stress_id:c.stress_id??0,stress_od:c.stress_od??0,stress_source:c.stress_source||''};
}
const barMethod=()=>({'360':'KBSCL',straight:'KBSCS',semi_circular:'KBSCC',bolt:'KBSC'})[state.bar.shape];
// Only the fields of the selected bar form are submitted (models.BarOptions).
function barPayload() {
  const c=state.bar;
  return {shape:c.shape,loading:c.loading,...(c.loading==='force_moment'?{axial_force:c.axial_force??0,bending_moment:c.bending_moment??0}:{membrane_stress:c.membrane_stress??0,bending_stress:c.bending_stress??0}),stress_source:c.stress_source||''};
}
const nozMethod=()=>state.nozzle.loading==='cubic'?'KNCC2':'KNCC1';
// Only the fields of the selected nozzle form are submitted (models.NozzleOptions).
function nozPayload() {
  const c=state.nozzle,cubic=c.loading==='cubic';
  return {shell:c.shell,loading:c.loading,nozzle_thickness:c.nozzle_thickness,nozzle_diameter:c.nozzle_diameter,
    ...(cubic?{stress:clone(c.stress)}:{nominal_stress:c.nominal_stress??0,scf:c.scf??1}),crack_face_pressure:c.crack_face_pressure??0,
    ...(c.reference_membrane_stress!=null?{reference_membrane_stress:c.reference_membrane_stress}:{}),stress_source:c.stress_source||''};
}
function embMethod() {const c=state.embedded,inf=c.shape==='infinite';return c.component==='plate'?(inf?'KPECL':c.loading==='polynomial'?'KPECE2':'KPECE1'):c.component==='sphere'?(inf?'KSECCL':'KSECCE'):'KCEC'+(c.orientation==='circumferential'?'C':'L')+(inf?'L':'E');}
// Only the fields of the selected embedded form are submitted (models.EmbeddedOptions).
function embPayload() {
  const c=state.embedded,inf=c.shape==='infinite',poly=inf||c.loading==='polynomial';
  return {component:c.component,orientation:c.component==='cylinder'?c.orientation:'longitudinal',shape:c.shape,loading:poly?'polynomial':'membrane_bending',d1:c.d1,
    ...(c.component==='plate'&&!inf&&c.half_width?{half_width:c.half_width}:{}),...(poly?{stress:clone(c.stress)}:{membrane_stress:c.membrane_stress??0,bending_stress:c.bending_stress??0}),
    crack_face_pressure:c.crack_face_pressure??0,stress_source:c.stress_source||''};
}
const ARB_FAMILIES=[['plate_semi','Plate · semi-elliptical · KPSCE3'],['plate_infinite','Plate · infinite length · KPSCL2'],
  ['cyl_long_semi','Cylinder · longitudinal semi-elliptical · KCSCLE3'],['cyl_long_infinite','Cylinder · longitudinal infinite length · KCSCLL3'],
  ['cyl_circ_semi','Cylinder · circumferential semi-elliptical · KCSCCE3'],['cyl_circ_360','Cylinder · circumferential 360° · KCSCCL3'],
  ['sphere_semi','Sphere · semi-elliptical · KSSCCE3'],['sphere_360','Sphere · 360° · KSSCCL3']];
const ARB_CODES={plate_infinite:'KPSCL2',plate_semi:'KPSCE3',cyl_long_infinite:'KCSCLL3',cyl_long_semi:'KCSCLE3',cyl_circ_360:'KCSCCL3',cyl_circ_semi:'KCSCCE3',sphere_360:'KSSCCL3',sphere_semi:'KSSCCE3'};
const ARB_FIGURE={plate_infinite:{method:'KPSCL1',component:'plate',crack_length:'infinite'},plate_semi:{method:'KPSCE2',component:'plate'},cyl_long_infinite:{method:'KCSCLE2',crack_length:'infinite'},
  cyl_long_semi:{method:'KCSCLE2'},cyl_circ_360:{method:'KCSCCL2',orientation:'circumferential',crack_length:'infinite'},cyl_circ_semi:{method:'KCSCCE2',orientation:'circumferential'},
  sphere_360:{method:'KSSCCL2',component:'sphere',crack_length:'infinite'},sphere_semi:{method:'KSSCCE2',component:'sphere'}};
function arbMethod(){return ARB_CODES[state.arbitrary.family]||'KCSCLE3';}
// Only the fields of the arbitrary-stress form are submitted (models.ArbitraryStressOptions).
function arbPayload(){
  const c=state.arbitrary,ps=c.family==='plate_semi';
  return {family:c.family,...(c.family.startsWith('plate')?{}:{surface:c.surface||'inside'}),stress_points:clone(c.stress_points),
    ...(ps&&c.plate_coefficients&&c.plate_coefficients!=='table_9b_12'?{plate_coefficients:c.plate_coefficients}:{}),...(ps&&c.half_width?{half_width:c.half_width}:{}),
    ...(ps&&c.restraint&&c.restraint!=='pin_jointed'?{restraint:c.restraint}:{}),stress_source:c.stress_source||''};
}
function arbDeclarations(){const f=state.arbitrary.family,full=!f.endsWith('semi');return {component:f.startsWith('plate')?'plate':f.startsWith('sphere')?'sphere':'cylinder',crack_shape:full?(f==='plate_infinite'||f==='cyl_long_infinite'?'infinite_length':'full_circumference'):'semi_elliptical',
  ...(f.startsWith('plate')?{}:{crack_surface:state.arbitrary.surface||'inside'}),...(f.startsWith('cyl')?{orientation:f.startsWith('cyl_circ')?'circumferential':'longitudinal'}:{})};}
function holeMethod() {return {tc1:'KPHTC1',tc2:'KPHTC2',sc1:'KPHSC1',sc2:'KPHSC2'}[state.hole.shape]||'KPHSC2';}
// Only the fields of the hole form are submitted (models.HoleOptions).
function holePayload() {
  const c=state.hole,tc=c.shape.startsWith('tc');
  return {shape:c.shape,cracks:c.cracks||'two',hole_radius:c.hole_radius,...(!tc&&c.half_width?{half_width:c.half_width}:{}),...(tc?{biaxiality:c.biaxiality??0}:{}),
    membrane_stress:c.membrane_stress??0,...(c.shape==='sc1'?{}:{bending_stress:c.bending_stress??0}),crack_face_pressure:c.crack_face_pressure??0,stress_source:c.stress_source||''};
}
function pltMethod() {const c=state.plate;return c.shape==='through_wall'?'KPTC':c.shape==='infinite'?'KPSCL1':c.loading==='polynomial'?'KPSCE2':'KPSCE1';}
// Only the fields of the selected plate form are submitted (models.PlateOptions).
function pltPayload() {
  const c=state.plate,poly=c.shape==='infinite'||(c.shape==='semi_elliptical'&&c.loading==='polynomial');
  return {shape:c.shape,loading:poly?'polynomial':'membrane_bending',...(c.shape!=='infinite'&&c.half_width?{half_width:c.half_width}:{}),
    ...(poly?{stress:clone(c.stress)}:{membrane_stress:c.membrane_stress??0,bending_stress:c.bending_stress??0}),crack_face_pressure:c.crack_face_pressure??0,
    ...(c.shape==='semi_elliptical'?{restraint:c.restraint,...(c.coefficients&&c.coefficients!=='note_h_table_9b_12'?{coefficients:c.coefficients}:{}),
      ...(!poly&&c.half_width&&c.width_correction==='eq_9b_41'?{width_correction:'eq_9b_41'}:{}),...(c.shell&&c.shell!=='none'?{shell:c.shell}:{})}:{}),   // 0.99.6 options (defaults omitted)
    stress_source:c.stress_source||''};
}
function sphMethod() {const c=state.sphere,p=c.loading==='pressure';return c.shape==='through_wall'?'KSTC':c.shape==='360'?(p?'KSSCCL1':'KSSCCL2'):(p?'KSSCCE1':'KSSCCE2');}
// Only the fields of the selected sphere form are submitted (models.SphereOptions).
function sphPayload() {
  const c=state.sphere,tw=c.shape==='through_wall';
  return {shape:c.shape,surface:tw?'inside':c.surface,loading:c.loading,...(c.loading==='polynomial'?{stress:clone(c.stress)}:{}),
    ...(c.loading==='membrane_bending'?{membrane_stress:c.membrane_stress??0,bending_stress:c.bending_stress??0,...(c.linear_stress?{linear_stress:clone(c.linear_stress)}:{})}:{}),...(c.loading!=='pressure'?{stress_source:c.stress_source||''}:{})};
}
// Only the fields of the selected circumferential form are submitted (models.CircumferentialOptions).
function circPayload() {
  const c=state.circumferential,tw=c.shape==='through_wall',semi=c.shape!=='360'&&!tw,poly=c.loading==='polynomial';
  return {shape:c.shape,surface:tw?'inside':c.surface,loading:c.loading,axial_force:poly&&tw?0:(c.axial_force??0),...((!semi)&&!poly?{moment:c.moment??0}:{}),...(semi&&poly?{moment_x:c.moment_x??0,moment_y:c.moment_y??0}:{}),
    ...(poly?{axial_stress:clone(c.axial_stress),polynomial_includes_axial:c.polynomial_includes_axial!==false,stress_source:c.stress_source||''}:{})};
}
function circMethod() {const c=state.circumferential,p=c.loading==='pressure';if(c.shape==='through_wall')return p&&Number(c.moment)>0?'KCTCC2':'KCTCC1';return c.shape==='360'?(p?'KCSCCL1':'KCSCCL2'):(p?'KCSCCE1':'KCSCCE2');}

// 0.99.40 (UI review U6 / IA-01, EDR-H81): the sidebar leads to three destinations — Learn (worked samples), Reference (the exact source
// reproductions) and Tools (calculators) — instead of listing every source example permanently. Their ids, deep links and records are unchanged.
const TOOL_TABS=['level1','growth','charpy','estimation','laws','coa','lbb','infinite','longitudinal','throughwall','circumferential','ring','plate','hole','embedded','sphere','nozzle','bar','fillet','weightfn','stressanalysis'];
function renderNav() {
  const n=state.journey?.samples?.length||0;
  $('#project-nav').innerHTML=`<button type="button" class="case-button nav-destination" id="nav-learn" data-home-view="learn"><span>Learn<small>${n||''} worked samples to practise on</small></span></button>`
    +`<button type="button" class="case-button nav-destination" id="nav-reference" data-home-view="reference"><span>Reference<small>${state.catalog.examples.length} exact source reproductions</small></span></button>`
    +`<button type="button" class="case-button nav-destination" id="nav-tools" data-home-view="tools"><span>Tools<small>${TOOL_TABS.length} standalone calculators</small></span></button>`;
  document.querySelectorAll('[data-home-view]').forEach(b=>b.onclick=()=>openHomeView(b.dataset.homeView));
}
function syncControls() {
  // 0.99.37 (UI-020): busy is an additional lock. A control a view rendered disabled (read-only, unavailable, unused) keeps that state;
  // only the controls the busy lock disabled are released when the request completes.
  document.querySelectorAll('button, input, select, textarea').forEach(el=>{
    if(state.busy){if(!el.disabled){el.disabled=true;el.dataset.busyLock='1';}}
    else if(el.dataset.busyLock){el.disabled=false;delete el.dataset.busyLock;}
  });
  document.querySelectorAll('[data-not-used]').forEach(el=>{el.disabled=true;});
  $('#export').disabled=state.busy||!state.result;
  $('#export').title=state.result?'Download the current result as JSON':'Run the calculation first - JSON export needs a result';
  $('#save').disabled=state.busy||!state.result;
  const saveState=$('#save-state');
  if(saveState){
    const info=state.mode!=='workspace'?null:state.pending?['NOT SAVED YET','amber']:state.snapshot?['SAVED RUN','']:state.draft&&state.dirty?['UNSAVED EDITS','amber']:state.result?['RESULT NOT SAVED','amber']:state.draft?['DRAFT SAVED','']:null;
    saveState.hidden=!info;
    if(info){saveState.textContent=info[0];saveState.className='chip'+(info[1]?' '+info[1]:'');}
  }
  $('#save').hidden=!!state.draft||!!state.pending;
  $('#save-draft').hidden=!state.draft&&!state.pending;
  $('#save-draft').disabled=state.busy||(!state.dirty&&!state.pending);
  $('#report').hidden=!state.snapshot||state.mode!=='workspace';
  $('#export').hidden=state.mode!=='workspace';
  if(state.snapshot)$('#report').href=`/api/assessments/${state.snapshot.id}/report`;
  $('#engineering-report').hidden=!state.snapshot||state.mode!=='workspace';
  if(state.snapshot)$('#engineering-report').href=`/api/assessments/${state.snapshot.id}/engineering-report`;
  for(const id of ['#engineering-report-pdf','#rerun'])if($(id))$(id).hidden=!state.snapshot||state.mode!=='workspace';
  if(state.snapshot&&$('#engineering-report-pdf')){$('#engineering-report-pdf').href=`/api/assessments/${state.snapshot.id}/engineering-report.pdf`;$('#rerun').href=`/api/rerun/assessment/${state.snapshot.id}/report`;}
  if($('#compare-go'))$('#compare-go').disabled=state.busy||state.selectedRuns.length<2||state.selectedRuns.length>4;
  if($('#characterization-apply'))$('#characterization-apply').disabled=state.busy||!state.characterizationPreview?.applicable;
  if($('#coefficient-mode'))$('#coefficient-mode').disabled=state.busy||state.crackLength==='infinite'||state.crackType==='through_wall'||altCrack();
  if($('#lr-max'))$('#lr-max').disabled=state.busy||(state.fad?.lr_max_basis||'entered')!=='entered';
  syncStudyControls();
  document.body.setAttribute('aria-busy',String(state.busy));
}
const navToggle=document.querySelector('#nav-toggle');
if(navToggle)navToggle.onclick=()=>{
  const shell=document.querySelector('.app-shell'),open=shell.classList.toggle('nav-open');
  navToggle.setAttribute('aria-expanded',String(open));navToggle.title=open?'Hide the navigation':'Show or hide the navigation';
};
const sidebarEl=document.querySelector('.sidebar');
if(sidebarEl&&sidebarEl.addEventListener)sidebarEl.addEventListener('click',e=>{
  // Choosing anything in the sidebar on a narrow screen closes the drawer.
  if(e.target.closest('button,a')&&window.innerWidth<=720){document.querySelector('.app-shell').classList.remove('nav-open');navToggle.setAttribute('aria-expanded','false');}
});
function updateHeader() {
  const project=state.projects.find(p=>p.id===(state.draft?.project_id||state.pending?.project_id));
  $('#breadcrumb').textContent=project?.name||state.snapshot?.context?.project_name||state.example.project||'New assessment';
  $('#assessment-title').textContent=state.title||state.example.name;
  const named=state.title&&state.title!==state.example.name;
  // 0.94.0 (W11): an assessment started from scratch names its route, never a template.
  $('#subtitle').textContent=state.example.generic?`${state.basis.component||'Component not described yet'}  /  ${state.basis.material||'Material not named yet'}  /  ${activeMethod()}${state.routeTitle&&routeUnchanged()?`  /  ${state.routeTitle}`:''}`
    :`${state.basis.component||state.example.component}  /  ${state.basis.material||state.example.material}  /  ${activeMethod()}${named?`  /  Published example: ${state.example.name}`:''}`;
  const studyCase=state.studyCase&&state.study?.cases.find(c=>c.id===state.studyCase);
  $('#draft-status').textContent=state.pending?`New assessment · not saved yet · Run & save result stores it in ${project?.name||'the project'}`:state.draft?`Draft revision ${state.draft.revision}${state.dirty?' · unsaved edits':' · saved locally'}`:state.snapshot?`Saved run · ${new Date(state.snapshot.created_at).toLocaleString()}`:state.studyCase?`Study case editor · ${studyCase?studyCase.label:'case no longer in the study'} · edits do not change the captured case until you replace it in Studies`:'Published example · copy its inputs into an assessment to record a basis and revisions';
  $('#run').innerHTML=state.draft||state.pending?'▶ Run & save result':'▶ Run calculation';
  syncControls();
}
function mayLeave() {
  return !state.busy && ((!state.dirty&&!state.pending) || window.confirm(state.pending?'Discard this new assessment? It has not been saved yet.':'Discard unsaved draft edits and open another assessment?'));
}
async function perform(task) {
  if(state.busy)return;
  state.busy=true;clearError();syncControls();
  try {await task();} catch(error) {showError(error);status('Action needs attention · your edits are retained');}
  finally {state.busy=false;syncControls();}
}
async function selectExample(id) {
  if(!mayLeave())return;
  state.generation++;state.toolSession=null;
  state.example=exampleById(id);
  state.inputs=clone(state.example.inputs);state.result=null;state.draft=null;state.snapshot=null;state.pending=null;state.routeTitle=null;state.solutionRouteKey=null;detachSample();state.journeyStep=null;
  state.basis={};state.title=state.example.name;state.dirty=false;state.persistedAt=state.editGeneration||0;state.revisions=[];
  clearRouteState();
  state.tab='assessment';state.mode='workspace';clearError();renderNav();renderWorkspaceNav();render();
  await run();
}
// The route, method, material, load and screening state an assessment carries; cleared when another assessment or the calculator opens.
function clearRouteState(){
  state.coefficients={mode:'example'};state.coefficientsKept=null;state.lookup=null;state.materialReference=null;state.loadCases=null;state.limitingFlaw=null;state.annex9i=null;state.methodC=null;state.solutionSelection=null;state.level3=null;state.tearing=null;state.solutionGuide=null;state.solutionGuideDecl=null;state.pressureReference='automatic';state.pressureSif='example_g0';state.crackLength='finite';state.crackType='surface';state.circumferential=null;state.sphere=null;state.plate=null;state.embedded=null;state.nozzle=null;state.bar=null;state.ring=null;state.fillet=null;state.remainingLife=null;state.lbbOptions=null;state.component=null;state.primaryProfile=null;state.profileBuilder=null;state.characterization=null;state.characterizationDraft=null;state.characterizationPreview=null;state.multipleFlaws=null;state.multipleFlawResult=null;state.material={mode:'supplied'};state.profiles={residual:{mode:'uniform'},secondary:{mode:'none'}};state.applicability={declarations:{},reviews:{}};state.screening=null;state.studyCase=null;
  // 0.99.39 (UI-008, EDR-H79): the blocks the reset used to miss — a hole, arbitrary-stress or tee route, Method B, the growth tool and the
  // cached relevance/input checks — so an example never opens with another route's state.
  state.hole=null;state.arbitrary=null;state.teeJunction=null;state.fadCurve=null;state.growthForm=null;state.growthResult=null;
  state.relevance=null;state.relevanceKey=null;state.inputCheck=null;state.inputCheckKey=null;state.caseFields=null;
  // 0.99.42 (R-64, EDR-H83): the FAD default is derived after every route discriminator is cleared, from the destination example alone
  state.fad=defaultFad();
}
function units() { return state.inputs.unit_system==='US'?{length:'in',stress:'psi',temperature:'°F',toughness:'psi√in'}:{length:'mm',stress:'MPa',temperature:'°C',toughness:'MPa√m'}; }
// 0.99.31 (PE comment C-3): a semi-elliptical cylinder surface crack is evaluated at the deepest point (φ = 90°, depth a) and at the
// surface point (φ = 0°, half-length c; a circumferential crack takes the governing tip of φ = 0 and φ = π by K(φ) = K(π − φ)).
function cylSurfaceRoute(){
  if(isCirc())return state.circumferential.shape==='semi_elliptical';
  return !(state.fillet||state.ring||state.bar||state.nozzle||state.embedded||state.plate||state.hole||state.arbitrary||state.sphere)&&state.crackType==='surface'&&state.crackLength==='finite';
}
function pointLabel(p,fallback){
  if(!cylSurfaceRoute())return fallback;
  return p.position==='base'?'Deepest point (a)':p.position==='edge'?'Surface point (c)':fallback;
}
// The dimensional limits of KCSCLE1/KCSCLE2 (9B.5.10.2(d)) and KCSCCE1/KCSCCE2 (9B.5.14.2(d)) as implemented, checked while the
// geometry is typed; the server refuses a run outside them. 0.99.60 (EDR-H97): the longitudinal route takes the printed a/c domain to 2.0
// (Q by Eq. 9B.16 above 1) with the note (e) long-crack blend below 0.03125; the circumferential route keeps a/c ≤ 1.
function cylinderLimitsNote(){
  if(!cylSurfaceRoute())return '';
  const v=state.inputs,clause=isCirc()?'9B.5.14.2(d)':'9B.5.10.2(d)',ratio=(n,d)=>n!=null&&d!=null&&d>0?n/d:null,tol=1e-12;
  const rows=[['a/t',ratio(v.depth,v.thickness),'0 < a/t ≤ 0.8',x=>x>0&&x<=0.8+tol],
    ['a/c',ratio(v.depth,v.half_length),isCirc()?'0.03125 ≤ a/c ≤ 1.0':'0 < a/c ≤ 2.0',x=>isCirc()?x>=0.03125-tol&&x<=1+tol:x>0&&x<=2+tol],
    ['t/Ri',ratio(v.thickness,v.inside_radius),'t/Ri ≤ 3.0',x=>x>=0&&x<=3+tol]];
  const out=rows.filter(([,x,,ok])=>x!=null&&!ok(x));
  const shown=rows.map(([k,x,lim,ok])=>`${k} = ${x==null?'—':fmt(x,4)}${x==null?'':ok(x)?' ✓':' ✗'} <span class="muted">(${lim})</span>`).join(' · ');
  return `<p class="field-help${out.length?' warn':''}" id="cyl-limits" role="${out.length?'alert':'status'}"><b>Solution limits, ${clause}:</b> ${shown}.${out.length
    ?` <b>Outside the limits: ${out.map(([k])=>k).join(', ')}.</b> The run is refused until the geometry is within them.${out.some(([k])=>k==='a/c')&&isCirc()?' The code’s tables reach a/c = 2.0; the circumferential assessment implements a/c ≤ 1.0.':''}`
    :` K is evaluated at the deepest point (φ = 90°) and the surface point (φ = 0°).${!isCirc()&&rows[1][1]!=null&&rows[1][1]>1?' a/c > 1: Q by Eq. 9B.16; Tables 9B.12/9B.13 and 9C.2 are tabulated to 2.0.':''}${!isCirc()&&rows[1][1]!=null&&rows[1][1]<0.03125?' a/c < 0.03125: the 9B.5.10.2(e) long-crack blend applies to G0/G1 (automatic tables; no heavy-wall Table 9C.2 node).':''}`}</p>`;
}
function field(key,label,unit,readonly=false,value=null) {
  let v=value??state.inputs[key]??'',kfield='';
  if(key==='toughness'&&unit==='psi√in'){unit='ksi√in';kfield=' data-kfield="1"';if(v!=='')v=shiftDecimal(v,-3);}
  const rel=state.relevance&&state.relevance.fields&&state.relevance.fields[key],off=rel&&rel.used===false;
  if(off&&state.example?.generic&&state.inputs[key]==null)return '';   // 0.94.0 (W3): a new assessment shows only the inputs its route uses
  return `<div class="field${off?' not-used':''}"${off?` data-field-unused="${key}"`:''}><label for="${key}">${esc(label)}${readonly?' <span class="fixed-input-tag" aria-label="fixed source input">· fixed</span>':''}${off?' <span class="not-used-tag">· not used</span>':''}</label><div class="input-wrap ${readonly?'readonly':''}"><input id="${key}" name="${key}"${kfield} type="number" step="any" value="${v}" ${readonly?'readonly':''}${off?' data-not-used="1" aria-describedby="'+key+'-unused"':''} required><span>${esc(unit)}</span></div>${off?`<p class="field-help not-used-note" id="${key}-unused">${esc(rel.reason)}</p>`:''}</div>`;
}
function geometryDiagram() {
  if(outsideExample())return `<svg viewBox="0 0 500 220" role="img" aria-label="Longitudinal section of an outside surface semi-elliptical crack, not to scale"><rect x="65" y="65" width="370" height="115" fill="#f2f2f7" stroke="#aeaeb2"/><path d="M155 65 A95 48 0 0 0 345 65 Z" fill="#e5484d" fill-opacity=".65" stroke="#c73e43"/><g fill="#1d1d1f" font-size="12"><text x="65" y="18">Outside surface · pc = 0</text><text x="65" y="201">Inside surface</text><text x="370" y="124">t</text><text x="257" y="97">a</text><text x="240" y="35">2c</text></g><path d="M155 42H345 M155 37V47 M345 37V47 M250 65V113" stroke="#1d1d1f" fill="none"/></svg>`;
  return `<svg viewBox="0 0 500 220" role="img" aria-label="Schematic of a longitudinal semi-elliptical inside surface crack, not to scale"><defs><linearGradient id="shell-fill" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#f2f2f7"/><stop offset=".55" stop-color="#fafafa"/><stop offset="1" stop-color="#e5e5ea"/></linearGradient><pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse"><path d="M 20 0 L 0 0 0 20" fill="none" stroke="#ececf0" stroke-width=".6"/></pattern></defs><rect width="500" height="220" fill="url(#grid)"/><g transform="translate(95 35)"><path d="M45 22 L255 22 A45 67 0 0 1 255 156 L45 156" fill="url(#shell-fill)" stroke="#aeaeb2" stroke-width="1.5"/><ellipse cx="45" cy="89" rx="44" ry="67" fill="#f5f5f7" stroke="#aeaeb2" stroke-width="1.5"/><ellipse cx="45" cy="89" rx="34" ry="56" fill="#fff" stroke="#aeaeb2"/><path d="M255 22 A45 67 0 0 0 255 156" fill="none" stroke="#aeaeb2" stroke-dasharray="4 5"/><path d="M7 88 L302 88" stroke="#c7c7cc" stroke-dasharray="6 6"/><path d="M99 55 Q154 82 207 55 Q158 47 99 55" fill="#e5484d" fill-opacity=".85" stroke="#c73e43"/><path d="M100 39 L205 39 M100 34 L100 44 M205 34 L205 44" stroke="#6e6e73"/><text x="145" y="30" fill="#1d1d1f" font-size="12" font-family="monospace">2c</text><path d="M157 58 L186 1 L216 1" stroke="#8e8e93" fill="none"/><text x="221" y="5" fill="#1d1d1f" font-size="12" font-family="monospace">a</text><path d="M43 90 L43 141" stroke="#8e8e93"/><text x="49" y="120" fill="#1d1d1f" font-size="12" font-family="monospace">Ri</text><path d="M-1 89 L11 89 M-1 82 L-1 96 M11 82 L11 96" stroke="#6e6e73"/><text x="-14" y="76" fill="#1d1d1f" font-size="12" font-family="monospace">t</text></g></svg>`;
}
function referenceChart() {
  const f=state.result?.fad;
  if(!f)return '<div id="current-fad" class="card empty-result"><h2>Current failure assessment diagram</h2><p>Enable the FAD calculation in Method & coefficients and run the current inputs. Archived runs without a FAD remain unchanged.</p></div>';
  // 0.99.41 (R-52, EDR-H82): the crack front's interior maximum is plotted beside the endpoints — it decides the status too
  const cf=f.crack_front,inner=cf?.complete?(cf.interior_maximum||(cf.governing?.location==='interior'?cf.governing:null)):null;
  const points=[...f.points.filter(p=>p.kr!==null),...(inner&&inner.kr!=null?[{position:'interior',kr:inner.kr,angle:inner.angle}]:[])], xmax=Math.max(1.1,Math.min(Number.MAX_VALUE,f.lr*1.12)), ymax=Math.max(1.1,...points.map(p=>Math.min(Number.MAX_VALUE,p.kr*1.15)));
  const x=v=>50+(v/xmax)*350,y=v=>220-(v/ymax)*180;
  const label=v=>Math.abs(v)>1e5?v.toExponential(1):fmt(v,2);
  const grid=[0,.25,.5,.75,1].map(t=>`<line x1="50" x2="400" y1="${y(t*ymax)}" y2="${y(t*ymax)}" stroke="#ececf0"/><text x="40" y="${y(t*ymax)+3}" text-anchor="end">${label(t*ymax)}</text><text x="${x(t*xmax)}" y="239" text-anchor="middle">${label(t*xmax)}</text>`).join('');
  const material=f.material_curve;
  let curve,boundary;
  if(material){
    // Method B: plot the archived Eq. 9.19/9.20 ordinates recorded with the result (no recalculation).
    curve=material.ordinates.filter(([lr])=>lr<=f.lr_max+1e-12);
    boundary=curve.at(-1)[1];
  }else if(f.curve==='eq_9_23'){
    // 0.99.14 (EDR-H53): Eq. 9.23, Figure 9.19 note 4 (Lr,max = 1.0).
    curve=Array.from({length:101},(_,i)=>{const lr=i/100;return [lr,lr<1?(1-lr**2.5)**0.2:0];});
    boundary=0;
  }else{
    curve=state.catalog.reference_curve.filter(([lr])=>lr<f.lr_max);
    boundary=(1-.14*f.lr_max**2)*(.3+.7*Math.exp(-.65*f.lr_max**6));
    curve.push([f.lr_max,boundary]);
  }
  const path=curve.map(([lr,kr],i)=>`${i?'L':'M'}${x(lr)},${y(kr)}`).join(' ');
  // 0.99.25 (Codex R-39): when a Level 3 method with its own criterion governs (C, D, E), this Part 9 diagram is a comparison only.
  const lo=state.result?.level_outcome,governs=lo&&lo.method&&['C','D','E'].includes(lo.method);
  const verdict=governs?{met:'CRITERION MET',not_met:'CRITERION NOT MET',incomplete:'NOT EVALUATED',not_evaluated:'NOT EVALUATED'}[lo.criterion]||'NOT EVALUATED':'';
  const heading=governs?`Part 9 FAD · comparison only (Level 3 Method ${esc(lo.method)} governs)`:'Current failure assessment diagram';
  return `<div id="current-fad" class="card fad-card" data-fad-curve="${material?'material_9_19':f.curve==='eq_9_23'?'general_9_23':'general_9_22'}" ${governs?`data-comparison="true" aria-label="${esc(heading)}: the governing result is Level 3 Method ${esc(lo.method)}, ${esc(verdict.toLowerCase())}"`:''}><div class="card-head"><h2>${heading}</h2>${governs?`<span class="chip ${lo.criterion==='met'?'':'amber'}" id="governing-verdict">METHOD ${esc(lo.method)} · ${verdict}</span><span class="chip">COMPARISON: ${esc(f.status.replaceAll('_',' ').toUpperCase())}</span>`:`<span class="chip amber">${esc(f.status.replaceAll('_',' ').toUpperCase())}</span>`}${material?'<span class="chip">METHOD B CURVE</span>':''}</div>${governs?`<p class="field-help" id="comparison-note">${esc(lo.text)} ${esc(lo.comparison?.note||'')}</p>`:''}<div class="chart-wrap"><svg viewBox="0 0 450 275" role="img" aria-label="Current numerical FAD: ${esc(f.status)}. Lr ${f.lr}. ${points.map(p=>p.position+' Kr '+p.kr).join(', ')}"><g fill="#6e6e73" font-size="9" font-family="sans-serif">${grid}<text x="230" y="268" text-anchor="middle">Load ratio, Lr</text><text x="12" y="135" transform="rotate(-90 12 135)" text-anchor="middle">Toughness ratio, Kr</text></g><path d="${path}" stroke="#1d1d1f" fill="none" stroke-width="2"/><line x1="${x(f.lr_max)}" x2="${x(f.lr_max)}" y1="${y(boundary)}" y2="220" stroke="#8e8e93" stroke-dasharray="4 4"/>${points.map(p=>`<circle cx="${x(f.lr)}" cy="${y(p.kr)}" r="5" fill="${p.position==='base'?'#0a66ff':p.position==='interior'?'#e5484d':'#2fa84f'}" stroke="white" stroke-width="2"${p.position==='interior'?' data-point="interior"':''}/>`).join('')}</svg></div><div class="chart-legend">${f.points.map(p=>`<span><i class="legend-dot${p.position==='edge'?' edge':''}"></i>${pointLabel(p,p.position==='edge'?'Edge':state.result.points.length===1?'Deepest point':'Base')} ${p.kr===null?'pending':fmt(p.kr)}</span>`).join('')}${inner?`<span id="fad-interior-legend"><i class="legend-dot" style="background:#e5484d"></i>Crack front φ = ${fmt(inner.angle,4)}° ${fmt(inner.kr)}</span>`:''}</div>${crackFrontNote()}<div class="source-note">${esc(f.curve_reference||'')}${f.curve_reference?'<br>':''}${esc(f.scope)}${!f.complete?'<br>Missing interaction inputs are listed in Method & coefficients.':''}</div></div>`;
}
// 0.99.36 (EDR-H75): the whole crack front of the longitudinal cylinder table routes — where it governs and whether it is complete.
function crackFrontNote(){
  const cf=state.result?.crack_front;if(!cf)return '';
  if(!cf.complete)return `<p class="field-help warn" id="crack-front-note"><b>Crack front not assessed:</b> ${esc(cf.note||'')}</p>`;
  const g=cf.governing,where=g.location==='interior'?`φ = ${fmt(g.angle,4)}° on the crack front`:g.location==='base'?'the deepest point (φ = 90°)':'the surface point (φ = 0°)';
  return `<p class="field-help${g.location==='interior'?' warn':''}" id="crack-front-note"><b>Whole crack front evaluated:</b> the governing point is ${where}, Kr = ${fmt(g.kr)}${g.location==='interior'?' — higher than at either endpoint':''}. Interior points use the 9B.14.4 kernel as adopted by owner decision (EDR-H74); ${cf.points.length} scan points (1° steps and both endpoint neighbourhoods) with every local maximum refined to ${cf.tolerance_degrees}° (EDR-H75, EDR-H82).</p>`;
}
function metrics() {
  return `<div class="card"><div class="card-head"><h2>Primary stress intensity</h2><span class="chip">${state.result?'CALCULATED · PARTIAL':'RUN REQUIRED'}</span></div>${state.result?`<div class="results-row${state.result.points.length===1?' single':''}">${state.result.points.map(p=>`<div class="metric"><small>${p.location==='deepest_point'?'Deepest point':p.location?p.location.replace('_',' '):pointLabel(p,'Crack '+p.position)}${p.angle!=null?` <span class="muted">· φ = ${p.angle}°</span>`:''}</small><strong class="exact" title="${p.kp} ${state.result.sif_unit}">${sig(p.kp)}</strong><span class="unit">${state.result.sif_unit}</span></div>`).join('')}</div><div class="result-note">Load ratio Lr = <b class="mono">${fmt(state.result.lr)}</b> &nbsp; · &nbsp; Full FFS disposition: <b>not evaluated</b></div>`:'<div class="empty-result">Inputs changed. Run the calculation to update these results.</div>'}</div>`;
}
function characterizationDefaults(){return {measured_length:null,length_method:'principal',alpha:null,sigma1:null,sigma2:null,projection_plane:'sigma1',depth_method:'measured',measured_depth:null,theta:null,source:''};}
function characterizationDraft() {
  return state.characterizationDraft??=clone(state.characterization)||characterizationDefaults();
}
// 0.99.64 (Codex R-85): helper entries that are staged but not applied are not part of the assessment the draft saves; since 0.99.65 the
// staging owners and what the notice says of each are declared in STAGED (beside unsavedWork), with the edit ledger for typed entries.
function characterizationView() {
  if(outsideReproduction())return '';
  const d=characterizationDraft(),u=unitLabels(state.inputs.unit_system),p=state.characterizationPreview,c=state.characterization;
  const num=(key,label,unit)=>`<div><label for="char-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="char-${key}" data-char="${key}" type="number" step="any" value="${d[key]??''}"></div>`;
  const sel=(key,label,options)=>`<div><label for="char-${key}">${esc(label)}</label><select id="char-${key}" data-char="${key}">${options.map(([v,l])=>`<option value="${v}" ${d[key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  // 0.99.49 (owner feedback, EDR-H90): a and c are the assessment dimensions; the 9.3.6 derivation from what was measured sits under them,
  // closed until it is used, so the flaw size is entered in one place
  const open=state.characterizationOpen!=null?state.characterizationOpen:!!(c||p||(state.multipleFlaws||[]).length);
  return `${c?`<p class="field-help" id="characterization-derived">a and c from the 9.3.6 characterization: measured 2cm = ${fmt(c.measured_length,6)} ${esc(u.length)}${c.measured_depth!=null?`, am = ${fmt(c.measured_depth,6)} ${esc(u.length)}`:''} · ${esc(c.length_method.replaceAll('_',' '))} · ${esc(c.depth_method.replaceAll('_',' '))} (recorded; an edit of a or c makes it stale).</p>`:''}<details id="characterization-details" class="method-notes" ${open?'open':''}><summary id="characterization-summary">Derive a and c from measured dimensions · Flaw characterization 9.3.6 <span class="chip" id="characterization-state">${c?'RECORDED':'NOT RECORDED'}</span></summary><div class="characterization-body basis-form"><p class="plain-note">Derive the assessment half-length c and depth a from measured dimensions (surface flaw; PDF 462–466). Several nearby surface flaws can first be grouped under 9.3.6.5 below. Branched crack networks and subsurface flaws are outside the scope of this tool.</p><div class="field-grid">
    ${num('measured_length','Measured length, 2cm',u.length)}
    ${sel('length_method','Length method · 9.3.6.2',[['principal','Perpendicular to σ1 (c = cm)'],['option_1','Option 1 (c = cm, any orientation)'],['option_2','Option 2 (project onto a principal plane)']])}
    ${d.length_method==='option_2'?`${num('alpha','Angle from σ1 plane, α','°')}${sel('projection_plane','Project onto',[['sigma1','Plane normal to σ1 (Eq. 9.1)'],['sigma2','Plane normal to σ2 (Eq. 9.2)']])}${num('sigma1','Principal stress σ1',u.stress)}${num('sigma2','Principal stress σ2',u.stress)}`:''}
    ${sel('depth_method','Depth method · 9.3.6.3',[['measured','Measured, normal to surface (a = am)'],['oblique','Measured, oblique (a = W·am)'],['branched','Branched network, a = 1.2·a0 (9.3.6.4)'],['default_surface','Default surface depth a = min[t, c]']])}
    ${d.depth_method!=='default_surface'?num('measured_depth','Measured depth, am',u.length):''}
    ${d.depth_method==='oblique'?num('theta','Angle from through-thickness normal, θ','°'):''}
    <div class="wide"><label for="char-source">Inspection / source reference</label><input id="char-source" data-char="source" maxlength="2000" value="${esc(d.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="characterization-preview" class="button">Preview dimensions</button><button type="button" id="characterization-apply" class="button primary" ${p&&p.applicable?'':'disabled'}>Apply to a and c</button>${c?'<button type="button" id="characterization-remove" class="button">Remove record</button>':''}</div>
    ${multipleFlawView(d,u)}
    <div id="characterization-result" class="source-note">${p?`c = ${fmt(p.half_length,6)} ${esc(p.unit)} · a = ${fmt(p.depth,6)} ${esc(p.unit)} · a/t = ${fmt(p.a_over_t,4)} · ${esc(p.category.replaceAll('_',' '))}${p.length_ratio!=null?` · c/cm = ${fmt(p.length_ratio,6)} (B = ${fmt(p.biaxiality,4)})`:''}${p.w!=null?` · W = ${fmt(p.w,6)}`:''}<br>${esc(p.clauses.join(', '))}${p.equations.length?' · Eqs. '+esc(p.equations.join(', ')):''}<br>${p.notes.map(esc).join('<br>')}`:c?`Recorded characterization: measured 2cm = ${fmt(c.measured_length,6)} ${esc(u.length)} · length ${esc(c.length_method.replaceAll('_',' '))} · depth ${esc(c.depth_method.replaceAll('_',' '))}. Check applicability to confirm it still matches a and c.`:'Preview the characterized dimensions before applying them.'}</div></div></details>`;
}
function multipleFlawView(d,u) {
  const rows=state.multipleFlaws??=(d.flaw_group?clone(d.flaw_group.flaws):[]),g=state.multipleFlawResult;
  return `<details id="multiple-flaws" ${rows.length?'open':''}><summary>Multiple flaws · 9.3.6.5 (surface and embedded)</summary><p class="field-help">Enter each flaw already characterized and parallel to a principal plane: its plane position, the position of one end along the length, 2c, its depth a (surface) or height 2a (embedded) and, for an embedded flaw, its ligament d to the surface (${esc(u.length)}). Planes within ${state.inputs.unit_system==='SI'?'13 mm':'0.5 in'} are coplanar; overlapping projections combine; flaws combine when their separations are within half the extent of the larger one (Figure 9.8(b)/(c)). An embedded flaw with d &lt; 0.4a is first recategorized as a surface flaw (Eqs. 9.8/9.9).</p>
    <div class="scroll-table"><table class="trace-table" id="multiple-flaw-table"><thead><tr><th>#</th><th>Label</th><th>Kind</th><th>Plane</th><th>Start</th><th>2c</th><th>a or 2a</th><th>d</th><th></th></tr></thead><tbody>${rows.map((f,i)=>`<tr><td>${i+1}</td><td><input aria-label="Flaw ${i+1} label" data-flaw-row="${i}" data-flaw-key="label" maxlength="120" value="${esc(f.label??'')}"></td><td><select aria-label="Flaw ${i+1} kind" data-flaw-row="${i}" data-flaw-key="kind"><option value="surface" ${(f.kind||'surface')==='surface'?'selected':''}>Surface</option><option value="embedded" ${f.kind==='embedded'?'selected':''}>Embedded</option></select></td>${['plane_offset','start','length','depth','ligament'].map(k=>`<td><input aria-label="Flaw ${i+1} ${k}" data-flaw-row="${i}" data-flaw-key="${k}" type="number" step="any" min="0" value="${esc(f[k]??'')}" ${k==='ligament'&&(f.kind||'surface')!=='embedded'?'disabled':''}></td>`).join('')}<td><button type="button" class="button" data-flaw-remove="${i}">Remove</button></td></tr>`).join('')}</tbody></table></div>
    <div class="method-actions"><button type="button" id="flaw-add" class="button">Add flaw</button><button type="button" id="flaw-group" class="button">Group flaws</button></div>
    ${g?`<div class="source-note" id="multiple-flaw-result">${(g.recategorized||[]).map(r=>`<div>Flaw ${r.flaw+1}: ${esc(r.rule)} → 2c = ${fmt(r.length,6)}, a = ${fmt(r.depth,6)} ${esc(g.unit)}</div>`).join('')}${g.groups.map((r,i)=>`<div>Resulting flaw ${i+1}: flaws ${r.members.map(m=>m+1).join(', ')} · ${r.kind==='embedded'?'embedded':'surface'} · 2c = ${fmt(r.length,6)} · ${r.kind==='embedded'?`2a = ${fmt(r.depth,6)} · d = ${fmt(r.ligament,6)}`:`a = ${fmt(r.depth,6)}`} ${esc(g.unit)} · ${esc(r.rule)} ${r.kind==='embedded'?'<span class="field-help">assess with the embedded-crack route</span>':`<button type="button" class="button" data-flaw-use="${i}">Use as measured flaw</button>`}</div>`).join('')}${g.notes.map(esc).join('<br>')}</div>`:''}</details>`;
}
function bindMultipleFlaws(d) {
  const rows=state.multipleFlaws;
  // Typed fields invalidate on input (immediately, focus kept); selects on change (Codex review 0.54.1, R1).
  document.querySelectorAll('[data-flaw-row]').forEach(el=>el[el.tagName==='SELECT'?'onchange':'oninput']=()=>{const f=rows[Number(el.dataset.flawRow)],k=el.dataset.flawKey;
    if(k==='kind'){if(el.value==='surface'){delete f.kind;delete f.ligament;}else f.kind=el.value;staleTool('multipleFlawResult');render();return;}
    f[k]=k==='label'?el.value:(el.value===''?null:Number(el.value));if(f.ligament===null)delete f.ligament;staleTool('multipleFlawResult');});
  $('#flaw-add').onclick=()=>{rows.push({label:'',plane_offset:0,start:null,length:null,depth:null});state.multipleFlawResult=null;render();};
  document.querySelectorAll('[data-flaw-remove]').forEach(b=>b.onclick=()=>{rows.splice(Number(b.dataset.flawRemove),1);state.multipleFlawResult=null;render();});
  $('#flaw-group').onclick=()=>perform(async()=>{
    state.multipleFlawResult=await api('/api/multiple-flaws',{method:'POST',body:JSON.stringify({unit_system:state.inputs.unit_system,flaws:rows})});render();
  });
  document.querySelectorAll('[data-flaw-use]').forEach(b=>b.onclick=()=>{
    const i=Number(b.dataset.flawUse),r=state.multipleFlawResult.groups[i];
    Object.assign(d,{measured_length:r.length,measured_depth:r.depth,length_method:'principal',depth_method:'measured',flaw_group:{flaws:clone(rows),selected:i}});
    state.characterizationPreview=null;render();status('9.3.6.5 resulting flaw copied to the characterization; preview and apply it');
  });
}
function bindCharacterization() {
  if(!$('#characterization-details'))return;
  const d=characterizationDraft();
  bindMultipleFlaws(d);
  const details=$('#characterization-details');if(details)details.ontoggle=()=>{state.characterizationOpen=details.open;};
  document.querySelectorAll('[data-char]').forEach(el=>el.onchange=()=>{
    const key=el.dataset.char;
    d[key]=el.tagName==='SELECT'||key==='source'?el.value:(el.value===''?null:Number(el.value));
    if(['measured_length','measured_depth','length_method','depth_method'].includes(key))d.flaw_group=null;
    state.characterizationPreview=null;
    if(el.tagName==='SELECT')render();
  });
  const body=()=>{const x=clone(d);if(x.length_method!=='option_2'){x.alpha=null;x.sigma1=null;x.sigma2=null;}if(x.depth_method==='default_surface'){x.measured_depth=null;}if(x.depth_method!=='oblique')x.theta=null;return x;};
  $('#characterization-preview').onclick=()=>perform(async()=>{
    state.characterizationPreview=await api('/api/characterization',{method:'POST',body:JSON.stringify({unit_system:state.inputs.unit_system,thickness:state.inputs.thickness,characterization:body()})});
    render();
  });
  $('#characterization-apply').onclick=()=>{
    const p=state.characterizationPreview;if(!p||!p.applicable)return;
    state.characterization=body();state.inputs.half_length=p.half_length;state.inputs.depth=p.depth;
    state.characterizationPreview=null;invalidate();render();status('Characterized dimensions applied · run the calculation to record them');
  };
  if($('#characterization-remove'))$('#characterization-remove').onclick=()=>{state.characterization=null;state.characterizationDraft=null;state.characterizationPreview=null;invalidate();render();};
}
// 0.99.11 (EDR-H50): the printed 9F.5 laws beyond the four Paris-type forms, with custom constants, in the growth and remaining-life forms.
const ANNEX_EXTRA=[['paris_temperature','Paris, temperature adjusted (9F.137–9F.139)'],['modified_paris_temperature','Modified Paris, temperature adjusted (9F.142/9F.143)'],
  ['bilinear','Bilinear (9F.149/9F.150)'],['trilinear','Trilinear (9F.149–9F.151)'],['modified_forman','Modified Forman (9F.152)'],['nasgro','NASGRO (9F.154)'],
  ['collipriest','Collipriest (9F.155)'],['pipeline_crude','Pipeline steel in crude oil (9F.156–9F.169, SI only)'],['b31_12_hydrogen','B31.12 hydrogen gas (9F.170, Table 9F.10)']];
const isAnnexLaw=l=>ANNEX_EXTRA.some(([v])=>v===l);
function annexKeys(l){
  const cn=['paris_temperature','modified_paris_temperature','modified_forman','nasgro','collipriest'].includes(l),th=cn||['bilinear','trilinear'].includes(l);
  return [...(cn?['c','n']:[]),...(th?['threshold']:[]),...(['paris_temperature','modified_paris_temperature'].includes(l)?['modulus_ratio']:[]),
    ...(['bilinear','trilinear'].includes(l)?['c1','n1','c2','n2','transition_1']:[]),...(l==='trilinear'?['c3','n3','transition_2']:[]),
    ...(['modified_forman','nasgro','collipriest'].includes(l)?['k_ic']:[]),...(l==='modified_forman'?['forman_m','p','q']:[]),...(l==='nasgro'?['closure_f','p','q']:[]),
    ...(l==='collipriest'?['collipriest_a']:[]),...(l==='pipeline_crude'?['crude','h2s_ppm']:[])];
}
const ANNEX_LABELS={c:'C',n:'n',threshold:'ΔK_th',modulus_ratio:'E_y/E_yT (9F.139, ≥ 1)',c1:'C1',n1:'n1',c2:'C2',n2:'n2',transition_1:'ΔK_tran,1',c3:'C3',n3:'n3',transition_2:'ΔK_tran,2',
  k_ic:'K_IC',forman_m:'m_F',p:'p',q:'q',closure_f:'Closure f',collipriest_a:'a (printed factor, 1 = none)',h2s_ppm:'H₂S concentration (ppm)'};
function annexLawFields(f,owner,k){
  const a=f.annex||(f.annex={});
  return annexKeys(f.law).map(key=>key==='crude'?`<div><label for="${owner}-ax-crude">Crude oil</label><select id="${owner}-ax-crude" data-ax="crude" data-ax-owner="${owner}">${[['sweet','Sweet (no H₂S)'],['sour','Sour (with H₂S)']].map(([v,l])=>`<option value="${v}" ${(a.crude||'sweet')===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`
    :`<div><label for="${owner}-ax-${key}">${esc(ANNEX_LABELS[key]||key)}${['threshold','transition_1','transition_2','k_ic'].includes(key)?` (${esc(k)})`:''}</label><input id="${owner}-ax-${key}" data-ax="${key}" data-ax-owner="${owner}" type="number" step="any" value="${a[key]??''}"></div>`).join('')
    +`<p class="field-help wide">${esc(ANNEX_EXTRA.find(([v])=>v===f.law)[1])}: evaluated at every growth step by the same rate equations as the Crack growth laws tool (ΔK, R and K_max from the step).</p>`;
}
function annexLawPayload(f){const a=f.annex||{},keys=annexKeys(f.law);return {law:f.law,...Object.fromEntries(keys.filter(k=>a[k]!==null&&a[k]!==undefined&&a[k]!=='').map(k=>[k,a[k]]))};}
function bindAnnexLaw(){document.querySelectorAll('[data-ax]').forEach(el=>{const handler=()=>{const f=el.dataset.axOwner==='growth'?growthForm():state.remainingLife;f.annex=f.annex||{};
  f.annex[el.dataset.ax]=el.tagName==='SELECT'?el.value:(el.value===''?null:Number(el.value));if(el.dataset.axOwner==='growth')state.growthResult=null;else invalidate();if(el.tagName==='SELECT')render();};
  if(el.tagName==='SELECT')el.onchange=handler;else el.oninput=handler;});}
const GROWTH_PRESETS=[['barsom_ferritic_pearlitic','Table 9F.4/9F.4M · Barsom upper bound · ferritic-pearlitic steels, air'],['barsom_martensitic','Table 9F.4/9F.4M · Barsom upper bound · martensitic steels, air'],['barsom_austenitic','Table 9F.4/9F.4M · Barsom upper bound · austenitic stainless steels, air'],['welded_upper','Table 9F.5/9F.5M · welded joints, upper bound (99.5 %), air'],['welded_mean','Table 9F.5/9F.5M · welded joints, mean (50 %), air'],['custom','Custom constants (user-supplied source)']];
function growthForm() {
  return state.growthForm??={preset:'barsom_ferritic_pearlitic',law:'paris_threshold',c:null,n:null,walker_m:0,threshold_mode:'barsom',threshold:0,min_load_factor:0,target_cycles:100000,step_fraction:0.01,source:'',required_cycles:null,life_margin:1,loading_mode:'constant',blocks:[{cycles:1,min_factor:0,max_factor:1}],block_source:'',history:'',rainflow:null};
}
function growthView() {
  const f=growthForm(),r=state.growthResult,u=unitLabels(state.inputs.unit_system),k=state.inputs.unit_system==='SI'?'MPa√m':'ksi√in',rate=state.inputs.unit_system==='SI'?'mm/cycle':'in/cycle';
  const sel=(key,label,options)=>`<div class="wide"><label for="growth-${key}">${esc(label)}</label><select id="growth-${key}" data-growth="${key}">${options.map(([v,l])=>`<option value="${v}" ${f[key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(key,label,unit)=>`<div><label for="growth-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="growth-${key}" data-growth="${key}" type="number" step="any" value="${f[key]??''}"></div>`;
  const custom=f.preset==='custom';
  const rows=r?r.history.filter((h,i,all)=>i===0||i===all.length-1||i%Math.max(1,Math.ceil(all.length/25))===0):[];
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Fatigue crack growth · 9F.5.2</h2><span class="chip amber">NO REMAINING-LIFE DISPOSITION</span></div><div class="card-body basis-form"><div class="plain-note" id="growth-basis"><p class="method-line">Grows the current assessment crack under cyclic primary loading (9.5.1.1(e)) with the selected growth law. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>Grows the current assessment crack while the primary loading cycles between load factors of its full value: at constant amplitude (f_min to 1), or as a repeated block of load steps (9.5.1.1(e), PDF 475), which can be built from a load history by Annex 14C rainflow counting. Block rates are summed linearly per cycle; no retardation is modelled. Residual and secondary stresses stay constant. Depth grows with the deepest-point ΔK and half-length with the surface-point ΔK. Growth stops at the target cycles, the a/t = 0.8 or a/c = 1 limits, a solution-domain error, or when the FAD point at full load leaves the envelope. Requires automatic Table 9B.12 coefficients and automatic Table 9.3 ξ (or no FAD) and no recorded 9.3.6 characterization.</p></details></div><div class="field-grid">
    ${sel('preset','Crack growth data',GROWTH_PRESETS)}
    ${custom?`${sel('law','Growth law',[['paris','Paris (9F.134)'],['paris_threshold','Paris with threshold (9F.135/136)'],['modified_paris','Modified Paris, welded joints (9F.140/141)'],['walker','Walker (9F.144–146)'],...ANNEX_EXTRA])}${isAnnexLaw(f.law)?annexLawFields(f,'growth',k):`${num('c','C',`${rate}, ${k}`)}${num('n','n','')}${f.law==='walker'?num('walker_m','Walker m','0–1'):''}${sel('threshold_mode','Threshold ΔKth',[['none','None'],['constant','Constant'],['barsom','Barsom 6.37(1 − 0.85R) ksi√in / 7.0(1 − 0.85R) MPa√m']])}${f.threshold_mode==='constant'?num('threshold','ΔKth',k):''}`}`:''}
    ${sel('loading_mode','Cyclic loading',[['constant','Constant amplitude · f_min to full load'],['block','Variable amplitude · repeated load block']])}
    ${f.loading_mode==='block'?blockEditor(f):num('min_load_factor','Minimum load factor, f_min (0 ≤ f < 1)','')}${num('target_cycles','Target cycles','')}${num('step_fraction','Integration block, Δa/a and Δc/c','0.001–0.05')}
    ${num('required_cycles','Required operating cycles (optional, 9.5.1.2 STEP 6)','')}${num('life_margin','In-service margin factor (≥ 1)','')}
    <div class="wide"><label for="growth-source">Data source and environment basis</label><input id="growth-source" data-growth="source" maxlength="2000" value="${esc(f.source)}"></div></div>
    <div class="method-actions"><button type="button" id="growth-run" class="button primary">Run growth</button></div></div></div>
    <div class="column-stack"><div class="card" id="growth-result"><div class="card-head"><h2>Growth result</h2><span class="chip">${r?esc(r.stop.replaceAll('_',' ').toUpperCase()):'NOT RUN'}</span></div>${toolSummary('growth',r)}${r?`<div class="card-body"><p class="plain-note" id="growth-summary">${fmt(r.cycles,0)} cycles · a = ${fmt(r.a,5)} ${esc(r.unit)} · c = ${fmt(r.c,5)} ${esc(r.unit)} · law ${esc(r.law.replaceAll('_',' '))} · C = ${esc(String(r.law_c))} · n = ${esc(String(r.law_n))}${r.loading?.mode==='variable_amplitude_block'?` · ${r.loading.steps.length}-step block of ${fmt(r.loading.cycles_per_block,0)} cycles · ${fmt(r.loading.blocks_completed,2)} blocks`:''}${r.threshold_mode!=='none'?` · ΔKth ${esc(r.threshold_mode==='barsom'?'Barsom (R-dependent)':String(r.threshold))}`:''}${r.preset_record?` · ${esc(r.preset_record.table)} (PDF ${r.preset_record.pdf_page})`:''}</p>${growthLife(r.remaining_life)}</div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Cycles</th><th>a (${esc(r.unit)})</th><th>c (${esc(r.unit)})</th><th>ΔK base</th><th>ΔK edge</th><th>R base</th><th>Lr</th><th>Kr base</th><th>FAD</th></tr></thead><tbody>${rows.map(h=>`<tr><td class="mono">${fmt(h.cycles,0)}</td><td class="mono">${fmt(h.a,5)}</td><td class="mono">${fmt(h.c,5)}</td><td class="mono">${h.delta_k_base==null?'—':fmt(h.delta_k_base,4)}</td><td class="mono">${h.delta_k_edge==null?'—':fmt(h.delta_k_edge,4)}</td><td class="mono">${h.r_base==null?'—':fmt(h.r_base,4)}</td><td class="mono">${h.lr==null?'—':fmt(h.lr,4)}</td><td class="mono">${h.kr_base==null?'—':fmt(h.kr_base,4)}</td><td>${esc(h.fad_status?h.fad_status.replaceAll('_',' '):(h.stop_step?'limit step':'—'))}</td></tr>`).join('')}</tbody></table></div><div class="source-note">ΔK in ${esc(kLabel(r.k_unit))}. ${r.notes.map(esc).join(' ')}</div>${toolSaveBar('growth')}`:'<div class="card-body plain-note">Configure the growth law and cycling, then run.</div>'}</div></div></div>`;
}
function blockEditor(f) {
  const rf=f.rainflow;
  return `<div class="wide" id="growth-block"><span class="field-caption">Repeated load block · cycles and primary-load factors (0 ≤ f_min &lt; f_max ≤ 1 of the assessment load)</span><div class="scroll-table"><table class="trace-table block-table"><thead><tr><th>Step</th><th>Cycles</th><th>f_min</th><th>f_max</th><th></th></tr></thead><tbody>${f.blocks.map((b,i)=>`<tr><td class="mono">${i+1}</td>${['cycles','min_factor','max_factor'].map(key=>`<td><input aria-label="Step ${i+1} ${key.replace('_',' ')}" data-block="${i}" data-block-key="${key}" type="number" step="any" value="${b[key]??''}"></td>`).join('')}<td><button type="button" class="button quiet" data-remove-step="${i}" ${f.blocks.length===1?'disabled':''}>Remove</button></td></tr>`).join('')}</tbody></table></div>
    <div class="method-actions"><button type="button" id="growth-add-step" class="button">Add step</button></div>
    <label for="growth-history" style="margin-top:14px">Load history for rainflow counting (load factors, separated by spaces, commas or new lines)</label><textarea id="growth-history" rows="3" placeholder="e.g. 0 1 0.3 0.8 0 1">${esc(f.history)}</textarea>
    <div class="method-actions"><button type="button" id="growth-rainflow" class="button">Count cycles into block · Annex 14C</button></div>
    ${rf?`<p class="field-help" id="growth-rainflow-note">${rf.cycle_count} full cycle(s) counted by ${esc(rf.source)} and grouped into ${rf.block.length} step(s). ${esc(rf.notes[0])}</p>`:''}
    <label for="growth-block_source" style="margin-top:14px">Load block source</label><input id="growth-block_source" data-growth="block_source" maxlength="2000" value="${esc(f.block_source)}"></div>`;
}
function growthLife(l) {
  if(!l)return '';
  const c=l.comparison,word={numerically_met:'numerically met',not_met:'not met',not_determined:'not determined'};
  return `<div id="growth-life" class="screening-summary" role="status"><strong>Remaining life (${esc(l.level)}): ${esc(l.status.replaceAll('_',' '))}</strong><span>${esc(l.basis)} Cycles: ${fmt(l.cycles,0)}.</span>${c?`<span>Required ${fmt(c.required_cycles,0)} × margin ${fmt(c.margin,3)} = ${fmt(c.required_with_margin,0)} cycles · numerical criterion ${esc(word[c.criterion])}</span>`:''}<span>Not evaluated: ${l.conditions_not_evaluated.map(esc).join(' ')} Disposition: not evaluated.</span></div>`;
}
function bindGrowth() {
  bindAnnexLaw();
  const f=growthForm();
  document.querySelectorAll('[data-growth]').forEach(el=>el[el.tagName==='SELECT'?'onchange':'oninput']=()=>{
    // Text stays text by input type (Codex review 0.55.1, N1): 'block_source' was previously coerced
    // through Number(), turning ordinary text into NaN -> null and failing the GrowthSettings schema.
    const key=el.dataset.growth;f[key]=el.tagName==='SELECT'||el.type!=='number'?el.value:(el.value===''?null:Number(el.value));staleTool('growthResult');
    if(el.tagName==='SELECT')render();
  });
  document.querySelectorAll('[data-block]').forEach(el=>el.oninput=()=>{f.blocks[Number(el.dataset.block)][el.dataset.blockKey]=el.value===''?null:Number(el.value);staleTool('growthResult');});
  document.querySelectorAll('[data-remove-step]').forEach(el=>el.onclick=()=>{if(f.blocks.length===1)return;f.blocks.splice(Number(el.dataset.removeStep),1);state.growthResult=null;render();});
  if($('#growth-add-step'))$('#growth-add-step').onclick=()=>{f.blocks.push({cycles:1,min_factor:0,max_factor:1});state.growthResult=null;render();};
  if($('#growth-history'))$('#growth-history').oninput=e=>{f.history=e.target.value;};
  if($('#growth-rainflow'))$('#growth-rainflow').onclick=()=>perform(async()=>{
    const values=f.history.trim().split(/[\s,;]+/).filter(Boolean).map(Number);
    if(values.length<2||values.some(v=>!Number.isFinite(v)))throw new Error('Enter at least two finite load factors.');
    const counted=await api('/api/rainflow',{method:'POST',body:JSON.stringify({values})});
    f.rainflow=counted;f.blocks=counted.block.map(b=>({...b}));f.block_source=`Annex 14C.3.1 rainflow count of a load-factor history (${values.length} points)`;
    state.growthResult=null;render();status(`Rainflow counting · ${counted.cycle_count} cycle(s) in ${counted.block.length} step(s)`);
  });
  $('#growth-run').onclick=()=>perform(async()=>{
    const {loading_mode,blocks,block_source,history,rainflow,annex,...growth}=f;
    if(loading_mode==='block')Object.assign(growth,{min_load_factor:0,blocks,block_source});
    if(growth.preset==='custom'&&isAnnexLaw(growth.law)){growth.annex_law=annexLawPayload(f);growth.law='paris_threshold';}
    state.growthResult=await api('/api/crack-growth',{method:'POST',body:JSON.stringify({calculation:requestPayload(),growth})});
    render();status('Fatigue growth calculated · remaining life not evaluated');
  });
}
function recategorizedHalfLength() {
  const c=state.result?.characterization||state.characterizationPreview;
  return c&&['recategorize','through_wall'].includes(c.category)?(c.through_wall_half_length??c.half_length):null;
}
function throughWallForm() {
  const v=state.inputs;
  if(!state.throughWallForm||state.throughWallForm.unit_system!==v.unit_system)state.throughWallForm={unit_system:v.unit_system,orientation:'longitudinal',axial_force:0,moment:0,loading:'pressure',inside_radius:v.inside_radius,thickness:v.thickness,half_length:v.half_length,pressure:v.pressure,membrane_stress:0,bending_stress:0,crack_face_pressure:0,residual_membrane:v.residual_stress||0,residual_bending:0,yield_strength:v.yield_strength,toughness:v.toughness,constraint:'plane_strain',lr_max:1,source:''};
  return state.throughWallForm;
}
function throughWallView() {
  const f=throughWallForm(),u=unitLabels(f.unit_system),r=state.throughWallResult,ct=recategorizedHalfLength(),pressure=f.loading==='pressure';
  const num=(key,label,unit)=>`<div><label for="tw-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="tw-${key}" data-tw="${key}" type="number" step="any" value="${f[key]??''}"></div>`;
  const sel=(key,label,options)=>`<div><label for="tw-${key}">${esc(label)}</label><select id="tw-${key}" data-tw-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${f[key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const ref=r?.reference_stress,k=r?.k_unit,circ=f.orientation==='circumferential',force=u.length==='mm'?'N':'lbf',mom=u.length==='mm'?'N·mm':'lbf·in';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Through-wall ${circ?'circumferential crack · KCTCC1/2':'longitudinal crack · KCTCL'}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form"><div class="plain-note" id="tw-basis"><p class="method-line">Through-wall crack in a cylinder (${circ?'circumferential · KCTCC1/2':'longitudinal · KCTCL'}), assessed on the FAD with the paired reference stress. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>${circ?`A circumferential crack through the full wall of a cylinder, length 2c (9B.5.2/9B.5.3 · PDF 546–547; Figure 9B.12 · PDF 756). K at the inside and outside surfaces from ${pressure?'internal pressure with the end-cap axial stress, any net-section axial force and crack-face pressure (Eqs. 9B.164/9B.167), plus net-section bending σgb·G5 (Eqs. 9B.170/9B.175)':'membrane and through-wall bending stress with crack-face pressure (Eq. 9B.162)'}, using Tables 9B.8/9B.9 (PDF 593–594) with per-row λ project limits. Reference stress Eq. 9C.51 (RCTCC1${pressure?', Pm = U·Pm,eq with U at a/t = 1':''}), plus the Eq. 9C.61 moment term (RCTCC2) when a moment is entered (PDF 785–787, 791).`:`A crack through the full wall of a cylinder, length 2c (9B.5.1 · PDF 545–546; Figure 9B.11 · PDF 756). K at the inside and outside surfaces from ${pressure?'internal pressure with crack-face pressure (Eq. 9B.159)':'membrane and through-wall bending stress with crack-face pressure (Eq. 9B.157); σb &gt; 0 is tension at the inside surface'}, using G0, G1, Gp from Tables 9B.6/9B.7 (PDF 591–592) interpolated in t/Ri, λ = 1.818c/√(Ri·t) ≤ 9 (project limit). Reference stress Eq. 9C.47 with the Folias factor Mt (Eq. 9C.8 · PDF 776, 785).`} Use it for flaws characterized as through-wall or recategorized under 9.3.6.6. Applicability is not established.</p></details></div><div class="field-grid">
    ${sel('orientation','Crack orientation',[['longitudinal','Longitudinal · KCTCL'],['circumferential','Circumferential · KCTCC1/2']])}${sel('loading','Primary loading',[['pressure','Internal pressure'],['membrane_bending','Membrane + bending']])}${sel('constraint','Crack-tip constraint',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}
    ${num('inside_radius','Inside radius, Ri',u.length)}${num('thickness','Thickness, t',u.length)}${num('half_length','Half crack length, c',u.length)}
    ${pressure?num('pressure','Internal pressure, p',u.stress)+(circ?num('axial_force','Net-section axial force, F',force)+num('moment','Net-section bending moment, M',mom):''):`${num('membrane_stress','Membrane stress, σm',u.stress)}${num('bending_stress','Through-wall bending stress, σb',u.stress)}${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}${linearHelper('tw',f.linear_stress,u)}`}
    ${num('residual_membrane','Residual membrane stress',u.stress)}${num('residual_bending','Residual bending stress',u.stress)}
    ${num('yield_strength','Yield strength',u.stress)}${kmatNum('tw',f)}${num('lr_max','Lr cut-off (0 < Lr,max ≤ 1)','')}
    <div class="wide"><label for="tw-source">Input source / notes</label><input id="tw-source" data-tw="source" maxlength="2000" value="${esc(f.source)}"></div></div>
    <div class="method-actions"><button type="button" id="tw-run" class="button primary">Calculate</button><button type="button" id="tw-from-assessment" class="button">Use assessment inputs</button>${ct!=null?`<button type="button" id="tw-use-ct" class="button">Use recategorized c = ${fmt(ct,4)} ${esc(u.length)} (9.3.6.6)</button>`:''}</div></div></div>
    <div class="column-stack">${figureCard('tw-figure','Through-wall crack geometry')}<div class="card" id="tw-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('through_wall',r)}${r?`<div class="card-body"><p class="plain-note" id="tw-summary">${esc(r.solution)} · t/Ri = ${fmt(r.t_over_ri,5)} · λ = ${fmt(r.lambda,4)} (limit ${fmt(r.lambda_max,1)}) · ${r.orientation==='circumferential'?`Z = ${fmt(ref.z,4)}${ref.u!=null?` · U = ${fmt(ref.u,4)}`:''}`:`Mt = ${fmt(ref.mt,4)}`} · Pm = ${fmt(ref.pm,4)} ${esc(r.stress_unit)} · Pb = ${fmt(ref.pb,4)} ${esc(r.stress_unit)}<br>σref = ${fmt(ref.sigma_ref,4)} ${esc(r.stress_unit)} (${r.orientation==='circumferential'?(ref.branch==='RCTCC2'?'Eqs. 9C.51 + 9C.61':'Eq. 9C.51'):'Eq. 9C.47'}) · Lr = ${fmt(r.lr,5)}${r.governing_surface?` · governing surface: ${esc(r.governing_surface)}`:''}</p></div><div class="scroll-table"><table class="trace-table tw-table"><thead><tr><th>Surface</th><th>G0</th><th>G1</th><th>Gp</th><th>K<sub>P</sub> (${esc(kLabel(k))})</th><th>K<sub>residual</sub></th><th>ξ</th><th>Kr</th><th>Boundary</th></tr></thead><tbody>${r.points.map(p=>`<tr><td>${esc(p.surface)}</td><td class="mono">${fmt(p.g.G0,4)}</td><td class="mono">${fmt(p.g.G1,4)}</td><td class="mono">${fmt(p.g.Gp,4)}</td><td class="mono">${kShow(p.kp,k)}</td><td class="mono">${kShow(p.k_residual,k)}</td><td class="mono">${p.fad.xi==null?'—':fmt(p.fad.xi,4)}</td><td class="mono">${p.fad.kr==null?'—':fmt(p.fad.kr,4)}</td><td class="mono">${p.fad.kr_limit==null?'beyond cut-off':fmt(p.fad.kr_limit,4)}</td></tr>`).join('')}</tbody></table></div><div class="source-note">${r.points.map(p=>esc(`${p.surface}: Table ${p.lookup.table}, Eq. ${p.equation}; ${p.fad.missing||p.fad.xi_source}`)).join('<br>')}<br>${r.notes.map(esc).join('<br>')}</div>${limitsTable('tw-limits','tw',r.limits)}${toolSaveBar('through_wall')}`:'<div class="card-body plain-note">Enter the crack and loading, then calculate.</div>'}</div></div></div>`;
}
function bindThroughWall() {
  const f=throughWallForm();
  document.querySelectorAll('[data-tw]').forEach(el=>el.oninput=()=>{const k=el.dataset.tw;f[k]=toolValue(el,f);if(k==='membrane_stress'||k==='bending_stress')delete f.linear_stress;staleTool('throughWallResult');loadFigure('tw-figure',250);});
  document.querySelectorAll('[data-tw-select]').forEach(el=>el.onchange=()=>{f[el.dataset.twSelect]=el.value;state.throughWallResult=null;render();});
  $('#tw-from-assessment').onclick=()=>{state.throughWallForm=null;state.throughWallResult=null;render();};
  if($('#tw-use-ct'))$('#tw-use-ct').onclick=()=>{f.half_length=recategorizedHalfLength();state.throughWallResult=null;render();status('Recategorized through-wall half-length applied (Eq. 9.10)');};
  $('#tw-run').onclick=()=>perform(async()=>{
    const pressure=f.loading==='pressure';
    const body={...f,...(pressure?{membrane_stress:0,bending_stress:0,crack_face_pressure:0}:{pressure:0}),...(pressure&&f.orientation==='circumferential'?{}:{axial_force:0,moment:0})};
    for(const k of ['residual_membrane','residual_bending','membrane_stress','bending_stress','crack_face_pressure','pressure','axial_force','moment'])body[k]=body[k]??0;
    state.throughWallResult=await api('/api/through-wall',{method:'POST',body:JSON.stringify(body)});
    render();status('Through-wall crack calculated · FFS acceptance not evaluated');
  });
}
function lbbForm() {
  const v=state.inputs;
  if(!state.lbbForm||state.lbbForm.unit_system!==v.unit_system)state.lbbForm={unit_system:v.unit_system,orientation:'longitudinal',axial_force:0,moment:0,loading:'pressure',inside_radius:v.inside_radius,thickness:v.thickness,flaw_half_length:v.half_length,flaw_depth:v.depth,pressure:v.pressure,membrane_stress:0,bending_stress:0,crack_face_pressure:0,residual_membrane:v.residual_stress||0,residual_bending:0,yield_strength:v.yield_strength,toughness:v.toughness,constraint:'plane_strain',lr_max:1,modulus:typicalModulus(v.unit_system),use_plasticity:true,detectable_area:null,detectable_area_source:'',source:''};
  return state.lbbForm;
}
// Level 1 screening (9.4.2): Figures 9.12–9.18 with Table 9.2 reference temperature.
const L1_DECLARATIONS=[['design_basis_ok','9.2.2(a) Original design per Part 2, 2.2.3'],['not_creep','9.2.2(b) Not in the creep range'],['no_dynamic','9.2.2(c) No significant dynamic loading'],
  ['no_growth','9.2.2(d) No crack growth expected in service'],['principal_orientation','Flaw perpendicular to a principal stress'],['membrane_only','Pressure only, membrane stress field'],
  ['within_design','Membrane stress within the original design limits'],['v_groove','Single-V or double-V weld joint'],['p1_carbon','Carbon steel, P1 Group 1 or 2'],['toughness_ok','Toughness not degraded (≥ lower-bound KIC)']];
function level1Form(){
  const i=state.inputs;
  // The form keeps its own unit system (switched in the form); 'Use assessment inputs' resets it from the assessment.
  if(!state.level1Form)state.level1Form={unit_system:i.unit_system,component:'cylinder',joint:'longitudinal',orientation:'parallel',location:'weld',pwht:'uncertain',depth_qualified:true,
    thickness:i.thickness,inside_radius:i.inside_radius,depth:i.depth,length:i.half_length!=null?2*i.half_length:null,temperature:i.temperature,tref_mode:'table',material_class:'carbon',exemption_curve:'B',smys:null,tref:null,tref_source:'',
    lmsd:null,allowable_stress:null,smys_base:null,smts_base:null,...Object.fromEntries(L1_DECLARATIONS.map(([k])=>[k,null]))};
  return state.level1Form;
}
function level1View(){
  const f=level1Form(),r=state.level1Result,si=f.unit_system==='SI',L=si?'mm':'in',T=si?'°C':'°F',S=si?'MPa':'ksi';
  const num=(k,label,unit)=>`<div><label for="l1-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="l1-${k}" data-l1="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="l1-${k}">${esc(label)}</label><select id="l1-${k}" data-l1-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const tri=(k,label)=>`<div><label for="l1-${k}">${esc(label)}</label><select id="l1-${k}" data-l1-tri="${k}"><option value="" ${f[k]==null?'selected':''}>Not declared</option><option value="true" ${f[k]===true?'selected':''}>Yes</option><option value="false" ${f[k]===false?'selected':''}>No</option></select></div>`;
  const chip=r?({within_screening:'WITHIN SCREENING CURVE',exceeds_screening:'EXCEEDS SCREENING CURVE',below_figure:'BELOW FIGURE RANGE'}[r.status]):'NOT CALCULATED';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Level 1 assessment · 9.4.2</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="l1-basis"><p class="method-line">Level 1 screening: the permissible flaw length from the Figure 9.12–9.18${si?'M':''} curves for the selected component, curve and material. A screening length, not a disposition.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>Screening curves of Figures 9.12–9.18 (PDF 501–514): the permissible flaw length 2c at T − T<sub>ref</sub> + ${si?'56 °C':'100 °F'} for the component, joint, depth curve (¼-t or 1-t, STEP 4) and material curve (A base metal, B weld with PWHT, C weld without PWHT). T<sub>ref</sub> from Table 9.2${si?'M':''} by exemption curve and SMYS (STEP 5). The 9.2.2(e)(1) limits are checked where the inputs allow; the rest are declarations.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('component','Component',[['cylinder','Cylinder'],['sphere','Sphere'],['plate','Flat plate']])}
    ${f.component==='cylinder'?sel('joint','Weld joint',[['longitudinal','Longitudinal joint'],['circumferential','Circumferential joint']]):''}${sel('orientation','Flaw relative to the joint',[['parallel','Parallel to the joint'],...(f.component==='plate'?[]:[['perpendicular','Perpendicular to the joint']])])}
    ${sel('location','Flaw location',[['weld','At the weld (within 2t of the centreline)'],['base','Base metal']])}${sel('pwht','PWHT',[['yes','Yes'],['no','No'],['uncertain','In question (use Curve C)']])}
    ${num('thickness','Current thickness, t',L)}${f.component!=='plate'?num('inside_radius','Inside radius, R',L):''}${num('depth','Flaw depth, a',L)}${num('length','Flaw length, 2c',L)}
    <div class="wide"><label class="inline-check" for="l1-depth_qualified"><input id="l1-depth_qualified" type="checkbox" ${f.depth_qualified?'checked':''}> Depth established by qualified NDE (otherwise the 1-t curve is used)</label></div>
    ${num('temperature','Assessment temperature, T (consider the CET)',T)}${sel('tref_mode','Reference temperature',[['table',`Table 9.2${si?'M':''}`],['supplied','Supplied']])}
    ${f.tref_mode==='table'?sel('material_class','Material',[['carbon','Carbon steel (20 J / 15 ft-lb)'],['low_alloy','Low-alloy steel (27 J / 20 ft-lb)']])+sel('exemption_curve','Part 3 exemption curve (Table 3.2)',[['A','Curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']])+num('smys','SMYS at ambient temperature',S):num('tref','Reference temperature, Tref',T)+`<div class="wide"><label for="l1-tref_source">Tref source</label><input id="l1-tref_source" data-l1="tref_source" maxlength="2000" value="${esc(f.tref_source||'')}"></div>`}
    ${f.component!=='plate'?num('lmsd','Distance to the nearest major structural discontinuity, Lmsd',L):''}${num('allowable_stress','Allowable stress (original code)',S)}${num('smys_base','SMYS, base material',S)}${num('smts_base','SMTS, base material',S)}
    ${L1_DECLARATIONS.map(([k,l])=>tri(k,l)).join('')}</div>
    <div class="method-actions"><button type="button" id="l1-run" class="button primary">Calculate</button><button type="button" id="l1-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="l1-result"><div class="card-head"><h2>Result</h2><span class="chip ${r&&r.status!=='within_screening'?'amber':''}">${chip}</span></div>${toolSummary('level1',r)}${r?level1Result(r)+toolSaveBar('level1'):'<div class="empty-result">Enter the flaw and material data and calculate.</div>'}</div></div></div>`;
}
function level1Result(r){
  const lt=r.length_unit,tu=r.temperature_unit,curveName={quarter_t:'¼-t',one_t:'1-t'}[r.depth_curve],tr=r.reference_temperature_record;
  const fx=(v,d=4)=>Number(v).toLocaleString('en-US',{maximumSignificantDigits:d});
  const rows=[['Figure',`${esc(r.figure)} · ${esc(r.figure_title)} (PDF ${r.pdf_page})`],['Screening curve',`${curveName} Curve ${r.material_curve}`],
    ['Reference temperature',tr.table?`${fx(r.reference_temperature)} ${tu} (Table ${tr.table}, ${esc(tr.material_class.replace('_',' '))} steel, Curve ${tr.curve}, SMYS ${fx(tr.smys)}${tr.weight&&tr.weight%1?' interpolated':''})`:`${fx(r.reference_temperature)} ${tu} supplied`],
    ['Abscissa',`${esc(r.x_axis.split(',')[0])} = ${fx(r.x)} ${tu}`],
    ['Permissible length 2c',r.allowable_length==null?'None (below the figure range)':`${fx(r.allowable_length)} ${lt}`],['Measured length 2c',`${fx(r.measured_length)} ${lt}`],
    ['STEP 7',r.screening_met?'Permissible length ≥ measured length: screening criterion met (numerical)':'Screening criterion not met: refine the data, or perform Level 2 or Level 3 (9.4.2.4)'],
    ['9.2.2 limits',r.blocking.length?`Not met: ${r.blocking.map(esc).join('; ')}`:r.not_declared.length?`${r.not_declared.length} item(s) not declared`:'All checked items satisfied']];
  return `<div class="card-body"><div id="l1-chart">${level1Chart(r)}</div></div><div class="scroll-table"><table class="trace-table"><tbody>${rows.map(([k,v])=>`<tr><td>${k}</td><td>${v}</td></tr>`).join('')}</tbody></table></div>
    <details class="l1-checks"><summary>9.2.2 applicability (${r.checks.filter(c=>c.status==='satisfied').length}/${r.checks.length} satisfied)</summary><table class="trace-table"><tbody>${r.checks.map(c=>`<tr><td>${esc(c.item)}</td><td>${{satisfied:'✓ Satisfied',not_satisfied:'✗ Not satisfied',not_declared:'— Not declared'}[c.status]}</td><td>${esc(c.detail)}</td></tr>`).join('')}</tbody></table></details>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>${esc(r.extraction)} ${esc(r.interpolation)} Level 1 compares lengths only; it is not an equipment acceptance.</div>`;
}
function level1Chart(r){
  // The selected figure's six screening curves, the selected curve highlighted, and the flaw point.
  const w=520,h=300,ml=48,mr=14,mt=14,mb=40,xmax=r.unit_system==='SI'?120:200,ymax=r.max_length*1.0;
  const X=x=>ml+Math.min(Math.max(x,0),xmax)/xmax*(w-ml-mr),Y=y=>h-mb-Math.min(y,ymax)/ymax*(h-mt-mb);
  const colors={A:'#0a66ff',B:'#2fa84f',C:'#c2410c'};
  let out=`<svg class="l1-figure" viewBox="0 0 ${w} ${h}" role="img" aria-label="Figure ${esc(r.figure)} screening curves with the flaw point">`;
  for(let i=0;i<=(r.unit_system==='SI'?6:4);i++){const v=i*(r.unit_system==='SI'?20:50);out+=`<line x1="${X(v)}" y1="${mt}" x2="${X(v)}" y2="${h-mb}" stroke="#ececf0"/><text x="${X(v)}" y="${h-mb+14}" font-size="10" text-anchor="middle" fill="#6e6e73">${v}</text>`;}
  const ystep=r.unit_system==='SI'?50:1;for(let v=0;v<=ymax+1e-9;v+=ystep){out+=`<line x1="${ml}" y1="${Y(v)}" x2="${w-mr}" y2="${Y(v)}" stroke="#ececf0"/><text x="${ml-6}" y="${Y(v)+3}" font-size="10" text-anchor="end" fill="#6e6e73">${v}</text>`;}
  for(const depth of ['quarter_t','one_t'])for(const k of ['A','B','C']){const sel=depth===r.depth_curve&&k===r.material_curve;const pts=r.curves[depth][k].map(([x,y])=>`${X(x).toFixed(1)},${Y(y).toFixed(1)}`).join(' ');
    out+=`<polyline points="${pts}" fill="none" stroke="${colors[k]}" stroke-width="${sel?3:1.2}" stroke-opacity="${sel?1:.35}" ${depth==='one_t'?'stroke-dasharray="6 4"':''}/>`;
    const last=r.curves[depth][k].at(-1);if(sel)out+=`<text x="${X(last[0])-4}" y="${Y(last[1])-6}" font-size="11" text-anchor="end" fill="${colors[k]}" font-weight="700">${depth==='one_t'?'1-t':'¼-t'} ${k}</text>`;}
  if(r.allowable_length!=null)out+=`<line x1="${X(r.x)}" y1="${Y(0)}" x2="${X(r.x)}" y2="${Y(r.allowable_length)}" stroke="#555" stroke-dasharray="2 3"/><circle cx="${X(r.x)}" cy="${Y(r.allowable_length)}" r="4" fill="#fff" stroke="#333" stroke-width="1.5"/>`;
  out+=`<circle cx="${X(r.x)}" cy="${Y(r.measured_length)}" r="5.5" fill="${r.screening_met?'#0a66ff':'#e5484d'}" stroke="#fff" stroke-width="1.5"/>`;
  out+=`<text x="${(ml+w-mr)/2}" y="${h-8}" font-size="11" text-anchor="middle" fill="#1d1d1f">${esc(r.x_axis)}</text><text x="12" y="${(mt+h-mb)/2}" transform="rotate(-90 12 ${(mt+h-mb)/2})" font-size="11" text-anchor="middle" fill="#1d1d1f">2c, ${esc(r.length_unit)}</text>`;
  return out+'</svg><div class="chart-legend"><span>Filled point: measured 2c</span><span>Open point: permissible 2c</span><span>Solid ¼-t · dashed 1-t · A base · B weld with PWHT · C weld without PWHT</span></div>';
}
function bindLevel1(){
  const f=level1Form();
  document.querySelectorAll('[data-l1]').forEach(el=>el.oninput=()=>{const k=el.dataset.l1;f[k]=toolValue(el,f);staleTool('level1Result');});
  document.querySelectorAll('[data-l1-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.l1Select;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Tc=v=>v==null?v:toSI?(v-32)*5/9:v*9/5+32,Sc=v=>v==null?v:toSI?v*6.894757293168361:v/6.894757293168361;
      for(const k2 of ['thickness','inside_radius','depth','length','lmsd'])f[k2]=Lc(f[k2]);for(const k2 of ['temperature','tref'])f[k2]=Tc(f[k2]);for(const k2 of ['smys','allowable_stress','smys_base','smts_base'])f[k2]=Sc(f[k2]);}
    f[k]=el.value;if(k==='component'){if(el.value==='plate')f.orientation='parallel';f.joint=el.value==='cylinder'?(f.joint||'longitudinal'):null;}
    state.level1Result=null;render();});
  document.querySelectorAll('[data-l1-tri]').forEach(el=>el.onchange=()=>{f[el.dataset.l1Tri]=el.value===''?null:el.value==='true';staleTool('level1Result');});
  $('#l1-depth_qualified').onchange=e=>{f.depth_qualified=e.target.checked;staleTool('level1Result');};
  $('#l1-from-assessment').onclick=()=>{state.level1Form=null;state.level1Result=null;render();status('Level 1 form filled from the assessment inputs');};
  $('#l1-run').onclick=()=>perform(async()=>{
    const body={...f};if(body.component!=='cylinder')body.joint=null;if(body.component==='plate'){body.inside_radius=null;body.lmsd=null;}
    if(body.tref_mode==='table'){body.tref=null;}else{body.smys=null;}
    state.level1Result=await api('/api/level1',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// Circumferential surface cracks (9B.5.7/9B.5.8, 9B.5.13/9B.5.14 with 9C.5.7/9C.5.8, 9C.5.13/9C.5.14).
const CIRC_EXAMPLES={
  '9.6':{unit_system:'SI',shape:'360',surface:'outside',loading:'pressure',inside_radius:244.47,thickness:9.53,depth:3.0,half_length:null,pressure:4.4,axial_force:0,moment:36.8e6,moment_x:0,moment_y:0,
    stress:[0,0,0,0,0],crack_face_pressure:0,polynomial_includes_axial:true,residual:[61.80,12.36,1520.28,-3457.71,2172.27],yield_strength:240,toughness:68.9801,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1.25,
    source:'PTB-14:2023 Example 9.6 (NPS 20 pipe, 360° outside girth-weld crack, weight bending moment, Annex 9D residual stress)'},
  '9.7':{unit_system:'SI',shape:'semi_elliptical',surface:'outside',loading:'polynomial',inside_radius:244.47,thickness:9.53,depth:4.0,half_length:7.5,pressure:4.4,axial_force:0,moment:0,moment_x:36.8e6,moment_y:0,
    stress:[55.3569,0,0,0,0],crack_face_pressure:0,polynomial_includes_axial:true,residual:[61.80,12.36,1520.28,-3457.71,2172.27],yield_strength:240,toughness:68.9801,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1.25,
    source:'PTB-14:2023 Example 9.7 (semi-elliptical outside girth-weld crack, end-cap stress σ0 and net-section bending σ5)'}};
function circForm(){
  const i=state.inputs;
  if(!state.circForm)state.circForm={unit_system:i.unit_system,shape:'semi_elliptical',surface:'inside',loading:'pressure',inside_radius:i.inside_radius,thickness:i.thickness,depth:i.depth,half_length:i.half_length,
    pressure:i.pressure,axial_force:0,moment:0,moment_x:0,moment_y:0,stress:[0,0,0,0,0],crack_face_pressure:i.pressure,polynomial_includes_axial:true,residual:[0,0,0,0,0],
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.circForm;
}
function circView(){
  const f=circForm(),r=state.circResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',F=si?'N':'lbf',M=si?'N·mm':'lbf·in',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="cc-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="cc-${k}" data-cc="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="cc-${k}">${esc(label)}</label><select id="cc-${k}" data-cc-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(S)}), x/t from the cracked surface</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="cc-${key}-${i}">σ${i}</label><input id="cc-${key}-${i}" data-cc-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  const semi=f.shape==='semi_elliptical',poly=f.loading==='polynomial';
  const solution=semi?(poly?'KCSCCE2 / RCSCCE2':'KCSCCE1 / RCSCCE1'):(poly?'KCSCCL2 / RCSCCL2':'KCSCCL1 / RCSCCL1');
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Circumferential surface crack · ${solution}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="cc-basis"><p class="method-line">A circumferential ${semi?'semi-elliptical':'360°'} surface crack in a cylinder, driven by the axial stress normal to the crack plane. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>A circumferential surface crack in a cylinder, ${semi?'semi-elliptical (9B.5.13/9B.5.14, Figure 9B.16, Tables 9B.14/9B.15 · PDF 551–553, 633–716) with reference stress 9C.5.13/9C.5.14':'360° (9B.5.7/9B.5.8, Figure 9B.14, Table 9B.11 · PDF 548–549, 597–598) with reference stress 9C.5.7/9C.5.8'} (PDF 788–792). The stress normal to the crack is the <b>axial</b> stress: ${poly?'enter its fourth-order polynomial (it normally includes the pressure end-cap stress)':'pressure end-cap stress, net-section axial force'+(semi?'':' and net-section bending moment')}. Validated against PTB-14 Examples 9.6 and 9.7. Applicability is not established.</p></details></div>
    <div class="method-actions" style="margin:0 0 14px"><button type="button" class="button" data-cc-example="9.6">Load PTB-14 Example 9.6 (360°)</button><button type="button" class="button" data-cc-example="9.7">Load PTB-14 Example 9.7 (semi-elliptical)</button></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('shape','Crack shape',[['semi_elliptical','Semi-elliptical (length 2c)'],['360','360° around the circumference']])}
    ${sel('surface','Crack surface',[['inside','Inside surface'],['outside','Outside surface']])}${sel('loading','Primary loading',[['pressure',semi?'Pressure and axial force · KCSCCE1':'Pressure, axial force and moment · KCSCCL1'],['polynomial',semi?'Axial stress polynomial with net-section bending · KCSCCE2':'Axial stress polynomial · KCSCCL2']])}
    ${num('inside_radius','Inside radius, Ri',L)}${num('thickness','Thickness, t',L)}${num('depth','Crack depth, a',L)}${semi?num('half_length','Half crack length, c',L):''}${num('pressure','Internal pressure, p',S)}
    ${poly?coeffs('stress','Axial stress σ0–σ4')+(f.surface==='inside'?num('crack_face_pressure','Crack-face pressure, pc',S):'')+(semi?num('moment_x','Net-section moment Mx (σ5, crack centre in tension)',M)+num('moment_y','Net-section moment My (σ6, across the crack)',M)
      +`<div class="wide"><label class="inline-check" for="cc-polynomial_includes_axial"><input id="cc-polynomial_includes_axial" type="checkbox" ${f.polynomial_includes_axial?'checked':''}> The polynomial includes the pressure end-cap and axial-force stress (reference stress uses σml = Pm)</label></div>`:'')
      :num('axial_force','Net-section axial force, F',F)+(semi?'':num('moment','Net-section bending moment, M',M))}
    ${coeffs('residual','Residual stress σ0–σ4 (optional)')}${num('yield_strength','Yield strength',S)}${kmatNum('cc',f)}
    ${sel('deepest_constraint','Deepest point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${semi?sel('tip_constraint','Crack tips',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']]):''}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="cc-source">Input source / notes</label><input id="cc-source" data-cc="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="cc-run" class="button primary">Calculate</button><button type="button" id="cc-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="cc-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="cc-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="cc-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('circumferential',r)}${r?circResult(r)+limitsTable('cc-limits','cc',r.limits)+toolSaveBar('circumferential'):'<div class="empty-result">Enter the geometry and loading and calculate, or load a PTB-14 example.</div>'}</div></div></div>`;
}
function circResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={deepest:'Deepest point',tip_0:'Tip φ = 0',tip_pi:'Tip φ = π'};
  return `<div class="card-body"><p class="plain-note" id="cc-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · t/Ri = ${fx(r.t_over_ri,4)} · a/t = ${fx(r.a_over_t,4)}${r.a_over_c!=null?` · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}`:''}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>G0 / G1${r.shape==='360'?'':' / G5 / G6'}</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${fx(p.g.G0,5)} / ${fx(p.g.G1,5)}${r.shape==='360'?'':` / ${fx(p.g.G5,5)} / ${fx(p.g.G6,4)}`}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>`;
}
function bindCirc(){
  const f=circForm();
  document.querySelectorAll('[data-cc]').forEach(el=>el.oninput=()=>{const k=el.dataset.cc;f[k]=toolValue(el,f);staleTool('circResult');});
  document.querySelectorAll('[data-cc-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.ccCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('circResult');});
  document.querySelectorAll('[data-cc-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.ccSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,Fc=v=>v==null?v:toSI?v*4.4482216152605:v/4.4482216152605,Mc=v=>v==null?v:toSI?v*112.98482902:v/112.98482902,Kc=v=>v==null?v:toSI?v*0.006894757293168361*0.0254**0.5:v/(0.006894757293168361*0.0254**0.5);
      for(const k2 of ['inside_radius','thickness','depth','half_length'])f[k2]=Lc(f[k2]);for(const k2 of ['pressure','crack_face_pressure','yield_strength'])f[k2]=Sc(f[k2]);f.stress=f.stress.map(Sc);f.residual=f.residual.map(Sc);
      f.axial_force=Fc(f.axial_force);for(const k2 of ['moment','moment_x','moment_y'])f[k2]=Mc(f[k2]);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.circResult=null;render();});
  if($('#cc-polynomial_includes_axial'))$('#cc-polynomial_includes_axial').onchange=e=>{f.polynomial_includes_axial=e.target.checked;staleTool('circResult');};
  document.querySelectorAll('[data-cc-example]').forEach(b=>b.onclick=()=>{state.circForm=JSON.parse(JSON.stringify(CIRC_EXAMPLES[b.dataset.ccExample]));state.circResult=null;render();status('PTB-14 Example '+b.dataset.ccExample+' loaded');});
  $('#cc-from-assessment').onclick=()=>{state.circForm=null;state.circResult=null;render();};
  $('#cc-run').onclick=()=>perform(async()=>{
    const semi=f.shape==='semi_elliptical',poly=f.loading==='polynomial';
    const body={unit_system:f.unit_system,shape:f.shape,surface:f.surface,loading:f.loading,inside_radius:f.inside_radius,thickness:f.thickness,depth:f.depth,half_length:semi?f.half_length:null,
      pressure:f.pressure||0,axial_force:poly?0:(f.axial_force||0),moment:(!semi&&!poly)?(f.moment||0):0,moment_x:(semi&&poly)?(f.moment_x||0):0,moment_y:(semi&&poly)?(f.moment_y||0):0,
      stress:poly?f.stress:null,crack_face_pressure:(poly&&f.surface==='inside')?(f.crack_face_pressure||0):0,polynomial_includes_axial:f.polynomial_includes_axial,
      residual_profile:f.residual.some(v=>v)?f.residual:null,yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.circResult=await api('/api/circumferential-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
function lcForm(){
  const i=state.inputs;
  if(!state.lcForm)state.lcForm={unit_system:i.unit_system,surface:'inside',loading:'pressure',inside_radius:i.inside_radius,thickness:i.thickness,depth:i.depth,half_length:i.half_length,
    pressure:i.pressure,stress:[...(i.primary_stress||[0,0,0,0,0])],crack_face_pressure:i.pressure,ms_method:'net_section',c_factor:0.85,residual:[i.residual_stress||0,0,0,0,0],
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.lcForm;
}
function lcView(){
  const f=lcForm(),r=state.lcResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi';
  const num=(k,label,unit)=>`<div><label for="lc-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="lc-${k}" data-lc="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="lc-${k}">${esc(label)}</label><select id="lc-${k}" data-lc-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(S)}), x/t from the cracked surface</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="lc-${key}-${i}">σ${i}</label><input id="lc-${key}-${i}" data-lc-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  const poly=f.loading==='polynomial',solution=poly?'KCSCLE2 / RCSCLE2':'KCSCLE1 / RCSCLE1';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Longitudinal surface crack · ${solution}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="lc-basis"><p class="method-line">A longitudinal semi-elliptical surface crack in a cylinder on the inside or outside surface, driven by pressure (Eqs. 9B.187/9B.188) or by the hoop stress polynomial (Eq. 9B.193). Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>9B.5.10–9B.5.12 (Figure 9B.15; Tables 9B.12 inside and 9B.13 outside · PDF 550–551, 599–632) with G2–G4 from the 9B.14.3 weight-function relations and Q by Eqs. 9B.15/9B.16; the 9B.5.10.2(e) long-crack blend with Table 9B.10 below a/c = 0.03125. Reference stress 9C.5.10–9C.5.12 (Eq. 9C.85 with Pm, Pb per 9C.5.1.2(b) or Eqs. 9C.4/9C.5 and Ms per 9C.2.3.3 · PDF 790); for 1 ≤ t/Ri ≤ 3 under pressure the 9C.14 heavy-wall σref = F_ref·p with Table 9C.2 (inside and outside columns · PDF 799–800, 806–810). The main assessment keeps its inside-surface Eq. 9B.187 route; this tool covers both surfaces, a/c to 2.0 and the long-crack blend (EDR-C118–C120). Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('surface','Crack surface',[['inside','Inside surface · Table 9B.12'],['outside','Outside surface · Table 9B.13']])}
    ${sel('loading','Primary loading',[['pressure','Internal pressure · KCSCLE1 (Eq. 9B.187 inside, 9B.188 outside)'],['polynomial','Hoop stress polynomial · KCSCLE2 (Eq. 9B.193)']])}
    ${num('inside_radius','Inside radius, Ri',L)}${num('thickness','Thickness, t',L)}${num('depth','Crack depth, a',L)}${num('half_length','Half crack length, c',L)}${poly?'':num('pressure','Internal pressure, p',S)}
    ${poly?coeffs('stress','Hoop stress σ0–σ4')+(f.surface==='inside'?num('crack_face_pressure','Crack-face pressure, pc',S):''):''}
    ${sel('ms_method','Surface correction Ms (9C.2.3.3)',[['net_section','Net section · Eq. 9C.18 with Mt(λa) (recommended, 9C.23)'],['local','Local · Eq. 9C.17 with Mt(λ)']])}${f.ms_method==='local'?num('c_factor','Eq. 9C.17 area factor C (1.0 rectangular, 0.67 parabolic, 0.85 fit)',''):''}
    ${coeffs('residual','Residual stress σ0–σ4 (optional)')}${num('yield_strength','Yield strength',S)}${kmatNum('lc',f)}
    ${sel('deepest_constraint','Deepest point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${sel('tip_constraint','Surface point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="lc-source">Input source / notes</label><input id="lc-source" data-lc="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="lc-run" class="button primary">Calculate</button><button type="button" id="lc-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="lc-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="lc-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="lc-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('longitudinal',r)}${r?lcResult(r)+limitsTable('lc-limits','lc',r.limits)+toolSaveBar('longitudinal'):'<div class="empty-result">Enter the geometry and loading and calculate.</div>'}</div></div></div>`;
}
function lcResult(r){
  const fx=(v,d=4)=>exact(v,d),ref=r.reference_stress;
  const names={deepest:'Deepest point (φ = π/2)',surface:'Surface point (φ = 0)'};
  return `<div class="card-body"><p class="plain-note" id="lc-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · ${esc(r.surface)} surface · t/Ri = ${fx(r.t_over_ri,4)} · a/t = ${fx(r.a_over_t,4)} · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>G0 / G1 / G2 / G3 / G4</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${['G0','G1','G2','G3','G4'].map(k=>fx(p.g[k],5)).join(' / ')}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>`;
}
function bindLc(){
  const f=lcForm();
  document.querySelectorAll('[data-lc]').forEach(el=>el.oninput=()=>{const k=el.dataset.lc;f[k]=toolValue(el,f);staleTool('lcResult');});
  document.querySelectorAll('[data-lc-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.lcCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('lcResult');});
  document.querySelectorAll('[data-lc-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.lcSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,Kc=v=>v==null?v:toSI?v*0.006894757293168361*0.0254**0.5:v/(0.006894757293168361*0.0254**0.5);
      for(const k2 of ['inside_radius','thickness','depth','half_length'])f[k2]=Lc(f[k2]);for(const k2 of ['pressure','crack_face_pressure','yield_strength'])f[k2]=Sc(f[k2]);f.stress=f.stress.map(Sc);f.residual=f.residual.map(Sc);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.lcResult=null;render();});
  $('#lc-from-assessment').onclick=()=>{state.lcForm=null;state.lcResult=null;render();};
  $('#lc-run').onclick=()=>perform(async()=>{
    const poly=f.loading==='polynomial';
    const body={unit_system:f.unit_system,surface:f.surface,loading:f.loading,inside_radius:f.inside_radius,thickness:f.thickness,depth:f.depth,half_length:f.half_length,
      pressure:poly?0:(f.pressure||0),stress:poly?f.stress:null,crack_face_pressure:(poly&&f.surface==='inside')?(f.crack_face_pressure||0):0,ms_method:f.ms_method,c_factor:f.c_factor??0.85,
      residual_profile:f.residual.some(v=>v)?f.residual:null,yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.lcResult=await api('/api/longitudinal-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
function chForm(){
  const i=state.inputs;
  if(!state.chForm)state.chForm={unit_system:i.unit_system,use_transition:true,points:blankTool()?'':'-40, 5\n-20, 8\n0, 14\n20, 26\n40, 40\n60, 50\n80, 56\n100, 58',target_cv:blankTool()?null:15,epsilon_cvn:0.05,
    use_exemption:true,curve:'A',specified_yield:i.yield_strength,steel_type:'carbon',sulfur:'low',charpy_energy:null,
    use_subsize_plate:false,cv_ss:null,tt_ss:null,t_ss:null,use_subsize_pipeline:false,specimen_size:'1/2',p_t_ss:0.197,p_t_std:0.394,t_nwt:null,p_temperature:null,p_cv_ss:null,p_cv_us_ss:null,p_sa_ss:null,p_tc_ss:null,
    use_parameters:false,j:null,ctod:null,m_ctod:1.5,p_yield:i.yield_strength,p_tensile:null,modulus:i.unit_system==='SI'?200000:29000000,poisson:0.3,
    use_viii:false,v_curve:'A',v_yield:i.yield_strength,v_temperature:i.temperature,use_min3:false,min3_values:'',min3_kind:'K',include_jr_table:false,source:''};
  return state.chForm;
}
function chPoints(text){return String(text||'').split(/\n+/).map(l=>l.trim()).filter(Boolean).map(l=>l.split(/[,\s;]+/).map(Number));}
function chView(){
  const f=chForm(),r=state.chResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',E=si?'J':'ft·lb',T=si?'°C':'°F',J=si?'kJ/m²':'in·lb/in²';
  const num=(k,label,unit)=>`<div><label for="ch-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="ch-${k}" data-ch="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="ch-${k}">${esc(label)}</label><select id="ch-${k}" data-ch-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const chk=(k,label)=>`<div class="wide"><label><input type="checkbox" id="ch-${k}" data-ch-check="${k}" ${f[k]?'checked':''}> ${esc(label)}</label></div>`;
  const curves=[['A','Exemption curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']];
  const trans=f.use_transition?`<div class="wide"><label for="ch-points">CVN points "T, C_V" per line (${esc(T)}, ${esc(E)}; at least four)</label><textarea id="ch-points" data-ch="points" rows="5">${esc(f.points||'')}</textarea></div>${num('target_cv','Energy whose temperature is wanted (Eqs. 9F.19–9F.21; blank = none)',E)}${num('epsilon_cvn','ε_CVN for the shelf values (Eqs. 9F.20/9F.21)','')}`:'';
  const exem=f.use_exemption?`${sel('curve','ASME exemption curve',curves)}${num('specified_yield','Specified minimum yield, σys',S)}${sel('steel_type','Steel family',[['carbon','Carbon (20 J / 15 ft·lb)'],['low_alloy','Low alloy (27 J / 20 ft·lb)']])}${sel('sulfur','Sulfur class for the printed shelves (9F.64–9F.67)',[['low','Low sulfur (≤ 0.01 %)'],['high','High sulfur (> 0.01 %)']])}${num('charpy_energy','C_V for T_ref (blank = the 9F.2.4.3 default)',E)}`:'';
  const plate=f.use_subsize_plate?`${num('cv_ss','Sub-size energy, C_V-ss',E)}${num('tt_ss','Sub-size transition temperature, TT_ss',T)}${num('t_ss','Sub-size thickness, t_ss',L)}`:'';
  const pipe=f.use_subsize_pipeline?`${sel('specimen_size','Specimen size (STEP 1)',[['1/4','1/4'],['1/3','1/3'],['1/2','1/2'],['2/3','2/3'],['full','Full']])}${num('p_t_ss','t_ss (in)','in')}${num('p_t_std','t_std (in)','in')}${num('t_nwt','Nominal wall thickness, t_NWT (in)','in')}${num('p_temperature','Temperature, T (°F)','°F')}${num('p_cv_ss','C_V-ss (ft·lb)','ft·lb')}${num('p_cv_us_ss','C_V-US-ss (ft·lb)','ft·lb')}${num('p_sa_ss','SA_ss (fraction 0–1)','')}${num('p_tc_ss','T_c-ss (°F)','°F')}`:'';
  const pars=f.use_parameters?`${num('j','J_crit',J)}${num('ctod','CTOD, δ_crit',L)}${num('m_ctod','m_CTOD (Eq. 9F.37)','')}${num('p_yield','Yield strength at temperature, σysT',S)}${num('p_tensile','Tensile strength at temperature, σutsT',S)}${num('modulus','Elastic modulus, E',S)}${num('poisson','Poisson ratio, ν','')}`:'';
  const viii=f.use_viii?`${sel('v_curve','ASME exemption curve',curves)}${num('v_yield','Specified minimum yield, σys',S)}${num('v_temperature','Temperature',T)}`:'';
  const min3=f.use_min3?`<div class="wide"><label for="ch-min3_values">Fracture toughness results (3 to 30, comma separated)</label><input id="ch-min3_values" data-ch="min3_values" value="${esc(f.min3_values||'')}"></div>${sel('min3_kind','Parameter',[['K','K values'],['J','J values']])}`:'';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Charpy &amp; toughness · Annex 9F.2 / 9F.3</h2><span class="chip amber">HELPERS · NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="ch-basis"><p class="method-line">Charpy V-notch data (sub-size corrections, the tanh transition curve, the ASME exemption-curve reference temperatures) and the fracture toughness relationships of 9F.3. Nothing here sets the assessment toughness.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>9F.2.2(b) plate sub-size corrections (Eqs. 9F.1–9F.4; the 9F.3/9F.4 sign as corrected by errata 23-879 item 16, the full-size transition at a higher temperature; the 9F.1 energy ratio question stays open, EDR-D14) and the 9F.2.2(c) pipeline procedure (Eqs. 9F.5–9F.13, ft·lb, in, °F); 9F.2.3 hyperbolic-tangent transition curve fitted by least squares (Eqs. 9F.14–9F.21, EDR-C126); 9F.2.4 exemption-curve transition (Eqs. 9F.22–9F.28), T_ref (9F.29) and the Level 1 and Part 12 reference temperatures (9F.30–9F.35) with the Part 9 Table 9.2 comparison; 9F.3.2 K from J and CTOD (9F.36–9F.39); 9F.3.5 ASME VIII K_Id/K_IC (9F.40–9F.43); Table 9F.1 equivalent to the minimum of three tests; Table 9F.3 J-R data. The 9F.1, 9F.2.1, 9F.2.4.1, 9F.3.1, 9F.3.3 and 9F.3.4 statements are recorded with every result.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${chk('use_transition','Transition curve fit (9F.2.3)')}${trans}${chk('use_exemption','Exemption-curve reference temperatures (9F.2.4)')}${exem}
    ${chk('use_subsize_plate','Sub-size Charpy, plates (9F.2.2(b))')}${plate}${chk('use_subsize_pipeline','Sub-size Charpy, pipeline procedure (9F.2.2(c), US units)')}${pipe}
    ${chk('use_parameters','Toughness parameters J / CTOD / K (9F.3.2)')}${pars}${chk('use_viii','ASME VIII toughness (9F.3.5)')}${viii}${chk('use_min3','Equivalent to the minimum of three tests (Table 9F.1)')}${min3}${chk('include_jr_table','List the Table 9F.3 J-R curve data (9F.3.3.3)')}
    <div class="wide"><label for="ch-source">Input source / notes</label><input id="ch-source" data-ch="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="ch-run" class="button primary">Calculate</button><button type="button" id="ch-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="ch-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?'CALCULATED':'NOT CALCULATED'}</span></div>${r?chResult(r,f)+toolSaveBar('charpy'):'<div class="empty-result">Tick the blocks you need, enter their inputs, then calculate.</div>'}</div></div></div>`;
}
function chCurveSvg(fit,points){
  const W=430,H=230,Lm=46,R=14,Tm=12,B=34,ts=points.map(p=>p[0]),cs=points.map(p=>p[1]);
  const tmin=Math.min(...ts),tmax=Math.max(...ts),cmax=Math.max(fit.cv_upper_shelf,...cs)*1.1,cmin=Math.min(0,fit.cv_lower_shelf,...cs);
  const x=v=>Lm+(W-Lm-R)*(v-tmin)/((tmax-tmin)||1),y=v=>H-B-(H-Tm-B)*(v-cmin)/((cmax-cmin)||1);
  const curve=[];for(let i=0;i<=80;i++){const t=tmin+(tmax-tmin)*i/80;curve.push(`${x(t).toFixed(1)},${y(fit.A+fit.B*Math.tanh((t-fit.D)/fit.C)).toFixed(1)}`);}
  return `<svg id="ch-fit-curve" viewBox="0 0 ${W} ${H}" role="img" aria-label="Charpy transition curve fit, Figure 9F.1 convention"><rect x="${Lm}" y="${Tm}" width="${W-Lm-R}" height="${H-Tm-B}" fill="none" stroke="#d2d2d7"/><polyline fill="none" stroke="#0a66ff" stroke-width="2" points="${curve.join(' ')}"/>${points.map(p=>`<circle cx="${x(p[0]).toFixed(1)}" cy="${y(p[1]).toFixed(1)}" r="3.5" fill="#c46a3a"/>`).join('')}<line x1="${x(fit.D).toFixed(1)}" y1="${Tm}" x2="${x(fit.D).toFixed(1)}" y2="${H-B}" stroke="#9bc23c" stroke-dasharray="4 3"/><g font-size="9" font-family="sans-serif" fill="#6e6e73"><text x="${W/2}" y="${H-4}" text-anchor="middle">Temperature (D = ${fit.D.toFixed(1)})</text><text x="${Lm-4}" y="${y(fit.cv_upper_shelf)+3}" text-anchor="end">${fit.cv_upper_shelf.toFixed(1)}</text><text x="${Lm-4}" y="${y(fit.cv_lower_shelf)+3}" text-anchor="end">${fit.cv_lower_shelf.toFixed(1)}</text></g></svg>`;
}
function chResult(r,f){
  const fx=(v,d=4)=>v==null?'—':exact(v,d);
  let html='<div class="card-body">';
  if(r.transition){const t=r.transition;html+=`<p class="plain-note" id="ch-transition"><b>Transition curve (Eq. 9F.14):</b> A = ${fx(t.A,5)}, B = ${fx(t.B,5)}, C = ${fx(t.C,5)}, D = ${fx(t.D,5)} · C<sub>V-US</sub> = ${fx(t.cv_upper_shelf,5)}, C<sub>V-LS</sub> = ${fx(t.cv_lower_shelf,5)} · rms error ${fx(t.rms_error,3)} (${t.points} points)${t.temperature_for_target!=null?`<br>T at C<sub>V</sub> = ${fx(t.target_cv,4)}: ${fx(t.temperature_for_target,4)} (Eq. ${esc(t.temperature_equation)})`:''}</p><div class="chart-wrap">${chCurveSvg(t,chPoints(f.points))}</div>`;}
  if(r.exemption){const e=r.exemption,t92=e.table_9_2||{};html+=`<p class="plain-note" id="ch-exemption"><b>Exemption-curve transition (curve ${esc(e.tref_detail.exemption_curve)}):</b> C<sub>V-US</sub> = ${fx(e.tref_detail.cv_upper,4)}, C<sub>V-LS</sub> = ${fx(e.tref_detail.cv_lower,4)} ${esc(e.energy_unit)} (Eqs. 9F.22–9F.26) · D = ${fx(e.tref_detail.D,3)}, C = ${fx(e.tref_detail.C,3)} (9F.27/9F.28) · T<sub>ref</sub> = ${fx(e.tref,4)} ${esc(e.temperature_unit)} (9F.29, C<sub>V</sub> = ${fx(e.tref_detail.cv,3)})<br><b>Level 1 (Eq. ${esc(e.level1_equation)}, ${fx(e.level1_energy,2)} ${esc(e.energy_unit)}):</b> ${fx(e.level1_reference_temperature,4)} ${esc(e.temperature_unit)} as printed (shelves ${fx(e.shelves_as_printed.cv_lower,3)} / ${fx(e.shelves_as_printed.cv_upper,3)}, C = ${fx(e.shelves_as_printed.C,3)}, ${esc(e.shelves_as_printed.sulfur)} sulfur)${t92.value!=null?` · Table 9.2 prints ${fx(t92.value,3)} (difference ${fx(t92.difference_as_printed,3)}); reproduced as ${fx(t92.reproduction,3)} with ${esc(t92.reproduction_basis)} (EDR-C126)`:t92.unavailable?` · Table 9.2: ${esc(t92.unavailable)}`:''}<br><b>Part 12 (Eq. ${esc(e.part12_equation)}, ${fx(e.part12_energy,2)} ${esc(e.energy_unit)}):</b> ${fx(e.part12_reference_temperature,4)} ${esc(e.temperature_unit)}</p>`;}
  if(r.subsize_plate){const s=r.subsize_plate;html+=`<p class="plain-note" id="ch-plate"><b>Sub-size Charpy, plates:</b> C<sub>V-std</sub> = ${fx(s.cv_std,4)} (9F.1) · T<sub>shift</sub> = ${fx(s.t_shift,4)} → TT<sub>std</sub> = ${fx(s.tt_std,4)} (Eqs. ${esc(s.equations.join(', '))})<br>${esc(s.caution)}</p>`;}
  if(r.subsize_pipeline){const p=r.subsize_pipeline;html+=`<p class="plain-note" id="ch-pipeline"><b>Sub-size Charpy, pipeline procedure:</b> C<sub>A</sub> = ${p.c_a}, C<sub>B</sub> = ${p.c_b} · sub-size C<sub>V-ss</sub> ${fx(p.cv_ss,4)}, C<sub>V-US-ss</sub> ${fx(p.cv_us_ss,4)}, SA<sub>ss</sub> ${fx(p.sa_ss,4)}, T<sub>c-ss</sub> ${fx(p.tc_ss,4)}${p.derived.length?` (derived: ${p.derived.map(d=>esc(d[0]+' by '+d[1])).join(', ')})`:''}<br>Full size: T<sub>c</sub> = ${fx(p.tc_full,4)} °F (9F.9) · SA = ${fx(p.sa_full,4)} (9F.10) · C<sub>V-US</sub> = ${fx(p.cv_us_full,4)} ft·lb (9F.11) · C<sub>V</sub> = ${fx(p.cv_full,4)} ft·lb (Eq. ${esc(p.cv_equation)})<br>${p.notes.map(esc).join('<br>')}</p>`;}
  if(r.parameters){const p=r.parameters;html+=`<p class="plain-note" id="ch-parameters"><b>Toughness parameters:</b> ${p.k_jc!=null?`K<sub>JC</sub> = ${fx(p.k_jc,5)} ${esc(p.k_unit)} (9F.36)`:''}${p.k_dc!=null?` · σ<sub>fT</sub> = ${fx(p.flow_stress,5)} (9F.39) · J from CTOD = ${fx(p.j_from_ctod,5)} (9F.37) · K<sub>δC</sub> = ${fx(p.k_dc,5)} ${esc(p.k_unit)} (9F.38)`:''}</p>`;}
  if(r.viii){const v=r.viii;html+=`<p class="plain-note" id="ch-viii"><b>ASME VIII toughness:</b> K<sub>Id</sub> = ${fx(v.dynamic.k,5)} (Eq. ${esc(v.dynamic.equation)}), K<sub>IC</sub> = ${fx(v.static.k,5)} ${esc(v.k_unit)} (Eq. ${esc(v.static.equation)})</p>`;}
  if(r.minimum_of_three){const m=r.minimum_of_three;html+=`<p class="plain-note" id="ch-min3"><b>Table 9F.1:</b> ${m.count} tests → the ${m.rank}${m.rank===1?'st':m.rank===2?'nd':m.rank===3?'rd':'th'} lowest value ${fx(m.equivalent_minimum,5)} is the equivalent to the minimum of three${m.scatter_note?`<br>${esc(m.scatter_note)}`:''}<br>${esc(m.note)}</p>`;}
  if(r.jr_table){const j=r.jr_table;html+=`<div class="scroll-table"><table class="trace-table" id="ch-jr"><thead><tr><th>Table ${esc(j.table)} material</th><th>T (${esc(j.units.temperature)})</th><th>t (${esc(j.units.thickness)})</th><th>J<sub>i</sub> (${esc(j.units.j)})</th><th>C<sub>R</sub></th><th>n<sub>R</sub></th></tr></thead><tbody>${j.rows.map(x=>`<tr><td>${esc(x.material)}</td><td class="mono">${x.temperature}</td><td class="mono">${x.thickness}</td><td class="mono">${x.j_initiation}</td><td class="mono">${x.c_r}</td><td class="mono">${x.n_r}</td></tr>`).join('')}</tbody></table></div><p class="plain-note">${esc(j.form)} · ${esc(j.note)}</p>`;}
  html+=`<div class="source-note">Eqs. ${esc(r.equations.join(', '))}<br>${r.notes.map(esc).join('<br>')}</div><details class="method-notes" id="ch-guidance"><summary>Annex 9F.1–9F.3 statements recorded with this result</summary><p>${r.guidance.map(g=>`<b>${esc(g.clause)}</b> ${esc(g.statement)}`).join('<br>')}</p></details></div>`;
  return html;
}
function bindCh(){
  const f=chForm();
  document.querySelectorAll('[data-ch]').forEach(el=>el.oninput=()=>{const k=el.dataset.ch;f[k]=(el.tagName==='TEXTAREA'||k==='min3_values'||k==='source')?el.value:toolValue(el,f);staleTool('chResult');});
  document.querySelectorAll('[data-ch-select]').forEach(el=>el.onchange=()=>{f[el.dataset.chSelect]=el.value;state.chResult=null;render();});
  document.querySelectorAll('[data-ch-check]').forEach(el=>el.onchange=()=>{f[el.dataset.chCheck]=el.checked;state.chResult=null;render();});
  $('#ch-from-assessment').onclick=()=>{state.chForm=null;state.chResult=null;render();};
  $('#ch-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,source:f.source||'',include_jr_table:!!f.include_jr_table};
    if(f.use_transition){body.transition={points:chPoints(f.points),epsilon_cvn:f.epsilon_cvn??0.05,...(f.target_cv!=null?{target_cv:f.target_cv}:{})};}
    if(f.use_exemption){body.exemption={curve:f.curve,specified_yield:f.specified_yield,steel_type:f.steel_type,sulfur:f.sulfur,...(f.charpy_energy!=null?{charpy_energy:f.charpy_energy}:{})};}
    if(f.use_subsize_plate){body.subsize_plate={cv_ss:f.cv_ss,tt_ss:f.tt_ss,t_ss:f.t_ss};}
    if(f.use_subsize_pipeline){body.subsize_pipeline={specimen_size:f.specimen_size,t_ss:f.p_t_ss,t_std:f.p_t_std,t_nwt:f.t_nwt,temperature:f.p_temperature,...(f.p_cv_ss!=null?{cv_ss:f.p_cv_ss}:{}),...(f.p_cv_us_ss!=null?{cv_us_ss:f.p_cv_us_ss}:{}),...(f.p_sa_ss!=null?{sa_ss:f.p_sa_ss}:{}),...(f.p_tc_ss!=null?{tc_ss:f.p_tc_ss}:{})};}
    if(f.use_parameters){body.parameters={modulus:f.modulus,poisson:f.poisson??0.3,m_ctod:f.m_ctod??1.5,...(f.j!=null?{j:f.j}:{}),...(f.ctod!=null?{ctod:f.ctod}:{}),...(f.p_yield!=null?{yield_strength:f.p_yield}:{}),...(f.p_tensile!=null?{tensile_strength:f.p_tensile}:{})};}
    if(f.use_viii){body.viii={curve:f.v_curve,specified_yield:f.v_yield,temperature:f.v_temperature};}
    if(f.use_min3){body.minimum_of_three={values:String(f.min3_values||'').split(/[,\s;]+/).filter(Boolean).map(Number),kind:f.min3_kind};}
    state.chResult=await api('/api/charpy-toughness',{method:'POST',body:JSON.stringify(body)});render();status('Charpy and toughness helpers calculated · nothing evaluated');
  });
}
function teForm(){
  const i=state.inputs;
  if(!state.teForm)state.teForm={unit_system:i.unit_system,temperature:i.temperature,crack_length:per(i.half_length,c=>2*c),yield_strength:i.yield_strength,
    use_xi:true,xi_mode:'curve',rt_ndt:null,xi_curve:'A',xi_yield:i.yield_strength,xi_steel:'carbon',xi_cv:null,xi_chem:'unknown',
    use_mc:true,t0_method:'exemption_curve',t0:null,mc_curve:'A',mc_sulfur:'low',mc_yield:i.yield_strength,cv:null,cv_temperature:null,cv_upper_shelf:null,shear_area:null,t_reference:null,
    test_temperature:null,test_toughness:null,test_thickness:blankTool()?null:1.0,probability:0.05,loading_rate:'static',k_rate_dynamic:null,nickel_percent:null,temper_grade:'',hydrogen_material:'',hydrogen_ppm:null,adj_basis:'',modern_cr_mo:false,
    use_us:true,us_option:'A',us_cv:null,us_corr:'lower_bound',us_modulus:i.unit_system==='SI'?200000:29000000,us_chem:'unknown',
    use_es:false,es_fatt:null,es_yield:i.yield_strength,es_cv:null,use_wps:false,k1_wps:null,k2:null,wps_kmat:null,
    use_jr:false,jr_cv:null,jr_yield:i.yield_strength,jr_corr:'lower_bound',jr_delta_a:'0.1, 0.2, 0.5, 1, 2, 3',use_aus:false,aus_temperature:i.temperature,aus_condition:'wrought',aus_bound:'lower_bound',aus_modulus:null,source:''};
  return state.teForm;
}
function teView(){
  const f=teForm(),r=state.teResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',E=si?'J':'ft·lb',T=si?'°C':'°F',K=si?'MPa√m':'ksi√in';
  const num=(k,label,unit)=>`<div><label for="te-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="te-${k}" data-te="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const txt=(k,label)=>`<div class="wide"><label for="te-${k}">${esc(label)}</label><input id="te-${k}" data-te="${k}" maxlength="2000" value="${esc(f[k]||'')}"></div>`;
  const sel=(k,label,options)=>`<div><label for="te-${k}">${esc(label)}</label><select id="te-${k}" data-te-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const chk=(k,label)=>`<div class="wide"><label class="inline-check" for="te-${k}"><input type="checkbox" id="te-${k}" data-te-check="${k}" ${f[k]?'checked':''}> ${esc(label)}</label></div>`;
  const curves=[['A','Exemption curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']],chem=[['unknown','Unknown chemistry'],['qualified','Low-S carbon steel / X̄- or J-controlled Cr-Mo']];
  const xi=f.use_xi?`${sel('xi_mode','Reference temperature',[['curve','T_ref from the exemption curve (9F.2.4.3)'],['rt_ndt','RT_NDT supplied']])}${f.xi_mode==='rt_ndt'?num('rt_ndt','RT_NDT',T):`${sel('xi_curve','ASME exemption curve',curves)}${num('xi_yield','Specified minimum yield',S)}${sel('xi_steel','Steel family',[['carbon','Carbon'],['low_alloy','Low alloy']])}${num('xi_cv','C_V for T_ref (blank = default)',E)}`}${sel('xi_chem','Truncation chemistry (9F.4.2.1(e))',chem)}`:'';
  const t0=f.t0_method==='supplied'?num('t0','T0',T):f.t0_method==='exemption_curve'?`${sel('mc_curve','ASME exemption curve',curves)}${sel('mc_sulfur','Sulfur',[['low','Low (≤ 0.01 %)'],['high','High (> 0.01 %)']])}${num('mc_yield','Specified minimum yield',S)}`
    :f.t0_method==='cvn_single'?`${num('cv','Average full-size C_V',E)}${num('cv_temperature','C_V test temperature',T)}${num('mc_yield','Specified minimum yield',S)}${num('cv_upper_shelf','C_V-US (blank = shear area or sulfur)',E)}${num('shear_area','Percent shear area (blank = sulfur)','%')}${sel('mc_sulfur','Sulfur',[['low','Low (≤ 0.01 %)'],['high','High (> 0.01 %)']])}`
    :f.t0_method==='cvn_t28'?`${num('t_reference',si?'T_28J':'T_20ft·lb',T)}${num('cv_upper_shelf','C_V-US',E)}${num('mc_yield','Specified minimum yield',S)}`
    :`${num('test_temperature','Test temperature',T)}${num('test_toughness','Lowest K_Jc of three',K)}${num('test_thickness','Specimen thickness B',L)}`;
  const adj=f.loading_rate==='dynamic'?num('k_rate_dynamic','K̇ of the event',K+'/s'):f.loading_rate==='arrest'?num('nickel_percent','Nickel (blank = Ni ≤ 1 %)','%'):'';
  const mc=f.use_mc?`${sel('t0_method','T0 by (9F.4.3.2)',[['supplied','Supplied (ASTM E1921 or other)'],['exemption_curve','Option A · exemption curve'],['cvn_single','Option B · one Charpy result'],['cvn_t28','Option C · T28J known'],['toughness_tests','Option D · three toughness tests']])}${t0}${num('probability','Cumulative probability P_f','')}
    ${sel('loading_rate','Loading rate (9F.4.5)',[['static','Quasi-static'],['dynamic','Dynamic (T0 shift 9F.93–9F.97)'],['arrest','Crack arrest (9F.98–9F.102)']])}${adj}${sel('temper_grade','Temper embrittlement (9F.4.7)',[['','None'],['1.25cr_0.5mo','1.25Cr-0.5Mo (X̄ = 35 default)'],['2.25cr_1mo_base','2.25Cr-1Mo base (J by vintage, pre-1975 default)'],['2.25cr_1mo_weld','2.25Cr-1Mo weld (no worse than base)']])}
    ${sel('hydrogen_material','Hydrogen (9F.4.6.2)',[['','None'],['2.25cr_1mo','2.25Cr-1Mo'],['2.25cr_1mo_v','2.25Cr-1Mo-V'],['carbon_or_low_chrome','Carbon or low-chrome steel']])}${f.hydrogen_material?num('hydrogen_ppm','Hydrogen concentration','ppm'):''}${(f.loading_rate!=='static'||f.temper_grade||f.hydrogen_material)?txt('adj_basis','Basis of the adjustments (required)'):''}${chk('modern_cr_mo','API 934 Cr-Mo steel (9F.4.3.4 statement)')}`:'';
  const us=f.use_us?`${sel('us_option','Option (9F.4.4.2)',[['A','A · Wallin J_1mm correlation'],['B','B · 9F.4.2.1(e) bound']])}${f.us_option==='A'?`${num('us_cv','Upper-shelf C_V (full size)',E)}${sel('us_corr','Correlation',[['lower_bound','5 % lower bound (9F.88/9F.89)'],['median','Median (9F.86/9F.87)']])}${num('us_modulus','Elastic modulus E',S)}`:sel('us_chem','Chemistry',chem)}`:'';
  const es=f.use_es?`${num('es_fatt','FATT',T)}${num('es_yield','Specified minimum yield, σ_msys',S)}${num('es_cv','C_V-US for Eq. 9F.74/9F.75',E)}`:'';
  const wps=f.use_wps?`${num('k1_wps','K_1-WPS',K)}${num('k2','K_2 (unloaded)',K)}${num('wps_kmat','K_mat without WPS',K)}`:'';
  const jr=f.use_jr?`${num('jr_cv','Upper-shelf C_V',E)}${num('jr_yield','Yield strength σ_ys',S)}${sel('jr_corr','J_1mm correlation',[['lower_bound','5 % lower bound'],['median','Median']])}<div class="wide"><label for="te-jr_delta_a">Δa values (${esc(L)}, comma separated)</label><input id="te-jr_delta_a" data-te="jr_delta_a" value="${esc(f.jr_delta_a||'')}"></div>`:'';
  const aus=f.use_aus?`${num('aus_temperature','Temperature (blank = list only)',T)}${sel('aus_condition','Condition',[['wrought','Wrought'],['gta_weld','GTA weld'],['sa_weld','SA weld']])}${sel('aus_bound','Bound',[['lower_bound','Lower bound (note 4)'],['mean','Mean']])}${num('aus_modulus','E for K_JC by 9F.36 (blank = J only)',S)}`:'';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Toughness estimation · Annex 9F.4</h2><span class="chip amber">HELPERS · NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note"><p class="method-line">ASME XI lower-bound curves, the Master Curve with its T0 options and index-temperature adjustments, the upper-shelf cap, electroslag welds, warm pre-stress, the Charpy-based J-R curve and the austenitic Table 9F.2 values. Nothing here sets the assessment toughness.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>9F.4.2 K_IC/K_IR (Eqs. 9F.44–9F.47) with the 9F.4.2.1(e) truncation, drawn as Figure 9F.3; 9F.4.3 Master Curve: T0 by Options A–D (9F.54–9F.82), the Weibull forms (9F.48–9F.53) as a consistency check, K_Jc at P_f with L (9F.83–9F.85) drawn as Figure 9F.4, and the 9F.4.5/9F.4.6/9F.4.7 shifts (9F.93–9F.121, Figure 9F.5 for dynamic and arrest); 9F.4.4 upper shelf (9F.86–9F.92) and the 9F.126 cap; 9F.4.8 electroslag (9F.122–9F.125); 9F.4.10 WPS (9F.127–9F.129) with the 9F.4.10.4 conditions; 9F.4.13 J-R (9F.130–9F.133); 9F.4.12 Table 9F.2. The overview, degradation and brittle-fracture statements are recorded with every result (EDR-C127).</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${num('temperature','Assessment temperature',T)}${num('crack_length','Crack length 2c for L (9F.83)',L)}${num('yield_strength','σ_ysA at temperature (9F.4.5 shifts)',S)}
    ${chk('use_xi','ASME Section XI lower bound (9F.4.2)')}${xi}${chk('use_mc','Master Curve (9F.4.3, 9F.4.5–9F.4.7)')}${mc}${chk('use_us','Upper shelf (9F.4.4) and the 9F.126 cap')}${us}
    ${chk('use_es','Electroslag welds in 2.25Cr-1Mo (9F.4.8)')}${es}${chk('use_wps','Warm pre-stress (9F.4.10)')}${wps}${chk('use_jr','J-R curve from Charpy (9F.4.13)')}${jr}${chk('use_aus','Austenitic stainless steel, Table 9F.2 (9F.4.12)')}${aus}
    ${txt('source','Input source / notes')}</div>
    <div class="method-actions"><button type="button" id="te-run" class="button primary">Calculate</button><button type="button" id="te-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="te-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?'CALCULATED':'NOT CALCULATED'}</span></div>${r?teResult(r,f)+toolSaveBar('estimation'):'<div class="empty-result">Tick the blocks you need, enter their inputs, then calculate.</div>'}</div></div></div>`;
}
function teChart(id,label,series,xlabel){
  const W=430,H=230,Lm=46,R=14,Tm=12,B=34;const xs=series.flatMap(s=>s.points.map(p=>p[0])),ys=series.flatMap(s=>s.points.map(p=>p[1]));
  const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=0,ymax=Math.max(...ys)*1.05||1;
  const x=v=>Lm+(W-Lm-R)*(v-xmin)/((xmax-xmin)||1),y=v=>H-B-(H-Tm-B)*(v-ymin)/((ymax-ymin)||1);
  return `<svg id="${id}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(label)}"><rect x="${Lm}" y="${Tm}" width="${W-Lm-R}" height="${H-Tm-B}" fill="none" stroke="#d2d2d7"/>${series.map(s=>`<polyline fill="none" stroke="${s.color}" stroke-width="${s.width||1.5}" ${s.dash?`stroke-dasharray="${s.dash}"`:''} points="${s.points.map(p=>`${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(' ')}"/>`).join('')}${series.map((s,i)=>`<text x="${Lm+6}" y="${Tm+12+11*i}" font-size="9" font-family="sans-serif" fill="${s.color}">${esc(s.name)}</text>`).join('')}<g font-size="9" font-family="sans-serif" fill="#6e6e73"><text x="${W/2}" y="${H-4}" text-anchor="middle">${esc(xlabel)}</text><text x="${Lm-4}" y="${Tm+4}" text-anchor="end">${ymax.toFixed(0)}</text><text x="${Lm-4}" y="${H-B}" text-anchor="end">0</text></g></svg>`;
}
function teResult(r,f){
  const fx=(v,d=4)=>v==null?'—':exact(v,d);let html='<div class="card-body">';
  if(r.asme_xi){const x=r.asme_xi;html+=`<p class="plain-note" id="te-xi"><b>ASME XI lower bound:</b> T<sub>ref</sub> = ${fx(x.t_ref,4)} ${esc(r.temperature_unit)} (${esc(x.t_ref_basis)}) · T − T<sub>ref</sub> = ${fx(x.delta,4)} · K<sub>IC</sub> = ${fx(x.kic,4)}${x.truncated.kic?' (truncated)':''}, K<sub>IR</sub> = ${fx(x.kir,4)}${x.truncated.kir?' (truncated)':''} ${esc(x.k_unit)} · truncation ${fx(x.truncation,3)} (${esc(x.chemistry)} chemistry) · Eqs. ${esc(x.equations.join(', '))}</p><div class="chart-wrap">${teChart('te-fig-9f3','Figure 9F.3 convention: K_IC and K_IR against T − T_ref',[{name:'K_IC',color:'#0a66ff',points:x.sweep.map(p=>[p.delta,p.kic])},{name:'K_IR',color:'#c46a3a',points:x.sweep.map(p=>[p.delta,p.kir])}],'T − T_ref')}</div>`;}
  if(r.master_curve){const m=r.master_curve,t=m.t0_record;html+=`<p class="plain-note" id="te-mc"><b>Master Curve:</b> T<sub>0</sub> = ${fx(m.t0,4)} ${esc(r.temperature_unit)} (${esc(t.method)}${t.equations.length?`; Eqs. ${esc(t.equations.join(', '))}`:''})${t.adjustment?`<br>Adjustments: ${t.adjustment.steps.map(s=>esc(s.step)+(s.shift!=null?` shift ${sig(s.shift,4)}`:'')+` → T<sub>0</sub> ${sig(s.t0,5)}`).join(' · ')}`:''}<br>K<sub>Jc</sub>(P<sub>f</sub> = ${m.probability}, L = ${fx(m.crack_front_length,4)} ${esc(m.length_unit)}) = ${fx(m.kjc,5)} ${esc(m.k_unit)} · median ${fx(m.median_kjc,5)} (9F.52/9F.53) · K<sub>0</sub> ${fx(m.k0_from_median,5)} from the median, ${fx(m.k0_from_9f_84_85,5)} from 9F.84/9F.85 · P<sub>f</sub> check (9F.50/9F.51) ${fx(m.probability_check_9f_50_51,4)}${t.notes.length?`<br>${t.notes.map(esc).join('<br>')}`:''}</p><div class="chart-wrap">${teChart('te-fig-9f4','Figure 9F.4 convention: Master Curve median, 5 % and 95 % bounds',[{name:'median',color:'#0a66ff',points:m.curves.map(p=>[p.temperature,p.p50])},{name:'5 %',color:'#c46a3a',points:m.curves.map(p=>[p.temperature,p.p05])},{name:'95 %',color:'#9bc23c',points:m.curves.map(p=>[p.temperature,p.p95])}],`Temperature (${r.temperature_unit}), T0 = ${sig(m.t0,4)}`)}</div>${m.figure_9f_5?`<div class="chart-wrap">${teChart('te-fig-9f5',`Figure 9F.5 convention: static and ${m.figure_9f_5.loading_rate} curves`,[{name:'static 5 %',color:'#0a66ff',points:m.figure_9f_5.static.map(p=>[p.temperature,p.p05])},{name:`${m.figure_9f_5.loading_rate} 5 %`,color:'#c46a3a',points:m.figure_9f_5.shifted.map(p=>[p.temperature,p.p05])}],`Temperature (${r.temperature_unit})`)}</div>`:''}`;}
  if(r.upper_shelf){const u=r.upper_shelf;html+=`<p class="plain-note" id="te-us"><b>Upper shelf (Option ${esc(u.option)}):</b> ${u.option==='A'?`J<sub>1mm</sub> = ${fx(u.j1mm,5)} ${esc(u.j_unit)} (${esc(u.equations[0])}, ${esc(u.correlation)}) · J<sub>crit</sub> = 0.7·J<sub>1mm</sub> = ${fx(u.j_crit,5)} · `:''}K<sub>mat-US</sub> = ${fx(u.k_us,5)} ${esc(u.k_unit)} (Eqs. ${esc(u.equations.join(', '))})</p>`;}
  if(r.k_mat){const k=r.k_mat;html+=`<p class="plain-note" id="te-kmat"><b>Eq. 9F.126:</b> K<sub>mat</sub> = min[${fx(k.k_tr,5)}, ${fx(k.k_us,5)}] = ${fx(k.k_mat,5)} ${esc(k.k_unit)} ${k.cap_applied?'(upper shelf governs)':'(transition governs)'} · ${esc(k.basis)}</p>`;}
  if(r.electroslag){const e=r.electroslag;html+=`<p class="plain-note" id="te-es"><b>Electroslag weld (9F.4.8):</b> T<sub>54J</sub> = FATT − ${f.unit_system==='SI'?'7 °C':'12.6 °F'} = ${fx(e.t54j,4)} ${esc(e.temperature_unit)}${e.above_reported_limit?' (above the reported 170 °C / 340 °F)':''} · T<sub>28J</sub> = ${fx(e.t28j,4)} (${esc(e.equations[1])}) · T<sub>0</sub> = ${fx(e.t0,4)} (${esc(e.equations[2])}, ΔT<sub>0</sub> = ${e.delta_t0})</p>`;}
  if(r.warm_prestress){const w=r.warm_prestress;html+=`<p class="plain-note" id="te-wps"><b>Warm pre-stress:</b> ${esc(w.k2_rule)} · K<sub>2</sub> = ${fx(w.k2,5)} · K<sub>f</sub> = ${fx(w.kf,5)} (${esc(w.kf_rule)}) · condition (d) K<sub>1-WPS</sub> &gt; K<sub>mat</sub>: ${w.condition_d_met?'met':'NOT met'}<br>${esc(w.conditions)}</p>`;}
  if(r.jr_curve){const j=r.jr_curve;html+=`<p class="plain-note" id="te-jr"><b>J-R curve (9F.4.13):</b> J<sub>1mm</sub> = ${fx(j.j1mm,5)} ${esc(j.j_unit)} · m = ${fx(j.m,4)} (Eqs. ${esc(j.equations.join(', '))}) · ${j.points.map(p=>`Δa ${sig(p.delta_a,3)} ${esc(j.length_unit)}: ${sig(p.j_r,4)}`).join(' · ')}</p>`;}
  if(r.austenitic){const a=r.austenitic;html+=`${a.selected?`<p class="plain-note" id="te-aus"><b>Table ${esc(a.table)} selection:</b> ${esc(a.selected.condition)} ${esc(a.selected.bound)} (${esc(a.selected.basis)}) · J<sub>c</sub> = ${fx(a.selected.jc,5)} ${esc(a.units.jc)} · dJ/da = ${fx(a.selected.djda,5)} ${esc(a.units.djda)}${a.selected.k_jc!=null?` · K<sub>JC</sub> = ${fx(a.selected.k_jc,5)} ${esc(a.selected.k_unit)} (9F.36)`:''}</p>`:''}<div class="scroll-table"><table class="trace-table" id="te-aus-table"><thead><tr><th>Condition</th><th>Bound</th><th>Band (${esc(a.units.temperature)})</th><th>J<sub>c</sub> (${esc(a.units.jc)})</th><th>dJ/da (${esc(a.units.djda)})</th></tr></thead><tbody>${a.rows.map(x=>`<tr><td>${esc(x.condition)}</td><td>${esc(x.bound)}</td><td class="mono">${x.band[0]}–${x.band[1]}</td><td class="mono">${x.jc??'—'}</td><td class="mono">${x.djda??'—'}</td></tr>`).join('')}</tbody></table></div>`;}
  html+=`<div class="source-note">Eqs. ${esc(r.equations.join(', '))}<br>${r.notes.map(esc).join('<br>')}</div><details class="method-notes" id="te-guidance"><summary>Annex 9F.4 statements recorded with this result</summary><p>${r.guidance.map(g=>`<b>${esc(g.clause)}</b> ${esc(g.statement)}`).join('<br>')}</p></details></div>`;
  return html;
}
function bindTe(){
  const f=teForm();
  document.querySelectorAll('[data-te]').forEach(el=>el.oninput=()=>{const k=el.dataset.te;f[k]=(k==='jr_delta_a'||k==='source'||k==='adj_basis')?el.value:toolValue(el,f);staleTool('teResult');});
  document.querySelectorAll('[data-te-select]').forEach(el=>el.onchange=()=>{f[el.dataset.teSelect]=el.value;state.teResult=null;render();});
  document.querySelectorAll('[data-te-check]').forEach(el=>el.onchange=()=>{f[el.dataset.teCheck]=el.checked;state.teResult=null;render();});
  $('#te-from-assessment').onclick=()=>{state.teForm=null;state.teResult=null;render();};
  $('#te-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,temperature:f.temperature,crack_length:f.crack_length,yield_strength:f.yield_strength,source:f.source||''};
    if(f.use_xi){body.asme_xi={chemistry:f.xi_chem,...(f.xi_mode==='rt_ndt'?{rt_ndt:f.rt_ndt}:{curve:f.xi_curve,specified_yield:f.xi_yield,steel_type:f.xi_steel,...(f.xi_cv!=null?{charpy_energy:f.xi_cv}:{})})};}
    if(f.use_mc){const m={t0_method:f.t0_method,probability:f.probability??0.05,reference_source:'Toughness estimation tool',applicability_note:'Annex 9F.4 helper; not the assessment toughness',modern_cr_mo:!!f.modern_cr_mo};
      if(f.t0_method==='supplied')m.reference_temperature=f.t0;
      if(f.t0_method==='exemption_curve'){m.exemption_curve=f.mc_curve;m.sulfur=f.mc_sulfur;m.specified_yield=f.mc_yield;}
      if(f.t0_method==='cvn_single'){m.cv=f.cv;m.cv_temperature=f.cv_temperature;m.specified_yield=f.mc_yield;if(f.cv_upper_shelf!=null)m.cv_upper_shelf=f.cv_upper_shelf;else if(f.shear_area!=null)m.shear_area=f.shear_area;else m.sulfur=f.mc_sulfur;}
      if(f.t0_method==='cvn_t28'){m.t_reference=f.t_reference;m.cv_upper_shelf=f.cv_upper_shelf;m.specified_yield=f.mc_yield;}
      if(f.t0_method==='toughness_tests'){m.test_input='k';m.test_temperature=f.test_temperature;m.test_toughness=f.test_toughness;m.test_thickness=f.test_thickness;}
      if(f.loading_rate!=='static'||f.temper_grade||f.hydrogen_material){m.t0_adjustments={loading_rate:f.loading_rate,basis:f.adj_basis||'',...(f.loading_rate==='dynamic'?{k_rate_dynamic:f.k_rate_dynamic}:{}),...(f.loading_rate==='arrest'&&f.nickel_percent!=null?{nickel_percent:f.nickel_percent}:{}),...(f.temper_grade?{temper_embrittlement:{grade:f.temper_grade}}:{}),...(f.hydrogen_material?{hydrogen:{material:f.hydrogen_material,concentration_ppm:f.hydrogen_ppm??0}}:{})};}
      body.master_curve=m;}
    if(f.use_us){body.upper_shelf=f.us_option==='A'?{option:'A',cv_upper_shelf:f.us_cv,correlation:f.us_corr,modulus:f.us_modulus}:{option:'B',chemistry:f.us_chem};}
    if(f.use_es){body.electroslag={fatt:f.es_fatt,specified_yield:f.es_yield,cv_upper_shelf:f.es_cv};}
    if(f.use_wps){body.warm_prestress={k1_wps:f.k1_wps,k2:f.k2,k_mat:f.wps_kmat};}
    if(f.use_jr){body.jr_curve={cv_upper_shelf:f.jr_cv,yield_strength:f.jr_yield,correlation:f.jr_corr,delta_a:String(f.jr_delta_a||'').split(/[,\s;]+/).filter(Boolean).map(Number)};}
    if(f.use_aus){body.austenitic={bound:f.aus_bound,condition:f.aus_condition,...(f.aus_temperature!=null?{temperature:f.aus_temperature}:{}),...(f.aus_modulus!=null?{modulus:f.aus_modulus}:{})};}
    state.teResult=await api('/api/toughness-estimation',{method:'POST',body:JSON.stringify(body)});render();status('Toughness estimation helpers calculated · nothing evaluated');
  });
}
function glForm(){
  const i=state.inputs;
  if(!state.glForm)state.glForm={unit_system:i.unit_system,use_cyclic:true,law:'paris_threshold',delta_k:blankTool()?null:20,r:blankTool()?null:0.1,k_max:null,c:blankTool()?null:i.unit_system==='SI'?6.89e-9:3.6e-10,n:blankTool()?null:3,threshold:blankTool()?null:i.unit_system==='SI'?2.0:1.8,modulus_ratio:1.0,walker_m:0.5,
    c1:null,n1:null,c2:null,n2:null,c3:null,n3:null,transition_1:null,transition_2:null,forman_m:0.5,p:0.5,q:0.5,k_ic:null,closure_f:0.3,collipriest_a:1.0,crude:'sweet',h2s_ppm:null,
    use_time:false,equation:'9F.171',t_k:30,d:null,t_n:2,t_hours:0,k_threshold:0,k_upper:null,use_conv:false,conv_kind:'cyclic',direction:'US_to_SI',conv_c:blankTool()?null:3.6e-10,conv_n:blankTool()?null:3,include_tables:false,source:''};
  return state.glForm;
}
function glView(){
  const f=glForm(),r=state.glResult,si=f.unit_system==='SI',K=si?'MPa√m':'ksi√in',RT=si?'mm/cycle':'in/cycle';
  const num=(k,label,unit)=>`<div><label for="gl-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="gl-${k}" data-gl="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="gl-${k}">${esc(label)}</label><select id="gl-${k}" data-gl-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const chk=(k,label)=>`<div class="wide"><label class="inline-check" for="gl-${k}"><input type="checkbox" id="gl-${k}" data-gl-check="${k}" ${f[k]?'checked':''}> ${esc(label)}</label></div>`;
  const L=f.law,cn=['paris','paris_threshold','paris_temperature','modified_paris','modified_paris_temperature','walker','modified_forman','nasgro','collipriest'].includes(L);
  const th=['paris_threshold','paris_temperature','modified_paris','modified_paris_temperature','walker','modified_forman','nasgro','collipriest','bilinear','trilinear'].includes(L);
  const cyc=f.use_cyclic?`${sel('law','Law',[['paris','Paris (9F.134)'],['paris_threshold','Paris with threshold (9F.135/9F.136)'],['paris_temperature','Paris, temperature adjusted (9F.137–9F.139)'],['modified_paris','Modified Paris, welded joints (9F.140/9F.141)'],['modified_paris_temperature','Modified Paris, temperature adjusted (9F.142/9F.143)'],['walker','Walker (9F.144–9F.148)'],['bilinear','Bilinear (9F.149/9F.150)'],['trilinear','Trilinear (9F.149–9F.151)'],['modified_forman','Modified Forman (9F.152/9F.153)'],['nasgro','NASGRO (9F.154)'],['collipriest','Collipriest (9F.155)'],['pipeline_crude','Pipeline steel in crude oil (9F.156–9F.169, SI)'],['b31_12_hydrogen','B31.12 gaseous hydrogen (9F.170, Table 9F.10)']])}
    ${num('delta_k','ΔK',K)}${num('r','R = K_min/K_max','')}${num('k_max','K_max (blank = ΔK/(1 − R))',K)}${cn?`${num('c','C',`${RT}·(${K})^−n`)}${num('n','n','')}`:''}${th?num('threshold','ΔK_th',K):''}
    ${['paris_temperature','modified_paris_temperature'].includes(L)?num('modulus_ratio','E_y/E_yT (9F.139, ≥ 1)',''):''}${L==='walker'?num('walker_m','Walker m',''):''}
    ${['bilinear','trilinear'].includes(L)?`${num('c1','C1','')}${num('n1','n1','')}${num('c2','C2','')}${num('n2','n2','')}${num('transition_1','ΔK_tran,1',K)}`:''}${L==='trilinear'?`${num('c3','C3','')}${num('n3','n3','')}${num('transition_2','ΔK_tran,2',K)}`:''}
    ${['modified_forman','nasgro','collipriest'].includes(L)?num('k_ic','K_IC',K):''}${L==='modified_forman'?`${num('forman_m','m_F','')}${num('p','p','')}${num('q','q','')}`:''}${L==='nasgro'?`${num('closure_f','Closure f','')}${num('p','p','')}${num('q','q','')}`:''}${L==='collipriest'?num('collipriest_a','a (printed factor, 1 = none)',''):''}
    ${L==='pipeline_crude'?`${sel('crude','Crude oil',[['sweet','Sweet (no H₂S)'],['sour','Sour (with H₂S)']])}${f.crude==='sour'?num('h2s_ppm','H₂S concentration','ppm'):''}`:''}`:'';
  const tm=f.use_time?`${sel('equation','Law',[['9F.171','SCC: da/dt = D1·K^n1 (9F.171)'],['9F.172','SCC: da/dt = D2·t^n2 (9F.172)'],['9F.173','SCC: da/dt = D3 (9F.173)'],['9F.174','HAC: da/dt = D·K^n (9F.174)']])}${num('t_k','K',K)}${num('d','D',si?'mm/h':'in/h')}${['9F.173'].includes(f.equation)?'':num('t_n','n','')}${f.equation==='9F.172'?num('t_hours','t','h'):''}${num('k_threshold','K_th',K)}${num('k_upper',f.equation==='9F.174'?'K_IC-H':'K_IC',K)}`:'';
  const cv=f.use_conv?`${sel('conv_kind','Law type',[['cyclic','Cyclic (9F.175/9F.176)'],['time','Time dependent (9F.177/9F.178)']])}${sel('direction','Direction',[['US_to_SI','US → SI'],['SI_to_US','SI → US']])}${num('conv_c','C_A','')}${num('conv_n','n','')}`:'';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Crack growth laws · Annex 9F.5</h2><span class="chip amber">HELPERS · NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note"><p class="method-line">Every printed fatigue, pipeline, hydrogen and stress-corrosion crack growth law evaluated at an entered ΔK or K, the printed data sets (Tables 9F.4–9F.10) and the unit conversion of constants. Nothing here sets the growth used in a remaining-life assessment.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>9F.5.2 Paris (9F.134–9F.139), modified Paris for welds (9F.140–9F.143), Walker (9F.144–9F.148 with the three ΔK_eff forms compared), bilinear and trilinear (9F.149–9F.151), Modified Forman (9F.152/9F.153), NASGRO (9F.154, closure f entered), Collipriest (9F.155 as printed with its factor a); 9F.5.3.9 pipeline steels in crude oil (9F.156–9F.169); 9F.5.4.1 B31.12 hydrogen (9F.170, Table 9F.10); 9F.5.5 SCC/HAC (9F.171–9F.174); 9F.5.7 conversion (9F.175–9F.178); Tables 9F.4–9F.10 listed. The Figure 9F.7 convention (da/dN against ΔK, log-log) is drawn for the entered cyclic law. VIII-3, XI, RSE-M and NASGRO data sets are stated, not reproduced (EDR-C128).</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${chk('use_cyclic','Cyclic law (9F.5.2, 9F.5.3.9, 9F.5.4.1)')}${cyc}${chk('use_time','Time-dependent law (9F.5.5)')}${tm}${chk('use_conv','Unit conversion of C (9F.5.7)')}${cv}${chk('include_tables','List the data tables 9F.4–9F.10')}
    <div class="wide"><label for="gl-source">Input source / notes</label><input id="gl-source" data-gl="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="gl-run" class="button primary">Calculate</button><button type="button" id="gl-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="gl-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?'CALCULATED':'NOT CALCULATED'}</span></div>${r?glResult(r,f)+toolSaveBar('laws'):'<div class="empty-result">Tick the blocks you need, enter their inputs, then calculate.</div>'}</div></div></div>`;
}
function glLogChart(points,xl,yl){
  const W=430,H=230,Lm=52,R=14,Tm=12,B=34;if(!points.length)return '';
  const xs=points.map(p=>Math.log10(p.delta_k)),ys=points.map(p=>Math.log10(p.rate));const xmin=Math.min(...xs),xmax=Math.max(...xs),ymin=Math.min(...ys),ymax=Math.max(...ys);
  const x=v=>Lm+(W-Lm-R)*(v-xmin)/((xmax-xmin)||1),y=v=>H-B-(H-Tm-B)*(v-ymin)/((ymax-ymin)||1);
  return `<svg id="gl-fig-9f7" viewBox="0 0 ${W} ${H}" role="img" aria-label="Figure 9F.7 convention: crack growth rate against stress intensity range, log-log"><rect x="${Lm}" y="${Tm}" width="${W-Lm-R}" height="${H-Tm-B}" fill="none" stroke="#d2d2d7"/><polyline fill="none" stroke="#0a66ff" stroke-width="2" points="${xs.map((v,i)=>`${x(v).toFixed(1)},${y(ys[i]).toFixed(1)}`).join(' ')}"/><g font-size="9" font-family="sans-serif" fill="#6e6e73"><text x="${W/2}" y="${H-4}" text-anchor="middle">${esc(xl)} (log)</text><text x="${Lm-4}" y="${Tm+4}" text-anchor="end">1e${ymax.toFixed(1)}</text><text x="${Lm-4}" y="${H-B}" text-anchor="end">1e${ymin.toFixed(1)}</text><text x="${Lm}" y="${H-B+12}" text-anchor="middle">${esc(points[0].delta_k.toPrecision(2))}</text><text x="${W-R}" y="${H-B+12}" text-anchor="middle">${esc(points[points.length-1].delta_k.toPrecision(2))}</text></g></svg>`;
}
function glResult(r,f){
  const fx=(v,d=4)=>v==null?'—':exact(v,d);let html='<div class="card-body">';
  if(r.cyclic){const c=r.cyclic;html+=`<p class="plain-note" id="gl-cyclic"><b>${esc(c.law)}:</b> da/dN = ${fx(c.rate,5)} ${esc(c.rate_unit)} at ΔK = ${fx(c.delta_k,4)} ${esc(c.k_unit)}, R = ${c.r}${c.k_max!=null?`, K<sub>max</sub> = ${fx(c.k_max,4)}`:''} · Eqs. ${esc(c.equations.join(', '))}${c.delta_k_eff!=null?`<br>ΔK<sub>eff</sub> = ${fx(c.delta_k_eff,5)} (9F.145) · ${fx(c.delta_k_eff_9f_147,5)} (9F.147) · ${fx(c.delta_k_eff_9f_148,5)} (9F.148)`:''}${c.r_e!=null?` · R<sub>E</sub> = ${fx(c.r_e,4)}`:''}${c.stage?` · stage ${esc(c.stage)}`:''}${c.delta_k_tran!=null?`<br>C<sub>l</sub> = ${fx(c.c_l,4)}, n<sub>l</sub> = ${c.n_l}, C<sub>u</sub> = ${fx(c.c_u,4)}, n<sub>u</sub> = ${c.n_u}, B = ${c.b}, ΔK<sub>tran</sub> = ${fx(c.delta_k_tran,4)}, ΔK<sub>th</sub> = ${c.threshold}`:''}${c.walker_equivalent_m_w!=null?` · m<sub>w</sub> = −m<sub>F</sub>/n = ${fx(c.walker_equivalent_m_w,4)} (9F.153)`:''}${c.warning?`<br>${esc(c.warning)}`:''}</p><div class="chart-wrap">${glLogChart(c.figure_9f_7,'ΔK','da/dN')}</div>`;}
  if(r.time_dependent){const t=r.time_dependent;html+=`<p class="plain-note" id="gl-time"><b>Eq. ${esc(t.equation)}:</b> da/dt = ${fx(t.rate,5)} ${esc(t.rate_unit)} at K = ${fx(t.k,4)}${t.t_hours!=null?`, t = ${t.t_hours} h`:''} · ${esc(t.note)}</p>`;}
  if(r.conversion){const v=r.conversion;html+=`<p class="plain-note" id="gl-conv"><b>Unit conversion (${esc(v.kind)}, ${esc(v.direction.replace('_',' '))}):</b> C<sub>B</sub> = C<sub>A</sub>·F<sub>A</sub>/F<sub>B</sub><sup>n</sup> = ${fx(v.c_a,5)} × ${fx(v.f_a,6)} / ${fx(v.f_b,6)}<sup>${v.n}</sup> = ${fx(v.c_b,5)} (Eqs. ${esc(v.equations.join(', '))})<br>${esc(v.note)}</p>`;}
  if(r.tables){const t=r.tables;const row=(cells)=>`<tr>${cells.map(x=>`<td class="mono">${esc(String(x??'—'))}</td>`).join('')}</tr>`;
    html+=`<div class="scroll-table"><table class="trace-table" id="gl-tables"><thead><tr><th>Table</th><th>Row</th><th>C</th><th>n</th><th>ΔK_th / note</th></tr></thead><tbody>${t.table_9f_4_5.map(x=>row([x.table,x.label,x.c,x.n,typeof x.threshold==='string'?x.threshold:x.threshold])).join('')}${t.table_9f_6.map(x=>row(['9F.6',x.label,x.c,x.n,`${x.threshold} · ${x.equations}`])).join('')}${t.table_9f_7.map(x=>row(['9F.7',`${x.label} · R ${x.r_band==='low'?'< 0.5':'≥ 0.5'}`,`C1 ${x.c1_mean} (+2σ ${x.c1_upper}); C2 ${x.c2_mean} (+2σ ${x.c2_upper})`,`n1 ${x.n1}; n2 ${x.n2}`,`tran ${x.transition_mean} (+2σ ${x.transition_upper}); ΔK_th ${x.threshold_9f_8} (9F.8)`])).join('')}${t.table_9f_9.map(x=>row(['9F.9',`${x.source} · ${x.application}`,x.c,x.n,'upper bound'])).join('')}${row(['9F.10','B31.12 (9F.170)',`a1 ${t.table_9f_10.a1}; a2 ${t.table_9f_10.a2}; a3 ${t.table_9f_10.a3}`,`b1 ${t.table_9f_10.b1}; b2 ${t.table_9f_10.b2}; b3 ${t.table_9f_10.b3}`,'R < 0.5'])}</tbody></table></div><p class="plain-note">${t.notes.map(esc).join('<br>')}</p>`;}
  html+=`<div class="source-note">Eqs. ${esc(r.equations.join(', '))}<br>${r.notes.map(esc).join('<br>')}</div><details class="method-notes" id="gl-guidance"><summary>Annex 9F.5 statements recorded with this result</summary><p>${r.guidance.map(g=>`<b>${esc(g.clause)}</b> ${esc(g.statement)}`).join('<br>')}</p></details></div>`;
  return html;
}
function bindGl(){
  const f=glForm();
  document.querySelectorAll('[data-gl]').forEach(el=>el.oninput=()=>{const k=el.dataset.gl;f[k]=(k==='source')?el.value:toolValue(el,f);staleTool('glResult');});
  document.querySelectorAll('[data-gl-select]').forEach(el=>el.onchange=()=>{f[el.dataset.glSelect]=el.value;state.glResult=null;render();});
  document.querySelectorAll('[data-gl-check]').forEach(el=>el.onchange=()=>{f[el.dataset.glCheck]=el.checked;state.glResult=null;render();});
  $('#gl-from-assessment').onclick=()=>{state.glForm=null;state.glResult=null;render();};
  $('#gl-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,source:f.source||'',include_tables:!!f.include_tables};
    const opt=(k,v)=>v!=null&&v!==''?{[k]:v}:{};
    if(f.use_cyclic){body.cyclic={law:f.law,delta_k:f.delta_k,r:f.r??0,...opt('k_max',f.k_max),...opt('c',f.c),...opt('n',f.n),...opt('threshold',f.threshold),modulus_ratio:f.modulus_ratio??1,walker_m:f.walker_m??0,...opt('c1',f.c1),...opt('n1',f.n1),...opt('c2',f.c2),...opt('n2',f.n2),...opt('c3',f.c3),...opt('n3',f.n3),...opt('transition_1',f.transition_1),...opt('transition_2',f.transition_2),forman_m:f.forman_m??0,p:f.p??0,q:f.q??0,...opt('k_ic',f.k_ic),closure_f:f.closure_f??0,collipriest_a:f.collipriest_a??1,crude:f.crude,...opt('h2s_ppm',f.h2s_ppm)};}
    if(f.use_time){body.time_dependent={equation:f.equation,k:f.t_k,d:f.d,n:f.t_n??0,t_hours:f.t_hours??0,k_threshold:f.k_threshold??0,k_upper:f.k_upper};}
    if(f.use_conv){body.conversion={kind:f.conv_kind,direction:f.direction,c:f.conv_c,n:f.conv_n};}
    state.glResult=await api('/api/growth-laws',{method:'POST',body:JSON.stringify(body)});render();status('Crack growth law helpers calculated · nothing evaluated');
  });
}
function lbbView() {
  const f=lbbForm(),u=unitLabels(f.unit_system),r=state.lbbResult,pressure=f.loading==='pressure',area=u.length+'²',circ=f.orientation==='circumferential',force=u.length==='mm'?'N':'lbf',mom=u.length==='mm'?'N·mm':'lbf·in';
  const num=(key,label,unit)=>`<div><label for="lbb-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="lbb-${key}" data-lbb="${key}" type="number" step="any" value="${f[key]??''}"></div>`;
  const sel=(key,label,options)=>`<div><label for="lbb-${key}">${esc(label)}</label><select id="lbb-${key}" data-lbb-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${f[key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const word=s=>s.replaceAll('_',' ');
  const step2=r?.steps.step_2,crit=r?.leak_area_critical,flaw=r?.lbb_flaw,cmp=r?.steps.step_4.comparison;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Leak-before-break · 9.5.2</h2><span class="chip amber">NO LBB DISPOSITION</span></div><div class="card-body basis-form"><div class="plain-note" id="lbb-basis"><p class="method-line">Numerical steps of the 9.5.2.3 leak-before-break procedure for a ${circ?'circumferential':'longitudinal'} crack: Eq. 9.21 LBB flaw, critical through-wall length, leak area and detectability. LBB itself is not established by this tab.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>Numerical steps of the 9.5.2.3 procedure for a ${circ?'circumferential':'longitudinal'} crack in a cylinder (PDF 477–479). The LBB flaw is the existing flaw extended by the wall thickness, 2c<sub>LBB</sub> = 2c + 2t (Eq. 9.21), assessed as a through-wall crack (${circ?'KCTCC1/2 / RCTCC1/2':'KCTCL/RCTCL'}). STEP 2 finds the critical through-wall length on the FAD; STEP 3 gives the leak area from the Annex ${circ?'9E.2.2':'9E.2.1'} crack opening area, with the 9E.2.4 plasticity correction at the through-wall Lr. STEP 1, the leak rate and detectability (STEP 4) and the 9.5.2.2 limitations are not evaluated.</p></details></div><div class="field-grid">
    ${sel('orientation','Crack orientation',[['longitudinal','Longitudinal'],['circumferential','Circumferential']])}${sel('loading','Primary loading',[['pressure','Internal pressure'],['membrane_bending','Membrane + bending']])}${sel('constraint','Crack-tip constraint',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}
    ${num('inside_radius','Inside radius, Ri',u.length)}${num('thickness','Thickness, t',u.length)}${num('flaw_half_length','Existing flaw half-length, c',u.length)}${num('flaw_depth','Existing flaw depth, a (record only)',u.length)}
    ${pressure?num('pressure','Internal pressure, p',u.stress)+(circ?num('axial_force','Net-section axial force, F',force)+num('moment','Net-section bending moment, M',mom):''):`${num('membrane_stress','Membrane stress, σm',u.stress)}${num('bending_stress','Through-wall bending stress, σb',u.stress)}${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}`}
    ${num('residual_membrane','Residual membrane stress',u.stress)}${num('residual_bending','Residual bending stress',u.stress)}
    ${num('yield_strength','Yield strength',u.stress)}${kmatNum('lbb',f)}${num('lr_max','Lr cut-off (0 < Lr,max ≤ 1)','')}${num('modulus','Elastic modulus, E (mean, 9E.1.2.2) · typical carbon steel, edit for your material',u.stress)}
    <div class="wide"><label class="inline-check" for="lbb-use_plasticity"><input id="lbb-use_plasticity" type="checkbox" ${f.use_plasticity?'checked':''}> Apply the 9E.2.4 plasticity correction at the through-wall Lr (valid to Lr = 1.2)</label></div>
    ${num('detectable_area','Detectable leak area (optional)',area)}<div><label for="lbb-detectable_area_source">Detection basis</label><input id="lbb-detectable_area_source" data-lbb="detectable_area_source" maxlength="2000" value="${esc(f.detectable_area_source)}"></div></div>
    <div class="method-actions"><button type="button" id="lbb-run" class="button primary">Calculate</button><button type="button" id="lbb-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="lbb-result"><div class="card-head"><h2>LBB steps</h2><span class="chip">${r?esc((flaw.acceptable?'LBB FLAW INSIDE ENVELOPE':'LBB FLAW OUTSIDE ENVELOPE')):'NOT CALCULATED'}</span></div>${toolSummary('lbb',r)}${r?`<div class="scroll-table"><table class="trace-table" id="lbb-steps"><thead><tr><th>Step</th><th>Result</th></tr></thead><tbody>
      <tr><td>LBB flaw · Eq. 9.21</td><td>c<sub>LBB</sub> = ${fmt(flaw.half_length,4)} ${esc(r.length_unit)} · Lr = ${fmt(flaw.lr,4)} · Kr inside ${fmt(flaw.kr.inside,4)}, outside ${fmt(flaw.kr.outside,4)} · ${esc(word(flaw.fad_status))}</td></tr>
      <tr><td>STEP 1 · initial flaw</td><td>Not evaluated here: use the main assessment for every load case.</td></tr>
      <tr><td>STEP 2 · critical length</td><td>${step2.critical_half_length!=null?`c<sub>crit</sub> = ${fmt(step2.critical_half_length,4)} ${esc(r.length_unit)} · c<sub>crit</sub>/c<sub>LBB</sub> = ${fmt(r.critical_length_ratio,3)}`:esc(word(step2.status))} <small class="muted">${esc(step2.note)}</small></td></tr>
      <tr><td>STEP 3 · leak area</td><td>${crit?`At c<sub>crit</sub>: ${fmt(crit.leak_area,6)} ${esc(r.area_unit)} (${crit.plasticity_applied?'plasticity-corrected':'elastic'}, smaller surface) · at c<sub>LBB</sub>: ${fmt(r.leak_area_lbb_flaw.leak_area,6)} ${esc(r.area_unit)}`:`Critical length not determined · at c<sub>LBB</sub>: ${fmt(r.leak_area_lbb_flaw.leak_area,6)} ${esc(r.area_unit)}`}</td></tr>
      <tr><td>STEP 4 · detectability</td><td>${cmp?`Leak area at c<sub>crit</sub> ${fmt(cmp.leak_area_at_critical_length,6)} vs detectable ${fmt(cmp.detectable_area,6)} ${esc(r.area_unit)}: numerical comparison ${esc(word(cmp.criterion))}. `:''}Leak rate not calculated (Annex 9A references); detectability not evaluated.</td></tr>
    </tbody></table></div><div class="source-note"><b>Limitations to establish (9.5.2.2):</b><br>${r.limitations_not_evaluated.map(esc).join('<br>')}<br><br>${r.notes.map(esc).join('<br>')}</div>${toolSaveBar('lbb')}`:'<div class="card-body plain-note">Enter the existing flaw, loading, material and modulus, then calculate.</div>'}</div></div></div>`;
}
function bindLbb() {
  const f=lbbForm();
  document.querySelectorAll('[data-lbb]').forEach(el=>el.oninput=()=>{const k=el.dataset.lbb;f[k]=toolValue(el,f);staleTool('lbbResult');});
  document.querySelectorAll('[data-lbb-select]').forEach(el=>el.onchange=()=>{f[el.dataset.lbbSelect]=el.value;state.lbbResult=null;render();});
  $('#lbb-use_plasticity').onchange=e=>{f.use_plasticity=e.target.checked;staleTool('lbbResult');};
  $('#lbb-from-assessment').onclick=()=>{state.lbbForm=null;state.lbbResult=null;render();};
  $('#lbb-run').onclick=()=>perform(async()=>{
    const pressure=f.loading==='pressure';
    const body={...f,...(pressure?{membrane_stress:0,bending_stress:0,crack_face_pressure:0}:{pressure:0}),...(pressure&&f.orientation==='circumferential'?{}:{axial_force:0,moment:0})};
    for(const k of ['residual_membrane','residual_bending','membrane_stress','bending_stress','crack_face_pressure','pressure','axial_force','moment'])body[k]=body[k]??0;
    if(body.detectable_area==null)delete body.detectable_area;
    state.lbbResult=await api('/api/leak-before-break',{method:'POST',body:JSON.stringify(body)});
    render();status('Leak-before-break steps calculated · LBB not concluded');
  });
}
function infiniteForm() {
  const v=state.inputs;
  const res=state.profiles?.residual;
  if(!state.infiniteForm||state.infiniteForm.unit_system!==v.unit_system)state.infiniteForm={unit_system:v.unit_system,loading:'pressure',surface:'inside',inside_radius:v.inside_radius,thickness:v.thickness,depth:v.depth,pressure:v.pressure,stress:[...(v.primary_stress||[0,0,0,0,0])],crack_face_pressure:v.pressure,residual_mode:res?.mode==='polynomial'?'profile':'uniform',residual_stress:v.residual_stress,residual_profile:res?.mode==='polynomial'?[...res.coefficients]:[v.residual_stress||0,0,0,0,0],yield_strength:v.yield_strength,toughness:v.toughness,constraint:'plane_strain',lr_max:1,source:''};
  return state.infiniteForm;
}
function infiniteView() {
  const f=infiniteForm(),u=unitLabels(f.unit_system),r=state.infiniteResult;
  const num=(key,label,unit)=>`<div><label for="inf-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="inf-${key}" data-inf="${key}" type="number" step="any" value="${f[key]??''}"></div>`;
  const sel=(key,label,options)=>`<div><label for="inf-${key}">${esc(label)}</label><select id="inf-${key}" data-inf-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${f[key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const ref=r?.reference_stress,poly=f.loading==='polynomial';
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(u.stress)}), x/t from the cracked surface</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="inf-${key}-${i}">σ${i}</label><input id="inf-${key}-${i}" data-inf-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Infinite-length longitudinal crack · ${poly?'KCSCLL2':'KCSCLL1'}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form"><div class="plain-note" id="inf-basis"><p class="method-line">Surface crack of unlimited length along a cylinder (${poly?'KCSCLL2 · polynomial stress':'KCSCLL1 · internal pressure'}), deepest point only. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>${poly?'Surface crack of unlimited length along a cylinder with a fourth-order polynomial primary stress (9B.5.5, Eq. 9B.178, Table 9B.10 · PDF 548, 595–596). Reference stress: Eq. 9C.64 with Pm/Pb from Eqs. 9C.4/9C.5 (9C.5.5 · PDF 775, 787) at every t/Ri; the heavy-wall tables are pressure-only.':'Surface crack of unlimited length along a cylinder under internal pressure (9B.5.4, Eqs. 9B.176/9B.177, Table 9B.10 · PDF 547–548, 595–596). Reference stress: 9C.64 shell branch for t/Ri &lt; 1, heavy-wall Eq. 9C.124 with Table 9C.1 for 1 ≤ t/Ri ≤ 3 (PDF 787, 799–805).'} Deepest point only. Residual stress enters with the Table 9.3 interaction. Applicability is not established.</p></details></div><div class="field-grid">
    ${sel('loading','Primary loading',[['pressure','Internal pressure · KCSCLL1'],['polynomial','Polynomial stress · KCSCLL2']])}${sel('surface','Crack surface',[['inside','Inside surface'],['outside','Outside surface']])}
    ${num('inside_radius','Inside radius, Ri',u.length)}${num('thickness','Thickness, t',u.length)}${num('depth','Crack depth, a',u.length)}${poly?num('crack_face_pressure','Crack-face pressure, pc',u.stress):num('pressure','Internal pressure, p',u.stress)}
    ${poly?coeffs('stress','Primary stress σ0–σ4'):''}
    ${sel('residual_mode','Residual stress',[['uniform','Uniform (optional)'],['profile','Polynomial profile']])}${f.residual_mode==='profile'?'':num('residual_stress','Uniform residual stress',u.stress)}
    ${f.residual_mode==='profile'?coeffs('residual_profile','Residual stress σ0–σ4'):''}
    ${sel('constraint','Crack-tip constraint',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('yield_strength','Yield strength',u.stress)}${kmatNum('inf',f)}${num('lr_max','Lr cut-off (0 < Lr,max ≤ 1)','')}
    <div class="wide"><label for="inf-source">Input source / notes</label><input id="inf-source" data-inf="source" maxlength="2000" value="${esc(f.source)}"></div></div>
    <div class="method-actions"><button type="button" id="inf-run" class="button primary">Calculate</button><button type="button" id="inf-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${figureCard('inf-figure','Infinite-length crack geometry')}<div class="card" id="inf-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad.status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('infinite',r)}${r?`<div class="card-body"><p class="plain-note" id="inf-summary">t/Ri = ${fmt(r.t_over_ri,5)} · a/t = ${fmt(r.a_over_t,4)} · G0–G4 = ${r.g.map(g=>fmt(g,5)).join(', ')} (Table 9B.10, ${r.g_lookup.corners.length} node${r.g_lookup.corners.length>1?'s':''})<br>K<sub>P</sub> = ${kShow(r.kp,r.k_unit)} ${esc(kLabel(r.k_unit))} (Eq. ${esc(r.k_equation)}) · K<sub>residual</sub> = ${kShow(r.k_residual,r.k_unit)} ${esc(kLabel(r.k_unit))}<br>σref = ${fmt(ref.sigma_ref,4)} ${esc(r.stress_unit)} (${esc(ref.branch==='heavy_wall_9c124'?'Eq. 9C.124, Table 9C.1, F_ref = '+fmt(ref.f_ref,4):ref.branch==='shell_9c64_polynomial'?'Eq. 9C.64, Pm = '+fmt(ref.pm,4)+', Pb = '+fmt(ref.pb,4):'Eq. 9C.64 shell')}) · Lr = ${fmt(r.lr,5)}<br>Φ0 = ${fmt(r.fad.phi0,5)} · ξ = ${r.fad.xi==null?'—':fmt(r.fad.xi,5)} · Kr = ${r.fad.kr==null?'—':fmt(r.fad.kr,5)} · boundary ${r.fad.kr_limit==null?'beyond cut-off':fmt(r.fad.kr_limit,5)}</p></div><div class="source-note">${esc(r.fad.xi_source||'')}${r.fad.missing?' · '+esc(r.fad.missing):''}<br>${[...r.notes,...(r.g_lookup.notes||[]),...(ref.note?[ref.note]:[])].map(esc).join('<br>')}</div>${limitsTable('inf-limits','inf',r.limits)}${toolSaveBar('infinite')}`:'<div class="card-body plain-note">Enter the crack and loading, then calculate.</div>'}</div></div></div>`;
}
function bindInfinite() {
  const f=infiniteForm();
  document.querySelectorAll('[data-inf]').forEach(el=>el.oninput=()=>{const k=el.dataset.inf;f[k]=toolValue(el,f);staleTool('infiniteResult');loadFigure('inf-figure',250);});
  document.querySelectorAll('[data-inf-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.infCoef][Number(el.dataset.index)]=el.value===''?null:Number(el.value);staleTool('infiniteResult');});
  document.querySelectorAll('[data-inf-select]').forEach(el=>el.onchange=()=>{f[el.dataset.infSelect]=el.value;state.infiniteResult=null;render();});
  $('#inf-from-assessment').onclick=()=>{state.infiniteForm=null;state.infiniteResult=null;render();};
  $('#inf-run').onclick=()=>perform(async()=>{
    const poly=f.loading==='polynomial',profile=f.residual_mode==='profile';
    const body={unit_system:f.unit_system,loading:f.loading,surface:f.surface,inside_radius:f.inside_radius,thickness:f.thickness,depth:f.depth,
      pressure:poly?0:f.pressure,...(poly?{stress:f.stress,crack_face_pressure:f.crack_face_pressure??0}:{}),
      ...(profile?{residual_profile:f.residual_profile}:{residual_stress:f.residual_stress??0}),
      yield_strength:f.yield_strength,toughness:f.toughness,constraint:f.constraint,lr_max:f.lr_max,source:f.source};
    state.infiniteResult=await api('/api/infinite-crack',{method:'POST',body:JSON.stringify(body)});
    render();status('Infinite-length crack calculated · FFS acceptance not evaluated');
  });
}
function coaForm() {
  const v=state.inputs;
  if(!state.coaForm||state.coaForm.unit_system!==v.unit_system)state.coaForm={unit_system:v.unit_system,orientation:'longitudinal',inside_radius:v.inside_radius,thickness:v.thickness,half_length:v.half_length,modulus:typicalModulus(v.unit_system),pressure:v.pressure,membrane:0,bending:0,moment:0,stress_form:'membrane_bending',c0:0,c1:0,c2:0,c3:0,c4:0,load_ratio:null,load_ratio_source:'',yield_strength:null,remote_from_discontinuity:'',mean_properties:'',residual_rotation:'',source:''};
  return state.coaForm;
}
function coaView() {
  const f=coaForm(),u=unitLabels(f.unit_system),r=state.coaResult;
  const num=(key,label,unit,step='any')=>`<div><label for="coa-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="coa-${key}" data-coa="${key}" type="number" step="${step}" value="${f[key]??''}"></div>`;
  const surface=(name,s)=>`<tr data-coa-surface="${name}"><td>${name}</td><td class="mono">${s.table}</td>${(s.Hp!=null?[s.Hp,s.H0,s.H1]:[s.H0,s.H1,s.H5]).map(v=>`<td class="mono">${fmt(v,5)}</td>`).join('')}<td class="mono">${s.coa_elastic.toPrecision(6)}</td><td class="mono">${s.coa==null?'—':s.coa.toPrecision(6)}</td></tr>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Crack opening area · Annex 9E</h2><span class="chip amber">THROUGH-WALL · NO LBB DISPOSITION</span></div><div class="card-body basis-form"><div class="plain-note" id="coa-basis"><p class="method-line">Crack-opening area of a through-wall crack in a cylinder or sphere (Annex 9E), for leak-rate and LBB estimates, with the 9E.1 conditions recorded. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>Through-wall crack in a cylinder (PDF 860–868). Longitudinal: Eq. 9E.1 (pressure) and Eq. 9E.5 (membrane/through-wall bending), Tables 9E.1/9E.2. Circumferential: Eq. 9E.10 (pressure), Eq. 9E.14 and Eq. 9E.19 (global bending moment), Tables 9E.3/9E.4, whose row groups printed Hp, H0, H1 are used as H0, H1, H5 as their c → 0 limits require. Results at the inside and outside surfaces, with the plasticity factor γp (Eq. 9E.32) when a through-wall load ratio is supplied. H parameters are interpolated linearly in Ri/t (project choice pending approval). Leak rate and leak-before-break are not evaluated.</p></details></div><div class="field-grid">
    <div class="wide"><label for="coa-orientation">Through-wall crack and component</label><select id="coa-orientation" data-coa-select="orientation"><option value="longitudinal" ${f.orientation==='longitudinal'?'selected':''}>Longitudinal (9E.2.1, Tables 9E.1/9E.2)</option><option value="circumferential" ${f.orientation==='circumferential'?'selected':''}>Circumferential (9E.2.2, Tables 9E.3/9E.4)</option><option value="sphere_meridional" ${f.orientation==='sphere_meridional'?'selected':''}>Meridional crack in a sphere (9E.2.3, Tables 9E.5/9E.6; λ ≤ 8 project limit)</option></select></div>
    ${num('inside_radius','Inside radius, Ri',u.length)}${num('thickness','Thickness, t',u.length)}${num('half_length','Through-wall crack half-length, c',u.length)}${num('modulus','Modulus of elasticity, E (mean property) · typical carbon steel, edit for your material',u.stress)}
    ${num('pressure','Internal pressure, p',u.stress)}
    <div class="wide"><label for="coa-stress_form">Non-pressure stress normal to the crack (9E.2.x.2, Annex 9B)</label><select id="coa-stress_form" data-coa-select="stress_form"><option value="membrane_bending" ${f.stress_form==='membrane_bending'?'selected':''}>Membrane and through-wall bending, σm and σb</option><option value="linear" ${f.stress_form==='linear'?'selected':''}>Linear coefficients σ0 + σ1·x/t (x from the inside surface; Eq. 9E.4/9E.13/9E.25)</option><option value="fourth_order" ${f.stress_form==='fourth_order'?'selected':''}>Fourth-order polynomial σ0 … σ4 (Eq. 9B.3; equivalent σm, σb by Eqs. 9B.4/9B.5)</option></select></div>
    ${f.stress_form==='membrane_bending'?num('membrane','Membrane stress, σm (non-pressure)',u.stress)+num('bending','Through-wall bending stress, σb',u.stress):(f.stress_form==='linear'?[0,1]:[0,1,2,3,4]).map(i=>num('c'+i,'σ'+i,u.stress)).join('')}${f.orientation==='circumferential'?num('moment','Net-section bending moment, Mx (positive opens the crack, 9E.1.2.5)',f.unit_system==='SI'?'N·mm':'lbf·in'):''}
    ${num('load_ratio','Through-wall load ratio, Lr (optional, 0–1.2)','')}${num('yield_strength','or yield strength for the computed Lr (9E.2.4)',u.stress)}
    <div class="wide"><label for="coa-load_ratio_source">Load-ratio basis (when Lr is entered)</label><input id="coa-load_ratio_source" data-coa="load_ratio_source" maxlength="2000" value="${esc(f.load_ratio_source)}"></div>
    <div><label for="coa-remote_from_discontinuity">9E.1.2.1 · crack away from structural discontinuities</label><select id="coa-remote_from_discontinuity" data-coa-select="remote_from_discontinuity"><option value="" ${f.remote_from_discontinuity===''?'selected':''}>Not declared</option><option value="yes" ${f.remote_from_discontinuity==='yes'?'selected':''}>Yes, remote from discontinuities</option><option value="no" ${f.remote_from_discontinuity==='no'?'selected':''}>No, near a discontinuity (stresses from a model of it)</option></select></div>
    <div><label for="coa-mean_properties">9E.1.2.2 · mean material properties for the expected condition</label><select id="coa-mean_properties" data-coa-select="mean_properties"><option value="" ${f.mean_properties===''?'selected':''}>Not declared</option><option value="yes" ${f.mean_properties==='yes'?'selected':''}>Yes, mean properties</option><option value="no" ${f.mean_properties==='no'?'selected':''}>No</option></select></div>
    <div class="wide"><label for="coa-residual_rotation">9E.1.2.4 · residual-stress crack-face rotation (engineer's evaluation, reference [8])</label><input id="coa-residual_rotation" data-coa="residual_rotation" maxlength="2000" value="${esc(f.residual_rotation)}"></div>
    <div class="wide"><label for="coa-source">Input source / notes</label><input id="coa-source" data-coa="source" maxlength="2000" value="${esc(f.source)}"></div></div>
    <div class="method-actions"><button type="button" id="coa-run" class="button primary">Calculate COA</button><button type="button" id="coa-from-assessment" class="button">Use assessment geometry and pressure</button></div>
    <p class="field-help">Lengths and stresses use the assessment unit system (${esc(u.length)}, ${esc(u.stress)}); COA is in ${esc(u.length)}². The surface-crack Lr on the Assessment tab is not a through-wall load ratio and is not copied; with a yield strength the through-wall Lr is computed from the Part 9 reference stress (RCTCL, RCTCC1/2 or RSTC). Every result records the 9E.1 scope and conditions.</p></div></div>
    <div class="column-stack"><div class="card" id="coa-result"><div class="card-head"><h2>Recorded COA result</h2><span class="chip">${r?'CALCULATED · ELASTIC'+(r.plasticity_factor!=null?' + γp':''):'NOT CALCULATED'}</span></div>${toolSummary('coa',r)}${r?`<div class="scroll-table"><table class="trace-table"><thead><tr><th>Surface</th><th>Table</th>${r.orientation==='circumferential'?'<th>H0</th><th>H1</th><th>H5</th>':'<th>Hp</th><th>H0</th><th>H1</th>'}<th>COA elastic (${esc(r.area_unit)})</th><th>COA γp (${esc(r.area_unit)})</th></tr></thead><tbody>${surface('inside',r.surfaces.inside)}${surface('outside',r.surfaces.outside)}</tbody></table></div><div class="source-note">λ = ${fmt(r.lambda,6)} · Ri/t used ${fmt(r.surfaces.inside.interpolation.ri_over_t_used,4)} (rows ${r.surfaces.inside.interpolation.rows.join(', ')})${r.plasticity_factor!=null?` · γp = ${fmt(r.plasticity_factor,6)} at Lr = ${fmt(r.load_ratio,4)}`:''}${r.load_ratio_basis?` · Lr from ${esc(r.load_ratio_basis.branch)}: σref = ${fmt(r.load_ratio_basis.sigma_ref,6)} ${esc(u.stress)}`:''} · Eqs. ${esc(r.equations.join(', '))}${r.stress_basis&&r.stress_basis.form!=='membrane_bending'?`<br>Stress distribution (${esc(r.stress_basis.form.replace('_','-'))}): σm = ${fmt(r.stress_basis.membrane,6)}, σb = ${fmt(r.stress_basis.bending,6)} ${esc(u.stress)}`:''}<br>${r.notes.map(esc).join('<br>')}<br>Dataset ${esc(r.dataset.id)} · ${esc(r.dataset.sha256.slice(0,12))}… · publication status ${esc(r.dataset.source.publication_status)}</div><div class="scroll-table"><table class="trace-table" id="coa-conditions"><thead><tr><th>Annex 9E condition</th><th>Status</th><th>Statement</th></tr></thead><tbody>${r.conditions.map(c=>`<tr data-coa-condition="${esc(c.clause)}"><td class="mono">${esc(c.clause)}</td><td>${esc(c.status.replace(/_/g,' '))}</td><td>${esc(c.statement)}</td></tr>`).join('')}</tbody></table></div>${toolSaveBar('coa')}`:'<div class="card-body plain-note">Enter the through-wall crack, loading and modulus, then calculate.</div>'}</div></div></div>`;
}
function bindCoa() {
  const f=coaForm();
  document.querySelectorAll('[data-coa]').forEach(el=>el.oninput=()=>{
    const key=el.dataset.coa;f[key]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;staleTool('coaResult');
  });
  document.querySelectorAll('[data-coa-select]').forEach(el=>el.onchange=()=>{f[el.dataset.coaSelect]=el.value;if(f.orientation!=='circumferential')f.moment=0;state.coaResult=null;render();});
  $('#coa-from-assessment').onclick=()=>{state.coaForm=null;state.coaResult=null;render();};
  $('#coa-run').onclick=()=>perform(async()=>{
    const body={...f};for(const k of ['membrane','bending','pressure'])if(body[k]==null)body[k]=0;
    const tri=v=>v==='yes'?true:v==='no'?false:null;body.remote_from_discontinuity=tri(f.remote_from_discontinuity);body.mean_properties=tri(f.mean_properties);
    for(const k of ['stress_form','c0','c1','c2','c3','c4'])delete body[k];
    if(f.stress_form!=='membrane_bending'){body.membrane=0;body.bending=0;body.stress_distribution={form:f.stress_form,coefficients:(f.stress_form==='linear'?[0,1]:[0,1,2,3,4]).map(i=>f['c'+i]??0)};}
    if(body.yield_strength==null)delete body.yield_strength;
    state.coaResult=await api('/api/crack-opening-area',{method:'POST',body:JSON.stringify(body)});
    render();status('Crack opening area calculated · leak-before-break not evaluated');
  });
}
function assessmentView() {return inputCheckCard()+assessmentViewCore()+nextStepsCard();}
function assessmentViewCore() {
  const u=units(), circ=altCrack(), polynomial=state.example.method==='KCSCLE2'&&!circ;
  return `${applicabilitySummary()}<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Assessment inputs</h2><label class="sr-only" for="units">Unit system</label><select id="units" class="unit-select"><option value="US" ${state.inputs.unit_system==='US'?'selected':''}>US customary</option><option value="SI" ${state.inputs.unit_system==='SI'?'selected':''}>SI units</option></select></div><form id="inputs-form" class="card-body">${state.relevance&&state.relevance.unused.length?`<p class="plain-note" id="relevance-note">${relevanceNote(state.relevance.unused.length)}</p>`:''}<section class="form-section"><h3 class="section-title"><span class="section-number">1</span>Component & flaw geometry</h3><div class="field-grid">${field('inside_radius',state.fillet?'Assessment inside radius, Ri (not used for a tee joint)':state.bar?'Assessment inside radius, Ri (not used for a bar)':state.nozzle?(state.nozzle.shell==='plate'?'Assessment inside radius, Ri (not used for a plate)':'Shell inside radius, Ri'):state.embedded?.component==='plate'?'Assessment inside radius, Ri (not used for a plate)':'Assessment inside radius, Ri',u.length,geometryFixed())}${field('thickness',state.bar?(state.bar.shape==='bolt'?'Bolt diameter at the thread root, D = 2Rth':'Bar diameter, D = 2Ro'):state.nozzle?'Shell thickness at the nozzle, t':'Assessment thickness, t',u.length,geometryFixed())}${field('depth',state.nozzle?'Corner crack radius, a (quarter circle)':state.embedded?'Crack half-height, a (embedded crack height 2a)':'Crack depth, a',u.length,geometryFixed())}${field('half_length',state.ring?'Crack half-length, c (unused · 360° crack at the ring)':state.bar?'Crack half-length, c (unused · bar or bolt)':state.nozzle?'Crack half-length, c (unused · quarter-circular corner crack)':state.crackLength==='infinite'||state.plate?.shape==='infinite'||state.embedded?.shape==='infinite'?'Crack half-length, c (unused · infinite length)':state.circumferential?.shape==='360'||state.sphere?.shape==='360'?'Crack half-length, c (unused · 360° crack)':'Crack half-length, c',u.length,geometryFixed())}</div>${cylinderLimitsNote()}<p class="field-help">${isFwj()?`Fillet-weld tee joint (KFWSCE1): the plate thickness t, crack depth a and half-length c are used; the inside radius is not. The weld geometry, stresses and restraint are set in Method & coefficients.`:isRng()?`Ring-stiffened cylinder (${rngMethod()}): Ri, t, the crack depth a and the internal pressure are used; c is not. The crack count, ring area and ring surface stresses are set in Method & coefficients.`:isBar()?`${state.bar.shape==='bolt'?'Bolt':'Round bar'} (${barMethod()}): the thickness is the diameter D and the crack depth a is used; the inside radius and c are not. The crack shape and the loading are set in Method & coefficients.`:isNoz()?`Nozzle corner crack (${nozMethod()}): the shell thickness t and the corner crack radius a are used${state.nozzle.shell==='plate'?'':', and the inside radius only for the Level 2 R/t check'}; c is not used. tn, dn and the corner stress are set in Method & coefficients.`:isEmb()?`Embedded crack in a ${state.embedded.component} (${state.embedded.shape==='infinite'?'infinite length':'elliptical'}): thickness t, the half-height a${state.embedded.shape==='infinite'?'':', the half-length c'}${state.embedded.component==='plate'?'':' and the inside radius'} are used. d1, stresses and the shape are set in Method & coefficients.`:isArb()?`Arbitrary-stress solution (${esc(arbMethod())}, 9B.14 weight function): thickness t, depth a${state.arbitrary.family.endsWith('semi')?' and half-length c':''}${state.arbitrary.family.startsWith('plate')?'':' and the inside radius'} are used; σ(x) is entered as points in Method & coefficients.`:isHole()?`Crack at a hole in a plate (${state.hole.shape.startsWith('tc')?'through-wall edge crack: c is the crack length from the hole edge; the depth is not used':state.hole.shape==='sc1'?'surface crack in the bore':'corner crack'}): thickness t and the crack size are used; the inside radius and pressure are not. The hole radius, half-width, biaxiality and stresses are set in Method & coefficients.`:isPlt()?`Flat plate (${state.plate.shape==='through_wall'?'through-wall':state.plate.shape==='infinite'?'infinite-length surface':'semi-elliptical surface'} crack): thickness t and the crack size are used; the inside radius is not. Shape, width W, stresses and restraint are set in Method & coefficients.`:isSph()?`Sphere crack (${state.sphere.shape==='through_wall'?'through-wall':state.sphere.shape==='360'?'360° '+esc(state.sphere.surface)+'-surface':'semi-elliptical '+esc(state.sphere.surface)+'-surface'}): Ri is the sphere inside radius; the tables follow the entered geometry. Shape, surface and stress form are set in Method & coefficients.`:circ?`Circumferential ${esc(state.circumferential.surface)}-surface crack (${state.circumferential.shape==='360'?'360°':'semi-elliptical'}): Tables ${state.circumferential.shape==='360'?'9B.11':'9B.14/9B.15'} follow the entered geometry. Shape, surface and axial loads are set in Method & coefficients.`:outsideReproduction()?'Outside-surface reproduction is limited to the original report geometry, including with manual A0/A1. General outside-surface coordinates and domains require verification.':'Select automatic tables or manual A0/A1 in Method & coefficients to calculate a different geometry. Automatic lookup follows its ratios; manual rows require matching geometry bindings. This published example is a longitudinal inside-surface cylinder flaw.'}</p>${characterizationView()}</section><section class="form-section"><h3 class="section-title"><span class="section-number">2</span>Loading conditions</h3><div class="field-grid">${field('pressure',isFwj()?'Pressure (not used for a tee joint)':isRng()?'Internal pressure, p (K = pMp√(πa))':isBar()?'Pressure (not used for a bar or bolt)':isNoz()?'Pressure (not used for a nozzle corner crack)':isEmb()?'Pressure (not used for an embedded crack)':isPlt()?'Pressure (not used for a plate)':isArb()?(state.arbitrary.family.startsWith('cyl_circ')?'Pressure (reference-stress σmc only; include crack-face pressure in σ(x))':'Pressure (not used: include crack-face pressure in σ(x))'):isHole()?'Pressure (not used for a crack at a hole)':isSph()?(state.sphere.loading==='pressure'?'Internal pressure':'Crack-face pressure (inside or through-wall crack)'):circ?(state.circumferential.loading==='polynomial'?'Pressure (crack face for an inside crack; σmc)':'Internal pressure'):outsideReproduction()?'Assessment pressure (context only)':polynomial?'Crack-face pressure':'Internal pressure',u.stress)}<p class="field-help" id="residual-summary">${residualSummaryText()} <button type="button" class="link-button" data-edit-material="residual_stress">Edit in Material &amp; stress</button></p></div>${polynomial?`<p class="field-help">${outsideReproduction()?'Reported primary polynomial substituted unchanged; physical coordinate origin unverified. Crack-face pressure pc = 0. Assessment pressure does not rescale these loads. Primary polynomial editing is unavailable pending coordinate verification.':'Primary stress σ(x) = Σ σi (x/t)ⁱ. Origin: inside surface. Imported coefficients remain independent of pressure.'}</p><div class="field-grid" style="margin-top:14px">${state.inputs.primary_stress.map((v,i)=>field(`stress_${i}`,`Polynomial coefficient, σ${i}`,u.stress,outsideReproduction(),v)).join('')}</div>${outsideReproduction()?'':primaryProfileView()}`:isFwj()?'<p class="field-help" id="circ-loading-note">Fillet-weld tee joint: the primary stress is the membrane and bending stress at the joint entered in Method & coefficients, with optional crack-face pressure. The cylinder hoop-stress polynomial and the pressure above are not used.</p>':isRng()?'<p class="field-help" id="circ-loading-note">Ring-stiffened cylinder: the primary load is the internal pressure above, applied through Table 9B.21 (crack-face pressure included in Mp). The ring surface stresses for the reference stress are set in Method & coefficients; the template\'s hoop polynomial is not used.</p>':isBar()?'<p class="field-help" id="circ-loading-note">Round bar or bolt: the membrane and outer-fibre bending stresses (or the axial force and moment) are entered in Method & coefficients. The cylinder hoop-stress polynomial and the pressure above are not used.</p>':isNoz()?'<p class="field-help" id="circ-loading-note">Nozzle corner crack: the primary stress is the membrane stress with the concentration factor or the cubic stress along the bisector entered in Method & coefficients, from a stress analysis of the uncracked nozzle. The cylinder hoop-stress polynomial and the pressure above are not used.</p>':isEmb()?'<p class="field-help" id="circ-loading-note">Embedded crack: the primary stress is the membrane and bending stress or the stress polynomial entered in Method & coefficients, in the x coordinate from the reference surface, with optional crack-face pressure. The cylinder hoop-stress polynomial and the pressure above are not used.</p>':isPlt()?'<p class="field-help" id="circ-loading-note">Flat plate: the primary stress is the membrane and bending stress or the stress polynomial entered in Method & coefficients, with optional crack-face pressure. The cylinder hoop-stress polynomial and the pressure above are not used.</p>':isSph()?'<p class="field-help" id="circ-loading-note">Sphere crack: the primary stress comes from pressure (Pm, Pb from Eqs. 9C.109/9C.110) or from the stress polynomial or membrane/bending stresses entered in Method & coefficients. The cylinder hoop-stress polynomial is not used.</p>':isArb()?'<p class="field-help" id="circ-loading-note">Arbitrary stress: σ(x) normal to the crack plane, from a stress analysis of the uncracked component, is entered as points (x/t, σ) in Method & coefficients and integrated through the 9B.14 weight function; residual and secondary profiles use the same weight function. The cylinder hoop-stress polynomial is not used.</p>':isHole()?'<p class="field-help" id="circ-loading-note">Crack at a hole in a plate: the membrane and bending stresses at the hole are strength-of-materials values for the uncracked plate (9B.4.x.2) entered in Method & coefficients; residual and secondary profiles enter through their membrane equivalents. The cylinder hoop-stress polynomial is not used.</p>':circ?'<p class="field-help" id="circ-loading-note">Circumferential crack: the axial stress normal to the crack plane comes from pressure and the net-section loads, or from the axial stress polynomial, entered in Method & coefficients. The cylinder hoop-stress polynomial is not used.</p>':'<p class="field-help">The pressure solution derives membrane stress from P·Ri/t. Full Eq. 9B.187 always includes P/2 bending. In example reproduction, automatic loading preserves the original-geometry simplification and includes P/2 elsewhere. Review the selected mode in Method & coefficients.</p>'}</section><section class="form-section"><h3 class="section-title"><span class="section-number">3</span>Material and assessment temperature</h3>${materialSummaryHtml()}<div class="field-grid">${field('temperature','Assessment temperature',u.temperature)}</div><p class="field-help">Temperature drives the selected KIC/KIR curve and the library properties. The material, its yield strength, the toughness method and the residual/secondary profiles are entered once, in Material &amp; stress.</p></section></form></div><div class="column-stack">${flawFigureCard()}${metrics()}${loadCasesCard()}${limitingFlawCard()}${annex9iCard()}${propertyResults()}${referenceChart()}${lbbResultCard()}${remainingLifeCard()}${componentResultCard()}</div></div>`;
}
function traceView() {
  if (!state.result) return '<div class="card empty-result">Run the calculation to inspect the current intermediate results.</div>';
  const r=state.result;
  return `<div class="trace-cards">${propertyResults()}${interactionTrace()}<div class="card"><div class="card-head"><h2>Intermediate calculations</h2><span class="chip">ENGINE ${r.engine_version}</span></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Quantity</th><th>Symbol</th><th>Value</th><th>Units</th><th>Source equation</th></tr></thead><tbody>${r.trace.map(row=>`<tr><td>${esc(row.name)}</td><td class="mono">${esc(row.symbol)}</td><td class="mono">${fmt(row.value,6)}</td><td>${esc(row.unit)}</td><td class="muted">${esc(row.reference)}</td></tr>`).join('')}</tbody></table></div><div class="trace-footer">Input and coefficient fingerprint: <span class="mono">${r.input_hash}</span></div></div><div class="card"><div class="card-head"><h2>Crack-front influence coefficients</h2><span class="chip amber">${state.result.coefficient_provenance?.mode==='table_9b'?'AUTOMATIC TABLE':state.result.coefficient_provenance?.mode==='manual'?'MANUAL COEFFICIENTS':'SOURCE GEOMETRY ONLY'}</span></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Position</th>${['G0','G1','G2','G3','G4','Kᴾ','K residual','K secondary','K secondary + residual'].map(v=>`<th>${v}</th>`).join('')}</tr></thead><tbody>${r.points.map(p=>`<tr><td>${p.position} (${p.angle}°)</td>${p.gi.map((g,i)=>`<td class="mono">${state.example.method==='KCSCLE1'&&!r.pressure_solution&&i>0?'n/a':fmt(g,5)}</td>`).join('')}<td class="mono">${fmt(p.kp,5)}</td><td class="mono">${fmt(p.k_residual,5)}</td><td class="mono">${fmt(p.k_secondary??0,5)}</td><td class="mono">${fmt(p.k_sr??p.k_residual,5)}</td></tr>`).join('')}</tbody></table></div><div class="source-note">K values in ${r.sif_unit}. ${esc(String(r.coefficient_source).replace(/\.\s*$/,''))}. ${r.pressure_solution?'Full Eq. 9B.187 uses G0–G4; crack-face pressure is included once.':'The example pressure approximation uses only G0 for primary loading.'}</div></div><div class="card"><div class="card-head"><h2>Calculation scope</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body"><p class="plain-note">${esc(state.example.notes)}</p><ul class="plain-note">${r.limitations.map(l=>`<li>${esc(l)}</li>`).join('')}</ul><p class="plain-note">${esc(r.reference_stress_basis||'Archived example reference-stress branch.')}</p><p class="plain-note">${esc(r.source)}</p></div></div></div>`;
}
function demethanizerCoverage() {
  const cases=state.catalog.demethanizer_cases;
  return `<div id="demethanizer-coverage" class="card" style="margin-top:20px"><div class="card-head"><h2>Demethanizer case coverage</h2><span class="chip amber">${cases.filter(c=>c.calculation_available).length} / ${cases.length} NUMERICAL CASES</span></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Case / component</th><th>Surface</th><th>PDF pages</th><th>Readiness</th></tr></thead><tbody>${cases.map(c=>`<tr data-coverage-case="${esc(c.id)}"><td><b>${esc(c.name)}</b><br>${esc(c.component)}</td><td>${esc(c.surface)}</td><td class="mono">${c.pdf_pages.join('–')}</td><td><b>${c.calculation_available?'Numerical reproduction':'Pending'}</b><br>${esc(c.note)}</td></tr>`).join('')}</tbody></table></div><p class="source-note">Coverage counts original-case numerical reproductions. Full Part 9 applicability, engineering acceptance and the report’s depth studies remain open.</p></div>`;
}
function coverageInventoryView() {
  const inventory=state.catalog.coverage;
  if(!inventory)return '';
  return `<div id="coverage-inventory" class="card" style="margin-top:20px"><div class="card-head"><h2>Part 9 / A–F coverage inventory</h2><span class="chip amber">${inventory.total} SOURCE ITEMS</span></div><div class="card-body"><p class="plain-note">The product target includes every in-scope procedure. This inventory lists source clauses, equations, tables, figures and solution identifiers across A–F. It is a delivery backlog; counting entries does not establish implementation or engineering acceptance. Equation-level mapping and independent inventory review remain open.</p><div class="scroll-table"><table><thead><tr><th>Area</th><th>Clauses</th><th>Equations</th><th>Tables / figures</th><th>Solution IDs</th><th>Implemented (pending review) / partial / mapping pending / not implemented</th></tr></thead><tbody>${Object.entries(inventory.summary).map(([area,row])=>{const st=row.statuses||{};return `<tr data-inventory-area="${area}"><th>${area}</th><td>${row.kinds.clause||0}</td><td>${row.kinds.equation||0}</td><td>${row.kinds.table||0} / ${row.kinds.figure||0}</td><td>${row.kinds.solution||0}</td><td class="mono">${st.implemented_pending_review||0} / ${st.partial||0} / ${st.mapping_pending||0} / ${st.not_implemented||0}</td></tr>`;}).join('')}</tbody></table></div><p class="plain-note">Annex coverage follows docs/ANNEX_COVERAGE_PLAN.md (owner decision of 19 October 2026); each covered item carries a coverage mode in the exported inventory.</p><p><a id="coverage-export" class="button" href="/api/coverage/export" download>Download complete coverage inventory JSON</a></p><details><summary>Named SIF and reference-stress solution inventory</summary><div class="scroll-table"><table><thead><tr><th>Solution / clause</th><th>Source description</th><th>Implementation / remaining work</th></tr></thead><tbody>${inventory.solutions.map(row=>`<tr data-solution="${esc(row.source_id)}"><th>${esc(row.source_id)}<small> · ${esc(row.parent_clause)} · PDF ${row.pdf_pages.join(', ')}</small></th><td>${esc(row.title)}</td><td>${esc(row.implementation_status.replaceAll('_',' '))}<br>${esc(row.remaining)}</td></tr>`).join('')}</tbody></table></div></details></div></div>`;
}
function libraryView() {
  return `<div class="library-grid"><div class="card"><div class="card-head"><h2>Standards and benchmarks</h2><small>the basis of the calculations</small></div><div class="reference-item"><span class="number-tag">GOVERNING STANDARD</span><h3>API 579-1/ASME FFS-1:2021, Part 9 and Annexes 9A–9F</h3><p>Crack-like flaw assessment: flaw characterization, Level 1 and Level 2 assessment, Level 3 methods, stress intensity factors (9B), reference stress (9C), residual stress (9D), crack opening areas (9E) and material properties and crack growth (9F). Each user of the results needs a licensed copy of the standard.</p></div><div class="reference-item"><span class="number-tag">WORKED EXAMPLES</span><h3>API 579-2/ASME PTB-14:2023, Part 9 examples</h3><p>Examples 9.5, 9.6 and 9.7 are reproduced as sample projects and serve as benchmarks of the cylinder, circumferential and reference-stress solutions.</p></div><div class="reference-item"><span class="number-tag">PLANT CASE STUDY</span><h3>Demethanizer column revalidation</h3><p>Eight crack-like flaws in a shell and a nozzle barrel with imported stress polynomials: the four inside-surface cases are reproduced from a blank start; the four outside-surface cases are reproductions of the source report only.</p></div></div><div class="column-stack" style="display:block"><div class="card"><div class="card-head"><h2>Annex A–F implementation coverage</h2></div>${state.catalog.annexes.map(a=>`<div class="annex-row"><span class="annex-tag">${a.id}</span><div><strong>${a.name}</strong><small>${a.status}</small></div></div>`).join('')}</div>${coverageInventoryView()}${demethanizerCoverage()}<div class="card" style="margin-top:20px"><div class="card-head"><h2>Before production use</h2><span class="chip amber">FIRM'S VERIFICATION</span></div><div class="card-body plain-note"><ol class="plain-list"><li>Confirm the edition and errata of API 579-1/ASME FFS-1 your firm applies; the calculations follow the 2021 edition.</li><li>Verify the engineering-basis entries marked <i>verify first</i> (possibly non-conservative), then the remaining entries, against your procedures.</li><li>Review the interpolation methods of the tabulated solutions (Table 9.3, Tables 9B.12/9B.13 and the other Annex 9B tables).</li><li>Run your own benchmark cases; the sample projects reproduce PTB-14 Examples 9.5–9.7 and the plant case study.</li></ol><p>Purchase the standard: <a href="https://www.asme.org/codes-standards/find-codes-standards/fitness-for-service" target="_blank" rel="noopener">ASME</a> · <a href="https://www.api.org/products-and-services/standards/purchase" target="_blank" rel="noopener">API</a>.</p></div></div></div></div>`;
}
function planView() {
  const rows=[
    ['Foundation and reference review','Local projects, versioned drafts and evidence, immutable runs, printable reports, run comparisons, manual coefficient providers, nine numerical FAD reproductions and bounded interpolation utility.','IMPLEMENTED · PARTIAL SOLVER'],
    ['Standard and numerical data','Map the 2021 clauses, ingest reviewed coefficient tables, record applicability domains, and verify all eight interpolation corners and unit conventions.','NEXT'],
    ['Complete first Level 2 assessment','Numerical FAD chain and reports are implemented with supplied properties and manual or original-example lookups. Selected KIC/KIR curves, the Example 9.5 weld branch and imported profiles are available. Finish source-domain checks and independent engineering validation.','IN PROGRESS'],
    ['Demethanizer acceptance suite','Reproduce all eight flaws, inside/outside stress coordinates, depth studies, material choices and per-step numerical targets. Resolve applicability near structural discontinuities.','MILESTONE 2'],
    ['Annex 9A–9F coverage','Expand the 9B/9C geometry families, 9D weld profiles, 9E crack opening area and 9F property methods. Release by declared and tested solution coverage.','MILESTONE 3'],
    ['Cloud production and further code modules','Add PostgreSQL, identity, organization access, review workflow, queued studies, reports, deployment and restore tests. Extend shared services to other FFS parts and ASME code families.','MILESTONE 4']
  ];
  return `<div class="card"><div class="card-head"><h2>Implementation sequence</h2><small>Detailed tasks and release gates in docs/IMPLEMENTATION_PLAN.md</small></div>${rows.map(([title,detail,stage],i)=>`<div class="plan-row"><div class="plan-index">${String(i).padStart(2,'0')}</div><div><h3>${title}</h3><p>${detail}</p></div><span class="chip ${i?'amber':''}">${stage}</span></div>`).join('')}</div>`;
}
function setMode(mode) {
  state.mode=mode;
  $('#home').hidden=mode!=='home';$('#development').hidden=mode!=='dev';$('#workspace-view').hidden=mode!=='workspace';
  $('#go-home').classList.toggle('active',mode==='home');$('#open-development').classList.toggle('active',mode==='dev');
  if(mode!=='workspace'){$('#breadcrumb').textContent=mode==='home'?'Home':'Verification & administration';}
}
// Flaw schematics for the current choices: the server draws them from the code-figure convention (backend/figures.py).
const flawFigures=new Map();
const figureDim=v=>Number.isFinite(v)&&v>0?v:null;
function flawFigureRequest(){
  const i=state.inputs,c=state.circumferential;
  if(state.fillet)return {method:'KFWSCE1',component:'fillet',inside_radius:figureDim(state.fillet.half_width),thickness:figureDim(i.thickness),depth:figureDim(i.depth),half_length:figureDim(i.half_length),nozzle_thickness:figureDim(state.fillet.weld_toe_radius),unit:i.unit_system==='SI'?'mm':'in'};
  if(state.ring)return {method:rngMethod(),component:'ring',inside_radius:figureDim(i.inside_radius),thickness:figureDim(i.thickness),depth:figureDim(i.depth),unit:i.unit_system==='SI'?'mm':'in'};
  if(state.bar)return {method:barMethod(),component:'bar',inside_radius:figureDim(i.thickness/2),depth:figureDim(i.depth),unit:i.unit_system==='SI'?'mm':'in'};
  const noz=state.nozzle;
  if(noz)return {method:nozMethod(),component:'nozzle',inside_radius:figureDim(noz.nozzle_diameter),nozzle_thickness:figureDim(noz.nozzle_thickness),thickness:figureDim(i.thickness),depth:figureDim(i.depth),unit:i.unit_system==='SI'?'mm':'in'};
  const emb=state.embedded;
  if(emb)return {method:embMethod(),component:'embedded',orientation:emb.orientation||'longitudinal',crack_length:emb.shape==='infinite'?'infinite':'finite',inside_radius:figureDim(emb.d1),thickness:figureDim(i.thickness),depth:figureDim(i.depth),half_length:emb.shape==='infinite'?null:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};
  const arb=state.arbitrary;
  if(arb)return {...ARB_FIGURE[arb.family],surface:arb.surface||'inside',inside_radius:arb.family.startsWith('plate')?figureDim(arb.half_width):figureDim(i.inside_radius),thickness:figureDim(i.thickness),depth:figureDim(i.depth),half_length:arb.family.endsWith('semi')?figureDim(i.half_length):null,unit:i.unit_system==='SI'?'mm':'in'};
  const hol=state.hole;
  if(hol){const tc=hol.shape.startsWith('tc');return {method:holeMethod(),component:'hole',crack_type:tc?'through_wall':'surface',inside_radius:figureDim(hol.hole_radius),thickness:figureDim(i.thickness),depth:tc?null:figureDim(i.depth),half_length:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};}
  const plt=state.plate;
  if(plt)return {method:pltMethod(),component:'plate',crack_type:plt.shape==='through_wall'?'through_wall':'surface',crack_length:plt.shape==='infinite'?'infinite':'finite',surface:'outside',inside_radius:plt.shape==='infinite'?null:figureDim(plt.half_width),thickness:figureDim(i.thickness),depth:plt.shape==='through_wall'?null:figureDim(i.depth),half_length:plt.shape==='infinite'?null:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};
  const sph=state.sphere;
  if(sph)return {method:sphMethod(),component:'sphere',crack_type:sph.shape==='through_wall'?'through_wall':'surface',crack_length:sph.shape==='360'?'infinite':'finite',surface:sph.shape==='through_wall'?'inside':sph.surface,inside_radius:figureDim(i.inside_radius),thickness:figureDim(i.thickness),depth:sph.shape==='through_wall'?null:figureDim(i.depth),half_length:sph.shape==='360'?null:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};
  if(c)return {method:circMethod(),orientation:'circumferential',crack_type:c.shape==='through_wall'?'through_wall':'surface',crack_length:c.shape==='360'?'infinite':'finite',surface:c.surface,inside_radius:figureDim(i.inside_radius),thickness:figureDim(i.thickness),depth:figureDim(i.depth),half_length:c.shape==='360'?null:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};
  return {method:state.example.method,crack_type:state.crackType==='through_wall'?'through_wall':'surface',crack_length:state.crackLength==='infinite'?'infinite':'finite',
    surface:state.example.surface==='outside'?'outside':'inside',inside_radius:figureDim(i.inside_radius),thickness:figureDim(i.thickness),depth:figureDim(i.depth),half_length:figureDim(i.half_length),unit:i.unit_system==='SI'?'mm':'in'};
}
function throughWallFigureRequest(){
  const f=throughWallForm(),circ=f.orientation==='circumferential';
  return {method:circ?(f.loading==='pressure'&&Number(f.moment)>0?'KCTCC2':'KCTCC1'):'KCSCLE2',crack_type:'through_wall',orientation:circ?'circumferential':'longitudinal',
    inside_radius:figureDim(f.inside_radius),thickness:figureDim(f.thickness),half_length:figureDim(f.half_length),unit:f.unit_system==='SI'?'mm':'in'};
}
function infiniteFigureRequest(){
  const f=state.infiniteForm||{},i=state.inputs;
  return {method:f.loading==='polynomial'?'KCSCLE2':'KCSCLE1',crack_length:'infinite',surface:f.surface==='outside'?'outside':'inside',
    inside_radius:figureDim(f.inside_radius??i.inside_radius),thickness:figureDim(f.thickness??i.thickness),depth:figureDim(f.depth??i.depth),unit:(f.unit_system||i.unit_system)==='SI'?'mm':'in'};
}
const FIGURE_SOURCES={'flaw-figure':flawFigureRequest,'tw-figure':throughWallFigureRequest,'inf-figure':infiniteFigureRequest};
function figureCard(id,title){
  const key=JSON.stringify(FIGURE_SOURCES[id]()),f=flawFigures.get(key);
  return `<div class="card figure-card" id="${id}-card"><div class="card-head"><h2>${esc(title)}</h2><span class="chip" data-figure-part="chip">${esc(f?f.solution+' / '+f.reference_solution:'API 579-1 · 9B')}</span></div><div class="flaw-schematic" id="${id}" data-state="${f?'ready':'loading'}">${f?f.svg:geometryDiagram()}</div><div class="schematic-caption"><span data-figure-part="caption">${esc(f?f.caption:'Loading the code-figure schematic for the selected crack…')}</span></div><div class="geometry-meta"><div><span>CONFIGURATION</span><b data-figure-part="description">${esc(f?f.description:'Cylinder')}</b></div><div><span>CODE FIGURE</span><b data-figure-part="figure">${esc(f?'Figure '+f.figure_figure+' · page '+f.figure_printed_page:'—')}</b></div><div><span>ASSESSMENT BASIS</span><b>Part 9 · 2021 · Level 2</b></div></div></div>`;
}
const flawFigureCard=()=>figureCard('flaw-figure','Flaw geometry');
const figureTimers={};
function loadFigure(id,delay=0){
  clearTimeout(figureTimers[id]);
  figureTimers[id]=setTimeout(async()=>{
    if(!$('#'+id))return;
    const body=FIGURE_SOURCES[id](),key=JSON.stringify(body);
    let f=flawFigures.get(key);
    if(!f){try{f=await api('/api/flaw-figure',{method:'POST',body:JSON.stringify(body)});flawFigures.set(key,f);}catch{const box=$('#'+id);if(box)box.dataset.state='error';return;}}
    const box=$('#'+id),card=$('#'+id+'-card');if(!box||JSON.stringify(FIGURE_SOURCES[id]())!==key)return;
    box.innerHTML=f.svg;box.dataset.state='ready';box.dataset.figure=f.figure_figure;box.dataset.solution=f.solution;
    const part=n=>card.querySelector(`[data-figure-part="${n}"]`);
    part('chip').textContent=f.solution+' / '+f.reference_solution;part('caption').textContent=f.caption;
    part('description').textContent=f.description;part('figure').textContent='Figure '+f.figure_figure+' · page '+f.figure_printed_page;
  },delay);
}
const loadFlawFigure=(delay=0)=>loadFigure('flaw-figure',delay);
function render() {
  state.navigationEpoch=(state.navigationEpoch||0)+1;                   // 0.99.62 (Codex R-86): a monotonic epoch; leaving and returning is still a move
  dropRenderedEntries();                                                // 0.99.65 (R-85): entries held only by controls do not survive the rebuild
  if(state.mode==='workspace'&&state.example&&!state.inputCheck)scheduleInputCheck();   // 0.99.70 (F2-3d): the first preview without waiting for an edit
  queueBannerRefresh();                                                 // 0.99.61: the notice follows navigation
  queueMicrotask(()=>{noteToolBaselines();if(typeof document!=='undefined'){if($('#review-card'))refreshReviewCard();if($('#comments-card'))refreshCommentsCard();if($('#library-card'))bindLibraryCard();if($('#toughness-helpers'))bindToughnessHelpers();if(document.querySelector('[data-linear-apply]'))bindLinearHelpers();if($('#load-cases-card'))bindLoadCases();if($('#limiting-flaw-card'))bindLimitingFlaw();if($('#annex-9i-card'))bindAnnex9i();if($('#solution-guide-card'))bindSolutionGuide();if(state.mode==='workspace'&&state.example){applyRelevanceDom();refreshRelevance();refreshInputCheck();}if($('#input-check'))bindInputCheck();if($('#journey'))bindJourney();if($('#sample-panel'))bindSamplePanel();if($('#next-steps'))bindNextSteps();if(state.scrollToResult&&$('#current-fad')){state.scrollToResult=false;$('#current-fad').scrollIntoView({block:'start'});}if($('#level3-card'))bindLevel3();if(document.querySelector('[data-lever]'))bindLevers();if(document.querySelector('[data-wps-apply]'))bindWpsApply();}});
  setMode(state.mode);
  if(state.mode==='home'){renderHome();syncControls();return;}
  if(state.mode==='dev'){renderDevelopment();syncControls();return;}
  if(state.tab!=='studies'&&state.savedOpenBusy)cancelSavedOpen();
  updateHeader();
  document.querySelectorAll('[data-tab]').forEach(b=>{const active=b.dataset.tab===state.tab;b.classList.toggle('active',active);b.setAttribute('aria-selected',String(active));});
  // 0.99.40 (U6 / IA-01): an assessment shows its own steps; the calculators fold behind Tools unless a tool is active or the user opens them
  {const show=state.showToolTabs||state.toolSession==='blank'||TOOL_TABS.includes(state.tab);
   const row=$('#tool-tabs');if(row)row.hidden=!show;
   const t=$('#tools-toggle');if(t){t.setAttribute('aria-expanded',String(show));t.textContent=show?'Hide tools ‹':'Tools ›';t.hidden=state.toolSession==='blank';}}
  $('#view').innerHTML=(journeyStrip()+samplePanel()+({assessment:assessmentView,applicability:applicabilityView,basis:basisView,toolruns:toolRunsView,method:methodView,properties:()=>propertiesView()+componentView(),level1:level1View,charpy:chView,estimation:teView,laws:glView,longitudinal:lcView,circumferential:circView,sphere:sphView,plate:plView,hole:phView,embedded:emView,nozzle:nzView,bar:brView,ring:rgView,fillet:fwView,weightfn:wfView,stressanalysis:saView,trace:traceView,compare:compareView,studies:studiesView,remaining:remainingLifeView,coa:coaView,growth:growthView,infinite:infiniteView,throughwall:throughWallView,lbb:lbbView,library:libraryView,plan:planView}[state.tab])());
  if (state.tab==='assessment') {bindForm();bindPrimaryProfile();loadFlawFigure();}
  if (state.tab==='applicability') bindApplicability();
  if (state.tab==='basis') bindBasis();
  if (state.tab==='method') bindMethod();
  if (state.tab==='remaining') bindRemainingLife();
  if (state.tab==='properties') {bindProperties();bindComponent();}
  if (state.tab==='compare') bindComparison();
  if (state.tab==='studies') bindStudies();
  if (state.tab==='toolruns') bindToolRuns();
  if (state.tab==='coa') bindCoa();
  if (state.tab==='growth') bindGrowth();
  if (state.tab==='infinite') {bindInfinite();loadFigure('inf-figure');}
  if (state.tab==='throughwall') {bindThroughWall();loadFigure('tw-figure');}
  if (state.tab==='lbb') bindLbb();
  if (state.tab==='level1') bindLevel1();
  if (state.tab==='charpy') bindCh();
  if (state.tab==='estimation') bindTe();
  if (state.tab==='laws') bindGl();
  if (state.tab==='longitudinal') bindLc();
  if (state.tab==='circumferential') bindCirc();
  if (state.tab==='sphere') bindSph();
  if (state.tab==='plate') bindPl();
  if (state.tab==='hole') bindPh();
  if (state.tab==='embedded') bindEm();
  if (state.tab==='nozzle') bindNz();
  if (state.tab==='bar') bindBr();
  if (state.tab==='ring') bindRg();
  if (state.tab==='fillet') bindFw();
  if (state.tab==='weightfn') bindWf();
  if (state.tab==='stressanalysis') bindSa();
  syncControls();
}
function invalidate() {
  state.growthResult=null;
  state.generation++;state.result=null;state.snapshot=null;state.screening=null;
  state.editGeneration=(state.editGeneration||0)+1;                    // 0.99.62 (Codex R-86): every assessment change, button-driven or typed, is an edit
  if(state.draft)state.dirty=true;
  updateHeader();status('Inputs changed · run required');
  if(state.pending){savePending();scheduleInputCheck();}else if(state.example)scheduleInputCheck();   // 0.99.70 (F2-3d): every editable assessment
  const screen=$('#screening-results');if(screen)screen.outerHTML=screeningResults();
  const summary=$('#applicability-summary');if(summary)summary.outerHTML=applicabilitySummary();
  const chart=$('#current-fad');if(chart)chart.outerHTML=referenceChart();
  const propertyResult=$('#property-results');if(propertyResult)propertyResult.outerHTML=propertyResults();
  const trace=$('#interaction-trace');if(trace)trace.outerHTML='<div id="interaction-trace" class="card empty-result">Inputs changed. Run again to update the interaction and FAD results.</div>';
  const coefficientTrace=$('#coefficient-lookup');if(coefficientTrace)coefficientTrace.remove();
}
function bindForm() {
  bindCharacterization();
  bindDesignation();
  $('#inputs-form').onsubmit=e=>{e.preventDefault();run();};
  $('#inputs-form').oninput=onAssessmentInput;
  bindEditMaterial();                                                                                 // 0.99.72
  bindUnitsAndRest();
}
// 0.99.72: one handler for every assessment input, wherever its form lives (the Assessment tab; the Material, Fracture toughness and
// Stress distributions cards of Material & stress).
function onAssessmentInput(e){
  {
    if(e.target.readOnly || !e.target.name)return;
    let value=e.target.value===''?null:Number(e.target.value);
    if(e.target.dataset.kfield!=null&&value!=null)value=Number(shiftDecimal(value,3));
    if(e.target.name.startsWith('stress_')){state.inputs.primary_stress[Number(e.target.name.slice(7))]=value;if(state.primaryProfile){state.primaryProfile=null;const b=$('#profile-basis');if(b)b.textContent='Coefficients edited by hand: the recorded build basis was cleared.';}}
    else{
      const previous=state.inputs[e.target.name];
      state.inputs[e.target.name]=value;
      if(e.target.name==='yield_strength')assessmentYieldChanged(value);                                 // 0.99.70 (Codex R-87): one transition for every path
    }
    invalidate();loadFlawFigure(250);
    if($('#cyl-limits'))$('#cyl-limits').outerHTML=cylinderLimitsNote();
    const resultsCard=$('.results-row')?.parentElement;
    if(resultsCard) resultsCard.outerHTML=metrics();
    const summary=$('#material-summary');if(summary)summary.outerHTML=materialSummaryHtml();                         // 0.99.72: the Assessment summary follows
    const rs=$('#residual-summary');if(rs)rs.innerHTML=`${residualSummaryText()} <button type="button" class="link-button" data-edit-material="residual_stress">Edit in Material &amp; stress</button>`;
    bindEditMaterial();
  }
}
// 0.99.72: the one place the material is entered: designation, the yield strength at the assessment temperature (the temperature itself is an
// assessment condition, on the Assessment tab), with the library beneath it, the toughness method next and the stress distributions after.
function materialCard(){
  const u=units(),i=state.inputs,editable=state.pending||(state.draft&&state.example?.generic);
  const name=state.basis.material||state.example.material||'';
  return `<div class="card" id="material-card"><div class="card-head"><h2>Material</h2><span class="chip">${state.materialReference?'LIBRARY · '+esc(state.materialReference.name).toUpperCase():'ENTERED'}</span></div><form class="card-body basis-form assessment-fields" id="material-form"><div class="field-grid">
    <div class="wide"><label for="material-designation">Material designation (recorded in the basis)</label>${editable?`<div class="input-wrap"><input id="material-designation" maxlength="160" value="${esc(state.basis.material||'')}" placeholder="e.g. SA-516 Grade 70" autocomplete="off"></div>`:`<div class="material" id="material-designation-fixed">${esc(name)}</div>`}</div>
    ${field('yield_strength','Yield strength at the assessment temperature',u.stress)}
    <div><span class="field-caption">Assessment temperature</span><p class="plain-note">${i.temperature!=null?`${fmt(i.temperature,2)} ${esc(u.temperature)}`:'<span class="muted">not entered</span>'} · an assessment condition, on the Assessment tab <button type="button" class="link-button" id="change-temperature">Change</button></p></div></div>
    <p class="field-help">Yield strength determines Lr and the plasticity correction. The Annex 9F specified minimum yield and the Annex 9D base-material yield take this value unless another is entered below. Applying a library material fills it at the assessment temperature.</p></form></div>`;
}
function bindDesignation(){if($('#material-designation'))$('#material-designation').oninput=e=>{state.basis.material=e.target.value;if(state.draft)state.dirty=true;updateHeader();savePending();const sm=$('#material-summary');if(sm)sm.outerHTML=materialSummaryHtml();bindEditMaterial();};}
function bindUnitsAndRest() {
  $('#units').onchange=e=>{
    if(state.sample&&e.target.value!==sampleById(state.sample)?.request.inputs.unit_system){detachSample();status('Sample guidance detached: its values are in the sample’s units (the entered values were converted)');}   // 0.99.37 (UI-002)
    const from=state.inputs.unit_system,converted=convertAssessmentUnits(state.inputs,state.material,state.profiles,e.target.value);
    state.inputs=converted.inputs;state.material=converted.material;state.profiles=converted.profiles;
    // 0.99.37 (UI-001, EDR-H76): the FAD tensile strength, the library material record, load cases, Method D, LBB and the primary profile basis.
    const extras=convertAssessmentExtras({fad:state.fad,materialReference:state.materialReference,loadCases:state.loadCases,tearing:state.tearing,
      lbbOptions:state.lbbOptions,primaryProfile:state.primaryProfile,profileBuilder:state.profileBuilder},from,e.target.value);   // 0.99.75 (R-89): the builder too
    const builderOpen=!!(state.profileBuilder&&(state.profileBuilder.result||state.profileBuilder.membrane_stress!=null||state.profileBuilder.bending_stress!=null||(state.profileBuilder.text||'').trim()));
    const prevBuilder=state.profileBuilder,prevBase=state.ownerBase&&state.ownerBase.profile;   // 0.99.76 (Codex R-90): the clean baseline, before the object is replaced
    for(const [k,v] of Object.entries(extras))state[k]=v;
    // 0.99.76 (Codex R-90): the converted builder is a new object, and a fresh baseline would record its edited entries as clean, so the
    // update notice forgot unapplied entries after a unit switch. The baseline converts with the builder: an edited builder stays listed,
    // an untouched one stays clean, and Apply or Close still clears it. Nothing is applied or saved to achieve this.
    if(prevBuilder&&state.profileBuilder&&prevBase&&prevBase.obj===prevBuilder){
      const fields=STAGED.profile.fields,was=JSON.parse(prevBase.snap),values=Object.fromEntries(fields.map((k,i)=>[k,was[i]]));
      setOwnerBaseline('profile',convertAssessmentExtras({profileBuilder:values},from,e.target.value).profileBuilder,state.profileBuilder);
    }
    if(builderOpen&&state.profileBuilder)state.profileBuilder.notice=`Entries converted to ${e.target.value==='SI'?'SI':'US customary'} units; fit the profile again before applying it.`;   // shown in the builder (a later status would hide it)
    if(state.fadCurve){
      const sf=e.target.value==='SI'?pressureFactor:1/pressureFactor;
      for(const key of ['modulus','tensile_strength'])if(state.fadCurve[key]!=null)state.fadCurve[key]*=sf;
      try{state.fadCurve.points_text=parseCurvePoints(state.fadCurve.points_text).map(([st,s])=>`${st}  ${s*sf}`).join('\n');}
      catch{state.fadCurve.points_text='';status('Method B stress–strain points could not be converted; re-enter them in the new units');}
    }
    for(const holder of [state.characterization,state.characterizationDraft]){
      if(!holder)continue;const f=e.target.value==='SI'?25.4:1/25.4,sf=e.target.value==='SI'?pressureFactor:1/pressureFactor;
      for(const k of ['measured_length','measured_depth'])if(holder[k]!=null)holder[k]*=f;
      for(const flaw of holder.flaw_group?.flaws||[])for(const k of ['plane_offset','start','length','depth','ligament'])if(flaw[k]!=null)flaw[k]*=f;
      for(const k of ['sigma1','sigma2'])if(holder[k]!=null)holder[k]*=sf;
    }
    state.characterizationPreview=null;state.multipleFlawResult=null;
    convertRemainingLife(e.target.value==='SI');
    if(state.fillet){const c=state.fillet,toSI=e.target.value==='SI',sf=0.006894757293168361,k=v=>v==null?v:toSI?v*sf:v/sf,l=v=>v==null?v:toSI?v*25.4:v/25.4;c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);c.crack_face_pressure=k(c.crack_face_pressure);c.half_width=l(c.half_width);c.weld_toe_radius=l(c.weld_toe_radius);c.attachment_length=l(c.attachment_length);}
    if(state.ring){const c=state.ring,toSI=e.target.value==='SI',sf=0.006894757293168361,k=v=>v==null?v:toSI?v*sf:v/sf;c.stress_id=k(c.stress_id);c.stress_od=k(c.stress_od);c.ring_area=c.ring_area==null?null:toSI?c.ring_area*645.16:c.ring_area/645.16;}
    if(state.bar){const c=state.bar,toSI=e.target.value==='SI',sf=0.006894757293168361,lbf=4.4482216152605,k=v=>v==null?v:toSI?v*sf:v/sf;c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);c.axial_force=c.axial_force==null?null:toSI?c.axial_force*lbf:c.axial_force/lbf;c.bending_moment=c.bending_moment==null?null:toSI?c.bending_moment*lbf*25.4:c.bending_moment/(lbf*25.4);}
    if(state.nozzle){const c=state.nozzle,toSI=e.target.value==='SI',sf=0.006894757293168361,k=v=>v==null?v:toSI?v*sf:v/sf,l=v=>v==null?v:toSI?v*25.4:v/25.4;c.stress=(c.stress||[]).map((v,n)=>v==null?v:toSI?v*sf/25.4**n:v/sf*25.4**n);c.nominal_stress=k(c.nominal_stress);c.crack_face_pressure=k(c.crack_face_pressure);c.reference_membrane_stress=k(c.reference_membrane_stress);c.nozzle_thickness=l(c.nozzle_thickness);c.nozzle_diameter=l(c.nozzle_diameter);}
    if(state.embedded){const c=state.embedded,toSI=e.target.value==='SI',k=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,l=v=>v==null?v:toSI?v*25.4:v/25.4;c.stress=(c.stress||[]).map(k);c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);c.crack_face_pressure=k(c.crack_face_pressure);c.d1=l(c.d1);c.half_width=l(c.half_width);}
    if(state.arbitrary){const c=state.arbitrary,toSI=e.target.value==='SI',k=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361;c.stress_points=c.stress_points.map(([x,v])=>[x,k(v)]);if(c.half_width!=null)c.half_width=toSI?c.half_width*25.4:c.half_width/25.4;}
    if(state.hole){const c=state.hole,toSI=e.target.value==='SI',k=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,l=v=>v==null?v:toSI?v*25.4:v/25.4;c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);c.crack_face_pressure=k(c.crack_face_pressure);c.hole_radius=l(c.hole_radius);c.half_width=l(c.half_width);}
    if(state.plate){const c=state.plate,toSI=e.target.value==='SI',k=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361;c.stress=(c.stress||[]).map(k);c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);c.crack_face_pressure=k(c.crack_face_pressure);if(c.half_width!=null)c.half_width=toSI?c.half_width*25.4:c.half_width/25.4;}
    if(state.sphere){const c=state.sphere,toSI=e.target.value==='SI',k=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361;c.stress=(c.stress||[]).map(k);c.membrane_stress=k(c.membrane_stress);c.bending_stress=k(c.bending_stress);if(Array.isArray(c.linear_stress))c.linear_stress=c.linear_stress.map(k);}   // 0.99.41 (R-56): the σ0/σ1 alias too
    if(state.circumferential){
      const c=state.circumferential,toSI=e.target.value==='SI',k=(v,f)=>v==null?v:toSI?v*f:v/f;
      c.axial_force=k(c.axial_force,4.4482216152605);for(const m of ['moment','moment_x','moment_y'])c[m]=k(c[m],112.9848290276167);
      c.axial_stress=(c.axial_stress||[]).map(v=>k(v,0.006894757293168361));
    }
    if(state.growthForm){
      // Custom growth constants follow the unit convention: in/cycle·(ksi√in)^-n ↔ mm/cycle·(MPa√m)^-n.
      const g=state.growthForm,toSI=e.target.value==='SI',kf=sifFactor*1000;
      if(g.c!=null&&g.n!=null)g.c=toSI?g.c*25.4/kf**g.n:g.c*kf**g.n/25.4;
      if(g.threshold!=null)g.threshold=toSI?g.threshold*kf:g.threshold/kf;
      if(g.annex)g.annex=convertGrowthLaw(g.annex,from,e.target.value);      // 0.99.41 (R-56): the nested 9F.5 law constants
    }
    if(state.component){const toSI=e.target.value==='SI',L=v=>v==null?v:toSI?v*25.4:v/25.4,S=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,T=v=>v==null?v:toSI?(v-32)*5/9:v*9/5+32,c=state.component,b=c.brittle_fracture;
      for(const k of ['thickness_nominal','loss','fca','supplemental_thickness'])c[k]=L(c[k]);c.allowable_stress=S(c.allowable_stress);
      if(b){for(const k of ['governing_thickness','weld_thickness'])b[k]=L(b[k]);for(const k of ['specified_yield','allowable_room','rating_pressure'])b[k]=S(b[k]);for(const k of ['cet','impact_test_temperature'])b[k]=T(b[k]);}}
    for(const flaw of state.multipleFlaws||[])for(const k of ['plane_offset','start','length','depth','ligament'])if(flaw[k]!=null)flaw[k]*=e.target.value==='SI'?25.4:1/25.4;
    // 0.99.24 (Codex R-35): Method C, Annex 9I and the monitoring sizing allowance follow the unit system (stress psi↔MPa, K psi√in↔MPa√m,
    // J in·lb/in²↔kJ/m², length in↔mm).
    {const toSI=e.target.value==='SI',S=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,K=v=>v==null?v:toSI?v*sifFactor:v/sifFactor,
      Jf=0.17512683535,Jc=v=>toSI?v*Jf:v/Jf,L=v=>v==null?v:toSI?v*25.4:v/25.4;
      if(state.methodC){const c=state.methodC;c.modulus=S(c.modulus);c.operating_stress=S(c.operating_stress);c.k_sr=K(c.k_sr);
        try{c.steps_text=String(c.steps_text||'').split(/\n/).map(l=>l.trim()).filter(Boolean).map(l=>{const [st,j]=l.split(/[\s,;]+/).map(Number);return `${S(st)}  ${Jc(j)}`;}).join('\n');}
        catch{c.steps_text='';status('Method C load steps could not be converted; re-enter them in the new units');}}
      if(state.annex9i){state.annex9i.primary_membrane=S(state.annex9i.primary_membrane);state.annex9i.primary_bending=S(state.annex9i.primary_bending);}
      const mp=state.basis?.monitoring_plan;if(mp&&mp.sizing_allowance!=null){mp.sizing_allowance=L(mp.sizing_allowance);savePending();}}
    const lmsd=state.applicability.declarations.discontinuity_distance;
    if(lmsd!=null&&Number.isFinite(lmsd))state.applicability.declarations.discontinuity_distance=e.target.value==='SI'?lmsd*25.4:lmsd/25.4;
    invalidate();render();
  };
}
async function run() {
  if(!state.example)return;
  await perform(async()=>{
    assertLoadCases();
    if(state.pending)await createPendingDraft();
    status('Checking applicability and calculating both crack-front positions…');
    state.result=null;state.snapshot=null;
    state.screening=await api('/api/applicability',{method:'POST',body:JSON.stringify(requestPayload())});
    if(!state.screening.calculation_allowed){state.tab='applicability';render();throw new Error('Applicability check not satisfied. Resolve the blocking checks before calculating.');}
    if(state.draft){
      if(state.dirty)await saveDraft();
      const record=await api(`/api/drafts/${state.draft.id}/runs`,{method:'POST',body:JSON.stringify({expected_revision:state.draft.revision})});
      state.result=record.result;state.snapshot=record;captureLookup();
      await refreshWorkspace();
      status(`Result saved · draft revision ${state.draft.revision} · FFS acceptance not evaluated`);
      // 0.94.0 (W6): the result is shown wherever Run was pressed.
      if(state.tab!=='assessment'){state.tab='assessment';state.scrollToResult=true;}
      state.journeyStep=null;
    }else{
      state.result=await api('/api/calculate',{method:'POST',body:JSON.stringify(requestPayload())});captureLookup();
      status('Calculation complete · partial result · not saved');
    }
    render();
  });
  // Also clears stale displayed results if calculation failed.
  render();
}
// 0.99.32: what the signed-in account may do in a project (the server re-checks every request); older rows carry no list.
function projectMay(p,need){return !p||!Array.isArray(p.may)||p.may.includes(need);}
function projectMenu(p) {
  const used=p.draft_count||p.run_count||p.study_count;
  const edit=projectMay(p,'edit'),read=projectMay(p,'read');
  return `<details class="project-menu"><summary aria-label="Actions for ${esc(p.name)}" title="Project actions">⋯</summary><div class="menu-panel" role="menu">${used&&read?`<a role="menuitem" class="menu-link" href="/api/projects/${encodeURIComponent(p.id)}/report" target="_blank" rel="noopener">Project report ↗</a><a role="menuitem" class="menu-link" href="/api/projects/${encodeURIComponent(p.id)}/report.pdf" target="_blank" rel="noopener">Project report PDF ↓</a>`:''}<button type="button" role="menuitem" data-project-action="members" data-project="${p.id}">Members &amp; access…</button>${edit?`<button type="button" role="menuitem" data-project-action="rename" data-project="${p.id}">Rename</button>${p.archived_at?`<button type="button" role="menuitem" data-project-action="restore" data-project="${p.id}">Restore</button>`:`<button type="button" role="menuitem" data-project-action="archive" data-project="${p.id}">Archive</button>`}<button type="button" role="menuitem" class="danger" data-project-action="delete" data-project="${p.id}" ${used?'data-has-records="true" title="Projects with saved drafts, runs or studies are archived instead of deleted"':''}>Delete…</button>`:''}</div></details>`;
}
function projectById(id) {return state.allProjects.find(p=>p.id===id)||state.projects.find(p=>p.id===id);}
function confirmAction({title,message,label,typed=null,danger=false,run}) {
  state.confirmAction={typed,run};
  $('#confirm-title').textContent=title;$('#confirm-message').textContent=message;$('#confirm-submit').textContent=label;
  $('#confirm-submit').classList.toggle('danger',danger);
  $('#confirm-typed').hidden=!typed;$('#confirm-input').value='';$('#confirm-input').required=!!typed;
  $('#confirm-dialog').showModal();
}
function bindProjectActions(root) {
  root.querySelectorAll('[data-project-action]').forEach(b=>b.onclick=event=>{
    event.preventDefault();b.closest('details')?.removeAttribute('open');
    const project=projectById(b.dataset.project);if(!project)return;
    const action=b.dataset.projectAction;
    if(action==='members')return perform(()=>openMembersDialog(project));
    if(action==='rename')return openProjectDialog(project);
    if(action==='archive')return confirmAction({title:`Archive “${project.name}”?`,label:'Archive project',
      message:`The project and its ${project.draft_count} draft(s), ${project.run_count} saved run(s) and ${project.study_count} saved stud(ies) are hidden from the workspace. Nothing is deleted; you can restore it from Home → Show archived projects.`,
      run:async()=>{await api(`/api/projects/${project.id}/archive`,{method:'POST'});await refreshWorkspace();status(`Project archived · ${project.name}`);}});
    if(action==='restore')return perform(async()=>{await api(`/api/projects/${project.id}/restore`,{method:'POST'});await refreshWorkspace();status(`Project restored · ${project.name}`);});
    if(action==='delete'){
      if(project.draft_count||project.run_count||project.study_count)
        return confirmAction({title:`“${project.name}” has saved engineering records`,label:'Archive instead',
          message:`It holds ${project.draft_count} draft(s), ${project.run_count} saved run(s) and ${project.study_count} saved stud(ies). Saved records are kept for traceability, so the project can be archived but not deleted.`,
          run:async()=>{await api(`/api/projects/${project.id}/archive`,{method:'POST'});await refreshWorkspace();status(`Project archived · ${project.name}`);}});
      return confirmAction({title:`Delete “${project.name}”?`,label:'Delete project',danger:true,typed:project.name,
        message:'This empty project will be removed permanently. The deletion is recorded in the workspace audit log.',
        run:async()=>{await api(`/api/projects/${project.id}`,{method:'DELETE'});await refreshWorkspace();status(`Project deleted · ${project.name}`);}});
    }
  });
}
// ---- project members and visibility (0.99.32, firm-access design §3)
const PROJECT_ROLE_LABELS={lead:'Lead',engineer:'Engineer',reviewer:'Reviewer',reader:'Reader'};
async function openMembersDialog(project) {
  const [access,users]=await Promise.all([api(`/api/projects/${project.id}/members`),api('/api/users').catch(()=>[])]);
  state.membersProject=project;renderMembersDialog(project,access,users);
  if(!$('#members-dialog').open)$('#members-dialog').showModal();
}
function renderMembersDialog(project,access,users) {
  const manage=access.may.includes('manage'),members=access.members,ids=new Set(members.map(m=>m.user_id));
  const candidates=(users||[]).filter(u=>!ids.has(u.id)&&!u.disabled_at);
  const roleSelect=(name,value,label)=>`<select name="${name}" aria-label="${esc(label)}" ${manage?'':'disabled'}>${access.roles.map(r=>`<option value="${r.code}" ${r.code===value?'selected':''} title="${esc(r.title)}">${PROJECT_ROLE_LABELS[r.code]}</option>`).join('')}</select>`;
  const change=h=>h.kind==='visibility'?`Visibility set to <b>${esc(h.visibility)}</b>`:h.project_role?`${esc(h.display_name)}: <b>${esc(PROJECT_ROLE_LABELS[h.project_role]||h.project_role)}</b>`:`${esc(h.display_name)}: membership ended`;
  $('#members-form').innerHTML=`<div class="eyebrow">PROJECT ACCESS</div><h2 id="members-title">${esc(project.name)}</h2>
    <p>${access.visibility==='restricted'?'<b>Restricted.</b> Only the members below see this project and its records; to everyone else it does not exist.':'<b>Visible to the firm.</b> Every account of this workspace reads and works in this project; members with the lead role manage its access.'} Account roles still decide who may review and accept.</p>
    <fieldset class="visibility-choice" ${manage?'':'disabled'}><legend>Visibility</legend>${access.visibilities.map(v=>`<label class="check-inline"><input type="radio" name="visibility" value="${v}" ${v===access.visibility?'checked':''}> ${v==='firm'?'Firm: every account':'Restricted: members only'}</label>`).join('')}</fieldset>
    <table class="trace-table members-table"><thead><tr><th>Member</th><th>Project role</th><th></th></tr></thead><tbody>${members.length?members.map(m=>`<tr data-member="${m.user_id}"><td>${esc(m.display_name)}<small class="muted"> ${esc(m.username||'')}${m.disabled?' · disabled':''}</small></td><td>${roleSelect('role-'+m.user_id,m.project_role,'Project role of '+m.display_name)}</td><td>${manage?`<button type="button" class="link-button" data-remove-member="${m.user_id}">Remove</button>`:''}</td></tr>`).join(''):'<tr><td colspan="3" class="muted">No named members.</td></tr>'}</tbody></table>
    ${manage?(users&&users.length?`<div class="member-add"><select id="member-add-user" aria-label="Account to add">${candidates.map(u=>`<option value="${u.id}">${esc(u.display_name)} (${esc(u.username)})</option>`).join('')}</select>${roleSelect('member-add-role','engineer','Project role for the new member')}<button type="button" class="button" id="member-add" ${candidates.length?'':'disabled'}>Add member</button></div>`:'<p class="plain-note">Project membership needs accounts; create them under Verification &amp; administration.</p>')+`<label for="members-reason">Reason for the change (recorded)</label><input id="members-reason" maxlength="500" autocomplete="off" placeholder="e.g. client confidentiality agreement">`:'<p class="plain-note">Only a project lead or an administrator changes the members and the visibility.</p>'}
    ${access.history.length?`<details class="members-history"><summary>Membership changes (${access.history.length})</summary><ul>${access.history.map(h=>`<li><span class="mono">${esc(h.at.slice(0,16).replace('T',' '))}</span> ${change(h)} <small class="muted">by ${esc(h.by||'')}${h.reason?' · '+esc(h.reason):''}</small></li>`).join('')}</ul></details>`:''}
    <p class="error-text" id="members-error" role="alert"></p>
    <div class="dialog-actions"><button type="button" class="button primary" id="members-close">Close</button></div>`;
  const reason=()=>($('#members-reason')?.value||'').trim();
  const run=async(task,done)=>{try{$('#members-error').textContent='';const next=await task();await refreshWorkspace();
    if(next&&next.visible===false){$('#members-dialog').close();status(`You are no longer a member of ${project.name}`);return;}
    renderMembersDialog(project,next||await api(`/api/projects/${project.id}/members`),users);status(done);}catch(e){$('#members-error').textContent=e.message;}};
  $('#members-close').onclick=()=>$('#members-dialog').close();
  if(!manage)return;
  $('#members-form').querySelectorAll('input[name=visibility]').forEach(input=>input.onchange=()=>run(()=>api(`/api/projects/${project.id}/visibility`,{method:'PUT',body:JSON.stringify({visibility:input.value,reason:reason()})}),`Project visibility · ${input.value}`));
  $('#members-form').querySelectorAll('select[name^="role-"]').forEach(select=>select.onchange=()=>run(()=>api(`/api/projects/${project.id}/members`,{method:'POST',body:JSON.stringify({user_id:select.name.slice(5),project_role:select.value,reason:reason()})}),'Project role changed'));
  $('#members-form').querySelectorAll('[data-remove-member]').forEach(b=>b.onclick=()=>run(()=>api(`/api/projects/${project.id}/members/${encodeURIComponent(b.dataset.removeMember)}`,{method:'DELETE'}),'Member removed'));
  if($('#member-add'))$('#member-add').onclick=()=>run(()=>api(`/api/projects/${project.id}/members`,{method:'POST',body:JSON.stringify({user_id:$('#member-add-user').value,project_role:$('#members-form [name="member-add-role"]').value,reason:reason()})}),'Member added');
}
function relativeDate(value) {
  if(!value)return '';
  const days=Math.floor((Date.now()-new Date(value).getTime())/864e5);
  return days<1?'today':days===1?'yesterday':days<30?`${days} days ago`:new Date(value).toLocaleDateString();
}
function renderHome() {
  if(state.homeView&&state.homeView!=='home'){renderHomeView(state.homeView);return;}
  const archived=state.allProjects.filter(p=>p.archived_at).length;
  if(!archived)state.showArchived=false;
  const projects=state.showArchived?state.allProjects:state.projects;
  const totals={projects:state.projects.length,drafts:state.drafts.filter(d=>state.projects.some(p=>p.id===d.project_id)).length,runs:state.runs.length,studies:state.projects.reduce((n,p)=>n+p.study_count,0)};
  const card=p=>{
    const drafts=state.drafts.filter(d=>d.project_id===p.id),runs=state.runs.filter(r=>r.project_id===p.id);
    return `<article class="project-card ${p.archived_at?'archived':''}" data-project-card="${p.id}"><header><div><h3>${esc(p.name)}</h3><p>${esc(p.description||'No description')}</p></div>${projectMenu(p)}</header>
      <div class="project-stats"><span><b>${p.draft_count}</b> drafts</span><span><b>${p.run_count}</b> saved runs</span><span><b>${p.study_count}</b> studies</span><span class="muted">Active ${esc(relativeDate(p.last_activity))}</span>${p.archived_at?'<span class="chip amber">ARCHIVED</span>':''}${p.visibility==='restricted'?`<span class="chip" title="Visible to its members only">RESTRICTED</span>`:''}${p.project_role?`<span class="chip" title="Your role in this project">${esc((PROJECT_ROLE_LABELS[p.project_role]||p.project_role).toUpperCase())}</span>`:''}${p.run_count||p.study_count?`<a class="button primary project-report-link" data-project-report="${p.id}" href="/api/projects/${encodeURIComponent(p.id)}/report" target="_blank" rel="noopener">Project report ↗</a>`:''}</div>
      ${drafts.length?`<div class="project-items"><span class="item-label">Assessments</span>${drafts.map(d=>`<button type="button" class="item-link" data-home-draft="${d.id}">${esc(d.title)}<small>revision ${d.revision}</small></button>`).join('')}</div>`:''}
      ${runs.length?`<div class="project-items"><span class="item-label">Latest runs</span>${runs.slice(0,3).map(r=>`<button type="button" class="item-link" data-home-run="${r.id}">${esc(r.name)}<small>${esc(relativeDate(r.created_at))}</small></button>`).join('')}</div>`:''}
      ${!drafts.length&&!runs.length?'<p class="plain-note">No assessments yet.</p>':''}${p.archived_at||!projectMay(p,'write')?'':`<div class="project-actions"><button type="button" class="button" data-new-assessment="${p.id}">+ New assessment</button></div>`}</article>`;
  };
  const recent=state.runs.slice(0,6);
  $('#home').innerHTML=(`<div class="home-hero"><div><div class="eyebrow">${esc(state.workspace.demo?'DEMO WORKSPACE':'WORKSPACE')}</div><h1>${esc(state.workspace.name||'Local workspace')}</h1><p class="subtitle">Crack-like flaw assessments to API 579-1/ASME FFS-1:2021 Part 9: stress intensity, reference stress, failure assessment diagram, fatigue growth and leak-before-break, with every source and assumption recorded.</p></div><div class="heading-actions"><button type="button" class="button" id="home-new-project">+ New project</button><button type="button" class="button primary" id="home-new-assessment">+ New assessment</button></div></div>
  <div class="status-strip"><span class="status-chip">API 579-1 Part 9</span><span>Level 2 crack-like flaw calculations to API 579-1/ASME FFS-1:2021 Part 9, with every source and assumption recorded. The fitness-for-service decision remains with the assessing engineer.</span><button type="button" class="link-button" data-open-development>Verification <span class="version">${versionLabel()}</span></button></div>
  ${tourDismissed()?'':`<div class="card getting-started" id="getting-started"><div class="card-head"><h2>Getting started</h2><button type="button" class="link-button" id="tour-dismiss">Got it, hide this</button></div><div class="card-body"><ol><li><b>New assessment</b>Choose the project, describe the flaw (component, crack, surface, loading) and pick the solution the guide offers. No example needed.</li><li><b>Enter what the solution needs</b>Only its inputs are shown; the list at the top says what is still missing and where.</li><li><b>Run, check applicability, save</b>⌘/Ctrl+Enter runs; the Applicability tab lists what must be declared; a saved run is recalculated by the server and can no longer be changed.</li><li><b>Report and review</b>Print the engineering report, compare runs, build parametric studies, and read the engineering basis under Verification &amp; administration.</li></ol></div></div>`}
  ${(()=>{const p=storedPending();return p&&!state.pending?`<div class="card resume-card" id="pending-card"><div class="card-body"><b>Unsaved new assessment:</b> ${esc(p.title||'Untitled')} <small>${esc(projectName(p.pending?.project_id)||'')} · kept in this browser since ${esc(new Date(p.saved_at).toLocaleString())}</small><div class="method-actions"><button type="button" class="button primary" id="resume-pending">Resume</button><button type="button" class="link-button" id="discard-pending">Discard</button></div></div></div>`:'';})()}
  <div class="home-metrics">${[['Projects',totals.projects],['Assessments',totals.drafts],['Saved runs',totals.runs],['Saved studies',totals.studies]].map(([l,v])=>`<div><span>${l}</span><b>${v}</b></div>`).join('')}</div>
  <form class="card finder-card" id="home-finder"><div class="card-body"><label for="home-finder-query"><b>Find the right assessment</b> <small class="muted">Describe the flaw and what you need, or enter a solution code or a clause.</small></label><div class="finder-search"><input id="home-finder-query" type="search" maxlength="500" placeholder="e.g. circumferential crack at a girth weld, remaining life · KCSCLE1 · 9.5.2" autocomplete="off"><button type="submit" class="button primary" id="home-finder-go">Find</button></div></div></form>
  <div class="home-grid"><section><div class="section-head"><h2>Projects</h2>${archived?`<label class="inline-check"><input type="checkbox" id="show-archived" ${state.showArchived?'checked':''}> Show archived (${archived})</label>`:''}</div>
    ${projects.length?`<div class="project-cards">${projects.map(card).join('')}</div>`:`<div class="card empty-result" id="home-empty"><h3>Start with a project</h3><p>Projects group the assessments, saved runs and studies for one piece of equipment or one study. Create one, or practise on a worked sample in Learn.</p><button type="button" class="button primary" id="home-empty-project">+ New project</button></div>`}</section>
    <aside class="column-stack">${templatesCard()}<div class="card"><div class="card-head"><h2>Recent runs</h2><small>${state.runs.length} saved</small></div>${recent.length?`<div class="recent-list">${recent.map(r=>`<button type="button" class="recent-run" data-home-run="${r.id}"><span>${esc(r.name)}<small>${esc(projectName(r.project_id)||'No project')} · ${esc(new Date(r.created_at).toLocaleString())}</small></span><span aria-hidden="true">›</span></button>`).join('')}</div>`:'<div class="card-body plain-note">Saved runs appear here.</div>'}</div>
    <div class="card" id="home-destinations"><div class="card-head"><h2>Learn, reference and tools</h2></div><div class="recent-list">
      <button type="button" class="recent-run" data-home-view="learn"><span>Learn<small>${(state.journey?.samples||[]).length} worked samples, grouped and searchable — practise a complete assessment</small></span><span aria-hidden="true">›</span></button>
      <button type="button" class="recent-run" data-home-view="reference"><span>Reference<small>${state.catalog.examples.length} exact source reproductions with their fixed basis (PTB-14, Demethanizer report)</small></span><span aria-hidden="true">›</span></button>
      <button type="button" class="recent-run" data-home-view="tools"><span>Tools<small>${TOOL_TABS.length} standalone calculators outside an assessment</small></span><span aria-hidden="true">›</span></button></div></div></aside></div>`);
  $('#home-new-project').onclick=()=>openProjectDialog();
  $('#home-new-assessment').onclick=()=>openStartDialog();
  $('#home-finder').onsubmit=e=>{e.preventDefault();openFinder($('#home-finder-query').value);};
  $('#home').querySelectorAll('[data-sample]').forEach(b=>b.onclick=()=>startSample(b.dataset.sample));
  bindTemplatesCard($('#home'));
  $('#home').querySelectorAll('[data-new-assessment]').forEach(b=>b.onclick=()=>openStartDialog(b.dataset.newAssessment));
  if($('#resume-pending'))$('#resume-pending').onclick=()=>resumePending();
  if($('#discard-pending'))$('#discard-pending').onclick=()=>{if(window.confirm('Discard the unsaved new assessment kept in this browser?')){clearPending();renderHome();}};
  if($('#home-empty-project'))$('#home-empty-project').onclick=()=>openProjectDialog();
  $('#home').querySelectorAll('[data-home-view]').forEach(b=>b.onclick=()=>openHomeView(b.dataset.homeView));
  if($('#show-archived'))$('#show-archived').onchange=e=>{state.showArchived=e.target.checked;renderHome();};
  $('#home').querySelectorAll('[data-home-draft]').forEach(b=>b.onclick=()=>openDraft(b.dataset.homeDraft));
  $('#home').querySelectorAll('[data-home-run]').forEach(b=>b.onclick=()=>openSnapshot(b.dataset.homeRun));
  $('#home').querySelectorAll('[data-open-development]').forEach(b=>b.onclick=()=>openDevelopment());
  if($('#tour-dismiss'))$('#tour-dismiss').onclick=()=>{try{localStorage.setItem('ffs-tour-dismissed','1');}catch(e){}render();};
  bindProjectActions($('#home'));
}
async function openDevelopment() {
  if(state.busy)return;
  if(state.mode==='workspace'&&!mayLeave())return;
  state.mode='dev';setMode('dev');
  if(!state.dev){$('#development').innerHTML='<div class="card empty-result">Loading build and verification records…</div>';await perform(async()=>{state.dev=await api('/api/development');});}
  render();
}
// 0.96.0 (EDR-H33): verification for the engineers who rely on the results, administration for the workspace; internal development
// tracking (release notes, project tracker) is not part of the product.
const DEV_TABS=[['overview','Verification'],['decisions','Engineering basis'],['verification','Release checks'],['library','Standard coverage'],['policy','Policy & checklist'],['materials','Materials library'],['accounts','Accounts'],['audit','Audit log']];
const AUDIT_LABEL={project_created:'Project created',project_updated:'Project updated',project_archived:'Project archived',project_restored:'Project restored',project_deleted:'Project deleted',draft_created:'Draft created',draft_updated:'Draft saved',run_saved:'Run saved',tool_run_saved:'Tool run saved',study_saved:'Study saved',review_added:'Review recorded',comment_added:'Comment added',login:'Signed in',logout:'Signed out',login_failed:'Sign-in failed',login_throttled:'Sign-in refused (too many attempts)',user_created:'Account created',user_disabled:'Account disabled',password_changed:'Password changed'};
async function loadAudit(){try{state.audit=await api('/api/audit?limit=200');}catch(e){state.audit={items:[],total:0,error:e.message};}if(state.mode==='dev'&&state.devTab==='audit')renderDevelopment();}
async function loadUsers(){try{state.users=await api('/api/users');}catch(e){state.users=[];}if(state.mode==='dev'&&state.devTab==='accounts')renderDevelopment();}
function auditView(){
  if(!state.audit){loadAudit();return '<div class="card empty-result">Loading the audit log…</div>';}
  const a=state.audit,rows=a.items.map(e=>`<tr><td class="mono">${esc(String(e.at).slice(0,19).replace('T',' '))}</td><td>${esc(e.actor)}</td><td>${esc(AUDIT_LABEL[e.action]||e.action)}</td><td>${e.record_type?`${esc(e.record_type)} <span class="mono">${esc(String(e.record_id||'').slice(0,8))}</span>`:''}${Object.entries(e.detail||{}).filter(([,v])=>v!==null&&v!==undefined&&v!=='').map(([k,v])=>` · ${esc(k)}: ${esc(String(v))}`).join('')}</td></tr>`).join('');
  return `<div class="card" id="dev-audit"><div class="card-head"><h2>Audit log</h2><small>${a.total} entries · newest first · append-only</small></div><div class="card-body plain-note">Every change to this workspace — saves, reviews, comments, projects, drafts, sign-ins and account changes — with who made it. Changes made before the first account exist are recorded as "open workspace". The log cannot be edited or deleted.</div>
    <div class="scroll-table"><table class="trace-table audit-table"><thead><tr><th>When (UTC)</th><th>Who</th><th>What</th><th>Record</th></tr></thead><tbody>${rows||'<tr><td colspan="4" class="muted">No entries yet.</td></tr>'}</tbody></table></div></div>`;
}
function accountsView(){
  if(!state.users){loadUsers();return '<div class="card empty-result">Loading accounts…</div>';}
  const me=state.session&&state.session.user,approver=!!(me&&(me.roles||String(me.role).split(',')).includes('administrator'));
  const rows=state.users.map(u=>`<tr class="${u.disabled_at?'muted':''}"><td><b>${esc(u.display_name)}</b><br><span class="mono">${esc(u.username)}</span></td><td>${esc(u.role)}</td><td>${esc(String(u.created_at).slice(0,10))}</td><td>${u.disabled_at?`Disabled ${esc(String(u.disabled_at).slice(0,10))}`:'Active'}</td><td>${approver&&!u.disabled_at&&u.id!==me.id?`<button type="button" class="link-button" data-disable-user="${esc(u.id)}">Disable</button>`:''}</td></tr>`).join('');
  const create=approver?`<h3 class="section-title">Create an account</h3><div class="field-grid basis-form">
      <div><label for="new-username">Username</label><input id="new-username" maxlength="40" autocomplete="off"></div><div><label for="new-display">Display name</label><input id="new-display" maxlength="120"></div>
      <div><label for="new-role">Role</label><select id="new-role"><option value="author">author</option><option value="reviewer">reviewer</option><option value="approver">approver</option><option value="administrator">administrator</option><option value="approver,administrator">approver + administrator</option></select></div>
      <div><label for="new-password">Password (8 or more)</label><input id="new-password" type="password" autocomplete="new-password" maxlength="200"></div>
      <div class="wide method-actions"><button type="button" class="button primary" id="new-user-submit">Create account</button><span id="new-user-error" class="field-help"></span></div></div>`:'';
  const own=me?`<h3 class="section-title">Change your password</h3><div class="field-grid basis-form"><div><label for="pw-current">Current password</label><input id="pw-current" type="password" autocomplete="current-password" maxlength="200"></div><div><label for="pw-new">New password (8 or more)</label><input id="pw-new" type="password" autocomplete="new-password" maxlength="200"></div><div class="wide method-actions"><button type="button" class="button" id="pw-submit">Change password</button><span id="pw-error" class="field-help"></span></div></div>`:'';
  const note=state.users.length?`${state.users.length} account${state.users.length===1?'':'s'}. Roles: an author saves and submits; a reviewer also reviews or returns; only an approver accepts and issues a record; an administrator manages accounts and the policy and has no engineering review authority (an account may hold approver and administrator).`:'No accounts: the workspace is open and changes are recorded as "open workspace". Create the first account from the sidebar; it holds the administrator role.';
  return `<div class="card" id="dev-accounts"><div class="card-head"><h2>Accounts</h2><small>local, this workspace file only</small></div><div class="card-body"><p class="plain-note">${note}</p>
    ${state.users.length?`<div class="scroll-table"><table class="trace-table"><thead><tr><th>Account</th><th>Role</th><th>Created</th><th>Status</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>`:''}${create}${own}</div></div>`;
}
const POLICY_LABEL={residual_at_welds:['Residual stress at welds',{any:'any input',sourced_or_annex_9d:'Annex 9D distribution or a sourced value'}],toughness:['Toughness',{any:'any input',annex_9f_or_sourced:'Annex 9F route or sourced data'}],cutoff_basis:['Lr cut-off',{any:'any basis',figure_9_19_only:'Figure 9.19 note 2 class only'}],save_with_open_flags:['Saving a run with open review flags',{allow:'allowed',block:'refused'}],accept_with_open_comments:['Accepting a record with open comment threads',{allow:'allowed',block:'refused'}],print_unaccepted:['Printing an unaccepted report',{mark:'printed with a mark',block:'refused until accepted'}],review_independence:['Review independence',{author_approver:'the account that saved a record cannot review or accept it',author_checker_approver:'a third account reviews before an approver who did not save the record accepts',none:'not required (single-engineer workspace); a review by the author is recorded as such'}]};
async function loadPolicy(){try{state.policy=await api('/api/policy');}catch(e){state.policy={error:e.message};}if(state.mode==='dev'&&state.devTab==='policy')renderDevelopment();}
function policyView(){
  if(!state.policy){loadPolicy();return '<div class="card empty-result">Loading the workspace policy…</div>';}
  const p=state.policy,me=state.session&&state.session.user,mayEdit=me?(me.roles||String(me.role).split(',')).includes('administrator'):state.session.mode!=='accounts';
  const d=state.policyDraft||(state.policyDraft={...p.policy,required_basis_fields:[...(p.policy.required_basis_fields||[])],procedure_steps:clone(p.policy.procedure_steps||[])});
  const fieldTitle={equipment_tag:'Equipment tag',component:'Component',material:'Material',author:'Author',purpose:'Purpose',load_source:'Load evidence',material_source:'Material evidence',inspection_source:'Inspection evidence'};
  const rows=Object.entries(POLICY_LABEL).map(([k,[label,values]])=>`<tr><th>${esc(label)}</th><td>${mayEdit?`<select data-policy="${k}">${p.options[k].map(v=>`<option value="${v}" ${d[k]===v?'selected':''}>${esc(values[v]||v)}</option>`).join('')}</select>`:esc(values[p.policy[k]]||p.policy[k])}</td></tr>`).join('');
  const fields=`<tr><th>Required evidence on the basis</th><td>${p.basis_fields.map(f=>mayEdit?`<label class="check-inline"><input type="checkbox" data-policy-field="${f}" ${d.required_basis_fields.includes(f)?'checked':''}> ${esc(fieldTitle[f]||f)}</label>`:(p.policy.required_basis_fields.includes(f)?`<span class="chip">${esc(fieldTitle[f]||f)}</span> `:'')).join(' ')||'<span class="muted">none</span>'}</td></tr>`;
  const signin=`<tr><th>Sign-in required for every change</th><td>${mayEdit?`<label class="check-inline"><input type="checkbox" data-policy="require_sign_in" ${d.require_sign_in?'checked':''}> required even before the first account exists</label>`:(p.policy.require_sign_in?'Yes':'No — an open workspace is allowed until the first account exists')}</td></tr>`;
  return `<div class="card" id="dev-policy"><div class="card-head"><h2>Workspace policy</h2><span class="chip ${p.source==='default'?'amber':''}">${p.source==='default'?'DEFAULT':'REVISION '+p.sequence}</span></div><div class="card-body">
    <p class="plain-note">${p.source==='default'?'No policy has been set: nothing is required, records with open flags save and print with marks. ':`In force since ${esc(String(p.created_at).slice(0,16).replace('T',' '))} UTC, set by ${esc(p.created_by||'')}. ${p.revisions} revision${p.revisions===1?'':'s'}, kept as an append-only history. `}Policy results appear on the Basis and Applicability tabs before a save and in every engineering report; a refused save or acceptance names the rule.${mayEdit?'':' Only an approver changes the policy.'}</p>
    <div class="scroll-table basis-form"><table class="trace-table policy-table"><tbody><tr><th>Policy name</th><td>${mayEdit?`<input id="policy-name" maxlength="120" value="${esc(d.name)}">`:esc(p.policy.name)}</td></tr>${fields}${rows}${signin}${procedureEditor(d,mayEdit)}<tr><th>Notes</th><td>${mayEdit?`<textarea id="policy-notes" rows="2" maxlength="4000">${esc(d.notes||'')}</textarea>`:esc(p.policy.notes||'—')}</td></tr></tbody></table></div>
    ${mayEdit?`<div class="method-actions"><button type="button" class="button primary" id="policy-save">Save as revision ${p.sequence+1}</button><button type="button" class="button" id="policy-demo">Load the recommended policy</button><span id="policy-error" class="field-help"></span></div>`:''}</div></div>`;
}
const PROCEDURE_FIELDS=[['inspection_source','Inspection and flaw sizing evidence'],['material_source','Material / toughness evidence'],['load_source','Loading evidence'],['purpose','Assessment purpose'],['applicability_notes','Applicability checks and open questions'],['material','Material designation'],['equipment_tag','Equipment tag'],['component','Component description'],['author','Prepared by']];
function procedureEditor(d,mayEdit){
  const steps=d.procedure_steps||[];
  const row=s=>`<li><b>${esc(s.title)}</b> <small>${s.kind==='basis_field'?'requires '+esc((PROCEDURE_FIELDS.find(f=>f[0]===s.basis_field)||[0,s.basis_field])[1]):'a confirmation'} · ${s.gate==='accept'?'before acceptance':'before saving'}</small>${s.detail?`<br><small>${esc(s.detail)}</small>`:''}${mayEdit?` <button type="button" class="link-button" data-proc-remove="${esc(s.id)}">remove</button>`:''}</li>`;
  return `<tr><th>Company checklist<br><small class="muted">steps shown on every assessment</small></th><td>${steps.length?`<ul class="procedure-list compact">${steps.map(row).join('')}</ul>`:'<span class="muted">none</span>'}
    ${mayEdit?`<div class="procedure-add field-grid"><div class="wide"><label for="proc-title">New step</label><input id="proc-title" maxlength="120" placeholder="e.g. Material certificate checked"></div>
      <div><label for="proc-kind">Satisfied by</label><select id="proc-kind"><option value="confirm">A confirmation (who and when are recorded)</option><option value="basis_field">A basis field being recorded</option></select></div>
      <div><label for="proc-field">Basis field</label><select id="proc-field">${PROCEDURE_FIELDS.map(([k,l])=>`<option value="${k}">${esc(l)}</option>`).join('')}</select></div>
      <div><label for="proc-gate">Required</label><select id="proc-gate"><option value="save">Before saving a run</option><option value="accept">Before acceptance</option></select></div>
      <div class="wide"><label for="proc-detail">Guidance for the engineer (optional)</label><input id="proc-detail" maxlength="2000"></div>
      <div><button type="button" class="button" id="proc-add">Add step</button></div></div>`:''}</td></tr>`;
}
function bindPolicyActions(){
  const d=state.policyDraft;if(!d)return;
  if($('#proc-add'))$('#proc-add').onclick=()=>{
    const title=$('#proc-title').value.trim();if(!title){$('#proc-title').focus();return;}
    let id=title.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,36)||'step';const base=id;let n=2;while((d.procedure_steps||[]).some(x=>x.id===id))id=`${base}-${n++}`;
    const kind=$('#proc-kind').value;
    d.procedure_steps=[...(d.procedure_steps||[]),{id,title,detail:$('#proc-detail').value.trim(),kind,...(kind==='basis_field'?{basis_field:$('#proc-field').value}:{}),gate:$('#proc-gate').value}];
    renderDevelopment();
  };
  document.querySelectorAll('[data-proc-remove]').forEach(b=>b.onclick=()=>{d.procedure_steps=(d.procedure_steps||[]).filter(x=>x.id!==b.dataset.procRemove);renderDevelopment();});
  document.querySelectorAll('select[data-policy]').forEach(el=>el.onchange=()=>{d[el.dataset.policy]=el.value;});
  const rs=document.querySelector('input[data-policy="require_sign_in"]');if(rs)rs.onchange=()=>{d.require_sign_in=rs.checked;};
  document.querySelectorAll('[data-policy-field]').forEach(el=>el.onchange=()=>{const f=el.dataset.policyField;d.required_basis_fields=el.checked?[...new Set([...d.required_basis_fields,f])]:d.required_basis_fields.filter(x=>x!==f);});
  if($('#policy-name'))$('#policy-name').oninput=e=>{d.name=e.target.value;};if($('#policy-notes'))$('#policy-notes').oninput=e=>{d.notes=e.target.value;};
  if($('#policy-demo'))$('#policy-demo').onclick=()=>{state.policyDraft={name:'Recommended: every STEP input with a recorded basis',required_basis_fields:['load_source','material_source','inspection_source'],residual_at_welds:'sourced_or_annex_9d',toughness:'annex_9f_or_sourced',cutoff_basis:'figure_9_19_only',save_with_open_flags:'block',accept_with_open_comments:'block',print_unaccepted:'mark',review_independence:'author_approver',require_sign_in:true,notes:'Every saved record carries a recorded basis for each STEP input.'};renderDevelopment();};
  if($('#policy-save'))$('#policy-save').onclick=async()=>{try{await api('/api/policy',{method:'PUT',body:JSON.stringify(d)});state.policy=null;state.policyDraft=null;state.policyChecks=null;status('Policy saved');await refreshWorkspace();await loadPolicy();renderDevelopment();}catch(e){$('#policy-error').textContent=e.message;}};
}
function materialsView(){
  const L=state.library;if(!L){loadLibrary();return '<div class="card empty-result">Loading the materials library…</div>';}
  const d=state.libraryDraft||(state.libraryDraft=libraryDefaults());                                // 0.99.65: the same defaults the update notice compares with
  const groups=(L.groups&&L.groups.groups)||[];const m=d.material,w=d.procedure;
  const inp=(id,label,value,attrs='')=>`<div><label for="${id}">${esc(label)}</label><input id="${id}" value="${esc(value??'')}" ${attrs}></div>`;
  const matRows=(L.materials||[]).map(x=>`<tr><td><b>${esc(x.name)}</b><br><small>${esc(x.specification||'')}${x.product_form?' · '+esc(x.product_form):''}</small></td><td>${x.material_group?esc((groups.find(g=>g.key===x.material_group)||{}).material||x.material_group):'<span class="muted">specification minimums only</span>'}<br><small>Figure 9.19 class: ${esc(x.material_class)}</small></td><td>${x.yield_rt?fmt(x.yield_rt,0):'—'} / ${x.tensile_rt?fmt(x.tensile_rt,0):'—'} ${esc(x.unit_system==='US'?'psi':'MPa')}${x.modulus?`<br><small>E ${fmt(x.modulus,0)}</small>`:''}</td><td><small>${esc(x.provenance.source)}${x.provenance.edition?' '+esc(x.provenance.edition):''}${x.provenance.reference?' · '+esc(x.provenance.reference):''}</small></td><td>rev ${x.revision}<br><small>${esc(x.created_by||'')}</small></td><td><button type="button" class="link-button" data-retire-material="${esc(x.id)}">Retire</button></td></tr>`).join('');
  const wpsRows=(L.procedures||[]).map(x=>`<tr><td><b>${esc(x.name)}</b></td><td>${esc(x.process)} · ${esc(x.heat_input_bound.replace('_',' '))}${x.arc_current?`<br><small>${fmt(x.arc_current,0)} A · ${fmt(x.arc_voltage,1)} V · ${fmt(x.travel_speed,2)} ${x.unit_system==='US'?'in/min':'mm/s'}</small>`:''}</td><td>${x.pwht?'PWHT':'as welded'}${x.pwht_note?`<br><small>${esc(x.pwht_note)}</small>`:''}</td><td>${x.weld_yield_strength?fmt(x.weld_yield_strength,0)+' '+(x.unit_system==='US'?'psi':'MPa'):'—'}${x.weld_yield_basis?`<br><small>${esc(x.weld_yield_basis)}</small>`:''}</td><td><small>${esc(x.provenance.source)}</small></td><td>rev ${x.revision}</td><td><button type="button" class="link-button" data-retire-procedure="${esc(x.id)}">Retire</button></td></tr>`).join('');
  return `<div class="column-stack"><div class="card" id="dev-materials"><div class="card-head"><h2>Materials</h2><small>${(L.materials||[]).length} active · revisions are append-only</small></div><div class="card-body"><p class="plain-note">A material carries its specification minimums and/or a Table 2E.7 group (minimum yield and tensile strength versus temperature, WRC Bulletin 541; transcription unverified) with its provenance. Applying it on the Material tab fills the inputs at the assessment temperature and records the reference on the run; every value stays editable and an edit is recorded.</p>
    ${matRows?`<div class="scroll-table"><table class="trace-table"><thead><tr><th>Material</th><th>Table 2E.7 group</th><th>σys / σuts at room temperature</th><th>Provenance</th><th>Revision</th><th></th></tr></thead><tbody>${matRows}</tbody></table></div>`:'<p class="plain-note">No materials yet.</p>'}
    <h3 class="section-title">Add a material</h3><div class="field-grid basis-form">${inp('mat-name','Name',m.name,'maxlength="120"')}${inp('mat-spec','Specification (e.g. SA-516 Grade 70)',m.specification,'maxlength="120"')}${inp('mat-form','Product form',m.product_form,'maxlength="120"')}
      <div><label for="mat-group">Table 2E.7 group</label><select id="mat-group"><option value="">— none (specification minimums only) —</option>${groups.map(g=>`<option value="${esc(g.key)}" ${m.material_group===g.key?'selected':''}>${esc(g.material)} (σys,rt ${fmt(g.yield_rt_ksi,0)} ksi)</option>`).join('')}</select></div>
      <div><label for="mat-class">Figure 9.19 note 2 class</label><select id="mat-class">${['c_mn','a508','yield_plateau','austenitic','unknown'].map(v=>`<option value="${v}" ${m.material_class===v?'selected':''}>${v}</option>`).join('')}</select></div>
      <div><label for="mat-units">Units of the values below</label><select id="mat-units"><option value="US" ${m.unit_system==='US'?'selected':''}>US (psi)</option><option value="SI" ${m.unit_system==='SI'?'selected':''}>SI (MPa)</option></select></div>
      ${inp('mat-yield','Specification minimum yield at room temperature (optional with a group)',m.yield_rt,'type="number" step="any"')}${inp('mat-tensile','Specification minimum tensile at room temperature',m.tensile_rt,'type="number" step="any"')}${inp('mat-modulus','Elastic modulus E (optional)',m.modulus,'type="number" step="any"')}${inp('mat-modulus-note','E basis',m.modulus_note,'maxlength="400"')}
      ${inp('mat-src','Provenance · source (required)',m.provenance.source,'maxlength="200"')}${inp('mat-ed','Provenance · edition',m.provenance.edition,'maxlength="120"')}${inp('mat-ref','Provenance · table / reference',m.provenance.reference,'maxlength="200"')}${inp('mat-note','Provenance · note',m.provenance.note,'maxlength="1000"')}
      <div class="wide method-actions"><button type="button" class="button primary" id="mat-submit">Add material</button><span id="mat-error" class="field-help"></span></div></div></div></div>
    <div class="card" id="dev-procedures"><div class="card-head"><h2>Weld procedures</h2><small>${(L.procedures||[]).length} active</small></div><div class="card-body"><p class="plain-note">A weld procedure records the process and heat input (Table 9D.1 or current, voltage and travel speed), PWHT and the weld yield basis with provenance; applying it in the Annex 9D editor fills the residual-stress inputs and records the source.</p>
    ${wpsRows?`<div class="scroll-table"><table class="trace-table"><thead><tr><th>Procedure</th><th>Process · heat input</th><th>PWHT</th><th>Weld yield</th><th>Provenance</th><th>Revision</th><th></th></tr></thead><tbody>${wpsRows}</tbody></table></div>`:'<p class="plain-note">No weld procedures yet.</p>'}
    <h3 class="section-title">Add a weld procedure</h3><div class="field-grid basis-form">${inp('wps-name','Name',w.name,'maxlength="120"')}
      <div><label for="wps-process">Process</label><select id="wps-process">${['SMAW','SAW','GTAW','GMAW','FCAW','other'].map(v=>`<option value="${v}" ${w.process===v?'selected':''}>${v}</option>`).join('')}</select></div>
      <div><label for="wps-bound">Table 9D.1 value</label><select id="wps-bound"><option value="average" ${w.heat_input_bound==='average'?'selected':''}>Average</option><option value="upper_bound" ${w.heat_input_bound==='upper_bound'?'selected':''}>Upper bound</option></select></div>
      <div><label for="wps-units">Units</label><select id="wps-units"><option value="US" ${w.unit_system==='US'?'selected':''}>US (A, V, in/min, psi)</option><option value="SI" ${w.unit_system==='SI'?'selected':''}>SI (A, V, mm/s, MPa)</option></select></div>
      ${inp('wps-current','Current, I (optional)',w.arc_current,'type="number" step="any"')}${inp('wps-voltage','Voltage, V',w.arc_voltage,'type="number" step="any"')}${inp('wps-speed','Travel speed, u',w.travel_speed,'type="number" step="any"')}
      <div><label class="check-inline"><input type="checkbox" id="wps-pwht" ${w.pwht?'checked':''}> PWHT applied</label></div>${inp('wps-pwht-note','PWHT note',w.pwht_note,'maxlength="400"')}
      ${inp('wps-yield','Weld metal yield strength (optional)',w.weld_yield_strength,'type="number" step="any"')}${inp('wps-yield-basis','Weld yield basis',w.weld_yield_basis,'maxlength="400"')}
      ${inp('wps-src','Provenance · source (required)',w.provenance.source,'maxlength="200"')}${inp('wps-ref','Provenance · reference',w.provenance.reference,'maxlength="200"')}
      <div class="wide method-actions"><button type="button" class="button primary" id="wps-submit">Add weld procedure</button><span id="wps-error" class="field-help"></span></div></div></div></div></div>`;
}
function bindMaterialsActions(){
  const d=state.libraryDraft;if(!d||!$('#dev-materials'))return;
  const num=v=>v===''||v===null||v===undefined?null:Number(v);
  const bindText=(id,obj,key)=>{const el=$(id);if(el)el.oninput=e=>{obj[key]=e.target.value;};};
  const bindSel=(id,obj,key)=>{const el=$(id);if(el)el.onchange=e=>{obj[key]=e.target.value;};};
  const m=d.material,w=d.procedure;
  bindText('#mat-name',m,'name');bindText('#mat-spec',m,'specification');bindText('#mat-form',m,'product_form');bindSel('#mat-group',m,'material_group');bindSel('#mat-class',m,'material_class');bindSel('#mat-units',m,'unit_system');
  bindText('#mat-yield',m,'yield_rt');bindText('#mat-tensile',m,'tensile_rt');bindText('#mat-modulus',m,'modulus');bindText('#mat-modulus-note',m,'modulus_note');
  bindText('#mat-src',m.provenance,'source');bindText('#mat-ed',m.provenance,'edition');bindText('#mat-ref',m.provenance,'reference');bindText('#mat-note',m.provenance,'note');
  if($('#mat-group'))$('#mat-group').onchange=e=>{m.material_group=e.target.value;const g=(state.library.groups.groups||[]).find(x=>x.key===e.target.value);if(g){m.material_class=g.material_class;if($('#mat-class'))$('#mat-class').value=g.material_class;}};
  if($('#mat-submit'))$('#mat-submit').onclick=async()=>{const body={...m,material_group:m.material_group||null,yield_rt:num(m.yield_rt),tensile_rt:num(m.tensile_rt),modulus:num(m.modulus)};
    try{await api('/api/library/materials',{method:'POST',body:JSON.stringify(body)});state.libraryDraft=null;state.library=null;status('Material added');renderDevelopment();}catch(e){$('#mat-error').textContent=e.message;}};
  bindText('#wps-name',w,'name');bindSel('#wps-process',w,'process');bindSel('#wps-bound',w,'heat_input_bound');bindSel('#wps-units',w,'unit_system');bindText('#wps-current',w,'arc_current');bindText('#wps-voltage',w,'arc_voltage');bindText('#wps-speed',w,'travel_speed');
  bindText('#wps-pwht-note',w,'pwht_note');bindText('#wps-yield',w,'weld_yield_strength');bindText('#wps-yield-basis',w,'weld_yield_basis');bindText('#wps-src',w.provenance,'source');bindText('#wps-ref',w.provenance,'reference');
  if($('#wps-pwht'))$('#wps-pwht').onchange=e=>{w.pwht=e.target.checked;};
  if($('#wps-submit'))$('#wps-submit').onclick=async()=>{const body={...w,arc_current:num(w.arc_current),arc_voltage:num(w.arc_voltage),travel_speed:num(w.travel_speed),weld_yield_strength:num(w.weld_yield_strength)};
    try{await api('/api/library/weld-procedures',{method:'POST',body:JSON.stringify(body)});state.libraryDraft=null;state.library=null;status('Weld procedure added');renderDevelopment();}catch(e){$('#wps-error').textContent=e.message;}};
  document.querySelectorAll('[data-retire-material]').forEach(b=>b.onclick=async()=>{try{await api(`/api/library/materials/${b.dataset.retireMaterial}/retire`,{method:'POST'});state.library=null;renderDevelopment();}catch(e){showError(e);}});
  document.querySelectorAll('[data-retire-procedure]').forEach(b=>b.onclick=async()=>{try{await api(`/api/library/weld-procedures/${b.dataset.retireProcedure}/retire`,{method:'POST'});state.library=null;renderDevelopment();}catch(e){showError(e);}});
}
function bindAccountActions(){
  bindPolicyActions();bindMaterialsActions();
  document.querySelectorAll('[data-disable-user]').forEach(b=>b.onclick=async()=>{try{await api(`/api/users/${b.dataset.disableUser}/disable`,{method:'POST'});state.users=null;renderDevelopment();}catch(e){showError(e);}});
  if($('#new-user-submit'))$('#new-user-submit').onclick=async()=>{const body={username:$('#new-username').value.trim(),display_name:$('#new-display').value.trim(),role:$('#new-role').value,password:$('#new-password').value};try{await api('/api/users',{method:'POST',body:JSON.stringify(body)});state.users=null;status('Account created');renderDevelopment();}catch(e){$('#new-user-error').textContent=e.message;}};
  if($('#pw-submit'))$('#pw-submit').onclick=async()=>{const me=state.session.user;try{await api(`/api/users/${me.id}/password`,{method:'POST',body:JSON.stringify({password:$('#pw-new').value,current_password:$('#pw-current').value})});status('Password changed — sign in again');state.session.user=null;renderIdentity();renderDevelopment();openSignIn();}catch(e){$('#pw-error').textContent=e.message;}};
}
function devStatusChip(status) {
  const label={done:'DONE',in_progress:'IN PROGRESS',next:'NEXT',open:'OPEN'}[status]||String(status).toUpperCase();
  return `<span class="chip ${status==='done'?'':'amber'} status-${esc(status)}">${label}</span>`;
}
function renderDevelopment() {
  const d=state.dev;if(!d)return;
  const v=d.versions,latest=d.latest_verification,dec=d.decisions,road=d.roadmap;
  const views={
    overview:()=>`<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Build</h2><span class="chip">v${esc(v.application)}</span></div><div class="scroll-table"><table class="trace-table"><tbody>${[['Application',v.application],['Calculation engine',v.engine],['Applicability register',v.applicability_register],['Study report template',v.study_report_template],['Workspace schema',v.sqlite_schema],['COA calculator',v.coa_calculator],['Crack growth calculator',v.crack_growth_calculator],['Rainflow counter',v.rainflow_counter],['Infinite-crack calculator',v.infinite_crack_calculator],['Through-wall calculator',v.through_wall_calculator],['LBB calculator',v.lbb_calculator]].map(([k,x])=>`<tr><td>${esc(k)}</td><td class="mono">${esc(x)}</td></tr>`).join('')}</tbody></table></div><div class="source-note">Standard: ${esc(v.governing_source.title||'API 579-1/ASME FFS-1:2021')}. Tables, equations and figures are implemented from the 2021 edition; the issued status of the copy used, every interpolation method and every interpretation are entries of the engineering basis register, each awaiting the firm's engineering verification (status: ${esc(v.governing_source.publication_status||'unverified')}).</div></div>
      <div class="column-stack">${latest?`<div class="card" id="dev-latest"><div class="card-head"><h2>Latest verification</h2><span class="chip">${esc(new Date(latest.captured).toLocaleDateString())}</span></div><div class="home-metrics compact">${[['Calculation & server tests',latest.python],['Interface logic tests',latest.javascript],['End-to-end scenarios',latest.browser]].map(([l,x])=>`<div><span>${l}</span><b>${x??'—'}</b></div>`).join('')}</div><div class="source-note">Automated checks run on this release: worked examples and published benchmarks, every solution route, the reports and the user interface. These are the developer's checks, not an independent validation.</div></div>`:''}
      ${dec?`<div class="card"><div class="card-head"><h2>Engineering basis</h2><span class="chip amber">${dec.total} TO VERIFY</span></div><div class="card-body plain-note">Every interpretation of the standard and every implementation choice is listed with its effect on conservatism. ${dec.by_effect.risk||0} could be non-conservative and should be verified first.</div><div class="card-body"><button type="button" class="button" data-devtab="decisions">Open the engineering basis</button></div></div>`:''}</div></div>`,
    tracker:()=>road?`<div class="card" id="dev-tracker"><div class="card-head"><h2>Project tracker</h2><small>Updated ${esc(road.updated)}</small></div>${road.phases.map((ph,i)=>{const done=ph.items.filter(x=>x.status==='done').length;return `<div class="plan-row"><div class="plan-index">${String(i+1).padStart(2,'0')}</div><div><h3>${esc(ph.title)}</h3><div class="progress"><span style="width:${Math.round(100*done/ph.items.length)}%"></span></div><ul class="tracker-items">${ph.items.map(x=>`<li><span class="dot status-${esc(x.status)}"></span>${esc(x.title)}${x.versions?` <small class="muted">· ${esc(x.versions)}</small>`:''}</li>`).join('')}</ul></div>${devStatusChip(ph.status)}</div>`;}).join('')}<div class="source-note">${esc(road.note)} Detailed list: docs/DEMO_READINESS_TODO.md and docs/IMPLEMENTATION_PLAN.md.</div></div>`:'<div class="card empty-result">No roadmap recorded.</div>',
    verification:()=>`<div class="card" id="dev-releases"><div class="card-head"><h2>Release checks</h2><small>${d.releases.length} releases</small></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Version</th><th>Date</th><th>Calculation &amp; server tests</th><th>Interface logic tests</th><th>End-to-end scenarios</th></tr></thead><tbody>${d.releases.map(r=>`<tr><td class="mono">${esc(r.version)}</td><td>${esc(r.captured?new Date(r.captured).toLocaleDateString():'')}</td><td class="mono">${r.python??'—'}</td><td class="mono">${r.javascript??'—'}</td><td class="mono">${r.browser??'—'}</td></tr>`).join('')}</tbody></table></div><div class="source-note">${esc(d.verification_note)}</div></div>`,
    decisions:()=>dec?`<div class="assessment-grid"><div class="card" id="dev-decisions"><div class="card-head"><h2>Engineering basis register</h2><span class="chip amber">${dec.total} TO VERIFY</span></div><div class="home-metrics compact">${[['Could be non-conservative',dec.by_effect.risk||0],['Unknown direction',dec.by_effect.unknown||0],['Conservative',dec.by_effect.safe||0],['Neutral / per source',(dec.by_effect.neutral||0)+(dec.by_effect.source||0)]].map(([l,x])=>`<div><span>${l}</span><b>${x}</b></div>`).join('')}</div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Section</th><th>Entries</th></tr></thead><tbody>${dec.sections.map(sec=>`<tr><td>${esc(sec.key)}. ${esc(sec.title)}</td><td class="mono">${sec.count}</td></tr>`).join('')}</tbody></table></div><div class="source-note">Each entry records how a clause, table or figure was read or implemented, its effect on conservatism and the verification it needs. Reports cite the clause numbers; this register is the basis behind them.</div></div>
      <div class="card"><div class="card-head"><h2>Verify first</h2><small>possibly non-conservative</small></div><div class="recent-list">${dec.needs_attention.map(x=>`<div class="recent-run static"><span><b class="mono">${esc(x.id)}</b> ${esc(x.item)}<small>${esc(x.effect)}</small></span></div>`).join('')}</div></div></div>`:'<div class="card empty-result">Decisions register not found.</div>',
    library:()=>libraryView(),
    audit:()=>auditView(),
    policy:()=>policyView(),
    materials:()=>materialsView(),
    accounts:()=>accountsView(),
    changelog:()=>`<div class="card" id="dev-changelog"><div class="card-head"><h2>What's new</h2><small>${(d.changelog||[]).length} increments, from the README</small></div><div class="recent-list">${(d.changelog||[]).map(c=>`<div class="recent-run static"><span><b class="mono">${esc(c.version)}</b> ${esc(c.title)}${c.context?` <small>${esc(c.context)}</small>`:''}<small>${esc(c.summary)}</small>${c.doc?`<small>Record: ${esc(c.doc)}</small>`:''}</span></div>`).join('')||'<div class="empty-result">No increment notes found.</div>'}</div></div>`
  };
  $('#development').innerHTML=`<div class="heading-row"><div><div class="eyebrow">WORKSPACE</div><h1>Verification &amp; administration</h1><p class="subtitle">How the calculations are implemented and checked, the engineering basis of every implementation choice, and the workspace's policy, materials library, accounts and audit trail.</p></div><div class="heading-actions"><button type="button" class="button" id="dev-back">← Back to workspace</button></div></div>
    <div class="tabs dev-tabs" role="tablist" aria-label="Verification and administration"><div class="tab-row" role="presentation">${DEV_TABS.map(([k,l])=>`<button type="button" role="tab" aria-selected="${state.devTab===k}" class="${state.devTab===k?'active':''}" data-devtab="${k}">${l}</button>`).join('')}</div></div>
    <div id="dev-view">${views[state.devTab]()}</div>`;
  $('#development').querySelectorAll('[data-devtab]').forEach(b=>b.onclick=()=>{state.devTab=b.dataset.devtab;if(state.devTab==='audit')state.audit=null;if(state.devTab==='accounts')state.users=null;if(state.devTab==='policy'){state.policy=null;state.policyDraft=null;}if(state.devTab==='materials')state.library=null;renderDevelopment();});
  bindAccountActions();
  $('#dev-back').onclick=()=>{state.mode=state.example?'workspace':'home';render();};
}
function renderWorkspaceNav() {
  $('#workspace-nav').innerHTML=state.projects.length?state.projects.map(p=>`<div class="project-group"><div class="project-title"><span class="folder">▱</span><span class="project-name">${esc(p.name)}</span>${projectMenu(p)}</div>${state.drafts.filter(d=>d.project_id===p.id).map(d=>`<button class="case-button ${state.draft?.id===d.id?'active':''}" data-draft="${d.id}"><span>${esc(d.title)}<small>Revision ${d.revision} · not evaluated</small></span></button>`).join('')||'<p class="empty-nav">No assessments yet.</p>'}</div>`).join(''):'<p class="empty-nav">Create a project to organize your assessments.</p>';
  document.querySelectorAll('[data-draft]').forEach(b=>b.onclick=()=>openDraft(b.dataset.draft));
  bindProjectActions($('#workspace-nav'));
}
async function refreshWorkspace() {
  const [projects,all,drafts,runs,workspace,session]=await Promise.all([api('/api/projects'),api('/api/projects?include_archived=true'),api('/api/drafts'),api('/api/assessments'),api('/api/workspace'),api('/api/auth/session')]);
  state.projects=projects;state.allProjects=all;state.drafts=drafts;state.runs=runs;state.workspace=workspace;state.session=session;renderIdentity();
  $('#workspace-name').textContent=workspace.name;$('#workspace-badge').textContent=workspace.demo?'DEMO':'';
  document.querySelectorAll('.status-strip .version').forEach(v=>{v.innerHTML=versionLabel();});   // 0.99.59: the page's version, not the server's
  renderWorkspaceNav();renderHistory();if(state.mode==='home')renderHome();syncControls();
}
function applyDraft(draft,revisions) {
  state.generation++;state.toolSession=null;state.draft=draft;state.pending=null;state.solutionRouteKey=null;state.routeTitle=null;state.title=draft.title;state.basis=clone(draft.basis);
  detachSample();state.journeyStep=null;   // 0.99.43 (Codex C1): a sample's guidance never follows into another draft
  state.inputs=clone(draft.calculation.inputs);state.example=exampleById(draft.calculation.example_id);
  state.result=null;state.snapshot=null;state.dirty=false;state.persistedAt=state.editGeneration||0;state.revisions=revisions;state.tab='assessment';state.studyCase=null;state.mode='workspace';
  loadOptions(draft.calculation);
  renderNav();renderWorkspaceNav();render();
}
async function openDraft(id) {
  if(!mayLeave())return;
  await perform(async()=>{
    const [draft,revisions]=await Promise.all([api(`/api/drafts/${id}`),api(`/api/drafts/${id}/revisions`)]);
    applyDraft(draft,revisions);status(`Draft revision ${draft.revision} loaded · run to calculate`);
  });
}
function draftContent() {assertLoadCases();return {title:state.title,basis:clone(state.basis),calculation:requestPayload()};}
async function saveDraft() {
  // 0.99.61 (Codex R-86): the save is bound to the record and the edit generation it started from. Edits typed while the save was in
  // flight stay in the form, unsaved (dirty); a record opened meanwhile is left alone.
  const id=state.draft.id,generation=state.editGeneration||0;
  const draft=await api(`/api/drafts/${id}`,{method:'PUT',body:JSON.stringify({...draftContent(),expected_revision:state.draft.revision})});
  if(!state.draft||state.draft.id!==id){await refreshWorkspace();status(`Draft revision ${draft.revision} saved; another record is open now`);return draft;}
  const edited=(state.editGeneration||0)!==generation;
  state.draft=draft;state.revisions=[draft,...state.revisions];
  if(!edited){state.title=draft.title;state.basis=clone(draft.basis);state.dirty=false;state.persistedAt=state.editGeneration||0;}
  await refreshWorkspace();updateHeader();
  status(edited?`Draft revision ${draft.revision} saved; the edits made during the save are kept here and not yet saved`:`Draft revision ${draft.revision} saved`);
  return draft;
}
// 0.99.69 (owner feedback round 2, F2-1): the designation is entered once, on the Assessment tab; Basis & revisions refers to it (Codex's audit)
function designationReference(){return `<div class="wide derived-field" id="derived-basis-material"><span class="field-caption">Material designation</span><p class="plain-note">${state.basis.material?`<b>${esc(state.basis.material)}</b>`:'Not named yet'} · entered in Material &amp; stress <button type="button" class="link-button" id="basis-material-edit">Edit in Material &amp; stress</button></p></div>`;}
const basisFields=[['equipment_tag','Equipment tag',120],['component','Component description',120],['material','Material designation',160],['author','Prepared by',120],['purpose','Assessment purpose',4000],['load_source','Loading evidence and stress coordinate basis',4000],['material_source','Material / toughness evidence',4000],['inspection_source','Inspection and flaw sizing evidence',4000],['applicability_notes','Applicability checks and open questions',4000]];
// 0.99.16 (EDR-H55): the Table 9.1 datasheet and the 9.3 data requirements, recorded with the basis; values the calculation carries are not re-entered.
// 0.99.21 (EDR-H60): remediation methods with their reasons (9.6.2, 9.8.3) and the monitoring plan with its 9.8.4 documents (9.7).
const REMEDIATION_METHODS=[['removal_or_repair','1 · Removal or repair (9.6.2.1)'],['crack_arrest','2 · Crack-arresting detail or device (9.6.2.2)'],['process_change','3 · Process stream changes (9.6.2.3)'],['barrier_lining','4 · Barrier lining or coating (9.6.2.4)'],['injection','5 · Water or chemical injection (9.6.2.5)'],['weld_overlay','6 · Weld overlay (9.6.2.6)'],['leak_monitoring','7 · Leak monitoring and sealing (9.6.2.7)']];
function remediationFields(readonly){
  const rp=state.basis.remediation_plan||{methods:[]},mp=state.basis.monitoring_plan||{},docs=mp.documents||{};
  const chosen=Object.fromEntries((rp.methods||[]).map(m=>[m.method,m.reason||'']));
  return `<h3 class="section-title">Remediation · 9.6, 9.8.3</h3><div class="field-grid">${REMEDIATION_METHODS.map(([k,l])=>`<div class="wide"><label class="check-inline"><input type="checkbox" data-rem="${k}" ${k in chosen?'checked':''} ${readonly?'disabled':''}> ${esc(l)}</label>${k in chosen?`<input aria-label="Reason for ${esc(l)}" data-rem-reason="${k}" maxlength="4000" value="${esc(chosen[k])}" ${readonly?'readonly':''} placeholder="Reason for applying the method (9.8.3)">`:''}</div>`).join('')}</div>
    <h3 class="section-title">In-service monitoring · 9.7, 9.8.4</h3><div class="field-grid">${[['nde_method','NDE method for monitoring the growth (9.7.1)'],['interval','Monitoring interval (in service or at shutdowns)'],['validation','Validation of the method before return to service (9.7.2)']].map(([k,l])=>`<div class="wide"><label for="mon-${k}">${esc(l)}</label><input id="mon-${k}" data-mon="${k}" maxlength="4000" value="${esc(mp[k]||'')}" ${readonly?'readonly':''}></div>`).join('')}<div><label for="mon-sizing_allowance">NDE sizing allowance (${esc(units().length)})</label><input id="mon-sizing_allowance" data-mon="sizing_allowance" type="number" step="any" min="0" value="${esc(mp.sizing_allowance??'')}" ${readonly?'readonly':''}></div>${[['specification','9.8.4(a) System specification'],['installation','9.8.4(b) Installation procedures'],['validation_calibration','9.8.4(c) Validation and calibration'],['recording','9.8.4(d) Data recording procedures'],['data_location','9.8.4(e) Where in-service readings are kept']].map(([k,l])=>`<div class="wide"><label for="mon-doc-${k}">${esc(l)}</label><input id="mon-doc-${k}" data-mon-doc="${k}" maxlength="4000" value="${esc(docs[k]||'')}" ${readonly?'readonly':''}></div>`).join('')}</div>`;
}
function bindRemediation(){
  const editable=()=>(state.draft||state.pending)&&!state.busy;
  const tidy=()=>{const rp=state.basis.remediation_plan;if(rp&&!rp.methods.length)delete state.basis.remediation_plan;const mp=state.basis.monitoring_plan;if(mp){if(mp.documents&&!Object.values(mp.documents).some(v=>String(v||'').trim()))delete mp.documents;if(!Object.keys(mp).some(k=>mp[k]!==''&&mp[k]!=null))delete state.basis.monitoring_plan;}invalidate();savePending();};
  document.querySelectorAll('[data-rem]').forEach(el=>el.onchange=()=>{if(!editable())return;const rp=state.basis.remediation_plan||(state.basis.remediation_plan={methods:[]});if(el.checked)rp.methods.push({method:el.dataset.rem,reason:''});else rp.methods=rp.methods.filter(m=>m.method!==el.dataset.rem);tidy();render();});
  document.querySelectorAll('[data-rem-reason]').forEach(el=>el.oninput=()=>{if(!editable())return;const m=(state.basis.remediation_plan?.methods||[]).find(x=>x.method===el.dataset.remReason);if(m){m.reason=el.value;invalidate();savePending();}});
  document.querySelectorAll('[data-mon]').forEach(el=>el.oninput=()=>{if(!editable())return;const mp=state.basis.monitoring_plan||(state.basis.monitoring_plan={});const k=el.dataset.mon;mp[k]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;tidy();});
  document.querySelectorAll('[data-mon-doc]').forEach(el=>el.oninput=()=>{if(!editable())return;const mp=state.basis.monitoring_plan||(state.basis.monitoring_plan={});const d=mp.documents||(mp.documents={});d[el.dataset.monDoc]=el.value;tidy();});
}
function datasheetCard(readonly){
  const fields=state.catalog?.datasheet_fields||[];if(!fields.length)return '';
  const ds=state.basis.datasheet||{};
  const input=f=>f.choices?`<select id="ds-${f.key}" data-ds="${f.key}" ${readonly?'disabled':''}><option value="">Not recorded</option>${f.choices.map(([v,l])=>`<option value="${esc(v)}" ${ds[f.key]===v?'selected':''}>${esc(l)}</option>`).join('')}</select>`:
    `<input id="ds-${f.key}" data-ds="${f.key}" maxlength="4000" value="${esc(ds[f.key]||'')}" ${readonly?'readonly':''}>`;
  const group=(title,list)=>`<h3 class="section-title">${esc(title)}</h3><div class="field-grid">${list.map(f=>`<div class="wide"><label for="ds-${f.key}">${esc(f.label)} <span class="field-help">${esc(f.clause)}</span></label>${input(f)}</div>`).join('')}</div>`;
  const chk=state.datasheetCheck;
  return `<div class="card" id="datasheet-card"><div class="card-head"><h2>Datasheet · Table 9.1</h2><span class="chip">9.3 DATA REQUIREMENTS</span></div><div class="card-body basis-form"><details ${Object.keys(ds).length?'open':''}><summary>Equipment, flaw, history and data basis (${Object.keys(ds).length} recorded)</summary><p class="plain-note">9.3.1.3: complete the datasheet before the assessment. Pressure, temperature, flaw size, thickness, strengths and toughness come from the calculation and are not entered here.</p>${group('Level 1 data (Table 9.1, 9.3.3)',fields.filter(f=>f.level===1))}${group('Level 2 data and requirements (Table 9.1, 9.3.4, 9.3.5, 9.3.1.2)',fields.filter(f=>f.level===2))}${group('Remaining life (9.3.5.3)',fields.filter(f=>f.level===3))}</details><div class="method-actions"><button type="button" class="button" id="datasheet-check">Check the datasheet</button></div>${remediationFields(readonly)}<h3 class="section-title">Next action · 9.4.2.4 / 9.4.3.6</h3><div class="field-grid"><div><label for="next-action">Action recorded</label><select id="next-action" ${readonly?'disabled':''}><option value="">Not recorded</option>${[['none_required','None required'],['refine_data','Refine the data and repeat'],['rerate','Rerate'],['repair','Repair'],['replace','Replace'],['retire','Retire'],['level_2','Conduct a Level 2 Assessment'],['level_3','Conduct a Level 3 Assessment']].map(([v,l])=>`<option value="${v}" ${state.basis.next_action?.action===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div><div class="wide"><label for="next-action-note">Reason</label><input id="next-action-note" maxlength="4000" value="${esc(state.basis.next_action?.note||'')}" ${readonly||!state.basis.next_action?'readonly':''}></div></div><div id="datasheet-result">${chk?`<p class="${chk.complete?'':'warn'}">${chk.complete?`Complete for Level ${chk.level}.`:`${chk.missing.length} item${chk.missing.length===1?'':'s'} missing for Level ${chk.level}: ${esc(chk.missing.map(m=>m.label).join('; '))}`}</p>${chk.notes.map(n=>`<p class="field-help warn">${esc(n)}</p>`).join('')}`:''}</div></div></div>`;
}
function bindDatasheet(){
  document.querySelectorAll('[data-ds]').forEach(el=>{const handler=()=>{
    if((!state.draft&&!state.pending)||state.busy)return;
    const ds=state.basis.datasheet||(state.basis.datasheet={});
    if(el.value==='')delete ds[el.dataset.ds];else ds[el.dataset.ds]=el.value;
    if(!Object.keys(ds).length)delete state.basis.datasheet;
    state.datasheetCheck=null;invalidate();savePending();};
    el.oninput=handler;el.onchange=handler;});
  if($('#next-action'))$('#next-action').onchange=e=>{if((!state.draft&&!state.pending)||state.busy)return;if(e.target.value)state.basis.next_action={action:e.target.value,note:state.basis.next_action?.note||''};else delete state.basis.next_action;invalidate();savePending();render();};
  if($('#next-action-note'))$('#next-action-note').oninput=e=>{if(!state.basis.next_action)return;state.basis.next_action.note=e.target.value;invalidate();savePending();};
  if($('#datasheet-check'))$('#datasheet-check').onclick=()=>perform(async()=>{state.datasheetCheck=await api('/api/datasheet',{method:'POST',body:JSON.stringify({calculation:requestPayload(),basis:state.basis})});render();});
}
function basisView() {
  if(!state.draft&&!state.snapshot?.context)return `<div id="review-flags"></div>${state.snapshot?.id?`<div id="review-card" data-type="assessment" data-id="${esc(state.snapshot.id)}"></div><div id="comments-card" data-type="assessment" data-id="${esc(state.snapshot.id)}"></div>`:''}`+'<div class="card empty-result" id="basis-empty"><h3>Record the assessment basis</h3><p>Create an assessment from the current inputs to record the equipment, evidence and assessment basis in a project. Each save preserves a revision, and every run is stored with the revision it used.</p><button type="button" class="button primary" id="basis-create">+ Copy these inputs into an assessment</button></div>';
  const readonly=!state.draft&&!state.pending;
  return `${procedureCard()}<div class="method-actions basis-template-action">${outsideReproduction()?'<p class="field-help" id="template-unavailable">A bounded outside-surface report reproduction cannot be a template (its geometry and stresses are the report’s); start a general outside-surface assessment to make one.</p>':'<button type="button" class="button" id="save-template">Save as template…</button>'}</div><div id="review-flags"></div>${readonly&&state.snapshot?.id?`<div id="review-card" data-type="assessment" data-id="${esc(state.snapshot.id)}"></div><div id="comments-card" data-type="assessment" data-id="${esc(state.snapshot.id)}"></div>`:''}<div class="basis-grid"><div class="card"><div class="card-head"><h2>Assessment basis</h2><span class="chip">${readonly?'SAVED RUN RECORD':'DRAFT EVIDENCE'}</span></div><form id="basis-form" class="card-body basis-form"><p class="plain-note">Record the evidence supporting these inputs. These notes do not establish code applicability or constitute a completed engineering review.</p><div class="field-grid"><div class="wide"><label for="basis-title">Assessment title</label><input id="basis-title" name="title" maxlength="120" value="${esc(state.title)}" ${readonly?'readonly':''} required></div>${basisFields.map(([key,label,limit])=>key==='material'&&!readonly&&(state.pending||(state.draft&&state.example?.generic))?designationReference():`<div class="${limit===4000?'wide':''}"><label for="basis-${key}">${label}</label>${limit===4000?`<textarea id="basis-${key}" name="${key}" rows="3" maxlength="${limit}" ${readonly?'readonly':''}>${esc(state.basis[key]||'')}</textarea>`:`<input id="basis-${key}" name="${key}" maxlength="${limit}" value="${esc(state.basis[key]||'')}" ${readonly?'readonly':''}>`}</div>`).join('')}</div></form></div>${datasheetCard(readonly)}<div class="card"><div class="card-head"><h2>${readonly?'Saved provenance':'Revision history'}</h2><span class="chip">${readonly?'IMMUTABLE':state.revisions.length+' REVISIONS'}</span></div>${readonly?`<div class="card-body plain-note">Project: ${esc(state.snapshot.context.project_name)}<br>Draft revision: ${state.snapshot.context.draft_revision}<p>Changes to the draft cannot alter this saved run.</p></div>`:state.revisions.map(r=>`<div class="revision-row"><div><strong>Revision ${r.revision} · ${esc(r.title)}</strong><p>${esc(new Date(r.updated_at).toLocaleString())}</p></div>${r.revision!==state.draft.revision?`<button class="button" type="button" data-revision="${r.revision}">Use as new revision</button>`:'<span class="chip">CURRENT</span>'}</div>`).join('')}</div></div>`;
}
const REVIEW_STATE_LABEL={unreviewed:'Unreviewed',submitted:'Submitted for review',reviewed:'Reviewed, not accepted',returned:'Returned for changes',accepted:'Accepted'};
function renderIdentity() {
  const host=$('#identity');if(!host)return;
  const s=state.session||{mode:'open',user:null};
  if(s.user)host.innerHTML=`<span class="identity-user" title="${esc(s.user.username)}"><b>${esc(s.user.display_name)}</b> · ${esc(s.user.role)}</span><button type="button" class="link-button" id="sign-out">Sign out</button>`;
  else if(s.mode==='accounts')host.innerHTML=`<span class="identity-user">Not signed in</span><button type="button" class="link-button" id="sign-in">Sign in</button>`;
  else host.innerHTML=`<span class="identity-user">Open workspace</span><button type="button" class="link-button" id="first-account">Create the first account</button>`;
  if($('#sign-in'))$('#sign-in').onclick=()=>openSignIn();
  if($('#first-account'))$('#first-account').onclick=()=>{const d=$('#account-dialog');$('#account-error').hidden=true;if(d&&d.showModal)d.showModal();};
  if($('#sign-out'))$('#sign-out').onclick=async()=>{try{await api('/api/auth/logout',{method:'POST'});}catch{}if(state.session.access==='accounts'){location.reload();return;}state.session.user=null;state.reviewDraft=null;state.commentDraft=null;state.finder=null;if($('#finder-dialog')?.open)$('#finder-dialog').close();renderIdentity();status('Signed out');refreshIdentityCards();};
}
function refreshIdentityCards(){if($('#review-card'))refreshReviewCard();if($('#comments-card'))refreshCommentsCard();if(state.mode==='dev'){state.audit=null;state.users=null;renderDevelopment();}}
function openSignIn(){const d=$('#signin-dialog');if(!d||!d.showModal||d.open)return;$('#signin-error').hidden=true;$('#signin-password').value='';d.showModal();$('#signin-username').focus();}
async function signIn(username,password){
  const user=await api('/api/auth/login',{method:'POST',body:JSON.stringify({username,password})});
  state.session={...state.session,mode:'accounts',user};state.reviewDraft=null;state.commentDraft=null;renderIdentity();status(`Signed in as ${user.display_name}`);refreshIdentityCards();return user;
}
function actorFields(kind){
  // Review and comment forms: a signed-in user is stamped by the server; the typed name and role are only for an open workspace.
  const u=state.session&&state.session.user;
  if(u)return `<div class="wide"><label>${kind==='review'?'Reviewer':'Author'}</label><p class="plain-note identity-stamp" id="${kind}-actor"><b>${esc(u.display_name)}</b> (${esc(u.engineering_role||u.role)}${u.roles&&u.roles.includes('administrator')?', administrator':''}) — from your account</p></div>`;
  return null;
}
async function refreshReviewCard() {
  const host=$('#review-card');if(!host||!host.dataset)return;
  const type=host.dataset.type,id=host.dataset.id,turn=cardTurn('reviewTurn');
  try{
    const r=await api(`/api/reviews/${type}/${id}`);
    if(!cardCurrent('reviewTurn',turn,host,type,id))return;                                     // 0.99.52 (R-79): superseded or for another record
    const cur=r.current,flags=r.open_flags||[],draft=state.reviewDraft&&state.reviewDraft.id===id?state.reviewDraft:freshReviewDraft(id);
    state.reviewDraft=draft;
    const history=(r.history||[]).slice().reverse().map(h=>`<li><b>${esc(REVIEW_STATE_LABEL[h.state]||h.state)}</b> · ${esc(h.reviewer_name)} (${esc(h.reviewer_role)}) · ${esc(String(h.created_at).slice(0,19).replace('T',' '))} UTC${h.notes?`<br>${esc(h.notes)}`:''}${(h.dispositions||[]).length?`<br><small>${h.dispositions.map(d=>`${esc(d.code)}: ${esc(d.disposition.replaceAll('_',' '))}${d.note?` — ${esc(d.note)}`:''}`).join('; ')}</small>`:''}</li>`).join('');
    const ind=r.independence||{};
    const indNote=ind.rule?`<p class="plain-note" id="review-independence">Independence rule in force: ${esc(ind.title||ind.rule)}.${ind.saved_by?` Saved by ${esc(ind.saved_by)}.`:''}${ind.self&&ind.rule!=='none'?' <b>You saved this record: another engineer must review and accept it; you can submit or return it.</b>':''}${!ind.verifiable&&ind.rule!=='none'?' The separation cannot be verified here (open workspace or a record saved without an account); the review event records that.':''}${cur.independence?` Latest event: ${esc(cur.independence.statement)}`:''}</p>`:'';
    host.innerHTML=`<div class="card" id="review-state-card"><div class="card-head"><h2>Engineering review</h2><span class="chip ${cur.state==='accepted'?'':'amber'}">${esc((REVIEW_STATE_LABEL[cur.state]||cur.state).toUpperCase())}</span></div><div class="card-body basis-form">
      <p class="plain-note">${cur.state==='accepted'?`Accepted by ${esc(cur.reviewer_name)} (${esc(cur.reviewer_role)}) on ${esc(String(cur.created_at).slice(0,10))}. Reports print the acceptance in the footer; the application's disposition stays "not evaluated".`:'No accepted review: reports print UNREVIEWED in the footer until a reviewer accepts the record. Reviews are appended; the record never changes.'}</p>${indNote}
      ${history?`<h3 class="section-title">History</h3><ul class="review-history">${history}</ul>`:''}
      <div id="issuance-block" data-type="${esc(type)}" data-id="${esc(id)}" data-accepted="${cur.state==='accepted'?'1':''}"></div>
      <h3 class="section-title">Add a review event</h3><div class="field-grid">
        <div><label for="review-state">Outcome</label><select id="review-state">${['submitted','reviewed','returned','accepted'].map(v=>`<option value="${v}" ${draft.state===v?'selected':''}>${esc(REVIEW_STATE_LABEL[v])}</option>`).join('')}</select></div>
        ${actorFields('review')||`<div><label for="review-role">Reviewer role</label><select id="review-role">${['author','reviewer','approver','other'].map(v=>`<option value="${v}" ${draft.reviewer_role===v?'selected':''}>${esc(v)}</option>`).join('')}</select></div>
        <div class="wide"><label for="review-name">Reviewer name</label><input id="review-name" maxlength="120" value="${esc(draft.reviewer_name)}"></div>`}
        <div class="wide"><label for="review-notes">Notes</label><textarea id="review-notes" rows="2" maxlength="4000">${esc(draft.notes)}</textarea></div>
        ${flags.length?`<div class="wide"><label>Open review flags — each needs a disposition before acceptance</label><div class="flag-dispositions">${flags.map(f=>`<div class="flag-row"><b>STEP ${f.step} · ${esc(f.title)}</b>${f.kind==='evidence'?' <small class="muted">missing mandatory basis: state the evidence or return the record</small>':''}<div class="field-grid"><div><select data-dispo="${esc(f.code)}"><option value="">— not dispositioned —</option>${(f.kind==='evidence'?['justified','needs_change']:['accepted_as_is','justified','needs_change']).map(v=>`<option value="${v}" ${(draft.dispositions[f.code]?.disposition||'')===v?'selected':''}>${esc(v.replaceAll('_',' '))}</option>`).join('')}</select></div><div class="wide"><input data-dispo-note="${esc(f.code)}" maxlength="2000" placeholder="${f.kind==='evidence'?'Note (required): the evidence for this input, or what must change':'Note (required for justified / needs change)'}" value="${esc(draft.dispositions[f.code]?.note||'')}"></div></div></div>`).join('')}</div></div>`:'<p class="field-help wide">No open review flags on this record.</p>'}
        <div class="wide method-actions"><button type="button" class="button primary" id="review-submit">Record review</button><span id="review-error" class="field-help"></span></div>
      </div></div></div>`;
    const actor=state.session&&state.session.user;if(actor){draft.reviewer_name=actor.display_name;draft.reviewer_role=actor.engineering_role||'other';}ownerChanged('review');   // 0.99.67: baseline at creation, after the prefill
    $('#review-state').onchange=e=>{draft.state=e.target.value;};if($('#review-role'))$('#review-role').onchange=e=>{draft.reviewer_role=e.target.value;};
    if($('#review-name'))$('#review-name').oninput=e=>{draft.reviewer_name=e.target.value;};$('#review-notes').oninput=e=>{draft.notes=e.target.value;};
    host.querySelectorAll('[data-dispo]').forEach(el=>el.onchange=()=>{draft.dispositions[el.dataset.dispo]={...(draft.dispositions[el.dataset.dispo]||{}),disposition:el.value};});
    host.querySelectorAll('[data-dispo-note]').forEach(el=>el.oninput=()=>{draft.dispositions[el.dataset.dispoNote]={...(draft.dispositions[el.dataset.dispoNote]||{}),note:el.value};});
    refreshIssuanceBlock();
    $('#review-submit').onclick=async()=>{
      const dispositions=Object.entries(draft.dispositions).filter(([,d])=>d.disposition).map(([code,d])=>({code,disposition:d.disposition,note:d.note||''}));
      cardTurn('reviewTurn');                                                                      // a write invalidates every pending read
      const sent=sentFields(draft,['state','reviewer_name','reviewer_role','notes','dispositions']); // 0.99.54 (R-82): what this write carried
      try{await api(`/api/reviews/${type}/${id}`,{method:'POST',body:JSON.stringify({state:draft.state,reviewer_name:draft.reviewer_name,reviewer_role:draft.reviewer_role,notes:draft.notes,dispositions})});
        clearSent(draft,sent,freshReviewDraft(id));                                              // only what was sent and is unchanged since; never another record's draft
        status('Review recorded');if(cardShows(host,type,id)){if(type==='assessment')await refreshWorkspace();if(cardShows(host,type,id))refreshReviewCard();}}
      catch(e){const m=e.message||String(e);if(cardShows(host,type,id)&&$('#review-error'))$('#review-error').textContent=m;else status('Review not recorded: '+m);}
    };
  }catch(e){if(cardCurrent('reviewTurn',turn,host,type,id))host.innerHTML='';}
}
async function refreshIssuanceBlock(){
  const host=$('#issuance-block');if(!host||!host.dataset)return;
  const type=host.dataset.type,id=host.dataset.id,accepted=!!host.dataset.accepted,turn=cardTurn('issuanceTurn');
  try{
    const r=await api(`/api/issuances/${type}/${id}`);
    if(!cardCurrent('issuanceTurn',turn,host,type,id))return;                                   // 0.99.52 (R-79): superseded or for another record
    const rows=(r.issuances||[]).slice().reverse();
    const list=rows.length?`<ul class="review-history" id="issuance-list">${rows.map(i=>`<li><b>${i.superseded_by?'SUPERSEDED':'ISSUED'} ${esc(i.id.slice(0,8).toUpperCase())}</b> · ${esc(i.conclusion_title)} · ${esc(i.issuer_name)} (${esc(i.issuer_role)}) · ${esc(String(i.created_at).slice(0,19).replace('T',' '))} UTC${i.firm_reference?` · ref ${esc(i.firm_reference)}`:''}${i.supersedes?`<br><small>supersedes ${esc(i.supersedes.slice(0,8).toUpperCase())}: ${esc(i.supersede_reason||'')}</small>`:''}<br><small>HTML SHA-256 ${esc(i.html_sha256.slice(0,16))}… ${i.pdf_sha256?`· PDF ${esc(i.pdf_sha256.slice(0,16))}…`:'· no PDF at issuance'}</small><br><a href="/api/issued/${encodeURIComponent(i.id)}/package.html" target="_blank" rel="noopener">Issued package ↗</a>${i.pdf_sha256?` · <a href="/api/issued/${encodeURIComponent(i.id)}/package.pdf" target="_blank" rel="noopener">PDF ↓</a>`:''}</li>`).join('')}</ul>`:'';
    const rend=r.rendition?`<p class="plain-note" id="issuance-rendition">${r.rendition.identical?'A re-render of the issued package today is byte-identical to the issued bytes (prints of the record are RENDITIONS of it).':'A re-render of the issued package today differs from the issued bytes (template, policy revision or data changed); the issued bytes are unchanged.'}</p>`:'';
    const draft=state.issuanceDraft&&state.issuanceDraft.id===id?state.issuanceDraft:freshIssuanceDraft(id);
    state.issuanceDraft=draft;ownerChanged('issuance');const current=r.current;const actor=state.session&&state.session.user;
    const form=accepted?`<h3 class="section-title">${current?'Issue again (supersedes the current package)':'Issue the package'}</h3><div class="field-grid">
      <div><label for="issuance-conclusion">Engineer's conclusion</label><select id="issuance-conclusion">${(r.conclusions||[]).map(c=>`<option value="${esc(c.code)}" ${draft.conclusion===c.code?'selected':''}>${esc(c.title)}</option>`).join('')}</select></div>
      <div><label for="issuance-ref">Firm reference</label><input id="issuance-ref" maxlength="200" value="${esc(draft.firm_reference)}"></div>
      <div class="wide"><label for="issuance-text">Conclusion text (printed verbatim as the engineer's statement)</label><textarea id="issuance-text" rows="2" maxlength="4000">${esc(draft.conclusion_text)}</textarea></div>
      ${actor?'':`<div class="wide"><label for="issuance-issuer">Issuer name (open workspace: recorded as typed, not verifiable)</label><input id="issuance-issuer" maxlength="120" value="${esc(draft.issuer_name)}"></div>`}
      ${current?`<div class="wide"><label for="issuance-reason">Reason for superseding ${esc(current.id.slice(0,8).toUpperCase())}</label><input id="issuance-reason" maxlength="2000" value="${esc(draft.supersede_reason)}"></div>`:''}
      <div class="wide method-actions"><button type="button" class="button primary" id="issuance-submit">Issue package</button><span id="issuance-error" class="field-help"></span></div></div>
      <p class="field-help">An issuance binds the record, engine, source, template, review, policy and comments to stored package bytes; the application's disposition stays "not evaluated" and the conclusion is the engineer's.</p>`
      :'<p class="plain-note">Issuance needs an accepted record (design §6).</p>';
    host.innerHTML=`<h3 class="section-title">Issuance</h3>${list||'<p class="plain-note">No issued package yet.</p>'}${rend}${form}`;
    if($('#issuance-conclusion'))$('#issuance-conclusion').onchange=e=>{draft.conclusion=e.target.value;};
    if($('#issuance-ref'))$('#issuance-ref').oninput=e=>{draft.firm_reference=e.target.value;};
    if($('#issuance-text'))$('#issuance-text').oninput=e=>{draft.conclusion_text=e.target.value;};
    if($('#issuance-issuer'))$('#issuance-issuer').oninput=e=>{draft.issuer_name=e.target.value;};
    if($('#issuance-reason'))$('#issuance-reason').oninput=e=>{draft.supersede_reason=e.target.value;};
    if($('#issuance-submit'))$('#issuance-submit').onclick=async()=>{
      const body={conclusion:draft.conclusion,conclusion_text:draft.conclusion_text,firm_reference:draft.firm_reference,...(actor?{}:{issuer_name:draft.issuer_name}),...(current?{supersedes:current.id,supersede_reason:draft.supersede_reason}:{})};
      cardTurn('issuanceTurn');                                                                    // a write invalidates every pending read
      const sent=sentFields(draft,['conclusion','conclusion_text','firm_reference','issuer_name','supersede_reason']); // 0.99.54 (R-82)
      try{await api(`/api/issuances/${type}/${id}`,{method:'POST',body:JSON.stringify(body)});
        clearSent(draft,sent,freshIssuanceDraft(id));                                            // only what was sent and is unchanged since; never another record's draft
        status('Package issued');if(cardShows(host,type,id))refreshIssuanceBlock();}
      catch(e){const m=e.message||String(e);if(cardShows(host,type,id)&&$('#issuance-error'))$('#issuance-error').textContent=m;else status('Package not issued: '+m);}
    };
  }catch(e){if(cardCurrent('issuanceTurn',turn,host,type,id))host.innerHTML='';}
}
// 0.99.52 (Codex R-79): a card refresh may write its host only if it is still the latest refresh of that card and the host still shows the
// same record. Reply/Resolve start one read and a saved comment another; without this a slower pre-save response replaced the saved reply.
function cardTurn(key){return state[key]=(state[key]||0)+1;}
function cardCurrent(key,turn,host,type,id){return turn===state[key]&&cardShows(host,type,id);}
// 0.99.53 (Codex R-81): a write's completion is bound to the record that started it; its draft is the one it was given, and it refreshes
// or reports into the card only while that card still shows the same record. A save on A never touches what is being typed on B.
function cardShows(host,type,id){return host.isConnected&&host.dataset.type===type&&host.dataset.id===id;}
// 0.99.54 (Codex R-82): the form edits its draft object in place, so a completed write cannot tell by identity whether the user typed
// after Submit. The write snapshots the fields it carried and, on success, resets only those whose value is still what it sent; text
// typed while the save was pending stays in the draft (review and issuance since 0.99.54; the comments card keeps its text and thread
// target as one composition, see its submit handler, R-81/R-83).
function sentFields(draft,keys){const s={};for(const k of keys)s[k]=JSON.stringify(draft[k]);return s;}
function clearSent(draft,sent,fresh){for(const k in sent)if(JSON.stringify(draft[k])===sent[k])draft[k]=fresh[k];}
function freshReviewDraft(id){return {id,state:'reviewed',reviewer_name:'',reviewer_role:'reviewer',notes:'',dispositions:{}};}
function freshIssuanceDraft(id){return {id,conclusion:'fit_with_conditions',conclusion_text:'',firm_reference:'',issuer_name:'',supersede_reason:''};}
async function refreshCommentsCard() {
  const host=$('#comments-card');if(!host||!host.dataset)return;
  const type=host.dataset.type,id=host.dataset.id,turn=cardTurn('commentsTurn');
  try{
    const r=await api(`/api/comments/${type}/${id}`);
    if(!cardCurrent('commentsTurn',turn,host,type,id))return;                                   // superseded or for another record
    const draft=state.commentDraft&&state.commentDraft.id===id?state.commentDraft:{id,body:'',author_name:state.reviewDraft?.reviewer_name||'',author_role:'reviewer',anchor_step:'',anchor_label:'',parent_id:null,resolves:null,targetTurn:0};
    state.commentDraft=draft;
    const anchor=c=>c.anchor_step?`STEP ${c.anchor_step}${c.anchor_label?' · '+esc(c.anchor_label):''}`:(c.anchor_label?esc(c.anchor_label):'General');
    const when=c=>esc(String(c.created_at).slice(0,16).replace('T',' '))+' UTC';
    const thread=t=>`<li class="comment-thread ${t.resolved_by?'resolved':''}" data-thread="${esc(t.id)}"><div class="comment-head"><b>${anchor(t)}</b> · ${esc(t.author_name)} (${esc(t.author_role)}) · ${when(t)}${t.resolved_by?` · <span class="ok">resolved by ${esc(t.resolved_by.author_name)}</span>`:' · <span class="muted">open</span>'}</div><p>${esc(t.body)}</p>${t.replies.map(x=>`<p class="comment-reply">↳ <b>${esc(x.author_name)}</b> (${esc(x.author_role)}), ${when(x)}: ${esc(x.body)}</p>`).join('')}${t.resolved_by?`<p class="comment-reply ok">✓ ${esc(t.resolved_by.body)}</p>`:''}<div class="method-actions"><button type="button" class="link-button" data-reply="${esc(t.id)}">Reply</button>${t.resolved_by?'':`<button type="button" class="link-button" data-resolve="${esc(t.id)}">Resolve</button>`}</div></li>`;
    host.innerHTML=`<div class="card" id="comments-state-card"><div class="card-head"><h2>Comments</h2><span class="chip ${r.summary.open?'amber':''}">${r.summary.threads?`${r.summary.open} OPEN OF ${r.summary.threads}`:'NONE'}</span></div><div class="card-body basis-form">
      ${r.threads.length?`<ol class="comment-list">${r.threads.map(thread).join('')}</ol>`:'<p class="plain-note">No comments yet. Comments are appended to the record, anchored to a report STEP or section, and printed as an appendix; the record itself never changes.</p>'}
      <h3 class="section-title">${draft.parent_id?'Reply':draft.resolves?'Resolve the thread':'New comment'}${draft.parent_id||draft.resolves?` <button type="button" class="link-button" id="comment-cancel">cancel</button>`:''}</h3><div class="field-grid">
        <div><label for="comment-step">Anchor STEP (1–12, optional)</label><select id="comment-step"><option value="">General</option>${Array.from({length:12},(_,i)=>i+1).map(n=>`<option value="${n}" ${String(draft.anchor_step)===String(n)?'selected':''}>STEP ${n}</option>`).join('')}</select></div>
        <div><label for="comment-label">Section (optional)</label><input id="comment-label" maxlength="120" value="${esc(draft.anchor_label||'')}"></div>
        ${actorFields('comment')||`<div><label for="comment-name">Name</label><input id="comment-name" maxlength="120" value="${esc(draft.author_name||'')}"></div>
        <div><label for="comment-role">Role</label><select id="comment-role">${['author','reviewer','approver','other'].map(v=>`<option value="${v}" ${draft.author_role===v?'selected':''}>${esc(v)}</option>`).join('')}</select></div>`}
        <div class="wide"><label for="comment-body">Comment</label><textarea id="comment-body" rows="3" maxlength="4000">${esc(draft.body||'')}</textarea></div>
        <div class="wide method-actions"><button type="button" class="button primary" id="comment-submit">Add comment</button><span id="comment-error" class="field-help"></span></div></div></div></div>`;
    $('#comment-step').onchange=e=>{draft.anchor_step=e.target.value;};$('#comment-label').oninput=e=>{draft.anchor_label=e.target.value;};
    const cactor=state.session&&state.session.user;if(cactor){draft.author_name=cactor.display_name;draft.author_role=cactor.engineering_role||'other';}ownerChanged('comment');   // 0.99.67 (Codex R-85): before Reply/Resolve can mutate it
    if($('#comment-name'))$('#comment-name').oninput=e=>{draft.author_name=e.target.value;};if($('#comment-role'))$('#comment-role').onchange=e=>{draft.author_role=e.target.value;};$('#comment-body').oninput=e=>{draft.body=e.target.value;};
    // 0.99.55 (Codex R-83): every explicit choice of a thread target (Reply, Resolve, cancel) counts, even one that re-selects the same thread.
    const chooseTarget=(parent_id,resolves)=>{draft.parent_id=parent_id;draft.resolves=resolves;draft.targetTurn=(draft.targetTurn||0)+1;refreshCommentsCard();queueBannerRefresh();};   // 0.99.67: a target command is an edit the notice must follow
    host.querySelectorAll('[data-reply]').forEach(b=>b.onclick=()=>chooseTarget(b.dataset.reply,null));
    host.querySelectorAll('[data-resolve]').forEach(b=>b.onclick=()=>chooseTarget(null,b.dataset.resolve));
    if($('#comment-cancel'))$('#comment-cancel').onclick=()=>chooseTarget(null,null);
    $('#comment-submit').onclick=async()=>{
      const body={body:draft.body,author_name:draft.author_name,author_role:draft.author_role,anchor_step:draft.anchor_step?Number(draft.anchor_step):null,anchor_label:draft.anchor_label||null,parent_id:draft.parent_id,resolves:draft.resolves};
      cardTurn('commentsTurn');                                                                    // a write invalidates every pending read
      const sent={body:draft.body,targetTurn:draft.targetTurn||0};                             // 0.99.53 (R-81) / 0.99.55 (R-83): the composition this write carried
      const submitted={author_name:draft.author_name,author_role:draft.author_role,anchor_step:draft.anchor_step,anchor_label:draft.anchor_label};   // 0.99.68: the UI values this write carried
      try{await api(`/api/comments/${type}/${id}`,{method:'POST',body:JSON.stringify(body)});
        // The text and its thread target are one composition. The text is cleared only if unchanged since it was sent; the target only when
        // the text was unchanged AND no Reply/Resolve/cancel was chosen since, so a reply typed while the save was pending stays a reply and
        // a target chosen again (even the same thread) is kept. Never another record's draft.
        if(draft.body===sent.body){draft.body='';if((draft.targetTurn||0)===sent.targetTurn){draft.parent_id=null;draft.resolves=null;}}
        setOwnerBaseline('comment',{...submitted,body:'',parent_id:null,resolves:null},draft);        // 0.99.67/0.99.68: what was sent is clean, for this draft only; late edits stay listed
        status('Comment added');if(cardShows(host,type,id))refreshCommentsCard();}
      catch(e){const m=e.message||String(e);if(cardShows(host,type,id)&&$('#comment-error'))$('#comment-error').textContent=m;else status('Comment not saved: '+m);}
    };
  }catch(e){if(cardCurrent('commentsTurn',turn,host,type,id))host.innerHTML='';}
}
async function refreshReviewFlags() {
  const host=$('#review-flags');if(!host)return;
  if(!state.example){host.innerHTML='';return;}
  if(!state.snapshot&&state.inputCheck&&!state.inputCheck.complete){host.innerHTML='';return;}   // flags need a complete request
  const seq=state.flagsSeq=(state.flagsSeq||0)+1;
  try{
    const basis=state.snapshot?.context?.basis||state.basis||{};
    const payload=JSON.stringify({calculation:state.snapshot?.request||requestPayload(),basis});
    const [r,pc]=await Promise.all([api('/api/review-flags',{method:'POST',body:payload}),api('/api/policy/check',{method:'POST',body:payload})]);
    // Overlapping refreshes: only the latest one, for the card still on the page, may write it.
    if(seq!==state.flagsSeq||!host.isConnected)return;
    const flags=r.review_flags||[];state.policyChecks=pc;
    const policyHtml=pc.checks.length?`<h3 class="section-title">Workspace policy · ${esc(pc.policy_name)}</h3><ul class="flag-list policy-list">${pc.checks.map(c=>`<li class="${c.status}"><b>${c.status==='satisfied'?'✓':'✗'} ${esc(c.title)}</b>${c.status==='satisfied'?'':' <span class="chip red">BLOCKS SAVE</span>'}<br>${esc(c.reason)}</li>`).join('')}</ul>`:`<p class="plain-note">Workspace policy "${esc(pc.policy_name)}": no requirements in force.</p>`;
    host.innerHTML=`<div class="card" id="review-flags-card"><div class="card-head"><h2>Review flags</h2><span class="chip ${flags.length?'amber':''}">${flags.length?flags.length+' OPEN':'NONE'}</span></div><div class="card-body">${flags.length?`<p class="plain-note">Each flag names a STEP input without a recorded basis. A deliverable record should carry none.</p><ul class="flag-list">${flags.map(f=>`<li><b>STEP ${f.step} · ${esc(f.title)}</b><br>${esc(f.detail)}</li>`).join('')}</ul>`:'<p class="plain-note">Every STEP input of this calculation carries a recorded basis.</p>'}${policyHtml}</div></div>`;
    const screen=$('#screening-results');if(screen)screen.outerHTML=screeningResults();
  }catch(e){if(seq===state.flagsSeq&&host.isConnected)host.innerHTML='';}
}
function bindBasis() {
  if($('#save-template'))$('#save-template').onclick=()=>openTemplateDialog();
  if($('#procedure-card'))bindProcedureCard();
  if($('#review-flags'))refreshReviewFlags();
  if($('#basis-create'))$('#basis-create').onclick=()=>showDraftDialog(state.draft?.project_id);
  bindDatasheet();bindRemediation();
  const form=$('#basis-form');if(!form)return;
  form.onsubmit=e=>e.preventDefault();
  if($('#basis-material-edit'))$('#basis-material-edit').onclick=()=>{state.tab='properties';render();queueMicrotask(()=>{const el=$('#material-designation');if(el)el.focus();});};   // 0.99.69; 0.99.72: the editor is Material & stress
  form.oninput=e=>{
    if((!state.draft&&!state.pending)||state.busy)return;
    if(e.target.name==='title')state.title=e.target.value;else state.basis[e.target.name]=e.target.value;
    invalidate();savePending();
  };
  document.querySelectorAll('[data-revision]').forEach(b=>b.onclick=()=>{
    if(!mayLeave())return;
    const previous=state.revisions.find(r=>r.revision===Number(b.dataset.revision));
    state.title=previous.title;state.basis=clone(previous.basis);state.inputs=clone(previous.calculation.inputs);
    state.example=exampleById(previous.calculation.example_id);loadOptions(previous.calculation);
    invalidate();render();status(`Revision ${previous.revision} copied into the editor · save to create revision ${state.draft.revision+1}`);
  });
}
function comparisonTable(rows) {
  const c=state.comparison;
  return `<div class="scroll-table"><table class="trace-table comparison-table"><thead><tr><th>Quantity / unit</th>${c.runs.map((r,i)=>`<th>${esc(r.name)}<br><small>${i===0?'BASELINE':'DIFFERENCE FROM BASELINE'} · engine ${esc(r.engine_version)}<br>${esc(r.coefficient_mode)} coefficients · ${esc(r.fad_status.replaceAll('_',' '))}<br>Applicability: ${esc((r.applicability_status||'not_recorded').replaceAll('_',' '))}<br>Material: ${esc(r.material_mode||'supplied')} · residual: ${esc(r.residual_mode||'uniform')} · secondary: ${esc(r.secondary_mode||'none')}<br>Crack: ${esc(r.crack_orientation||'longitudinal')} · length ${esc(r.crack_length||'finite')} · Pressure SIF: ${esc((r.pressure_sif||'example_g0').replaceAll('_',' '))}<br>Pressure reference: ${esc(r.pressure_reference.replaceAll('_',' '))}<br>${Object.entries(r.constraints||{}).map(([k,v])=>k+': '+v.replaceAll('_',' ')).map(esc).join(' · ')}<br>${esc(new Date(r.created_at).toLocaleString())} · ${r.id.slice(0,8)}${r.draft_revision?' · rev '+r.draft_revision:''}</small></th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr><td>${esc(row.label)}<small>${esc(row.unit)}</small></td>${row.values.map((value,i)=>`<td class="mono">${fmt(value,6)}${i?`<small>Δ ${row.delta[i]>=0?'+':''}${fmt(row.delta[i],6)}</small>`:''}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function compareView() {
  const c=state.comparison;
  return `<div class="comparison-layout"><div class="card"><div class="card-head"><h2>Compare saved runs</h2><button id="compare-go" class="button primary">Compare selected</button></div><div class="source-note">Select 2–4 runs from the same example. Selection order sets the baseline. Values are converted to consistent units before comparing.</div>${state.runs.length?state.runs.map(r=>{const index=state.selectedRuns.indexOf(r.id);return `<label class="run-picker"><input type="checkbox" data-compare="${r.id}" ${index>=0?'checked':''}><span>${index>=0?`<b>${index===0?'Baseline':index+1} · </b>`:''}${esc(r.name)}<small>${esc(new Date(r.created_at).toLocaleString())} · ${r.id.slice(0,8)} <a target="_blank" rel="noopener" href="/api/assessments/${r.id}/report">Open report</a></small></span></label>`;}).join(''):'<div class="empty-result" id="compare-empty"><p>Save at least two runs of the same example to compare inputs and results side by side.</p><button type="button" class="button primary" id="compare-save">Save current run</button></div>'}</div>${c?`<div class="card"><div class="card-head"><h2>Partial result comparison</h2><span class="chip amber">NO FFS DISPOSITION</span></div>${comparisonTable(c.results)}<div class="source-note">${c.notes.map(esc).join('<br>')}<br>${c.runs.map((r,i)=>esc((i+1)+'. '+r.name+': '+r.coefficient_source)).join('<br>')}</div></div><div class="card"><div class="card-head"><h2>Input comparison · normalized units</h2></div>${comparisonTable(c.inputs)}</div>`:''}</div>`;
}
function bindComparison() {
  if($('#compare-save'))$('#compare-save').onclick=()=>{if(state.result)$('#save').click();else status('Run the calculation first, then save it');};
  document.querySelectorAll('[data-compare]').forEach(el=>el.onchange=()=>{
    if(el.checked)state.selectedRuns.push(el.dataset.compare);else state.selectedRuns=state.selectedRuns.filter(id=>id!==el.dataset.compare);
    state.comparison=null;render();
  });
  $('#compare-go').onclick=()=>perform(async()=>{
    state.comparison=await api('/api/compare',{method:'POST',body:JSON.stringify({assessment_ids:state.selectedRuns})});render();
    status('Saved runs compared · units normalized · partial results only');
  });
}
function renderHistory() {
  $('#save-count').textContent=state.runs.length;
  $('#history').innerHTML=state.runs.length?state.runs.slice(0,12).map(r=>`<button class="history-item" data-snapshot="${r.id}">${esc(r.name)}${r.review_state&&r.review_state!=='unreviewed'?` <span class="flag-badge ${r.review_state==='accepted'?'ok':''}">${esc(REVIEW_STATE_LABEL[r.review_state]||r.review_state)}</span>`:''}${r.review_flags?.length?` <span class="flag-badge" title="${esc(r.review_flags.map(f=>f.title).join('; '))}">${r.review_flags.length} flag${r.review_flags.length>1?'s':''}</span>`:''}<small>${esc([projectName(r.project_id),new Date(r.created_at).toLocaleDateString()].filter(Boolean).join(' · '))}</small></button>`).join(''):'<p class="empty-nav">Your saved runs appear here.</p>';
  document.querySelectorAll('#history [data-snapshot]').forEach(b=>b.onclick=()=>openSnapshot(b.dataset.snapshot));
}
async function openSnapshot(id) {
  if(!mayLeave())return;
  await perform(async()=>{
    const record=await api(`/api/assessments/${id}`);
    state.generation++;state.toolSession=null;state.example=exampleById(record.request.example_id);
    state.inputs=clone(record.request.inputs);state.result=record.result;state.snapshot=record;state.draft=null;state.dirty=false;state.persistedAt=state.editGeneration||0;detachSample();state.journeyStep=null;   // 0.99.43 (C1)
    state.title=record.name;state.basis=clone(record.context?.basis||{});state.revisions=[];state.tab='assessment';state.studyCase=null;
    loadOptions(record.request);captureLookup();state.mode='workspace';
    renderNav();renderWorkspaceNav();render();status(`Saved run · ${record.name} · ${new Date(record.created_at).toLocaleString()}`);
  });
}
// ---- 0.94.0: a new assessment from scratch (W1–W13, EDR-H31). No template: the user describes the flaw, the solution guide offers
// the routes, and the form opens on the chosen route with blank inputs. Nothing is stored until the first Run or Save; the work in
// progress is kept in this browser so a reload loses nothing.
function exampleById(id){return state.catalog.examples.find(e=>e.id===id)||(state.catalog.families||[]).find(e=>e.id===id);}
const NEW_DECLARATION={component:'cylinder',crack:'surface',orientation:'longitudinal',extent:'finite',surface:'inside',loading:'pressure',joint:'none',attachment:null,shell:null};
const PENDING_KEY='ffs-new-assessment';
function normalizeDeclaration(d){
  if(d.component==='fillet_tee_joint'&&!d.attachment)d.attachment='flat_plate';
  if(d.component!=='fillet_tee_joint')d.attachment=null;
  if(d.component==='nozzle'){d.shell=d.shell||'cylinder';d.nozzle_position=d.nozzle_position||'G';if(d.nozzle_position==='G')d.crack='corner';else if(d.crack==='corner')d.crack='surface';}
  else{d.shell=null;delete d.nozzle_position;if(d.crack==='corner'&&d.component!=='plate_with_hole')d.crack='surface';}
  // 0.99.38 (UI-005/013, EDR-H78): facts the location fixes are set, not left to a default the method would contradict.
  if(d.component==='nozzle'&&d.nozzle_position==='A')d.orientation='circumferential';
  if(d.component==='nozzle'&&d.nozzle_position==='B')d.orientation='longitudinal';
  if(d.component==='fillet_tee_joint'&&d.attachment==='longitudinal_cylinder')d.orientation='longitudinal';
  if(d.component==='fillet_tee_joint'&&d.attachment==='circumferential_cylinder')d.orientation='circumferential';
  if(d.component==='ring_stiffened_cylinder'){d.orientation='circumferential';d.extent='full';}
  if(d.crack==='corner')d.extent='finite';             // 0.99.42 (R-61): a corner crack (hole or nozzle) is finite by its geometry
  return d;
}
function declarationFields(d,prefix,offered){
  // 0.99.49 (owner feedback, EDR-H90): a loading no route for this flaw takes is said so in the list, not discovered after choosing it
  const loadings=[['pressure','Pressure'],['membrane_bending','Membrane and bending'],['polynomial','Stress polynomial'],['force_moment','Force and moment']].map(([v,t])=>[v,offered&&!offered.includes(v)?t+' · not offered for this flaw':t]);
  const opt=(k,label,vals)=>`<div><label for="${prefix}-${k}">${esc(label)}</label><select id="${prefix}-${k}" data-${prefix}="${k}">${vals.map(([v,t])=>`<option value="${v}" ${String(d[k]??'')===v?'selected':''}>${esc(t)}</option>`).join('')}</select></div>`;
  return `<div class="field-grid">${opt('component','Component',[['cylinder','Cylinder'],['sphere','Sphere'],['plate','Flat plate'],['nozzle','Nozzle'],['bar','Round bar'],['bolt','Bolt'],['ring_stiffened_cylinder','Ring-stiffened cylinder'],['fillet_tee_joint','Fillet-weld tee joint / tee junction'],['elbow','Elbow or pipe bend'],['plate_with_hole','Plate with a hole']])}
    ${opt('crack','Crack',[['surface','Surface'],['through_wall','Through-wall'],['embedded','Embedded'],['corner','Corner (nozzle corner, or at a hole)']])}${opt('orientation','Orientation',[['longitudinal','Longitudinal'],['circumferential','Circumferential']])}
    ${opt('extent','Extent',[['finite','Finite length'],['full','360° / infinite length']])}${opt('surface','Surface',[['inside','Inside'],['outside','Outside']])}
    ${opt('loading','Loading',loadings)}
    ${opt('joint','Weld joint at the flaw',jointsFor(d.component,d.joint).map(k=>[k,JOINTS[k]]))}
    ${d.component==='fillet_tee_joint'?opt('attachment','Tee junction (9B.12.2)',[['flat_plate','Flat plate'],['longitudinal_cylinder','Longitudinal cylinder'],['circumferential_cylinder','Circumferential cylinder'],['sphere','Sphere']]):''}
    ${d.component==='nozzle'?opt('nozzle_position','Crack position (Figure 9B.26)',[['G','G · nozzle corner'],['A','A · nozzle neck, circumferential'],['B','B · nozzle neck, longitudinal'],['C_E','C and E · shell or run pipe'],['D_F','D and F · shell or run pipe']])+opt('shell','Nozzle shell',[['cylinder','Cylinder'],['sphere','Sphere'],['plate','Plate']]):''}</div>
    ${SHELL_JOINTS.includes(d.joint)&&SHELL_COMPONENTS.includes(d.component)?`<p class="field-help" id="${prefix}-joint-help">A weld or flaw at an angle (for example a spiral seam): the flaw length is taken as measured (9.3.6.2 Option 1) or projected onto the principal-stress plane (Option 2, Eqs. 9.1–9.4) in the characterization step. Annex 9D gives seam (9D.6) and girth (9D.5) distributions only; which one represents an inclined weld is an engineering decision to record with its basis.</p>`:''}`;
}
const LOADING_WORDS={pressure:'pressure',membrane_bending:'membrane and bending',polynomial:'stress polynomial',force_moment:'force and moment'};
// 0.99.49 (owner feedback, EDR-H90): when a route for the flaw does not take the declared loading, say which routes take it and which loadings
// the others take, with one click to switch; the candidate list keeps its LOADING NOT OFFERED chip.
function loadingNote(g,d,prefix){
  if(!g||!g.offered_loadings||!(g.candidates||[]).length)return '';
  const cur=d.loading||'pressure',taking=g.candidates.filter(c=>c.status==='available'),not=g.candidates.filter(c=>c.status==='loading_not_supported');
  if(!not.length)return '';
  const words=l=>LOADING_WORDS[l]||l,list=a=>a.map(words).join(' or '),cap=t=>t.charAt(0).toUpperCase()+t.slice(1);
  const alts=[...new Set(not.flatMap(c=>c.supported_loadings||[]))].filter(l=>l!==cur&&g.offered_loadings.includes(l));
  const text=g.offered_loadings.includes(cur)
    ?`${cap(words(cur))} loading is taken by ${taking.map(c=>c.title).join(' and ')} only; ${not.map(c=>c.title).join(' and ')} take${not.length>1?'':'s'} ${list(not[0].supported_loadings||[])}.`
    :`${cap(words(cur))} loading is not offered for this flaw; the offered loadings are ${list(g.offered_loadings)}.`;
  return `<p class="field-help${g.offered_loadings.includes(cur)?'':' warn'}" id="${prefix}-loading-note">${esc(text)} ${alts.map(l=>`<button type="button" class="template-chip" data-${prefix}-loading="${esc(l)}">Use ${esc(words(l))}</button>`).join(' ')}</p>`;
}
// 0.99.31 (PE comment C-4): only the weld joints that occur on the declared component are offered; a value already recorded (a template,
// a saved declaration) stays visible so the dialog never shows a joint other than the one it will send.
const JOINTS={none:'No weld',longitudinal_seam:'Longitudinal seam',circumferential_girth:'Circumferential girth',tee_fillet:'Fillet-weld tee',nozzle_corner:'Nozzle corner joint',branch_connection:'Piping branch',repair:'Repair weld'};
const SHELL_COMPONENTS=['cylinder','sphere','elbow'],SHELL_JOINTS=['longitudinal_seam','circumferential_girth'];
function jointsFor(component,current){
  const list=SHELL_COMPONENTS.includes(component)?['none',...SHELL_JOINTS]:component==='nozzle'?['none','nozzle_corner','branch_connection']
    :['fillet_tee_joint','ring_stiffened_cylinder'].includes(component)?['none','tee_fillet']:['bar','bolt'].includes(component)?['none']:['plate','plate_with_hole'].includes(component)?['none',...SHELL_JOINTS,'repair']:Object.keys(JOINTS);
  return current&&!list.includes(current)?[...list,current]:list;
}
// 0.99.27 (EDR-H66): the assessment finder. Search, filters and one question at a time over the server's catalog (backend/finder.py);
// no model is called. A fact stays unknown until the user confirms it; a result opens the existing start dialog, a tool, a published
// example or a worked sample. Finding a route is not an applicability check, a calculation or an acceptance.
const FINDER_FACETS=['component','crack','orientation','loading','objective'],FINDER_MORE=['extent','surface','joint'],FINDER_DECL=['component','crack','orientation','extent','surface','loading','joint'];
const FINDER_KIND={route:'Assessment route',tool:'Calculator tool',example:'Published example',sample:'Worked sample',residual:'Residual stress',restriction:'Restriction',scope:'Outside Part 9'};
let finderTimer=null;
async function loadFinderCatalog(){if(!state.finderCatalog||state.finderCatalog.error){try{state.finderCatalog=await api('/api/finder');}catch(e){state.finderCatalog={error:e.message,facets:{}};}}}
function openFinder(query=''){
  if($('#start-dialog').open)$('#start-dialog').close();
  state.finder={query,facts:{},skipped:[],result:null,error:null,seq:0,reading:null,rseq:0,model:null};
  renderFinder();$('#finder-dialog').showModal();$('#finder-query').focus();
  loadFinderCatalog().then(()=>{if(!state.finder)return;renderFinder();if(query)findAssessments();});
}
function finderValue(facet,value){return state.finderCatalog?.facets?.[facet]?.values?.[value]||String(value).replaceAll('_',' ');}
function finderFacetLabel(facet){return state.finderCatalog?.facets?.[facet]?.label||facet;}
function queueFind(){clearTimeout(finderTimer);finderTimer=setTimeout(findAssessments,250);}
async function findAssessments(){
  const f=state.finder;if(!f)return;const seq=++f.seq,query=f.query,facts=JSON.stringify(f.facts);
  if(!f.query.trim()&&!Object.keys(f.facts).length){f.result=null;f.error=null;renderFinderResults();return;}
  try{
    const r=await api('/api/finder/search',{method:'POST',body:JSON.stringify({query,facts:f.facts,limit:12})});
    // a late answer never overwrites a newer description or fact: the request count and the exact words and facts must still hold
    if(state.finder!==f||seq!==f.seq||query!==f.query||facts!==JSON.stringify(f.facts))return;
    f.result=r;f.error=null;
  }catch(e){if(state.finder!==f||seq!==f.seq)return;f.result=null;f.error=e.message;}
  renderFinderResults();
}
// 0.99.29 (EDR-H68): "Read my description" asks the server's model (backend/finder_model.py) for proposed facts. A proposal is shown with
// the user's own words that support it and counts only when confirmed; a refusal or failure leaves search, filters and questions as they are.
async function readDescription(){
  const f=state.finder;if(!f||f.query.trim().length<3)return;const seq=++f.rseq;
  f.reading={pending:true};renderFinderResults();
  let r;
  try{r=await api('/api/finder/interpret',{method:'POST',body:JSON.stringify({query:f.query,facts:f.facts})});}
  catch(e){r={available:false,message:`${e.message} Search, filters and questions work as usual.`};}
  if(state.finder!==f||seq!==f.rseq)return;   // a late reading never replaces a newer description
  f.reading={...r,query:f.query};renderFinderResults();
}
function setFinderFact(facet,value,fromModel=false){
  const f=state.finder;if(value)f.facts[facet]=value;else delete f.facts[facet];
  if(fromModel&&f.reading?.model)f.model={model:f.reading.model,prompt_version:f.reading.prompt_version};
  f.skipped=f.skipped.filter(k=>k!==facet);f.result=null;   // a changed fact invalidates every result and selection made from the old ones
  renderFinder();findAssessments();
}
function renderFinder(){
  const f=state.finder,c=state.finderCatalog;if(!f)return;
  const sel=k=>{const fc=c?.facets?.[k];if(!fc)return '';return `<div><label for="finder-${k}">${esc(fc.label)}</label><select id="finder-${k}" data-finder-fact="${k}"><option value="">Not known</option>${Object.entries(fc.values).map(([v,t])=>`<option value="${esc(v)}" ${f.facts[k]===v?'selected':''}>${esc(t)}</option>`).join('')}</select></div>`;};
  $('#finder-form').innerHTML=`<div class="eyebrow">ASSESSMENT FINDER</div><h2 id="finder-title">Find the right assessment</h2>
    <p class="plain-note">Describe the flaw and what you need, or enter a solution code (KCSCLE1) or a clause (9.5.2). Words only suggest facts; a fact counts once you confirm it. A match is not an applicability check or an acceptance.</p>
    <div class="finder-search"><label class="sr-only" for="finder-query">Description, solution or clause</label><input id="finder-query" type="search" maxlength="500" value="${esc(f.query)}" placeholder="e.g. crack near a nozzle, need remaining life" autocomplete="off">${c?.interpretation?.enabled?'<button type="button" class="button" id="finder-read" title="A language model proposes facts from your words; you confirm each one">Read my description</button>':''}</div>
    ${c?.error?`<p class="field-help warn">The finder catalog could not be loaded: ${esc(c.error)}</p>`:''}
    <div class="field-grid finder-facets">${FINDER_FACETS.map(sel).join('')}</div>
    <details class="finder-more" ${FINDER_MORE.some(k=>f.facts[k])?'open':''}><summary>More facts (extent, cracked surface, weld)</summary><div class="field-grid finder-facets">${FINDER_MORE.map(sel).join('')}</div></details>
    <div id="finder-results"></div>
    <div class="dialog-actions"><small class="muted" id="finder-version">${c?.version?`Catalog ${esc(c.version)} · solution guide ${esc(c.guide_version)} · private templates not searched (deferred)`:''}</small><button type="button" class="button" id="finder-close">Close</button></div>`;
  renderFinderResults();
  // 0.99.30 (Codex review R-47): a changed description invalidates the pending search and the shown results at once, not when the
  // debounced request starts, so an answer to the old words can neither be accepted nor acted on under the new ones.
  $('#finder-query').oninput=e=>{f.query=e.target.value;f.skipped=[];f.seq++;f.result=null;f.error=null;if(f.reading){f.rseq++;f.reading=null;}renderFinderResults();queueFind();};
  if($('#finder-read'))$('#finder-read').onclick=readDescription;
  $('#finder-form').onsubmit=e=>{e.preventDefault();clearTimeout(finderTimer);findAssessments();};
  $('#finder-form').querySelectorAll('[data-finder-fact]').forEach(el=>el.onchange=()=>setFinderFact(el.dataset.finderFact,el.value));
  $('#finder-close').onclick=()=>{$('#finder-dialog').close();};
}
function finderSources(r){
  if(!r.sources?.length)return '';
  return `<small class="finder-sources">Sources: ${r.sources.map(s=>`<span title="${esc(s.title)}">${esc(s.source_id)}</span> <span class="muted">(${esc(s.implementation_status.replaceAll('_',' '))}; ${esc(s.qualification_status.replaceAll('_',' '))})</span>`).join(' · ')}</small>`;
}
function finderAction(r){
  const d=r.destination||{};
  if(d.action==='start')return `<button type="button" class="button primary" data-finder-start="${esc(r.id)}">Start assessment…</button>`;
  if(d.action==='tool'){
    if(d.needs_assessment&&!(state.mode==='workspace'&&(state.draft||state.pending)))return `<span class="muted">Works on an open assessment.</span> <button type="button" class="button" data-finder-start="${esc(r.id)}">Start an assessment first…</button>`;
    return `<button type="button" class="button" data-finder-tool="${esc(d.tab)}">Open tool</button>`;
  }
  if(d.action==='example')return `<button type="button" class="button" data-finder-example="${esc(d.example_id)}">View example</button>`;
  if(d.action==='sample')return `<button type="button" class="button" data-finder-sample="${esc(d.sample_id)}">Open worked sample</button>`;
  return '';
}
function renderFinderResults(){
  const f=state.finder,box=$('#finder-results');if(!f||!box)return;const r=f.result;
  const live=fn=>(...a)=>{if(state.finder===f&&f.result===r)fn(...a);};   // R-47: a card acts only while its result is the current one
  if(f.error){box.innerHTML=`<p class="field-help warn" id="finder-error">${esc(f.error)} Ordinary assessment start is unaffected.</p>`;return;}
  if(!r){box.innerHTML=`<p class="plain-note" id="finder-empty">${f.query.trim()||Object.keys(f.facts).length?'Searching…':'Results appear as you type or confirm facts.'}</p>`;return;}
  const rd=f.reading,proposals=(rd?.proposals||[]).filter(p=>!(p.facet in f.facts));
  const reading=!rd?'':rd.pending?'<p class="plain-note" id="finder-reading">Reading your description…</p>':!rd.available?`<p class="field-help" id="finder-reading" data-reason="${esc(rd.reason||'')}">${esc(rd.message)}</p>`:
    `<div class="finder-suggestions finder-reading" id="finder-reading"><span class="muted">Proposed from your words by a language model (${esc(rd.model)}), not yet confirmed:</span> ${proposals.map(p=>`<button type="button" class="template-chip" data-finder-model-confirm="${esc(p.facet)}:${esc(p.value)}" title="From your words: “${esc(p.evidence)}”">${esc(finderFacetLabel(p.facet))}: ${esc(p.label)} <span class="muted">“${esc(p.evidence)}”</span> · confirm</button>`).join(' ')||'<span class="muted">nothing further.</span>'}
      ${(rd.conflicts||[]).map(x=>`<p class="field-help warn" data-finder-conflict="${esc(x.facet)}">Your description gives more than one ${esc(finderFacetLabel(x.facet).toLowerCase())}: ${x.values.map(v=>esc(finderValue(x.facet,v))).join(' or ')}. ${esc(x.question)}</p>`).join('')}
      <small class="muted">${esc(rd.note)}</small></div>`;
  const sugg=r.suggestions.length?`<div class="finder-suggestions" id="finder-suggestions"><span class="muted">Suggested by your words, not yet confirmed:</span> ${r.suggestions.map(s=>`<button type="button" class="template-chip" data-finder-confirm="${esc(s.facet)}:${esc(s.value)}">${esc(finderFacetLabel(s.facet))}: ${esc(s.label)} · confirm</button>`).join(' ')}</div>`:'';
  const conflicts=r.conflicts.length?r.conflicts.map(x=>`<p class="field-help warn" data-finder-conflict="${esc(x.facet)}">Conflicting ${esc(finderFacetLabel(x.facet).toLowerCase())}: ${x.values.map(v=>esc(finderValue(x.facet,v))).join(' or ')}. ${esc(x.question)}</p>`).join(''):'';
  const asked=rd?.question&&!(rd.question.facet in f.facts)&&!f.skipped.includes(rd.question.facet)?rd.question:null;
  const q=asked||r.questions.find(x=>!f.skipped.includes(x.facet)&&!(x.facet in f.facts));
  const question=q?`<div class="finder-question" id="finder-question" data-facet="${esc(q.facet)}"><b>${esc(q.question)}</b><div class="template-chips">${Object.entries(state.finderCatalog?.facets?.[q.facet]?.values||{}).map(([v,t])=>`<button type="button" class="template-chip" data-finder-answer="${esc(q.facet)}:${esc(v)}">${esc(t)}</button>`).join('')}<button type="button" class="template-chip" data-finder-skip="${esc(q.facet)}">I don't know</button></div></div>`:'';
  const cards=r.results.map(x=>`<article class="finder-result" data-finder-result="${esc(x.id)}" data-label="${esc(x.label)}"><header><span class="chip finder-label-${esc(x.label)}">${esc(x.label_text)}</span><small class="muted">${esc(FINDER_KIND[x.kind]||x.kind)}</small></header>
      <h3>${esc(x.title)}</h3><p>${esc(x.summary)}</p>
      ${x.missing?.length?`<p class="field-help warn">Not yet known: ${x.missing.map(m=>esc(finderFacetLabel(m.facet).toLowerCase())).join(', ')}.</p>`:''}
      ${x.differences?.length?`<p class="field-help warn" data-finder-differences="${esc(x.id)}">This fixed worked case does not change to your facts. ${x.differences.map(d=>esc(d.text)).join(' ')}</p>`:''}
      ${x.required?.length?`<small>Needs: ${x.required.map(esc).join(' ')}</small>`:''}
      ${x.alternatives?.length?`<div class="finder-alternatives">Supported alternatives: ${x.alternatives.map(a=>a.destination.action==='tool'?`<button type="button" class="link-button" data-finder-tool="${esc(a.destination.tab)}">${esc(a.title)}</button>`:esc(a.title)).join(' · ')}</div>`:''}
      ${finderSources(x)}<div class="method-actions">${finderAction(x)}</div></article>`).join('');
  box.innerHTML=`${reading}${conflicts}${sugg}${question}${r.broad?`<p class="plain-note" id="finder-broad">${esc(r.broad)}</p>`:''}<p class="muted finder-count" id="finder-count">${r.total} found${r.exact?' · exact identifier':''}${r.total>r.results.length?` · showing ${r.results.length}`:''}</p>
    <div class="finder-results-list">${cards||'<p class="plain-note">Nothing in the catalog matches. Change the words or the facts, or start an assessment from the description fields.</p>'}</div><p class="field-help">${esc(r.note)}</p>`;
  box.querySelectorAll('[data-finder-confirm],[data-finder-answer]').forEach(b=>b.onclick=live(()=>{const [k,v]=(b.dataset.finderConfirm||b.dataset.finderAnswer).split(':');setFinderFact(k,v);}));
  box.querySelectorAll('[data-finder-model-confirm]').forEach(b=>b.onclick=()=>{const [k,v]=b.dataset.finderModelConfirm.split(':');setFinderFact(k,v,true);});
  box.querySelectorAll('[data-finder-skip]').forEach(b=>b.onclick=()=>{f.skipped.push(b.dataset.finderSkip);renderFinderResults();});
  box.querySelectorAll('[data-finder-start]').forEach(b=>b.onclick=live(()=>startFromFinder(r.results.find(x=>x.id===b.dataset.finderStart),r)));
  box.querySelectorAll('[data-finder-tool]').forEach(b=>b.onclick=live(()=>{$('#finder-dialog').close();openTool(b.dataset.finderTool);}));
  box.querySelectorAll('[data-finder-example]').forEach(b=>b.onclick=live(()=>{$('#finder-dialog').close();selectExample(b.dataset.finderExample);}));
  box.querySelectorAll('[data-finder-sample]').forEach(b=>b.onclick=live(()=>{$('#finder-dialog').close();startSample(b.dataset.finderSample);}));
}
// The start dialog from a finder result: the route's declaration with the confirmed facts, or (residual stress, a tool that needs an
// assessment) the confirmed facts alone. Every fact the finder did not establish is listed and must be checked before Start.
function startFromFinder(x,r){
  if(!x)return;const f=state.finder,d=x.destination||{};
  $('#finder-dialog').close();openStartDialog();if(!$('#start-dialog').open)return;
  const st=state.start;
  const decl=d.declaration?clone(d.declaration):{...clone(NEW_DECLARATION),...Object.fromEntries(FINDER_DECL.filter(k=>f.facts[k]).map(k=>[k,f.facts[k]]))};
  const confirm=d.declaration?[...(d.confirm||[])]:FINDER_DECL.filter(k=>!f.facts[k]);
  if(decl.component==='nozzle'&&!d.declaration)confirm.push('nozzle_position');
  Object.assign(st,{decl,chosen:d.route||null,guide:null,finder:{version:r.version,entry:x.id,title:x.title,confirm,confirmed:false,model:f.model}});
  normalizeDeclaration(st.decl);renderStart();fetchStartGuide();
}
// A calculator tool from the finder: in the open workspace, or a blank calculator session (the pressure method family, no inputs,
// no project and no draft). Nothing is saved unless the user saves a tool run.
// 0.99.30 (Codex review R-46): a blank session also clears every tool's cached form, result and save preview, and its forms start
// without example measurements (blankTool); a tool opened inside an open assessment keeps reusing that assessment's values.
const TOOL_STATE=['br','ch','circ','coa','em','fw','gl','growth','infinite','lbb','lc','nz','ph','pl','rg','sa','sph','te','throughWall','wf'].flatMap(k=>[k+'Form',k+'Result']);
const blankTool=()=>state.toolSession==='blank';
const per=(v,fn)=>v==null?null:fn(v);   // a value derived from an assessment input, or blank when there is none
async function openTool(tab){
  if(state.mode==='workspace'&&state.example){state.tab=tab;render();return;}
  if(!mayLeave())return;
  state.generation++;state.example=exampleById('new-pressure');
  state.inputs={unit_system:'US',inside_radius:null,thickness:null,depth:null,half_length:null,pressure:null,primary_stress:[0,0,0,0,0],residual_stress:null,yield_strength:null,toughness:null,temperature:null};
  state.result=null;state.draft=null;state.snapshot=null;state.pending=null;state.routeTitle=null;state.solutionRouteKey=null;detachSample();state.journeyStep=null;
  state.basis={};state.title='Calculator tools';state.dirty=false;state.persistedAt=state.editGeneration||0;state.revisions=[];
  clearRouteState();state.coefficients={mode:'table_9b'};state.coefficientsKept=null;state.hole=null;state.arbitrary=null;state.teeJunction=null;state.fadCurve=null;
  for(const k of TOOL_STATE)state[k]=null;state.multipleFlaws=null;state.multipleFlawResult=null;state.toolPreviews={};state.toolSession='blank';state.toolBaselines={};
  state.tab=tab;state.mode='workspace';clearError();renderNav();renderWorkspaceNav();render();
  status(`Calculator tools · ${tab} · inputs are entered here; nothing is saved unless you save the tool run`);
}
// 0.99.5: an outside-surface longitudinal cylinder crack starts from the outside families (new-pressure-outside / new-stress-outside).
const startable=c=>c.status==='available';
function openStartDialog(projectId,templateId){
  if((state.pending||state.dirty)&&!mayLeave())return;      // 0.99.39 (UI-009): a dirty saved draft is guarded too
  const t=templateId&&templateById(templateId);
  state.start={project_id:projectId||state.draft?.project_id||state.projects[0]?.id||'__new',new_project:'',title:'',units:t?t.calculation?.inputs?.unit_system||'US':state.inputs?.unit_system||'US',
               decl:t?clone(t.declaration):clone(NEW_DECLARATION),guide:null,chosen:t?templateRoute(t):null,template:t?t.id:null};
  renderStart();$('#start-dialog').showModal();fetchStartGuide();
}
async function fetchStartGuide(){
  const s=state.start,key=JSON.stringify(s.decl);
  try{
    const g=await api('/api/solution-guide',{method:'POST',body:key});
    if(JSON.stringify(state.start?.decl)!==key)return;
    let offered=(g.candidates||[]).filter(startable);
    // A component that does not take the declared loading (e.g. a plate under "pressure"): offer the first loading it does take,
    // unless the user chose the loading themselves.
    s.loadingNote=null;
    if(!offered.length&&s.lastChanged!=='loading'&&(g.candidates||[]).some(c=>c.status==='loading_not_supported')){
      for(const alt of ['membrane_bending','pressure','polynomial','force_moment'].filter(l=>l!==s.decl.loading)){
        const d={...s.decl,loading:alt},g2=await api('/api/solution-guide',{method:'POST',body:JSON.stringify(d)});
        if(JSON.stringify(state.start?.decl)!==key)return;
        if((g2.candidates||[]).some(startable)){
          const words={pressure:'pressure',membrane_bending:'membrane and bending',polynomial:'stress polynomial',force_moment:'force and moment'};
          s.loadingNote=`Loading set to ${words[alt]}: the solutions for this flaw do not take ${words[s.decl.loading]} loading.`;
          s.decl.loading=alt;Object.assign(g,g2);offered=(g.candidates||[]).filter(startable);break;
        }
      }
    }
    s.guide=g;
    if(!offered.some(c=>c.id===s.chosen))s.chosen=offered[0]?.id||null;
  }catch(e){s.guide={candidates:[],empty_reason:e.message};}
  if($('#start-dialog').open)renderStart();
}
// 0.99.39 (UI-007/024, EDR-H79): a template or a worked sample fixes the description and route it was made for. Changing either detaches
// it — the dialog then starts a plain new assessment from the user's description — and says so; nothing is re-applied afterwards.
function detachStartSource(s,what){
  if(!s.template&&!s.sample)return false;
  const name=s.template?`template “${templateById(s.template)?.name||''}”`:`worked sample “${sampleById(s.sample)?.name||''}”`;
  s.template=null;s.sample=null;s.detached=`The ${name} was detached because you changed ${what}; this starts a new assessment from your description.`;
  return true;
}
function startReady(){const s=state.start;return !!(s&&s.title.trim()&&s.chosen&&s.project_id&&(s.project_id!=='__new'||s.new_project.trim())&&(!s.finder||!s.finder.confirm.length||s.finder.confirmed));}
// 0.99.27: what the assessment finder carried into the dialog, and the facts it did not establish (checked before Start).
function startFinderNote(s){
  const DL={component:'component',crack:'crack',orientation:'orientation',extent:'extent',surface:'surface',loading:'loading',joint:'weld joint',nozzle_position:'crack position'};
  if(!s.finder)return `<p class="plain-note"><button type="button" class="link-button" id="start-open-finder">Not sure which solution applies? Find the right assessment</button></p>`;
  const c=s.finder.confirm,words=c.map(k=>DL[k]||k).join(', ');
  return `<div class="finder-note" id="start-finder-note"><b>From the assessment finder</b> (catalog ${esc(s.finder.version)}): ${esc(s.finder.title)}.
    ${c.length?` The finder did not establish the <b>${esc(words)}</b>; the values shown for them are the dialog's first options, not facts about this flaw. Check them below.
    <label class="inline-check"><input type="checkbox" id="start-finder-confirm" ${s.finder.confirmed?'checked':''}> I have checked the ${esc(words)} against the flaw</label>`:' Every fact the route depends on was confirmed in the finder.'}
    No numbers carry over: geometry, flaw size, loads and material are entered in the form.</div>`;
}
function renderStart(){
  const s=state.start,g=s.guide,cands=g?(g.candidates||[]):[],first=cands.find(startable);
  const word={not_implemented:'NOT AVAILABLE',tool_only:'TOOL ONLY',loading_not_supported:'LOADING NOT OFFERED'};
  const list=!g?'<p class="plain-note">Finding the solutions for this flaw…</p>':cands.length?cands.map(c=>`<label class="start-candidate ${startable(c)?'':'disabled'}"><input type="radio" name="start-route" value="${esc(c.id)}" ${s.chosen===c.id?'checked':''} ${startable(c)?'':'disabled'}><span><b>${esc(c.title)}</b>${first&&c.id===first.id?' <span class="chip">RECOMMENDED</span>':''}${startable(c)?'':` <span class="chip amber">${esc(word[c.status]||c.status)}</span>`}
      <small>${c.solutions.map(x=>`${esc(x.code)} (${esc(x.clause||'—')})`).join('; ')}${c.solutions[0]?` · ${esc(c.solutions[0].title)}`:''}</small>${c.note?`<small>${esc(c.note)}</small>`:''}</span></label>`).join('')
    :`<p class="plain-note">${esc(g.empty_reason||'No solution is offered for this combination.')}</p>`;
  $('#start-form').innerHTML=(`<div class="eyebrow">NEW ASSESSMENT</div><h2 id="start-title">Start an assessment</h2>
    <p class="plain-note">Describe the flaw; the workbench offers the Annex 9B solutions for it and opens the form with only the inputs that solution needs.</p>${startFinderNote(s)}
    <h3 class="section-title"><span class="section-number">1</span>Where it belongs</h3>
    <div class="field-grid"><div><label for="start-project">Project</label><select id="start-project">${state.projects.map(p=>`<option value="${p.id}" ${s.project_id===p.id?'selected':''}>${esc(p.name)}</option>`).join('')}<option value="__new" ${s.project_id==='__new'?'selected':''}>+ New project…</option></select></div>
      ${s.project_id==='__new'?`<div><label for="start-new-project">New project name</label><input id="start-new-project" maxlength="120" value="${esc(s.new_project)}" autocomplete="off"></div>`:''}
      <div><label for="start-units">Units</label><select id="start-units"><option value="US" ${s.units==='US'?'selected':''}>US customary (in, psi, °F)</option><option value="SI" ${s.units==='SI'?'selected':''}>SI (mm, MPa, °C)</option></select></div>
      <div class="wide"><label for="start-title-input">Assessment title</label><input id="start-title-input" maxlength="120" value="${esc(s.title)}" placeholder="e.g. FW-1 toe crack at the support clip" autocomplete="off"></div></div>
    ${state.templatesError&&!(state.templates||[]).length?`<p class="field-help warn" id="start-templates-error">Your templates could not be loaded, so starting from one is unavailable for now (${esc(state.templatesError)}); they are not lost.</p>`:''}
    ${(state.templates||[]).length?`<h3 class="section-title"><span class="section-number">2</span>Start from</h3><div class="field-grid"><div class="wide"><select id="start-from"><option value="" ${s.template?'':'selected'}>A description of the flaw (blank start)</option>${state.templates.map(t=>`<option value="${t.id}" ${s.template===t.id?'selected':''} ${templateConflict(t)?`disabled title="${esc(templateConflict(t))}"`:''}>Your template: ${esc(t.name)}${templateConflict(t)?' (cannot be used: save it again)':''}</option>`).join('')}</select>${s.template?`<p class="field-help">${esc(templateById(s.template)?.description||'')} The template sets the flaw description, the route, the methods and the kept values; the units are the template's.</p>`:''}</div></div>`:''}
    <h3 class="section-title"><span class="section-number">${(state.templates||[]).length?3:2}</span>Describe the flaw</h3>${declarationFields(s.decl,'ns',s.guide?.offered_loadings)}${loadingNote(s.guide,s.decl,'ns')}
    ${s.loadingNote?`<p class="field-help warn" id="start-loading-note">${esc(s.loadingNote)}</p>`:''}${s.detached?`<p class="field-help warn" id="start-detached">${esc(s.detached)}</p>`:''}
    <h3 class="section-title"><span class="section-number">${(state.templates||[]).length?4:3}</span>Choose the solution</h3><div class="start-candidates" role="radiogroup" aria-label="Solution">${list}</div>
    ${g&&!cands.some(startable)&&cands.length?`<p class="field-help warn" id="start-loading-reason">${esc(g.loading_reason||'None of these solutions can be started for this description; change the crack, surface or loading above.')}</p>`:''}
    ${g&&g.residual?`<p class="field-help"><b>Weld residual stress:</b> ${esc(g.residual.text)}</p>`:''}
    <div class="dialog-actions"><button type="button" class="button" id="start-cancel">Cancel</button><button type="submit" class="button primary" id="start-submit" ${startReady()?'':'disabled'}>Start assessment</button></div>`);
  const f=$('#start-form');
  if(s.finder)f.querySelectorAll('[data-ns]').forEach(el=>el.classList.toggle('finder-confirm',s.finder.confirm.includes(el.dataset.ns)));
  if($('#start-finder-confirm'))$('#start-finder-confirm').onchange=e=>{s.finder.confirmed=e.target.checked;ready();};
  if($('#start-open-finder'))$('#start-open-finder').onclick=()=>openFinder();
  f.querySelectorAll('[data-ns-loading]').forEach(b=>b.onclick=()=>{s.decl.loading=b.dataset.nsLoading;s.lastChanged='loading';normalizeDeclaration(s.decl);s.guide=null;renderStart();fetchStartGuide();});
  f.querySelectorAll('[data-ns]').forEach(el=>el.onchange=()=>{if(s.finder)s.finder.confirm=s.finder.confirm.filter(k=>k!==el.dataset.ns);detachStartSource(s,'the flaw description');s.decl[el.dataset.ns]=el.value;s.lastChanged=el.dataset.ns;if(el.dataset.ns==='component'&&!jointsFor(el.value).includes(s.decl.joint))s.decl.joint='none';normalizeDeclaration(s.decl);s.guide=null;renderStart();fetchStartGuide();});
  const ready=()=>{$('#start-submit').disabled=!startReady();};
  $('#start-project').onchange=e=>{s.project_id=e.target.value;renderStart();};
  if($('#start-new-project'))$('#start-new-project').oninput=e=>{s.new_project=e.target.value;ready();};
  $('#start-title-input').oninput=e=>{s.title=e.target.value;ready();};
  $('#start-units').onchange=e=>{s.units=e.target.value;};
  if(s.template||s.sample){$('#start-units').disabled=true;$('#start-units').title=s.sample?'A worked sample keeps the units its values are stored in (UI-002); change units after starting and the sample guidance is detached.':'';}
  if($('#start-from'))$('#start-from').onchange=e=>{const t=templateById(e.target.value);s.template=t?t.id:null;s.detached=null;s.sample=null;if(t){s.decl=clone(t.declaration);s.chosen=templateRoute(t);s.units=t.calculation?.inputs?.unit_system||'US';}else{s.decl=clone(NEW_DECLARATION);s.chosen=null;}s.guide=null;renderStart();fetchStartGuide();};
  f.querySelectorAll('[name="start-route"]').forEach(r=>r.onchange=()=>{s.chosen=r.value;if(detachStartSource(s,'the solution'))renderStart();else ready();});
  $('#start-cancel').onclick=()=>$('#start-dialog').close();
  f.onsubmit=e=>{e.preventDefault();if(startReady())perform(startNewAssessment);};
}
// The cylinder family: the route names it (KCSCLE1/KCSCLE2), or the declared loading does (a stress distribution, or membrane and
// bending taken from one, needs the KCSCLE2 family; pressure the KCSCLE1 family). Every other component starts from new-pressure.
// The route the form is on, in the guide's terms; a selection recorded by the start dialog is sent only while it still holds.
function routeKeyFromState(){
  const b=state.fillet||state.ring||state.bar||state.nozzle||state.embedded||state.plate||state.hole||state.arbitrary||state.sphere||state.circumferential;
  const g=['fillet','ring','bar','nozzle','embedded','plate','hole','arbitrary','sphere','circumferential'].find(k=>state[k]);
  return JSON.stringify([state.example?.id,g||'cylinder',b?['shape','loading','component','orientation','shell','surface','cracks','family'].map(k=>b[k]??null):null,g?null:[state.crackType,state.crackLength],!!state.teeJunction]);
}
// 0.99.44 (EDR-H85): one way to detach a sample's guidance — the sample and the route key it was started on go together
function detachSample(){state.sample=null;state.sampleRouteKey=null;}
function routeUnchanged(){return !state.solutionRouteKey||state.solutionRouteKey===routeKeyFromState();}
function familyFor(c,d){
  const outside=c.geometry==='cylinder'&&c.route?.orientation==='longitudinal'&&c.route?.surface==='outside'?'-outside':'';
  const m=c.route?.template_method;if(m)return (m==='KCSCLE2'?'new-stress':'new-pressure')+outside;
  return (c.geometry==='cylinder'&&c.route?.orientation!=='circumferential'&&['polynomial','membrane_bending'].includes(d.loading)?'new-stress':'new-pressure')+outside;
}
function routeDeclarations(){
  if(isFwj())return fwjDeclarations();if(isRng())return ringDeclarations();if(isBar())return barDeclarations();if(isNoz())return nozzleDeclarations();
  if(isEmb())return embeddedDeclarations();if(isArb())return arbDeclarations();if(isHole())return {component:'plate_with_hole',...holeDeclarations()};if(isPlt())return {component:'plate',...plateDeclarations()};if(isSph())return {component:'sphere',...sphereDeclarations()};
  if(isCirc()){const c=state.circumferential,tw=c.shape==='through_wall';return {component:'cylinder',orientation:'circumferential',crack_surface:tw?'through_wall':c.surface,crack_shape:c.shape==='360'?'full_circumference':tw?'through_wall':'semi_elliptical'};}
  const tw=state.crackType==='through_wall';
  return {component:'cylinder',orientation:'longitudinal',crack_surface:tw?'through_wall':(state.example?.surface||'inside'),crack_shape:tw?'through_wall':state.crackLength==='infinite'?'infinite_length':'semi_elliptical'};
}
// Option values the template path derives from the template's inputs start blank; loads start blank and count as 0 until entered.
function blankRouteDefaults(){
  const blank=(o,keys)=>{if(o)for(const k of keys)if(k in o)o[k]=null;};
  blank(state.fillet,['weld_toe_radius','attachment_length','membrane_stress','bending_stress']);
  blank(state.ring,['ring_area','stress_id','stress_od']);
  blank(state.nozzle,['nozzle_thickness','nozzle_diameter','nominal_stress']);
  blank(state.embedded,['d1','membrane_stress','bending_stress']);
  blank(state.plate,['membrane_stress','bending_stress']);blank(state.hole,['hole_radius','membrane_stress','bending_stress']);
  blank(state.bar,['membrane_stress','bending_stress','axial_force','bending_moment']);
  blank(state.sphere,['membrane_stress','bending_stress']);
  for(const o of [state.fillet,state.ring,state.nozzle,state.embedded,state.plate,state.hole,state.arbitrary,state.bar,state.sphere,state.circumferential])if(o&&'stress_source' in o)o.stress_source='';
}
// 0.99.43 (Codex T42-3): the effective route of a template is its reconciled route when it is consistent — a legacy template stored without a
// route (saved incomplete before 0.99.42) starts on the route its calculation follows; the stored revision is never rewritten.
function templateRoute(t){return t?.route_check?.consistent?t.route_check.route:(t?.route||null);}
function templateRouteTitle(t){return t?.route_check?.consistent?t.route_check.route_title:(t?.route_title||'');}
// 0.99.42 (R-60, EDR-H83): a template whose calculation does not follow the route chosen (the server's route_check, from its structural
// route facts) is never applied after the route — the start stops and says why.
function templateConflict(t,c){
  const rc=t?.route_check;if(!rc)return '';
  if(!rc.consistent)return `The template “${t.name}” cannot be used: ${rc.reason} Save it again from an assessment.`;
  return c&&rc.route!==c.id?`The template “${t.name}” follows “${rc.route_title}”, not the chosen route “${c.title}”.`:'';
}
async function startNewAssessment(){
  const s=state.start,c=s.guide.candidates.find(x=>x.id===s.chosen);normalizeDeclaration(s.decl);
  const conflict=s.template?templateConflict(templateById(s.template),c):'';
  if(conflict)throw new Error(conflict);
  let projectId=s.project_id;
  if(projectId==='__new'){const p=await api('/api/projects',{method:'POST',body:JSON.stringify({name:s.new_project.trim(),description:''})});projectId=p.id;await refreshWorkspace();}
  $('#start-dialog').close();
  state.generation++;state.toolSession=null;
  state.example=exampleById(familyFor(c,s.decl));
  state.inputs={unit_system:s.units,inside_radius:null,thickness:null,depth:null,half_length:null,pressure:null,primary_stress:[0,0,0,0,0],residual_stress:null,yield_strength:null,toughness:null,temperature:null};
  state.result=null;state.draft=null;state.snapshot=null;state.revisions=[];state.dirty=false;state.persistedAt=state.editGeneration||0;state.studyCase=null;
  state.title=s.title.trim();state.basis={author:state.session?.user?.display_name||''};
  state.coefficients={mode:'table_9b'};state.coefficientsKept=null;state.fad={...defaultFad(),base_constraint:'plane_strain',interaction_mode:'table_9_3'};state.lookup=null;
  state.materialReference=null;state.loadCases=null;state.limitingFlaw=null;state.annex9i=null;state.methodC=null;state.level3=null;state.tearing=null;state.pressureReference='automatic';state.pressureSif=state.example?.surface==='outside'?'equation_9b_187':'example_g0';   // the outside family takes the full Eq. 9B.188
  state.crackLength='finite';state.crackType='surface';state.circumferential=null;state.sphere=null;state.plate=null;state.hole=null;state.arbitrary=null;state.embedded=null;state.nozzle=null;state.bar=null;state.ring=null;state.fillet=null;state.teeJunction=null;
  state.material={mode:'supplied'};state.yieldLinked=false;state.residualYieldLinked=false;state.fieldOverride={};state.profiles={residual:{mode:'uniform'},secondary:{mode:'none'}};state.fadCurve=null;state.component=null;state.remainingLife=null;state.lbbOptions=null;state.primaryProfile=null;state.characterization=null;state.characterizationDraft=null;state.characterizationPreview=null;state.multipleFlaws=null;state.multipleFlawResult=null;state.growthForm=null;state.growthResult=null;
  state.applicability={declarations:{},reviews:{}};state.screening=null;state.relevance=null;state.relevanceKey=null;state.inputCheck=null;state.inputCheckKey=null;
  state.pending={project_id:projectId};state.routeTitle=c.title;state.sample=s.sample||null;state.sampleRouteKey=null;state.journeyStep=s.sample?'solution':null;   // a sample opens on step 1: its FAD settings
  state.solutionGuideDecl=clone(s.decl);state.solutionGuide=null;state.solutionSelection=null;
  state.mode='workspace';state.tab='method';renderNav();renderWorkspaceNav();render();
  applyCandidate(c);blankRouteDefaults();
  const first=s.guide.candidates.find(startable);
  state.solutionRouteKey=routeKeyFromState();state.sampleRouteKey=state.sample?state.solutionRouteKey:null;
  state.solutionSelection={declaration:clone(s.decl),chosen:c.id,reason:c.id===first?.id
    ?'Recommended by the solution guide for the declared component, crack, orientation, surface and loading.'
    :'Chosen from the routes the solution guide offers for the declared component, crack, orientation, surface and loading.'};
  if(s.finder)state.solutionSelection.reason+=` Found with the assessment finder (catalog ${s.finder.version}, ${s.finder.entry}); the facts it did not establish were checked in the start dialog.`;
  if(s.finder?.model)state.solutionSelection.reason+=` Some facts were proposed from the description by ${s.finder.model.model} (prompt ${s.finder.model.prompt_version}) and confirmed by the user.`;
  if(s.template&&templateById(s.template)){const t=templateById(s.template);applyTemplate(t);state.routeTitle=templateRouteTitle(t)||c.title;}
  Object.assign(state.applicability.declarations,{assessment_level:'level_2',...routeDeclarations()});
  state.tab='assessment';render();savePending();
  status(`New assessment · ${c.title} · enter the inputs listed at the top, then Run & save result`);
}
async function createPendingDraft(){
  const check=await api('/api/request-check',{method:'POST',body:JSON.stringify(requestPayload())});
  state.inputCheck=check;
  if(!check.complete){state.tab='assessment';render();throw new Error(`Enter the ${check.items.length} missing input${check.items.length===1?'':'s'} listed at the top of Assessment, then run again.`);}
  const draft=await api('/api/drafts',{method:'POST',body:JSON.stringify({...draftContent(),project_id:state.pending.project_id})});
  state.draft=draft;state.pending=null;clearPending();state.revisions=[draft];state.dirty=false;state.persistedAt=state.editGeneration||0;state.title=draft.title;
  await refreshWorkspace();updateHeader();status('Assessment saved to its project');
}
function savePending(){
  if(!state.pending)return;
  try{localStorage.setItem(PENDING_KEY,JSON.stringify({pending:state.pending,title:state.title,basis:state.basis,routeTitle:state.routeTitle,routeKey:state.solutionRouteKey,decl:state.solutionGuideDecl,
    calculation:requestPayload(),saved_at:new Date().toISOString()}));}catch(e){}
}
function clearPending(){try{localStorage.removeItem(PENDING_KEY);}catch(e){}}
function storedPending(){try{return JSON.parse(localStorage.getItem(PENDING_KEY)||'null');}catch(e){return null;}}
function resumePending(){
  const p=storedPending();if(!p)return;
  state.generation++;state.toolSession=null;state.example=exampleById(p.calculation.example_id);state.inputs=clone(p.calculation.inputs);
  state.result=null;state.draft=null;state.snapshot=null;state.revisions=[];state.dirty=false;state.persistedAt=state.editGeneration||0;state.studyCase=null;
  state.title=p.title;state.basis=clone(p.basis||{});state.pending=p.pending;state.routeTitle=p.routeTitle;state.solutionGuideDecl=p.decl;state.solutionRouteKey=p.routeKey||null;
  loadOptions(p.calculation);state.relevance=null;state.relevanceKey=null;state.inputCheck=null;state.inputCheckKey=null;
  state.mode='workspace';state.tab='assessment';renderNav();renderWorkspaceNav();render();
  status('New assessment restored from this browser · not saved yet');
}
let inputCheckTimer=null;
function scheduleInputCheck(){if(typeof window==='undefined')return;clearTimeout(inputCheckTimer);inputCheckTimer=setTimeout(refreshInputCheck,350);}
async function refreshInputCheck(){
  if(state.mode!=='workspace'||!state.example)return;                                              // 0.99.70 (F2-3d, Codex): Reference examples too
  const body=JSON.stringify(requestPayload());if(body===state.inputCheckKey)return;
  state.inputCheckKey=body;
  try{const r=await api('/api/request-check',{method:'POST',body});if(state.inputCheckKey===body){state.inputCheck=r;const host=$('#input-check');if(host){host.outerHTML=inputCheckCard();}
    for(const [id,html] of [['toughness-line',toughnessLineHtml],['material-preview',materialPreviewHtml],['properties-check',propertiesCheckHtml],['material-summary',materialSummaryHtml],['residual-distribution',residualDistributionHtml]]){const el=document.getElementById(id);if(el)el.outerHTML=html();}   // 0.99.72: the summary follows the check
    bindInputCheck();bindEditMaterial();refreshJourney();}}
  catch(e){state.inputCheck=null;}
}
function zeroLoadNote(){
  const o=state.fillet||state.plate||state.hole||(state.embedded?.loading==='membrane_bending'?state.embedded:null)||(state.bar?.loading==='stress'?state.bar:null);
  const zero=o&&(o.loading==='polynomial'?!(o.stress||[]).some(v=>v):!o.membrane_stress&&!o.bending_stress);   // 0.99.10: a polynomial load counts as entered
  return zero?' <span class="warn">No primary stress is entered: membrane and bending stress are both 0 (Method & coefficients).</span>':'';
}
// 0.99.49 (owner feedback, EDR-H90): the toughness the entered inputs give, shown with the material inputs and on Material & stress before any
// run (the request check resolves it), with the reason when it cannot be calculated; the Material & stress tab lists what it still needs.
const TOUGHNESS_NAMES={supplied:'supplied value',indexed_curve:'indexed curve',master_curve:'Master Curve',upper_shelf_charpy:'upper-shelf Charpy correlation',austenitic_table:'Table 9F.2',asme_viii:'ASME VIII exemption curve',test_data:'test result'};
function toughnessText(where){
  const m=state.material||{},c=state.inputCheck,p=c?.material,err=c?.material_error;
  const name=m.mode==='indexed_curve'?`indexed ${esc(m.curve||'KIC')} curve`:esc(TOUGHNESS_NAMES[m.mode]||m.mode||'');
  const tail=where==='assessment'?' · Material & stress':'';
  if(err)return `Toughness cannot be calculated yet (${name}): ${esc(err)}${tail}`;
  if(c?.material_note)return `${esc(c.material_note)}${tail}`;
  if(p&&p.toughness!=null)return `Kmat = ${kShow(p.toughness,p.unit)} ${esc(kLabel(p.unit))} from the ${name}${p.reference_temperature!=null?` (T = ${fmt(p.assessment_temperature,2)} ${esc(p.temperature_unit||'')}, Tref = ${fmt(p.reference_temperature,2)} ${esc(p.temperature_unit||'')})`:''}${p.crack_front_length!=null?` · L = ${fmt(p.crack_front_length,4)} ${esc(p.length_unit||'')}${p.crack_front_basis?` (${esc(p.crack_front_basis)})`:''}`:''}${p.cap_applied?' · at the upper-shelf cap':''}${tail}`;
  if(m.mode==='supplied')return where==='assessment'?'Supplied Kmat: entered above. The Annex 9F methods are offered in Material & stress.':'Supplied Kmat: entered on the Assessment tab.';
  return `Toughness from the ${name}: Kmat appears here once its inputs are entered${tail}.`;
}
function toughnessLineHtml(){return `<p class="field-help" id="toughness-line">${toughnessText('assessment')}</p>`;}
// 0.99.72 (owner decision of 2 November 2026, Codex's single material editor): the Assessment tab shows the material once, as a summary;
// every material value is entered in Material & stress. The summary names what the run will use and what is still missing there.
function materialSummaryHtml(){
  const u=units(),i=state.inputs,name=state.basis.material||(state.example&&!state.example.generic?state.example.material:'')||'';
  const items=(state.inputCheck&&state.inputCheck.items||[]).filter(x=>x.tab==='properties');
  const need=items.length?`<span class="warn">${items.length} material input${items.length===1?'':'s'} still needed</span>`:(state.inputCheck?'<span class="ok">Material complete</span>':'');
  const residual=state.profiles&&state.profiles.residual?residualSummaryText():'';
  return `<div class="material-summary" id="material-summary"><div class="plain-note">
    <div><b>Material:</b> ${name?esc(name):'<span class="muted">not named yet</span>'}</div>
    <div><b>Yield strength used:</b> ${i.yield_strength!=null?`${fmt(i.yield_strength,0)} ${esc(u.stress)} at the assessment temperature${i.temperature!=null?` (${fmt(i.temperature,2)} ${esc(u.temperature)})`:''}`:'<span class="muted">not entered</span>'}</div>
    ${toughnessLineHtml()}
    <div id="residual-line">${residual}</div>
    <div class="method-actions">${need}<button type="button" class="button" id="edit-material" data-edit-material="yield_strength">Edit material and toughness</button></div></div></div>`;
}
function residualSummaryText(){
  const p=state.profiles.residual,u=units();
  if(p.mode==='uniform')return `<b>Residual stress:</b> uniform ${state.inputs.residual_stress!=null?`${fmt(state.inputs.residual_stress,0)} ${esc(u.stress)}`:'<span class="muted">not entered</span>'} ·`;
  return `<b>Residual stress:</b> ${esc({polynomial:'imported polynomial',weld_9_5:'Example 9.5 weld branch',annex_9d:'Annex 9D distribution'}[p.mode]||p.mode)} ·`;
}
// Opens Material & stress on the field named by data-edit-material.
function bindEditMaterial(){document.querySelectorAll('[data-edit-material]').forEach(b=>b.onclick=()=>{state.tab='properties';render();queueMicrotask(()=>{const el=document.getElementById(b.dataset.editMaterial)||$('#material-designation')||$('#yield_strength');if(el)el.focus();});});}
function materialPreviewHtml(){return `<p class="plain-note" id="material-preview">${toughnessText('properties')}</p>`;}
function propertiesCheckHtml(){
  if(!state.example)return '';                                                                      // 0.99.70 (F2-3d): Reference examples too
  const c=state.inputCheck;if(!c)return '<div id="properties-check" class="card input-check"><div class="card-body plain-note">Checking what this solution needs…</div></div>';
  const items=c.items.filter(i=>i.tab==='properties');
  if(!items.length)return `<div id="properties-check" class="card input-check ready"><div class="card-body"><b>Ready:</b> every Material & stress input this solution needs is entered${c.complete?'':'; the rest is listed at the top of Assessment'}.</div></div>`;
  return `<div id="properties-check" class="card input-check"><div class="card-head"><h2>Still needed on this tab</h2><span class="chip amber">${items.length} TO ENTER</span></div><div class="card-body"><ul class="check-list">${items.map(i=>`<li><button type="button" class="link-button" data-check-tab="properties" data-check-field="${esc(i.loc[0]==='material'?i.loc[i.loc.length-1]:'')}">${esc(i.label)}</button> <small>${esc(i.message==='required'?'required':i.message)}</small></li>`).join('')}</ul></div></div>`;
}
function inputCheckCard(){
  if(!state.example||!(state.pending||state.example.generic))return '';
  const c=state.inputCheck;
  if(!c)return '<div id="input-check" class="card input-check"><div class="card-body plain-note">Checking what this solution needs…</div></div>';
  if(c.complete)return `<div id="input-check" class="card input-check ready"><div class="card-body"><b>Ready to run.</b> Every input this solution needs is entered${state.pending?'; Run & save result stores the assessment in its project':''}.${zeroLoadNote()}</div></div>`;
  return `<div id="input-check" class="card input-check"><div class="card-head"><h2>Before you can run</h2><span class="chip amber">${c.items.length} TO ENTER</span></div><div class="card-body"><ul class="check-list">${c.items.map(i=>`<li><button type="button" class="link-button" data-check-tab="${esc(i.tab)}" data-check-field="${esc(i.loc[0]==='inputs'?i.loc[1]||'':'')}">${esc(i.label)}</button> <small>${esc(i.message==='required'?i.tab_name:`${i.message} · ${i.tab_name}`)}</small></li>`).join('')}</ul>${zeroLoadNote()}</div></div>`;
}
function bindInputCheck(){
  document.querySelectorAll('[data-check-tab]').forEach(b=>b.onclick=()=>{
    const field=b.dataset.checkField;
    if(state.tab!==b.dataset.checkTab){state.tab=b.dataset.checkTab;render();}
    const el=field&&(document.getElementById(field)||document.getElementById('property-material-'+field)||document.getElementById('property-'+field));if(el){el.scrollIntoView({block:'center'});el.focus();}
  });
}
function nextStepsCard(){
  if(!state.snapshot||!state.result)return '';
  const id=encodeURIComponent(state.snapshot.id),b=(key,label)=>`<button type="button" class="button" data-next="${key}">${label}</button>`;
  return `<div class="card" id="next-steps"><div class="card-head"><h2>Add to this assessment</h2><span class="chip">OPTIONAL</span></div><div class="card-body next-steps">
    ${b('applicability','Confirm the applicability conditions')}${b('load-cases','Add load cases (STEP 1)')}${b('remaining','Remaining life · 9.5.1')}
    ${altCrack()?'':b('method','Leak-before-break · 9.5.2')}${b('properties','Annex 2C component check')}${b('studies','Parametric study')}
    <a class="button primary" href="/api/assessments/${id}/engineering-report" target="_blank" rel="noopener">Engineering report ↗</a></div></div>`;
}
function bindNextSteps(){
  document.querySelectorAll('[data-next]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.next;
    if(k==='load-cases'){const card=$('#load-cases-card');if(card)card.scrollIntoView({block:'start'});return;}
    state.tab=k;render();
    if(k==='method'){const lbb=$('#lbb-options')||$('#lbb-enabled');if(lbb)lbb.scrollIntoView({block:'center'});}
  });
}
// ---- 0.94.0: the guided journey. A step guide on every assessment started from scratch (the Part 9 steps with their annexes, each
// with what is still missing), and the sample projects: every demo record to recreate from a blank start, with the values for each step.
function journeySteps(){
  const steps=state.journey?.steps||[];
  if(!procedureSteps().length)return steps;
  const company={id:'company',title:'Company checklist',annex:'Workspace policy',tab:'basis',help:`Steps your company requires: ${procedureSteps().map(s=>s.title).join(' · ')}.`};
  return [...steps.slice(0,-2),company,...steps.slice(-2)];   // before Run and save, so save-gated steps are done first
}
function sampleById(id){return (state.journey?.samples||[]).find(s=>s.id===id);}
function stepStatus(){
  const items=state.inputCheck?.items||[],out={};
  for(const s of journeySteps())out[s.id]={missing:items.filter(i=>i.step===s.id),done:false};
  if(out.solution)out.solution.done=!!state.solutionSelection?.chosen||!state.example?.generic;
  for(const id of ['geometry','loads','material','residual'])if(out[id])out[id].done=!!state.inputCheck&&!out[id].missing.length;
  if(out.loads&&zeroLoadNote()){out.loads.done=false;out.loads.warn=true;}   // loads default to 0: not done until one is entered
  if(out.run)out.run.done=!!state.snapshot;
  if(out.company){const p=procedureStatus();out.company.done=p.steps.every(p.isDone);out.company.missing=p.steps.filter(x=>!p.isDone(x)).map(x=>({label:x.title,tab:'basis',loc:[]}));}
  if(out.extras)out.extras.done=false;
  return out;
}
function currentStep(){
  const st=stepStatus();
  return state.journeyStep&&st[state.journeyStep]?state.journeyStep:(journeySteps().find(s=>!st[s.id].done)||journeySteps().at(-1))?.id;
}
function journeyStrip(){
  if(!state.journey||state.mode!=='workspace'||!state.example||!(state.pending||state.example.generic))return '';
  const st=stepStatus(),cur=currentStep(),steps=journeySteps();
  const chip=s=>{const x=st[s.id];return x.done?'<span class="step-mark done" aria-label="done">✓</span>':x.missing.length?`<span class="step-mark todo">${x.missing.length}</span>`:x.warn?'<span class="step-mark todo" title="No primary stress entered yet">!</span>':'<span class="step-mark">·</span>';};
  const next=steps.find(s=>!st[s.id].done&&s.id!=='extras');
  return `<nav class="journey" id="journey" aria-label="Assessment steps"><ol>${steps.map((s,i)=>`<li class="${s.id===cur?'current':''} ${st[s.id].done?'done':''}"><button type="button" data-step="${s.id}" ${s.id==='extras'&&!state.snapshot?'disabled':''}>${chip(s)}<span><b>${i+1} · ${esc(s.title)}</b><small>${esc(s.annex)}</small></span></button></li>`).join('')}</ol>
    <div class="journey-help"><span>${esc(steps.find(s=>s.id===cur)?.help||'')}</span>${next?(next.id==='run'?`<button type="button" class="button primary" data-journey-run>▶ Run &amp; save result</button>`:`<button type="button" class="button" data-step="${next.id}">Next: ${esc(next.title)} →</button>`):''}</div></nav>`;
}
function goToStep(id){
  state.journeyStep=id;
  const st=stepStatus()[id],step=journeySteps().find(s=>s.id===id),first=st?.missing[0];
  const tab=first?.tab||(id==='solution'?'method':step?.tab)||'assessment';
  state.tab=tab;render();
  const field=first&&first.loc[0]==='inputs'?document.getElementById(first.loc[1]):null;
  if(field){field.scrollIntoView({block:'center'});field.focus();}
  else if(id==='solution'){const d=$('#guide-details');if(d){d.open=true;d.scrollIntoView({block:'start'});}}
  else if(id==='extras'){const n=$('#next-steps');if(n)n.scrollIntoView({block:'start'});}
  else if(id==='company'){const n=$('#procedure-card');if(n)n.scrollIntoView({block:'start'});}
}
function bindJourney(){
  document.querySelectorAll('#journey [data-step]').forEach(b=>b.onclick=()=>goToStep(b.dataset.step));
  const r=document.querySelector('#journey [data-journey-run]');if(r)r.onclick=()=>run();
}
function refreshJourney(){const j=$('#journey');if(j){j.outerHTML=journeyStrip();bindJourney();}const p=$('#sample-panel');if(p){p.outerHTML=samplePanel();bindSamplePanel();}}
// ---- sample projects
// 0.99.40 (UI review U6 / IA-01, EDR-H81): Learn, Reference and Tools are their own destinations (deep links #learn, #reference, #tools; the
// browser's back button returns), so Home keeps the production workflow: projects, recent work, New assessment and your templates.
const HOME_VIEWS={learn:'Learn',reference:'Reference',tools:'Tools'};
function openHomeView(view){
  if(state.busy)return;
  if(state.mode==='workspace'&&!mayLeave())return;
  state.homeView=HOME_VIEWS[view]?view:'home';state.mode='home';
  const hash=state.homeView==='home'?'':'#'+state.homeView;
  if(location.hash!==hash)history.pushState(null,'',hash||location.pathname);
  render();window.scrollTo(0,0);
}
function homeViewShell(view,intro,body){
  return `<div class="home-hero"><div><div class="eyebrow"><button type="button" class="link-button" id="home-back">‹ Home</button></div><h1>${esc(HOME_VIEWS[view])}</h1><p class="subtitle">${intro}</p></div></div>
    <div class="card"><div class="card-body"><label for="home-view-search" class="sr-only">Search ${esc(HOME_VIEWS[view])}</label><input id="home-view-search" type="search" placeholder="Search ${esc(HOME_VIEWS[view].toLowerCase())}…" autocomplete="off"></div></div>${body}`;
}
function renderHomeView(view){
  const tools=TOOL_TABS.map(id=>[id,document.querySelector(`[data-tab="${id}"]`)?.textContent||id]);
  const body=view==='learn'?sampleGallery()
    :view==='reference'?`<section class="card" id="reference-view"><div class="card-head"><h2>Source reproductions</h2><small>fixed basis · not templates</small></div><div class="card-body">
      <p class="plain-note">Each reproduces a published calculation exactly — its coefficients, rounded interaction values and inputs come from the source. Use it to check the workbench against the source; to assess your own component start a new assessment or a worked sample in Learn. The four Demethanizer outside-surface cases use bounded report reproduction (the report's geometry and stresses).</p>
      <div class="sample-groups">${[...new Set(state.catalog.examples.map(e=>e.project))].map(g=>`<div class="sample-group"><h3>${esc(g)}</h3>${state.catalog.examples.filter(e=>e.project===g).map(e=>`<button type="button" class="sample-item" data-example="${e.id}"><span><b>${esc(e.name)}</b><small>${esc(e.component)}</small></span><span class="sample-start">Open ›</span></button>`).join('')}</div>`).join('')}</div></div></section>`
    :`<section class="card" id="tools-view"><div class="card-head"><h2>Calculators</h2><small>results are not saved unless you save the tool run</small></div><div class="card-body"><div class="sample-groups"><div class="sample-group">${tools.map(([id,label])=>`<button type="button" class="sample-item" data-open-tool="${id}"><span><b>${esc(label)}</b><small>${esc(id)}</small></span><span class="sample-start">Open ›</span></button>`).join('')}</div></div></div></section>`;
  const intro={learn:'Worked samples to practise on: each starts like a new assessment with the values to enter at every step, and tells you whether your result matches.',
    reference:'The published source calculations the workbench reproduces exactly, for verification. They are not templates for new work.',
    tools:'Standalone calculators for a single solution or step; an assessment uses the same methods through its own route.'}[view];
  $('#home').innerHTML=homeViewShell(view,intro,body);
  $('#home-back').onclick=()=>openHomeView('home');
  $('#home').querySelectorAll('[data-sample]').forEach(b=>b.onclick=()=>startSample(b.dataset.sample));
  $('#home').querySelectorAll('[data-example]').forEach(b=>b.onclick=()=>selectExample(b.dataset.example));
  $('#home').querySelectorAll('[data-open-tool]').forEach(b=>b.onclick=()=>openTool(b.dataset.openTool));
  $('#home-view-search').oninput=e=>{const q=e.target.value.trim().toLowerCase();
    $('#home').querySelectorAll('.sample-item').forEach(b=>{b.hidden=!!q&&!b.textContent.toLowerCase().includes(q);});
    $('#home').querySelectorAll('.sample-group').forEach(g=>{g.hidden=![...g.querySelectorAll('.sample-item')].some(b=>!b.hidden);});};
}
function sampleGallery(){
  const list=state.journey?.samples||[];if(!list.length)return '';
  const groups=[...new Set(list.map(s=>s.project))];
  return `<section class="card sample-gallery" id="sample-gallery"><div class="card-head"><h2>Learn with the sample projects</h2><small>${list.length} assessments · start each from scratch</small></div><div class="card-body">
    <p class="plain-note">Each sample is a complete worked assessment — PTB-14 examples, an illustrative case for every component, and a plant case study. Start it like a new assessment: the start dialog is filled in for you, and a panel lists the values to enter at every step (or fills them for you). The run tells you whether your result matches the sample.</p>
    <div class="sample-groups">${groups.map(g=>`<div class="sample-group"><h3>${esc(g)}</h3>${list.filter(s=>s.project===g).map(s=>`<button type="button" class="sample-item" data-sample="${s.id}" title="${esc(s.route_title)}"><span><b>${esc(s.name)}</b><small>${esc(s.summary||s.route_title)}</small></span><span class="sample-start"><small>${esc(s.code||'')}</small>Start ›</span></button>`).join('')}</div>`).join('')}</div></div></section>`;
}
function startSample(id){
  const s=sampleById(id);if(!s)return;
  openStartDialog();if(!$('#start-dialog').open)return;
  const st=state.start,existing=state.projects.find(p=>p.name===s.project);
  Object.assign(st,{project_id:existing?existing.id:'__new',new_project:existing?'':s.project,title:s.name,units:s.units,decl:clone(s.declaration),guide:null,chosen:s.route,sample:id});
  renderStart();fetchStartGuide();
}
function sampleValues(step){
  const s=sampleById(state.sample);if(!s)return [];
  return s.values.filter(v=>v.step===step);
}
function fmtSample(v){return typeof v==='number'?String(Math.round(v*1e10)/1e10):String(v);}
function samplePanel(){
  // 0.99.42 (R-66, EDR-H83): a defining route change in the editor (component, crack shape, orientation, loading, the chosen route) detaches
  // the sample: its guide can no longer fill values or compare results. Non-defining edits keep it.
  if(state.sample&&state.sampleRouteKey&&routeKeyFromState()!==state.sampleRouteKey){
    detachSample();state.journeyStep=null;status('Sample guidance detached: the route was changed');
    return `<p class="field-help warn" id="sample-detached">Sample guidance detached: the route was changed, so the sample’s values and expected result no longer apply.</p>`;
  }
  const s=sampleById(state.sample);if(!s||state.mode!=='workspace')return '';
  const step=currentStep(),meta=journeySteps().find(x=>x.id===step),vals=sampleValues(step);
  const basis=state.tab==='basis'?Object.entries(s.basis||{}).filter(([,v])=>v):[];
  let verdict='';
  if(state.result&&state.snapshot){
    const kr=state.result.fad?.points.map(p=>p.kr)||[],e=s.expected;
    const ok=Math.abs(state.result.lr-e.lr)<=1e-9*Math.max(1,e.lr)&&kr.length===e.kr.length&&kr.every((v,i)=>v==null?e.kr[i]==null:Math.abs(v-e.kr[i])<=1e-9*Math.max(1,Math.abs(e.kr[i])))&&state.result.fad.status===e.status;
    verdict=ok?`<p class="sample-verdict ok" id="sample-verdict"><b>Your result matches the sample.</b> Lr = ${fmt(e.lr,4)}, Kr = ${e.kr.map(k=>k==null?'—':fmt(k,4)).join(' / ')} (${esc(e.status.replaceAll('_',' '))}).</p>`
      :`<p class="sample-verdict warn" id="sample-verdict"><b>Your result differs from the sample.</b> Sample: Lr = ${fmt(e.lr,4)}, Kr = ${e.kr.map(k=>k==null?'—':fmt(k,4)).join(' / ')}. Yours: Lr = ${fmt(state.result.lr,4)}, Kr = ${kr.map(k=>k==null?'—':fmt(k,4)).join(' / ')}. Compare your entries with the values listed for each step.</p>`;
  }
  return `<aside class="card sample-panel" id="sample-panel"><div class="card-head"><h2>Sample: ${esc(s.name)}${s.code?` <small class="muted">· ${esc(s.code)}</small>`:''}</h2><button type="button" class="link-button" id="sample-leave">Hide the sample guide</button></div><div class="card-body">
    ${verdict}${s.summary&&!verdict?`<p class="plain-note">${esc(s.summary)}</p>`:''}<p class="plain-note"><b>${esc(meta?.title||'')}</b>${vals.length?' · enter these values':' · nothing to enter for this sample'}${meta?` <small>(${esc(meta.annex)})</small>`:''}</p>
    ${vals.length?`<table class="sample-values"><tbody>${vals.map(v=>`<tr><td>${esc(v.label)}</td><td class="mono">${esc(Array.isArray(v.value)?v.value.map(fmtSample).join(', '):fmtSample(v.value))}${v.unit?` ${esc(v.unit)}`:''}</td><td><small>${esc({assessment:'Assessment',method:'Method & coefficients',properties:'Material & stress',remaining:'Remaining life'}[v.tab]||v.tab)}</small></td></tr>`).join('')}</tbody></table>
    <div class="method-actions"><button type="button" class="button" id="sample-fill" data-fill-step="${step}">Fill these values for me</button></div>`:''}
    ${basis.length?`<p class="plain-note"><b>Basis of the sample</b></p><table class="sample-values"><tbody>${basis.map(([k,v])=>`<tr><td>${esc(k.replaceAll('_',' '))}</td><td>${esc(v)}</td></tr>`).join('')}</tbody></table><div class="method-actions"><button type="button" class="button" id="sample-fill-basis">Fill the basis</button></div>`:''}
  </div></aside>`;
}
function setPath(obj,path,value){let o=obj;for(const k of path.slice(0,-1)){if(o[k]==null||typeof o[k]!=='object')o[k]={};o=o[k];}o[path.at(-1)]=value;}
function getPath(obj,path){return path.reduce((o,k)=>o==null?o:o[k],obj);}
function fillSampleStep(step){
  const s=sampleById(state.sample);if(!s)return;
  if(state.sampleRouteKey&&routeKeyFromState()!==state.sampleRouteKey){detachSample();render();status('Sample guidance detached: the route was changed');return;}
  // 0.99.37 (UI-002): sample values are stored in the sample's units; never copy them into another unit system.
  if(state.inputs.unit_system!==s.request.inputs.unit_system){detachSample();render();status('Sample guidance detached: the assessment is no longer in the sample’s units');return;}
  const req=s.request,vals=sampleValues(step);
  for(const v of vals){
    const [head]=v.path,raw=getPath(req,v.path);
    if(head==='inputs')state.inputs[v.path[1]]=clone(raw);
    else if(head==='pressure_reference')state.pressureReference=raw;
    else if(head==='pressure_sif')state.pressureSif=raw;
    else if(head==='fad'){state.fad=state.fad||defaultFad();setPath(state.fad,v.path.slice(1),clone(raw));}
    else if(['fillet','ring','bar','nozzle','embedded','plate','sphere','circumferential','hole','arbitrary'].includes(head)){if(state[head])setPath(state[head],v.path.slice(1),clone(raw));}
  }
  // 0.99.71 (Codex R-87): the sample step is one ordered transition. A replaced material or profile carries the sample's own values, so
  // its link to the Assessment yield is reset (never inherited from the object it replaces); then a filled Assessment yield passes through
  // the same transition as a typed or library value, so linked consumers follow and entered ones stay.
  if(vals.some(v=>v.path[0]==='material')){state.material=clone(req.material);state.yieldLinked=false;if(state.fieldOverride)delete state.fieldOverride.specified_yield;}
  if(vals.some(v=>v.path[0]==='stress_profiles')){state.profiles=clone(req.stress_profiles);state.residualYieldLinked=false;if(state.fieldOverride)delete state.fieldOverride['residual-yield_strength'];}
  if(vals.some(v=>v.path[0]==='inputs'&&v.path[1]==='yield_strength'))assessmentYieldChanged(state.inputs.yield_strength);
  if(vals.some(v=>v.path[0]==='lbb'))state.lbbOptions=clone(req.lbb);
  if(vals.some(v=>v.path[0]==='component'))state.component=clone(req.component);
  if(vals.some(v=>v.path[0]==='remaining_life'))state.remainingLife=rlFromPayload(req.remaining_life);
  if(vals.some(v=>v.path[0]==='load_cases'))state.loadCases={basis:req.load_cases.basis||'',cases:req.load_cases.cases.map(c=>({label:c.label,pressure:c.pressure??'',temperature:c.temperature??'',residual_stress:c.residual_stress??'',
    primary_stress:(c.primary_stress||[]).join(', '),secondary_coefficients:(c.secondary_coefficients||[]).join(', '),note:c.note||''}))};
  if(state.sampleRouteKey)state.sampleRouteKey=routeKeyFromState();      // the sample's own values define its route (R-66)
  invalidate();render();status(`Sample values entered for ${journeySteps().find(x=>x.id===step)?.title||step}`);
}
function bindSamplePanel(){
  if($('#sample-fill'))$('#sample-fill').onclick=e=>fillSampleStep(e.target.dataset.fillStep);
  if($('#sample-fill-basis'))$('#sample-fill-basis').onclick=()=>{const s=sampleById(state.sample);Object.assign(state.basis,clone(s.basis||{}));invalidate();savePending();render();};
  if($('#sample-leave'))$('#sample-leave').onclick=()=>{detachSample();render();};
}
// ---- 0.95.0: the user's own workflow (EDR-H32). Own assessment templates (save the route and set-up of an assessment; start a new
// one from it) and the company checklist from the workspace policy (confirmations and required basis fields, shown as a step).
// 0.99.39 (UI-023, EDR-H80): loading, empty, failed and stale are different states. A failed fetch keeps the templates already known and says
// so with a retry; it never reads as "0 saved".
async function loadTemplates(){state.templatesError=null;
  try{state.templates=await api('/api/templates');state.templatesLoaded=true;}catch(e){state.templatesError=e.message||'The templates could not be loaded.';}
  // 0.98.2 (CI on 0.98.1): a Home view rendered while the list was loading showed the old list; refresh the card in place when the list arrives.
  const card=$('#templates-card');if(card){card.outerHTML=templatesCard();bindTemplatesCard($('#home'));}}
function templateById(id){return (state.templates||[]).find(t=>t.id===id);}
const TEMPLATE_STEPS=[['geometry','Geometry and flaw size'],['loads','Loads'],['material','Material and toughness'],['residual','Weld residual stress'],['basis','Basis wording (purpose and evidence text)']];
function openTemplateDialog(){
  const host=$('#template-dialog');if(!host)return;
  const keep=new Set(['material','residual','basis']);
  host.innerHTML=`<form id="template-form" novalidate><div class="eyebrow">YOUR TEMPLATES</div><h2>Save this assessment as a template</h2>
    <p class="plain-note">The template keeps the solution route, the methods and the choices of this assessment. For each step below, keep its values too, or leave them to be entered on every new assessment (they then appear in the missing-input list).</p>
    <label for="tpl-name">Template name</label><input id="tpl-name" maxlength="120" value="${esc((state.routeTitle||activeMethod())+(state.basis.material?` · ${state.basis.material}`:''))}" autocomplete="off">
    <label for="tpl-description">Description (when to use it)</label><textarea id="tpl-description" rows="2" maxlength="4000"></textarea>
    <fieldset class="tpl-keep"><legend>Keep the values of</legend>${TEMPLATE_STEPS.map(([k,l])=>`<label class="check-inline"><input type="checkbox" data-keep="${k}" ${keep.has(k)?'checked':''}> ${esc(l)}</label>`).join('')}</fieldset>
    <p class="field-help">The equipment tag and the company checklist confirmations are never kept.</p><p id="tpl-error" class="field-help warn"></p>
    <div class="dialog-actions"><button type="button" class="button" id="tpl-cancel">Cancel</button><button type="submit" class="button primary" id="tpl-submit">Save template</button></div></form>`;
  $('#tpl-cancel').onclick=()=>host.close();
  $('#template-form').onsubmit=async e=>{
    e.preventDefault();
    const keep_steps=[...document.querySelectorAll('[data-keep]')].filter(x=>x.checked).map(x=>x.dataset.keep);
    const calculation=state.snapshot&&!state.draft&&!state.pending?state.snapshot.request:requestPayload();
    // 0.99.42 (R-60): after a route edit the recorded selection describes the old route; the declaration is then the current route's own
    // 0.99.43 (Codex T42-2): after a route edit no declaration is sent; the server derives the one the calculation's route answers
    // 0.99.44 (EDR-H85): the earlier declaration goes with it, so the server keeps the engineer's loading and orientation where the route offers them
    const declared=state.solutionSelection?.declaration||state.solutionGuideDecl||null,same=routeUnchanged();
    const body={name:$('#tpl-name').value.trim(),description:$('#tpl-description').value.trim(),declaration:same?declared:null,prior_declaration:same?null:declared,
      route:routeUnchanged()&&state.solutionSelection?.chosen||'',route_title:routeUnchanged()&&state.solutionSelection?.chosen?state.routeTitle||'':'',calculation,keep_steps,basis:clone(state.basis||{})};
    try{const t=await api('/api/templates',{method:'POST',body:JSON.stringify(body)});host.close();await loadTemplates();status(`Template saved: ${t.name}`);}
    catch(err){$('#tpl-error').textContent=err.message;}
  };
  host.showModal();
}
// Starting from a template: the start dialog takes its flaw description and route; the form opens with the kept values.
function applyTemplate(t){
  // 0.99.45 (Codex R-67, EDR-H86): the calculation the server reconciled — the stored one with the non-numeric defaults its route was matched
  // on (an empty route block opens with its surface, shape and loading); the stored revision is unchanged.
  const calc=clone(t.route_check?.calculation||t.calculation);
  state.example=exampleById(calc.example_id);state.inputs=clone(calc.inputs);
  loadOptions(calc);
  state.coefficients=clone(calc.coefficients||{mode:'table_9b'});
  state.basis={...clone(t.basis||{}),author:state.session?.user?.display_name||t.basis?.author||''};
  state.solutionRouteKey=routeKeyFromState();
  if(templateRoute(t))state.solutionSelection={declaration:clone(t.declaration),chosen:templateRoute(t),reason:t.route?`From the template "${t.name}" (route chosen when the template was made).`:`From the template "${t.name}" (route reconciled from its calculation; the stored revision is unchanged).`};
  state.relevance=null;state.relevanceKey=null;state.inputCheck=null;state.inputCheckKey=null;
}
function templatesCard(){
  const list=state.templates||[],err=state.templatesError,known=state.templatesLoaded;
  const count=err?(known?`${list.length} known · not refreshed`:'not loaded'):known?`${list.length} saved`:'loading…';
  const failure=err?`<p class="field-help warn" id="templates-error">${esc(known?'The template list could not be refreshed; showing the templates loaded earlier.':'The templates could not be loaded, so none are shown — this is not an empty library.')} ${esc(err)} <button type="button" class="link-button" id="templates-retry">Retry</button></p>`:'';
  if(!known&&!err)return `<div class="card" id="templates-card"><div class="card-head"><h2>Your templates</h2><small>${count}</small></div><div class="card-body plain-note">Loading your templates…</div></div>`;
  return `<div class="card" id="templates-card"><div class="card-head"><h2>Your templates</h2><small id="templates-count">${count}</small></div>${failure}${list.length?`<div class="recent-list">${list.map(t=>`<div class="template-row"><button type="button" class="recent-run" data-template-start="${t.id}" ${templateConflict(t)?`disabled title="${esc(templateConflict(t))}"`:''}><span>${esc(t.name)}<small>${esc(t.route_title||'')}${t.description?' · '+esc(t.description):''}</small><small class="template-meta">${esc(t.calculation?.inputs?.unit_system==='SI'?'SI units':'US units')} · revision ${esc(String(t.revision||1))}${t.created_by?' · by '+esc(t.created_by):''}</small>${templateConflict(t)?`<small class="field-help warn" data-template-conflict="${t.id}">${esc(templateConflict(t))}</small>`:''}</span><span aria-hidden="true">Start ›</span></button><button type="button" class="link-button" data-template-retire="${t.id}" title="Retire this template (kept in its history)">Retire</button></div>`).join('')}</div>`:err?'':'<div class="card-body plain-note">Save any assessment as a template from its Basis &amp; revisions tab; it then starts new assessments with your route, methods and wording.</div>'}</div>`;
}
function bindTemplatesCard(root){
  if(root&&root.querySelector('#templates-retry'))root.querySelector('#templates-retry').onclick=()=>loadTemplates();
  root.querySelectorAll('[data-template-start]').forEach(b=>b.onclick=()=>openStartDialog(null,b.dataset.templateStart));
  root.querySelectorAll('[data-template-retire]').forEach(b=>b.onclick=async()=>{const t=templateById(b.dataset.templateRetire);if(!t||!window.confirm(`Retire the template "${t.name}"? It stays in the history and no longer appears here.`))return;
    try{await api(`/api/templates/${t.id}/retire`,{method:'POST'});await loadTemplates();renderHome();status('Template retired');}catch(e){showError(e);}});
}
// ---- company checklist
function procedureSteps(){return state.policy?.policy?.procedure_steps||[];}
function procedureStatus(){
  const b=state.basis||{},done=s=>s.kind==='basis_field'?!!String(b[s.basis_field]||'').trim():!!(b.procedure||{})[s.id];
  const steps=procedureSteps();return {steps,done:steps.filter(done).length,isDone:done};
}
function procedureCard(){
  const {steps,isDone}=procedureStatus();if(!steps.length||!(state.draft||state.pending||state.snapshot))return '';
  const readonly=!state.draft&&!state.pending,conf=(state.basis||{}).procedure||{};
  const fieldTitle={equipment_tag:'Equipment tag',component:'Component description',material:'Material designation',author:'Prepared by',purpose:'Assessment purpose',load_source:'Loading evidence',material_source:'Material / toughness evidence',inspection_source:'Inspection and flaw sizing evidence',applicability_notes:'Applicability checks and open questions'};
  return `<div class="card" id="procedure-card"><div class="card-head"><h2>Company checklist</h2><span class="chip ${steps.every(isDone)?'':'amber'}">${steps.filter(isDone).length} OF ${steps.length} DONE</span></div><div class="card-body">
    <p class="plain-note">Required by the workspace policy "${esc(state.policy.policy.name)}". Steps marked <i>before saving</i> block Run &amp; save; steps marked <i>before acceptance</i> block an approver's acceptance.</p>
    <ul class="procedure-list">${steps.map(s=>{const ok=isDone(s),c=conf[s.id];return `<li class="${ok?'done':''}"><div><b>${ok?'✓':'○'} ${esc(s.title)}</b> <small>${s.gate==='accept'?'before acceptance':'before saving'}</small>${s.detail?`<p class="field-help">${esc(s.detail)}</p>`:''}
      ${s.kind==='basis_field'?`<p class="field-help">${ok?'Recorded':'Record'} in the basis: ${esc(fieldTitle[s.basis_field]||s.basis_field)}.</p>`:c?`<p class="field-help">Confirmed by ${esc(c.by)} · ${esc(String(c.at).slice(0,16).replace('T',' '))}${c.note?` · ${esc(c.note)}`:''}</p>`:''}</div>
      ${s.kind==='confirm'&&!readonly?(c?`<button type="button" class="link-button" data-unconfirm="${s.id}">Undo</button>`:`<div class="procedure-confirm"><input data-confirm-note="${s.id}" maxlength="2000" placeholder="Note (optional)"><button type="button" class="button" data-confirm="${s.id}">Confirm</button></div>`):''}</li>`;}).join('')}</ul></div></div>`;
}
function bindProcedureCard(){
  document.querySelectorAll('[data-confirm]').forEach(b=>b.onclick=()=>{
    const id=b.dataset.confirm,note=(document.querySelector(`[data-confirm-note="${id}"]`)?.value||'').trim();
    state.basis.procedure={...(state.basis.procedure||{}),[id]:{by:state.session?.user?.display_name||state.basis.author||'Open workspace user',at:new Date().toISOString(),note}};
    invalidate();savePending();render();
  });
  document.querySelectorAll('[data-unconfirm]').forEach(b=>b.onclick=()=>{const p={...(state.basis.procedure||{})};delete p[b.dataset.unconfirm];state.basis.procedure=p;invalidate();savePending();render();});
}
function showDraftDialog(projectId) {
  if(!state.projects.length){$('#project-dialog').showModal();return;}
  $('#draft-project').innerHTML=state.projects.map(p=>`<option value="${p.id}">${esc(p.name)}</option>`).join('');
  if(projectId)$('#draft-project').value=projectId;
  $('#draft-title').value=state.title||state.example.name;
  $('#draft-template').textContent=`Coefficient set: ${state.example.name} · ${state.example.method}. Current input units: ${state.inputs.unit_system}.`;
  $('#draft-dialog').showModal();
}
function applicabilitySummary() {
  const a=state.result?.applicability||state.screening;
  return `<div id="applicability-summary" class="screening-summary" role="status">${a?`<strong>Applicability: ${esc(a.status.replaceAll('_',' '))}</strong><span>${a.counts.not_satisfied} not satisfied · ${a.counts.requires_review} require review · ${a.counts.satisfied} satisfied</span>`:'<strong>Applicability: check required</strong><span>Open Applicability to record conditions and review evidence.</span>'}<span>Complete FFS assessment: not established</span></div>`;
}
function screeningResults() {
  const a=state.result?.applicability||state.screening;
  if(!a)return '<div id="screening-results" class="card empty-result">Check current inputs to view applicability results. Archived runs without a register retain their original status.</div>';
  const card=r=>`<article class="screening-rule" data-check="${r.id}" data-status="${r.status}"><div><strong>${esc(r.title)}</strong><span class="check-status ${r.status}">${esc(r.status.replaceAll('_',' '))}</span></div><p>${esc(r.reason)}</p>${r.id==='property_inputs'&&r.status==='not_satisfied'&&profileNeedsFullPressure()&&state.pressureSif!=='equation_9b_187'?`<p class="field-help" id="property-inputs-fix">${esc(residualRouteText())} ${profileFixButtons()}</p>`:''}<small>${esc(r.kind.replaceAll('_',' '))} · ${esc(r.reference)}</small>${r.reviewer?`<p>Recorded reviewer: ${esc(r.reviewer)}</p>`:''}${r.evidence?`<p class="evidence-text">${esc(r.evidence)}</p>`:''}</article>`;
  const groups=[['not_satisfied','Not satisfied'],['requires_review','Requires review'],['satisfied','Satisfied']].map(([key,label])=>[key,label,a.checks.filter(r=>r.status===key)]);
  if(state.policyChecks&&state.policyChecks.checks.length)groups.unshift(['policy',`Workspace policy · ${state.policyChecks.policy_name}`,state.policyChecks.checks]);
  return `<div id="screening-results" class="card"><div class="card-head"><h2>Current applicability checks</h2><span class="chip amber">${esc(a.status.replaceAll('_',' ').toUpperCase())}</span></div><div class="source-note">${esc(a.scope)}<br>Register ${esc(a.register_version)} · ${a.counts.not_satisfied} not satisfied · ${a.counts.requires_review} require review · ${a.counts.satisfied} satisfied${a.level_2_eligibility?`<br><span id="level2-eligibility-summary">9.2.2(a)–(d): ${esc(a.level_2_eligibility.part_9_2_2_a_to_d.replaceAll('_',' '))} · literal 9.4.3.1 → 9.2.2(e)(1) limits: ${esc(a.level_2_eligibility.literal_9_4_3_1_cross_reference.replaceAll('_',' '))} · interpretation ${esc(a.level_2_eligibility.interpretation)}</span>`:''}</div><div class="screening-list">${groups.map(([key,label,checks])=>!checks.length?'':key==='satisfied'?`<details class="check-group" data-check-group="${key}"><summary>${label} · ${checks.length} — show</summary>${checks.map(card).join('')}</details>`:`<div class="check-group" data-check-group="${key}"><p class="check-group-label">${label} · ${checks.length}</p>${checks.map(card).join('')}</div>`).join('')}</div></div>`;
}
// 0.99.15 (EDR-H54): the Part 9 scope declarations of 9.1.3–9.1.6, 9.2.1, 9.2.3(c) and 9.2.4, checked with every run.
function part9ScopeView() {
  const register=state.catalog.applicability_register,a=state.applicability;
  const fields=register.declarations.filter(d=>d.group==='part_9_scope');
  if(!fields.length)return '';
  return `<div class="card" id="part9-scope"><div class="card-head"><h2>Part 9 scope</h2><span class="chip">9.1 · 9.2 · PDF 456–458</span></div><div class="card-body basis-form"><p class="plain-note">What the flaw is, what caused it and whether Part 9 covers it. A notch in a groove-like flaw (Part 12), a component not designed to a recognized code and cracking without a predominant crack are outside Part 9 and block calculation.</p><div class="field-grid">${fields.map(d=>`<div class="wide"><label for="declare-${d.id}">${esc(d.title)}</label><select id="declare-${d.id}" data-declaration="${d.id}">${d.choices.map(([v,l])=>`<option value="${esc(v)}" ${(a.declarations[d.id]||'unknown')===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`).join('')}</div></div></div>`;
}
function eligibilityConditionsView() {
  const register=state.catalog.applicability_register,a=state.applicability,unit=state.inputs.unit_system==='SI'?'mm':'in';
  const context=state.example.eligibility_context,distance=a.declarations.discontinuity_distance;
  const sourceValue=context&&context.discontinuity_distance!=null?`${fmt(state.inputs.unit_system==='SI'?context.discontinuity_distance*25.4:context.discontinuity_distance,4)} ${unit}`:null;
  return `<div class="card" id="part9-conditions"><div class="card-head"><h2>Part 9 Level 1/2 conditions</h2><span class="chip">9.2.2 · PDF 457</span></div><div class="card-body basis-form"><p class="plain-note">9.2.2(a)–(d) apply to both Level 1 and Level 2. A declared failure blocks calculation; declared conditions are user statements whose evidence the application does not verify.</p><div class="field-grid">${register.declarations.filter(d=>d.group==='part_9_eligibility').map(d=>`<div><label for="declare-${d.id}">${esc(d.title)}</label><select id="declare-${d.id}" data-declaration="${d.id}">${d.choices.map(([value,label])=>`<option value="${value}" ${(a.declarations[d.id]||'unknown')===value?'selected':''}>${esc(label)}</option>`).join('')}</select></div>`).join('')}<div class="wide"><label for="declare-discontinuity-distance">Distance to nearest major structural discontinuity, Lmsd (${unit})</label><input id="declare-discontinuity-distance" type="number" min="0" step="any" value="${distance??''}" placeholder="Not recorded"></div></div><p class="field-help">${sourceValue?`Source-recorded Lmsd for this example: ${esc(sourceValue)} · ${esc(context.source)}. `:''}${context?esc(context.note):''}</p><p class="field-help" id="level2-cross-reference-note">9.4.3.1 (PDF 469) refers Level 2 to the 9.2.2(e)(1) geometry limits, which 9.2.2(e) introduces for Level 1. The literal limits (R/t ≥ 5, t &lt; 1.5 in / 38 mm, 2c ≤ 8 in / 200 mm, Lmsd ≥ 1.8√(Dt)) apply to Level 2 literally (owner policy of 24 October 2026, EDR-H73, pending PE confirmation): a failed limit means Level 2 does not apply and a Level 3 Assessment (9.4.4) is required. The numerical calculation still runs and its FAD result is shown for information; no review can close a failed limit.</p></div></div>`;
}
function applicabilityView() {
  const register=state.catalog.applicability_register,a=state.applicability;
  return `<div class="applicability-grid"><div class="column-stack"><div class="card"><div class="card-head"><h2>Assessment conditions</h2><button id="check-applicability" class="button primary">Check applicability</button></div><div class="card-body basis-form"><p class="plain-note">Declare the actual equipment and flaw conditions. A known condition outside the implemented branch blocks calculation. Unconfirmed evidence permits partial numerical work only.</p><div class="field-grid">${register.declarations.filter(d=>!d.group).map(d=>`<div class="${d.id==='weld_condition'?'wide':''}"><label for="declare-${d.id}">${esc(d.title)}</label><select id="declare-${d.id}" data-declaration="${d.id}">${d.choices.map(([value,label])=>`<option value="${value}" ${(a.declarations[d.id]||'unknown')===value?'selected':''}>${esc(label)}</option>`).join('')}</select></div>`).join('')}</div>${state.example?.generic?'':'<button id="example-declarations" class="button" style="margin-top:18px">Use source-example conditions</button>'}${state.example?.generic?'<p class="field-help">Prefilled from the flaw you described when you started this assessment; confirm or change each condition.</p>':'<p class="field-help">Copies the conditions represented by this example. It does not establish them for your equipment or complete the engineering reviews. Material and weld declarations are checked when their corresponding derived methods are selected.</p>'}</div></div>${part9ScopeView()}${eligibilityConditionsView()}<div class="card"><div class="card-head"><h2>Engineering evidence</h2><span class="chip">INPUT-BOUND RECORDS</span></div><div class="card-body basis-form"><p class="plain-note">Each satisfied review needs a name, evidence and a binding to the current inputs. Any calculation-input, unit-system or declaration change requires reconfirmation. These local records are not authenticated approval signatures. Open a review to record it; reviews with recorded content stay open.</p>${register.reviews.map(r=>{const e=a.reviews[r.id]||{};const touched=(e.status&&e.status!=='requires_review')||e.reviewer||e.evidence||e.bound_scope;return `<details class="review-editor" data-review-card="${r.id}" ${touched?'open':''}><summary><h3>${esc(r.title)}</h3><span class="chip ${e.status==='satisfied'?'':'amber'}">${esc((e.status||'requires_review').replaceAll('_',' ').toUpperCase())}</span></summary><p class="field-help">${esc(r.requirement)}</p><p class="field-help">${esc(r.reference)}</p><div class="field-grid"><div><label for="review-status-${r.id}">Review status</label><select id="review-status-${r.id}" data-review="${r.id}" data-review-key="status">${[['requires_review','Requires review'],['satisfied','Satisfied'],['not_satisfied','Not satisfied']].map(([v,label])=>`<option value="${v}" ${(e.status||'requires_review')===v?'selected':''}>${label}</option>`).join('')}</select></div><div><label for="reviewer-${r.id}">Reviewer name</label><input id="reviewer-${r.id}" data-review="${r.id}" data-review-key="reviewer" maxlength="120" value="${esc(e.reviewer||'')}"></div><div class="wide"><label for="evidence-${r.id}">Evidence / calculation / source reference</label><textarea id="evidence-${r.id}" data-review="${r.id}" data-review-key="evidence" rows="3" maxlength="4000">${esc(e.evidence||'')}</textarea></div></div><div class="method-actions"><button data-bind-review="${r.id}" class="button">Record review for current inputs</button></div><p class="field-help">${e.bound_scope?'A scope binding is recorded. Check applicability to confirm it is still current.':'No current scope binding recorded.'}</p></details>`;}).join('')}</div></div></div><div class="column-stack">${screeningResults()}<div class="card"><div class="card-head"><h2>Governing-source requirement</h2></div><div class="card-body plain-note">The complete 2021 applicability clauses, dependencies and applicable corrections still need to be registered and reviewed. This requirement cannot be closed by marking the evidence fields satisfied. The register is a starting inventory for the selected cylinder branches.</div></div></div></div>`;
}
async function checkApplicability() {
  state.screening=await api('/api/applicability',{method:'POST',body:JSON.stringify(requestPayload())});
  render();status(`Applicability checked · ${state.screening.counts.not_satisfied} not satisfied · ${state.screening.counts.requires_review} require review`);
}
function bindApplicability() {
  $('#check-applicability').onclick=()=>perform(checkApplicability);
  if($('#example-declarations'))$('#example-declarations').onclick=()=>{
    const context=state.example.eligibility_context||{};
    const lmsd=context.discontinuity_distance==null?null:state.inputs.unit_system==='SI'?context.discontinuity_distance*25.4:context.discontinuity_distance;
    state.applicability.declarations={assessment_level:'level_2',component:state.hole?'plate_with_hole':state.plate?'plate':state.sphere?'sphere':'cylinder',...(state.sphere?sphereDeclarations():{}),crack_surface:state.circumferential?state.circumferential.surface:state.crackType==='through_wall'?'through_wall':state.example.surface,orientation:state.circumferential?'circumferential':'longitudinal',crack_shape:state.circumferential?(state.circumferential.shape==='360'?'full_circumference':'semi_elliptical'):state.crackType==='through_wall'?'through_wall':state.crackLength==='infinite'?'infinite_length':'semi_elliptical',...(state.hole?holeDeclarations():{}),...(state.arbitrary?arbDeclarations():{}),stress_coordinate:state.example.stress_coordinate,material_family:'ferritic',weld_condition:state.example.id==='sample-9-5'?'as_welded_longitudinal_parallel':'unknown',...(context.declarations||{}),...(lmsd==null?{}:{discontinuity_distance:lmsd})};
    if(state.embedded)Object.assign(state.applicability.declarations,embeddedDeclarations());
    if(state.nozzle)Object.assign(state.applicability.declarations,nozzleDeclarations());
    if(state.bar)Object.assign(state.applicability.declarations,barDeclarations());
    if(state.ring)Object.assign(state.applicability.declarations,ringDeclarations());
    if(state.fillet)Object.assign(state.applicability.declarations,fwjDeclarations());
    invalidate();render();
  };
  document.querySelectorAll('[data-declaration]').forEach(el=>el.onchange=()=>{state.applicability.declarations[el.dataset.declaration]=el.value;invalidate();});
  $('#declare-discontinuity-distance').oninput=e=>{
    const value=e.target.value.trim();
    if(value==='')delete state.applicability.declarations.discontinuity_distance;
    else state.applicability.declarations.discontinuity_distance=Number(value);
    invalidate();
  };
  function entry(id){return state.applicability.reviews[id]??={status:'requires_review',reviewer:'',evidence:'',bound_scope:null};}
  document.querySelectorAll('[data-review]').forEach(el=>el.oninput=()=>{
    const e=entry(el.dataset.review);e[el.dataset.reviewKey]=el.value;e.bound_scope=null;invalidate();
  });
  document.querySelectorAll('[data-bind-review]').forEach(button=>button.onclick=()=>perform(async()=>{
    const e=entry(button.dataset.bindReview);
    if(e.status!=='requires_review'&&(!e.reviewer.trim()||!e.evidence.trim()))throw new Error('Enter a reviewer name and evidence before recording this review.');
    const screened=await api('/api/applicability',{method:'POST',body:JSON.stringify(requestPayload())});
    e.bound_scope=screened.scope_fingerprint;invalidate();await checkApplicability();
  }));
}

function propertyNumber(key,label,value,unit,group) {
  let kfield='',note='';
  if(key==='upper_shelf_toughness'&&unit==='psi√in'){unit='ksi√in';kfield=' data-kfield="1"';if(value!=null)value=shiftDecimal(value,-3);}
  // 0.99.49 (owner feedback, EDR-H90): the specified minimum yield is prefilled from the Assessment yield strength and says so
  if(key==='specified_yield'&&group==='material')note=`<small class="field-help" id="property-specified_yield-note">${esc(specifiedYieldNote(value))}</small>`;
  const ay0=state.inputs&&state.inputs.yield_strength;
  const relink=(key==='specified_yield'&&group==='material'&&!state.yieldLinked)?`<button type="button" class="link-button" data-relink-field="specified_yield">Use the Assessment yield strength${ay0!=null?` (${fmt(ay0,0)} ${esc(unit)})`:''}</button>`
    :(key==='yield_strength'&&group==='residual'&&!state.residualYieldLinked)?`<button type="button" class="link-button" data-relink-field="residual-yield_strength">Use the Assessment yield strength${ay0!=null?` (${fmt(ay0,0)} ${esc(unit)})`:''}</button>`
    :(key==='upper_shelf_toughness'&&group==='material'&&(value!=null||(state.fieldOverride&&state.fieldOverride.upper_shelf_toughness)))?`<button type="button" class="link-button" data-relink-field="upper_shelf_toughness">Use the default cap</button>`:'';
  const input=`<div><label for="property-${key}">${esc(label)} (${esc(unit)})</label><input id="property-${key}" data-property="${group}" data-key="${key}"${kfield} type="number" step="any" value="${esc(value??'')}">${note}${relink?`<small class="field-help">${relink}</small>`:''}</div>`;
  // 0.99.69 (owner feedback round 2, F2-1): a value the workbench already holds is shown as derived, not asked for a second time
  const ay=state.inputs&&state.inputs.yield_strength;
  if(key==='specified_yield'&&group==='material'&&state.yieldLinked&&value!=null)
    return derivedField(key,`${label} (${unit})`,`σmsys = <b>${fmt(value,0)} ${esc(unit)}</b>, the Assessment yield strength. The 9F method reads the specified minimum at ambient; enter it only if it differs.`,input,'Enter a different value');
  if(key==='upper_shelf_toughness'&&group==='material'&&value==null)
    return derivedField(key,`${label} (${unit})`,`Cap <b>${unit==='ksi√in'?'100 ksi√in':`${fmt(100000*sifFactor,2)} MPa√m`}</b> applies${unit==='ksi√in'?'':' (100 ksi√in converted, the value the engine uses)'}: the unknown-chemistry limit of 9F.4.2.1(e)(1). A higher cap needs qualifying chemistry or test evidence recorded below.`,input,'Enter an override');
  if(key==='yield_strength'&&group==='residual'&&state.residualYieldLinked&&value!=null)
    return derivedField('residual-yield_strength',`${label} (${unit})`,`Base-material yield = <b>${fmt(value,0)} ${esc(unit)}</b>, the Assessment yield strength; the yield-basis rule above is applied to it.`,input,'Enter a different value');
  return input;
}
function derivedField(key,caption,text,input,action){
  if(state.fieldOverride&&state.fieldOverride[key])return input;
  return `<div class="derived-field" id="derived-${key}"><span class="field-caption">${esc(caption)}</span><p class="plain-note">${text} <button type="button" class="link-button" data-reveal-field="${key}">${esc(action)}</button></p><div hidden>${input}</div></div>`;
}
function specifiedYieldNote(value){
  const u=units().stress;
  if(state.yieldLinked)return 'Prefilled from the Assessment yield strength and following it; an entry here makes it independent.';   // 0.99.70: the flag alone (R-87)
  return `Entered: the specified minimum at ambient, in ${u} (the Assessment yield strength is ${state.inputs.yield_strength??'blank'}).`;
}
// 0.99.70 (Codex R-87): every change of the Assessment yield strength, typed or applied from the materials library, passes through here:
// a consumer that is linked (the prefilled σmsys, 0.99.50 R-73; the Annex 9D base yield, 0.99.69) follows it, an entered one stays.
// The flags are the only link contract; equality is never inferred and the displays read the flags alone.
function assessmentYieldChanged(value){
  const r=state.profiles&&state.profiles.residual;if(r&&r.mode==='annex_9d'&&state.residualYieldLinked)r.yield_strength=value;
  const m=state.material;if(m&&'specified_yield' in m&&state.yieldLinked)m.specified_yield=value;
}
// 0.99.69: the override buttons of the derived fields (bound by bindProperties)
function bindDerivedFields(){
  document.querySelectorAll('[data-reveal-field]').forEach(b=>b.onclick=()=>{(state.fieldOverride||(state.fieldOverride={}))[b.dataset.revealField]=true;render();queueMicrotask(()=>{const id=b.dataset.revealField==='residual-yield_strength'?'#property-yield_strength':'#property-'+b.dataset.revealField;const el=$(id);if(el)el.focus();});});
  document.querySelectorAll('[data-relink-field]').forEach(b=>b.onclick=()=>{                         // "Use shared value" / "Use the default": distinct from clearing
    const key=b.dataset.relinkField,ay=state.inputs.yield_strength;if(state.fieldOverride)delete state.fieldOverride[key];
    if(key==='specified_yield'&&state.material){state.material.specified_yield=ay??null;state.yieldLinked=true;}
    else if(key==='residual-yield_strength'&&state.profiles.residual){state.profiles.residual.yield_strength=ay??null;state.residualYieldLinked=true;}
    else if(key==='upper_shelf_toughness'&&state.material)state.material.upper_shelf_toughness=null;
    invalidate();render();
  });
}
function propertyText(key,label,value,group) {
  const required=group==='material'&&['reference_source','applicability_note'].includes(key)&&!(value||'').trim();   // 0.99.49: the run needs both texts
  return `<div class="wide"><label for="property-${group}-${key}">${esc(label)}${required?' <span class="muted">· required to run</span>':''}</label><textarea id="property-${group}-${key}" data-property="${group}" data-key="${key}" maxlength="2000" rows="2">${esc(value||'')}</textarea></div>`;
}
function propertySelectM(key,label,value,options) {
  return `<div><label for="property-material-${key}">${esc(label)}</label><select id="property-material-${key}" data-material-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${value===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
}
function propertySelect(key,label,value,options,group) {
  return `<div><label for="property-${group}-${key}">${esc(label)}</label><select id="property-${group}-${key}" data-property-select="${group}" data-key="${key}">${options.map(([v,l])=>`<option value="${v}" ${value===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
}
function defaultAnnex9d() {
  const base={mode:'annex_9d',condition:'as_welded',yield_basis:'specified_minimum',yield_strength:state.inputs.yield_strength??null,reference_surface:'inside',distance:null,source:'',applicability_note:''};state.residualYieldLinked=state.inputs.yield_strength!=null;   // 0.99.69: an explicit link, never inferred from equality
  // 0.99.49 (owner feedback, EDR-H92): the weld declared in the solution guide is the weld the profile starts from, when the route accepts it
  const joint=declaredJoint(),ch=state.relevance?.annex_9d_choices,circ=isCirc()||(isEmb()&&state.embedded?.orientation==='circumferential');
  const sphere=isSph()||(isEmb()&&state.embedded?.component==='sphere');
  const byJoint={longitudinal_seam:{weld:'longitudinal_seam',shell:sphere?'sphere':(isPlt()||isHole())?'storage_tank':'cylinder',direction:circ?'parallel':'perpendicular',weld_width:null},
    circumferential_girth:{weld:'circumferential_girth',shell:sphere?'sphere':'cylinder',direction:circ?'perpendicular':'parallel',heat_input:'low',weld_width:null},
    tee_fillet:{weld:'tee_joint',tee_member:'main_plate',direction:'perpendicular'},nozzle_corner:{weld:'corner_joint',corner_direction:'perpendicular',corner_member:'shell',corner_joint:'set_in',weld_width:null},
    branch_connection:{weld:'branch_connection',corner_direction:'perpendicular',corner_member:'shell',branch_material:'ferritic',weld_width:null},
    repair:{weld:'repair',repair_depth:null,repair_fit:'crack_depth_fit',repair_basis:'repair_dominant',weld_width:null}}[joint];
  if(byJoint&&(!ch||ch[byJoint.weld]))return {...base,...byJoint};
  if(byJoint)state.residualWeldFallback=joint;else state.residualWeldFallback=null;
  if(isFwj()||isRng()||((isPlt()||isHole())&&!isEmb()))return {...base,weld:'tee_joint',tee_member:'main_plate',direction:'perpendicular'};
  if(isNoz())return {...base,weld:'corner_joint',corner_direction:'perpendicular',corner_member:'shell',corner_joint:'set_in',weld_width:null};
  if(isSph()||(isEmb()&&state.embedded?.component==='sphere'))return {...base,weld:'circumferential_girth',shell:'sphere',direction:'perpendicular',heat_input:'low',weld_width:null};
  if(isCirc()||(isEmb()&&state.embedded?.component==='cylinder'&&state.embedded?.orientation==='circumferential'))return {...base,weld:'circumferential_girth',shell:'cylinder',direction:'perpendicular',heat_input:'low',weld_width:null};
  return {...base,weld:'longitudinal_seam',shell:'cylinder',direction:'perpendicular',weld_width:null};
}
function declaredJoint(){const d=state.solutionSelection?.declaration||state.solutionGuideDecl;return d?(d.joint||'none'):null;}
const JOINT_WELD={longitudinal_seam:'longitudinal_seam',circumferential_girth:'circumferential_girth',tee_fillet:'tee_joint',nozzle_corner:'corner_joint',branch_connection:'branch_connection',repair:'repair'};
function residualWeldNote(){
  const j=declaredJoint();if(j==null)return '';
  if(j==='none')return `<p class="field-help warn" id="residual-weld-note">The solution guide records no weld at the flaw. An Annex 9D distribution is the residual stress at a weld: declare the weld joint in Method & coefficients · Solution guide, or record a sourced uniform value (9.3.4.3).</p>`;
  const p=state.profiles?.residual,w=JOINT_WELD[j],ch=state.relevance?.annex_9d_choices;
  // 0.99.50 (Codex R-76): the note states the weld actually selected; a declared weld the route does not take is said to be unavailable, never claimed as followed
  if(w&&p&&p.weld===w)return `<p class="field-help" id="residual-weld-note">Weld from the solution guide: ${esc(JOINTS[j]||j)}. The weld below was set from it; change it only if the flaw is at a different weld.</p>`;
  if(w&&ch&&!ch[w])return `<p class="field-help warn" id="residual-weld-note">The solution guide declares ${esc(JOINTS[j]||j)}, but this route takes no Annex 9D distribution for it (${esc(Object.keys(ch).join(', ')||'none')} only). The form shows ${esc(p?.weld||'')} instead: choose a supported weld deliberately, record a sourced uniform value, or change the declaration.</p>`;
  return `<p class="field-help warn" id="residual-weld-note">The solution guide declares ${esc(JOINTS[j]||j)}; the weld below is ${esc(p?.weld||'')}. Choose the weld deliberately or change the declaration.</p>`;
}
// 0.99.49 (owner feedback, EDR-H92): a through-wall residual or secondary profile on the KCSCLE1 pressure route needs full Eq. 9B.187 (G0–G4);
// choosing such a profile sets that method when the coefficients carry both rows, and says so; otherwise the fix is stated with the profile.
function profileNeedsFullPressure(){
  const nonuniform=p=>!!p&&(p.mode==='annex_9d'||p.mode==='weld_9_5'||(p.mode==='polynomial'&&(p.coefficients||[]).slice(1).some(v=>v)));
  return state.example?.method==='KCSCLE1'&&!altCrack()&&state.crackType!=='through_wall'&&state.crackLength!=='infinite'&&(nonuniform(state.profiles?.residual)||nonuniform(state.profiles?.secondary));
}
function fullPressureAvailable(){const c=state.coefficients||{};return c.mode==='table_9b'||(c.mode==='example'&&!!state.example?.a1)||(c.mode==='manual'&&Array.isArray(c.a1)&&c.a1.length===7&&c.a1.every(v=>Number.isFinite(v)));}   // 0.99.77: a manual A1 row counts only when its seven values are entered
function adoptFullPressure(){state.pressureSif='equation_9b_187';if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';state.pressureSifAuto=true;}
// 0.99.77 (owner feedback round 2, F2-5c): the note names the route the assessment is on and what carries the profile, and offers the
// switch where it is needed: full Eq. 9B.187 when the coefficients carry both rows, otherwise the automatic Table 9B.12 coefficients with
// full Eq. 9B.187 in one click (manual rows entered before are kept and can be restored in Method & coefficients).
function coefficientSourceLabel(){const m=state.coefficients?.mode;return m==='table_9b'?'automatic Table 9B.12 coefficients':m==='manual'?'the manual A0/A1 rows':`the ${esc(state.example?.title||'example')} coefficients`;}
function residualRouteText(){
  const method=state.example?.method||'';
  if(!method||altCrack()||state.crackType==='through_wall'||state.crackLength==='infinite')return '';
  if(method==='KCSCLE2')return `Route ${method}: the polynomial solution carries the through-wall profile through its own coefficients (${coefficientSourceLabel()}).`;
  if(method==='KCSCLE1')return state.pressureSif!=='equation_9b_187'?`Route ${method} with the G0 approximation: it cannot carry a through-wall profile.`:fullPressureAvailable()?`Route ${method}: full Eq. 9B.187 carries the through-wall profile with G0–G4 from ${coefficientSourceLabel()}.`:`Route ${method}: full Eq. 9B.187 is selected, but ${coefficientSourceLabel()} carry no complete A1 row, so the run will ask for it.`;
  return '';
}
const profileFixButtons=()=>fullPressureAvailable()?'<button type="button" class="template-chip" id="residual-use-full" data-profile-fix="full">Use full Eq. 9B.187</button>':'<button type="button" class="template-chip" id="residual-use-table" data-profile-fix="table">Use automatic Table 9B.12 coefficients with full Eq. 9B.187</button>';
function residualPressureNote(){
  const nonuniform=p=>!!p&&(p.mode==='annex_9d'||p.mode==='weld_9_5'||(p.mode==='polynomial'&&(p.coefficients||[]).slice(1).some(v=>v)));
  if(!profileNeedsFullPressure()){const t=nonuniform(state.profiles?.residual)?residualRouteText():'';return t?`<p class="field-help" id="residual-pressure-note">${esc(t)}</p>`:'';}
  if(state.pressureSif==='equation_9b_187'&&!fullPressureAvailable())return `<p class="field-help warn" id="residual-pressure-note">${esc(residualRouteText())} ${profileFixButtons()} (the switch keeps any manual rows for restoring)</p>`;
  if(state.pressureSif==='equation_9b_187')return `<p class="field-help" id="residual-pressure-note">${esc(residualRouteText())} Pressure stress-intensity method: full Eq. 9B.187 (Method & coefficients)${state.pressureSifAuto?', set when this profile was chosen':''}. A through-wall profile needs all five influence coefficients, which the G0 approximation does not carry.</p>`;
  return `<p class="field-help warn" id="residual-pressure-note">${esc(residualRouteText())} A through-wall profile needs full Eq. 9B.187 with G0–G4; the G0 approximation selected in Method & coefficients cannot carry it and the run is refused. ${profileFixButtons()}${fullPressureAvailable()?'':' (the A1 row is not available from '+coefficientSourceLabel()+'; the switch keeps any manual rows for restoring)'}</p>`;
}
function applyProfileFix(kind){
  if(kind==='table'&&state.coefficients?.mode!=='table_9b'){if(state.coefficients?.mode==='manual')state.coefficientsKept=state.coefficients;state.coefficients={mode:'table_9b'};}
  adoptFullPressure();invalidate();render();
  status(kind==='table'?'Automatic Table 9B.12 coefficients and full Eq. 9B.187 selected; the through-wall profile is carried (Method & coefficients)':'Full Eq. 9B.187 selected; the through-wall profile is carried (Method & coefficients)');
}
// The distribution the entered residual profile gives, before any run (0.99.77, F2-5b): the equation and clause, the figures the clause
// cites (named, not reproduced), the polynomial in the clause coordinate and its through-thickness plot, from /api/request-check.
function residualDistributionHtml(){
  const p=state.profiles?.residual;if(!p||p.mode==='uniform')return '';
  const c=state.inputCheck,r=c?.residual,err=c?.residual_error,note=c?.residual_note,u=units();
  let body;
  if(!c)body='<p class="field-help">Computing the distribution from the entered inputs…</p>';
  else if(err)body=`<p class="field-help warn" id="residual-distribution-error">The distribution cannot be computed from these inputs: ${esc(err)}</p>`;
  else if(!r)body=`<p class="field-help" id="residual-distribution-note">${esc(note||'The distribution is shown once its inputs are entered.')}</p>`;
  else{
    const d=r.annex_9d||{},figs=d.figures||[],co=r.coefficients||[];
    const what=r.mode==='annex_9d'?`Eq${(d.equations||[]).length>1?'s':''}. ${(d.equations||[]).join(', ')} (clause ${d.clause||''})`:r.mode==='weld_9_5'?'Example 9.5 weld branch (9D.22 with the 9D.24 attenuation)':`imported polynomial${r.basis_clause?` (${r.basis_clause})`:''}`;
    const poly=co.map((v,i)=>!i||v?`${i?(v<0?' − ':' + '):(v<0?'−':'')}${esc(fmt(Math.abs(v),4))}${i?`·(x/t)${i>1?'<sup>'+i+'</sup>':''}`:''}`:'').join('');   // zero higher terms are not printed
    const origin=r.mode==='annex_9d'?(d.reference_surface==='outside'?'x = 0 at the cracked surface after reflecting the clause coordinate through the wall (the reference side is the far surface)':'x = 0 at the cracked surface, which is the clause reference side'):'x = 0 at the cracked surface';
    const att=d.attenuation!=null&&d.attenuation!==1?` · attenuation ${esc(fmt(d.attenuation,4))} applied (${esc(d.attenuation_note||'')})`:'';
    const range=d.fit_range_x_over_t!=null&&d.fit_range_x_over_t<1?` · fitted over x/t ≤ ${esc(fmt(d.fit_range_x_over_t,4))} (the crack depth)`:'';
    body=`<p class="plain-note" id="residual-distribution-line"><b>Distribution:</b> ${what}${figs.length?` · ${figs.map(f=>`Figure ${esc(f.id)}`).join(', ')}`:''}.<br>σʳ(x) = ${poly} ${esc(u.stress)}; ${origin}${att}${range}.</p>${figs.length?`<ul class="check-list" id="residual-distribution-figures">${figs.map(f=>`<li><small>Figure ${esc(f.id)} — ${esc(f.title)} (${esc(f.role)}; supplied 2021 PDF ${esc(String(f.pdf_page))}). The figure is not reproduced here.</small></li>`).join('')}</ul>`:''}${profileChart({residual:{coefficients:co,unit:r.unit,annex_9d:d}},'Residual through-wall distribution from the entered inputs, before the run, coordinate x/t from zero to one')}`;
  }
  return `<div class="wide" id="residual-distribution"><h4 class="section-title">Through-thickness distribution before the run</h4>${body}${p.mode==='annex_9d'?'':residualPressureNote()}</div>`;
}
function annex9dGeometryHelp() {
  if(isFwj())return 'Crack at a fillet-weld toe: select the tee joint (9D.11). The main-plate distribution (Eqs. 9D.49–9D.57) is a two-piece line from σʳys at the toe; it is fitted over the whole thickness and applied to KFWSCE1 through its equivalent membrane and bending stress (Eqs. 9B.4/9B.5, EDR-C87).';
  if(isRng())return 'Crack at a ring-stiffener fillet-weld toe: select the tee joint (9D.11) with the shell as the main plate (EDR-C88); the distribution enters through G0–G4 of the 360° crack.';
  if(isNoz())return 'Nozzle corner crack: select the corner joint or branch connection (9D.10). The through-thickness distribution is mapped onto the crack bisector with depth x = s/√2 (EDR-C89).';
  if(isPlt())return 'Plate: tee joint (9D.11) for fillet-welded attachments, a butt weld (storage tank courses 9D.9 → 9D.6) or a repair weld (9D.12).';
  if(isSph())return 'Sphere or head: set the shell to sphere; the circumferential weld reads as 9D.7 and the meridional seam as 9D.8 (the cylinder girth and seam equations).';
  if(isCirc())return 'Circumferential flaw: the stress normal to the flaw is axial — girth weld with stress perpendicular to the weld (9D.5.1, by heat input) or seam with stress parallel (9D.6.2).';
  if(isEmb())return 'Embedded crack: a full-thickness distribution for the parent joint (butt weld of the cylinder or sphere, or a plate tee joint); repair and crack-face fits are refused.';
  if(isBar())return 'Bar or bolt: no weld joint — Annex 9D does not apply; enter a uniform residual stress with its basis.';
  return 'Longitudinal cylinder flaw: seam with stress perpendicular to the weld (9D.6.1, Eq. 9D.22) or girth weld with stress parallel (9D.5.2, Eqs. 9D.14–9D.19); repair welds (9D.12) and nozzle corner joints (9D.10) are also available.';
}
function annex9dEditor(p,kind,u) {
  const butt=['longitudinal_seam','circumferential_girth'].includes(p.weld),tee=p.weld==='tee_joint';
  const direction=p.direction||(p.weld==='longitudinal_seam'||tee?'perpendicular':'parallel');
  const girthPerp=p.weld==='circumferential_girth'&&direction==='perpendicular'&&(p.shell||'cylinder')!=='storage_tank';
  return `<p class="field-help">Annex 9D through-thickness residual stress (9.3.4.3(c); PDF 822–833). ${esc(annex9dGeometryHelp())} The clause coordinate starts at the reference side (9D.2.6); 'inside' keeps it at the cracked surface, 'outside' reflects it through the wall. Uniform PWHT values follow 9D.4.1 only when uniform PWHT per the original construction code is established. Pressure-test reductions are not applied. Nonuniform profiles in the cylinder templates need KCSCLE2 or the full pressure equation (9B.187 inside, 9B.188 outside).</p>${residualWeldNote()}${residualPressureNote()}<div class="field-grid">
    ${propertySelect('weld','Weld',p.weld,[['longitudinal_seam','Longitudinal / meridional seam (9D.6, 9D.8)'],['circumferential_girth','Circumferential girth weld (9D.5, 9D.7)'],['tee_joint','Tee joint · full-penetration or fillet weld (9D.11)'],['repair','Repair weld (9D.12)'],['corner_joint','Nozzle corner joint (9D.10)'],['branch_connection','Piping branch connection (9D.10.4)']],kind)}
    ${butt?`${propertySelect('shell','Shell',p.shell||'cylinder',[['cylinder','Cylinder (9D.5 / 9D.6)'],['sphere','Sphere or head (9D.7 / 9D.8)'],['storage_tank','Storage tank course (9D.9 → 9D.6)']],kind)}
    ${propertySelect('direction','Residual stress direction',direction,[['perpendicular','Perpendicular to the weld seam'],['parallel','Parallel to the weld seam']],kind)}
    ${girthPerp?`${propertySelect('heat_input','Linear heat input class (9D.5.1(a), Table 9D.1)',p.heat_input||'low',[['low','Low · q/t ≤ 50 J/mm² (32.3 kJ/in²) · conservative bound (9D.9)'],['medium','Medium · 50–120 J/mm² (32.3–77.4 kJ/in²), ferritic (9D.8)'],['high','High · q/t > 120 J/mm² (77.4 kJ/in²) (9D.7)']],kind)}
    ${propertyNumber('mean_radius','Mean radius, r (rc for a sphere; for 2√(rt))',p.mean_radius,u.length,kind)}
    ${propertySelect('weld_material','Weld material family (9D.5.1(b))',p.weld_material||'ferritic',[['ferritic','Ferritic steel'],['austenitic','Austenitic stainless (medium heat input → low distribution)']],kind)}
    ${pressureTestFields(p,kind)}<details class="wide method-notes" id="residual-heat-input" ${p.welding_process||p.heat_input_rate!=null||p.arc_current!=null?'open':''}><summary>Optional: heat input from the welding procedure (replaces the class above)</summary><div class="field-grid"><div class="wide"><label for="wps-pick-${kind}">Weld procedure from the library</label><div class="method-actions"><select id="wps-pick-${kind}" data-wps-kind="${kind}"><option value="">— choose a procedure —</option>${((state.library&&state.library.procedures)||[]).map(x=>`<option value="${esc(x.id)}">${esc(x.name)} · ${esc(x.process)} (rev ${x.revision})</option>`).join('')}</select><button type="button" class="button" data-wps-apply="${kind}">Apply</button><span class="field-help" data-wps-error="${kind}"></span></div></div>
    ${propertySelect('welding_process','Welding process (Table 9D.1, when the procedure is unknown)',p.welding_process||'',[['','Not used'],['SMAW','SMAW'],['SAW','SAW'],['GTAW','GTAW'],['GMAW','GMAW']],kind)}
    ${p.welding_process?propertySelect('heat_input_bound','Table 9D.1 value',p.heat_input_bound||'average',[['average','Average'],['upper_bound','Upper bound']],kind):''}
    ${propertyNumber('heat_input_rate','Heat input q (optional; replaces the class)',p.heat_input_rate,u.stress==='MPa'?'J/mm':'kJ/in',kind)}
    ${propertyNumber('arc_current','Welding current, I (optional, with V and u)',p.arc_current,'A',kind)}
    ${propertyNumber('arc_voltage','Arc voltage, V',p.arc_voltage,'V',kind)}
    ${propertyNumber('travel_speed','Travel speed, u',p.travel_speed,u.stress==='MPa'?'mm/s':'in/min',kind)}
    <p class="field-help wide">Heat input: enter the class from the welding procedure, or q directly, or I, V and u (q = I·V/u, Eq. 9D.5 in J/mm; q = 0.06·I·V/u, Eq. 9D.6 in kJ/in). q/t is compared with 50 and 120 J/mm² (32.3 and 77.4 kJ/in²); a computed class replaces the entered one and is recorded. Table 9D.1 gives averages by process when the procedure is unknown; low is always the conservative bound.</p></div></details>`:''}
    <p class="field-help wide">${esc(direction==='perpendicular'?(p.weld==='longitudinal_seam'||(p.shell||'cylinder')==='storage_tank'?'Stress perpendicular to the seam: Eq. 9D.22, attenuation to zero over 1.0w–2.0w (9D.23/9D.24). Cylinder: longitudinal flaw.':'Stress perpendicular to the girth weld: Eqs. 9D.7–9D.9 by heat input, x from the side opposite the last pass; attenuation 9D.10–9D.13 ends at 2√(rt) (thin sections reverse to −0.5σʳ over w–2w). Cylinder: circumferential flaw.'):(p.weld==='longitudinal_seam'||(p.shell||'cylinder')==='storage_tank'?'Stress parallel to the seam: uniform σʳys (Eq. 9D.25), attenuation to zero over 1.0w–1.5w (9D.26/9D.27). Cylinder: circumferential flaw.':'Stress parallel to the girth weld: Eqs. 9D.14–9D.19 (linear from σᵢʳ by thickness to σʳys), attenuation to zero over 1.0w–1.5w (9D.20/9D.21). Cylinder: longitudinal flaw.'))}</p>`:''}
    ${tee?`${propertySelect('tee_member','Member containing the flaw (Figure 9D.12)',p.tee_member||'main_plate',[['main_plate','Main plate · Eqs. 9D.49–9D.57 (9D.11.1)'],['stay_plate','Stay plate · Eqs. 9D.60–9D.63 (9D.11.2)']],kind)}
    ${propertySelect('direction','Residual stress direction',direction,[['perpendicular','Perpendicular to the weld (9D.11.x.1)'],['parallel','Parallel to the weld (9D.11.x.2, same distribution)']],kind)}
    ${(p.tee_member||'main_plate')==='main_plate'?propertySelect('profile_fit','Polynomial used for K',p.profile_fit||'full_thickness',[['full_thickness','Fourth-order fit over the whole thickness (preserves membrane and bending)'],['crack_face','Fourth-order fit over the crack face (G0–G4 solutions only)']],kind):''}
    <p class="field-help wide">9D.11 (PDF 831–832): x is measured from the toe of the fillet weld. Main plate: σʳ = σʳys at the toe falling to σₘʳ at x/t = 0.275, then linear to σₒʳ at the far face, with σₘʳ and σₒʳ by thickness (t ≤ 6.35 mm uniform; t > 25 mm: σₘʳ = 0, σₒʳ = 0.5σʳys). Stay plate: a quartic with β by thickness. Attenuation: full to 1.5t from the plate face, linear to zero at 2.0t (9D.58/9D.59).</p>`:''}
    ${['corner_joint','branch_connection'].includes(p.weld)?`${propertySelect('corner_direction','Residual stress direction',p.corner_direction||'perpendicular',[['perpendicular','Perpendicular to the weld seam'],['parallel','Parallel to the weld seam']],kind)}
    ${p.weld==='corner_joint'?propertySelect('corner_joint','Joint (Figure 9D.8)',p.corner_joint||'set_in',[['set_in','Set-in nozzle · Weld Joint A (9D.10.1)'],['set_on','Set-on nozzle · Weld Joint B (9D.10.2)'],['pad_fillet','Reinforcing-pad shell fillet · Weld Joint C (9D.10.3)']],kind):propertySelect('branch_material','Material family',p.branch_material||'ferritic',[['ferritic','Ferritic · Eqs. 9D.45/9D.47'],['austenitic','Austenitic stainless · uniform σʳys (9D.46/9D.48)']],kind)}
    ${propertySelect('corner_member','Member containing the flaw',p.corner_member||'shell',[['shell','Shell / run pipe'],['nozzle_neck','Nozzle neck / branch pipe']],kind)}
    ${propertyNumber('corner_shell_thickness','Shell thickness, ts (blank = component t)',p.corner_shell_thickness,u.length,kind)}
    ${propertyNumber('corner_shell_radius','Shell mean radius, rs (for Ls, Eqs. 9D.31–9D.33)',p.corner_shell_radius,u.length,kind)}
    <p class="field-help wide">9D.10 (PDF 827–830): perpendicular, Eq. 9D.28 (symmetric quartic, yield at both surfaces, zero at mid-wall) or the branch Eqs. 9D.45/9D.46; parallel, uniform σʳys (9D.36) or Eqs. 9D.47/9D.48. The distance y is measured past the nozzle outside surface (shell flaw) or past the shell outside surface (nozzle-neck flaw); pad attenuation uses the pad weld width w. For a flaw under a reinforcing pad the code sums the corner-joint and pad-weld contributions — this profile is one contribution.</p>`:''}
    ${p.weld==='repair'?`${propertyNumber('repair_depth','Repair depth from last pass, tw',p.repair_depth,u.length,kind)}
    ${propertySelect('repair_fit','Profile used for K',p.repair_fit||'crack_depth_fit',[['crack_depth_fit','Fourth-order fit over the crack face'],['uniform_upper_bound','Uniform σys,r upper bound']],kind)}
    ${propertySelect('repair_basis','Repair basis · 9D.12.1(a)',p.repair_basis||'repair_dominant',[['repair_dominant','Repair dominates · Eqs. 9D.64/9D.65'],['original_modified','Shallow repair or flaw opposite · original modified by yield']],kind)}
    ${propertySelect('original_weld',p.repair_basis==='original_modified'?'Original joint (profile and attenuation)':'Original joint (attenuation only)',p.original_weld||'',[['','Not used'],['longitudinal_seam','Longitudinal seam (9D.22, 9D.24)'],['circumferential_girth','Girth weld (9D.14–9D.19, 9D.21)']],kind)}
    ${p.repair_basis==='original_modified'?propertySelect('original_reference_surface','Original weld reference side (9D.2.6)',p.original_reference_surface||'inside',[['inside','Inside surface'],['outside','Outside surface']],kind):''}
    <p id="repair-note" class="field-help wide">${p.repair_basis==='original_modified'?'9D.12.1(a) (PDF 833): for a shallow repair, or a flaw on the side opposite the repair, the original as-welded distribution is used, modified by yield over the repair depth: max(original, σʳys) in the repair zone (project reading). The flaw is at the inside surface; the repair may be at either surface.':'9D.12 (PDF 833): σʳ = σʳys for x ≤ tw (Eq. 9D.64), then linear to zero at the far surface (Eq. 9D.65), with x from the last repair pass, which must be the cracked (inside) surface. The repair must be deep enough to dominate.'} As-welded only. The polynomial is fitted over the crack face at each crack size; its maximum deviation is recorded.</p>`
      :propertySelect('condition','Condition',p.condition,[['as_welded','As-welded'],['pwht_uniform','Uniform PWHT per construction code (9D.4.1)']],kind)}
    ${propertySelect('yield_basis','Yield basis',p.yield_basis,[['specified_minimum','Specified minimum + 10 ksi / 69 MPa (9D.1/9D.2)'],['actual','Actual yield strength']],kind)}
    ${propertyNumber('yield_strength','Base-material yield strength',p.yield_strength,u.stress,kind)}
    ${propertySelect('reference_surface',p.weld==='repair'?'Surface of the last repair pass':tee?'Surface carrying the weld toe (clause x = 0)':'Side opposite widest groove / last pass',p.reference_surface,tee?[['inside','The cracked surface (toe crack)'],['outside','The surface opposite the crack']]:(outsideExample()?[['inside','Outside surface (the cracked surface)'],['outside','Inside surface (opposite the crack)']]:[['inside','Inside surface (typical)'],['outside','Outside surface']]),kind)}
    <details class="wide method-notes" id="residual-optional" ${p.weld_width!=null||p.distance!=null?'open':''}><summary>Optional: the flaw away from the weld (attenuation with distance, 9D.2.5)</summary><div class="field-grid">
    ${tee?'':propertyNumber('weld_width','Weld width, w (optional)',p.weld_width,u.length,kind)}
    ${propertyNumber('distance',tee?'Distance from the plate face, y (optional; 9D.58/9D.59)':'Distance from weld centerline, y (optional)',p.distance,u.length,kind)}</div></details>
    ${propertyText('source','Weld procedure / property source',p.source,kind)}${propertyText('applicability_note','Weld condition, PWHT and reference-side evidence',p.applicability_note,kind)}</div>`;
}
function profileEditor(kind) {
  const p=state.profiles[kind],u=units();
  const choices=kind==='residual'?[['uniform','Supplied uniform stress'],['polynomial','Imported fourth-order polynomial'],['weld_9_5','Example 9.5 · as-welded longitudinal seam'],['annex_9d','Annex 9D · weld residual distribution']]:[['none','No secondary stress'],['polynomial','Imported fourth-order polynomial']];
  return `<section class="form-section"><h3 class="section-title">${kind==='residual'?'Residual':'Secondary'} stress</h3><label for="${kind}-mode">Profile method</label><select id="${kind}-mode" data-profile-mode="${kind}">${choices.map(([v,label])=>`<option value="${v}" ${outsideReproduction()&&!['uniform','none'].includes(v)?'disabled':''} ${p.mode===v?'selected':''}>${esc(label)}</option>`).join('')}</select>${kind==='residual'&&p.mode==='uniform'?`<div class="field-grid">${field('residual_stress','Uniform residual stress (9.3.4.3; with its source below)',u.stress)}</div>`:''}${p.mode==='uniform'?`<p class="field-help">Uses the uniform residual-stress value on the Assessment tab. At a weld, 9.3.4.3(c) expects an Annex 9D distribution; a uniform value needs its basis recorded or the run carries a review flag.</p>${kind==='residual'?`<div class="field-grid">${propertyText('source','Basis of the uniform value (test data, source report, remote from welds)',p.source,kind)}</div>`:''}`:p.mode==='none'?'<p class="field-help">Secondary stress intensity is zero.</p>':p.mode==='polynomial'?`<p class="field-help">σ(x) = Σ σi (x/t)ⁱ, x = 0 at the inside surface. Enter stresses normal to the crack plane. No crack-face pressure is added to this profile. Nonuniform profiles require KCSCLE2 or full Eq. 9B.187 with both A0/A1 rows. The original G0-only pressure mode supports uniform profiles.</p><div class="profile-coefficients">${p.coefficients.map((v,i)=>`<div><label for="${kind}-sigma-${i}">σ${i} (${u.stress})</label><input id="${kind}-sigma-${i}" data-profile="${kind}" data-index="${i}" type="number" step="any" value="${esc(v??'')}"></div>`).join('')}</div><div class="field-grid">${propertyText('source','Profile source and coordinate evidence',p.source,kind)}${kind==='residual'?propertySelect('basis','Annex 9D route of this distribution (9D.2.7 alternative solutions / 9D.2.8 welding simulation)',p.basis||'',[['','Not stated'],['literature','Literature (9D.2.7)'],['measurement','Field or laboratory measurement (9D.2.7)'],['experimental_analysis','Experimental analysis (9D.2.7)'],['numerical_analysis','Numerical analysis (9D.2.7)'],['welding_simulation','Welding simulation (9D.2.8 / 9D.13)'],['other','Other documented basis (9D.2.7)']],kind):''}</div>`:p.mode==='annex_9d'?annex9dEditor(p,kind,u):`<p class="field-help">Selected 9D.6 example branch: full-penetration longitudinal seam, parallel flaw, no PWHT. Uniform through-thickness maximum 1.230 × (weld yield + 10,000 psi), attenuated linearly over distance/w = 1…2 only. Supply the weld yield basis separately from assessment-temperature yield.</p><div class="field-grid">${propertyNumber('weld_yield_strength','Weld yield basis',p.weld_yield_strength,u.stress,kind)}${propertyNumber('weld_width','Weld width, w',p.weld_width,u.length,kind)}${propertyNumber('distance','Flaw distance from weld centerline',p.distance,u.length,kind)}${propertyText('source','Weld/property source',p.source,kind)}${propertyText('applicability_note','Weld condition and applicability evidence',p.applicability_note,kind)}</div>`}${kind==='residual'&&p.mode!=='uniform'?residualDistributionHtml():''}</section>`;
}
async function loadLibrary(){try{const [materials,procedures,groups]=await Promise.all([api('/api/library/materials'),api('/api/library/weld-procedures'),api('/api/library/groups')]);state.library={materials,procedures,groups};}catch(e){state.library={materials:[],procedures:[],groups:{groups:[]},error:e.message};}if(state.mode==='dev'&&state.devTab==='materials')renderDevelopment();else if(state.mode==='workspace'&&state.tab==='properties'){
  // Replace only the library card: a full render here would wipe whatever the user is typing on Material & stress.
  const card=$('#library-card');if(card){card.outerHTML=libraryCard();bindLibraryCard();}}}
function libraryCard(){
  const L=state.library,ref=state.materialReference,u=units();
  if(!L){loadLibrary();return '<div class="card" id="library-card"><div class="card-body plain-note">Loading the materials library…</div></div>';}
  const mats=L.materials||[];
  return `<div class="card" id="library-card"><div class="card-head"><h2>Materials library · 2E.2.1</h2><span class="chip ${ref?'':'amber'}">${ref?'APPLIED':mats.length?mats.length+' MATERIALS':'EMPTY'}</span></div><div class="card-body basis-form">
    ${ref?`<p class="plain-note" id="material-reference"><b>${esc(ref.name)}</b>${ref.specification?` · ${esc(ref.specification)}`:''} · revision ${ref.revision} at ${fmt(ref.temperature,1)} ${esc(u.temperature)}: yield ${fmt(ref.yield_strength,0)} ${esc(u.stress)}${ref.tensile_strength?`, tensile ${fmt(ref.tensile_strength,0)} ${esc(u.stress)}`:''}${ref.modulus?`, E ${fmt(ref.modulus,0)} ${esc(u.stress)}`:''}.<br><small>${esc(ref.provenance)}</small><br>${Math.abs(ref.yield_strength-state.inputs.yield_strength)>1e-6*Math.max(1,ref.yield_strength)?'<span class="warn">The yield strength input was edited after applying; the edit governs and both values are recorded.</span>':'The inputs match the library values; edit them freely — the record keeps both.'}${materialAppliedNote(ref)}</p><div class="method-actions"><button type="button" class="link-button" id="material-reference-clear">Remove the reference</button></div>`:'<p class="plain-note">Apply a library material to fill, at the assessment temperature (Table 2E.7 or the specification minimums), the yield strength, the FAD tensile strength when recorded, and E where the active method uses E at the assessment temperature. A test-temperature E (test data, Master Curve test results) is never overwritten. Its provenance is recorded on the run; values stay editable.</p>'}
    <div class="field-grid"><div class="wide"><label for="library-material">Library material</label><select id="library-material"><option value="">— choose —</option>${mats.map(m=>`<option value="${esc(m.id)}">${esc(m.name)}${m.specification?' · '+esc(m.specification):''} (rev ${m.revision}, ${esc(m.unit_system)})</option>`).join('')}</select></div>
    <div class="wide method-actions"><button type="button" class="button" id="library-apply" ${mats.length?'':'disabled'}>Apply at ${fmt(state.inputs.temperature,1)} ${esc(u.temperature)}</button><button type="button" class="link-button" id="library-manage">Manage the library</button><span id="library-error" class="field-help"></span></div></div></div></div>`;
}
function bindLibraryCard(){
  if($('#library-manage'))$('#library-manage').onclick=()=>{openDevelopment().then(()=>{state.devTab='materials';state.library=null;renderDevelopment();});};
  if($('#material-reference-clear'))$('#material-reference-clear').onclick=()=>{state.materialReference=null;invalidate();render();};
  if($('#library-apply'))$('#library-apply').onclick=async()=>{
    const id=$('#library-material').value;if(!id){$('#library-error').textContent='Choose a material first.';return;}
    try{
      const r=await api(`/api/library/materials/${id}/strength`,{method:'POST',body:JSON.stringify({temperature:state.inputs.temperature,unit_system:state.inputs.unit_system})});
      state.materialReference={library_id:r.library_id,revision:r.revision,name:r.name,specification:r.specification,material_group:r.material_group,material_class:r.material_class,temperature:r.temperature,unit_system:r.unit_system,yield_strength:r.yield_strength,tensile_strength:r.tensile_strength,modulus:r.modulus,provenance:r.provenance};
      state.inputs.yield_strength=r.yield_strength;assessmentYieldChanged(r.yield_strength);   // 0.99.70 (Codex R-87): linked consumers follow the library value too
      if(r.tensile_strength){state.fad=state.fad||defaultFad();state.fad.tensile_strength=r.tensile_strength;}
      if(r.modulus)for(const [,obj,key] of assessmentModulusTargets())obj[key]=r.modulus;      // 0.99.37 (UI-021)
      if(state.fad&&r.material_class&&r.material_class!=='unknown'){state.fad.lr_max_basis=r.material_class;state.fad.cutoff_source=`Library material ${r.name}${r.specification?' ('+r.specification+')':''}, revision ${r.revision}: Figure 9.19 note 2 class ${r.material_class}`;}
      const eTo=r.modulus?assessmentModulusTargets().map(([label])=>label):[];
      status(`Applied ${r.name}: yield ${fmt(r.yield_strength,0)} ${units().stress}${r.tensile_strength?', FAD tensile strength':''}${eTo.length?', E to '+eTo.join(', '):r.modulus?' (E recorded only: the active methods take no assessment-temperature E)':''}`);invalidate();render();
    }catch(e){$('#library-error').textContent=e.message;}
  };
}
// 0.99.37 (UI-021, EDR-H76): where a library E (at the assessment temperature) goes. Providers that take a test-temperature E are not listed.
function assessmentModulusTargets(){
  const t=[],m=state.material;
  if(['upper_shelf_charpy','austenitic_table'].includes(m?.mode)&&!(m.mode==='upper_shelf_charpy'&&m.option==='B'))t.push(['the toughness method',m,'modulus']);
  if(state.fadCurve)t.push(['the Method B curve',state.fadCurve,'modulus']);
  if(state.methodC)t.push(['Method C',state.methodC,'modulus']);
  if(state.tearing)t.push(['Method D',state.tearing,'modulus']);
  if(state.lbbOptions)t.push(['leak-before-break',state.lbbOptions,'modulus']);
  return t;
}
function materialAppliedNote(ref){
  const near=(a,b)=>a!=null&&b!=null&&Math.abs(Number(a)-Number(b))<=1e-6*Math.max(1,Math.abs(Number(b)));
  const rows=[];
  if(ref.tensile_strength)rows.push(near(state.fad?.tensile_strength,ref.tensile_strength)?'FAD tensile strength matches':'<span class="warn">FAD tensile strength differs from the library value</span>');
  if(ref.modulus){const t=assessmentModulusTargets();
    rows.push(t.length?t.map(([label,obj,key])=>near(obj[key],ref.modulus)?`E in ${label} matches`:`<span class="warn">E in ${label} differs from the library value</span>`).join(' · ')
      :'E recorded only: the active methods take no assessment-temperature E'+(['test_data','master_curve'].includes(state.material?.mode)?' (the test-temperature E is the test record’s own)':''));}
  return rows.length?`<br><small id="material-applied">${rows.join(' · ')}</small>`:'';
}
function defaultDeclaration(){
  const geo=isFwj()?'fillet_tee_joint':isRng()?'ring_stiffened_cylinder':isBar()?(state.bar.shape==='bolt'?'bolt':'bar'):isNoz()?'nozzle':isEmb()?state.embedded.component:isArb()?arbDeclarations().component:isHole()?'plate_with_hole':isPlt()?'plate':isSph()?'sphere':'cylinder';
  const crack=isNoz()?'corner':isEmb()?'embedded':(state.crackType==='through_wall'||state.sphere?.shape==='through_wall'||state.plate?.shape==='through_wall'||state.hole?.shape?.startsWith('tc'))?'through_wall':'surface';
  const full=state.crackLength==='infinite'||state.circumferential?.shape==='360'||state.sphere?.shape==='360'||state.plate?.shape==='infinite'||state.embedded?.shape==='infinite'||state.bar?.shape==='360'||(state.arbitrary&&!state.arbitrary.family.endsWith('semi'));
  const surface=state.circumferential?.surface||state.sphere?.surface||state.arbitrary?.surface||state.example?.surface||'inside';
  return {component:geo,crack,orientation:state.circumferential||state.embedded?.orientation==='circumferential'||state.arbitrary?.family?.startsWith('cyl_circ')?'circumferential':'longitudinal',extent:full?'full':'finite',surface:surface==='outside'?'outside':'inside',
    loading:isArb()||(state.example?.method==='KCSCLE2'&&!altCrack())?'polynomial':'pressure',joint:'none',attachment:null,shell:isNoz()?state.nozzle.shell:null};
}
async function fetchSolutionGuide(){
  const d=state.solutionGuideDecl||(state.solutionGuideDecl=defaultDeclaration()),key=JSON.stringify(d);
  let g;try{g=await api('/api/solution-guide',{method:'POST',body:key});}catch(e){g={error:e.message,candidates:[]};}
  // The declaration may have changed while this request was in flight: never show candidates for an earlier declaration.
  if(JSON.stringify(state.solutionGuideDecl)!==key){await fetchSolutionGuide();return;}
  state.solutionGuide=g;
  // 0.99.43 (Codex T42-4): a late response replaces only the guide card, so a field being typed elsewhere keeps its focus and text
  const card=$('#solution-guide-card');
  if(card&&state.mode==='workspace'&&state.tab==='method'){
    // 0.99.44 (EDR-H85): a field being typed inside the card itself (the reason) keeps its focus and caret across the replacement
    const a=document.activeElement,inside=a&&a!==card&&card.contains(a),id=inside&&a.id,sg=inside&&a.dataset?.sg,caret=inside&&typeof a.selectionStart==='number'?[a.selectionStart,a.selectionEnd]:null;
    card.outerHTML=solutionGuideCard();bindSolutionGuide();syncControls();
    const again=id?document.getElementById(id):sg?$(`#solution-guide-card [data-sg="${sg}"]`):null;
    if(again){again.focus();if(caret&&typeof again.setSelectionRange==='function')try{again.setSelectionRange(...caret);}catch{}}
  }
  else if(state.mode==='workspace'&&state.tab==='method')render();
}
function solutionGuideCard(){
  const d=state.solutionGuideDecl||(state.solutionGuideDecl=state.solutionSelection?clone(state.solutionSelection.declaration):defaultDeclaration());
  if(!state.solutionGuide&&!state.solutionGuidePending){state.solutionGuidePending=true;queueMicrotask(()=>fetchSolutionGuide().finally(()=>{state.solutionGuidePending=false;}));}
  const g=state.solutionGuide,sel=state.solutionSelection;
  const form=declarationFields(d,'sg',g?.offered_loadings);
  const statusChip=s=>`<span class="chip ${s==='available'?'':'amber'}">${esc({available:'AVAILABLE',not_implemented:'NOT AVAILABLE',tool_only:'TOOL ONLY',loading_not_supported:'LOADING NOT OFFERED'}[s]||s)}</span>`;
  const list=g?(g.candidates.length?g.candidates.map(c=>`<div class="guide-candidate ${sel&&sel.chosen===c.id?'chosen':''}" data-candidate="${esc(c.id)}"><div class="guide-head"><b>${esc(c.title)}</b>${statusChip(c.status)}${sel&&sel.chosen===c.id?' <span class="chip">CHOSEN</span>':''}</div>
      <p class="field-help">${c.solutions.map(s=>`${esc(s.code)} (${esc(s.clause||'—')})${s.reference_stress?` · ${esc(s.reference_stress.code)} (${esc(s.reference_stress.clause)})`:''}`).join('; ')}${c.solutions[0]?`<br>${esc(c.solutions[0].title)}`:''}${c.note?`<br>${esc(c.note)}`:''}</p>
      ${c.status==='available'?`<button type="button" class="button" data-apply-candidate="${esc(c.id)}">Apply this route</button>`:''}</div>`).join(''):`<p class="plain-note">${esc(g.empty_reason||'No candidates.')}</p>`):'<p class="plain-note">Loading candidates…</p>';
  return `<div class="card" id="solution-guide-card"><div class="card-head"><h2>Solution guide · Annex 9B/9C/9D</h2><span class="chip ${sel&&sel.chosen?'':'amber'}">${sel&&sel.chosen?'ROUTE CHOSEN':'NOT RECORDED'}</span></div><div class="card-body basis-form">
    <p class="plain-note">Declare the flaw and its location; the guide lists the Annex 9B solutions this product offers, their Annex 9C reference-stress pairs and the Annex 9D clause for the weld. You choose; the run records the declaration, the choice, your reason and every alternative.</p>${form}
    ${loadingNote(g,d,'sg')}${g&&g.comparison?`<p class="plain-note guide-compare">${esc(g.comparison)}</p>`:''}<div class="guide-list">${list}</div>
    ${g&&g.residual?`<p class="plain-note" id="guide-residual"><b>Residual stress:</b> ${esc(g.residual.text)}</p>`:''}
    ${g&&g.general?`<details class="method-notes" id="guide-general"><summary>Annex 9B.1 / 9C.1 · how the compendia are to be used</summary><p>${g.general.map(x=>`<b>${esc(x.clause)}</b> ${esc(x.statement)}`).join('<br>')}</p></details>`:''}
    ${sel&&sel.chosen?`<div class="field-grid"><div class="wide"><label for="sg-reason">Reason for the choice (recorded on the run)</label><input id="sg-reason" maxlength="2000" value="${esc(sel.reason||'')}"></div></div>${(sel.reason||'').trim()?'':'<p class="field-help warn">Enter the reason to record the selection on the run.</p>'}<div class="method-actions"><button type="button" class="link-button" id="sg-clear">Clear the selection</button></div>`:''}
  </div></div>`;
}
function bindSolutionGuide(){
  const card=$('#solution-guide-card');if(!card)return;
  card.querySelectorAll('[data-sg]').forEach(el=>el.onchange=()=>{const d=state.solutionGuideDecl;d[el.dataset.sg]=el.value;normalizeDeclaration(d);state.solutionGuide=null;render();});
  if($('#sg-reason'))$('#sg-reason').oninput=e=>{state.solutionSelection.reason=e.target.value;invalidate();};
  if($('#sg-clear'))$('#sg-clear').onclick=()=>{state.solutionSelection=null;invalidate();render();};
  card.querySelectorAll('[data-apply-candidate]').forEach(b=>b.onclick=()=>applyCandidate(state.solutionGuide.candidates.find(c=>c.id===b.dataset.applyCandidate)));
  card.querySelectorAll('[data-sg-loading]').forEach(b=>b.onclick=()=>{const d=state.solutionGuideDecl;d.loading=b.dataset.sgLoading;normalizeDeclaration(d);state.solutionGuide=null;render();});
}
function applyCandidate(c){
  const r=c.route||{},fire=(id,v)=>{const el=$(id);if(el&&el.value!==v){el.value=v;el.dispatchEvent(new Event('change'));}};
  const geo=c.geometry==='cylinder'?'cylinder':c.geometry;
  if(r.template_method&&state.example.method!==r.template_method){showError(new Error(`This route needs a ${r.template_method} example (${r.template_method==='KCSCLE1'?'pressure':'stress polynomial'}); open one from the published examples, then apply again.`));return;}
  if(r.surface&&c.geometry==='cylinder'&&r.orientation==='longitudinal'&&state.example.surface!==r.surface){showError(new Error(`This route needs an ${r.surface}-surface example; open one from the published examples, then apply again.`));return;}
  fire('#component-geometry',geo);
  if(geo==='cylinder'){
    fire('#crack-orientation',r.orientation||'longitudinal');
    if(r.orientation!=='circumferential'){fire('#crack-type',r.crack_type||'surface');if(r.crack_type!=='through_wall')fire('#crack-length',r.crack_length||'finite');}
    else for(const k of ['shape','surface','loading'])if(r[k]!==undefined)state.circumferential[k]=r[k];   // 0.99.10: the through-wall route carries no surface
  }else{
    const block=state[{sphere:'sphere',plate:'plate',hole:'hole',arbitrary:'arbitrary',embedded:'embedded',nozzle:'nozzle',bar:'bar',ring:'ring',fillet:'fillet'}[geo]];
    if(block)for(const k of ['shape','loading','component','orientation','shell','surface','cracks','family'])if(r[k]!==undefined)block[k]=r[k];
  }
  state.teeJunction=r.tee_junction?{junction:r.tee_junction,weld_description:state.teeJunction?.weld_description||'',stress_basis:state.teeJunction?.stress_basis||'',stiffness_note:state.teeJunction?.stiffness_note??null}:null;
  state.solutionSelection={declaration:clone(state.solutionGuideDecl),chosen:c.id,reason:state.solutionSelection?.reason||''};state.solutionRouteKey=null;
  status(`Applied route: ${c.title}`);invalidate();render();
}
function t0AdjustmentsEditor(m,u){
  const a=m.t0_adjustments,si=state.inputs.unit_system==='SI',rate=si?'MPa√m/s':'ksi√in/s';
  if(!a)return `<div class="lever-box" data-lever="t0"><p class="field-help">Loading rate, hydrogen and temper embrittlement shift T0 (9F.4.5–9F.4.7).</p><button type="button" class="button" data-lever-add="t0">Add T0 adjustments</button></div>`;
  const h=a.hydrogen,te=a.temper_embrittlement;
  const sel=(path,label,val,opts)=>`<div><label>${esc(label)}</label><select data-lever-path="${path}">${opts.map(([v,t])=>`<option value="${v}" ${String(val??'')===v?'selected':''}>${esc(t)}</option>`).join('')}</select></div>`;
  const num=(path,label,val,unit)=>`<div><label>${esc(label)}${unit?` (${esc(unit)})`:''}</label><input type="number" step="any" data-lever-path="${path}" value="${esc(val??'')}"></div>`;
  const txt=(path,label,val)=>`<div class="wide"><label>${esc(label)}</label><input maxlength="2000" data-lever-path="${path}" value="${esc(val??'')}"></div>`;
  return `<div class="lever-box" data-lever="t0"><h3 class="section-title">T0 adjustments · 9F.4.5–9F.4.7 <button type="button" class="link-button" data-lever-remove="t0">remove</button></h3><div class="field-grid">
    ${sel('loading_rate','Toughness for',a.loading_rate,[['static','Quasi-static initiation'],['dynamic','Dynamic initiation K1d (9F.4.5.2)'],['arrest','Crack arrest KIR (9F.4.5.3)']])}
    ${a.loading_rate==='dynamic'?num('k_rate_dynamic','Stress-intensity rate of the event, K̇',a.k_rate_dynamic,rate)+num('k_rate_static','Quasi-static rate (blank: '+(si?'1':'0.91')+')',a.k_rate_static,rate):''}
    ${a.loading_rate==='arrest'?num('nickel_percent','Nickel content (blank or ≤ 1 %: 9F.98/99)',a.nickel_percent,'%'):''}
    <div><label class="check-inline"><input type="checkbox" data-lever-toggle="hydrogen" ${h?'checked':''}> Dissolved hydrogen (9F.4.6.2)</label></div>
    ${h?num('hydrogen.concentration_ppm','Hydrogen concentration',h.concentration_ppm,'ppm')+sel('hydrogen.material','Steel',h.material,[['2.25cr_1mo','2.25Cr-1Mo · shift 50 °C (90 °F)'],['2.25cr_1mo_v','2.25Cr-1Mo-V · no shift'],['carbon_or_low_chrome','Carbon or low-chrome steel · arrest toughness']]):''}
    <div><label class="check-inline"><input type="checkbox" data-lever-toggle="temper_embrittlement" ${te?'checked':''}> Temper embrittlement (9F.4.7)</label></div>
    ${te?sel('temper_embrittlement.grade','Steel',te.grade,[['1.25cr_0.5mo','1.25Cr-0.5Mo (X̄)'],['2.25cr_1mo_base','2.25Cr-1Mo base metal (J)'],['2.25cr_1mo_weld','2.25Cr-1Mo weld metal (X̄)']])
      +(te.grade==='2.25cr_1mo_base'?num('temper_embrittlement.j_factor','J factor (blank: by vintage)',te.j_factor,'')+sel('temper_embrittlement.vintage','Vintage when J is unknown',te.vintage||'pre_1975',[['post_1990','Post 1990 · J = 100 (errata 23-879)'],['1975_1990','1975–1990 · J = 146'],['pre_1975','Prior to 1975 · J = 230']])
        :num('temper_embrittlement.x_bar',te.grade==='1.25cr_0.5mo'?'X̄ (blank: conservative 35)':'X̄ (blank: weld no worse than base)',te.x_bar,'')+(te.grade==='2.25cr_1mo_weld'?sel('temper_embrittlement.vintage','Base-metal vintage',te.vintage||'pre_1975',[['post_1990','Post 1990'],['1975_1990','1975–1990'],['pre_1975','Prior to 1975']]):'')):''}
    ${txt('basis','Basis (loading event, hydrogen measurement, chemistry source)',a.basis)}</div></div>`;
}
function constraint9hEditor(m,u){
  const c=m.constraint_9h;
  if(!c)return `<div class="lever-box" data-lever="c9h"><p class="field-help">Annex 9H raises the transition-region toughness for constraint loss at surface flaws in carbon and low-alloy steels (brittle fracture only).</p><button type="button" class="button" data-c9h-add="1">Apply the Annex 9H constraint adjustment</button></div>`;
  const inp=(k,label,v,num)=>`<div${num?'':' class="wide"'}><label>${esc(label)}</label><input ${num?'type="number" step="any"':'maxlength="2000"'} data-c9h="${k}" value="${esc(v??'')}"></div>`;
  return `<div class="lever-box" data-lever="c9h"><h3 class="section-title">Annex 9H constraint adjustment <button type="button" class="link-button" data-c9h-remove="1">remove</button></h3><div class="field-grid">
    ${inp('probability','Cumulative probability Pf',c.probability,true)}${inp('primary_membrane',`Primary σm over the crack depth (blank: from the stress polynomial on a polynomial route; required on a pressure route) (${u.stress})`,c.primary_membrane,true)}${inp('primary_bending',`Primary σb (${u.stress})`,c.primary_bending,true)}
    ${inp('primary_basis','Basis of a supplied primary σm, σb',c.primary_basis)}${inp('material_note','Material: carbon or low-alloy steel in the transition region, no overlay or cladding',c.material_note)}${inp('linearity_note','Stresses over 0 ≤ x ≤ a represented by membrane and bending',c.linearity_note)}</div></div>`;
}
function pressureTestFields(p,kind){
  const t=p.pressure_test;
  if(!t)return `<div class="wide lever-box" data-lever="pt-${kind}"><button type="button" class="link-button" data-lever-add="pt" data-kind="${kind}">Apply a quantified pressure-test reduction (9D.4.2)…</button></div>`;
  return `<div class="wide lever-box" data-lever="pt-${kind}"><h3 class="section-title">Pressure-test reduction · 9D.4.2 <button type="button" class="link-button" data-lever-remove="pt" data-kind="${kind}">remove</button></h3><div class="field-grid">
    <div><label>Factor on the as-welded distribution (0–1]</label><input type="number" step="any" min="0" max="1" data-pt-path="factor" data-kind="${kind}" value="${esc(t.factor??'')}"></div>
    <div><label>Flaw formed</label><select data-pt-path="flaw_timing" data-kind="${kind}">${[['after_test','After the pressure test'],['before_test','Before the test'],['unknown','Unknown']].map(([v,l])=>`<option value="${v}" ${t.flaw_timing===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>
    <div class="wide"><label>How the reduction was quantified (test conditions, geometry, reference)</label><input maxlength="2000" data-pt-path="basis" data-kind="${kind}" value="${esc(t.basis||'')}"></div></div>
    <p class="field-help">Not combined with PWHT (9D.4.1/9D.4.2); applied only to a flaw that formed after the test. The run carries a review flag.</p></div>`;
}
function redundancyFields(f){
  const r=f.redundancy_cutoff;
  if(!r)return `<div class="wide lever-box" data-lever="red"><button type="button" class="link-button" data-lever-add="red">Extend the cut-off for a redundant structure (Figure 9.19 note 3)…</button></div>`;
  return `<div class="wide lever-box" data-lever="red"><h3 class="section-title">Redundant structure · Figure 9.19 note 3, 9C.2.5.2(b) <button type="button" class="link-button" data-lever-remove="red">remove</button></h3><div class="field-grid">
    <div><label>Extended Lr cut-off (global collapse)</label><input type="number" step="any" data-red-path="lr_max" value="${esc(r.lr_max??'')}"></div>
    <div class="wide"><label>Analysis showing the plasticity is contained and global collapse follows Lr,max</label><input maxlength="2000" data-red-path="collapse_basis" value="${esc(r.collapse_basis||'')}"></div>
    <div class="wide"><label>Constraint: no cleavage under the local constraint (ferritic steels)</label><input maxlength="2000" data-red-path="constraint_note" value="${esc(r.constraint_note||'')}"></div></div></div>`;
}
function bindLevers(){
  document.querySelectorAll('[data-c9h-add]').forEach(b=>b.onclick=()=>{state.material.constraint_9h={probability:0.05,primary_membrane:null,primary_bending:null,primary_basis:null,material_note:'',linearity_note:''};invalidate();render();});
  document.querySelectorAll('[data-c9h-remove]').forEach(b=>b.onclick=()=>{delete state.material.constraint_9h;invalidate();render();});
  document.querySelectorAll('[data-c9h]').forEach(el=>el.oninput=()=>{const c=state.material.constraint_9h,k=el.dataset.c9h;c[k]=el.type==='number'?(el.value===''?null:Number(el.value)):(el.value===''&&k==='primary_basis'?null:el.value);invalidate();});
  const setPath=(obj,path,v)=>{const ks=path.split('.');let o=obj;for(const k of ks.slice(0,-1))o=o[k];o[ks[ks.length-1]]=v;};
  document.querySelectorAll('[data-lever-add]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.leverAdd;
    if(k==='t0')state.material.t0_adjustments={loading_rate:'static',basis:''};
    if(k==='pt')state.profiles[b.dataset.kind].pressure_test={factor:1,basis:'',flaw_timing:'after_test'};
    if(k==='red')state.fad.redundancy_cutoff={lr_max:null,collapse_basis:'',constraint_note:''};
    invalidate();render();});
  document.querySelectorAll('[data-lever-remove]').forEach(b=>b.onclick=()=>{
    const k=b.dataset.leverRemove;
    if(k==='t0')delete state.material.t0_adjustments;if(k==='pt')delete state.profiles[b.dataset.kind].pressure_test;if(k==='red')delete state.fad.redundancy_cutoff;
    invalidate();render();});
  const a=state.material&&state.material.t0_adjustments;
  document.querySelectorAll('[data-lever-path]').forEach(el=>{const handler=()=>{const v=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;setPath(a,el.dataset.leverPath,v);invalidate();if(el.tagName==='SELECT')render();};if(el.tagName==='SELECT')el.onchange=handler;else el.oninput=handler;});
  document.querySelectorAll('[data-lever-toggle]').forEach(el=>el.onchange=()=>{const k=el.dataset.leverToggle;if(el.checked)a[k]=k==='hydrogen'?{concentration_ppm:2,material:'2.25cr_1mo'}:{grade:'2.25cr_1mo_base',vintage:'pre_1975'};else delete a[k];invalidate();render();});
  document.querySelectorAll('[data-pt-path]').forEach(el=>{const t=state.profiles[el.dataset.kind].pressure_test;const h=()=>{t[el.dataset.ptPath]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;invalidate();};if(el.tagName==='SELECT')el.onchange=h;else el.oninput=h;});
  document.querySelectorAll('[data-red-path]').forEach(el=>el.oninput=()=>{state.fad.redundancy_cutoff[el.dataset.redPath]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;invalidate();});
}
const JR_TABLE=[['generic_cs_1','Generic CS-1'],['generic_cs_2','Generic CS-2'],['generic_cs_3','Generic CS-3'],['t304_ss','T 304 SS'],['generic_ss_smaw','Generic SS/SMAW'],['generic_ss_saw','Generic SS/SAW'],['a508_cl3','A508 Cl3'],['a106_grb_nps8','A106 Gr B (NPS 8 pipe)'],['tp304_ss_nps4','TP 304 SS (NPS 4 pipe)']];
function tearingPayload(){
  const t=state.tearing,n=v=>v===''||v===null||v===undefined?null:Number(v);
  return {jr_source:t.jr_source,table_material:t.jr_source==='table_9f3'?t.table_material:null,jr_c:t.jr_source==='supplied'?n(t.jr_c):null,jr_n:t.jr_source==='supplied'?n(t.jr_n):null,
    jr_initiation:t.jr_source==='supplied'?n(t.jr_initiation):null,modulus:n(t.modulus),poisson:n(t.poisson)??0.3,max_extension:n(t.max_extension),steps:Number(t.steps)||10,apply_to_length:!!t.apply_to_length,basis:t.basis||''};
}
// 0.99.22 (EDR-H61): Level 3 Method C inputs (Annex 9G.4.2) and the J-based FAD result.
function methodCFields(){
  const c=state.methodC||(state.methodC={modulus:typicalModulus(state.inputs.unit_system),poisson:0.3,steps_text:'',elastic_steps:2,operating_stress:null,k_sr:0,k_sr_source:'',source:''});
  const u=units(),res=state.result?.method_c,j=state.inputs.unit_system==='SI'?'kJ/m²':'in·lb/in²';
  const inp=(k,label,num)=>`<div${num?'':' class="wide"'}><label for="mc-${k}">${esc(label)}</label><input id="mc-${k}" data-mc="${k}" ${num?'type="number" step="any"':'maxlength="2000"'} value="${esc(c[k]??'')}"></div>`;
  return `<h3 class="section-title">Method C · J-based FAD (Annex 9G.4.2)</h3><div class="field-grid">${inp('modulus',`E (${u.stress})`,true)}${inp('poisson','ν',true)}${inp('elastic_steps','Load steps used for the elastic slope (STEP 5)',true)}${inp('operating_stress',`Operating primary stress (${u.stress})`,true)}${inp('k_sr',`Elastic K_I^SR (${state.inputs.unit_system==='SI'?'MPa√m':'psi√in'})`,true)}${inp('k_sr_source','How K_I^SR was obtained (crack-face traction or weight function)')}<div class="wide"><label for="mc-steps_text">Load steps: applied primary stress (${esc(u.stress)}) and J (${j}), one pair per line</label><textarea id="mc-steps_text" data-mc="steps_text" rows="5">${esc(c.steps_text||'')}</textarea></div>${inp('source','Finite element model, mesh and convergence evidence (9G.3)')}</div>${res?`<div class="source-note" id="method-c-result">F_ref = ${fmt(res.f_ref,5)} · K per unit stress ${fmt(res.k_elastic_per_stress,5)} · operating Lr = ${fmt(res.operating.lr,5)}, Kr = ${fmt(res.operating.kr,5)} · ${esc(res.status.replaceAll('_',' '))}</div>`:''}`;
}
function methodCPayload(){
  const c=state.methodC;return {modulus:c.modulus,poisson:c.poisson??0.3,elastic_steps:Number(c.elastic_steps)||2,operating_stress:c.operating_stress,k_sr:c.k_sr||0,k_sr_source:c.k_sr_source||'',source:c.source||'',
    steps:String(c.steps_text||'').split(/\n/).map(l=>l.trim()).filter(Boolean).map(l=>l.split(/[\s,;]+/).slice(0,2).map(Number))};
}
function level3Card(){
  const l=state.level3,t=state.tearing,u=units(),r=state.result,dt=r&&r.ductile_tearing;
  if(!l)return `<div class="card" id="level3-card"><div class="card-head"><h2>Level 3 · 9.4.4</h2><span class="chip amber">NOT RECORDED</span></div><div class="card-body"><p class="plain-note">Record a Level 3 assessment: Method A (Level 2 with Figure 9.19), B (material-specific FAD) or D (ductile tearing with a J-R curve), the 9.4.4.2 uncertainty treatment and the 9.4.4.3 documentation. Methods C and E are not available in this product.</p><button type="button" class="button" id="level3-add">Record a Level 3 assessment</button></div></div>`;
  if(!state.level3Studies){state.level3Studies=[];api('/api/studies?limit=100').then(x=>{state.level3Studies=x.items||[];if(state.tab==='method')render();}).catch(()=>{});}
  const sel=(id,label,val,opts)=>`<div><label for="${id}">${esc(label)}</label><select id="${id}">${opts.map(([v,tx])=>`<option value="${esc(v)}" ${String(val??'')===String(v)?'selected':''}>${esc(tx)}</option>`).join('')}</select></div>`;
  const inp=(id,label,val,type='text')=>`<div${type==='text'?' class="wide"':''}><label for="${id}">${esc(label)}</label><input id="${id}" ${type==='number'?'type="number" step="any"':'maxlength="2000"'} value="${esc(val??'')}"></div>`;
  const tear=l.method==='D'&&t?`<h3 class="section-title">Method D · J-R curve and crack extensions</h3><div class="field-grid">
      ${sel('l3-jr-source','J-R curve',t.jr_source,[['table_9f3','Table 9F.3 typical values'],['supplied','Supplied C_R, n_R']])}
      ${t.jr_source==='table_9f3'?sel('l3-jr-table','Material (Table 9F.3)',t.table_material,JR_TABLE):inp('l3-jr-c',`C_R (${u.length==='mm'?'(kJ/m²)/mmⁿ':'(in·lb/in²)/inⁿ'})`,t.jr_c,'number')+inp('l3-jr-n','n_R',t.jr_n,'number')+inp('l3-jr-i','J_i (optional)',t.jr_initiation,'number')}
      ${inp('l3-modulus',`Elastic modulus E (${u.stress})`,t.modulus,'number')}${inp('l3-poisson','Poisson ratio ν',t.poisson,'number')}
      ${inp('l3-max',`Maximum crack extension Δa (${u.length})`,t.max_extension,'number')}${inp('l3-steps','Number of assessment points',t.steps,'number')}
      <div><label class="check-inline"><input type="checkbox" id="l3-length" ${t.apply_to_length?'checked':''}> Apply Δa to the flaw length too (surface and embedded flaws; required for a through-wall crack, whose length is the dimension that extends)</label></div>
      ${inp('l3-tear-basis','J-R curve basis (source and why it represents the material)',t.basis)}</div>`:'';
  const results=dt?`<h3 class="section-title">Ductile tearing · ${esc(dt.outcome.replaceAll('_',' '))}</h3><p class="field-help">${esc(dt.outcome_text)}</p><div class="scroll-table"><table class="trace-table" id="tearing-results"><thead><tr><th>Δa</th><th>a</th><th>J_R</th><th>K_mat</th><th>Lr</th><th>Kr</th><th>FAD</th></tr></thead><tbody>${dt.points.map(p=>`<tr><td>${fmt(p.extension,4)}</td><td>${fmt(p.depth,4)}</td><td>${fmt(p.j_r,4)}</td><td>${fmt(p.k_mat,4)}</td><td>${p.lr==null?'—':fmt(p.lr,4)}</td><td>${p.kr==null?'—':fmt(p.kr,4)}</td><td>${p.blocked?'blocked':p.inside?'inside':'outside'}</td></tr>`).join('')}</tbody></table></div>`:'';
  return `<div class="card" id="level3-card"><div class="card-head"><h2>Level 3 · 9.4.4</h2><span class="chip">METHOD ${esc(l.method)}</span></div><div class="card-body basis-form"><div class="field-grid">
    ${sel('l3-method','Method (9.4.4.1)',l.method,[['A','A · Level 2 procedure, Figure 9.19 FAD'],['B','B · material-specific FAD (FAD curve card)'],['C','C · J-based FAD from finite element results (Annex 9G)'],['D','D · ductile tearing with a J-R curve'],['E','E · another recognized procedure (documented)']])}
    ${sel('l3-uncertainty','Uncertainty treatment (9.4.4.2)',l.uncertainty,[['sensitivity_analysis','Sensitivity analysis'],['partial_safety_factors','Partial safety factors'],['probabilistic_analysis','Probabilistic analysis']])}
    ${sel('l3-study','Saved study for the sensitivity analysis (optional)',l.study_id||'',[['','— none —'],...(state.level3Studies||[]).map(x=>[x.id,x.name])])}
    ${inp('l3-reference','What was varied or which factors, and the outcome',l.uncertainty_reference)}${inp('l3-doc','Documentation (9.4.4.3): calculation note or report reference',l.documentation)}</div>
    ${tear}${l.method==='C'?methodCFields():''}${l.method==='E'?`<div class="field-grid"><div class="wide"><label for="l3-method-e">Method E: the recognized procedure used (BS 7910, R-6, …), its basis and its result</label><textarea id="l3-method-e" rows="3" maxlength="4000">${esc(l.method_e_procedure||'')}</textarea></div></div>`:''}${results}<p class="field-help">Method C evaluates the Annex 9G.4.2 steps from the finite element results you enter; the product performs no finite element analysis. Method E is recorded as documentation. Recording Level 3 does not make the record acceptable.</p>
    <div class="method-actions"><button type="button" class="link-button" id="level3-remove">Remove the Level 3 record</button></div></div></div>`;
}
function bindLevel3(){
  if($('#level3-add'))$('#level3-add').onclick=()=>{state.level3={method:state.fadCurve?'B':'A',uncertainty:'sensitivity_analysis',uncertainty_reference:'',study_id:'',documentation:''};invalidate();render();};
  if($('#level3-remove'))$('#level3-remove').onclick=()=>{state.level3=null;state.tearing=null;invalidate();render();};
  const l=state.level3;if(!l)return;
  const on=(id,f,ev='oninput')=>{const el=$(id);if(el)el[ev]=e=>{f(e.target);invalidate();};};
  document.querySelectorAll('[data-mc]').forEach(el=>el.oninput=()=>{const k=el.dataset.mc;state.methodC[k]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;invalidate();});
  on('#l3-method-e',el=>{l.method_e_procedure=el.value||null;});
  on('#l3-method',el=>{l.method=el.value;state.tearing=el.value==='D'?(state.tearing||{jr_source:'table_9f3',table_material:'generic_cs_1',modulus:typicalModulus(state.inputs.unit_system),poisson:0.3,max_extension:state.inputs.unit_system==='SI'?5:0.2,steps:10,apply_to_length:true,basis:''}):null;render();},'onchange');
  on('#l3-uncertainty',el=>{l.uncertainty=el.value;},'onchange');on('#l3-study',el=>{l.study_id=el.value;},'onchange');
  on('#l3-reference',el=>{l.uncertainty_reference=el.value;});on('#l3-doc',el=>{l.documentation=el.value;});
  const t=state.tearing;if(!t)return;
  on('#l3-jr-source',el=>{t.jr_source=el.value;render();},'onchange');on('#l3-jr-table',el=>{t.table_material=el.value;},'onchange');
  for(const [id,k] of [['#l3-jr-c','jr_c'],['#l3-jr-n','jr_n'],['#l3-jr-i','jr_initiation'],['#l3-modulus','modulus'],['#l3-poisson','poisson'],['#l3-max','max_extension'],['#l3-steps','steps']])on(id,el=>{t[k]=el.value===''?null:Number(el.value);});
  on('#l3-tear-basis',el=>{t.basis=el.value;});on('#l3-length',el=>{t.apply_to_length=el.checked;},'onchange');
}
function relevanceKey(){
  if(!state.example)return '';
  const r=requestPayload(),g=['fillet','ring','bar','nozzle','embedded','plate','hole','arbitrary','sphere','circumferential'].find(k=>r[k]);
  return JSON.stringify([r.example_id,r.crack_type||'',r.crack_length||'',g||'',g?[r[g].shape,r[g].loading,r[g].component,r[g].surface,r[g].shell||null,r[g].family||null,r[g].orientation||null]:null,(r.material||{}).mode,
    ((r.stress_profiles||{}).residual||{}).mode,(r.fad||{}).interaction_mode,!!r.component,!!r.remaining_life,!!r.load_cases]);
}
async function refreshRelevance(){
  const key=relevanceKey();if(!key||key===state.relevanceKey)return;
  state.relevanceKey=key;
  try{const r=await api('/api/input-relevance',{method:'POST',body:JSON.stringify(requestPayload())});if(state.relevanceKey===key){const before=JSON.stringify(state.relevance?.unused||null);state.relevance=r;
    // A new assessment hides unused inputs, so a change in the set re-renders; otherwise the inputs are updated in place.
    if(state.example?.generic&&before!==JSON.stringify(r.unused)&&state.tab==='assessment')render();else applyRelevanceDom();}}
  catch(e){state.relevance=null;}
}
// Applies the relevance to the inputs already on the page, in place: no re-render, so typing and focus are never interrupted.
function relevanceNote(n){
  return state.example?.generic&&state.inputs&&Object.entries(state.relevance?.fields||{}).every(([k,v])=>v.used!==false||state.inputs[k]==null)
    ?`${n} input${n===1?'':'s'} this solution does not use ${n===1?'is':'are'} hidden.`
    :`${n} input${n===1?' is':'s are'} not used by the selected route and ${n===1?'is':'are'} greyed out; their values are kept but cannot affect the result.`;
}
// 0.99.38 (UI-014, EDR-H78): the Annex 9D choices the server guard accepts for the route (/api/input-relevance annex_9d_choices). Refused
// options are disabled with the reason; a value already saved that the route refuses stays selected and is flagged, never silently changed.
function applyResidualChoices(){
  const ch=state.relevance?.annex_9d_choices;if(!ch)return;
  const p=state.profiles?.residual;
  for(const sel of document.querySelectorAll('[data-property-select="residual"]')){
    const key=sel.dataset.key;if(!['weld','shell','direction','profile_fit'].includes(key))continue;
    const allowed=key==='weld'?Object.keys(ch):(ch[p?.weld]||{})[{shell:'shells',direction:'directions',profile_fit:'fits'}[key]];
    if(!allowed)continue;
    for(const o of sel.options){const ok=allowed.includes(o.value);o.disabled=!ok;o.title=ok?'':'Not accepted for this route (the server refuses it)';}
    const host=sel.parentElement;host.querySelector('.residual-refused')?.remove();
    if(sel.value&&!allowed.includes(sel.value))host.insertAdjacentHTML('beforeend','<p class="field-help warn residual-refused">This choice is not accepted for the selected route; choose one of the enabled options.</p>');
  }
  if(!Object.keys(ch).length&&$('#residual-mode'))$('#residual-mode').querySelector('option[value="annex_9d"]')?.setAttribute('disabled','');
}
function applyRelevanceDom(){
  applyResidualChoices();
  const form=$('#inputs-form');if(!form||!state.relevance)return;
  for(const [key,rel] of Object.entries(state.relevance.fields||{})){
    const input=form.querySelector(`#${key}`);if(!input)continue;
    const wrap=input.closest('.field'),off=rel.used===false,label=wrap&&wrap.querySelector('label');
    if(wrap)wrap.classList.toggle('not-used',off);
    if(off){input.dataset.notUsed='1';input.disabled=true;input.setAttribute('aria-describedby',`${key}-unused`);}
    else if(input.dataset.notUsed){delete input.dataset.notUsed;input.disabled=state.busy;input.removeAttribute('aria-describedby');}
    if(wrap){if(off)wrap.dataset.fieldUnused=key;else delete wrap.dataset.fieldUnused;}
    let tag=label&&label.querySelector('.not-used-tag');
    if(off&&label&&!tag){tag=document.createElement('span');tag.className='not-used-tag';tag.textContent=' · not used';label.appendChild(tag);}
    if(!off&&tag)tag.remove();
    let note=wrap&&wrap.querySelector('.not-used-note');
    if(off&&wrap&&!note){note=document.createElement('p');note.className='field-help not-used-note';note.id=`${key}-unused`;wrap.appendChild(note);}
    if(off&&note)note.textContent=rel.reason;
    if(!off&&note)note.remove();
  }
  const n=state.relevance.unused.length;let banner=$('#relevance-note');
  if(n&&!banner){banner=document.createElement('p');banner.className='plain-note';banner.id='relevance-note';form.prepend(banner);}
  if(banner){if(n)banner.textContent=relevanceNote(n);else banner.remove();}
}
// 0.99.41 (R-58, EDR-H82): a malformed polynomial is sent as the text typed, which the server refuses, never as null ("use the base case");
// loadCaseErrors() names it so the form, Run and Save stop first.
function loadCaseErrors(){
  return (state.loadCases?.cases||[]).flatMap((c,i)=>['primary_stress','secondary_coefficients'].map(k=>({index:i,field:k,label:c.label,error:parseCasePolynomial(c[k]).error})).filter(x=>x.error));
}
function assertLoadCases(){
  const bad=loadCaseErrors();
  if(bad.length)throw new Error('Load case '+bad.map(b=>`“${b.label}” ${b.field==='primary_stress'?'primary stress':'secondary stress'}: ${b.error}`).join('; ')+' Correct it before running or saving.');
}
function loadCasesPayload(){
  const nums=s=>{const p=parseCasePolynomial(s);return p.error?String(s):p.value;};
  const num=v=>v===''||v===null||v===undefined?null:Number(v);
  return {basis:state.loadCases.basis,cases:state.loadCases.cases.map(c=>({label:c.label,pressure:num(c.pressure),temperature:num(c.temperature),residual_stress:num(c.residual_stress),primary_stress:nums(c.primary_stress),secondary_coefficients:nums(c.secondary_coefficients),note:c.note||''}))};
}
// 0.99.18 (EDR-H57): the 9.4.3.5 limiting flaw size and the level outcome of the last run.
function limitingFlawCard(){
  const lf=state.limitingFlaw,res=state.result?.limiting_flaw,lo=state.result?.level_outcome,u=units();
  return `<div class="card" id="limiting-flaw-card"><div class="card-head"><h2>Limiting flaw size · 9.4.3.5</h2><span class="chip ${lf?'':'amber'}">${lf?'ON':'OFF'}</span></div><div class="card-body basis-form"><p class="field-help">Grows the flaw in proportion to its aspect ratio (c only for a through-wall flaw, a only for an unbounded one) and repeats the Level 2 steps until the assessment point reaches the FAD.</p><label class="check-inline"><input type="checkbox" id="limiting-flaw-on" ${lf?'checked':''}> Find the limiting flaw size with the next run</label>${lf?`<div><label for="limiting-flaw-max">Largest size searched (times the inspected size)</label><input id="limiting-flaw-max" type="number" step="any" min="1.01" max="20" value="${esc(lf.max_scale??5)}"></div>`:''}
    ${res?`<div class="source-note" id="limiting-flaw-result"><b>${esc(res.status.replaceAll('_',' '))}</b>${res.scale!=null?` · ${fmt(res.scale,4)} × inspected size: a = ${fmt(res.depth,6)}, c = ${fmt(res.half_length,6)} ${esc(res.length_unit)}`:''} · ${esc(res.text)} (${res.count} evaluations)</div>`:''}
    ${lo?`<div class="source-note" id="level-outcome" data-criterion="${esc(lo.criterion)}">Level ${lo.level}: ${esc(lo.text)}${lo.actions?`<ul>${lo.actions.map(a=>`<li>${esc(a)}</li>`).join('')}</ul>`:''}</div>`:''}</div></div>`;
}
// 0.99.19 (EDR-H58): Annex 9I crack-front averaged K for Kr (9.4.3.4), longitudinal cylinder surface routes only.
function annex9iCard(){
  const longitudinal=!altCrack()&&!state.hole&&!state.arbitrary&&state.crackType!=='through_wall'&&state.crackLength!=='infinite'&&['KCSCLE1','KCSCLE2'].includes(state.example?.method);
  // 0.99.39 (UI-016, EDR-H79): never a hidden block the server refuses — a retained one is shown as a conflict with its removal
  if(!longitudinal)return state.annex9i?`<div class="card" id="annex-9i-card"><div class="card-head"><h2>Annex 9I · crack-front averaged K</h2><span class="chip amber">CONFLICT</span></div><div class="card-body"><p class="field-help warn" id="annex-9i-conflict">Annex 9I averaging is set from an earlier route but applies only to the longitudinal semi-elliptical cylinder crack; the run would be refused. <button type="button" class="link-button" id="annex-9i-remove">Remove Annex 9I from this assessment</button></p></div></div>`:'';
  const c=state.annex9i,res=state.result?.annex_9i,u=units();
  const inp=(k,label,num)=>`<div${num?'':' class="wide"'}><label for="c9i-${k}">${esc(label)}</label><input id="c9i-${k}" ${num?'type="number" step="any"':'maxlength="2000"'} data-c9i="${k}" value="${esc(c?.[k]??'')}"></div>`;
  return `<div class="card" id="annex-9i-card"><div class="card-head"><h2>Annex 9I · crack-front averaged K</h2><span class="chip ${c?'':'amber'}">${c?'ON':'OFF'}</span></div><div class="card-body basis-form"><p class="field-help">9.4.3.4: K for Kr averaged over the crack front (Eqs. 9I.1–9I.12) for brittle fracture of carbon and low-alloy steels in the transition region; recorded beside the peak-value FAD.</p><label class="check-inline"><input type="checkbox" id="c9i-on" ${c?'checked':''}> Evaluate Annex 9I with the next run</label>${c?`<div class="field-grid">${inp('material_note','Material: carbon or low-alloy steel in the transition region, no overlay or cladding')}${inp('linearity_note','Stresses over 0 ≤ x ≤ a represented by membrane and bending')}${inp('primary_membrane',`Primary σm over the crack depth (pressure route) (${u.stress})`,true)}${inp('primary_bending',`Primary σb (${u.stress})`,true)}${inp('primary_basis','Basis of the supplied primary σm, σb')}</div>`:''}
    ${res?`<div class="source-note" id="annex-9i-result">Ḡ0 = ${fmt(res.g0_average,5)}, Ḡ1 = ${fmt(res.g1_average,5)}, Ḡb = ${fmt(res.gb_average,5)} · K̄P = ${fmt(res.kp,5)}, K̄SR = ${fmt(res.ksr,5)} ${esc(res.sif_unit)} · Kr (Annex 9I) = ${res.kr==null?'—':fmt(res.kr,5)}${res.peak_kr!=null?` vs peak ${fmt(res.peak_kr,5)}`:''} · ${esc(String(res.status).replaceAll('_',' '))}</div>`:''}</div></div>`;
}
function bindAnnex9i(){
  if($('#annex-9i-remove'))$('#annex-9i-remove').onclick=()=>{state.annex9i=null;invalidate();render();status('Annex 9I removed: the route does not support it');};
  if($('#c9i-on'))$('#c9i-on').onchange=e=>{state.annex9i=e.target.checked?{material_note:'',linearity_note:'',primary_membrane:null,primary_bending:null,primary_basis:null}:null;invalidate();render();};
  document.querySelectorAll('[data-c9i]').forEach(el=>el.oninput=()=>{const k=el.dataset.c9i;state.annex9i[k]=el.type==='number'?(el.value===''?null:Number(el.value)):(el.value===''&&k==='primary_basis'?null:el.value);invalidate();});
}
function bindLimitingFlaw(){
  if($('#limiting-flaw-on'))$('#limiting-flaw-on').onchange=e=>{state.limitingFlaw=e.target.checked?{max_scale:5}:null;invalidate();render();};
  if($('#limiting-flaw-max'))$('#limiting-flaw-max').oninput=e=>{const v=Number(e.target.value);if(Number.isFinite(v)&&e.target.value!=='')state.limitingFlaw.max_scale=v;invalidate();};
}
function loadCasesCard(){
  const lc=state.loadCases,u=units(),res=state.result&&state.result.load_cases,gov=res&&res.governing?res.governing.index:null;
  const readonly=false;   // a reopened run is a new working state, like every other input
  const rows=lc?lc.cases.map((c,i)=>`<tr data-case="${i}"><td><input data-case-field="label" data-case-index="${i}" value="${esc(c.label)}" maxlength="80" ${readonly?'disabled':''}></td><td><input type="number" step="any" data-case-field="pressure" data-case-index="${i}" value="${esc(c.pressure)}" placeholder="base" ${readonly?'disabled':''}></td><td><input type="number" step="any" data-case-field="temperature" data-case-index="${i}" value="${esc(c.temperature)}" placeholder="base" ${readonly?'disabled':''}></td><td><input type="number" step="any" data-case-field="residual_stress" data-case-index="${i}" value="${esc(c.residual_stress)}" placeholder="base" ${readonly?'disabled':''}></td><td><input data-case-field="primary_stress" data-case-index="${i}" value="${esc(c.primary_stress)}" placeholder="σ0, σ1, σ2, σ3, σ4" ${readonly?'disabled':''} ${parseCasePolynomial(c.primary_stress).error?'aria-invalid="true"':''} aria-describedby="case-error-${i}"><small class="field-help warn" id="case-error-${i}" role="alert">${esc(parseCasePolynomial(c.primary_stress).error||parseCasePolynomial(c.secondary_coefficients).error||'')}</small></td><td>${readonly?'':`<button type="button" class="link-button" data-case-remove="${i}">Remove</button>`}</td></tr>`).join(''):'';
  const results=res?`<h3 class="section-title">Results · governing: ${esc(res.governing?res.governing.label:'none complete')}</h3><div class="scroll-table"><table class="trace-table load-case-results"><thead><tr><th>Case</th><th>Lr</th><th>Kr</th><th>Utilisation</th><th>Envelope</th></tr></thead><tbody>${res.cases.map((c,i)=>`<tr class="${i===gov?'governing':''}" data-case-result="${i}"><td>${esc(c.label)}${i===gov?' <span class="chip amber">GOVERNING</span>':''}</td><td>${c.lr==null?'—':fmt(c.lr,4)}</td><td>${c.kr==null?'—':fmt(c.kr,4)}</td><td>${c.utilisation==null?'—':fmt(c.utilisation,3)}</td><td>${c.blocked?`<span class="warn">blocked: ${esc(c.blocked.slice(0,120))}</span>`:esc((c.status||'').replaceAll('_',' '))}</td></tr>`).join('')}</tbody></table></div><p class="field-help">${esc(res.rule)}</p>`:'';
  return `<div class="card" id="load-cases-card"><div class="card-head"><h2>Load cases · 9.4.3.2 STEP 1</h2><span class="chip ${lc&&lc.cases.length?'':'amber'}">${lc&&lc.cases.length?lc.cases.length+' + BASE':'BASE ONLY'}</span></div><div class="card-body basis-form">
    <p class="field-help" id="load-case-destinations"></p><p class="plain-note">The entered inputs are the base case. Add the other applicable load cases (operating, upset, start-up, hydrotest…); each runs with the same flaw, solution and material, and the governing case is reported with a table of all cases. Blank fields keep the base-case value; pressure and residual in ${esc(u.stress)}, temperature in ${esc(u.temperature)}.</p>
    ${lc?`<div class="scroll-table"><table class="trace-table load-case-table"><thead><tr><th>Label</th><th>Pressure</th><th>Temperature</th><th>Residual σ</th><th>Primary σ0…σ4</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="field-grid"><div class="wide"><label for="load-cases-basis">Basis of the load cases</label><input id="load-cases-basis" maxlength="2000" value="${esc(lc.basis)}" ${readonly?'disabled':''}></div></div>`:''}
    ${readonly?'':`<div class="method-actions"><button type="button" class="button" id="load-case-add">Add a load case</button>${lc?`<button type="button" class="link-button" id="load-cases-clear">Remove all</button>`:''}</div>`}${results}</div></div>`;
}
function bindLoadCases(){
  const card=$('#load-cases-card');if(!card)return;
  if($('#load-case-add'))$('#load-case-add').onclick=()=>{if(!state.loadCases)state.loadCases={basis:'',cases:[]};state.loadCases.cases.push({label:`Case ${state.loadCases.cases.length+2}`,pressure:'',temperature:'',residual_stress:'',primary_stress:'',secondary_coefficients:'',note:''});invalidate();render();};
  if($('#load-cases-clear'))$('#load-cases-clear').onclick=()=>{state.loadCases=null;invalidate();render();};   // 0.99.24 (Codex R-36): other blocks untouched
  if($('#load-cases-basis'))$('#load-cases-basis').oninput=e=>{state.loadCases.basis=e.target.value;invalidate();};
  card.querySelectorAll('[data-case-field]').forEach(el=>el.oninput=()=>{const i=Number(el.dataset.caseIndex),c=state.loadCases.cases[i];c[el.dataset.caseField]=el.value;invalidate();
    if(el.dataset.caseField==='primary_stress'){const err=parseCasePolynomial(c.primary_stress).error||parseCasePolynomial(c.secondary_coefficients).error||'';   // 0.99.41 (R-58)
      if(parseCasePolynomial(c.primary_stress).error)el.setAttribute('aria-invalid','true');else el.removeAttribute('aria-invalid');const box=$('#case-error-'+i);if(box)box.textContent=err;}});
  card.querySelectorAll('[data-case-remove]').forEach(b=>b.onclick=()=>{state.loadCases.cases.splice(Number(b.dataset.caseRemove),1);if(!state.loadCases.cases.length)state.loadCases=null;invalidate();render();});
  applyCaseFieldSupport(card);
}
// 0.99.37 (UI-003, EDR-H77): the server says which load-case fields the selected route consumes (by perturbation) and where each goes;
// a field the route does not use is disabled with the reason, and a run with it is refused by the server as well.
const CASE_FIELD_LABEL={pressure:'Pressure',temperature:'Temperature',residual_stress:'Residual stress',primary_stress:'Primary σ0…σ4'};
async function applyCaseFieldSupport(card){
  if(!state.loadCases||!state.example)return;
  const payload=requestPayload();delete payload.load_cases;const key=JSON.stringify(payload);
  if(state.caseFields?.key!==key){
    try{state.caseFields={key,fields:await api('/api/load-case-fields',{method:'POST',body:key})};}
    catch{state.caseFields={key,fields:null};}           // incomplete inputs: the run reports any refusal per case
  }
  const f=state.caseFields.fields;if(!f||!document.body.contains(card))return;
  for(const [field,label] of Object.entries(CASE_FIELD_LABEL)){
    const used=f[field]?.used!==false;
    card.querySelectorAll(`[data-case-field="${field}"]`).forEach(el=>{if(!used){el.disabled=true;el.dataset.locked='unused';el.title=`${label}: the selected route does not use this input; enter the case on the route’s own loads.`;}});
  }
  const note=card.querySelector('#load-case-destinations');
  if(note)note.textContent='Case values go to: '+Object.entries(CASE_FIELD_LABEL).map(([k,l])=>`${l} → ${f[k]?.used===false?'not used by this route':f[k]?.applied_to}`).join('; ')+'.';
}
function bindWpsApply(){
  document.querySelectorAll('[data-wps-apply]').forEach(b=>b.onclick=()=>{
    const kind=b.dataset.wpsApply,sel=document.querySelector(`[data-wps-kind="${kind}"]`),err=document.querySelector(`[data-wps-error="${kind}"]`);
    const x=((state.library&&state.library.procedures)||[]).find(p=>p.id===sel.value);if(!x){err.textContent='Choose a procedure first.';return;}
    const p=state.profiles[kind];if(!p||p.mode!=='annex_9d')return;
    const us=state.inputs.unit_system==='US';if(x.unit_system!==state.inputs.unit_system){err.textContent=`The procedure is recorded in ${x.unit_system} units; the inputs are ${state.inputs.unit_system}.`;return;}
    for(const k of ['heat_input','heat_input_rate','arc_current','arc_voltage','travel_speed','welding_process','heat_input_bound'])delete p[k];
    if(x.arc_current&&x.arc_voltage&&x.travel_speed){p.arc_current=x.arc_current;p.arc_voltage=x.arc_voltage;p.travel_speed=x.travel_speed;}
    else if(['SMAW','SAW','GTAW','GMAW'].includes(x.process)){p.welding_process=x.process;p.heat_input_bound=x.heat_input_bound||'average';}
    if(x.pwht)p.condition='pwht_uniform';else p.condition='as_welded';
    if(x.weld_yield_strength){p.yield_strength=x.weld_yield_strength;p.yield_basis='specified_minimum';}
    const prov=`Weld procedure ${x.name} (library revision ${x.revision}): ${x.process}, ${x.arc_current?`${x.arc_current} A · ${x.arc_voltage} V · ${x.travel_speed} ${us?'in/min':'mm/s'}`:`Table 9D.1 ${x.heat_input_bound.replace('_',' ')}`}, ${x.pwht?'PWHT':'as welded'}${x.pwht_note?' ('+x.pwht_note+')':''}${x.weld_yield_strength?`; weld yield ${x.weld_yield_strength} ${us?'psi':'MPa'} (${x.weld_yield_basis||'basis not stated'})`:''}; source: ${x.provenance.source}${x.provenance.reference?' · '+x.provenance.reference:''}`;
    p.source=prov;status(`Applied ${x.name}`);invalidate();render();
  });
}
function linearHelper(target,lin,u){
  return `<div class="wide linear-helper"><label>Or a first-order polynomial σ(x) = σ0 + σ1·x/t, x from the ${esc(crackedSurfaceLabel())} (${esc(u.stress)})</label><div class="method-actions"><input type="number" step="any" data-linear="${target}" data-linear-i="0" value="${esc(lin?lin[0]:'')}" placeholder="σ0"><input type="number" step="any" data-linear="${target}" data-linear-i="1" value="${esc(lin?lin[1]:'')}" placeholder="σ1"><button type="button" class="button" data-linear-apply="${target}">Use σ0 + σ1·x/t</button></div>${lin?`<p class="field-help">Recorded as σ0 = ${fmt(lin[0],6)}, σ1 = ${fmt(lin[1],6)} → σm = σ0 + σ1/2, σb = −σ1/2.</p>`:''}</div>`;
}
function bindLinearHelpers(){
  document.querySelectorAll('[data-linear-apply]').forEach(b=>b.onclick=()=>{
    const t=b.dataset.linearApply,obj=t==='tw'?state.throughWallForm:state.sphere;if(!obj)return;
    const v=[0,1].map(i=>Number(document.querySelector(`[data-linear="${t}"][data-linear-i="${i}"]`).value||0));
    obj.linear_stress=v;obj.membrane_stress=v[0]+v[1]/2;obj.bending_stress=-v[1]/2;
    if(t==='tw')state.throughWallResult=null;else invalidate();render();
  });
}
function toughnessHelpers(){
  const u=units(),h=state.toughnessHelper||(state.toughnessHelper={cv:'',tt:'',t:'',tlocal:'',result:null,error:''}),si=state.inputs.unit_system==='SI';
  const r=h.result;
  return `<div class="card" id="toughness-helpers"><div class="card-head"><h2>Charpy and temperature helpers</h2></div><div class="card-body basis-form"><div class="field-grid">
    <div><label for="ss-cv">Sub-size Charpy energy (${si?'J':'ft·lb'})</label><input id="ss-cv" type="number" step="any" value="${esc(h.cv)}"></div>
    <div><label for="ss-tt">Sub-size transition temperature (${esc(u.temperature)})</label><input id="ss-tt" type="number" step="any" value="${esc(h.tt)}"></div>
    <div><label for="ss-t">Sub-size specimen thickness (${esc(u.length)})</label><input id="ss-t" type="number" step="any" value="${esc(h.t)}"></div>
    <div class="wide method-actions"><button type="button" class="button" id="ss-run">Convert to full size (9F.1–9F.4)</button><span class="field-help" id="ss-error">${esc(h.error||'')}</span></div></div>
    ${r?`<p class="plain-note" id="ss-result">Full-size energy ${fmt(r.cv_std,4)} ${si?'J':'ft·lb'} · T<sub>shift</sub> ${fmt(r.t_shift,4)} ${esc(u.temperature)} · full-size transition ${fmt(r.tt_std,4)} ${esc(u.temperature)} (Eqs. ${esc(r.equations.join(', '))}).<br><span class="warn">${esc(r.caution)}</span></p>`:''}
    <div class="field-grid"><div><label for="tdmt-local">Local mean one-day minimum temperature, T<sub>local</sub> (${esc(u.temperature)})</label><input id="tdmt-local" type="number" step="any" value="${esc(h.tlocal)}"></div>
    <div class="method-actions"><button type="button" class="button" id="tdmt-apply">Set the assessment temperature to T<sub>local</sub> + ${si?'8.3 °C':'15 °F'} (API 650 design metal temperature)</button></div></div>
    <p class="field-help">The design metal temperature rule is from API 650 practice, not from API 579; record its basis on the assessment.</p></div></div>`;
}
function bindToughnessHelpers(){
  const h=state.toughnessHelper;if(!h||!$('#toughness-helpers'))return;ownerChanged('toughness');
  for(const [id,k] of [['#ss-cv','cv'],['#ss-tt','tt'],['#ss-t','t'],['#tdmt-local','tlocal']])if($(id))$(id).oninput=e=>{h[k]=e.target.value;};
  $('#ss-run').onclick=async()=>{try{h.result=await api('/api/charpy-subsize',{method:'POST',body:JSON.stringify({unit_system:state.inputs.unit_system,cv_ss:Number(h.cv),tt_ss:Number(h.tt),t_ss:Number(h.t)})});h.error='';}catch(e){h.result=null;h.error=e.message;}render();};
  $('#tdmt-apply').onclick=()=>{if(h.tlocal===''){return;}state.inputs.temperature=Number(h.tlocal)+(state.inputs.unit_system==='SI'?15/1.8:15);invalidate();status(`Assessment temperature set to ${fmt(state.inputs.temperature,4)} (T_local + ${state.inputs.unit_system==='SI'?'8.3 °C':'15 °F'})`);render();};
}
function propertiesView() {
  const m=state.material,u=units();
  return `<div class="properties-grid"><div class="column-stack">${propertiesCheckHtml()}${materialCard()}${libraryCard()}<div class="card"><div class="card-head"><h2>Fracture toughness · Annex 9F</h2><span class="chip">SELECTED LOWER-BOUND CURVES</span></div><form class="card-body basis-form assessment-fields" id="toughness-form">${materialPreviewHtml()}${m.mode==='supplied'?`<div class="field-grid">${field('toughness','Supplied fracture toughness, Kmat',u.toughness)}</div>`:''}<label for="material-mode">Toughness method</label><select id="material-mode"><option value="supplied" ${m.mode==='supplied'?'selected':''}>Supplied Kmat</option><option value="indexed_curve" ${m.mode==='indexed_curve'?'selected':''}>Indexed ferritic-material curve</option><option value="master_curve" ${m.mode==='master_curve'?'selected':''}>Master Curve · transition region (9F.4.3)</option><option value="upper_shelf_charpy" ${m.mode==='upper_shelf_charpy'?'selected':''}>Upper shelf (9F.4.4.2 Option A Charpy or Option B)</option><option value="austenitic_table" ${m.mode==='austenitic_table'?'selected':''}>Austenitic stainless · Table 9F.2 (9F.4.12)</option><option value="asme_viii" ${m.mode==='asme_viii'?'selected':''}>ASME VIII Div 1/2 exemption-curve toughness (9F.3.5)</option><option value="test_data" ${m.mode==='test_data'?'selected':''}>Test result · critical J or CTOD (9F.76–9F.78)</option></select>${m.mode==='master_curve'?masterCurveEditor(m,u):m.mode==='indexed_curve'?`<div class="field-grid property-fields"><div><label for="material-curve">Curve</label><select id="material-curve"><option value="KIC" ${m.curve==='KIC'?'selected':''}>KIC · static initiation (9F.45)</option><option value="KIR" ${m.curve==='KIR'?'selected':''}>KIR · dynamic initiation / crack arrest (9F.47)</option></select></div>${masterCurveSelect('hydrogen','Can the service cause hydrogen embrittlement?',m.hydrogen||'',[['','Not stated (choose the curve)'],['no','No · KIC'],['yes','Yes · KIR'],['unknown','Unknown · KIR']])}${masterCurveSelect('tref_method','Reference temperature basis',m.tref_method||'supplied',[['supplied','Supplied Tref'],['table_9_2','From Part 9 Table 9.2 (Level 1 reference temperature, 9F.2.4.4)'],['charpy_exemption','From the ASME exemption curve and Charpy energy (Eq. 9F.29)']])}${(m.tref_method||'supplied')==='supplied'?propertyNumber('reference_temperature','Reference temperature, Tref',m.reference_temperature,u.temperature,'material'):masterCurveSelect('exemption_curve','ASME exemption curve',m.exemption_curve||'A',[['A','Curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']])+propertyNumber('specified_yield','Specified minimum yield strength, σmsys',m.specified_yield,u.stress,'material')+masterCurveSelect('steel_type','Steel',m.steel_type||'carbon',[['carbon','Carbon steel (Cv 20 J / 15 ft·lb)'],['low_alloy','Low-alloy steel (Cv 27 J / 20 ft·lb)']])+((m.tref_method||'supplied')==='charpy_exemption'?propertyNumber('charpy_energy','Charpy energy Cv for Tref (blank: the 9F.2.4.3 default)',m.charpy_energy,u.stress==='MPa'?'J':'ft·lb','material'):`<p class="field-help" id="table-9-2-note">Table 9.2 fixes the Charpy energy at 20 J / 15 ft·lb (carbon) or 27 J / 20 ft·lb (low alloy) and is printed for σmsys 30–50 ksi (carbon) and 30–80 ksi (low alloy), 200–360 / 200–560 MPa; Tref is interpolated between the printed rows and shown above (owner decision, EDR-H98).</p>`)}${propertyNumber('upper_shelf_toughness','Upper-shelf toughness cap override',m.upper_shelf_toughness,u.toughness,'material')}${propertyText('reference_source','Tref source and any upper-shelf cap basis',m.reference_source,'material')}${propertyText('applicability_note','Material condition and curve applicability evidence',m.applicability_note,'material')}</div><p class="field-help">Assessment temperature comes from the Assessment tab. Tref is supplied, taken from Part 9 Table 9.2 (the owner's basis since 0.99.73) or derived by Eq. 9F.29. Blank cap uses the conservative unknown-chemistry limit of 100 ksi√in (converted to the selected units), from supplied 2021 9F.4.2.1(e)(1). A higher override requires qualifying chemistry or test evidence in the source/basis fields. Material eligibility and publication status remain under review.</p>`:m.mode==='upper_shelf_charpy'?`<div class="field-grid property-fields">${propertySelectM('option','Upper-shelf option (9F.4.4.2)',m.option||'A',[['A','Option A · Wallin Charpy correlation'],['B','Option B · 9F.91/9F.92 values']])}${(m.option||'A')==='B'?propertySelectM('chemistry','Chemistry',m.chemistry||'unknown',[['unknown','Unknown chemistry · 110 MPa√m (100 ksi√in), 9F.91'],['qualified','Low-S carbon steel, 1.25Cr-0.5Mo X̄ ≤ 15 or 2.25Cr-1Mo J ≤ 150 · 220 MPa√m (200 ksi√in), 9F.92']]):`${propertyNumber('cv_upper_shelf','Upper-shelf Charpy energy, CV-US (full size)',m.cv_upper_shelf,u.stress==='MPa'?'J':'ft·lb','material')}${propertySelectM('correlation','Correlation',m.correlation||'lower_bound',[['lower_bound','5 % lower bound · Eqs. 9F.88/9F.89'],['median','Median · Eqs. 9F.86/9F.87']])}${propertyNumber('modulus','Elastic modulus, E at the assessment temperature',m.modulus,u.stress,'material')}${propertyNumber('poisson','Poisson ratio, ν',m.poisson??0.3,'','material')}`}${propertyText('reference_source','Charpy data source (full-size, upper shelf)',m.reference_source,'material')}${propertyText('applicability_note','Upper-shelf and material applicability evidence',m.applicability_note,'material')}</div><p class="field-help">J1mm = 0.74·CV^1.28 kJ/m² (median) or 0.53·CV^1.28 (5 % lower bound) with CV in J; 6.248 / 4.482·CV^1.28 in·lb/in² with CV in ft·lb. Jcrit = 0.7·J1mm (9F.90); Kmat-US = (Jcrit·E/(1 − ν²))^½ (9F.36). Carbon and low-alloy steels on the upper shelf; 17 % COV on J1mm; service degradation (9F.4.6/9F.4.7) is not applied.</p>`:m.mode==='asme_viii'?`<div class="field-grid property-fields">${propertySelectM('exemption_curve','ASME exemption curve',m.exemption_curve||'A',[['A','Curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']])}${propertyNumber('specified_yield','Specified minimum yield strength, σmsys',m.specified_yield,u.stress,'material')}${propertySelectM('rate','Toughness',m.rate||'static',[['static','KIC · static (9F.42/9F.43)'],['dynamic','KId · dynamic (9F.40/9F.41)']])}${propertyText('reference_source','Exemption-curve assignment and yield basis',m.reference_source,'material')}${propertyText('applicability_note','Material and temperature applicability',m.applicability_note,'material')}</div><p class="field-help">Toughness consistent with the ASME VIII Div 1/2 exemption curves at the assessment temperature: D and C from Eqs. 9F.27/9F.28. Not a measured toughness.</p>`:m.mode==='test_data'?`<div class="field-grid property-fields">${propertySelectM('test_input','Test result',m.test_input||'j',[['j','Critical J (9F.76)'],['ctod','CTOD (9F.77/9F.78)']])}${(m.test_input||'j')==='j'?propertyNumber('test_j','Critical J',m.test_j,u.stress==='MPa'?'kJ/m²':'in·lb/in²','material'):propertyNumber('test_ctod','Critical CTOD, δcrit',m.test_ctod,u.length,'material')+propertyNumber('test_m','Constraint factor m (1.4 unless better data)',m.test_m??1.4,'','material')+propertyNumber('test_yield','Yield strength at test temperature',m.test_yield,u.stress,'material')+propertyNumber('test_tensile','Tensile strength at test temperature',m.test_tensile,u.stress,'material')}${propertyNumber('modulus','Elastic modulus, E',m.modulus,u.stress,'material')}${propertyNumber('poisson','Poisson ratio, ν',m.poisson??0.3,'','material')}${propertyText('reference_source','Test report (specimen, temperature, validity)',m.reference_source,'material')}${propertyText('applicability_note','Why the test represents the component',m.applicability_note,'material')}</div><p class="field-help">The test result is converted to K and used directly, without a thickness adjustment; the Master Curve option D applies the size adjustment.</p>`:m.mode==='austenitic_table'?`<div class="field-grid property-fields">${propertySelectM('condition','Condition (Table 9F.2)',m.condition||'wrought',[['wrought','Wrought'],['gta_weld','GTA weld'],['sa_weld','SA weld (32–257 °F / 0–125 °C only)']])}${propertySelectM('bound','Value',m.bound||'lower_bound',[['lower_bound','Lower bound (90/95 % tolerance limit)'],['mean','Mean']])}${propertyNumber('modulus','Elastic modulus, E at the assessment temperature',m.modulus,u.stress,'material')}${propertyNumber('poisson','Poisson ratio, ν',m.poisson??0.3,'','material')}${propertyText('reference_source','Material and table source',m.reference_source,'material')}${propertyText('applicability_note','No thermal degradation / no transition region evidence',m.applicability_note,'material')}</div><p class="field-help">Jc from Table 9F.2 (9F.2M) for Types 304, 308, 309, 316, 321 and 347 at the Assessment temperature: 32–257 °F and 752–1022 °F bands (0–125 °C, 400–550 °C) with linear interpolation between them (note 3); KJc = (Jc·E/(1 − ν²))^½ (9F.36). Not for high-ferrite castings or embrittled material.</p>`:'<p class="field-help">Uses the supplied fracture toughness on the Assessment tab. Yield strength always remains a supplied property at assessment temperature.</p>'}${PROPERTY_PRESET_IDS.includes(state.example.id)?`<button id="example-properties" class="button">Load this example’s property methods</button><p class="field-help">Loads source Tref/curve and residual method for ${esc(state.example.name)}. Review the evidence for any changed component.</p>`:''}</form></div><details class="card method-notes" id="toughness-helper-details"><summary>Helpers: Charpy sub-size conversion and the design metal temperature</summary>${toughnessHelpers()}</details><div class="card"><div class="card-head"><h2>Stress distributions</h2><span class="chip">${outsideReproduction()?'UNIFORM / ZERO PROFILES ONLY':'CRACKED-SURFACE COORDINATE'}</span></div><form class="card-body basis-form assessment-fields" id="stress-form">${profileEditor('residual')}${profileEditor('secondary')}</form></div></div><div class="column-stack">${propertyResults()}<div class="card"><div class="card-head"><h2>Calculation dependencies</h2></div><div class="card-body plain-note"><p>Primary loading determines reference stress and Lr. The selected residual and secondary profiles determine KSR = K residual + K secondary.</p><p>KSR enters the effective-flaw and interaction calculations. A changed profile may require new Table 9.3 ξ values in Method & coefficients.</p><p>Resolved Kmat determines Kr. Every saved run records the active providers, effective values, source notes and engine version.</p></div></div></div></div>`;
}
function profileChart(profiles,label) {                                                           // 0.99.77: label names the preview chart apart from the resolved one
  // A crack-face fit (9D.12 repair) is valid only to x = a; plot it over that range only.
  const series=['residual','secondary'].filter(kind=>profiles[kind]).map(kind=>{const end=profiles[kind].annex_9d?.fit_range_x_over_t??1,n=Math.max(1,Math.round(50*end));return {kind,values:Array.from({length:n+1},(_,i)=>profiles[kind].coefficients.reduce((sum,v,j)=>sum+v*(i/50*Math.min(1,end*50/n))**j,0))};});
  const all=series.flatMap(s=>s.values);if(!all.every(Number.isFinite))return '<p class="field-help">Profile range cannot be plotted at this scale.</p>';
  const low=Math.min(0,...all),high=Math.max(0,...all),scale=Math.max(Math.abs(low),Math.abs(high),1);
  const y=v=>190-(v/scale-low/scale)/(high/scale-low/scale||1)*145,x=i=>55+i*6.4;
  return `<svg viewBox="0 0 430 245" role="img" aria-label="${esc(label||'Resolved residual and secondary through-wall stresses, coordinate x/t from zero to one')}"><path d="M55 35V190H375" stroke="#aeaeb2" fill="none"/><g font-size="10" fill="#6e6e73"><text x="48" y="42" text-anchor="end">${esc(Number(high.toPrecision(4)))}</text><text x="48" y="190" text-anchor="end">${esc(Number(low.toPrecision(4)))}</text><text x="55" y="210" text-anchor="middle">0</text><text x="375" y="210" text-anchor="middle">1</text><text x="215" y="20" text-anchor="middle">Stress (${esc(profiles.residual.unit)})</text><text x="215" y="232" text-anchor="middle">${state.result?.primary_loading?.surface==='outside'?'Through-wall fraction · uniform / zero only':'x/t · inside surface 0 → outside surface 1'}</text></g>${series.map((s,i)=>`<path d="${s.values.map((v,j)=>`${j?'L':'M'}${x(j)},${y(v)}`).join(' ')}" fill="none" stroke="${i?'#c2410c':'#0a66ff'}" stroke-width="2" ${i?'stroke-dasharray="6 3"':''}/>`).join('')}</svg><div class="chart-legend"><span><i class="legend-dot"></i>Residual</span>${profiles.secondary?'<span><i class="legend-dot edge"></i>Secondary</span>':''}</div>`;
}
function propertyResults() {
  const r=state.result,m=r?.material,p=r?.stress_profiles;
  if(!r)return '<div id="property-results" class="card empty-result">Run current inputs to view resolved toughness and stress profiles.</div>';
  if(!m||!p)return '<div id="property-results" class="card empty-result">Archived run uses supplied toughness and uniform residual stress. Derived-property traces were not recorded by its engine.</div>';
  return `<div id="property-results" class="card"><div class="card-head"><h2>Resolved material & stress</h2><span class="chip">${esc(m.mode==='master_curve'?'MASTER CURVE':m.curve||'SUPPLIED')}</span></div><div class="card-body"><div class="metric"><small>Fracture toughness used, Kmat</small><strong>${kShow(m.toughness,m.unit)}</strong><span class="unit">${esc(kLabel(m.unit))}</span></div>${m.mode==='indexed_curve'?`<p class="plain-note">T = ${fmt(m.assessment_temperature,2)} ${esc(m.temperature_unit)} · Tref = ${fmt(m.reference_temperature,2)} ${esc(m.temperature_unit)}<br>Uncapped curve: ${kShow(m.uncapped_toughness,m.unit)} ${esc(kLabel(m.unit))}<br>${m.upper_shelf_toughness===null?'Upper-shelf cap not supplied':`Recorded cap ${kShow(m.upper_shelf_toughness,m.unit)} ${esc(kLabel(m.unit))} · ${m.cap_applied?'applied':'not active'}`}</p>`:m.mode==='master_curve'?`<p class="plain-note" id="master-curve-result">T = ${fmt(m.assessment_temperature,2)} ${esc(m.temperature_unit)} · T0 = ${fmt(m.reference_temperature,3)} ${esc(m.temperature_unit)}${m.t0_equations.length?` (Eqs. ${esc(m.t0_equations.join(', '))})`:''}${(m.t0_notes||[]).length?`<br>${m.t0_notes.map(esc).join('<br>')}`:''} · Pf = ${fmt(m.probability,3)} · L = ${fmt(m.crack_front_length,4)} ${esc(m.length_unit)}<br>Master Curve KJc: ${kShow(m.uncapped_toughness,m.unit)} ${esc(kLabel(m.unit))} (${esc(m.equation)})<br>Upper-shelf cap ${kShow(m.upper_shelf_toughness,m.unit)} ${esc(kLabel(m.unit))} · ${m.cap_applied?'applied':'not active'}</p>`:''}<p class="field-help">${esc(m.source)}${m.cap_basis?`<br>${esc(m.cap_basis)}`:''}</p>${p.residual.mode==='weld_9_5'?`<p class="plain-note">Residual yield basis: ${fmt(p.residual.residual_yield_strength,3)} ${esc(p.residual.unit)}<br>Maximum: ${fmt(p.residual.maximum_stress,3)} ${esc(p.residual.unit)}<br>Distance/w: ${fmt(p.residual.distance_over_width)} · attenuation: ${fmt(p.residual.attenuation)}</p>`:''}${profileChart(p)}${['residual','secondary'].map(kind=>`<p class="field-help"><b>${kind==='residual'?'Residual':'Secondary'} · ${esc(p[kind].mode)}</b><br>σ0…σ4: ${p[kind].coefficients.map(v=>fmt(v,3)).join(', ')} ${esc(p[kind].unit)}<br>${esc(p[kind].source)}</p>`).join('')}<div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>K residual</th><th>K secondary</th><th>KSR</th></tr></thead><tbody>${r.points.map(pt=>`<tr><td>${esc(pt.position)}</td><td>${fmt(pt.k_residual,4)}</td><td>${fmt(pt.k_secondary,4)}</td><td>${fmt(pt.k_sr,4)}</td></tr>`).join('')}</tbody></table></div><p class="field-help">Stress intensity in ${esc(r.sif_unit)}. General material and weld applicability remains unevaluated.</p></div></div>`;
}
function masterCurveSelect(key,label,value,options) {
  return `<div><label for="material-${key}">${esc(label)}</label><select id="material-${key}" data-material-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${value===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
}
function masterCurveEditor(m,u) {
  const method=m.t0_method,energy=state.inputs.unit_system==='SI'?'J':'ft-lb',ref=state.inputs.unit_system==='SI'?'T28J':'T20ft-lb';
  const sulfur=masterCurveSelect('sulfur','Sulfur content',m.sulfur,[['low','Low sulfur (≤ 0.01 %)'],['high','High sulfur (> 0.01 %)']]);
  const yieldField=propertyNumber('specified_yield','Specified minimum yield strength',m.specified_yield,u.stress,'material');
  const fields={
    supplied:propertyNumber('reference_temperature','Reference transition temperature, T0',m.reference_temperature,u.temperature,'material'),
    exemption_curve:`${masterCurveSelect('exemption_curve','ASME exemption curve',m.exemption_curve,[['A','Curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']])}${sulfur}${yieldField}`,
    cvn_single:`${propertyNumber('cv','Average full-size CVN energy, CV',m.cv,energy,'material')}${propertyNumber('cv_temperature','CVN test temperature, TCV',m.cv_temperature,u.temperature,'material')}${yieldField}${propertyNumber('cv_lower_shelf','Lower-shelf CVN (optional; else Eq. 9F.60/61)',m.cv_lower_shelf,energy,'material')}${propertyNumber('cv_upper_shelf','Upper-shelf CVN (optional)',m.cv_upper_shelf,energy,'material')}${propertyNumber('shear_area','Percent shear area SA (optional)',m.shear_area,'%','material')}${masterCurveSelect('microstructure','Microstructure for SA',m.microstructure,[['ferritic','Ferritic (Eq. 9F.62)'],['duplex','Austenite-ferrite duplex (Eq. 9F.63)']])}${sulfur}${propertyNumber('tanh_c','Fitted tanh C (optional; else Eq. 9F.68/69)',m.tanh_c,u.temperature,'material')}`,
    cvn_t28:`${propertyNumber('t_reference',`${ref} from a fitted or interpolated transition curve`,m.t_reference,u.temperature,'material')}${propertyNumber('cv_upper_shelf','Upper-shelf CVN energy',m.cv_upper_shelf,energy,'material')}${yieldField}`,
    toughness_tests:`${masterCurveSelect('test_input','Lowest of three test results as',m.test_input,[['k','K (Kmat)'],['j','J critical (Eq. 9F.76)'],['ctod','CTOD (Eqs. 9F.77/9F.78)']])}${propertyNumber('test_temperature','Test temperature, T',m.test_temperature,u.temperature,'material')}${propertyNumber('test_thickness','Specimen thickness, B',m.test_thickness,u.length,'material')}${m.test_input==='k'?propertyNumber('test_toughness','Lowest measured K',m.test_toughness,u.toughness==='psi√in'?'ksi√in':u.toughness,'material'):m.test_input==='j'?`${propertyNumber('test_j','Lowest Jcrit',m.test_j,state.inputs.unit_system==='SI'?'kJ/m²':'in·lb/in²','material')}${propertyNumber('test_modulus','Modulus at test temperature',m.test_modulus,u.stress,'material')}${propertyNumber('test_poisson','Poisson ratio',m.test_poisson,'ratio','material')}`:`${propertyNumber('test_ctod','Lowest δcrit',m.test_ctod,u.length,'material')}${propertyNumber('test_m','Constraint factor m',m.test_m,'ratio','material')}${propertyNumber('test_yield','Yield at test temperature',m.test_yield,u.stress,'material')}${propertyNumber('test_tensile','Tensile strength at test temperature',m.test_tensile,u.stress,'material')}${propertyNumber('test_modulus','Modulus at test temperature',m.test_modulus,u.stress,'material')}${propertyNumber('test_poisson','Poisson ratio',m.test_poisson,'ratio','material')}`}`};
  return `<div class="field-grid property-fields">${masterCurveSelect('t0_method','T0 basis',m.t0_method,[['supplied','Supplied T0 (for example a valid ASTM E1921 result)'],['exemption_curve','Option A · ASME exemption curve (9F.54–9F.59)'],['cvn_single','Option B · one average CVN result (9F.60–9F.75)'],['cvn_t28','Option C · known 28 J / 20 ft-lb temperature (9F.74/9F.75)'],['toughness_tests','Option D · lowest of three toughness tests (9F.76–9F.82)']])}
    ${fields[method]}
    ${propertyNumber('probability','Cumulative probability, Pf (0.05 = 5 % lower bound)',m.probability,'ratio','material')}${propertyNumber('upper_shelf_toughness','Upper-shelf toughness cap override',m.upper_shelf_toughness,u.toughness,'material')}
    ${propertyText('reference_source','T0 source (test report or exemption-curve basis)',m.reference_source,'material')}${propertyText('applicability_note','Ferritic material, service-degradation shift and upper-shelf evidence',m.applicability_note,'material')}</div>${t0AdjustmentsEditor(m,u)}${constraint9hEditor(m,u)}
    <p class="field-help">KJc at the assessment temperature from Eq. 9F.84 (SI) or 9F.85 (US) with L = min[2c, 100 mm (4 in)] from the Assessment crack length (9F.83). Option A T0 includes the source's 27 °C (48.6 °F) shift. The result is capped at the upper shelf: blank uses 9F.4.4.2 Option B (100 ksi√in unknown-chemistry limit). Service degradation (for example temper or hydrogen embrittlement) must be represented by a higher T0.</p>`;
}
function bindProperties() {
  $('#material-mode').onchange=e=>{
    const mode=e.target.value;
    state.material=mode==='supplied'?{mode:'supplied'}:mode==='upper_shelf_charpy'?{mode,cv_upper_shelf:null,correlation:'lower_bound',modulus:typicalModulus(state.inputs.unit_system),poisson:0.3,reference_source:'',applicability_note:''}:mode==='austenitic_table'?{mode,condition:'wrought',bound:'lower_bound',modulus:state.inputs.unit_system==='SI'?193000:28000000,poisson:0.3,reference_source:'',applicability_note:''}:mode==='asme_viii'?(state.yieldLinked=true,{mode,exemption_curve:'A',specified_yield:state.inputs.yield_strength??null,rate:'static',reference_source:'',applicability_note:''}):mode==='test_data'?{mode,test_input:'j',test_j:null,test_ctod:null,test_m:1.4,modulus:typicalModulus(state.inputs.unit_system),poisson:0.3,test_yield:null,test_tensile:null,reference_source:'',applicability_note:''}:mode==='master_curve'?(state.yieldLinked=true,{mode,t0_method:'supplied',reference_temperature:null,exemption_curve:'A',sulfur:'low',specified_yield:state.inputs.yield_strength??null,microstructure:'ferritic',test_input:'k',test_poisson:0.3,probability:0.05,upper_shelf_toughness:null,reference_source:'',applicability_note:''}):{mode:'indexed_curve',curve:'KIC',reference_temperature:null,upper_shelf_toughness:null,reference_source:'',applicability_note:''};invalidate();render();
  };
  document.querySelectorAll('[data-material-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.materialSelect,m=state.material;m[k]=el.value===''?null:el.value;
    if(k==='hydrogen'&&(el.value==='yes'||el.value==='unknown'))m.curve='KIR';if(k==='hydrogen'&&el.value==='no')m.curve='KIC';
    if(k==='tref_method'&&(el.value==='charpy_exemption'||el.value==='table_9_2')){m.exemption_curve=m.exemption_curve||'A';m.steel_type=m.steel_type||'carbon';if(m.specified_yield==null){m.specified_yield=state.inputs.yield_strength??null;state.yieldLinked=true;}}
    if(k==='t0_method'&&['exemption_curve','cvn_single','cvn_t28'].includes(el.value)&&m.specified_yield==null){m.specified_yield=state.inputs.yield_strength??null;state.yieldLinked=true;}
    if(k==='option'&&el.value==='B'){m.chemistry=m.chemistry||'unknown';}invalidate();render();});
  if($('#material-curve'))$('#material-curve').onchange=e=>{state.material.curve=e.target.value;invalidate();};
  if($('#example-properties'))$('#example-properties').onclick=()=>{
    const options=examplePropertyOptions(state.example.id,state.inputs.unit_system);
    state.material=options.material;state.profiles=options.profiles;state.yieldLinked=false;state.residualYieldLinked=false;state.fieldOverride={};invalidate();render();   // 0.99.70: the example's own values
    status('Source-example property methods loaded · review inputs and run');
  };
  document.querySelectorAll('[data-profile-mode]').forEach(el=>el.onchange=()=>{
    const kind=el.dataset.profileMode,mode=el.value;
    state.profiles[kind]=mode==='polynomial'?{mode,coefficients:[kind==='residual'?state.inputs.residual_stress:0,0,0,0,0],source:'',...(kind==='residual'?{basis:null}:{})}:mode==='weld_9_5'?{mode,weld_yield_strength:null,weld_width:null,distance:null,source:'',applicability_note:''}:mode==='annex_9d'?defaultAnnex9d():{mode};
    if(profileNeedsFullPressure()&&state.pressureSif!=='equation_9b_187'&&fullPressureAvailable()){adoptFullPressure();status('Pressure stress-intensity method set to full Eq. 9B.187: a through-wall profile needs G0–G4 (Method & coefficients).');}
    invalidate();render();
  });
  bindDerivedFields();                                                                              // 0.99.69
  document.querySelectorAll('form.assessment-fields').forEach(f=>{f.onsubmit=e=>{e.preventDefault();run();};f.oninput=onAssessmentInput;});   // 0.99.72: the moved assessment inputs
  bindDesignation();bindEditMaterial();
  if($('#change-temperature'))$('#change-temperature').onclick=()=>{state.tab='assessment';render();queueMicrotask(()=>{const el=$('#temperature');if(el)el.focus();});};
  document.querySelectorAll('[data-property]').forEach(el=>el.oninput=()=>{
    const target=el.dataset.property==='material'?state.material:state.profiles[el.dataset.property];
    let value=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;
    if(el.dataset.kfield!=null&&value!=null)value=Number(shiftDecimal(value,3));
    if(el.dataset.property==='material'&&el.dataset.key==='specified_yield'){state.yieldLinked=false;const n=$('#property-specified_yield-note');if(n)n.textContent=specifiedYieldNote(value);}
    if(el.dataset.property==='residual'&&el.dataset.key==='yield_strength')state.residualYieldLinked=false;           // 0.99.69: an entry, even of the same number, is independent   // 0.99.50 (R-73): an explicit entry
    target[el.dataset.key]=value;invalidate();
  });
  document.querySelectorAll('[data-property-select]').forEach(el=>el.onchange=()=>{
    const target=state.profiles[el.dataset.propertySelect],key=el.dataset.key;
    target[key]=(key==='original_weld'||key==='welding_process'||key==='basis')&&el.value===''?null:el.value;
    if(key==='welding_process'){if(el.value===''){delete target.welding_process;delete target.heat_input_bound;}else{target.heat_input_bound=target.heat_input_bound||'average';delete target.heat_input_rate;}render();}
    if(target.mode==='annex_9d'&&['direction','shell','tee_member'].includes(key)){
      const d=target.direction||(target.weld==='longitudinal_seam'||target.weld==='tee_joint'?'perpendicular':'parallel');
      if(target.weld==='circumferential_girth'&&d==='perpendicular'&&(target.shell||'cylinder')!=='storage_tank')target.heat_input=target.heat_input||'low';
      else{for(const k of ['heat_input','mean_radius','weld_material','heat_input_rate','arc_current','arc_voltage','travel_speed','welding_process','heat_input_bound'])delete target[k];}
      if(key==='tee_member'&&el.value!=='main_plate')delete target.profile_fit;
    }
    if(key==='weld'&&target.mode==='annex_9d'){
      // Repair-only fields must not be submitted for seam/girth profiles, and repairs are as-welded (9D.12).
      if(el.value==='repair')Object.assign(target,{condition:'as_welded',repair_depth:target.repair_depth??null,repair_fit:target.repair_fit||'crack_depth_fit',original_weld:target.original_weld??null,repair_basis:target.repair_basis||'repair_dominant'});
      else{for(const k of ['repair_depth','repair_fit','original_weld','repair_basis','original_reference_surface'])delete target[k];}
      if(['corner_joint','branch_connection'].includes(el.value))Object.assign(target,{corner_direction:target.corner_direction||'perpendicular',corner_member:target.corner_member||'shell',...(el.value==='corner_joint'?{corner_joint:target.corner_joint||'set_in'}:{branch_material:target.branch_material||'ferritic'})});
      else{for(const k of ['corner_direction','corner_joint','corner_member','corner_shell_thickness','corner_shell_radius','branch_material'])delete target[k];}
      if(el.value==='tee_joint'){Object.assign(target,{tee_member:target.tee_member||'main_plate',direction:'perpendicular'});delete target.weld_width;for(const k of ['shell','heat_input','mean_radius'])delete target[k];}
      else{for(const k of ['tee_member','profile_fit'])delete target[k];}
      if(!['longitudinal_seam','circumferential_girth'].includes(el.value)){for(const k of ['shell','heat_input','mean_radius','weld_material','heat_input_rate','arc_current','arc_voltage','travel_speed','welding_process','heat_input_bound'])delete target[k];if(el.value!=='tee_joint')delete target.direction;}
      else{target.direction=el.value==='longitudinal_seam'?'perpendicular':'parallel';for(const k of ['heat_input','mean_radius','weld_material','heat_input_rate','arc_current','arc_voltage','travel_speed','welding_process','heat_input_bound'])delete target[k];}
      if(el.value==='branch_connection')delete target.corner_joint;
      if(el.value==='corner_joint')delete target.branch_material;
    }
    if(key==='repair_basis'){
      if(el.value==='original_modified'){target.original_reference_surface=target.original_reference_surface||'inside';target.original_weld=target.original_weld||'longitudinal_seam';}
      else delete target.original_reference_surface;
    }
    invalidate();render();
  });
  document.querySelectorAll('[data-profile]').forEach(el=>el.oninput=()=>{
    state.profiles[el.dataset.profile].coefficients[Number(el.dataset.index)]=el.value===''?null:Number(el.value);invalidate();
  });
}

function tourDismissed(){try{return typeof localStorage!=='undefined'&&localStorage.getItem('ffs-tour-dismissed')==='1';}catch(e){return true;}}
function typicalModulus(unitSystem) { return unitSystem==='SI'?200000:29000000; }   // carbon steel, typical; edit for the material
// 0.99.39 (UI-018, EDR-H80): Eq. 9.23 needs Lr,max = 1.0 and no Method B curve (Figure 9.19 note 4); why it is unavailable, or ''.
// 0.99.42 (R-65, EDR-H83): Eq. 9.23's availability and conflict follow a typed cut-off at once, without a render (the field keeps its focus).
function syncEq923(){
  const sel=$('#fad-curve-choice');if(!sel)return;
  const f=state.fad,why=eq923Block(f),opt=sel.querySelector('option[value="eq_9_23"]');
  if(opt){opt.disabled=!!why;if(why)opt.title=why;else opt.removeAttribute('title');}
  let box=$('#eq923-conflict');
  if(f?.curve==='eq_9_23'&&why){
    if(!box){box=document.createElement('p');box.className='field-help warn';box.id='eq923-conflict';sel.after(box);}
    box.innerHTML=`${esc(why)} <button type="button" class="link-button" id="eq923-to-922">Use Eq. 9.22</button>`;
    $('#eq923-to-922').onclick=()=>{delete state.fad.curve;invalidate();render();status('FAD curve set to Eq. 9.22');};
  }else if(box)box.remove();
}
function eq923Block(f){
  if(!f)return '';
  if(state.fadCurve)return 'Eq. 9.23 is not combined with the Level 3 Method B material curve.';
  if(f.redundancy_cutoff)return 'Eq. 9.23 applies with Lr,max = 1.0; the redundancy extension raises the cut-off.';
  const basis=f.lr_max_basis||'entered',cap=basis==='entered'?f.lr_max:{yield_plateau:1,unknown:1}[basis];
  return cap===1?'':'Eq. 9.23 applies only with Lr,max = 1.0 (Figure 9.19 note 4); the selected cut-off basis gives another value.';
}
// 0.99.39 (UI-015, EDR-H80): published-example ξ exists only for an unchanged published example on its own route; every other route
// defaults to Table 9.3, so the displayed selection and the stored value are the same after disabling and re-enabling the FAD.
function publishedXiAvailable(){return !!state.example&&!state.example.generic&&!altCrack()&&!state.hole&&!state.arbitrary;}
function defaultFad() {
  return {base_constraint:state.example.id==='sample-9-5'||state.example.generic?'plane_strain':'plane_stress',edge_constraint:'plane_stress',lr_max:1,
    interaction_mode:publishedXiAvailable()?'published_example':'table_9_3',base:null,edge:null};
}
function loadOptions(calculation) {
  state.coefficients=clone(calculation.coefficients||{mode:'example'});
  state.fad=clone(calculation.fad||null);state.lookup=null;state.pressureReference=calculation.pressure_reference||'automatic';state.pressureSif=calculation.pressure_sif||'example_g0';state.crackLength=calculation.crack_length||'finite';state.crackType=calculation.crack_type||'surface';state.circumferential=calculation.circumferential?{axial_force:0,moment:0,moment_x:0,moment_y:0,axial_stress:[0,0,0,0,0],polynomial_includes_axial:true,stress_source:'',...clone(calculation.circumferential)}:null;state.remainingLife=calculation.remaining_life?rlFromPayload(calculation.remaining_life):null;state.plate=calculation.plate?{stress:[0,0,0,0,0],membrane_stress:0,bending_stress:0,crack_face_pressure:0,half_width:null,restraint:'pin_jointed',loading:'membrane_bending',...clone(calculation.plate)}:null;state.arbitrary=calculation.arbitrary?{surface:'inside',plate_coefficients:'table_9b_12',half_width:null,restraint:'pin_jointed',stress_source:'',...clone(calculation.arbitrary)}:null;state.hole=calculation.hole?{cracks:'two',half_width:null,biaxiality:0,membrane_stress:0,bending_stress:0,crack_face_pressure:0,stress_source:'',...clone(calculation.hole)}:null;state.fillet=calculation.fillet?{half_width:null,membrane_stress:0,bending_stress:0,crack_face_pressure:0,restraint:'pin_jointed',weld_angle_degrees:45,stress_source:'',...clone(calculation.fillet)}:null;state.ring=calculation.ring?{cracks:'one',stress_id:0,stress_od:0,stress_source:'',...clone(calculation.ring)}:null;state.bar=calculation.bar?{shape:'straight',loading:'stress',membrane_stress:0,bending_stress:0,axial_force:0,bending_moment:0,stress_source:'',...clone(calculation.bar)}:null;state.nozzle=calculation.nozzle?{shell:'cylinder',loading:'membrane',stress:[0,0,0,0],nominal_stress:0,scf:1,crack_face_pressure:0,reference_membrane_stress:null,stress_source:'',...clone(calculation.nozzle)}:null;state.embedded=calculation.embedded?{orientation:'longitudinal',loading:'membrane_bending',stress:[0,0,0,0,0],membrane_stress:0,bending_stress:0,crack_face_pressure:0,half_width:null,stress_source:'',...clone(calculation.embedded)}:null;state.sphere=calculation.sphere?{stress:[0,0,0,0,0],membrane_stress:0,bending_stress:0,stress_source:'',surface:'inside',...clone(calculation.sphere)}:null;state.lbbOptions=clone(calculation.lbb||null);state.component=clone(calculation.component||null);state.primaryProfile=clone(calculation.primary_profile||null);state.profileBuilder=null;state.characterization=clone(calculation.characterization||null);state.characterizationDraft=null;state.characterizationPreview=null;state.multipleFlaws=null;state.multipleFlawResult=null;
  state.fadCurve=calculation.fad_curve?fromFadCurvePayload(calculation.fad_curve):null;
  state.applicability=clone(calculation.applicability||{declarations:{},reviews:{}});state.screening=null;
  state.material=clone(calculation.material||{mode:'supplied'});state.yieldLinked=false;state.residualYieldLinked=false;state.fieldOverride={};state.teeJunction=clone(calculation.tee_junction||null);state.materialReference=clone(calculation.material_reference||null);state.solutionSelection=clone(calculation.solution_selection||null);state.level3=clone(calculation.level3||null);state.tearing=clone(calculation.ductile_tearing||null);state.limitingFlaw=clone(calculation.limiting_flaw||null);state.annex9i=clone(calculation.annex_9i||null);state.methodC=calculation.method_c?{...clone(calculation.method_c),steps_text:(calculation.method_c.steps||[]).map(p=>p.join('  ')).join('\n')}:null;state.solutionGuide=null;state.solutionGuideDecl=null;state.loadCases=calculation.load_cases?{basis:calculation.load_cases.basis,cases:calculation.load_cases.cases.map(c=>({label:c.label,pressure:c.pressure??'',temperature:c.temperature??'',residual_stress:c.residual_stress??'',primary_stress:c.primary_stress?c.primary_stress.join(', '):'',secondary_coefficients:c.secondary_coefficients?c.secondary_coefficients.join(', '):'',note:c.note||''}))}:null;state.profiles=clone(calculation.stress_profiles||{residual:{mode:'uniform'},secondary:{mode:'none'}});
}
function ratios() {
  return {t_over_ri:state.inputs.thickness/state.inputs.inside_radius,a_over_c:state.inputs.depth/state.inputs.half_length,a_over_t:state.inputs.depth/state.inputs.thickness};
}
function lookupKey() {
  return JSON.stringify([state.teeJunction,state.example.id,state.inputs,state.coefficients,state.fad?.base_constraint,state.fad?.edge_constraint,state.pressureReference,state.pressureSif,state.crackLength,state.crackType,state.circumferential,state.sphere,state.plate,state.hole,state.arbitrary,state.embedded,state.nozzle,state.bar,state.ring,state.fillet,state.remainingLife,state.material,state.profiles]);
}
function captureLookup() {
  if(!state.result?.fad){state.lookup=null;return;}
  state.lookup={key:lookupKey(),lr:state.result.lr,points:clone(state.result.fad.points)};
}
function currentLookup() {return state.lookup?.key===lookupKey()?state.lookup:null;}
function ratioText(g) {return `t/Ri = ${fmt(g.t_over_ri,8)} · a/c = ${fmt(g.a_over_c,8)} · a/t = ${fmt(g.a_over_t,8)}`;}
function sphereDeclarations() {const c=state.sphere,tw=c.shape==='through_wall';return {crack_surface:tw?'through_wall':c.surface,crack_shape:tw?'through_wall':c.shape==='360'?'full_circumference':'semi_elliptical',orientation:'circumferential'};}
function geometryComponentView() {
  if(state.crackType==='through_wall'||state.crackLength==='infinite')return '';
  const v=isFwj()?'fillet':isRng()?'ring':isBar()?'bar':isNoz()?'nozzle':isEmb()?'embedded':isArb()?'arbitrary':isHole()?'hole':isPlt()?'plate':isSph()?'sphere':'cylinder';
  const tee=state.teeJunction&&!isFwj()?`<div class="field-grid" id="tee-junction" style="margin-top:12px"><div class="wide"><label for="tee-junction-junction">Tee-junction fillet weld · 9B.12.2 general solution</label><select id="tee-junction-junction">${[['flat_plate','Flat plate tee junction (9B.12.2(a))'],['longitudinal_cylinder','Longitudinal tee junction in a cylinder (9B.12.2(b))'],['circumferential_cylinder','Circumferential tee junction in a cylinder (9B.12.2(c))'],['sphere','Circumferential tee junction in a sphere (9B.12.2(d))']].map(([v_,l])=>`<option value="${v_}" ${state.teeJunction.junction===v_?'selected':''}>${esc(l)}</option>`).join('')}</select></div><div class="wide"><label for="tee-junction-weld">Fillet weld and attachment</label><input id="tee-junction-weld" maxlength="2000" value="${esc(state.teeJunction.weld_description||'')}"></div><div class="wide"><label for="tee-junction-stress">σ(x) basis: uncracked-junction analysis including the weld geometry</label><input id="tee-junction-stress" maxlength="2000" value="${esc(state.teeJunction.stress_basis||'')}"></div><div class="wide"><label for="tee-junction-stiffness">Junction stiffness statement (optional)</label><input id="tee-junction-stiffness" maxlength="2000" value="${esc(state.teeJunction.stiffness_note||'')}"></div><div><button type="button" class="button" id="tee-junction-remove">Remove the tee-junction declaration</button></div><p class="field-help wide">The selected component solution is applied with the entered σ(x); the record carries the 9B.12.2 clause, the listed solutions and these statements (requires review).</p></div>`:'';
  return `<label for="component-geometry" style="margin-top:18px">Component</label><select id="component-geometry"><option value="cylinder" ${v==='cylinder'?'selected':''}>Cylinder · ${state.example?.generic?'Table 9B solutions':'Annex 9B solutions'}</option><option value="sphere" ${v==='sphere'?'selected':''}>Sphere · Tables 9B.16–9B.20</option><option value="plate" ${v==='plate'?'selected':''}>Flat plate · 9B.3</option><option value="hole" ${v==='hole'?'selected':''}>Plate with a hole · 9B.4</option><option value="arbitrary" ${v==='arbitrary'?'selected':''}>Arbitrary stress σ(x) · 9B.14 weight function</option><option value="embedded" ${v==='embedded'?'selected':''}>Embedded crack · plate, cylinder or sphere</option><option value="nozzle" ${v==='nozzle'?'selected':''}>Nozzle corner crack · 9B.8</option><option value="bar" ${v==='bar'?'selected':''}>Round bar or bolt · 9B.11</option><option value="ring" ${v==='ring'?'selected':''}>Ring-stiffened cylinder · 9B.9</option><option value="fillet" ${v==='fillet'?'selected':''}>Fillet-weld tee joint · 9B.12</option></select>${tee}`;
}
function holeDeclarations() {const c=state.hole,tc=(c.shape||'sc2').startsWith('tc');return {crack_shape:tc?'through_wall':'semi_elliptical',crack_surface:tc?'through_wall':'outside'};}
function plateDeclarations() {const c=state.plate;return {crack_shape:c.shape==='through_wall'?'through_wall':c.shape==='infinite'?'infinite_length':'semi_elliptical',...(c.shape==='through_wall'?{crack_surface:'through_wall'}:{})};}
function fwjDeclarations() {return {component:'fillet_tee',crack_shape:'semi_elliptical'};}
function fwjOptionsView() {
  const c=state.fillet,u=units();
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="fwj-opt-${k}">${esc(label)}</label><select id="fwj-opt-${k}" data-fwj-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="fwj-opt-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="fwj-opt-${k}" data-fwj="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="fillet-options" style="margin-top:12px">${num('weld_toe_radius','Weld-toe radius, rw',u.length)}${num('weld_angle_degrees','Weld angle, α (30–60)','°')}
    ${num('attachment_length','Attachment footprint length, L',u.length)}${num('half_width','Plate half-width, W (blank = wide plate)',u.length)}
    ${num('membrane_stress','Membrane stress, σm',u.stress)}${num('bending_stress','Bending stress, σb (tension at the toe)',u.stress)}
    ${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}${sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Negligible, pin-jointed · Eq. 9C.31 (conservative)'],['bending_restraint','Bending restraint · Eq. 9C.30 with g'],['normal_restraint','Normal bending restraint · g = 1']])}
    <div class="wide"><label for="fwj-opt-stress_source">Tee-joint stress source</label><input id="fwj-opt-stress_source" data-fwj-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <div class="field-grid" id="fwj-general" style="margin-top:12px"><div><label for="fwj-general-junction">Alternative: 9B.12.2 general solution for the tee junction</label><select id="fwj-general-junction"><option value="flat_plate">Flat plate tee junction · KPTC, KPSCE3, KPECL, KPECE2 (9B.12.2(a))</option><option value="longitudinal_cylinder">Longitudinal tee junction in a cylinder · KCTCL, KCSCLL3/LE3, KCECLL/LE (9B.12.2(b))</option><option value="circumferential_cylinder">Circumferential tee junction in a cylinder · KCTCC1/2, KCSCCL3/CE3, KCECCL/CE (9B.12.2(c))</option><option value="sphere">Circumferential tee junction in a sphere · KSTC, KSSCCL3, KSECCL/CE (9B.12.2(d))</option></select></div><div><label>&nbsp;</label><button type="button" class="button" id="fwj-use-general">Use the general solution instead of KFWSCE1</button></div><p class="field-help wide">9B.12.2: with σ(x) normal to the crack plane computed for the uncracked junction (structural configuration and fillet-weld geometry, Figure 9B.33(b)), the listed component solution applies; conservative while the crack does not significantly reduce the junction stiffness. Choosing it switches the component to the junction geometry and records the tee-junction declaration.</p></div>
  <p id="fwj-note" class="field-help">Semi-elliptical surface crack at the weld toe of a fillet-welded tee joint (Figure 9B.33): K = (M<sub>km</sub>M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>kb</sub>M<sub>b</sub>σ<sub>b</sub>)(πa/Q)<sup>1/2</sup> with the Table 9B.22 weld-toe factors (floored at 1) on the 9B.3.4.1 plate factors. Limits: a/t ≤ 0.8, a/c ≤ 1, 0.01 ≤ r<sub>w</sub>/t ≤ 0.07, 30° ≤ α ≤ 60°, 0.16 ≤ L/t ≤ 4 (EDR-C69). Reference stress 9C.3.4.1 with σ<sub>m</sub>/σ<sub>b</sub> (EDR-C68). Residual and secondary stresses must be uniform and act through M<sub>km</sub>M<sub>m</sub> (EDR-C67). The assessment's inside radius and pressure are not used. No published worked example exists.</p>`;
}
function ringDeclarations() {return {component:'ring_stiffened',crack_surface:'inside',orientation:'circumferential',crack_shape:'full_circumference'};}
function ringOptionsView() {
  const c=state.ring,u=units(),both=c.cracks==='both';
  const sel=(k,label,opts)=>`<div><label for="rng-opt-${k}">${esc(label)}</label><select id="rng-opt-${k}" data-rng-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="rng-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="rng-opt-${k}" data-rng="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="ring-options" style="margin-top:12px">${sel('cracks','Cracks',[['one','At one fillet-weld toe · KRCSCCL1'],['both','At both fillet-weld toes · KRCSCCL2']])}
    ${num('ring_area','Ring cross-sectional area, Ar',u.length+'²')}
    ${num('stress_id','Axial stress at the ring, inside surface σs,ID',u.stress)}${num('stress_od','Axial stress at the ring, outside surface σs,OD',u.stress)}
    <div class="wide"><label for="rng-opt-stress_source">Ring stress source (stress analysis of the uncracked cylinder)</label><input id="rng-opt-stress_source" data-rng-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="rng-note" class="field-help">360° circumferential surface crack at the toe of ${both?'both fillet welds':'one fillet weld'} of an internal ring under the assessment's internal pressure (Figure 9B.28(a)): K = pM<sub>p</sub>(πa)<sup>1/2</sup> with M<sub>p</sub> from Table 9B.21 (0.2 ≤ a/t ≤ 0.8, 1 ≤ A<sub>r</sub>/t² ≤ 32, R<sub>i</sub>/t clamped to 10–300; EDR-C63). The fillet-weld effect is included. Reference stress: RCSCCL2 with P<sub>m</sub>/P<sub>b</sub> from σ<sub>s,ID</sub> and σ<sub>s,OD</sub> (Eqs. 9C.114/9C.115). Residual and secondary stresses must be uniform and use the 360° crack G<sub>0</sub> (EDR-C64). The half-length c is not used. No published worked example exists.</p>`;
}
function barDeclarations() {const c=state.bar;return {component:c.shape==='bolt'?'bolt':'bar',crack_surface:'outside',...(c.shape==='bolt'?{}:{crack_shape:{'360':'full_circumference',straight:'straight_front',semi_circular:'semi_circular'}[c.shape]})};}
function barOptionsView() {
  const c=state.bar,u=units(),si=state.inputs.unit_system==='SI',bolt=c.shape==='bolt',R=bolt?'Rth':'Ro';
  const sel=(k,label,opts)=>`<div><label for="bar-opt-${k}">${esc(label)}</label><select id="bar-opt-${k}" data-bar-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="bar-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="bar-opt-${k}" data-bar="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="bar-options" style="margin-top:12px">${sel('shape','Crack and component',[['straight','Round bar · straight front · KBSCS'],['semi_circular','Round bar · semi-circular · KBSCC'],['360','Round bar · 360° · KBSCL'],['bolt','Bolt · thread root · KBSC']])}${sel('loading','Loading entered as',[['stress','Membrane and bending stress'],['force_moment','Axial force and bending moment']])}
    ${c.loading==='stress'?num('membrane_stress','Membrane stress, σm',u.stress)+num('bending_stress','Outer-fibre bending stress, σb',u.stress):num('axial_force',`Axial force, F (σm = F/π${R}²)`,si?'N':'lbf')+num('bending_moment',`Bending moment, M (σb = 4M/π${R}³)`,si?'N·mm':'lbf·in')}
    <div class="wide"><label for="bar-opt-stress_source">Stress source</label><input id="bar-opt-stress_source" data-bar-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="bar-note" class="field-help">The assessment thickness is the bar diameter D = 2${R}${bolt?' at the thread root (EDR-C58)':''} and the crack depth is a (EDR-C61). One point, the deepest point${c.shape==='360'?' (the most highly stressed point of the 360° front under bending)':''}. Reference stress ${c.shape==='360'?'RBSCL (Eqs. 9C.116–9C.118)':'9C.11.2 (Eqs. 9C.121–9C.123)'}. Residual and secondary stresses must be uniform and act through Mm. The assessment's inside radius, half-length and pressure are not used. No published worked example exists.</p>`;
}
function nozzleDeclarations() {return {component:'nozzle',crack_surface:'corner',crack_shape:'quarter_circular'};}
function nozzleOptionsView() {
  const c=state.nozzle,u=units(),cubic=c.loading==='cubic',L=u.length;
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="noz-opt-${k}">${esc(label)}</label><select id="noz-opt-${k}" data-noz-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="noz-opt-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="noz-opt-${k}" data-noz="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  const pu=[u.stress,`${u.stress}/${L}`,`${u.stress}/${L}²`,`${u.stress}/${L}³`];
  return `<div class="field-grid" id="nozzle-options" style="margin-top:12px">${sel('shell','Nozzle in a',[['cylinder','Cylindrical shell · Eq. 9B.221'],['sphere','Spherical shell · Eq. 9B.220'],['plate','Plate · Eq. 9B.222']])}${sel('loading','Stress at the corner',[['membrane','Membrane σnom with ktn · KNCC1'],['cubic','Cubic along the bisector · KNCC2']])}
    ${num('nozzle_thickness','Nozzle thickness, tn',L)}${num('nozzle_diameter','Nozzle diameter between wall mid-planes, dn',L)}
    ${cubic?(c.stress||[0,0,0,0]).map((v,i)=>`<div><label for="noz-opt-s${i}">Stress σ${i} (${esc(pu[i])})</label><input id="noz-opt-s${i}" data-noz-stress="${i}" type="number" step="any" value="${v??''}"></div>`).join(''):num('nominal_stress','Nominal membrane stress, σnom',u.stress)+num('scf','Stress concentration factor, ktn','')}
    ${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}${num('reference_membrane_stress',cubic?'Pm for the reference stress (blank = Eq. 9C.4 over t)':'Pm for the reference stress (blank = σnom)',u.stress)}
    <div class="wide"><label for="noz-opt-stress_source">Corner stress source (stress analysis of the uncracked nozzle)</label><input id="noz-opt-stress_source" data-noz-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="noz-note" class="field-help">Quarter-circular corner crack of radius a (the assessment's crack depth) at the inside corner of a nozzle (crack G, Figures 9B.26/9B.27); the assessment thickness is the shell thickness t. ${cubic?'KNCC2 (Eq. 9B.224): one point on the bisector, x from the corner; a/t and a/tn ≤ 0.5.':'KNCC1 (Eq. 9B.216): the bisector is the base point and the wall surfaces the edge point.'} Reference stress Eqs. 9C.111–9C.113 with dn between the wall mid-planes (EDR-C53). ${cubic?'Residual and secondary profiles must be at most cubic and are re-expressed along the bisector as σi = Pi/t^i (EDR-C57).':'Residual and secondary stresses must be uniform and act at the corner without ktn (EDR-C54).'} The assessment's pressure${c.shell==='plate'?' and inside radius are':' is'} not used. No published worked example exists.</p>`;
}
function embeddedDeclarations() {const c=state.embedded;return {component:c.component,crack_surface:'embedded',crack_shape:c.shape==='infinite'?'infinite_length':'elliptical',...(c.component==='plate'?{}:{orientation:c.component==='sphere'?'circumferential':c.orientation})};}
function embeddedOptionsView() {
  const c=state.embedded,u=units(),inf=c.shape==='infinite',poly=inf||c.loading==='polynomial',plate=c.component==='plate';
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="emb-opt-${k}">${esc(label)}</label><select id="emb-opt-${k}" data-emb-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="emb-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="emb-opt-${k}" data-emb="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="embedded-options" style="margin-top:12px">${sel('component','Embedded in',[['plate','Flat plate · 9B.3.7–9B.3.9'],['cylinder','Cylinder · 9B.5.16–9B.5.19 (Ri/t ≥ 5)'],['sphere','Sphere · 9B.6.8/9B.6.9 (Ri/t ≥ 5)']])}${c.component==='cylinder'?sel('orientation','Crack orientation',[['longitudinal','Longitudinal'],['circumferential','Circumferential']]):''}
    ${sel('shape','Crack shape',[['elliptical','Elliptical · points A, B and C'],['infinite','Infinite length · points A and B']])}${!inf&&plate?sel('loading','Primary loading',[['membrane_bending','Membrane and bending · KPECE1'],['polynomial','Stress polynomial · KPECE2']]):''}
    ${num('d1','Crack-centre depth from x = 0, d1',u.length)}${!inf&&plate?num('half_width','Plate half-width W (blank = infinite)',u.length):''}
    ${poly?(c.stress||[0,0,0,0,0]).map((v,i)=>`<div><label for="emb-opt-s${i}">Stress σ${i} (${esc(u.stress)})</label><input id="emb-opt-s${i}" data-emb-stress="${i}" type="number" step="any" value="${v??''}"></div>`).join(''):num('membrane_stress','Membrane stress, σm',u.stress)+num('bending_stress','Bending stress, σb (tension at x = t)',u.stress)}
    ${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}
    <div class="wide"><label for="emb-opt-stress_source">Stress source</label><input id="emb-opt-stress_source" data-emb-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="emb-note" class="field-help">Embedded crack of height 2a (the assessment's crack depth is the half-height a) with its centre at d<sub>1</sub> from the reference surface x = 0. Point A is the tip nearer x = 0, point B the tip nearer x = t${inf?'':', point C the end of the length'}; the governing tip is reported as the base point${inf?'':' and C as the edge'}. Reference stress Eq. 9C.35 with the ligament to the nearer surface (EDR-C50). ${plate?'':'Cylinders and spheres use the plate solution with f<sub>w</sub> = 1 (EDR-C48). '}The assessment's pressure is not used${plate?' and nor is the inside radius':''}. Residual and secondary profiles are applied normal to the crack plane in the same x coordinate. No published worked example exists for these solutions.</p>`;
}
function arbOptionsView() {
  const c=state.arbitrary,u=units(),fam=c.family,ps=fam==='plate_semi',shell=!fam.startsWith('plate');
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="arb-opt-${k}">${esc(label)}</label><select id="arb-opt-${k}" data-arb-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${(c[k]??opts[0][0])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const rows=c.stress_points.map((row,i)=>`<tr><td><input aria-label="x/t ${i+1}" id="arb-x${i}" data-arb-row="${i}" data-arb-col="0" type="number" step="any" min="0" max="1" value="${row[0]??''}"></td><td><input aria-label="σ ${i+1}" id="arb-s${i}" data-arb-row="${i}" data-arb-col="1" type="number" step="any" value="${row[1]??''}"></td><td>${c.stress_points.length>2?`<button type="button" class="button" data-arb-remove="${i}">✕</button>`:''}</td></tr>`).join('');
  return `<div class="field-grid" id="arbitrary-options" style="margin-top:12px">${sel('family','Component and crack · 9B.14 weight function',ARB_FAMILIES,true)}${shell?sel('surface','Cracked surface',[['inside','Inside surface'],['outside','Outside surface']]):''}
    ${ps?sel('plate_coefficients','KPSCE3 weight function',[['table_9b_12','9B.14.3 with G0/G1 from Table 9B.12 at t/Ri = 0'],['closed_form','9B.3.6 closed form, Eqs. 9B.49–9B.70 (0.1 < a/c ≤ 1, a/t ≤ 0.8)']],true):''}
    ${ps?`<div><label for="arb-opt-half_width">Plate half-width W (blank = wide) (${esc(u.length)})</label><input id="arb-opt-half_width" data-arb="half_width" type="number" step="any" value="${c.half_width??''}"></div>`+sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Pin-jointed · Eq. 9C.31'],['bending_restraint','Bending restraint · Eq. 9C.30'],['normal_restraint','Normal restraint · g = 1']]):''}
    <div class="wide"><span class="field-caption">Through-wall stress σ(x): points (x/t, σ in ${esc(u.stress)}), x from the cracked surface, first at 0, last at 1, piecewise linear; include any crack-face pressure</span>
    <div class="scroll-table"><table class="coefficient-table"><thead><tr><th>x/t</th><th>σ</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="method-actions"><button type="button" id="arb-add" class="button">+ Add point</button></div></div>
    <div class="wide"><label for="arb-opt-stress_source">Stress distribution source</label><input id="arb-opt-stress_source" data-arb-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="arb-note" class="field-help">${esc(arbMethod())} by the 9B.14 weight function: K = ∫h(x,a)σ(x)dx (Eq. 9B.261) with G0/G1 from the family's tables and M1–M3 by Eqs. 9B.267–9B.272; the reference stress uses Pm and Pb of σ(x) (Eqs. 9C.1/9C.2)${fam.startsWith('cyl_circ')?' and the assessment pressure for σmc':''}. ${fam.endsWith('semi')?'Deepest point (base) and surface point (edge).':'Deepest point only; the half-length is not used.'} The 9B.14.4 crack-front-angle diagnostic stays in the weight-function tool.</p>`;
}
function holeOptionsView() {
  const c=state.hole,u=units(),tc=c.shape.startsWith('tc');
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="hol-opt-${k}">${esc(label)}</label><select id="hol-opt-${k}" data-hol-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${(c[k]??opts[0][0])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="hol-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="hol-opt-${k}" data-hol="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="hole-options" style="margin-top:12px">${sel('shape','Crack configuration',[['tc1','Through-wall, single edge crack · KPHTC1'],['tc2','Through-wall, two symmetric cracks · KPHTC2'],['sc1','Surface crack in the hole bore · KPHSC1'],['sc2','Corner crack · KPHSC2']],true)}
    ${tc?'':sel('cracks','Number of cracks',[['two','Two symmetric cracks (solution baseline)'],['one','One crack · Eq. 9B.120 estimate']])}
    ${num('hole_radius','Hole radius, Rh',u.length)}${tc?num('biaxiality','Biaxiality ratio, B (0 uniaxial)','ratio'):num('half_width','Plate half-width W (blank = wide plate)',u.length)}
    ${num('membrane_stress','Membrane stress at the hole, σm',u.stress)}${c.shape==='sc1'?'':num('bending_stress','Bending stress, σb (tension at the cracked surface)',u.stress)}${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}
    <div class="wide"><label for="hol-opt-stress_source">Stress source</label><input id="hol-opt-stress_source" data-hol-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="hol-note" class="field-help">${tc?'Through-wall crack at a hole (9B.4.1/9B.4.2): c is the crack length from the hole edge; Mm = F1 + B·F2 with the biaxiality ratio B; one crack-tip value (base). The depth a is not used.':c.shape==='sc1'?'Surface crack in the hole bore (9B.4.3): membrane stress only (Eq. 9B.109); deepest point (base) and surface point (edge); reference stress Eq. 9C.43 needs c < t.':'Corner crack at a hole (9B.4.4): Mm and Mb = Mm(μ)·H (Eqs. 9B.121–9B.156); deepest point (base) and surface point (edge); reference stress Eq. 9C.27 with α by 9C.46.'} The stresses are strength-of-materials values for the uncracked plate (9B.4.x.2). The assessment's inside radius and pressure are not used; residual and secondary profiles enter through their membrane equivalents (EDR-C76). The hole is a major structural discontinuity for the Level 2 limits.</p>`;
}
function plateOptionsView() {
  const c=state.plate,u=units(),tw=c.shape==='through_wall',inf=c.shape==='infinite',semi=c.shape==='semi_elliptical',poly=inf||(semi&&c.loading==='polynomial');
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="plt-opt-${k}">${esc(label)}</label><select id="plt-opt-${k}" data-plt-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${(c[k]??opts[0][0])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit)=>`<div><label for="plt-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="plt-opt-${k}" data-plt="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  return `<div class="field-grid" id="plate-options" style="margin-top:12px">${sel('shape','Crack shape',[['semi_elliptical','Surface, semi-elliptical · KPSCE1/2'],['infinite','Surface, infinite length · KPSCL1'],['through_wall','Through-wall · KPTC']])}${semi?sel('loading','Primary loading',[['membrane_bending','Membrane and bending · KPSCE1 (Newman–Raju)'],['polynomial','Stress polynomial · KPSCE2']]):''}
    ${inf?'':num('half_width','Plate half-width W from the crack centre line (blank = infinite)',u.length)}
    ${poly?(c.stress||[0,0,0,0,0]).map((v,i)=>`<div><label for="plt-opt-s${i}">Stress σ${i} (${esc(u.stress)})</label><input id="plt-opt-s${i}" data-plt-stress="${i}" type="number" step="any" value="${v??''}"></div>`).join(''):num('membrane_stress','Membrane stress, σm',u.stress)+num('bending_stress','Bending stress, σb (tension at the cracked surface)',u.stress)}
    ${num('crack_face_pressure','Crack-face pressure, pc',u.stress)}${semi?sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Negligible, pin-jointed · Eq. 9C.31 (conservative)'],['bending_restraint','Bending restraint · Eq. 9C.30 with g'],['normal_restraint','Normal bending restraint · g = 1']],true):''}
    ${semi?sel('coefficients','G0–G4 for the polynomial and residual terms (9B.3.5.2)',[['note_h_table_9b_12','Note (h): 9B.5.11 at t/Ri = 0 (Table 9B.12)'],['table_9b_3','Table 9B.3 fits (0.2 ≤ a/c ≤ 1; Eqs. 9B.46/9B.47 below 0.2)']],true):''}
    ${semi&&!poly?sel('width_correction','Finite-width factor for the membrane term (9B.3.4.2(e))',[['eq_9b_19','Eq. 9B.19 (same as the bending term)'],['eq_9b_41','Eqs. 9B.41/9B.42 (finite-width plate, needs W)']],true):''}
    ${semi?sel('shell','Shell modification (9B.3.4.2(d), Ri/t > 10; uses the assessment inside radius)',[['none','None (flat plate)'],['cylinder_longitudinal','Cylinder, longitudinal crack: Ms applied, fw = 1'],['cylinder_circumferential','Cylinder, circumferential crack: Ms applied, fw = 1'],['sphere','Sphere: Ms applied, fw = 1']],true):''}
    <div class="wide"><label for="plt-opt-stress_source">Stress source</label><input id="plt-opt-stress_source" data-plt-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div></div>
  <p id="plt-note" class="field-help">${tw?'Through-wall crack of half-length c in a plate: one crack-tip value; reference stress 9C.3.1 (Eq. 9C.27, α = c/W). The depth a is not used.':inf?'Infinite-length surface crack: deepest point only; reference stress 9C.3.2 (Eq. 9C.31, α = a/t). c is not used.':'Semi-elliptical surface crack: deepest point (base) and surface point (edge); reference stress 9C.3.4/9C.3.5 with the selected restraint.'} ${semi&&c.shell&&c.shell!=='none'?'The assessment inside radius is the shell radius of the 9B.3.4.2(d) modification (Ms on the membrane term and on Pm, fw = 1); the pressure is not used.':'The assessment\'s inside radius and pressure are not used.'} Residual and secondary profiles are applied normal to the crack plane (EDR-C47). No published worked example exists for these solutions.</p>`;
}
function sphereOptionsView() {
  const c=state.sphere,u=units(),tw=c.shape==='through_wall',semi=c.shape==='semi_elliptical';
  const sel=(k,label,opts,wide=false)=>`<div${wide?' class="wide"':''}><label for="sph-opt-${k}">${esc(label)}</label><select id="sph-opt-${k}" data-sph-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label)=>`<div><label for="sph-opt-${k}">${esc(label)} (${esc(u.stress)})</label><input id="sph-opt-${k}" data-sph="${k}" type="number" step="any" value="${c[k]??''}"></div>`;
  const loads=tw?[['pressure','Internal pressure · Eq. 9B.205 (Gp)'],['membrane_bending','Membrane and bending stress · Eq. 9B.203']]:[['pressure','Internal pressure'],['polynomial','Stress polynomial σ0–σ4']];
  return `<div class="field-grid" id="sphere-options" style="margin-top:12px">${sel('shape','Crack shape',[['semi_elliptical','Surface, semi-elliptical · KSSCCE1/2'],['360','Surface, 360° · KSSCCL1/2'],['through_wall','Through-wall · KSTC']])}${tw?'':sel('surface','Cracked surface',[['inside','Inside surface'],['outside','Outside surface']])}${sel('loading','Primary loading',loads,true)}
    ${c.loading==='polynomial'?(c.stress||[0,0,0,0,0]).map((v,i)=>`<div><label for="sph-opt-s${i}">Stress σ${i} (${esc(u.stress)})</label><input id="sph-opt-s${i}" data-sph-stress="${i}" type="number" step="any" value="${v??''}"></div>`).join(''):''}
    ${c.loading==='membrane_bending'?num('membrane_stress','Membrane stress, σm')+num('bending_stress','Bending stress, σb (tension at the inside surface)')+linearHelper('sph',c.linear_stress,u):''}
    ${c.loading!=='pressure'?`<div class="wide"><label for="sph-opt-stress_source">Stress distribution source</label><input id="sph-opt-stress_source" data-sph-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div>`:''}</div>
  <p id="sph-note" class="field-help">${tw?'Through-wall crack of half-length c in a sphere: K at the inside (base) and outside (edge) surfaces from Tables 9B.16/9B.17; reference stress 9C.6.1 (Eq. 9C.47 with Mt from Eq. 9C.15). λ is limited per t/Ri row (EDR-C36); the depth a is not used.'
    :semi?'Semi-elliptical surface crack in a sphere: deepest point (base) and surface point (edge) from Tables 9B.19/9B.20; reference stress 9C.6.5/9C.6.6 (Eq. 9C.85, Ms from Eqs. 9C.18/9C.15).'
    :'360° surface crack in a sphere: deepest point only from Table 9B.18; reference stress 9C.6.2/9C.6.3 (Eq. 9C.64); c is not used.'} Pressure forms use Pm/Pb from Eqs. 9C.109/9C.110 and include crack-face pressure for an inside or through-wall crack. Residual and secondary profiles are applied normal to the crack plane (EDR-C41). No published worked example exists; the pressure forms are checked against the thick-sphere Lamé stress.</p>`;
}
function orientationView() {
  if(state.crackType==='through_wall'||state.crackLength==='infinite')return '';
  const c=state.circumferential,u=units(),si=state.inputs.unit_system==='SI',F=si?'N':'lbf',M=si?'N·mm':'lbf·in';
  const head=`<label for="crack-orientation" style="margin-top:18px">Crack orientation</label><select id="crack-orientation"><option value="longitudinal" ${c?'':'selected'}>Longitudinal · Table 9B solutions</option><option value="circumferential" ${c?'selected':''}>Circumferential · Tables 9B.11 / 9B.14 / 9B.15</option></select>`;
  if(!c)return head+'<p class="field-help">The crack lies along the cylinder axis (opened by hoop stress). Select circumferential for a crack around the circumference (opened by axial stress).</p>';
  const tw=c.shape==='through_wall',semi=c.shape!=='360'&&!tw,poly=c.loading==='polynomial';
  const sel=(k,label,opts)=>`<div><label for="cc-opt-${k}">${esc(label)}</label><select id="cc-opt-${k}" data-circ-select="${k}">${opts.map(([v,l])=>`<option value="${v}" ${c[k]===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(k,label,unit,v=c[k])=>`<div><label for="cc-opt-${k}">${esc(label)} (${esc(unit)})</label><input id="cc-opt-${k}" data-circ="${k}" type="number" step="any" value="${v??''}"></div>`;
  return head+`<div class="field-grid" id="circ-options" style="margin-top:12px">${sel('shape','Crack shape',[['semi_elliptical','Semi-elliptical · KCSCCE1/2'],['360','360° · KCSCCL1/2'],['through_wall','Through-wall · KCTCC1/2']])}${tw?'':sel('surface','Cracked surface',[['inside','Inside surface'],['outside','Outside surface']])}${sel('loading','Primary loading',[['pressure',tw?'Pressure, axial force and moment · KCTCC1/2':'Pressure and net-section loads'],['polynomial',tw?'Axial stress polynomial (σm, σb equivalents) · KCTCC1':'Axial stress polynomial']])}
    ${tw&&poly?'':num('axial_force','Net-section axial force, F',F)}${!semi&&!poly?num('moment','Net-section moment, M',M):''}${semi&&poly?num('moment_x','Net-section moment, Mx (σ5)',M)+num('moment_y','Net-section moment, My (σ6)',M):''}
    ${poly?(c.axial_stress||[0,0,0,0,0]).map((v,i)=>`<div><label for="cc-opt-s${i}">Axial stress σ${i} (${esc(u.stress)})</label><input id="cc-opt-s${i}" data-circ-stress="${i}" type="number" step="any" value="${v??''}"></div>`).join('')+`<div class="wide"><label for="cc-opt-stress_source">Axial stress source</label><input id="cc-opt-stress_source" data-circ-text="stress_source" maxlength="2000" value="${esc(c.stress_source||'')}"></div>`+(semi?`<div class="wide"><label class="inline-check" for="cc-opt-includes"><input id="cc-opt-includes" type="checkbox" ${c.polynomial_includes_axial!==false?'checked':''}> The polynomial includes the end-cap and axial-force stress (Eq. 9C.88, register EDR-C25)</label></div>`:''):''}</div>
  <p id="circ-note" class="field-help">${tw?(poly?'Through-wall crack (0.99.7): Eq. 9B.162 with the membrane and bending equivalents of the axial polynomial (Eqs. 9B.4/9B.5) and crack-face pressure p; reference stress 9C.5.2 (Eq. 9C.51 with Z). Include any axial force in σ0.':'Through-wall crack (0.99.7): Eq. 9B.164 from pressure (end-cap axial stress, crack-face pressure included) and the axial force F (Eq. 9B.167); a net-section moment M adds σgb·G5 (Eqs. 9B.170/9B.175, KCTCC2) and the Eq. 9C.61 term; reference stress 9C.5.2 with Pm = U·Pm,eq, Pb = 0.')+' K and FAD at the inside surface (base) and outside surface (edge); the depth is not used.':semi?(poly?'Eq. 9B.196 with the axial stress polynomial σ0–σ4 (x from the cracked surface), σ5/σ6 from Mx/My (Eqs. 9B.201/9B.202) and crack-face pressure p for an inside crack; reference stress 9C.5.14 (RCSCCE2).':'Eqs. 9B.194/9B.195 from pressure and axial force; reference stress 9C.5.13 (RCSCCE1) with Pb = 0.')+' Deepest point (base) and the governing surface tip of φ = 0 and φ = π (edge).':(poly?'Eq. 9B.186 with the axial stress polynomial; reference stress 9C.5.8 (RCSCCL2).':'Eq. 9B.179 from pressure, axial force and net-section moment; reference stress 9C.5.7 (RCSCCL1), Ri/t ≥ 2.')+' Deepest point only; c is not used.'} G from Tables ${semi?'9B.14 (inside) / 9B.15 (outside)':'9B.11'}. The cylinder hoop-stress polynomial and A0/A1 are not used; residual and secondary profiles are applied as axial stress (EDR-C30).</p>`;
}
function crackTypeView() {
  if(outsideReproduction())return '';
  const tw=state.crackType==='through_wall';
  return `<label for="crack-type" style="margin-top:18px">Crack type</label><select id="crack-type"><option value="surface" ${tw?'':'selected'}>Surface crack</option><option value="through_wall" ${tw?'selected':''}>Through-wall · KCTCL (Tables 9B.6/9B.7)</option></select>
  <p id="crack-type-note" class="field-help">${tw?`Through-wall longitudinal crack of half-length c: K and FAD at the inside surface (shown as base) and outside surface (shown as edge), reference stress Eq. 9C.47 with Mt (Eq. 9C.8). ${state.example.method==='KCSCLE1'?'Pressure form Eq. 9B.159.':'Membrane and bending equivalents of the primary polynomial (Eqs. 9B.4/9B.5) with crack-face pressure, Eq. 9B.157.'} The depth a and the A0/A1 coefficient source are not used.${recategorizedHalfLength()!=null?` <button type="button" id="use-ct" class="button quiet">Use recategorized c = ${fmt(recategorizedHalfLength(),4)} (Eq. 9.10)</button>`:''}`:'Surface crack of depth a and half-length c. Select through-wall for a flaw that penetrates the wall or is recategorized under 9.3.6.6.'}</p>`;
}
function lbbOptionsView() {
  // 0.99.20 (EDR-H59): also a semi-elliptical circumferential surface flaw without the σ5/σ6 moments.
  const circOk=isCirc()&&state.circumferential?.shape==='semi_elliptical';
  if((altCrack()&&!circOk)||outsideReproduction()||state.crackType==='through_wall'||state.crackLength==='infinite')return '';
  const o=state.lbbOptions,u=units(),area=(state.inputs.unit_system==='SI'?'mm':'in')+'²';
  return `<div class="card" id="lbb-options"><div class="card-head"><h2>Leak-before-break · 9.5.2</h2><label class="inline-check"><input id="lbb-enabled" type="checkbox" ${o?'checked':''}> Include</label></div>${o?`<div class="card-body basis-form"><p class="plain-note">Adds the 9.5.2 numerical steps to this assessment: the Eq. 9.21 LBB flaw (2c + 2t) as a through-wall crack, the critical through-wall length on the FAD and the leak area from the Annex 9E.2.1 crack opening area. STEP 1 is this assessment's FAD result; it needs the current-input FAD with automatic Table 9.3 ξ. Leak rate, detectability and the 9.5.2.2 limitations are not evaluated.</p><div class="field-grid">
    <div><label for="lbb-opt-modulus">Elastic modulus, E (${esc(u.stress)}) · typical carbon steel, edit for your material</label><input id="lbb-opt-modulus" data-lbb-opt="modulus" type="number" step="any" value="${o.modulus??''}"></div>
    <div><label for="lbb-opt-detectable_area">Detectable leak area (optional, ${esc(area)})</label><input id="lbb-opt-detectable_area" data-lbb-opt="detectable_area" type="number" step="any" value="${o.detectable_area??''}"></div>
    <div class="wide"><label for="lbb-opt-detectable_area_source">Detection basis</label><input id="lbb-opt-detectable_area_source" data-lbb-opt="detectable_area_source" maxlength="2000" value="${esc(o.detectable_area_source||'')}"></div>
    <div class="wide"><label class="inline-check" for="lbb-opt-use_plasticity"><input id="lbb-opt-use_plasticity" type="checkbox" ${o.use_plasticity!==false?'checked':''}> Apply the 9E.2.4 plasticity correction at the through-wall Lr</label></div>
    ${[['detectable','9.5.2.2(a) Leak readily detectable'],['no_stress_concentration','9.5.2.2(b) Not near a stress concentration or high residual stress'],['growth_rate_not_high','9.5.2.2(c) Growth rate not potentially high'],['consequences_acceptable','9.5.2.2(d) Consequences of a leak acceptable']].map(([k,l])=>`<div><label for="lbb-lim-${k}">${esc(l)}</label><select id="lbb-lim-${k}" data-lbb-lim="${k}">${[['unknown','Not declared'],['met','Met'],['not_met','Not met']].map(([v,t])=>`<option value="${v}" ${(o.limitations?.[k]||'unknown')===v?'selected':''}>${t}</option>`).join('')}</select></div>`).join('')}
    <div><label for="lbb-opt-leak_rate">Leak rate at the critical size (9.5.2.6, optional)</label><input id="lbb-opt-leak_rate" data-lbb-opt="leak_rate" type="number" step="any" value="${o.leak_rate??''}"></div>
    <div><label for="lbb-opt-detectable_leak_rate">Detectable leak rate</label><input id="lbb-opt-detectable_leak_rate" data-lbb-opt="detectable_leak_rate" type="number" step="any" value="${o.detectable_leak_rate??''}"></div>
    <div><label for="lbb-opt-leak_rate_unit">Leak-rate unit</label><input id="lbb-opt-leak_rate_unit" data-lbb-opt="leak_rate_unit" maxlength="40" value="${esc(o.leak_rate_unit||'')}"></div>
    <div class="wide"><label for="lbb-opt-leak_rate_basis">Leak-rate model and reference (Annex 9A [18], [32] or other)</label><input id="lbb-opt-leak_rate_basis" data-lbb-opt="leak_rate_basis" maxlength="2000" value="${esc(o.leak_rate_basis||'')}"></div>
    <div class="wide"><label for="lbb-opt-detection_basis">Monitoring and leak-detection capability for the critical leak length (9.5.2.7)</label><input id="lbb-opt-detection_basis" data-lbb-opt="detection_basis" maxlength="2000" value="${esc(o.detection_basis||'')}"></div></div></div>`:'<div class="empty-result">Not included in this assessment.</div>'}</div>`;
}
// Annex 2C cylinder values and Part 3 brittle fracture steps (optional `component` block of the request).
function defaultComponent(){
  const i=state.inputs,si=i.unit_system==='SI';
  return {name:state.basis.component||state.example.component||'',allowable_stress:null,e_longitudinal:1,e_circumferential:1,thickness_nominal:null,loss:0,fca:0,supplemental_thickness:0,formula:'annex_2c',
    brittle_fracture:{construction_code:'div1',cet:null,start:'impact_test',curve:'B',governing_thickness:null,impact_test_temperature:null,specified_yield:null,pwht:false,p1_group:false,weld_thickness:null,allowable_room:null,rts_basis:'thickness',rating_pressure:null,source:''}};
}
function componentView(){
  const c=state.component,u=units();
  // 0.99.37 (UI-004, EDR-H77): the Annex 2C check is a cylinder calculation; a route without a cylindrical shell (inside radius and pressure
  // unused) cannot take it. An existing block on such a route is shown as a conflict with its removal, never left hidden in the request.
  // 0.99.42 (R-57, EDR-H83): the server's capability (the route's physical shell, not the inputs in use) decides; a sphere is not a cylinder.
  const rf=state.relevance?.fields,cap=state.relevance?.component_check,shell=cap?cap.available:!rf||(rf.inside_radius?.used!==false&&rf.pressure?.used!==false);
  if(!shell)return `<div class="card" id="component-options"><div class="card-head"><h2>Component and brittle fracture · Annex 2C / Part 3</h2><label class="inline-check"><input id="component-enabled" type="checkbox" disabled data-not-used="1" ${c?'checked':''}> Include</label></div><div class="empty-result" id="component-unavailable">Not available for this route: ${esc(cap?.reason||'the Annex 2C check uses the cylinder equations (2C.3.3.1) and needs a cylindrical shell with its inside radius and pressure, which this route does not use.')}${c?' <button type="button" class="link-button" id="component-remove">Remove the component check from this assessment</button>':''}</div></div>`;
  if(!c)return `<div class="card" id="component-options"><div class="card-head"><h2>Component and brittle fracture · Annex 2C / Part 3</h2><label class="inline-check"><input id="component-enabled" type="checkbox"> Include</label></div><div class="empty-result">Not included. Adds the Annex 2C shell thickness, MAWP and membrane stress at the assessment pressure, and the Part 3 brittle fracture screening, Level 1 MAT and Level 2 Method A steps, to this assessment and its engineering report.</div></div>`;
  const b=c.brittle_fracture,num=(k,label,unit,v,group)=>`<div><label for="cmp-${group}-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="cmp-${group}-${k}" data-cmp="${group}" data-key="${k}" type="number" step="any" value="${v??''}"></div>`;
  const sel=(k,label,options,v,group)=>`<div><label for="cmp-${group}-${k}">${esc(label)}</label><select id="cmp-${group}-${k}" data-cmp-select="${group}" data-key="${k}">${options.map(([x,l])=>`<option value="${x}" ${String(v)===x?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const chk=(k,label,v)=>`<div class="wide"><label class="inline-check" for="cmp-bf-${k}"><input id="cmp-bf-${k}" data-cmp-check="${k}" type="checkbox" ${v?'checked':''}> ${esc(label)}</label></div>`;
  return `<div class="card" id="component-options"><div class="card-head"><h2>Component and brittle fracture · Annex 2C / Part 3</h2><label class="inline-check"><input id="component-enabled" type="checkbox" checked> Include</label></div><div class="card-body basis-form"><p class="plain-note">The assessment Ri and t are the corroded dimensions. Annex 2C (2C.3.3.1) gives t<sub>min</sub>, MAWP and the membrane stresses at the assessment pressure; Part 3 screens the 8 ksi / 2 in criteria (3.1.5(h)) and determines the MAT by Level 1 (3.4.2.1) and Level 2 Method A (3.4.3.1). Numerical steps only; the equipment MAT and code acceptance remain the engineer's.</p>
  <h3 class="section-title"><span class="section-number">1</span>Shell · Annex 2C</h3><div class="field-grid">
  <div class="wide"><label for="cmp-shell-name">Component name</label><input id="cmp-shell-name" data-cmp-text="name" maxlength="200" value="${esc(c.name||'')}"></div>
  ${num('allowable_stress','Allowable stress, S',u.stress,c.allowable_stress,'shell')}${num('thickness_nominal','Nominal thickness, tn',u.length,c.thickness_nominal,'shell')}
  ${num('loss','Metal loss, LOSS',u.length,c.loss,'shell')}${num('fca','Future corrosion allowance, FCA',u.length,c.fca,'shell')}
  ${num('e_longitudinal','Joint efficiency, longitudinal joints','',c.e_longitudinal,'shell')}${num('e_circumferential','Joint efficiency, circumferential joints','',c.e_circumferential,'shell')}
  ${num('supplemental_thickness','Supplemental-load thickness, tsl',u.length,c.supplemental_thickness,'shell')}${sel('formula','Formula set',[['annex_2c','Annex 2C (a)–(d) by the printed limits'],['exponential','Exponential (b)/(d) forms · VIII-2 4.3 alternative']],c.formula,'shell')}</div>
  <h3 class="section-title" style="margin-top:18px"><span class="section-number">2</span>Brittle fracture · Part 3 <label class="inline-check" style="margin-left:auto"><input id="cmp-bf-enabled" type="checkbox" ${b?'checked':''}> Include</label></h3>${b?`<div class="field-grid">
  ${sel('construction_code','Construction code',[['div1','ASME VIII-1'],['div2_pre2007','ASME VIII-2 before 2007'],['div2_2007_or_later','ASME VIII-2 2007 or later'],['other','Other']],b.construction_code,'bf')}${num('cet','Critical exposure temperature, CET (blank = assessment temperature)',u.temperature,b.cet,'bf')}
  ${sel('start','Level 1 starting MAT',[['impact_test','Option B · impact test temperature'],['curve','Option A · Figure 3.5 exemption curve']],b.start,'bf')}${b.start==='curve'?sel('curve','Figure 3.5 curve',[['A','Curve A'],['B','Curve B'],['C','Curve C'],['D','Curve D']],b.curve,'bf')+num('governing_thickness','Governing thickness, tg (blank = tn)',u.length,b.governing_thickness,'bf')+num('specified_yield','Specified minimum yield (optional, ≤ 65 ksi for curves)',u.stress,b.specified_yield,'bf'):num('impact_test_temperature','Impact test temperature',u.temperature,b.impact_test_temperature,'bf')}
  ${num('allowable_room','Design allowable stress at room temperature (Figure 3.7; Method A ≤ 25 ksi)',u.stress,b.allowable_room,'bf')}${sel('rts_basis','Stress ratio Rts basis',[['thickness','Thickness · Eq. 3.2'],['stress','Stress · Eq. 3.3'],['pressure_rating','Pressure rating · Eq. 3.4']],b.rts_basis,'bf')}
  ${b.rts_basis==='pressure_rating'?num('rating_pressure','Component pressure rating',u.stress,b.rating_pressure,'bf'):''}${num('weld_thickness','Weld thickness (for the PWHT reduction, ≤ 1.5 in)',u.length,b.weld_thickness,'bf')}
  ${chk('pwht','Post-weld heat treated (status unchanged by repairs)',b.pwht)}${chk('p1_group','ASME P1 Group 1 or Group 2 material',b.p1_group)}
  <div class="wide"><label for="cmp-bf-source">Source / basis</label><input id="cmp-bf-source" data-cmp-text-bf="source" maxlength="2000" value="${esc(b.source||'')}"></div></div>`:'<p class="field-help">Part 3 steps are not included.</p>'}
  <div class="method-actions"><button type="button" class="button" id="cmp-from-report">Fill typical values</button></div></div></div>`;
}
function bindComponent(){
  if($('#component-remove'))$('#component-remove').onclick=()=>{state.component=null;invalidate();render();status('Component check removed: the route has no cylindrical shell');};
  const box=$('#component-enabled');if(!box)return;
  box.onchange=e=>{state.component=e.target.checked?defaultComponent():null;invalidate();render();};
  if(!state.component)return;
  const c=state.component,value=el=>el.value===''?null:Number(el.value);
  document.querySelectorAll('[data-cmp="shell"]').forEach(el=>el.oninput=()=>{c[el.dataset.key]=value(el);invalidate();});
  document.querySelectorAll('[data-cmp="bf"]').forEach(el=>el.oninput=()=>{c.brittle_fracture[el.dataset.key]=value(el);invalidate();});
  document.querySelectorAll('[data-cmp-select="shell"]').forEach(el=>el.onchange=()=>{c[el.dataset.key]=el.value;invalidate();});
  document.querySelectorAll('[data-cmp-select="bf"]').forEach(el=>el.onchange=()=>{c.brittle_fracture[el.dataset.key]=el.value;invalidate();render();});
  document.querySelectorAll('[data-cmp-check]').forEach(el=>el.onchange=()=>{c.brittle_fracture[el.dataset.cmpCheck]=el.checked;invalidate();});
  const name=$('#cmp-shell-name');if(name)name.oninput=()=>{c.name=name.value;invalidate();};
  const src=$('#cmp-bf-source');if(src)src.oninput=()=>{c.brittle_fracture.source=src.value;invalidate();};
  $('#cmp-bf-enabled').onchange=e=>{c.brittle_fracture=e.target.checked?defaultComponent().brittle_fracture:null;invalidate();render();};
  $('#cmp-from-report').onclick=()=>{
    // Typical values labelled as such: the reader replaces them with the component's own data.
    const si=state.inputs.unit_system==='SI',L=v=>si?v*25.4:v,S=v=>si?v*0.006894757293168361:v,T=v=>si?(v-32)*5/9:v;
    Object.assign(c,{allowable_stress:S(20000),thickness_nominal:L(state.inputs.thickness/(si?25.4:1)+0.0625),fca:L(0.0625),loss:0,e_longitudinal:1,e_circumferential:1});
    if(c.brittle_fracture)Object.assign(c.brittle_fracture,{start:'curve',curve:'B',allowable_room:S(20000),pwht:true,p1_group:true,impact_test_temperature:null,
      source:'Typical values (edit for your component): S = 20 ksi, Curve B, PWHT.'});
    invalidate();render();status('Typical component values filled; edit them for your component');
  };
}
// Primary stress profile builder (9B.2.2.3): fit σ0–σ4 from through-wall points or the Lamé hoop stress.
const sig7=(v,n=7)=>Number(v).toLocaleString('en-US',{maximumSignificantDigits:n});
function primaryProfileView(){
  const b=state.profileBuilder,p=state.primaryProfile,u=units();
  const basis=p?`<p class="field-help" id="profile-basis">σ0–σ4 built ${p.method==='lame'?'from the Lamé hoop stress at the current p, Ri and t':p.method==='membrane_bending'?`from σm = ${sig7(p.membrane_stress)} and σb = ${sig7(p.bending_stress)} ${esc(u.stress)} (σ0 = σm + σb, σ1 = −2σb; EDR-H99)`:`by least squares from ${p.points.length} through-wall points`}${p.source?' · '+esc(p.source):''}. Editing a coefficient clears this basis.</p>`:'<p class="field-help" id="profile-basis">σ0–σ4 entered directly (for example from the source report).</p>';
  if(!b)return `${basis}<div class="method-actions"><button type="button" class="button" id="profile-open">Build primary profile…</button></div>`;
  const r=b.result,chart=r?profileFitChart(r,u):'';
  return `${basis}<div class="card" id="profile-builder" style="margin-top:12px"><div class="card-head"><h2>Build primary stress profile · 9B.2.2.3</h2><button type="button" class="button quiet" id="profile-close">Close</button></div><div class="card-body basis-form">
    <p class="plain-note">Fits Eq. 9B.3, σ(x) = Σ σi (x/t)ⁱ with x from the inside surface, by least squares over the full wall. Use stress points normal to the crack face from a stress analysis (for example an FEA stress-classification line), or the elastic thick-wall (Lamé) hoop stress under the current pressure.</p>
    <div class="field-grid"><div><label for="profile-method">Basis</label><select id="profile-method"><option value="points" ${b.method==='points'?'selected':''}>Through-wall stress points</option><option value="lame" ${b.method==='lame'?'selected':''}>Lamé hoop stress from p, Ri, t</option><option value="membrane_bending" ${b.method==='membrane_bending'?'selected':''}>Membrane and bending stresses (first-order)</option></select></div>
    ${b.method==='points'?`<div><label for="profile-x-basis">x column</label><select id="profile-x-basis"><option value="x_over_t" ${b.x_basis==='x_over_t'?'selected':''}>x/t (0 to 1)</option><option value="distance" ${b.x_basis==='distance'?'selected':''}>Distance from the inside surface (${esc(u.length)})</option></select></div>
    <div class="wide"><label for="profile-points">Points: x and σ (${esc(u.stress)}), one pair per line</label><textarea id="profile-points" rows="7" spellcheck="false" placeholder="0      32712&#10;0.25   29954&#10;0.5    ...">${esc(b.text||'')}</textarea></div>`:b.method==='membrane_bending'?`<div><label for="profile-membrane">Membrane stress, σm (${esc(u.stress)})</label><input id="profile-membrane" type="number" step="any" value="${esc(b.membrane_stress??'')}"></div><div><label for="profile-bending">Bending stress, σb (${esc(u.stress)}; tension at the cracked surface positive)</label><input id="profile-bending" type="number" step="any" value="${esc(b.bending_stress??'')}"></div><p class="field-help wide" id="profile-mb-note">σ(x) = σm + σb·(1 − 2x/t), x from the cracked surface: σ0 = σm + σb, σ1 = −2σb, σ2 = σ3 = σ4 = 0 (owner decision of 2 November 2026, EDR-H99). The polynomial route (KCSCLE2/KCSCLL2) then carries these as its primary stress.</p>`:`<p class="field-help wide">Uses p = ${sig7(state.inputs.pressure)} ${esc(u.stress)}, Ri = ${sig7(state.inputs.inside_radius)} ${esc(u.length)}, t = ${sig7(state.inputs.thickness)} ${esc(u.length)} from the inputs above.</p>`}
    <div class="wide"><label for="profile-source">Source of the stress data</label><input id="profile-source" maxlength="2000" value="${esc(b.source||'')}"></div></div>
    <div class="method-actions"><button type="button" class="button primary" id="profile-build">Fit profile</button>${r?'<button type="button" class="button" id="profile-apply">Apply to σ0–σ4</button>':''}</div>
    ${b.notice?`<p class="field-help warn" id="profile-converted-note">${esc(b.notice)}</p>`:''}
    ${b.error?`<div class="error-banner" id="profile-error">${esc(b.error)}</div>`:''}
    ${r?`<div id="profile-result"><table class="trace-table"><tbody><tr><td>σ0 … σ4 (${esc(u.stress)})</td><td class="mono">${r.coefficients.map(c=>sig7(c)).join(' · ')}</td></tr>
      <tr><td>Fit error</td><td class="mono">rms ${sig7(r.rms_error,3)} · max ${sig7(r.max_abs_error,3)} ${esc(u.stress)} (${sig7(100*r.max_rel_error,2)} % of peak) · ${r.points} points</td></tr>
      ${r.membrane_check?`<tr><td>Membrane check</td><td class="mono">fit Pm ${sig7(r.membrane_check.pm_fit)} · pRi/t ${sig7(r.membrane_check.p_ri_over_t)}</td></tr>`:''}</tbody></table>${chart}<div class="source-note">${r.notes.map(esc).join('<br>')}</div></div>`:''}
  </div></div>`;
}
function profileFitChart(r,u){
  const w=460,h=200,m=62,ys=r.samples.flatMap(s=>[s[1],s[2]]),lo=Math.min(...ys),hi=Math.max(...ys),span=(hi-lo)||Math.abs(hi)||1;
  const X=x=>m+x*(w-m-10),Y=y=>h-24-(y-lo)/span*(h-40);
  const fit=[...Array(51)].map((_,i)=>{const x=i/50;return `${X(x).toFixed(1)},${Y(r.coefficients.reduce((a,c,k)=>a+c*x**k,0)).toFixed(1)}`}).join(' ');
  return `<svg class="profile-fit" viewBox="0 0 ${w} ${h}" role="img" aria-label="Primary stress points and fitted polynomial"><line x1="${m}" y1="${h-24}" x2="${w-10}" y2="${h-24}" stroke="#aeaeb2"/><line x1="${m}" y1="10" x2="${m}" y2="${h-24}" stroke="#aeaeb2"/>
    <polyline points="${fit}" fill="none" stroke="#0a66ff" stroke-width="2"/>${r.samples.map(s=>`<circle cx="${X(s[0]).toFixed(1)}" cy="${Y(s[1]).toFixed(1)}" r="3" fill="#e5484d"/>`).join('')}
    <text x="${(w+m)/2}" y="${h-4}" text-anchor="middle" font-size="10" fill="#6e6e73">x/t from the ${esc(crackedSurfaceLabel())}</text><text x="4" y="14" font-size="10" fill="#6e6e73">${esc(u.stress)}</text>
    <text x="${m-4}" y="${Y(hi)+3}" text-anchor="end" font-size="9" fill="#6e6e73">${sig7(hi,5)}</text><text x="${m-4}" y="${Y(lo)+3}" text-anchor="end" font-size="9" fill="#6e6e73">${sig7(lo,5)}</text></svg>`;
}
function parseProfilePoints(text){
  return text.split(/\n+/).map(l=>l.trim()).filter(l=>l&&!/^[#a-z]/i.test(l)).map(l=>l.split(/[\s,;\t]+/).filter(Boolean).slice(0,2).map(Number));
}
function bindPrimaryProfile(){
  if($('#profile-open'))$('#profile-open').onclick=()=>{state.profileBuilder={method:'points',x_basis:'x_over_t',text:'',source:'',result:null,error:null};ownerChanged('profile');render();};
  const b=state.profileBuilder;if(!b)return;
  $('#profile-close').onclick=()=>{state.profileBuilder=null;render();};
  $('#profile-method').onchange=e=>{b.method=e.target.value;b.result=null;b.error=null;render();};
  if($('#profile-x-basis'))$('#profile-x-basis').onchange=e=>{b.x_basis=e.target.value;b.result=null;};
  if($('#profile-points'))$('#profile-points').oninput=e=>{b.text=e.target.value;b.result=null;};
  for(const [id,k] of [['#profile-membrane','membrane_stress'],['#profile-bending','bending_stress']])if($(id))$(id).oninput=e=>{b[k]=e.target.value===''?null:Number(e.target.value);b.result=null;};   // 0.99.74
  $('#profile-source').oninput=e=>{b.source=e.target.value;};
  $('#profile-build').onclick=async()=>{
    const i=state.inputs,body=b.method==='lame'?{method:'lame',pressure:i.pressure,inside_radius:i.inside_radius,thickness:i.thickness}:
      b.method==='membrane_bending'?{method:'membrane_bending',membrane_stress:b.membrane_stress,bending_stress:b.bending_stress}:
      {method:'points',points:parseProfilePoints(b.text||''),x_basis:b.x_basis,thickness:i.thickness};
    try{b.result=await api('/api/primary-profile',{method:'POST',body:JSON.stringify(body)});b.error=null;b.notice=null;b.basisPoints=b.method==='points'?b.result.samples.map(s=>[s[0],s[1]]):null;}
    catch(err){b.result=null;b.error=err.message||String(err);}
    render();
  };
  if($('#profile-apply'))$('#profile-apply').onclick=()=>{
    // Full-precision coefficients, so the engine's re-derivation of the recorded basis matches exactly.
    state.inputs.primary_stress=b.result.coefficients.slice();
    state.primaryProfile={method:b.method,...(b.method==='points'?{points:b.basisPoints}:{}),...(b.method==='membrane_bending'?{membrane_stress:b.result.membrane_stress,bending_stress:b.result.bending_stress}:{}),source:b.source||''};
    state.profileBuilder=null;invalidate();render();status('Primary stress σ0–σ4 replaced by the fitted profile; run to update the results');
  };
}
function componentResultCard(){
  const c=state.result?.component;if(!c)return '';
  const u=units(),d=c.display,bf=c.brittle_fracture,t=v=>state.inputs.unit_system==='SI'?(v-32)*5/9:v;
  const l2=bf?.steps.level_2_method_a,fx=(v,d)=>Number(v).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
  return `<div class="card" id="component-card"><div class="card-head"><h2>Component · Annex 2C${bf?' · Part 3':''}</h2><span class="chip amber">NUMERICAL CHECK</span></div><div class="scroll-table"><table class="trace-table"><tbody>
    <tr><td>t<sub>min</sub> / MAWP / σ<sub>max</sub></td><td class="mono">${fx(d.tmin,4)} ${esc(u.length)} · ${fx(d.mawp,2)} ${esc(u.stress)} · ${fx(d.sigma_max,2)} ${esc(u.stress)}</td></tr>
    ${bf?`<tr><td>Screening (3.1.5(h))</td><td>${bf.screening.over_8ksi?'σ<sub>max</sub> &gt; 8 ksi':'σ<sub>max</sub> ≤ 8 ksi'} · t<sub>n</sub> ${bf.screening.thickness_2in?'≥':'&lt;'} 2 in</td></tr>
    <tr><td>Level 1 MAT</td><td class="mono">${bf.steps.level_1.mat==null?'—':fx(t(bf.steps.level_1.mat),1)+' '+esc(u.temperature)} · ${bf.steps.level_1.satisfied?'CET ≥ MAT':'not met'}</td></tr>
    <tr><td>Level 2 Method A</td><td>${l2.applicable?`R<sub>ts</sub> ${fx(l2.rts,4)} · MAT ${fx(t(l2.mat),1)} ${esc(u.temperature)} · ${l2.satisfied?'CET ≥ MAT':'not met'}`:esc(l2.reason||'Not applicable')}</td></tr>
    <tr><td>MAT used</td><td class="mono">${bf.mat==null?'—':fx(t(bf.mat),1)+' '+esc(u.temperature)} · CET ${fx(t(bf.cet),1)} ${esc(u.temperature)}</td></tr>`:''}
  </tbody></table></div>${bf&&bf.notes.length?`<div class="source-note">${bf.notes.map(esc).join('<br>')}</div>`:''}</div>`;
}
function lbbResultCard() {
  const b=state.result?.lbb;if(!b)return '';
  const flaw=b.lbb_flaw,s2=b.steps.step_2,crit=b.leak_area_critical,cmp=b.steps.step_4.comparison,w=x=>x.replaceAll('_',' ');
  return `<div class="card" id="lbb-card"><div class="card-head"><h2>Leak-before-break · 9.5.2</h2><span class="chip amber">NOT CONCLUDED</span></div><div class="scroll-table"><table class="trace-table"><tbody>
    <tr><td>STEP 1 · this assessment</td><td>${esc(w(b.steps.step_1.status))}</td></tr>
    <tr><td>LBB flaw · Eq. 9.21</td><td>c<sub>LBB</sub> = ${fmt(flaw.half_length,4)} ${esc(b.length_unit)} · Lr ${fmt(flaw.lr,4)} · ${esc(w(flaw.fad_status))}</td></tr>
    <tr><td>STEP 2 · critical length</td><td>${s2.critical_half_length!=null?`c<sub>crit</sub> = ${fmt(s2.critical_half_length,4)} ${esc(b.length_unit)}`:esc(w(s2.status))}</td></tr>
    <tr><td>STEP 3 · leak area</td><td>${crit?`${fmt(crit.leak_area,6)} ${esc(b.area_unit)} at c<sub>crit</sub>`:'not determined'} · ${fmt(b.leak_area_lbb_flaw.leak_area,6)} ${esc(b.area_unit)} at c<sub>LBB</sub></td></tr>
    <tr><td>STEP 4 · detectability</td><td>${cmp?`${esc(w(cmp.criterion))} against ${fmt(cmp.detectable_area,6)} ${esc(b.area_unit)}; `:''}leak rate not calculated</td></tr></tbody></table></div><div class="source-note">${b.limitations_not_evaluated.map(esc).join('<br>')}</div></div>`;
}
function crackLengthView() {
  if(outsideReproduction()||state.crackType==='through_wall')return '';
  const infinite=state.crackLength==='infinite',solution=state.example.method==='KCSCLE1'?'KCSCLL1 · Eq. 9B.176':'KCSCLL2 · Eq. 9B.178';
  return `<label for="crack-length" style="margin-top:18px">Crack length</label><select id="crack-length"><option value="finite" ${infinite?'':'selected'}>Finite · semi-elliptical ${esc(state.example.method)}</option><option value="infinite" ${infinite?'selected':''}>Infinite length · ${solution}</option></select>
  <p id="crack-length-note" class="field-help">${infinite?`Long axial crack: deepest point only (shown as the base), G0–G4 from Table 9B.10 (PDF 595–596), reference stress ${state.example.method==='KCSCLE1'?'Eq. 9C.64 with Pm = pRi/t, Pb = p/2 for t/Ri &lt; 1, or Eq. 9C.124 with Table 9C.1 for 1 ≤ t/Ri ≤ 3':'Eq. 9C.64 with Pm/Pb from Eqs. 9C.4/9C.5'}. The half-length c and the A0/A1 coefficient source are not used. An infinite crack does not meet the Level 2 2c limit under its literal reading.`:'Semi-elliptical surface crack with half-length c. Select infinite length for a long axial crack (9B.5.4/9B.5.5).'}</p>`;
}
function pressureMethodView() {
  if(state.example.method!=='KCSCLE1'||state.crackLength==='infinite'||state.crackType==='through_wall')return '';
  const full=state.pressureSif==='equation_9b_187',out=outsideExample(),pb=out?'Pb = −p/2 (9C.50)':'Pb = p/2 (9C.49)';
  const references=full?[['automatic',`Automatic · ${pb}`],['include_bending',`Include pressure bending · ${pb}`]]:[
    ['automatic','Automatic · original example simplification, otherwise include bending'],
    ['include_bending','Include pressure bending · Pb = P/2'],['neglect_small_bending','Neglect small bending · only when Pb/Pm < 1%']];
  // 0.99.5: the outside-surface family has only the full printed Eq. 9B.188 (Table 9B.13, no crack-face pressure); the G0 approximation is Example 9.5's inside-surface simplification.
  const methods=out?[['equation_9b_187','Full Eq. 9B.188 · outside pressure']]:[['example_g0','Example reproduction · G0 approximation'],['equation_9b_187','Full Eq. 9B.187 · inside pressure']];
  return `<label for="pressure-sif" style="margin-top:18px">Pressure stress-intensity method</label><select id="pressure-sif">${methods.map(([v,label])=>`<option value="${v}" ${state.pressureSif===v?'selected':''}>${label}</option>`).join('')}</select>
  <p id="pressure-sif-note" class="field-help">${out?'Full printed Eq. 9B.188 with G0–G4 from automatic Table 9B.13 or manual outside rows; an outside crack has no crack-face pressure. For t/Ri &lt; 1 the paired 9C.85 uses Pb = −p/2 (9C.50) and rectangular net-section Ms; for 1 ≤ t/Ri ≤ 3 the heavy-wall Eq. 9C.124 uses F_ref·p from the external column of Table 9C.2, which requires a/t ≥ 0.2.':full?'Uses G0–G4 and requires both A0 and A1 rows from automatic Table 9B.12 or manual data. Crack-face pressure is already included. For t/Ri &lt; 1 the paired 9C.85 uses Pb = p/2 and rectangular net-section Ms; for 1 ≤ t/Ri ≤ 3 the heavy-wall Eq. 9C.124 uses F_ref·p from Table 9C.2, which requires a/t ≥ 0.2. Select automatic Table 9.3 or supply current manual ξ.':'Preserves the worked-example G0-only approximation and its reference-stress choices. Select full Eq. 9B.187 to use all five influence factors.'}</p>
  <label for="pressure-reference" style="margin-top:18px">Pressure loading for reference stress</label><select id="pressure-reference">${references.map(([v,label])=>`<option value="${v}" ${state.pressureReference===v?'selected':''}>${label}</option>`).join('')}</select>`;
}
function geometryFixed() {return !altCrack()&&(outsideReproduction()||(!state.draft&&state.coefficients.mode==='example'&&state.crackLength!=='infinite'&&state.crackType!=='through_wall'));}
function fadPositions() {return state.crackLength==='infinite'||!!state.bar||!!state.ring||state.nozzle?.loading==='cubic'||state.embedded?.shape==='infinite'||state.circumferential?.shape==='360'||state.sphere?.shape==='360'||(state.plate&&state.plate.shape!=='semi_elliptical')||state.hole?.shape?.startsWith('tc')||(state.arbitrary&&!state.arbitrary.family.endsWith('semi'))?['base']:['base','edge'];}
// ---------------------------------------------------------------- Level 3 Method B material-specific FAD (EDR-C85)
function parseCurvePoints(text){return String(text||'').split('\n').map(l=>l.trim()).filter(Boolean).map(l=>l.split(/[\s,;]+/).slice(0,2).map(Number));}
function fadCurvePayload(){const c=state.fadCurve;
  return {metal:c.metal,modulus:c.modulus,yield_strength:state.inputs.yield_strength,tensile_strength:c.tensile_strength,
    data_type:c.data_type,strain_basis:'total_true',points:parseCurvePoints(c.points_text),source:c.source||''};}
function fromFadCurvePayload(p){return {metal:p.metal,modulus:p.modulus,tensile_strength:p.tensile_strength,data_type:p.data_type||'engineering',
  points_text:(p.points||[]).map(q=>q.join('  ')).join('\n'),source:p.source||''};}
function fadCurveCard(){
  const c=state.fadCurve,u=units(),mat=state.result?.fad?.material_curve;
  return `<div class="card" id="fad-curve-card"><div class="card-head"><h2>FAD curve · Level 3 Method B option</h2><span class="chip ${c?'amber':''}">${c?'MATERIAL CURVE · EQ. 9.19':'GENERAL CURVE · EQ. 9.22'}</span></div><div class="card-body basis-form">
    <p class="plain-note" id="fad-curve-note">The general Eq. 9.22 curve is the default. Method B (9.4.4.1(b)) builds the FAD from the stress–strain curve of the base or weld metal containing the flaw at the assessment temperature — it is excluded for HAZ flaws. The curve's 0.2% offset yield is the assessment yield strength above; engineering data must run from ≤ 0.7·σys up to the tensile strength. Selecting the material curve does not make the result a Level 3 assessment: the 9.4.4.2 sensitivity and uncertainty treatment is not performed and the disposition stays not evaluated.</p>
    <label for="fad-curve-mode">FAD curve</label><select id="fad-curve-mode"><option value="general" ${c?'':'selected'}>General curve · Eq. 9.22 (default)</option><option value="material" ${c?'selected':''}>Material-specific · Method B Eqs. 9.19/9.20</option></select>
    ${c?`<div class="field-grid" style="margin-top:12px">
      <div><label for="fad-curve-metal">Metal containing the flaw</label><select id="fad-curve-metal" data-fadcurve-select="metal"><option value="base" ${c.metal==='base'?'selected':''}>Base metal</option><option value="weld" ${c.metal==='weld'?'selected':''}>Weld metal</option></select></div>
      <div><label for="fad-curve-modulus">Elastic modulus, E (${esc(u.stress)})</label><input id="fad-curve-modulus" data-fadcurve="modulus" type="number" step="any" value="${c.modulus??''}"></div>
      <div><label for="fad-curve-tensile">Tensile strength (${esc(u.stress)})</label><input id="fad-curve-tensile" data-fadcurve="tensile_strength" type="number" step="any" value="${c.tensile_strength??''}"></div>
      <div><label for="fad-curve-datatype">Data type</label><select id="fad-curve-datatype" data-fadcurve-select="data_type"><option value="engineering" ${c.data_type==='engineering'?'selected':''}>Engineering (converted by Eqs. 2E.37/2E.38)</option><option value="true" ${c.data_type==='true'?'selected':''}>True (total true strain, as supplied)</option></select></div>
      <div class="wide"><label for="fad-curve-points">Stress–strain points: strain and stress (${esc(u.stress)}), one pair per line (≥ 7, first at ≤ 0.7·σys, up to the tensile strength)</label><textarea id="fad-curve-points" data-fadcurve="points_text" rows="8" spellcheck="false" placeholder="0.000966  28000&#10;0.001169  32000&#10;…">${esc(c.points_text||'')}</textarea></div>
      <div class="wide"><label for="fad-curve-source">Provenance: material, specification, test report and temperature basis (required)</label><textarea id="fad-curve-source" data-fadcurve="source" maxlength="2000" rows="2">${esc(c.source||'')}</textarea></div>
    </div>`:''}
    ${mat?`<div class="source-note" id="fad-curve-result">Recorded with the last run: ${esc(mat.conversion)}<br>Flow stress ${exact(mat.flow_stress)} ${esc(units().stress)} · material Lr,max ${exact(mat.lr_max_material)} · fingerprint <span class="mono">${esc(mat.fingerprint.slice(0,16))}…</span><br>${esc(mat.cutoff_basis)}</div>`:''}
  </div></div>`;
}
function methodView() {
  const c=state.coefficients,f=state.fad,lookup=currentLookup();
  // 0.99.39 (UI-015): a stored mode the route cannot offer is not left behind a different displayed option
  if(f&&f.interaction_mode==='published_example'&&!publishedXiAvailable())f.interaction_mode='table_9_3';
  // 0.94.0 (W7): in an assessment started from scratch the chosen solution's inputs come first; the guide and Level 3 fold away.
  const guide=state.example?.generic&&state.solutionSelection?.chosen?`<details class="card-details" id="guide-details"><summary>Solution guide · ${esc(state.routeTitle||state.solutionSelection.chosen)} · change the route</summary>${solutionGuideCard()}</details>`:solutionGuideCard();
  const l3=state.example?.generic?`<details class="card-details" id="level3-details"><summary>Level 3 · 9.4.4 (optional)</summary>${level3Card()}</details>`:level3Card();
  return `<div class="trace-cards">${state.example?.generic?'':guide+l3}<div class="card"><div class="card-head"><h2>Stress intensity solution · ${activeMethod()}</h2><span class="chip">${isFwj()?'FILLET-WELD TEE / TOE CRACK':isRng()?'RING-STIFFENED / '+(state.ring.cracks==='both'?'BOTH TOES':'ONE TOE'):isBar()?(state.bar.shape==='bolt'?'BOLT / THREAD ROOT':'ROUND BAR / '+({'360':'360°',straight:'STRAIGHT FRONT',semi_circular:'SEMI-CIRCULAR'})[state.bar.shape]):isNoz()?'NOZZLE CORNER / '+state.nozzle.shell.toUpperCase():isEmb()?'EMBEDDED / '+state.embedded.component.toUpperCase()+' / '+(state.embedded.shape==='infinite'?'INFINITE LENGTH':'ELLIPTICAL'):isPlt()?'FLAT PLATE / '+(state.plate.shape==='through_wall'?'THROUGH-WALL':state.plate.shape==='infinite'?'INFINITE LENGTH':'SEMI-ELLIPTICAL'):isSph()?'SPHERE / '+(state.sphere.shape==='through_wall'?'THROUGH-WALL':state.sphere.surface.toUpperCase()+' SURFACE'):isCirc()?'CIRCUMFERENTIAL / '+state.circumferential.surface.toUpperCase():'LONGITUDINAL / '+(outsideExample()?'OUTSIDE':'INSIDE')}${isEmb()||isNoz()||isBar()||isRng()||isFwj()?'':' SURFACE'}</span></div><div class="card-body basis-form">${isFwj()?`<p class="plain-note" id="fwj-method-note">Fillet-weld tee joint: the weld-toe factors M<sub>km</sub>/M<sub>kb</sub> (Eqs. 9B.251–9B.260, Table 9B.22) multiply the Newman–Raju plate factors. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isRng()?`<p class="plain-note" id="rng-method-note">Ring-stiffened cylinder: M<sub>p</sub> is interpolated from Table 9B.21 at the current Ri/t, Ar/t² and a/t; the fillet-weld effect is included. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isBar()?`<p class="plain-note" id="bar-method-note">Round bar or bolt: closed-form Mm and Mb (${({'360':'Eqs. 9B.229–9B.231',straight:'Eqs. 9B.235–9B.237',semi_circular:'Eqs. 9B.241–9B.245',bolt:'Eqs. 9B.247–9B.249, UNF bolt'})[state.bar.shape]}). The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isNoz()?`<p class="plain-note" id="noz-method-note">Nozzle corner crack: ${state.nozzle.loading==='cubic'?'KNCC2 closed form (Eq. 9B.224) at φ = π/4':'KNCC1 closed form (Eqs. 9B.216–9B.222): Mf, Mb and the crack-size-dependent concentration factor kta'}. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isEmb()?`<p class="plain-note" id="emb-method-note">Embedded crack: ${state.embedded.shape==='infinite'?'G0–G4 at points A and B from Table 9B.4 (Eq. 9B.71)':state.embedded.component==='plate'&&state.embedded.loading!=='polynomial'?'Mm and Mb at points A, B and C from Eqs. 9B.72–9B.89 (bending sign per EDR-A19)':'G0–G4 at points A, B and C from Table 9B.5 (Eq. 9B.90)'}. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isPlt()?`<p class="plain-note" id="plt-method-note">Flat plate: ${state.plate.shape==='through_wall'?'KPTC is closed form (Eqs. 9B.8–9B.11)':state.plate.shape==='infinite'?'G0–G4 from the equation form of Table 9B.2 (Eq. 9B.13)':state.plate.loading==='polynomial'?'G0/G1 from Table 9B.12 at t/Ri = 0 (9B.3.5.2(h)) with G2–G4 from 9B.14.3':'Mm and Mb by Newman–Raju (Eqs. 9B.17–9B.40)'}. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isSph()?`<p class="plain-note" id="sph-method-note">Sphere crack: influence coefficients are interpolated automatically from ${state.sphere.shape==='through_wall'?'Tables 9B.16/9B.17 (G = Σ Aj λ^j)':state.sphere.shape==='360'?'Table 9B.18':state.sphere.surface==='inside'?'Table 9B.19':'Table 9B.20'} at the current geometry. The cylinder A0/A1 coefficients (Tables 9B.12/9B.13) do not apply.</p>`:isCirc()?`<p class="plain-note" id="circ-method-note">Circumferential surface crack: G0–G6 are interpolated automatically from Table ${state.circumferential.shape==='360'?'9B.11':state.circumferential.surface==='inside'?'9B.14':'9B.15'} at the current t/Ri, a/t${state.circumferential.shape==='360'?'':' and a/c'}. Implemented bounds: 0 &lt; a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1, t/Ri ≤ 3; printed “&gt;360°” entries and the reference-stress R<sub>i</sub>/t limits are refused. The cylinder A0/A1 coefficients do not apply.</p>`:`<p class="plain-note">Table ${esc(state.example.coefficient_table)} · ${esc(state.example.surface)} surface. ${outsideExample()?'Manual rows must be for this original report geometry; geometry changes are blocked pending coordinate/domain verification. ':''}Implemented bounds: 0 &lt; a/t ≤ 0.8, 0.03125 ≤ a/c ≤ 1, 0 &lt; t/Ri ≤ 3. Choose automatic lookup or supply interpolated A0j and A1j values for the current geometry, in order j = 0…6. These are dimensionless polynomial coefficients, not the five Gi influence factors. G0/G1 at the edge use the first term; at the base they use the sum of all seven terms.</p>`}<label for="coefficient-mode">Coefficient source${isFwj()?' (not used: KFWSCE1 is closed form)':isRng()?' (not used: Table 9B.21 is automatic)':isBar()?' (not used: bar and bolt solutions are closed form)':isNoz()?' (not used: nozzle solutions are closed form)':isEmb()?' (not used: embedded-crack solutions are automatic)':isPlt()?' (not used: plate solutions are automatic)':isSph()?' (not used: sphere tables are automatic)':isCirc()?' (not used: circumferential tables are automatic)':state.crackLength==='infinite'?' (not used for an infinite-length crack)':state.crackType==='through_wall'?' (not used for a through-wall crack)':''}</label><select id="coefficient-mode">${state.example?.generic?'':`<option value="example" ${c.mode==='example'?'selected':''}>Published example · fixed geometry</option>`}<option value="table_9b" ${c.mode==='table_9b'?'selected':''}>Automatic Table ${esc(state.example.coefficient_table)} · provisional source</option><option value="manual" ${c.mode==='manual'?'selected':''}>Manual A0 / A1 · current geometry</option></select>${state.coefficientsKept?`<p class="field-help" id="coefficients-kept">Manual A0/A1 rows entered before the switch to the automatic Table 9B.12 coefficients are kept. <button type="button" class="link-button" id="coefficients-restore">Restore the manual rows</button></p>`:''}${geometryComponentView()}${isFwj()?fwjOptionsView():isRng()?ringOptionsView():isBar()?barOptionsView():isNoz()?nozzleOptionsView():isEmb()?embeddedOptionsView():isArb()?arbOptionsView():isHole()?holeOptionsView():isPlt()?plateOptionsView():isSph()?sphereOptionsView():orientationView()}${altCrack()?'':crackTypeView()+crackLengthView()+pressureMethodView()}<p class="plain-note mono">Current ratios: ${esc(ratioText(ratios()))}</p>${c.mode==='manual'?`<div class="scroll-table"><table class="coefficient-table"><thead><tr><th>Vector</th>${Array.from({length:7},(_,j)=>`<th>j = ${j}</th>`).join('')}</tr></thead><tbody>${['a0',...(needsA1(requestPayload(),state.example)?['a1']:[])].map(vector=>`<tr><th>${vector.toUpperCase()}</th>${Array.from({length:7},(_,j)=>`<td><input type="number" step="any" required aria-label="${vector.toUpperCase()} coefficient ${j}" data-vector="${vector}" data-index="${j}" value="${esc(c[vector]?.[j]??'')}"></td>`).join('')}</tr>`).join('')}</tbody></table></div><div class="coefficient-paste"><label for="paste-vector">Paste a row from your worksheet</label><div class="method-actions"><select id="paste-vector"><option value="a0">A0 row</option>${needsA1(requestPayload(),state.example)?'<option value="a1">A1 row</option>':''}</select><input id="paste-values" aria-label="Seven coefficient values" placeholder="Seven values, separated by spaces or commas"><button id="paste-coefficients" class="button">Apply row</button></div></div><div class="field-grid" style="margin-top:20px"><div><label for="coefficient-author">Entered by</label><input id="coefficient-author" maxlength="2000" value="${esc(c.entered_by)}" required></div><div><label for="coefficient-source">Source / table / calculation reference</label><input id="coefficient-source" maxlength="2000" value="${esc(c.source)}" required></div></div><p class="plain-note mono">Bound surface: ${esc(c.surface||'inside')} · ratios: ${esc(ratioText(c.geometry))}</p><div class="method-actions"><button id="bind-geometry" class="button primary">Bind coefficients to current geometry</button>${state.example?.generic?'':'<button id="copy-coefficients" class="button">Copy this example’s coefficients</button>'}</div><p class="field-help">Binding records your review for this geometry. For inside-surface templates, changing any ratio requires new coefficients or confirmation from their source. Outside report templates retain their original geometry. Copying example values is available only when all three ratios match that example. Negative A terms are valid; derived endpoint G0/G1 must be positive.</p>`:`<p class="plain-note">${altCrack()?'Automatic coefficient lookups for the selected geometry are recorded with the run (calculation record).':c.mode==='table_9b'?'Automatic rows follow the current geometry. Source publication status, trilinear interpolation and fraction axes remain under review. Outside cases keep their original geometry and stress restrictions. Published ξ is unavailable with this coefficient mode; select automatic Table 9.3 or reviewed manual ξ.':esc(state.example.coefficient_source)}</p>${coefficientLookupView()}`}</div></div><div class="card"><div class="card-head"><h2>Current-input FAD calculation</h2><label class="inline-check"><input id="fad-enabled" type="checkbox" ${f?'checked':''}> Enabled</label></div>${f?`<div class="card-body basis-form"><div class="field-grid">${fadPositions().map(pos=>`<div><label for="${pos}-constraint">${isFwj()?(pos==='base'?'Deepest-point (source B)':'Surface-point (source A)'):isRng()?'Crack-front (360°)':isBar()?'Deepest-point':isNoz()?(pos==='base'?'Bisector (φ = π/4)':'Wall-surface (φ = 0, π/2)'):isEmb()?(pos==='base'?'Governing tip (A or B)':'Crack-end (C)'):isPlt()?(state.plate.shape==='through_wall'?'Crack-tip':pos==='base'?'Deepest-point':'Surface-point'):isSph()?(state.sphere.shape==='through_wall'?(pos==='base'?'Inside-surface':'Outside-surface'):(pos==='base'?'Deepest-point':'Surface-point')):isCirc()?(pos==='base'?'Deepest-point':'Surface-tip'):state.crackType==='through_wall'?(pos==='base'?'Inside-surface':'Outside-surface'):pos==='base'?(state.crackLength==='infinite'?'Deepest-point':'Base'):'Edge'} crack-tip condition</label><select id="${pos}-constraint"><option value="plane_strain" ${f[pos+'_constraint']==='plane_strain'?'selected':''}>Plane strain · 1/(6π)</option><option value="plane_stress" ${f[pos+'_constraint']==='plane_stress'?'selected':''}>Plane stress · 1/(2π)</option></select></div>`).join('')}<div><label for="lr-max-basis">Lr cut-off basis (STEP 12.1, Figure 9.19 note 2)</label><select id="lr-max-basis">${[['entered','Entered value (conservative ≤ 1)'],['yield_plateau','Yield-point plateau · 1.00'],['a508','ASTM A508 · 1.15'],['c_mn','C-Mn steels · 1.25'],['austenitic','Austenitic stainless · 1.80'],['flow_stress','Flow stress σf/σys from the tensile strength'],['unknown','Strain hardening unknown · 1.00']].map(([v,l])=>`<option value="${v}" ${(f.lr_max_basis||'entered')===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div><div><label for="lr-max">Entered Lr cut-off (0 &lt; Lr,max ≤ 1)</label><input id="lr-max" type="number" step="any" min="0.000001" max="1" value="${esc(f.lr_max)}" ${(f.lr_max_basis||'entered')==='entered'?'':'disabled'}></div><div><label for="fad-curve-choice">FAD curve (Figure 9.19)</label><select id="fad-curve-choice"><option value="eq_9_22" ${(f.curve||'eq_9_22')==='eq_9_22'?'selected':''}>Eq. 9.22 (general)</option><option value="eq_9_23" ${f.curve==='eq_9_23'?'selected':''} ${eq923Block(f)?`disabled title="${esc(eq923Block(f))}"`:''}>Eq. 9.23 · only with Lr,max = 1.0 (note 4)</option></select>${f.curve==='eq_9_23'&&eq923Block(f)?`<p class="field-help warn" id="eq923-conflict">${esc(eq923Block(f))} <button type="button" class="link-button" id="eq923-to-922">Use Eq. 9.22</button></p>`:''}</div>${redundancyFields(f)}${(f.lr_max_basis||'entered')==='flow_stress'?`<div><label for="tensile-strength">Tensile strength at assessment temperature, σuts (${esc(units().stress)})</label><input id="tensile-strength" type="number" step="any" min="0" value="${esc(f.tensile_strength??'')}"></div>`:''}${(f.lr_max_basis||'entered')==='entered'||f.lr_max_basis==='unknown'?'':`<div class="wide"><label for="cutoff-source">Cut-off basis evidence (material class or tensile data)</label><input id="cutoff-source" type="text" maxlength="2000" value="${esc(f.cutoff_source||'')}"></div>`}<div><label for="interaction-mode">Table 9.3 interaction factor ξ</label><select id="interaction-mode">${!publishedXiAvailable()?'':`<option value="published_example" ${f.interaction_mode==='published_example'?'selected':''}>Published example lookup</option>`}<option value="table_9_3" ${f.interaction_mode==='table_9_3'?'selected':''}>Automatic Table 9.3 · provisional source</option><option value="manual" ${f.interaction_mode==='manual'?'selected':''}>Manual ξ at base and edge</option></select></div></div><p class="plain-note">The engine calculates effective flaw dimensions, Φ0, KJ, X, Φ and Kr. Published ξ is available only for unchanged example loading and crack-tip conditions. With zero combined secondary/residual driving force, no lookup is needed. Automatic Table 9.3 uses bilinear interpolation in the 2021 table. Its zero-primary branch sets Φ = Φ0 without a table lookup; other modes retain their original behavior. A blank source cell leaves the result incomplete rather than inferring a value.</p>${f.interaction_mode==='manual'?`<p class="plain-note">Run once to calculate Lr and X, then enter the matching ξ values and their sources. Apply each value to bind it to the displayed lookup coordinates, then run again.</p><div class="field-grid">${fadPositions().map(pos=>{const entry=f[pos],point=lookup?.points.find(p=>p.position===pos);return `<div class="interaction-editor"><h3>${pos==='base'?'Base':'Edge'} interaction</h3><p class="plain-note mono">${point?`Lr = ${fmt(lookup.lr,8)}<br>X = ${point.x===null?'undefined':fmt(point.x,8)}`:'Run current inputs for lookup coordinates.'}</p><label for="xi-${pos}">ξ (dimensionless)</label><input id="xi-${pos}" data-xi="${pos}" type="number" step="any" min="0" value="${esc(entry?.xi??'')}"><label for="xi-source-${pos}" style="margin-top:14px">Lookup source</label><input id="xi-source-${pos}" data-xi-source="${pos}" maxlength="2000" value="${esc(entry?.source||'')}"><p class="field-help">${entry?.bound_lr!=null?`Bound Lr ${fmt(entry.bound_lr,8)}, X ${fmt(entry.bound_x,8)}`:'No lookup binding recorded.'}</p><button type="button" class="button" data-bind-xi="${pos}" style="margin-top:14px">Apply ξ to current Lr / X</button></div>`;}).join('')}</div>`:''}<p class="source-note">A point inside the numerical envelope does not establish fitness for service. Code applicability, flaw characterization, material selection and independent engineering review remain separate requirements.</p></div>`:'<div class="empty-result">Only stress intensity and reference-stress calculations will run.</div>'}</div>${state.example?.generic?`<details class="card-details" id="fad-curve-details"><summary>FAD curve · Level 3 Method B option (optional)</summary>${fadCurveCard()}</details>`:fadCurveCard()}${lbbOptionsView()}${interactionTrace()}${state.example?.generic?guide+l3:''}</div>`;
}
function coefficientLookupView() {
  const provider=state.result?.coefficient_provenance,lookup=provider?.lookup;
  if(!lookup)return '';
  return `<details id="coefficient-lookup"><summary>Recorded automatic coefficient lookup · ${esc(lookup.table)} · ${lookup.corners.length} corner(s)</summary><p class="plain-note">${esc(lookup.interpolation)}<br>${esc(lookup.axis_convention)}</p><p class="plain-note mono coefficient-lookup-meta">Dataset: ${esc(lookup.dataset_id)}<br>SHA-256: ${esc(lookup.dataset_sha256)}<br>Source status: ${esc(lookup.source.publication_status)}<br>Snapped axes: ${esc(lookup.snapped_axes.join(', ')||'None')}</p><div class="scroll-table"><table class="coefficient-lookup-table"><thead><tr><th>j</th><th>A0</th><th>A1</th></tr></thead><tbody>${provider.a0.map((v,j)=>`<tr><td>${j}</td><td>${fmt(v,9)}</td><td>${fmt(provider.a1[j],9)}</td></tr>`).join('')}</tbody></table></div><div class="scroll-table"><table class="coefficient-lookup-table"><thead><tr><th>PDF page</th><th>t/Ri</th><th>a/c</th><th>a/t</th><th>Weight</th></tr></thead><tbody>${lookup.corners.map(c=>`<tr><td>${c.pdf_page}</td>${c.ratios.map(v=>`<td>${fmt(v,9)}</td>`).join('')}<td>${fmt(c.weight,9)}</td></tr>`).join('')}</tbody></table></div><p class="field-help">Full corner coefficients, exact coordinates, weights and source hashes are retained in JSON and saved reports. Overall applicability remains open.</p></details>`;
}
function interactionTrace() {
  const f=state.result?.fad;if(!f)return '';
  const value=(v,d=6)=>v===null?'—':fmt(v,d);
  return `<div id="interaction-trace" class="card"><div class="card-head"><h2>Interaction and FAD trace</h2><span class="chip amber">${esc(f.status.replaceAll('_',' ').toUpperCase())}</span></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>Effective length</th><th>Φ0</th><th>KJ (${esc(state.result.sif_unit)})</th><th>X</th><th>ξ</th><th>Φ</th><th>Kr</th></tr></thead><tbody>${f.points.map(p=>`<tr><td>${p.position}<small class="muted"> · ${esc(p.constraint.replace('_',' '))}</small></td><td>${value(p.effective_length)} ${p.length_unit}</td><td>${value(p.phi0)}</td><td>${value(p.kj)}</td><td>${value(p.x)}</td><td>${value(p.xi)}</td><td>${value(p.phi)}</td><td>${value(p.kr)}</td></tr>`).join('')}</tbody></table></div><div class="source-note">Lr = ${fmt(f.lr,6)} · Lr,max = ${f.lr_max} · Kr boundary = ${value(f.kr_limit)}${f.governing_position?' · governing point: '+f.governing_position:''}<br>${f.points.map(p=>`${p.position}: ${esc(p.missing||p.xi_source||'')}`).join('<br>')}</div></div>`;
}
function bindMethod() {
  const curveMode=$('#fad-curve-mode');
  if(curveMode&&curveMode.onchange===null)curveMode.onchange=()=>{
    state.fadCurve=curveMode.value==='material'?(state.fadCurve||{metal:'base',modulus:null,tensile_strength:null,data_type:'engineering',points_text:'',source:''}):null;
    invalidate();render();
  };
  document.querySelectorAll('[data-fadcurve]').forEach(el=>el.oninput=()=>{
    state.fadCurve[el.dataset.fadcurve]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;invalidate();
  });
  document.querySelectorAll('[data-fadcurve-select]').forEach(el=>el.onchange=()=>{state.fadCurve[el.dataset.fadcurveSelect]=el.value;invalidate();});
  if($('#fwj-use-general'))$('#fwj-use-general').onclick=()=>{
    const junction=$('#fwj-general-junction').value,sel=$('#component-geometry');
    state.teeJunction={junction,weld_description:'',stress_basis:'',stiffness_note:null};
    sel.value={flat_plate:'plate',longitudinal_cylinder:'cylinder',circumferential_cylinder:'cylinder',sphere:'sphere'}[junction];
    sel.dispatchEvent(new Event('change'));
    if(junction==='circumferential_cylinder'&&$('#crack-orientation')){$('#crack-orientation').value='circumferential';$('#crack-orientation').dispatchEvent(new Event('change'));}
  };
  if($('#tee-junction-junction'))$('#tee-junction-junction').onchange=e=>{state.teeJunction.junction=e.target.value;invalidate();};
  for(const [id,key] of [['tee-junction-weld','weld_description'],['tee-junction-stress','stress_basis'],['tee-junction-stiffness','stiffness_note']])if($('#'+id))$('#'+id).oninput=e=>{state.teeJunction[key]=e.target.value===''&&key==='stiffness_note'?null:e.target.value;invalidate();};
  if($('#tee-junction-remove'))$('#tee-junction-remove').onclick=()=>{state.teeJunction=null;invalidate();render();};
  if($('#component-geometry'))$('#component-geometry').onchange=e=>{
    const d=state.applicability.declarations,set=(k,v)=>{if(d[k]&&d[k]!=='unknown')d[k]=v;};
    if(e.target.value!=='plate')state.plate=null;
    if(e.target.value!=='hole')state.hole=null;
    if(e.target.value!=='arbitrary')state.arbitrary=null;
    if(e.target.value!=='embedded')state.embedded=null;
    if(e.target.value!=='nozzle')state.nozzle=null;
    if(e.target.value!=='bar')state.bar=null;
    if(e.target.value!=='ring')state.ring=null;
    if(e.target.value!=='fillet')state.fillet=null;
    if(e.target.value==='fillet')state.teeJunction=null;
    if(e.target.value==='fillet'){
      const i=state.inputs;
      state.fillet={half_width:null,weld_toe_radius:Math.round(i.thickness*0.03*1e6)/1e6,weld_angle_degrees:45,attachment_length:i.thickness,
        membrane_stress:0,bending_stress:0,crack_face_pressure:0,restraint:'pin_jointed',stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.remainingLife=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(fwjDeclarations()))set(k,v);
    }else if(e.target.value==='ring'){
      const i=state.inputs;
      state.ring={cracks:'one',ring_area:4*i.thickness**2,stress_id:0,stress_od:0,stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.remainingLife=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(ringDeclarations()))set(k,v);
    }else if(e.target.value==='bar'){
      state.bar={shape:'straight',loading:'stress',membrane_stress:0,bending_stress:0,axial_force:0,bending_moment:0,stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.remainingLife=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(barDeclarations()))set(k,v);
    }else if(e.target.value==='nozzle'){
      const i=state.inputs;
      state.nozzle={shell:'cylinder',loading:'membrane',nozzle_thickness:i.thickness,nozzle_diameter:i.inside_radius/2,nominal_stress:0,scf:1,stress:[0,0,0,0],crack_face_pressure:0,reference_membrane_stress:null,stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.remainingLife=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(nozzleDeclarations()))set(k,v);
    }else if(e.target.value==='embedded'){
      const i=state.inputs;
      state.embedded={component:'plate',orientation:'longitudinal',shape:'elliptical',loading:'membrane_bending',d1:i.thickness/2,half_width:null,membrane_stress:0,bending_stress:0,stress:[0,0,0,0,0],crack_face_pressure:0,stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.remainingLife=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(embeddedDeclarations()))set(k,v);
    }else if(e.target.value==='arbitrary'){
      state.arbitrary={family:'cyl_long_semi',surface:state.example?.surface==='outside'?'outside':'inside',stress_points:[[0,0],[0.25,0],[0.5,0],[0.75,0],[1,0]],plate_coefficients:'table_9b_12',half_width:null,restraint:'pin_jointed',stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;state.crackType='surface';state.crackLength='finite';
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      for(const [k,v] of Object.entries(arbDeclarations()))set(k,v);
    }else if(e.target.value==='hole'){
      state.hole={shape:'sc2',cracks:'two',hole_radius:null,half_width:null,biaxiality:0,membrane_stress:0,bending_stress:0,crack_face_pressure:0,stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      set('component','plate_with_hole');for(const [k,v] of Object.entries(holeDeclarations()))set(k,v);
    }else if(e.target.value==='plate'){
      state.plate={shape:'semi_elliptical',loading:'membrane_bending',half_width:null,membrane_stress:0,bending_stress:0,stress:[0,0,0,0,0],crack_face_pressure:0,restraint:'pin_jointed',stress_source:''};
      state.circumferential=null;state.sphere=null;
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      set('component','plate');for(const [k,v] of Object.entries(plateDeclarations()))set(k,v);
    }else if(e.target.value==='sphere'){
      state.sphere={shape:'semi_elliptical',surface:state.example.surface==='outside'?'outside':'inside',loading:'pressure',stress:[0,0,0,0,0],membrane_stress:0,bending_stress:0,stress_source:''};
      state.circumferential=null;
      // Cylinder-only options are reset rather than submitted unused.
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      set('component','sphere');for(const [k,v] of Object.entries(sphereDeclarations()))set(k,v);
    }else{
      state.sphere=null;set('component','cylinder');set('orientation','longitudinal');set('crack_surface',state.example.surface);set('crack_shape','semi_elliptical');
    }
    invalidate();render();loadFlawFigure(0);
  };
  document.querySelectorAll('[data-fwj-select]').forEach(el=>el.onchange=()=>{state.fillet[el.dataset.fwjSelect]=el.value;invalidate();render();});
  document.querySelectorAll('[data-fwj]').forEach(el=>el.oninput=()=>{state.fillet[el.dataset.fwj]=el.value===''?null:Number(el.value);invalidate();if(['half_width','weld_toe_radius'].includes(el.dataset.fwj))loadFlawFigure(250);});
  document.querySelectorAll('[data-fwj-text]').forEach(el=>el.oninput=()=>{state.fillet[el.dataset.fwjText]=el.value;invalidate();});
  document.querySelectorAll('[data-rng-select]').forEach(el=>el.onchange=()=>{
    state.ring[el.dataset.rngSelect]=el.value;invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-rng]').forEach(el=>el.oninput=()=>{state.ring[el.dataset.rng]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-rng-text]').forEach(el=>el.oninput=()=>{state.ring[el.dataset.rngText]=el.value;invalidate();});
  document.querySelectorAll('[data-bar-select]').forEach(el=>el.onchange=()=>{
    const c=state.bar,k=el.dataset.barSelect;c[k]=el.value;
    if(k==='loading'){if(c.loading==='force_moment'){c.membrane_stress=0;c.bending_stress=0;}else{c.axial_force=0;c.bending_moment=0;}}
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(barDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-bar]').forEach(el=>el.oninput=()=>{state.bar[el.dataset.bar]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-bar-text]').forEach(el=>el.oninput=()=>{state.bar[el.dataset.barText]=el.value;invalidate();});
  document.querySelectorAll('[data-noz-select]').forEach(el=>el.onchange=()=>{
    const c=state.nozzle,k=el.dataset.nozSelect;c[k]=el.value;
    if(k==='loading'){if(c.loading==='cubic'){c.nominal_stress=0;c.scf=1;}else c.stress=[0,0,0,0];}
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-noz]').forEach(el=>el.oninput=()=>{state.nozzle[el.dataset.noz]=el.value===''?null:Number(el.value);invalidate();if(['nozzle_thickness','nozzle_diameter'].includes(el.dataset.noz))loadFlawFigure(250);});
  document.querySelectorAll('[data-noz-stress]').forEach(el=>el.oninput=()=>{state.nozzle.stress[Number(el.dataset.nozStress)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-noz-text]').forEach(el=>el.oninput=()=>{state.nozzle[el.dataset.nozText]=el.value;invalidate();});
  document.querySelectorAll('[data-emb-select]').forEach(el=>el.onchange=()=>{
    const c=state.embedded,k=el.dataset.embSelect;c[k]=el.value;
    if(c.shape==='infinite'||c.component!=='plate'){if(c.shape==='infinite'||c.loading!=='polynomial')c.loading='polynomial';c.half_width=null;}
    if(c.loading==='polynomial'){c.membrane_stress=0;c.bending_stress=0;}
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(embeddedDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-emb]').forEach(el=>el.oninput=()=>{state.embedded[el.dataset.emb]=el.value===''?null:Number(el.value);invalidate();if(el.dataset.emb==='d1')loadFlawFigure(250);});
  document.querySelectorAll('[data-emb-stress]').forEach(el=>el.oninput=()=>{state.embedded.stress[Number(el.dataset.embStress)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-emb-text]').forEach(el=>el.oninput=()=>{state.embedded[el.dataset.embText]=el.value;invalidate();});
  document.querySelectorAll('[data-arb-select]').forEach(el=>el.onchange=()=>{
    const c=state.arbitrary,k=el.dataset.arbSelect;c[k]=el.value;
    if(k==='family'){if(c.family.startsWith('plate'))c.surface='inside';if(c.family!=='plate_semi'){c.plate_coefficients='table_9b_12';c.half_width=null;c.restraint='pin_jointed';}}
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(arbDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-arb]').forEach(el=>el.oninput=()=>{state.arbitrary[el.dataset.arb]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-arb-row]').forEach(el=>el.oninput=()=>{state.arbitrary.stress_points[Number(el.dataset.arbRow)][Number(el.dataset.arbCol)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-arb-remove]').forEach(b=>b.onclick=()=>{state.arbitrary.stress_points.splice(Number(b.dataset.arbRemove),1);invalidate();render();});
  if($('#arb-add'))$('#arb-add').onclick=()=>{state.arbitrary.stress_points.push([null,null]);invalidate();render();};
  document.querySelectorAll('[data-arb-text]').forEach(el=>el.oninput=()=>{state.arbitrary[el.dataset.arbText]=el.value;invalidate();});
  document.querySelectorAll('[data-hol-select]').forEach(el=>el.onchange=()=>{
    const c=state.hole,k=el.dataset.holSelect;c[k]=el.value;
    if(k==='shape'){if(c.shape==='tc1')c.cracks='one';else if(c.shape==='tc2')c.cracks='two';if(c.shape.startsWith('tc'))c.half_width=null;else c.biaxiality=0;if(c.shape==='sc1')c.bending_stress=0;}
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(holeDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-hol]').forEach(el=>el.oninput=()=>{state.hole[el.dataset.hol]=el.value===''?null:Number(el.value);invalidate();if(el.dataset.hol==='hole_radius')loadFlawFigure(250);});
  document.querySelectorAll('[data-hol-text]').forEach(el=>el.oninput=()=>{state.hole[el.dataset.holText]=el.value;invalidate();});
  document.querySelectorAll('[data-plt-select]').forEach(el=>el.onchange=()=>{
    const c=state.plate,k=el.dataset.pltSelect;c[k]=el.value;
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(plateDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-plt]').forEach(el=>el.oninput=()=>{state.plate[el.dataset.plt]=el.value===''?null:Number(el.value);invalidate();if(el.dataset.plt==='half_width')loadFlawFigure(250);});
  document.querySelectorAll('[data-plt-stress]').forEach(el=>el.oninput=()=>{state.plate.stress[Number(el.dataset.pltStress)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-plt-text]').forEach(el=>el.oninput=()=>{state.plate[el.dataset.pltText]=el.value;invalidate();});
  document.querySelectorAll('[data-sph-select]').forEach(el=>el.onchange=()=>{
    const c=state.sphere,k=el.dataset.sphSelect;c[k]=el.value;
    if(k==='shape'){if(c.shape==='through_wall'&&c.loading==='polynomial')c.loading='membrane_bending';if(c.shape!=='through_wall'&&c.loading==='membrane_bending')c.loading='polynomial';}
    const d=state.applicability.declarations;for(const [key,v] of Object.entries(sphereDeclarations()))if(d[key]&&d[key]!=='unknown')d[key]=v;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-sph]').forEach(el=>el.oninput=()=>{const k=el.dataset.sph;state.sphere[k]=el.value===''?null:Number(el.value);if(k==='membrane_stress'||k==='bending_stress')delete state.sphere.linear_stress;invalidate();});
  document.querySelectorAll('[data-sph-stress]').forEach(el=>el.oninput=()=>{state.sphere.stress[Number(el.dataset.sphStress)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-sph-text]').forEach(el=>el.oninput=()=>{state.sphere[el.dataset.sphText]=el.value;invalidate();});
  if($('#crack-orientation'))$('#crack-orientation').onchange=e=>{
    const d=state.applicability.declarations,set=(k,v)=>{if(d[k]&&d[k]!=='unknown')d[k]=v;};
    if(e.target.value==='circumferential'){
      state.circumferential={shape:'semi_elliptical',surface:state.example.surface==='outside'?'outside':'inside',loading:'pressure',axial_force:0,moment:0,moment_x:0,moment_y:0,axial_stress:[0,0,0,0,0],polynomial_includes_axial:true,stress_source:''};
      // Longitudinal-only options are reset rather than submitted unused.
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.lbbOptions=null;state.primaryProfile=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.fad&&state.fad.interaction_mode==='published_example')state.fad.interaction_mode='table_9_3';
      set('orientation','circumferential');set('crack_surface',state.circumferential.surface);set('crack_shape','semi_elliptical');
    }else{
      state.circumferential=null;set('orientation','longitudinal');set('crack_surface',state.example.surface);set('crack_shape','semi_elliptical');
    }
    invalidate();render();loadFlawFigure(0);
  };
  document.querySelectorAll('[data-circ-select]').forEach(el=>el.onchange=()=>{
    const c=state.circumferential,k=el.dataset.circSelect,d=state.applicability.declarations;c[k]=el.value;
    if(k==='shape'&&d.crack_shape&&d.crack_shape!=='unknown')d.crack_shape=el.value==='360'?'full_circumference':el.value==='through_wall'?'through_wall':'semi_elliptical';
    if(k==='shape'&&d.crack_surface&&d.crack_surface!=='unknown')d.crack_surface=el.value==='through_wall'?'through_wall':c.surface;
    if(k==='surface'&&d.crack_surface&&d.crack_surface!=='unknown')d.crack_surface=el.value;
    invalidate();render();loadFlawFigure(0);
  });
  document.querySelectorAll('[data-circ]').forEach(el=>el.oninput=()=>{state.circumferential[el.dataset.circ]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-circ-stress]').forEach(el=>el.oninput=()=>{state.circumferential.axial_stress[Number(el.dataset.circStress)]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-circ-text]').forEach(el=>el.oninput=()=>{state.circumferential[el.dataset.circText]=el.value;invalidate();});
  if($('#cc-opt-includes'))$('#cc-opt-includes').onchange=e=>{state.circumferential.polynomial_includes_axial=e.target.checked;invalidate();};
  if($('#crack-type'))$('#crack-type').onchange=e=>{
    state.crackType=e.target.value;
    if(state.crackType==='through_wall'){
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';state.crackLength='finite';state.lbbOptions=null;
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      for(const [k,v] of [['crack_surface','through_wall'],['crack_shape','through_wall']])if(state.applicability.declarations[k]&&state.applicability.declarations[k]!=='unknown')state.applicability.declarations[k]=v;
    }else{
      if(state.applicability.declarations.crack_surface==='through_wall')state.applicability.declarations.crack_surface=state.example.surface;
      if(state.applicability.declarations.crack_shape==='through_wall')state.applicability.declarations.crack_shape='semi_elliptical';
    }
    invalidate();render();
  };
  if($('#use-ct'))$('#use-ct').onclick=()=>{state.inputs.half_length=recategorizedHalfLength();invalidate();render();status('Recategorized through-wall half-length applied to c (Eq. 9.10)');};
  if($('#lbb-enabled'))$('#lbb-enabled').onchange=e=>{state.lbbOptions=e.target.checked?{modulus:typicalModulus(state.inputs.unit_system),use_plasticity:true,detectable_area:null,detectable_area_source:''}:null;if(e.target.checked&&state.fad)state.fad.interaction_mode='table_9_3';invalidate();render();};
  document.querySelectorAll('[data-lbb-opt]').forEach(el=>el.oninput=()=>{const k=el.dataset.lbbOpt;state.lbbOptions[k]=el.type==='number'?(el.value===''?null:Number(el.value)):el.value;invalidate();});
  document.querySelectorAll('[data-lbb-lim]').forEach(el=>el.onchange=()=>{const k=el.dataset.lbbLim;state.lbbOptions.limitations=state.lbbOptions.limitations||{};if(el.value==='unknown')delete state.lbbOptions.limitations[k];else state.lbbOptions.limitations[k]=el.value;if(!Object.keys(state.lbbOptions.limitations).length)delete state.lbbOptions.limitations;invalidate();});
  if($('#lbb-opt-use_plasticity'))$('#lbb-opt-use_plasticity').onchange=e=>{state.lbbOptions.use_plasticity=e.target.checked;invalidate();};
  if($('#crack-length'))$('#crack-length').onchange=e=>{
    state.crackLength=e.target.value;
    if(state.crackLength==='infinite'){
      // Settings that belong to the semi-elliptical solution are reset rather than submitted unused.
      if(state.coefficients.mode==='manual')state.coefficients={mode:'example'};
      state.pressureSif='example_g0';
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.applicability.declarations.crack_shape==='semi_elliptical')state.applicability.declarations.crack_shape='infinite_length';
    }else if(state.applicability.declarations.crack_shape==='infinite_length')state.applicability.declarations.crack_shape='semi_elliptical';
    invalidate();render();
  };
  if($('#pressure-sif'))$('#pressure-sif').onchange=e=>{
    state.pressureSif=e.target.value;state.pressureSifAuto=false;
    if(state.pressureSif==='equation_9b_187'){
      if(state.pressureReference==='neglect_small_bending')state.pressureReference='automatic';
      if(state.coefficients.mode==='manual'&&!state.coefficients.a1)state.coefficients.a1=Array(7).fill(null);
    }else if(state.coefficients.mode==='manual'&&!needsA1(requestPayload(),state.example)){
      // G0 mode on KCSCLE1 hides the A1 row; do not submit a hidden row.
      state.coefficients.a1=null;
    }
    invalidate();render();
  };
  if($('#pressure-reference'))$('#pressure-reference').onchange=e=>{state.pressureReference=e.target.value;invalidate();render();};
  $('#coefficient-mode').onchange=e=>{
    if(e.target.value==='manual'&&state.coefficientsKept){state.coefficients=state.coefficientsKept;state.coefficientsKept=null;invalidate();render();return;}   // 0.99.77: rows kept by the F2-5c switch come back
    state.coefficients=e.target.value!=='manual'?{mode:e.target.value}:{mode:'manual',method:state.example.method,surface:state.example.surface,a0:Array(7).fill(null),a1:needsA1(requestPayload(),state.example)?Array(7).fill(null):null,geometry:ratios(),source:'',entered_by:state.basis.author||''};
    invalidate();render();
  };
  document.querySelectorAll('[data-vector]').forEach(el=>el.oninput=()=>{state.coefficients[el.dataset.vector][Number(el.dataset.index)]=el.value===''?null:Number(el.value);invalidate();});
  if($('#coefficient-source')){
    $('#paste-coefficients').onclick=()=>{
      const tokens=$('#paste-values').value.trim().replace(/^\[/,'').replace(/\]$/,'').split(/[\s,;]+/).filter(Boolean);
      const numbers=tokens.map(Number);
      if(numbers.length!==7||numbers.some(v=>!Number.isFinite(v))){showError(new Error('Paste exactly seven finite numbers in j = 0…6 order.'));return;}
      state.coefficients[$('#paste-vector').value]=numbers;invalidate();render();status('Coefficient row applied · check its source and geometry binding');
    };
    $('#coefficient-source').oninput=e=>{state.coefficients.source=e.target.value;invalidate();};
    $('#coefficient-author').oninput=e=>{state.coefficients.entered_by=e.target.value;invalidate();};
    $('#bind-geometry').onclick=()=>{
      const g=ratios();if(Object.values(g).some(v=>!Number.isFinite(v)||v<=0)){showError(new Error('Enter valid geometry before binding coefficients.'));return;}
      state.coefficients.geometry=g;invalidate();render();status('Manual coefficient geometry recorded · run to validate');
    };
    if($('#copy-coefficients'))$('#copy-coefficients').onclick=()=>{
      if(state.pressureSif==='equation_9b_187'&&!state.example.a1){showError(new Error('The example has no A1 row. Select automatic Table 9B.12 or enter both manual rows for full Eq. 9B.187.'));return;}
      const g=ratios(),e=state.example.inputs,expected={t_over_ri:e.thickness/e.inside_radius,a_over_c:e.depth/e.half_length,a_over_t:e.depth/e.thickness};
      if(Object.keys(g).some(k=>Math.abs(g[k]-expected[k])>1e-8*Math.abs(expected[k]))){showError(new Error('These ratios differ from the example. Supply coefficients for your geometry.'));return;}
      state.coefficients.surface=state.example.surface;state.coefficients.a0=clone(state.example.a0);state.coefficients.a1=clone(state.example.a1);state.coefficients.source=state.example.coefficient_source;state.coefficients.geometry=g;
      invalidate();render();status('Example coefficient rows copied · record who entered them');
    };
  }
  $('#fad-enabled').onchange=e=>{state.fad=e.target.checked?defaultFad():null;invalidate();render();};
  if(!state.fad)return;
  for(const pos of fadPositions())$('#'+pos+'-constraint').onchange=e=>{state.fad[pos+'_constraint']=e.target.value;invalidate();render();};
  $('#lr-max').oninput=e=>{state.fad.lr_max=e.target.value===''?null:Number(e.target.value);invalidate();syncEq923();};   // 0.99.42 (R-65)
  if($('#fad-curve-choice'))$('#fad-curve-choice').onchange=e=>{if(e.target.value==='eq_9_23')state.fad.curve='eq_9_23';else delete state.fad.curve;invalidate();syncEq923();};
  if($('#eq923-to-922'))$('#eq923-to-922').onclick=()=>{delete state.fad.curve;invalidate();render();status('FAD curve set to Eq. 9.22');};   // 0.99.39 (UI-018)
  if($('#lr-max-basis'))$('#lr-max-basis').onchange=e=>{state.fad.lr_max_basis=e.target.value;if(e.target.value!=='flow_stress')delete state.fad.tensile_strength;if(['entered','unknown'].includes(e.target.value))delete state.fad.cutoff_source;else state.fad.cutoff_source=state.fad.cutoff_source||'';invalidate();render();};
  if($('#tensile-strength'))$('#tensile-strength').oninput=e=>{state.fad.tensile_strength=e.target.value===''?null:Number(e.target.value);invalidate();};
  if($('#cutoff-source'))$('#cutoff-source').oninput=e=>{state.fad.cutoff_source=e.target.value;invalidate();};
  $('#interaction-mode').onchange=e=>{state.fad.interaction_mode=e.target.value;invalidate();render();};
  function entry(pos){return state.fad[pos]??=( {xi:null,bound_lr:null,bound_x:null,source:''} );}
  document.querySelectorAll('[data-xi]').forEach(el=>el.oninput=()=>{const value=entry(el.dataset.xi);value.xi=el.value===''?null:Number(el.value);value.bound_lr=null;value.bound_x=null;invalidate();});
  document.querySelectorAll('[data-xi-source]').forEach(el=>el.oninput=()=>{const value=entry(el.dataset.xiSource);value.source=el.value;value.bound_lr=null;value.bound_x=null;invalidate();});
  document.querySelectorAll('[data-bind-xi]').forEach(el=>el.onclick=()=>{
    const lookup=currentLookup(),pos=el.dataset.bindXi,value=entry(pos),point=lookup?.points.find(p=>p.position===pos);
    if(!point||point.x===null){showError(new Error('Run the current inputs to calculate valid Lr/X coordinates first.'));return;}
    if(value.xi===null||!Number.isFinite(value.xi)||value.xi<0||!value.source.trim()){showError(new Error('Enter a nonnegative ξ and a lookup source before applying it.'));return;}
    value.bound_lr=lookup.lr;value.bound_x=point.x;invalidate();render();status(`Manual ξ at ${pos} bound to the current Lr/X · run to update Kr`);
  });
}

// Scenario studies: captured full-input snapshots previewed by /api/studies/preview.
// Results are shown exactly as returned; archiving requires an explicit save.
const studyValue=v=>v===null||v===undefined?'blank':typeof v==='number'?String(v):String(v);
const statusWords=s=>String(s).replaceAll('_',' ');
function changeList(changes) {
  if(!changes.length)return '<span class="muted">Same inputs as baseline</span>';
  return `<ul class="change-list">${changes.map(c=>`<li>${esc(c.label)}${c.section?' differ':`: ${esc(studyValue(c.from))} → <b>${esc(studyValue(c.to))}</b> ${esc(c.unit)}`}</li>`).join('')}</ul>`;
}
function studyExample() {return exampleById(state.study.cases[0]?.calculation.example_id)||state.example;}
function studyProblems() {
  const problems=validateStudy(state.study);
  return `<div id="study-problems" class="study-problems" ${problems.length?'':'hidden'}>${problems.length?`<b>Before previewing:</b><ul>${problems.map(p=>`<li>${esc(p)}</li>`).join('')}</ul>`:''}</div>`;
}
function studyCasesCard() {
  const s=state.study,base=baselineCase(s);
  return `<div id="study-cases" class="card"><div class="card-head"><h2>Cases <small>${s.cases.length} / ${MAX_CASES}</small></h2><div class="method-actions study-run-actions"><button id="study-preview" class="button primary">▶ Run study preview</button><button id="study-export" class="button">↓ Export study JSON</button></div></div><div class="source-note">Each case is a fixed snapshot of complete assessment inputs. Editing the assessment does not change them. Use <b>Enter manual data</b> for case-specific coefficients or ξ. To change other inputs, open the case in the editor and use <b>Replace with current inputs</b>.</div><div class="scroll-table"><table class="trace-table study-table"><thead><tr><th>#</th><th>Label</th><th>Case ID</th><th>Changes from baseline</th><th>Actions</th></tr></thead><tbody>${s.cases.map((c,i)=>`<tr data-case-row="${esc(c.id)}" class="${state.studyCase===c.id?'opened':''}"><td class="mono">${i+1}</td><td><label class="sr-only" for="case-label-${esc(c.id)}">Label for case ${i+1}</label><input id="case-label-${esc(c.id)}" class="study-input" data-case-label="${esc(c.id)}" maxlength="${LABEL_LIMIT}" value="${esc(c.label)}">${c.id===s.baselineId?'<span class="chip">BASELINE</span>':''}${state.studyCase===c.id?'<span class="chip amber">OPEN IN EDITOR</span>':''}</td><td class="mono">${esc(c.id)}</td><td>${c.id===s.baselineId?'<span class="muted">Reference for generated cases</span>':changeList(changedInputs(base?.calculation,c.calculation))}</td><td><div class="case-actions"><button class="button" data-case-data="${esc(c.id)}">Enter manual data</button><button class="button" data-case-open="${esc(c.id)}">Open in editor</button><button class="button" data-case-replace="${esc(c.id)}">Replace with current inputs</button>${c.id===s.baselineId?'':`<button class="button" data-case-remove="${esc(c.id)}">Remove</button>`}</div></td></tr>`).join('')}</tbody></table></div>${studyProblems()}</div>`;
}
// This dialog edits only a captured working case, never the assessment or an archive.
let studyDataSession=null;
function syncStudyDataControls() {
  if(!$('#study-data-dialog')?.open||!studyDataSession)return;
  const current=!state.savedRecord&&state.tab==='studies'&&state.studyGeneration===studyDataSession.generation;
  $('#study-data-coefficients').disabled=state.busy||!current;
  $('#study-data-xi').disabled=state.busy||!current||!studyDataSession.context.points.some(p=>p.eligible);
  document.querySelectorAll('[data-study-xi-disabled]').forEach(el=>el.disabled=true);
  $('#study-data-obsolete').hidden=current;
}
function openStudyData(id) {
  if(state.savedRecord||!state.study||state.busy)return;
  try {
    clearError();cancelSavedOpen();
    const session=dataSession(state.study,id,state.studyGeneration,state.studyBusy?null:state.studyResult);
    const calculation=session.entry.calculation,inputs=calculation.inputs;
    const example=exampleById(calculation.example_id);
    if(!example)throw new Error('This case is not available in the example library.');
    const context=xiContext(session.preview,id),coeff=calculation.coefficients;
    let geometry=null,geometryError='';
    try {geometry=geometryBinding(inputs);} catch(error) {geometryError=error.message;}
    const manual=coeff?.mode==='manual';
    const sameGeometry=manual&&geometry&&['t_over_ri','a_over_c','a_over_t'].every(k=>coeff.geometry[k]===geometry[k])
      &&coeff.method===example.method&&coeff.surface===example.surface;
    session.context=context;session.example=example;studyDataSession=session;
    const ratioText=g=>g?`t/Ri = ${g.t_over_ri} · a/c = ${g.a_over_c} · a/t = ${g.a_over_t}`:'unavailable';
    const inputRow=(key,label)=>`${label} = ${esc(studyValue(inputs[key]))}`;
    $('#study-data-form').innerHTML=`<div class="eyebrow">WORKING STUDY CASE</div><h2 id="study-data-title">Manual data · ${esc(session.entry.label)}</h2>
      <p>Case ID <b class="mono">${esc(id)}</b> · ${esc(example.method)} · ${esc(example.surface)} surface · Table ${esc(example.coefficient_table)}${calculation.pressure_sif==='equation_9b_187'?(example.surface==='outside'?' · Full Eq. 9B.188':' · Full Eq. 9B.187'):''}</p>
      <p class="mono">${[['inside_radius','Ri'],['thickness','t'],['depth','a'],['half_length','c']].map(([k,l])=>inputRow(k,l)).join(' · ')} (${esc(unitLabels(inputs.unit_system).length)})<br>${esc(ratioText(geometry))}</p>
      <p id="study-data-obsolete" class="error-banner" role="alert" hidden>The study changed. Close this dialog and reopen the case before applying data.</p>
      ${example.surface==='outside'?'<p class="study-warning">Outside-surface cases remain limited to the report geometry and primary polynomial. Changed geometry is blocked even with manual rows. Crack-face pressure stays zero; physical stress coordinates remain unverified.</p>':''}
      <section class="form-section"><h3>1. Coefficient rows</h3><p>Enter seven values per row, separated by spaces, commas or semicolons. Applying rows binds them to the geometry above and clears the preview. Verify the row source for this geometry; rows are not generated or interpolated here.</p>
      ${geometryError?`<p class="study-warning">${esc(geometryError)}</p>`:''}
      ${manual?`<p>Existing binding: <span class="mono">${esc(ratioText(coeff.geometry))}</span> · ${esc(coeff.surface||'inside')} surface. ${sameGeometry?'Existing rows are shown for review.':'The existing binding differs; re-enter reviewed rows for this case.'} Source: ${esc(coeff.source)}.</p>`:''}
      <label for="study-data-a0">A0 row</label><textarea id="study-data-a0" class="mono" rows="3" spellcheck="false">${sameGeometry?esc(coeff.a0.join(', ')):''}</textarea>
      ${needsA1(calculation,example)?`<label for="study-data-a1">A1 row</label><textarea id="study-data-a1" class="mono" rows="3" spellcheck="false">${sameGeometry&&coeff.a1?esc(coeff.a1.join(', ')):''}</textarea>`:''}
      <label for="study-data-source">Coefficient source / row reference</label><input id="study-data-source" maxlength="2000" value="${sameGeometry?esc(coeff.source):''}">
      <label for="study-data-author">Entered by</label><input id="study-data-author" maxlength="2000" value="${manual?esc(coeff.entered_by):''}">
      <div class="method-actions"><button type="button" id="study-data-coefficients" class="button">Apply coefficients to this case</button></div></section>
      <section class="form-section"><h3>2. Interaction ξ</h3><p>Applying ξ here selects manual mode for this case. To select automatic Table 9.3, use Open in editor, change the interaction mode, then Replace with current inputs.</p><p>Apply coefficients first, run a new study preview, then reopen this case to enter ξ. Coordinates below use the preview's full precision. Applying ξ replaces eligible crack-tip entries; leaving both a value and its source blank clears that entry and leaves it pending.</p>
      ${context.reason?`<p id="study-data-xi-note" class="study-warning">${esc(context.reason)}</p>`:''}
      ${context.points.map(point=>{
        const old=calculation.fad?.[point.position];
        const bound=point.eligible&&old?.bound_lr===point.lr&&old?.bound_x===point.x;
        return `<div class="study-data-tip"><h3>${esc(point.position)} crack tip · ${esc(statusWords(calculation.fad[point.position+'_constraint']))}</h3><p class="mono">Lr = ${esc(point.lr)} · X = ${point.x===null?'unavailable':esc(point.x)}</p>
          ${point.reason?`<p>${esc(point.reason)}</p>`:''}
          ${old?`<p>Existing manual ξ: ${esc(studyValue(old.xi))}; bound Lr = ${esc(studyValue(old.bound_lr))}, X = ${esc(studyValue(old.bound_x))}. Source: ${esc(old.source)}. ${bound?'Review the existing entry before applying.':'It is not prefilled; enter a reviewed lookup for these coordinates.'}</p>`:''}
          <label for="study-data-${point.position}-xi">${esc(point.position)} ξ</label><input id="study-data-${point.position}-xi" inputmode="decimal" value="${bound&&old.xi!==null?esc(old.xi):''}" ${point.eligible?'':'disabled data-study-xi-disabled'}>
          <label for="study-data-${point.position}-source">${esc(point.position)} ξ source</label><input id="study-data-${point.position}-source" maxlength="2000" value="${bound?esc(old.source):''}" ${point.eligible?'':'disabled data-study-xi-disabled'}></div>`;
      }).join('')}
      <div class="method-actions"><button type="button" id="study-data-xi" class="button">Apply ξ to this case</button></div></section>
      <p>Each Apply changes only this case and requires a new preview before saving. Applicability reviews and other settings retain their existing bindings. No equipment acceptance is established.</p>
      <div class="dialog-actions"><button type="button" id="study-data-cancel" class="button">Cancel</button></div>`;
    const dialog=$('#study-data-dialog');
    $('#study-data-form').onsubmit=e=>e.preventDefault();
    $('#study-data-cancel').onclick=()=>dialog.close();
    dialog.onclose=()=>{studyDataSession=null;};
    function apply(makeCalculation,label) {
      try {
        clearError();
        if(state.savedRecord||state.tab!=='studies')throw new Error('Close this dialog and return to the working study before applying data.');
        const updated=applyCaseData(state.study,session,state.studyGeneration,makeCalculation());
        state.study=updated;dialog.close();studyChanged();
        status(`${label} applied to case “${session.entry.label}” · run a new study preview before saving`);
      } catch(error) {showError(error);}
    }
    $('#study-data-coefficients').onclick=()=>apply(()=>withManualCoefficients(calculation,example,{
      a0:$('#study-data-a0').value,a1:$('#study-data-a1')?.value,
      source:$('#study-data-source').value,enteredBy:$('#study-data-author').value}), 'Manual coefficients');
    $('#study-data-xi').onclick=()=>apply(()=>{
      const dirtyRows=['study-data-a0','study-data-a1','study-data-source','study-data-author'].some(id=>{
        const el=$('#'+id);return el&&el.value!==el.defaultValue;
      });
      if(dirtyRows)throw new Error('Coefficient fields have unapplied edits. Apply coefficients and preview again before entering ξ, or cancel to discard those edits.');
      const fields=Object.fromEntries(context.points.map(p=>[p.position,{xi:$('#study-data-'+p.position+'-xi').value,source:$('#study-data-'+p.position+'-source').value}]));
      return withManualXi(calculation,context,fields);
    },'Manual ξ');
    dialog.showModal();syncStudyDataControls();
  } catch(error) {showError(error);}
}
function studySummary(r,saved=false) {
  const sm=r.summary,c=sm.counts,current=!saved&&studySavedCurrent();
  const chip=saved?'SAVED IMMUTABLE RECORD · NO FFS DISPOSITION':current?`SAVED AS ${esc(state.studySavedAs.id.slice(0,8))} · NO FFS DISPOSITION`:'UNSAVED PREVIEW · NO FFS DISPOSITION';
  const limitation=l=>(saved||current)&&isOriginalPreviewNote(l)?`<li class="original-note"><b>Original preview note (before archiving):</b> ${esc(l)}</li>`:`<li>${esc(l)}</li>`;
  const envelope=sm.envelope_status==='outside_envelope'?'At least one evaluated point is outside the numerical envelope.':sm.envelope_status==='within_envelope'?'Every case was calculated and is within the numerical envelope.':`Incomplete: ${c.incomplete} incomplete and ${c.blocked} blocked. No overall envelope statement is possible.`;
  const lr=sm.max_lr?`${fmt(sm.max_lr.value,6)} · ${esc(sm.max_lr.label)}`:'none available';
  const kr=sm.max_kr?`${fmt(sm.max_kr.value,6)} · ${esc(sm.max_kr.label)} (${esc(sm.max_kr.position)})`:'none available';
  return `<div class="card"><div class="card-head"><h2>Study summary · ${esc(r.name)}</h2><span class="chip amber">${chip}</span></div><div class="results-row study-counts">${[['Calculated',c.calculated],['Incomplete',c.incomplete],['Blocked',c.blocked],['Total',sm.total_cases]].map(([l,v])=>`<div class="metric"><small>${l}</small><strong>${v}</strong></div>`).join('')}</div><div class="card-body plain-note"><p id="study-envelope" data-envelope="${esc(sm.envelope_status)}"><b>Numerical envelope:</b> ${esc(envelope)} Numerically complete: <b>${sm.numerical_complete?'yes':'no'}</b>.</p><p><b>Highest observed Lr:</b> <span class="mono">${lr}</span><br><b>Highest observed Kr:</b> <span class="mono">${kr}</span></p><p class="field-help">These are separate observations over the available results of the ${sm.total_cases} supplied cases (${c.calculated} calculated, ${c.incomplete} incomplete, ${c.blocked} blocked). They are not a governing case, an acceptance decision or a safe operating limit. Cases outside this list were not evaluated.</p><p><b>Applicability:</b> per-case status below · complete FFS assessment: not established · disposition: ${esc(statusWords(r.disposition))}</p><ul>${r.limitations.map(limitation).join('')}</ul></div><div class="trace-footer">Study ${esc(r.study_version)} · engine ${esc(r.engine_version)} · ${esc(r.standard)} ${esc(r.edition)}<br>Study fingerprint: <span class="mono">${esc(r.study_hash)}</span></div></div>`;
}
function studyPlotsCard(preview,saved=false) {
  try {
    const model=studyPlotModel(preview,state.studyPlotOptions),counts=model.counts;
    return `<div id="study-plots" class="card" data-study-hash="${esc(preview.study_hash)}" data-plot-archive="${saved}" data-plot-selected="${esc(model.selectedId)}">
      <div class="card-head"><h2>Study result plots</h2><span class="chip amber">SUPPLIED CASES ONLY</span></div>
      <div class="card-body"><div class="study-plot-controls">
        <div><label for="study-plot-axis">Horizontal axis</label><select id="study-plot-axis">${Object.entries(plotAxes).map(([key,label])=>`<option value="${key}" ${model.axis===key?'selected':''}>${esc(label)}</option>`).join('')}</select></div>
        <div><label for="study-plot-units">Axis display units</label><select id="study-plot-units" ${model.axis==='case'?'disabled':''}><option value="US" ${model.unitSystem==='US'?'selected':''}>US customary</option><option value="SI" ${model.unitSystem==='SI'?'selected':''}>SI</option></select></div>
        <div><label for="study-plot-case">Inspect case</label><select id="study-plot-case">${model.rows.map(row=>`<option value="${esc(row.id)}" ${model.selectedId===row.id?'selected':''}>${row.ordinal}. ${esc(row.label)} · ${esc(row.status)}</option>`).join('')}</select></div>
      </div>
      <p id="study-plot-counts" class="plain-note">Available points: Lr ${counts.lr}/${model.rows.length} · base Kr ${counts.baseKr}/${model.rows.length} · edge Kr ${counts.edgeKr}/${model.rows.length}. Blocked cases and unavailable values remain in Inspect case and the results table.</p>
      <div class="study-plot-grid"><section><h3>Load ratio</h3><div class="study-plot-scroll" role="region" tabindex="0" aria-label="Load ratio plot, scroll horizontally on narrow screens">${studyPlotSvg(model,'lr')}</div><p class="study-plot-legend"><span>● Lr</span><span>— Recorded Lr cut-off for each case</span></p></section>
      <section><h3>Crack-tip ratios</h3><div class="study-plot-scroll" role="region" tabindex="0" aria-label="Crack-tip ratio plot, scroll horizontally on narrow screens">${studyPlotSvg(model,'kr')}</div><p class="study-plot-legend"><span>● Base Kr</span><span>▲ Edge Kr</span><span>— Recorded Kr boundary at each case’s Lr</span></p></section></div>
      ${studyPlotDetail(model)}
      <p class="field-help">Unconnected points are the engine’s recorded values. Boundary markers are recorded per case; no boundary curve or intermediate case is calculated here. Repeated coordinates may overlap; Inspect case brings that case forward. Cases may differ in inputs beyond the selected axis. No safe operating limit, maximum acceptable depth, remaining life or FFS acceptance is inferred.</p>
      <p class="field-help">${saved?'Archived':'Current preview'} results · engine ${esc(preview.engine_version)} · fingerprint <span class="mono study-plot-hash">${esc(preview.study_hash)}</span>. Plot controls change the display only. The JSON export and saved report retain the original evidence.</p></div></div>`;
  } catch(error) {
    return `<div id="study-plots" class="card"><div class="card-body"><h2>Study result plots</h2><p class="error-banner" role="alert">${esc(error.message)}</p></div></div>`;
  }
}
function refreshStudyPlots(focusId=null) {
  const preview=state.savedRecord?.preview||state.studyResult;
  if(!preview||!$('#study-plots'))return;
  $('#study-plots').outerHTML=studyPlotsCard(preview,!!state.savedRecord);bindStudyPlots();syncStudyControls();
  if(typeof focusId==='string')$('#'+focusId)?.focus({preventScroll:true});
  else if(focusId)Array.from(document.querySelectorAll('[data-plot-case]')).find(el=>el.dataset.plotCase===focusId.caseId&&el.dataset.plotSeries===focusId.series)?.focus({preventScroll:true});
}
function revealSelectedStudyPoints() {
  document.querySelectorAll('.study-plot-scroll').forEach(pane=>{
    const marker=pane.querySelector('[data-plot-case][aria-pressed="true"]');if(!marker)return;
    const p=pane.getBoundingClientRect(),m=marker.getBoundingClientRect();
    if(m.left<p.left+12||m.right>p.right-12)pane.scrollLeft+=(m.left+m.right-p.left-p.right)/2;
  });
}
function bindStudyPlots() {
  if(!$('#study-plot-axis'))return;
  requestAnimationFrame(revealSelectedStudyPoints);
  for(const [id,key] of [['study-plot-axis','axis'],['study-plot-units','unitSystem'],['study-plot-case','caseId']])
    $('#'+id).onchange=e=>{state.studyPlotOptions={...state.studyPlotOptions,[key]:e.target.value};refreshStudyPlots(id);};
  document.querySelectorAll('[data-plot-case]').forEach(el=>{
    function select(){state.studyPlotOptions={...state.studyPlotOptions,caseId:el.dataset.plotCase};refreshStudyPlots({caseId:el.dataset.plotCase,series:el.dataset.plotSeries});}
    el.onclick=select;
    el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();select();}};
  });
}
function studyCaseTable(r,baselineId=state.study?.baselineId) {
  const requested=r.request.cases,base=requested.find(c=>c.id===baselineId)||requested[0];
  const value=v=>v===null?'—':fmt(v,4);
  return `<div class="card"><div class="card-head"><h2>Case results</h2><small>Values as returned by the calculation engine</small></div><div class="scroll-table"><table class="trace-table study-table study-results-table"><thead><tr><th>Case</th><th>Status</th><th>Units</th><th>Changed inputs</th><th>Lr</th><th>Kr base</th><th>Kr edge</th><th>Envelope</th><th>Notes</th></tr></thead><tbody>${r.cases.map((c,i)=>{const s=caseSummary(c),calc=requested[i].calculation;return `<tr data-result-case="${esc(c.id)}" data-status="${esc(c.status)}"><td><b>${esc(c.label)}</b><small class="muted"><br>${esc(c.id)}</small></td><td><span class="check-status ${c.status==='calculated'?'satisfied':c.status==='incomplete'?'requires_review':'not_satisfied'}">${esc(c.status)}</span></td><td>${esc(calc.inputs.unit_system)}${s.sifUnit?`<small class="muted"><br>K in ${esc(s.sifUnit)}</small>`:''}</td><td>${requested[i].id===base.id?'<span class="muted">Baseline</span>':changeList(changedInputs(base.calculation,calc))}</td><td class="mono">${value(s.lr)}</td><td class="mono">${value(s.krBase)}</td><td class="mono">${value(s.krEdge)}</td><td>${s.envelope?esc(statusWords(s.envelope)):'—'}</td><td class="study-notes">${s.messages.map(m=>`<p>${esc(m)}</p>`).join('')}${s.lookups.length?`<p class="mono">Lookup coordinates for manual ξ:<br>${s.lookups.map(l=>`${esc(l.position)}: Lr = ${fmt(l.lr,8)}, X = ${fmt(l.x,8)}`).join('<br>')}</p>`:''}${s.applicability?`<p class="muted">Applicability: ${esc(statusWords(s.applicability))}</p>`:''}${c.result?`<p class="muted mono">Input fingerprint ${esc(c.result.input_hash.slice(0,16))}…</p>`:''}</td></tr>`;}).join('')}</tbody></table></div></div>`;
}
function studyResults() {
  let body;
  if(state.studyBusy)body=`<div class="card empty-result">Calculating ${state.study.cases.length} cases…</div>`;
  else if(state.studyError)body=`<div class="card"><div class="error-banner study-error" role="alert">${esc(state.studyError)}</div></div>`;
  else if(!state.studyResult)body=`<div class="card empty-result">${state.studyStale?'Study inputs changed. The previous results were cleared; run the preview again.':'Run the preview to evaluate every case with the current calculation engine.'} A preview is not saved until you choose <b>Save study</b>.</div>`;
  else body=studySavePanel()+studySummary(state.studyResult)+studyPlotsCard(state.studyResult)+studyCaseTable(state.studyResult);
  return `<div id="study-results" class="comparison-layout" data-state="${state.studyBusy?'calculating':state.studyResult?'current':state.studyStale?'stale':'empty'}">${body}</div>`;
}
function studiesView() {
  if(state.savedRecord)return savedRecordView();
  if(!state.study)return `<div class="comparison-layout"><div class="card"><div class="card-head"><h2>Scenario studies</h2><span class="chip amber">EXPLICIT CASES ONLY</span></div><div class="card-body plain-note"><p>Compare 2–${MAX_CASES} explicitly entered cases of ${esc(state.example.name)}. The current assessment inputs become the baseline snapshot; add pressure, temperature or crack-depth values, or capture edited inputs as further cases.</p><p>A study does not interpolate missing data, find a maximum acceptable flaw, predict remaining life or establish acceptance. Cases needing new coefficients or ξ are reported as work to complete.</p><button id="study-start" class="button primary">Start study from current inputs</button></div></div>${savedListCard()}</div>`;
  const s=state.study,ex=studyExample(),base=baselineCase(s),u=unitLabels(base.calculation.inputs.unit_system),variable=state.studyVariable,mismatch=state.example.id!==ex.id;
  return `<div class="comparison-layout"><div class="study-grid"><div class="card"><div class="card-head"><h2>Study setup</h2><span id="study-state-chip" class="chip amber">${studyStateLabel()}</span></div><div class="card-body basis-form"><label for="study-name">Study name</label><input id="study-name" maxlength="${LABEL_LIMIT}" value="${esc(s.name)}"><p class="plain-note">Example: <b>${esc(ex.name)}</b> · ${esc(ex.method)} · baseline units ${esc(base.calculation.inputs.unit_system)}${s.sourceStudyId?`<br>Editable copy of saved study <span class="mono">${esc(s.sourceStudyId)}</span>; the source record is unchanged.`:''}</p>${mismatch?`<p class="study-warning" role="status">The assessment editor now shows ${esc(state.example.name)}. This study only accepts ${esc(ex.name)} cases; start a new study to use another example.</p>`:''}<div class="method-actions"><button id="study-add-current" class="button">+ Add current inputs as case</button><button id="study-discard" class="button">Discard study</button></div><p class="field-help">Working studies are kept while you switch tabs. Reloading this page discards unsaved work. Save a current preview to keep it in the workspace; saved studies can be reopened from the list below.</p></div></div><div class="card"><div class="card-head"><h2>Add cases for one variable</h2></div><div class="card-body basis-form"><div class="field-grid"><div><label for="study-variable">Variable</label><select id="study-variable">${Object.entries(studyVariables).map(([k,v])=>`<option value="${k}" ${variable===k?'selected':''}>${esc(v.label)}</option>`).join('')}</select></div><div><label for="study-values">Case values (${esc(u[studyVariables[variable].unit])})</label><input id="study-values" autocomplete="off" placeholder="e.g. 250, 300, 325"></div></div><p id="study-variable-note" class="field-help">${esc(variableNote(variable,base.calculation,ex))}</p><div class="method-actions"><button id="study-add-values" class="button primary">Add cases from baseline</button></div><p class="field-help">Each value creates one case copied from the baseline with only that input changed. Every other input, binding and review is preserved unchanged.</p></div></div></div>${studyCasesCard()}${studyResults()}${savedListCard()}</div>`;
}
function syncStudyControls() {
  syncStudyDataControls();
  if($('#study-plot-units'))$('#study-plot-units').disabled=state.busy||state.studyPlotOptions.axis==='case';
  if($('#study-preview'))$('#study-preview').disabled=state.busy||state.studyBusy||validateStudy(state.study).length>0;
  if($('#study-export'))$('#study-export').disabled=state.busy||state.studyBusy||!state.studyResult;
  if($('#study-save'))$('#study-save').disabled=state.busy||state.studyBusy||state.studySaveBusy||!state.studyResult||studySavedCurrent();
  if($('#saved-copy'))$('#saved-copy').disabled=state.busy||state.savedOpenBusy;
  const list=state.savedList;
  if($('#saved-prev'))$('#saved-prev').disabled=state.busy||state.savedListBusy||!list||list.offset===0;
  if($('#saved-next'))$('#saved-next').disabled=state.busy||state.savedListBusy||!list||list.offset+list.items.length>=list.total;
}
function refreshStudyResults() {
  if(state.tab!=='studies'||!state.study||state.savedRecord||!$('#study-results'))return;
  $('#study-results').outerHTML=studyResults();$('#study-problems').outerHTML=studyProblems();
  if($('#study-state-chip'))$('#study-state-chip').textContent=studyStateLabel();
  bindStudySave();bindStudyPlots();syncStudyControls();
}
// Any study edit clears results and orphans an in-flight preview response.
function studyChanged(rerender=true) {
  cancelSavedOpen();
  state.studyGeneration++;
  if(state.studyResult||state.studyBusy||state.studyError)state.studyStale=true;
  state.studyResult=null;state.studyError=null;state.studyBusy=false;state.studySaveError=null;
  if(rerender)render();else refreshStudyResults();
}
function studyAction(action) {
  try {clearError();state.study=action(state.study);studyChanged();return true;}
  catch(error) {showError(error);return false;}
}
function openStudyCase(id) {
  if(!mayLeave())return;
  const entry=state.study.cases.find(c=>c.id===id),calculation=caseCalculation(state.study,id);
  state.generation++;state.toolSession=null;state.example=exampleById(calculation.example_id);
  state.inputs=clone(calculation.inputs);loadOptions(calculation);
  state.result=null;state.snapshot=null;state.draft=null;state.dirty=false;state.persistedAt=state.editGeneration||0;state.revisions=[];state.basis={};
  state.title=`Study case · ${entry.label}`;state.studyCase=id;state.tab='assessment';
  clearError();renderNav();renderWorkspaceNav();render();
  status(`Case “${entry.label}” opened in the editor · the captured case changes only when you replace it in Studies`);
}
async function runStudyPreview() {
  cancelSavedOpen();
  const problems=validateStudy(state.study);
  if(problems.length){state.studyError=problems.join(' ');refreshStudyResults();return;}
  const request=studyRequest(state.study),generation=++state.studyGeneration;
  state.studyBusy=true;state.studyError=null;state.studyResult=null;refreshStudyResults();
  status(`Calculating ${request.cases.length} study cases…`);
  try {
    const response=await fetch('/api/studies/preview',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(request)});noteServerVersion(headerVersion(response));
    const data=await response.json().catch(()=>({}));
    if(generation!==state.studyGeneration)return;
    if(!response.ok)throw new Error(describeValidationError(data.detail,request)||'The calculation service could not preview this study.');
    state.studyResult=data;state.studyStale=false;
    const c=data.summary.counts;status(`Study preview · ${c.calculated} calculated · ${c.incomplete} incomplete · ${c.blocked} blocked · not saved`);
  } catch(error) {
    if(generation!==state.studyGeneration)return;
    state.studyError=error.message;status('Study preview needs attention · study inputs retained');
  } finally {
    if(generation===state.studyGeneration){state.studyBusy=false;refreshStudyResults();}
  }
}
function bindStudies() {
  bindStudyPlots();bindSavedList();
  if(state.savedRecord){bindSavedRecord();return;}
  if(!state.study){
    $('#study-start').onclick=()=>{state.study=createStudy(requestPayload(),{name:`${state.example.name} study`,label:`Baseline · ${state.title||state.example.name}`.slice(0,LABEL_LIMIT)});state.studyStale=false;studyChanged();status('Study started · baseline captured from the current inputs');};
    return;
  }
  $('#study-name').oninput=e=>{state.study={...state.study,name:e.target.value};studyChanged(false);};
  document.querySelectorAll('[data-case-label]').forEach(el=>el.oninput=()=>{state.study=renameCase(state.study,el.dataset.caseLabel,el.value);studyChanged(false);});
  $('#study-variable').onchange=e=>{state.studyVariable=e.target.value;render();};
  $('#study-add-values').onclick=()=>{
    let values;
    try {values=parseCaseValues($('#study-values').value);} catch(error) {showError(error);return;}
    if(studyAction(study=>variableCases(study,state.studyVariable,values)))status(`${values.length} ${studyVariables[state.studyVariable].label.toLowerCase()} case${values.length>1?'s':''} added from the baseline`);
  };
  $('#study-add-current').onclick=()=>{if(studyAction(study=>addCase(study,requestPayload(),`${state.title||state.example.name} · captured`)))status('Current assessment inputs captured as a new case');};
  $('#study-discard').onclick=()=>{
    if(!window.confirm('Discard this study, its cases and any unsaved preview?'))return;
    state.study=null;state.studyCase=null;state.studyStale=false;state.studySavedAs=null;state.studyPendingSave=null;state.studySaveError=null;studyChanged();updateHeader();status('Study discarded');
  };
  document.querySelectorAll('[data-case-data]').forEach(b=>b.onclick=()=>openStudyData(b.dataset.caseData));
  document.querySelectorAll('[data-case-open]').forEach(b=>b.onclick=()=>openStudyCase(b.dataset.caseOpen));
  document.querySelectorAll('[data-case-replace]').forEach(b=>b.onclick=()=>{
    const id=b.dataset.caseReplace,label=state.study.cases.find(c=>c.id===id)?.label;
    if(studyAction(study=>replaceCase(study,id,requestPayload())))status(`Case “${label}” replaced with the current assessment inputs · ID ${id} unchanged`);
  });
  document.querySelectorAll('[data-case-remove]').forEach(b=>b.onclick=()=>{if(studyAction(study=>removeCase(study,b.dataset.caseRemove))&&state.studyCase===b.dataset.caseRemove)updateHeader();});
  $('#study-preview').onclick=runStudyPreview;
  bindStudySave();
  $('#study-export').onclick=()=>{
    if(!state.studyResult||state.studyBusy)return;
    const data=studyExport(state.studyResult);
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download=`ffs-study-${state.studyResult.study_hash.slice(0,12)}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('Study preview JSON exported · unsaved preview with request snapshots and fingerprints');
  };
}

// Saved studies: immutable archived previews. A working study is "saved" only while
// its displayed preview is the exact one the server archived (same generation and hash).
function studySavedCurrent() {
  const saved=state.studySavedAs;
  return !!saved&&!!state.studyResult&&saved.generation===state.studyGeneration&&saved.hash===state.studyResult.study_hash;
}
function studyStateLabel() {
  if(studySavedCurrent())return `SAVED · ${state.studySavedAs.id.slice(0,8)}`;
  return state.study?.sourceStudyId?'EDITABLE COPY · UNSAVED':'UNSAVED WORKING STUDY';
}
function projectName(id) {return state.projects.find(p=>p.id===id)?.name;}
function studySavePanel() {
  const s=state.study,saved=studySavedCurrent(),selected=s.projectId||'';
  const known=!selected||state.projects.some(p=>p.id===selected);
  const message=state.studySaveBusy?'<p class="field-help" role="status">Saving… the server recalculates this study and checks the preview fingerprint before archiving.</p>'
    :saved?`<p class="save-done" role="status">Saved as immutable record <span class="mono">${esc(state.studySavedAs.id)}</span>${state.studySavedAs.projectName?` in ${esc(state.studySavedAs.projectName)}`:' (standalone)'}. Reopen it from Saved studies; editing this study again requires a new preview and creates a new record.</p>`
    :state.studySaveError?`<div class="error-banner study-save-error" role="alert">${esc(state.studySaveError)}</div>`
    :'<p class="field-help">Saving archives exactly this preview, including incomplete and blocked cases and their messages. It does not imply engineering acceptance.</p>';
  return `<div id="study-save-panel" class="card"><div class="card-head"><h2>Save study</h2><span class="chip ${saved?'':'amber'}">${saved?'SAVED':'NOT SAVED'}</span></div><div class="card-body basis-form"><div class="save-row"><div><label for="study-save-project">Store in</label><select id="study-save-project"><option value="" ${selected?'':'selected'}>Standalone · no project</option>${state.projects.map(p=>`<option value="${esc(p.id)}" ${selected===p.id?'selected':''}>${esc(p.name)}</option>`).join('')}${known?'':`<option value="${esc(selected)}" selected>Original project ${esc(selected.slice(0,8))}</option>`}</select></div><button id="study-save" class="button primary">${saved?'✓ Saved':state.studySaveBusy?'Saving…':'Save study'}</button></div>${message}</div></div>`;
}
function bindStudySave() {
  if(!$('#study-save'))return;
  $('#study-save-project').onchange=e=>{
    state.study={...state.study,projectId:e.target.value||null};
    // Destination changes require another archive, but not another calculation.
    state.studyGeneration++;cancelSavedOpen();state.studySaveError=null;refreshStudyResults();
  };
  $('#study-save').onclick=saveStudy;
}
async function saveStudy() {
  if(!state.studyResult||state.studySaveBusy||studySavedCurrent())return;
  const generation=state.studyGeneration,preview=state.studyResult,viewGeneration=state.savedOpenGeneration;
  const sameView=()=>viewGeneration===state.savedOpenGeneration&&state.tab==='studies'&&!state.savedRecord;
  const uncertain='The app could not confirm whether the study was saved. Your inputs are retained. Retry Save study without changing them; the same request key returns any record already saved.';
  const command=saveCommand(preview,{projectId:state.study.projectId,sourceStudyId:state.study.sourceStudyId});
  const key=retryKey(command,state.studyPendingSave);
  state.studyPendingSave={command,key};
  state.studySaveBusy=true;state.studySaveError=null;refreshStudyResults();status('Saving study…');
  try {
    let response;
    try {response=await fetch('/api/studies',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...command,idempotency_key:key})});noteServerVersion(headerVersion(response));}
    catch {throw new Error(uncertain);}
    let data;
    try {data=await response.json();} catch {throw new Error(uncertain);}
    if(response.status>=500)throw new Error(uncertain);
    if(!response.ok)throw new Error(saveErrorMessage(response.status,data.detail,command));
    if(!data||typeof data.id!=='string'||!data.id||data.saved_to_workspace!==true||data.preview?.study_hash!==preview.study_hash
        ||data.project_id!==command.project_id||data.source_study_id!==command.source_study_id)throw new Error(uncertain);
    if(state.studyPendingSave?.key===key)state.studyPendingSave=null;
    if(generation===state.studyGeneration&&state.studyResult===preview){
      state.studySavedAs={id:data.id,hash:preview.study_hash,generation,projectName:data.project_name};
      if(sameView())status(`Study saved · immutable record ${data.id.slice(0,8)} · ${response.status===200?'existing record returned for a retry':'new record'}`);
    }else if(state.tab==='studies'&&!state.savedRecord)status(`An earlier version of the study was saved as ${data.id.slice(0,8)}. The current inputs or destination have changed and are not saved.`);
    loadSavedList();
  } catch(error) {
    if(generation===state.studyGeneration)state.studySaveError=error.message;
    if(sameView())status(error.message===uncertain?'Study save unconfirmed · retry with the same inputs':'Study not saved · your study inputs are retained');
  } finally {
    state.studySaveBusy=false;refreshStudyResults();
  }
}
function savedListCard() {
  const list=state.savedList,s=state.savedFilter;
  const rows=list?.items.length?list.items.map(item=>{const c=item.summary.counts;return `<tr data-saved-row="${esc(item.id)}" class="${state.savedRecord?.id===item.id?'opened':''}"><td><b>${esc(item.name)}</b><small class="muted"><br>${esc(item.id.slice(0,8))}${item.source_study_id?` · copy of ${esc(item.source_study_id.slice(0,8))}`:''}</small></td><td>${esc(new Date(item.created_at).toLocaleString())}</td><td>${item.project_id?esc(item.project_name||projectName(item.project_id)||item.project_id):'<span class="muted">Standalone</span>'}</td><td class="mono">${c.calculated} / ${c.incomplete} / ${c.blocked}</td><td>${item.summary.numerical_complete?'Yes':'No'}</td><td class="mono">${esc(item.engine_version)}</td><td><button class="button" data-saved-open="${esc(item.id)}">Open</button></td></tr>`;}).join(''):`<tr><td colspan="7" class="muted">${state.savedListBusy?'Loading saved studies…':list?'No saved studies for this selection.':'Loading saved studies…'}</td></tr>`;
  return `<div id="saved-studies" class="card"><div class="card-head"><h2>Saved studies</h2><div class="saved-filter"><label for="saved-filter">Show</label><select id="saved-filter"><option value="" ${s?'':'selected'}>All projects</option>${state.projects.map(p=>`<option value="${esc(p.id)}" ${s===p.id?'selected':''}>${esc(p.name)}</option>`).join('')}</select></div></div><div class="source-note">Saved studies are immutable records in this local workspace. Opening one shows its archived inputs and results without recalculating; use <b>Create editable copy</b> to change cases.</div>${state.savedListError?`<div class="error-banner study-error" role="alert">${esc(state.savedListError)}</div>`:''}<div class="scroll-table"><table class="trace-table saved-table"><thead><tr><th>Study</th><th>Saved</th><th>Project</th><th>Calc / incomplete / blocked</th><th>Numerically complete</th><th>Engine</th><th></th></tr></thead><tbody>${rows}</tbody></table></div><div class="saved-pager"><span id="saved-page">${list?esc(pageText(list)):''}</span><div class="method-actions"><button id="saved-prev" class="button">← Previous</button><button id="saved-next" class="button">Next →</button></div></div></div>`;
}
function refreshSavedList() {
  if(state.tab!=='studies'||!$('#saved-studies'))return;
  $('#saved-studies').outerHTML=savedListCard();bindSavedList();syncStudyControls();
}
// Filter and page changes only affect the list, never the working study or assessment.
async function loadSavedList(notice=null) {
  const generation=++state.savedListGeneration,params=new URLSearchParams({limit:String(SAVED_PAGE_SIZE),offset:String(state.savedOffset)});
  if(state.savedFilter)params.set('project_id',state.savedFilter);
  state.savedListBusy=true;state.savedListError=notice;refreshSavedList();
  try {
    const response=await fetch(`/api/studies?${params}`);noteServerVersion(headerVersion(response));
    const data=await response.json().catch(()=>({}));
    if(generation!==state.savedListGeneration)return;
    if(response.status===404&&state.savedFilter){
      state.savedFilter='';state.savedOffset=0;state.savedList=null;
      await loadSavedList('That project no longer exists. Showing all projects instead.');return;
    }
    if(!response.ok)throw new Error(describeValidationError(data.detail)||'Saved studies could not be loaded.');
    state.savedList=data;
    if(data.offset>0&&!data.items.length){state.savedOffset=data.total?Math.floor((data.total-1)/SAVED_PAGE_SIZE)*SAVED_PAGE_SIZE:0;await loadSavedList();}
  } catch(error) {
    if(generation!==state.savedListGeneration)return;
    state.savedListError=error.message;
  } finally {
    if(generation===state.savedListGeneration){state.savedListBusy=false;refreshSavedList();}
  }
}
function bindSavedList() {
  if(!$('#saved-studies'))return;
  $('#saved-filter').onchange=e=>{state.savedFilter=e.target.value;state.savedOffset=0;loadSavedList();};
  $('#saved-prev').onclick=()=>{state.savedOffset=Math.max(0,state.savedOffset-SAVED_PAGE_SIZE);loadSavedList();};
  $('#saved-next').onclick=()=>{state.savedOffset+=SAVED_PAGE_SIZE;loadSavedList();};
  document.querySelectorAll('[data-saved-open]').forEach(b=>b.onclick=()=>openSavedStudy(b.dataset.savedOpen));
}
// Reads the archived record only; never posts to preview or calculate.
function cancelSavedOpen() {
  state.savedOpenGeneration++;state.savedOpenBusy=false;
}
async function openSavedStudy(id) {
  const generation=++state.savedOpenGeneration;
  state.savedOpenBusy=true;clearError();syncStudyControls();status('Opening saved study…');
  try {
    const response=await fetch(`/api/studies/${encodeURIComponent(id)}`);noteServerVersion(headerVersion(response));
    const data=await response.json().catch(()=>({}));
    if(generation!==state.savedOpenGeneration)return;
    if(!response.ok)throw new Error(response.status===404?'That saved study was not found. Your current work is unchanged.':describeValidationError(data.detail)||'The saved study could not be opened.');
    state.savedRecord=data;render();window.scrollTo(0,0);
    status(`Saved immutable study · ${data.name} · archived ${new Date(data.created_at).toLocaleString()} · not recalculated`);
  } catch(error) {
    if(generation===state.savedOpenGeneration){showError(error);status('Saved study not opened · current work unchanged');}
  } finally {
    if(generation===state.savedOpenGeneration){state.savedOpenBusy=false;syncStudyControls();}
  }
}
function savedRecordView() {
  const r=state.savedRecord,p=r.preview,base=p.request.cases[0];
  const meta=[['Record ID',`<span class="mono">${esc(r.id)}</span>`],['Saved',`${esc(new Date(r.created_at).toLocaleString())}<small class="muted"><br>${esc(r.created_at)}</small>`],['Project',r.project_id?esc(r.project_name||r.project_id):'Standalone'],['Source study',r.source_study_id?`<button class="link-button mono" data-saved-open="${esc(r.source_study_id)}">${esc(r.source_study_id)}</button>`:'None · original study'],['Versions',`Record ${esc(r.record_version)} · study ${esc(p.study_version)} · engine ${esc(p.engine_version)}`],['Baseline case',`${esc(base.label)} <span class="mono muted">(${esc(base.id)})</span>`]];
  return `<div class="comparison-layout"><div id="review-card" data-type="study" data-id="${esc(r.id)}"></div><div id="comments-card" data-type="study" data-id="${esc(r.id)}"></div><div id="saved-record" class="card" data-record="${esc(r.id)}"><div class="card-head"><h2>${esc(r.name)}</h2><span class="chip">SAVED IMMUTABLE STUDY</span></div><div class="card-body"><dl class="saved-meta">${meta.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl><p class="plain-note">This record is read-only. Opening it did not recalculate anything; the values below are the archived engine results. To change cases, create an editable copy. Saving the copy creates a new record and leaves this one unchanged.</p><div class="method-actions"><button id="saved-copy" class="button primary">Create editable copy</button><button id="saved-export" class="button">↓ Export saved study JSON</button><a id="saved-report" class="button" href="/api/studies/${encodeURIComponent(r.id)}/report" target="_blank" rel="noopener">Open study report ↗</a> <a class="button" href="/api/studies/${encodeURIComponent(r.id)}/report.pdf" target="_blank" rel="noopener">PDF ↓</a> <a class="button quiet" id="study-rerun" href="/api/rerun/study/${encodeURIComponent(r.id)}/report" target="_blank" rel="noopener">Re-run ↗</a><button id="saved-close" class="button">${state.study?'Back to working study':'Close saved study'}</button></div></div></div>${studySummary(p,true)}${studyPlotsCard(p,true)}${studyCaseTable(p,base.id)}${savedListCard()}</div>`;
}
function bindSavedRecord() {
  $('#saved-close').onclick=()=>{cancelSavedOpen();state.savedRecord=null;render();status(state.study?'Working study restored':'Saved study closed');};
  $('#saved-export').onclick=()=>{
    const record=state.savedRecord,data=savedStudyExport(record);
    const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    const link=document.createElement('a');link.href=url;link.download=`ffs-saved-study-${record.id.slice(0,8)}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    status('Saved study JSON exported · exact archived record');
  };
  $('#saved-copy').onclick=()=>{
    if(state.study&&!studySavedCurrent()&&!window.confirm('Replace your current unsaved working study with an editable copy of this saved study?'))return;
    const record=state.savedRecord;
    state.study=editableCopy(record);state.savedRecord=null;
    state.studyCase=null;state.studyResult=null;state.studyStale=false;state.studySavedAs=null;state.studyPendingSave=null;state.studySaveError=null;
    studyChanged();updateHeader();
    status(`Editable copy of ${record.id.slice(0,8)} created · run a new preview before saving it as a new record`);
  };
}

document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{if(!state.busy){const entering=b.dataset.tab==='studies'&&state.tab!=='studies';state.tab=b.dataset.tab;render();if(entering)loadSavedList();}});
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>$('#'+b.dataset.close).close());
$('#run').onclick=run;
$('#save-draft').onclick=()=>perform(async()=>{if(state.pending)await createPendingDraft();else await saveDraft();render();});
function openProjectDialog(project=null) {
  state.editingProject=project?.id||null;
  $('#project-dialog-title').textContent=project?'Rename project':'Create a project';
  $('#project-submit').textContent=project?'Save changes':'Create project';
  $('#project-name').value=project?.name||'';$('#project-description').value=project?.description||'';
  $('#project-dialog').showModal();
}
$('#new-project').onclick=()=>openProjectDialog();
$('#go-home').onclick=()=>openHomeView('home');
if($('#tools-toggle'))$('#tools-toggle').onclick=()=>{state.showToolTabs=!(state.showToolTabs||TOOL_TABS.includes(state.tab));if(!state.showToolTabs&&TOOL_TABS.includes(state.tab))state.tab='assessment';render();};
// 0.99.40 (U6): the browser's back and forward buttons move between Home and its destinations
window.addEventListener('popstate',()=>{if(state.mode!=='home'||state.busy)return;const v=location.hash.slice(1);state.homeView=HOME_VIEWS[v]?v:'home';render();});
$('#brand-home').onclick=event=>{event.preventDefault();$('#go-home').click();};
$('#open-development').onclick=()=>openDevelopment();
// P2-1 theme: 'system' follows prefers-color-scheme; light/dark set data-theme on <html>. Stored per browser only.
const THEME_KEY='ffs-theme';
function storedTheme(){try{return (typeof localStorage!=='undefined'&&localStorage.getItem(THEME_KEY))||'system';}catch(e){return 'system';}}
function applyTheme(mode){
  const root=typeof document!=='undefined'&&document.documentElement;
  if(root&&root.setAttribute){if(mode==='light'||mode==='dark')root.setAttribute('data-theme',mode);else root.removeAttribute('data-theme');}
  try{if(typeof localStorage!=='undefined'){if(mode==='system')localStorage.removeItem(THEME_KEY);else localStorage.setItem(THEME_KEY,mode);}}catch(e){}
  const sel=$('#theme-mode');if(sel&&'value' in sel)sel.value=mode;
}
applyTheme(storedTheme());
if($('#theme-mode'))$('#theme-mode').onchange=e=>applyTheme(e.target.value);
if($('#signin-form')){
  $('#signin-form').onsubmit=async e=>{e.preventDefault();try{await signIn($('#signin-username').value.trim(),$('#signin-password').value);$('#signin-dialog').close();if(state.signInGate)location.reload();}catch(err){const el=$('#signin-error');el.textContent=err.message||String(err);el.hidden=false;}};
  $('#signin-cancel').onclick=()=>$('#signin-dialog').close();
  // 0.97.0 (E-01): with accounts required, the dialog cannot be dismissed until the user signs in.
  $('#signin-dialog').oncancel=e=>{if(state.signInGate)e.preventDefault();};
}
if($('#account-form')){
  $('#account-form').onsubmit=async e=>{e.preventDefault();const username=$('#account-username').value.trim(),password=$('#account-password').value;
    try{await api('/api/users',{method:'POST',body:JSON.stringify({username,display_name:$('#account-name').value.trim(),role:'approver',password})});await signIn(username,password);$('#account-dialog').close();}
    catch(err){const el=$('#account-error');el.textContent=err.message||String(err);el.hidden=false;}};
  $('#account-cancel').onclick=()=>$('#account-dialog').close();
}
// P2-5 About dialog
function openAbout(){
  const w=state.workspace||{},v=state.dev?.versions||{};
  const rows=[['Application (server)',w.application_version||v.application||''],['This page (loaded)',FRONTEND_VERSION+(state.staleFrontend?` · the server now runs ${state.staleFrontend.server}: reload to update`:'')],['Calculation engine',v.engine||w.engine_version||'see Verification'],['Standard','API 579-1/ASME FFS-1 2021, Part 9 and Annexes 9A–9F'],['Workspace',w.name||'Local workspace']];
  const body=$('#about-versions')&&$('#about-versions').querySelector&&$('#about-versions').querySelector('tbody');
  if(body)body.innerHTML=rows.map(([k,x])=>`<tr><td>${esc(k)}</td><td>${esc(x)}</td></tr>`).join('');
  const d=$('#about-dialog');if(d&&d.showModal)d.showModal();
}
if($('#about-open'))$('#about-open').onclick=()=>openAbout();
if($('#about-development'))$('#about-development').onclick=()=>{const d=$('#about-dialog');if(d&&d.close)d.close();openDevelopment();};
// P2-2 keyboard shortcuts: ⌘/Ctrl+Enter runs, ⌘/Ctrl+S saves the draft (or the run when no draft is open).
window.addEventListener('keydown',e=>{
  if(!(e.metaKey||e.ctrlKey)||e.altKey)return;
  const visible=el=>el&&!el.disabled&&!el.hidden&&!el.closest('[hidden]')&&el.offsetParent!==null;
  if(e.key==='Enter'){const b=$('#run');if(visible(b)){e.preventDefault();b.click();}}
  else if(e.key==='s'||e.key==='S'){const d=$('#save-draft'),r=$('#save');const b=visible(d)?d:visible(r)?r:null;if(b){e.preventDefault();b.click();}else if(state.mode==='workspace')e.preventDefault();}
});
document.querySelectorAll('[data-open-development]').forEach(b=>b.onclick=()=>openDevelopment());
$('#confirm-form').onsubmit=async event=>{
  event.preventDefault();
  const action=state.confirmAction;if(!action)return;
  if(action.typed&&$('#confirm-input').value.trim()!==action.typed){$('#confirm-input').setCustomValidity('Type the project name exactly');$('#confirm-input').reportValidity();return;}
  $('#confirm-dialog').close();state.confirmAction=null;
  await perform(action.run);
};
$('#confirm-input').oninput=()=>$('#confirm-input').setCustomValidity('');
$('#new-draft').onclick=()=>openStartDialog(state.draft?.project_id||state.pending?.project_id);
$('#project-form').onsubmit=async event=>{
  event.preventDefault();
  await perform(async()=>{
    const body=JSON.stringify({name:$('#project-name').value,description:$('#project-description').value});
    const editing=state.editingProject;
    const project=editing?await api(`/api/projects/${editing}`,{method:'PATCH',body}):await api('/api/projects',{method:'POST',body});
    $('#project-dialog').close();$('#project-form').reset();state.editingProject=null;await refreshWorkspace();
    if(editing){status(`Project renamed · ${project.name}`);if(state.mode==='workspace')render();}
    else if(state.mode==='workspace'){showDraftDialog(project.id);status(`Project created · ${project.name}`);}
    else status(`Project created · ${project.name} · use “New assessment” to add work`);
  });
};
$('#draft-form').onsubmit=async event=>{
  event.preventDefault();
  await perform(async()=>{
    const draft=await api('/api/drafts',{method:'POST',body:JSON.stringify({...draftContent(),title:$('#draft-title').value,project_id:$('#draft-project').value})});
    $('#draft-dialog').close();await refreshWorkspace();applyDraft(draft,[draft]);state.tab='basis';render();status('Assessment created · document its basis, edit inputs and run');
  });
};
$('#save').onclick=()=>{
  if(!state.result)return;
  $('#snapshot-name').value=`${state.title} · ${new Date().toLocaleDateString()}`;
  $('#save-dialog').showModal();
};
$('#cancel-save').onclick=()=>$('#save-dialog').close();
$('#save-form').onsubmit=async event=>{
  event.preventDefault();
  await perform(async()=>{
    assertLoadCases();
    const record=await api('/api/assessments',{method:'POST',body:JSON.stringify({...requestPayload(),name:$('#snapshot-name').value.trim()})});
    state.snapshot=record;state.result=record.result;state.title=record.name;captureLookup();
    $('#save-dialog').close();await refreshWorkspace();render();status(`Snapshot saved locally · ${record.name}`);
  });
};
$('#export').onclick=()=>{
  if(!state.result)return;
  const data=state.snapshot||{name:state.title,exported_at:new Date().toISOString(),request:requestPayload(),result:state.result};
  const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  const link=document.createElement('a');link.href=url;link.download=`ffs-${state.example.id}.json`;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  status('Calculation JSON exported · includes partial-result limitations');
};
window.addEventListener('beforeunload',event=>{if(state.dirty){event.preventDefault();event.returnValue='';}});
// 0.97.0 (E-01): when the workspace requires accounts, nothing is loaded before sign-in; the page shows only the sign-in dialog.
// 0.97.2 (R-04): if the session check itself fails, the access mode is unknown, so the bootstrap stops there with a retry.
function sessionCheckFailed(){
  const banner=$('#error'),retry=document.createElement('button');
  retry.type='button';retry.id='session-retry';retry.textContent='Retry';retry.onclick=()=>location.reload();
  banner.hidden=false;banner.replaceChildren('The workbench service did not answer the sign-in check, so nothing has been loaded. ',retry);
  status('Workbench service unavailable · retry when it is running');
}
async function signInGate(){
  let session;
  try{session=await api('/api/auth/session');}catch{sessionCheckFailed();return true;}
  if(session.access!=='accounts'||session.user)return false;
  state.session=session;state.signInGate=true;renderIdentity();
  $('#signin-note').textContent='This workspace requires an account. Sign in to open its projects, assessments and reports. Accounts are created by your workspace administrator.';
  $('#signin-cancel').hidden=true;
  status('Sign in to open the workspace');
  openSignIn();
  return true;
}
try {
  if(await signInGate())throw {gate:true};
  state.catalog=await api('/api/catalog');
  try{state.journey=await api('/api/journey');}catch(e){state.journey=null;}
  await Promise.all([loadTemplates(),loadPolicy()]);
  await refreshWorkspace();
  state.homeView=HOME_VIEWS[location.hash.slice(1)]?location.hash.slice(1):'home';   // 0.99.40: deep links #learn, #reference, #tools
  renderNav();setMode('home');renderHome();status('Ready · choose a project, an assessment or an example');
} catch(error) {if(!error?.gate){showError(error);status('Local service unavailable');}}
// ---------------------------------------------------------------- remaining life (9.5.1.2 STEPs 1–7) in the assessment
function rlDefault() {
  return {enabled:false,mechanism:'fatigue',preset:'welded_upper',law:'paris',c:null,n:null,threshold_mode:'none',threshold:0,min_load_factor:0,block_text:'',block_source:'',target_cycles:1e7,required_cycles:null,
    scc_term:false,equation:'9F.171',d:null,tn:0,k_threshold:0,k_upper:null,elapsed_hours:0,sustained_load_factor:1,cycle_period_hours:null,target_hours:876000,required_hours:null,life_margin:1,
    data_basis:'',environment:'',remediation:'',future_conditions:'',monitoring:''};
}
function rlForm() {if(!state.remainingLife)state.remainingLife=rlDefault();return state.remainingLife;}
function rlBlocks(text) {
  const rows=String(text||'').split(/\n|;/).map(l=>l.trim()).filter(Boolean).map(l=>l.split(/[\s,]+/).map(Number));
  if(rows.some(r=>r.length!==3||r.some(v=>!Number.isFinite(v))))throw new Error('Load block: one step per line as "cycles, f_min, f_max".');
  return rows.map(([cycles,min_factor,max_factor])=>({cycles,min_factor,max_factor}));
}
function rlPayload() {
  const f=state.remainingLife,cyclic=['fatigue','corrosion_fatigue'].includes(f.mechanism),time=!cyclic||f.scc_term;
  const custom=f.mechanism==='corrosion_fatigue'||f.preset==='custom';
  const blocks=String(f.block_text||'').trim()?rlBlocks(f.block_text):null;
  const annexLaw=custom&&isAnnexLaw(f.law);
  const growth=cyclic?{preset:f.mechanism==='corrosion_fatigue'?'custom':f.preset,...(annexLaw?{annex_law:annexLawPayload(f)}:custom?{law:f.law,c:f.c,n:f.n,walker_m:f.law==='walker'?(f.walker_m??0):0,threshold_mode:f.threshold_mode,threshold:f.threshold_mode==='constant'?f.threshold:0}:{}),
    min_load_factor:blocks?0:(f.min_load_factor??0),target_cycles:f.target_cycles,...(f.required_cycles?{required_cycles:f.required_cycles}:{}),life_margin:f.life_margin??1,
    ...(blocks?{blocks,block_source:f.block_source||''}:{}),source:f.data_basis||''}:null;
  const law=time?{equation:f.mechanism==='hac'?'9F.174':f.equation,d:f.d,n:f.tn??0,k_threshold:f.k_threshold??0,...(f.k_upper?{k_upper:f.k_upper}:{}),elapsed_hours:f.elapsed_hours??0,sustained_load_factor:f.sustained_load_factor??1}:null;
  return {mechanism:f.mechanism,...(growth?{growth}:{}),...(law?{time_law:law}:{}),...(cyclic&&f.scc_term?{cycle_period_hours:f.cycle_period_hours}:{}),
    ...(!cyclic?{target_hours:f.target_hours,...(f.required_hours?{required_hours:f.required_hours}:{}),life_margin:f.life_margin??1}:{}),
    data_basis:f.data_basis,environment:f.environment,remediation:f.remediation||'',future_conditions:f.future_conditions||'',monitoring:f.monitoring||'',...(f.conditions&&Object.keys(f.conditions).length?{conditions:clone(f.conditions)}:{})};
}
function convertRemainingLife(toSI) {
  const f=state.remainingLife;if(!f)return;
  const kf=sifFactor*1000,K=v=>v==null?v:toSI?v*kf:v/kf;
  if(f.c!=null&&f.n!=null)f.c=toSI?f.c*25.4/kf**f.n:f.c*kf**f.n/25.4;
  if(f.d!=null)f.d=['9F.171','9F.174'].includes(f.mechanism==='hac'?'9F.174':f.equation)?(toSI?f.d*25.4/kf**(f.tn||0):f.d*kf**(f.tn||0)/25.4):(toSI?f.d*25.4:f.d/25.4);
  f.threshold=K(f.threshold);f.k_threshold=K(f.k_threshold);f.k_upper=K(f.k_upper);
  if(f.annex)f.annex=convertGrowthLaw(f.annex,toSI?'US':'SI',toSI?'SI':'US');    // 0.99.41 (R-56, EDR-H82): the nested 9F.5 law constants
}
function remainingLifeView() {
  const f=rlForm(),si=state.inputs.unit_system==='SI',L=si?'mm':'in',k=si?'MPa√m':'ksi√in',cyclic=['fatigue','corrosion_fatigue'].includes(f.mechanism),cf=f.mechanism==='corrosion_fatigue',time=!cyclic||f.scc_term,hac=f.mechanism==='hac';
  const sel=(key,label,options,wide=false)=>`<div${wide?' class="wide"':''}><label for="rl-${key}">${esc(label)}</label><select id="rl-${key}" data-rl-select="${key}">${options.map(([v,l])=>`<option value="${v}" ${String(f[key])===String(v)?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const num=(key,label,unit)=>`<div><label for="rl-${key}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="rl-${key}" data-rl="${key}" type="number" step="any" value="${f[key]??''}"></div>`;
  const txt=(key,label)=>`<div class="wide"><label for="rl-${key}">${esc(label)}</label><input id="rl-${key}" data-rl-text="${key}" maxlength="2000" value="${esc(f[key]||'')}"></div>`;
  const custom=cf||f.preset==='custom';
  const eq=hac?'9F.174':f.equation,kdep=['9F.171','9F.174'].includes(eq);
  return `<div class="assessment-grid"><div class="card" id="rl-card"><div class="card-head"><h2>Remaining life · 9.5.1</h2><label class="inline-check"><input id="rl-enabled" type="checkbox" ${f.enabled?'checked':''}> Include in this assessment</label></div><div class="card-body basis-form">
    <div class="plain-note" id="rl-basis"><p class="method-line">9.5.1.2 remaining life: the crack grows with the selected mechanism and the FAD is re-evaluated at every size; the life is compared with the required period times the margin. A Level 3 procedure; applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>9.5.1.2 procedure for a growing crack (PDF 476–477): the crack is grown from this assessment's size with the selected mechanism, and the FAD is re-evaluated at every size (STEP 5) until the point leaves the FAD, a/t exceeds 0.8 or K reaches the upper limit of a time-dependent law. STEP 6 compares the life with the required period times the margin. The procedure is a Level 3 assessment (9.5.1.1(g)); this records its numerical steps only. Needs the current-input FAD with automatic Table 9.3 ξ, and automatic coefficients for a longitudinal surface crack.</p></details></div>
    <div class="field-grid">${sel('mechanism','Growth mechanism · 9.5.1.1(a)',[['fatigue','Fatigue · cycles (9F.5.2)'],['corrosion_fatigue','Corrosion fatigue · cycles, environment constants (9F.5.1.4)'],['scc','Stress corrosion cracking · time (9F.171–9F.173)'],['hac','Hydrogen assisted cracking · time (9F.174)']],true)}
    ${cyclic?`${cf?'':sel('preset','Crack growth data',GROWTH_PRESETS,true)}${custom?`${sel('law','Growth law',[['paris','Paris (9F.134)'],['paris_threshold','Paris with threshold (9F.135/136)'],['modified_paris','Modified Paris, welded joints (9F.140/141)'],['walker','Walker (9F.144–146)'],...ANNEX_EXTRA])}${isAnnexLaw(f.law)?annexLawFields(f,'rl',k):`${num('c','C',`${L}/cycle, ${k}`)}${num('n','n','')}${f.law==='walker'?num('walker_m','Walker exponent m (9F.144–9F.146)',''):''}${sel('threshold_mode','Threshold ΔKth',[['none','None'],['constant','Constant'],['barsom','Barsom 6.37(1 − 0.85R) ksi√in / 7.0(1 − 0.85R) MPa√m']])}${f.threshold_mode==='constant'?num('threshold','ΔKth',k):''}`}`:''}
      ${num('min_load_factor','Minimum load factor, f_min (constant amplitude)','')}${num('target_cycles','Target cycles','')}${num('required_cycles','Required operating cycles (STEP 6)','')}${num('life_margin','In-service margin factor (≥ 1)','')}
      <div class="wide"><label for="rl-block_text">Load block (optional): one step per line as cycles, f_min, f_max</label><textarea id="rl-block_text" data-rl-text="block_text" rows="3" placeholder="e.g. 10, 0, 1&#10;200, 0.4, 0.8">${esc(f.block_text||'')}</textarea></div>${txt('block_source','Load block source (when a block is entered)')}
      ${cf?`<div class="wide"><label class="inline-check" for="rl-scc_term"><input id="rl-scc_term" type="checkbox" ${f.scc_term?'checked':''}> Superimpose stress-corrosion growth above K<sub>ISCC</sub> (9F.5.1.4(a)(3))</label></div>`:''}`:''}
    ${time?`${hac?'':sel('equation','Time-dependent law',[['9F.171','9F.171 · da/dt = D1·K^n1'],['9F.172','9F.172 · da/dt = D2·t^n2'],['9F.173','9F.173 · da/dt = D3']])}${num('d',hac?'D':'D (D1, D2 or D3)',`${L}/h${kdep?`, ${k}`:eq==='9F.172'?', t in h':''}`)}${eq==='9F.173'?'':num('tn','Exponent n','')}
      ${num('k_threshold',hac?'Threshold Kth':'Threshold Kth (K_ISCC)',k)}${num('k_upper',hac?'KIC-H (toughness in hydrogen)':'KIC (blank: the assessment Kmat)',k)}${eq==='9F.172'?num('elapsed_hours','Time in service at the start, t0','h'):''}
      ${cyclic?num('cycle_period_hours','Duration of one load cycle','h'):`${num('sustained_load_factor','Sustained primary-load factor (0–1)','')}${num('target_hours','Target period','h')}${num('required_hours','Required operating period (STEP 6)','h')}${num('life_margin','In-service margin factor (≥ 1)','')}`}`:''}
    ${txt('data_basis','STEP 2 · growth model and data source (test standard, material, conditions)')}${txt('environment','STEP 2 · service environment (process fluid, temperature, upsets)')}
    ${txt('remediation','STEP 1 · remedial measures considered (9.6)')}${txt('future_conditions','STEP 3 · future operating conditions considered (normal, start-up, upset, shutdown)')}${txt('monitoring','STEP 6(2)/STEP 7 · monitoring and next inspection plan')}${[['monitored','STEP 6(2) growth monitored by a validated technique'],['observed_rate_below','STEP 6(3) observed rate below the predicted rate'],['upsets_avoidable','STEP 6(4) upset conditions avoidable'],['lbb_if_through_wall','STEP 6(5) LBB satisfied if the limiting flaw is through-wall']].map(([k,l])=>`<div><label for="rl-cond-${k}">${esc(l)}</label><select id="rl-cond-${k}" data-rl-cond="${k}">${[['unknown','Not declared'],['met','Met'],['not_met','Not met'],...(k==='lbb_if_through_wall'?[['not_applicable','Not applicable']]:[])].map(([v,t])=>`<option value="${v}" ${(f.conditions?.[k]||'unknown')===v?'selected':''}>${t}</option>`).join('')}</select></div>`).join('')}</div>
    <div class="method-actions"><button type="button" id="rl-run" class="button primary">Run assessment with remaining life</button></div></div></div>
    <div class="column-stack">${remainingLifeResult()}</div></div>`;
}
function rlChart(rl) {
  const h=rl.history.filter(r=>'a' in r);if(h.length<2)return '';
  const W=440,H=220,L=48,R=48,T=12,B=34,xmax=Math.max(...h.map(r=>r.cycles))||1,amax=Math.max(...h.map(r=>r.a))*1.1,cmax=Math.max(...h.map(r=>r.c))*1.1;
  const x=v=>L+(W-L-R)*v/xmax,ya=v=>H-B-(H-T-B)*v/amax,yc=v=>H-B-(H-T-B)*v/cmax;
  return `<svg id="rl-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="Crack depth and half-length against life"><g font-size="9" font-family="sans-serif" fill="#6e6e73">${[0,1,2,3,4].map(i=>`<text x="${x(xmax*i/4)}" y="${H-B+12}" text-anchor="middle">${fmt(xmax*i/4,0)}</text><text x="${L-4}" y="${ya(amax*i/4)+3}" text-anchor="end">${fmt(amax*i/4,3)}</text><text x="${W-R+4}" y="${yc(cmax*i/4)+3}">${fmt(cmax*i/4,3)}</text>`).join('')}<text x="${W/2}" y="${H-4}" text-anchor="middle">Life (${esc(rl.life_unit)})</text></g><rect x="${L}" y="${T}" width="${W-L-R}" height="${H-T-B}" fill="none" stroke="#d2d2d7"/><polyline fill="none" stroke="#0a66ff" stroke-width="2" points="${h.map(r=>`${x(r.cycles).toFixed(1)},${ya(r.a).toFixed(1)}`).join(' ')}"/><polyline fill="none" stroke="#2fa84f" stroke-width="2" stroke-dasharray="5 3" points="${h.map(r=>`${x(r.cycles).toFixed(1)},${yc(r.c).toFixed(1)}`).join(' ')}"/></svg><div class="chart-legend"><span><i class="legend-dot"></i>Depth a</span><span><i class="legend-dot edge"></i>Half-length c</span></div>`;
}
function remainingLifeResult() {
  const rl=state.result?.remaining_life;
  if(!rl)return `<div class="card" id="rl-result"><div class="card-head"><h2>Remaining-life steps</h2><span class="chip">${state.remainingLife?.enabled?'RUN REQUIRED':'NOT INCLUDED'}</span></div><div class="empty-result">${state.remainingLife?.enabled?'Run the assessment to grow the crack.':'Select “Include in this assessment” to add the 9.5.1 workflow to this run.'}</div></div>`;
  const s=rl.steps,s6=s.step_6,c=s6.comparison,word={numerically_met:'numerically met',not_met:'not met',not_determined:'not determined'};
  return `<div class="card" id="rl-result"><div class="card-head"><h2>Remaining-life steps · ${esc(rl.mechanism_name)}</h2><span class="chip amber">NOT EVALUATED</span></div><div class="card-body">
    <p class="plain-note" id="rl-summary">Life to the limiting size: <b class="mono">${fmt(s6.life,0)} ${esc(rl.life_unit)}</b>${s6.life_years!=null?` (${fmt(s6.life_years,3)} years)`:''} · ${esc(s6.status.replaceAll('_',' '))} · a ${fmt(rl.initial.a,4)} → ${fmt(rl.final.a,4)} ${esc(rl.length_unit)}, c ${fmt(rl.initial.c,4)} → ${fmt(rl.final.c,4)} ${esc(rl.length_unit)}${c?` · required ${fmt(c.required,0)} × ${fmt(c.margin,3)}: ${esc(word[c.criterion])} (numerical)`:''}</p>${rlChart(rl)}</div>
    <div class="scroll-table"><table class="trace-table" id="rl-steps"><tbody>
    <tr><td>STEP 1 · initial size</td><td>${esc(s.step_1.status.replaceAll('_',' '))} — ${esc(s.step_1.note)}</td></tr>
    <tr><td>STEP 2 · model and data</td><td>${esc(s.step_2.mechanism)} (${esc(s.step_2.clauses)}) · ${esc(s.step_2.data_basis)} · ${esc(s.step_2.environment)}</td></tr>
    <tr><td>STEP 3 · operating conditions</td><td>${esc(s.step_3.future_conditions)} · ${esc(s.step_3.loading)}</td></tr>
    <tr><td>STEPS 4–5 · growth and FAD</td><td>${esc(s.step_4.note)} ${esc(s.step_5.basis)}</td></tr>
    <tr><td>STEP 6 · remaining life</td><td>${fmt(s6.life,0)} ${esc(rl.life_unit)} · conditions: ${(s6.conditions||s6.conditions_not_evaluated||[]).map(c=>typeof c==='string'?esc(c):`${esc(c.statement)} (${esc(c.status.replaceAll('_',' '))})`).join(' ')}</td></tr>
    <tr><td>STEP 7 · next inspection</td><td>${esc(s.step_7.note)}</td></tr></tbody></table></div><div class="source-note">${rl.notes.map(esc).join(' ')} Disposition: not evaluated.</div></div>`;
}
function bindRemainingLife() {
  bindAnnexLaw();
  const f=rlForm();
  $('#rl-enabled').onchange=e=>{f.enabled=e.target.checked;if(f.enabled&&state.fad)state.fad.interaction_mode='table_9_3';if(f.enabled&&!state.fad)state.fad={...defaultFad(),interaction_mode:'table_9_3'};
    if(f.enabled&&state.coefficients.mode!=='table_9b'&&!state.circumferential&&!state.sphere&&!state.plate&&!state.embedded&&!state.nozzle&&!state.bar&&!state.ring&&!state.fillet&&state.crackLength==='finite')state.coefficients={mode:'table_9b'};invalidate();render();};
  document.querySelectorAll('[data-rl-select]').forEach(el=>el.onchange=()=>{f[el.dataset.rlSelect]=el.value;if(el.dataset.rlSelect==='mechanism'&&el.value==='corrosion_fatigue'&&f.law==='paris')f.threshold_mode='none';invalidate();render();});
  document.querySelectorAll('[data-rl]').forEach(el=>el.oninput=()=>{f[el.dataset.rl]=el.value===''?null:Number(el.value);invalidate();});
  document.querySelectorAll('[data-rl-text]').forEach(el=>el.oninput=()=>{f[el.dataset.rlText]=el.value;invalidate();});
  document.querySelectorAll('[data-rl-cond]').forEach(el=>el.onchange=()=>{f.conditions=f.conditions||{};if(el.value==='unknown')delete f.conditions[el.dataset.rlCond];else f.conditions[el.dataset.rlCond]=el.value;if(!Object.keys(f.conditions).length)f.conditions=null;invalidate();});
  if($('#rl-scc_term'))$('#rl-scc_term').onchange=e=>{f.scc_term=e.target.checked;invalidate();render();};
  $('#rl-run').onclick=()=>{if(!f.enabled){f.enabled=true;if(state.fad)state.fad.interaction_mode='table_9_3';else state.fad={...defaultFad(),interaction_mode:'table_9_3'};if(state.coefficients.mode!=='table_9b'&&!state.circumferential&&!state.sphere&&!state.plate&&!state.embedded&&!state.nozzle&&!state.bar&&!state.ring&&!state.fillet&&state.crackLength==='finite')state.coefficients={mode:'table_9b'};}run();};
}
function remainingLifeCard() {
  const rl=state.result?.remaining_life;if(!rl)return '';
  const s6=rl.steps.step_6;
  return `<div class="card" id="rl-card-summary"><div class="card-head"><h2>Remaining life · 9.5.1</h2><span class="chip amber">NOT EVALUATED</span></div><div class="card-body"><p class="plain-note">${esc(rl.mechanism_name)}: ${fmt(s6.life,0)} ${esc(rl.life_unit)} to the limiting size (${esc(s6.status.replaceAll('_',' '))}). Details in the Remaining life tab.</p></div></div>`;
}
function rlFromPayload(p) {
  const f={...rlDefault(),enabled:true,mechanism:p.mechanism,data_basis:p.data_basis,environment:p.environment,conditions:clone(p.conditions||null),remediation:p.remediation||'',future_conditions:p.future_conditions||'',monitoring:p.monitoring||'',life_margin:p.life_margin??1};
  const g=p.growth;if(g&&g.annex_law){const {law,...rest}=g.annex_law;f.annex=rest;}
  if(g)Object.assign(f,{preset:g.preset,law:g.annex_law?.law??g.law??f.law,c:g.c??null,n:g.n??null,walker_m:g.walker_m??0,threshold_mode:g.threshold_mode??f.threshold_mode,threshold:g.threshold??0,min_load_factor:g.min_load_factor??0,target_cycles:g.target_cycles,required_cycles:g.required_cycles??null,life_margin:g.life_margin??1,
    block_text:(g.blocks||[]).map(b=>`${b.cycles}, ${b.min_factor}, ${b.max_factor}`).join('\n'),block_source:g.block_source||''});
  const t=p.time_law;if(t)Object.assign(f,{scc_term:!!g,equation:t.equation,d:t.d,tn:t.n??0,k_threshold:t.k_threshold??0,k_upper:t.k_upper??null,elapsed_hours:t.elapsed_hours??0,sustained_load_factor:t.sustained_load_factor??1});
  if(p.cycle_period_hours)f.cycle_period_hours=p.cycle_period_hours;if(p.target_hours)f.target_hours=p.target_hours;if(p.required_hours)f.required_hours=p.required_hours;
  return f;
}
// ---------------------------------------------------------------- sphere cracks (9B.6 / 9C.6)
function sphForm(){
  const i=state.inputs;
  if(!state.sphForm)state.sphForm={unit_system:i.unit_system,shape:'semi_elliptical',surface:'inside',loading:'pressure',inside_radius:i.inside_radius,thickness:i.thickness,depth:i.depth,half_length:i.half_length,
    pressure:i.pressure,stress:[0,0,0,0,0],membrane_stress:0,bending_stress:0,crack_face_pressure:i.pressure,residual:[0,0,0,0,0],
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.sphForm;
}
function sphView(){
  const f=sphForm(),r=state.sphResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="sp-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="sp-${k}" data-sp="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="sp-${k}">${esc(label)}</label><select id="sp-${k}" data-sp-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(S)}), x/t from the cracked surface</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="sp-${key}-${i}">σ${i}</label><input id="sp-${key}-${i}" data-sp-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  const tw=f.shape==='through_wall',semi=f.shape==='semi_elliptical',stressForm=f.loading!=='pressure';
  const loads=tw?[['pressure','Internal pressure · Eq. 9B.205 (Gp)'],['membrane_bending','Membrane and bending stress · Eq. 9B.203']]:[['pressure',`Internal pressure · ${semi?'KSSCCE1':'KSSCCL1'}`],['polynomial',`Stress polynomial · ${semi?'KSSCCE2':'KSSCCL2'}`]];
  const solution=tw?'KSTC / RSTC':semi?(stressForm?'KSSCCE2 / RSSCCE2':'KSSCCE1 / RSSCCE1'):(stressForm?'KSSCCL2 / RSSCCL2':'KSSCCL1 / RSSCCL1');
  const basis=tw?'a through-wall crack (9B.6.1, Figure 9B.21, Tables 9B.16/9B.17 · PDF 554, 717–718) with reference stress 9C.6.1 (Eq. 9C.47, Mt from Eq. 9C.15)'
    :semi?'a circumferential semi-elliptical surface crack (9B.6.5/9B.6.6, Figure 9B.23, Tables 9B.19/9B.20 · PDF 555–556, 721–740) with reference stress 9C.6.5/9C.6.6 (Eq. 9C.85, Ms from Eqs. 9C.18/9C.15)'
    :'a circumferential 360° surface crack (9B.6.2/9B.6.3, Figure 9B.22, Table 9B.18 · PDF 554–555, 719–720) with reference stress 9C.6.2/9C.6.3 (Eq. 9C.64)';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Sphere crack · ${solution}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <p class="plain-note" id="sp-basis">A crack in a spherical shell: ${basis}. Pressure forms use Pm and Pb from Eqs. 9C.109/9C.110 and include crack-face pressure for an inside crack. Applicability is not established.</p>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('shape','Crack shape',[['semi_elliptical','Surface crack, semi-elliptical (length 2c)'],['360','Surface crack, 360°'],['through_wall','Through-wall crack (length 2c)']])}
    ${tw?'':sel('surface','Crack surface',[['inside','Inside surface'],['outside','Outside surface']])}${sel('loading','Primary loading',loads)}
    ${num('inside_radius','Inside radius, Ri',L)}${num('thickness','Thickness, t',L)}${tw?'':num('depth','Crack depth, a',L)}${f.shape==='360'?'':num('half_length','Half crack length, c',L)}${f.loading==='pressure'?num('pressure','Internal pressure, p',S):''}
    ${f.loading==='polynomial'?coeffs('stress','Primary stress σ0–σ4')+(f.surface==='inside'?num('crack_face_pressure','Crack-face pressure, pc',S):''):''}
    ${f.loading==='membrane_bending'?num('membrane_stress','Membrane stress, σm',S)+num('bending_stress','Bending stress, σb (tension at the inside surface)',S)+num('crack_face_pressure','Crack-face pressure, pc',S):''}
    ${coeffs('residual','Residual stress σ0–σ4 (optional)')}${num('yield_strength','Yield strength',S)}${kmatNum('sp',f)}
    ${sel('deepest_constraint',tw?'Inside surface':'Deepest point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${f.shape==='360'?'':sel('tip_constraint',tw?'Outside surface':'Surface point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="sp-source">Input source / notes</label><input id="sp-source" data-sp="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="sp-run" class="button primary">Calculate</button><button type="button" id="sp-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="sp-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="sp-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="sp-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('sphere',r)}${r?sphResult(r)+limitsTable('sp-limits','sp',r.limits)+toolSaveBar('sphere'):'<div class="empty-result">Enter the geometry and loading, then calculate.</div>'}</div></div></div>`;
}
function sphResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={deepest:'Deepest point',surface:'Surface point',inside_surface:'Inside surface',outside_surface:'Outside surface'};
  const gtext=g=>'Gp' in g?`${fx(g.G0)} / ${fx(g.G1)} / ${fx(g.Gp)}`:`${fx(g.G0)} / ${fx(g.G1)} / ${fx(g.G2)} / ${fx(g.G3)} / ${fx(g.G4)}`;
  return `<div class="card-body"><p class="plain-note" id="sp-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · t/Ri = ${fx(r.t_over_ri,4)}${r.a_over_t!=null?` · a/t = ${fx(r.a_over_t,4)}`:''}${r.a_over_c!=null?` · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}`:''}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>${r.shape==='through_wall'?'G0 / G1 / Gp':'G0 … G4'}</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${gtext(p.g)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>`;
}
function bindSph(){
  const f=sphForm();
  document.querySelectorAll('[data-sp]').forEach(el=>el.oninput=()=>{const k=el.dataset.sp;f[k]=toolValue(el,f);staleTool('sphResult');});
  document.querySelectorAll('[data-sp-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.spCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('sphResult');});
  document.querySelectorAll('[data-sp-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.spSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,Kc=v=>v==null?v:toSI?v*0.006894757293168361*0.0254**0.5:v/(0.006894757293168361*0.0254**0.5);
      for(const k2 of ['inside_radius','thickness','depth','half_length'])f[k2]=Lc(f[k2]);for(const k2 of ['pressure','crack_face_pressure','yield_strength','membrane_stress','bending_stress'])f[k2]=Sc(f[k2]);
      f.stress=f.stress.map(Sc);f.residual=f.residual.map(Sc);f.toughness=Kc(f.toughness);}
    f[k]=el.value;
    if(k==='shape'){if(el.value==='through_wall'&&f.loading==='polynomial')f.loading='membrane_bending';if(el.value!=='through_wall'&&f.loading==='membrane_bending')f.loading='polynomial';}
    state.sphResult=null;render();});
  $('#sp-from-assessment').onclick=()=>{state.sphForm=null;state.sphResult=null;render();};
  $('#sp-run').onclick=()=>perform(async()=>{
    const tw=f.shape==='through_wall',pressure=f.loading==='pressure';
    const body={unit_system:f.unit_system,shape:f.shape,surface:tw?'inside':f.surface,loading:f.loading,inside_radius:f.inside_radius,thickness:f.thickness,depth:tw?null:f.depth,half_length:f.shape==='360'?null:f.half_length,
      pressure:pressure?(f.pressure||0):0,stress:f.loading==='polynomial'?f.stress:null,membrane_stress:f.loading==='membrane_bending'?(f.membrane_stress||0):0,bending_stress:f.loading==='membrane_bending'?(f.bending_stress||0):0,
      crack_face_pressure:!pressure&&(tw||f.surface==='inside')?(f.crack_face_pressure||0):0,residual_profile:f.residual.some(v=>v)?f.residual:null,
      yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.sphResult=await api('/api/sphere-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- flat plate cracks (9B.3 / 9C.3)
function plForm(){
  const i=state.inputs;
  if(!state.plForm)state.plForm={unit_system:i.unit_system,shape:'semi_elliptical',loading:'membrane_bending',thickness:i.thickness,depth:i.depth,half_length:i.half_length,half_width:null,
    membrane_stress:0,bending_stress:0,stress:[0,0,0,0,0],crack_face_pressure:0,residual:[0,0,0,0,0],restraint:'pin_jointed',
    coefficients:'note_h_table_9b_12',width_correction:'eq_9b_19',shell:'none',inside_radius:i.inside_radius,
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.plForm;
}
function plView(){
  const f=plForm(),r=state.plResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="pl-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="pl-${k}" data-pl="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="pl-${k}">${esc(label)}</label><select id="pl-${k}" data-pl-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(S)}), x/t from the cracked surface</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="pl-${key}-${i}">σ${i}</label><input id="pl-${key}-${i}" data-pl-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  const tw=f.shape==='through_wall',inf=f.shape==='infinite',semi=f.shape==='semi_elliptical',poly=f.loading==='polynomial';
  const solution=tw?'KPTC / RPTC':inf?'KPSCL1 / RPSCL1':poly?'KPSCE2 / RPSCE2':'KPSCE1 / RPSCE1';
  const basis=tw?'a through-wall crack (9B.3.1, Eqs. 9B.8–9B.11, Figure 9B.1) with reference stress 9C.3.1 (Eq. 9C.27)'
    :inf?'an infinite-length surface crack (9B.3.2, Eq. 9B.12, G from the equation form of Table 9B.2, Figure 9B.2(b)) with reference stress 9C.3.2 (Eq. 9C.31, α = a/t)'
    :poly?'a semi-elliptical surface crack with a fourth-order stress polynomial (9B.3.5, Eq. 9B.43; G0/G1 from Table 9B.12 at t/Ri = 0 per 9B.3.5.2(h), G2–G4 from 9B.14.3, Figure 9B.2(a)) with reference stress 9C.3.5'
    :'a semi-elliptical surface crack under membrane and bending stress (9B.3.4, Newman–Raju Eqs. 9B.14–9B.40, Figure 9B.2(a)) with reference stress 9C.3.4';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Plate crack · ${solution}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <p class="plain-note" id="pl-basis">A crack in a flat plate: ${basis}. W is the half-width from the crack centre line; leave it blank for an infinite plate (f<sub>w</sub> = 1). Crack-face pressure is added to the membrane stress in K. Applicability is not established.</p>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('shape','Crack shape',[['semi_elliptical','Surface crack, semi-elliptical (length 2c)'],['infinite','Surface crack, infinite length'],['through_wall','Through-wall crack (length 2c)']])}
    ${semi?sel('loading','Primary loading',[['membrane_bending','Membrane and bending stress · KPSCE1'],['polynomial','Stress polynomial · KPSCE2']]):''}
    ${num('thickness','Thickness, t',L)}${tw?'':num('depth','Crack depth, a',L)}${inf?'':num('half_length','Half crack length, c',L)+num('half_width','Plate half-width, W (blank = infinite)',L)}
    ${poly||inf?coeffs('stress','Primary stress σ0–σ4'):num('membrane_stress','Membrane stress, σm',S)+num('bending_stress','Bending stress, σb (tension at the cracked surface)',S)}${num('crack_face_pressure','Crack-face pressure, pc',S)}
    ${coeffs('residual','Residual stress σ0–σ4 (optional)')}${num('yield_strength','Yield strength',S)}${kmatNum('pl',f)}
    ${semi?sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Negligible restraint, pin-jointed · Eq. 9C.31 (conservative)'],['bending_restraint','Bending restraint · Eq. 9C.30 with g (9C.32)'],['normal_restraint','Normal bending restraint · Eq. 9C.30 with g = 1']]):''}
    ${semi?sel('coefficients','G0–G4 for the polynomial and residual terms (9B.3.5.2)',[['note_h_table_9b_12','Note (h): 9B.5.11 at t/Ri = 0 (Table 9B.12)'],['table_9b_3','Table 9B.3 fits (0.2 ≤ a/c ≤ 1; Eqs. 9B.46/9B.47 below 0.2)']]):''}
    ${semi&&!poly?sel('width_correction','Finite-width factor for the membrane term (9B.3.4.2(e))',[['eq_9b_19','Eq. 9B.19 (same as the bending term)'],['eq_9b_41','Eqs. 9B.41/9B.42 (finite-width plate, less conservative)']]):''}
    ${semi?sel('shell','Shell modification (9B.3.4.2(d), Ri/t > 10)',[['none','None (flat plate)'],['cylinder_longitudinal','Cylinder, longitudinal crack: Ms applied, fw = 1'],['cylinder_circumferential','Cylinder, circumferential crack: Ms applied, fw = 1'],['sphere','Sphere: Ms applied, fw = 1']]):''}${semi&&f.shell!=='none'?num('inside_radius','Inside radius, Ri',L):''}
    ${sel('deepest_constraint',tw?'Crack tip':'Deepest point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${semi?sel('tip_constraint','Surface point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']]):''}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="pl-source">Input source / notes</label><input id="pl-source" data-pl="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="pl-run" class="button primary">Calculate</button><button type="button" id="pl-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="pl-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="pl-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="pl-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('plate',r)}${r?plResult(r)+toolSaveBar('plate'):'<div class="empty-result">Enter the geometry and loading, then calculate.</div>'}</div></div></div>`;
}
function plResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={deepest:'Deepest point',surface:'Surface point',tip:'Crack tip'};
  const gtext=g=>'Mb' in g&&!('G0' in g)?`Mb ${fx(g.Mb)} · fw ${fx(g.fw)}`:'Mm' in g?`Mm ${fx(g.Mm)} · Mb ${fx(g.Mb)}`:`${fx(g.G0)} / ${fx(g.G1)} / ${fx(g.G2)} / ${fx(g.G3)} / ${fx(g.G4)}`;
  return `<div class="card-body"><p class="plain-note" id="pl-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)}${r.a_over_t!=null?` · a/t = ${fx(r.a_over_t,4)}`:''}${r.a_over_c!=null?` · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}`:''}${r.c_over_w!=null?` · c/W = ${fx(r.c_over_w,4)}`:''}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}${ref.restraint?', '+esc(ref.restraint.replace('_',' ')):''}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>Factors</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${gtext(p.g)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>
    ${r.limits?`<div class="scroll-table"><table class="trace-table" id="pl-limits"><thead><tr><th>Clause</th><th>Condition</th><th>Value</th><th>Status</th></tr></thead><tbody>${r.limits.map(l=>`<tr data-pl-limit="${esc(l.clause)}"><td class="mono">${esc(l.clause)}</td><td>${esc(l.condition)}</td><td class="mono">${l.value==null?'—':typeof l.value==='number'?fx(l.value,4):esc(String(l.value))}</td><td>${l.satisfied?'satisfied':'not satisfied'}${l.note?` · ${esc(l.note)}`:''}</td></tr>`).join('')}</tbody></table></div>`:''}`;
}
function bindPl(){
  const f=plForm();
  document.querySelectorAll('[data-pl]').forEach(el=>el.oninput=()=>{const k=el.dataset.pl;f[k]=toolValue(el,f);staleTool('plResult');});
  document.querySelectorAll('[data-pl-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.plCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('plResult');});
  document.querySelectorAll('[data-pl-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.plSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,Kc=v=>v==null?v:toSI?v*0.006894757293168361*0.0254**0.5:v/(0.006894757293168361*0.0254**0.5);
      for(const k2 of ['thickness','depth','half_length','half_width'])f[k2]=Lc(f[k2]);for(const k2 of ['crack_face_pressure','yield_strength','membrane_stress','bending_stress'])f[k2]=Sc(f[k2]);
      f.stress=f.stress.map(Sc);f.residual=f.residual.map(Sc);f.toughness=Kc(f.toughness);}
    f[k]=el.value;
    if(k==='shape'){if(el.value==='infinite')f.loading='polynomial';if(el.value==='through_wall')f.loading='membrane_bending';}
    state.plResult=null;render();});
  $('#pl-from-assessment').onclick=()=>{state.plForm=null;state.plResult=null;render();};
  $('#pl-run').onclick=()=>perform(async()=>{
    const tw=f.shape==='through_wall',inf=f.shape==='infinite',poly=inf||f.loading==='polynomial';
    const body={unit_system:f.unit_system,shape:f.shape,loading:inf?'polynomial':tw?'membrane_bending':f.loading,thickness:f.thickness,depth:tw?null:f.depth,half_length:inf?null:f.half_length,
      half_width:inf||!f.half_width?null:f.half_width,membrane_stress:poly?0:(f.membrane_stress||0),bending_stress:poly?0:(f.bending_stress||0),stress:poly?f.stress:null,
      crack_face_pressure:f.crack_face_pressure||0,residual_profile:f.residual.some(v=>v)?f.residual:null,restraint:f.restraint,
      ...(f.shape==='semi_elliptical'?{coefficients:f.coefficients||'note_h_table_9b_12',width_correction:(f.loading==='membrane_bending'&&f.width_correction)||'eq_9b_19',shell:f.shell||'none',...(f.shell&&f.shell!=='none'?{inside_radius:f.inside_radius}:{})}:{}),
      yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.plResult=await api('/api/plate-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// A tool input changed: drop the stored result and mark the displayed result stale at once, without re-rendering, so the
// edited field keeps focus. The old status, FAD and any figure of the old dimensions are removed (Codex review 0.53.0, F2).

// ---------------------------------------------------------------- immutable tool-run records (P1-4)
if(document.addEventListener)document.addEventListener('click',e=>{
  const button=e.target&&e.target.closest?e.target.closest('[data-save-tool]'):null;
  if(button)saveToolRun(button);
  const fix=e.target&&e.target.closest?e.target.closest('[data-profile-fix]'):null;                 // 0.99.77 (F2-5c): offered wherever the refusal appears
  if(fix){applyProfileFix(fix.dataset.profileFix);return;}
  const restore=e.target&&e.target.closest?e.target.closest('#coefficients-restore'):null;
  if(restore&&state.coefficientsKept){state.coefficients=state.coefficientsKept;state.coefficientsKept=null;invalidate();render();status('Manual A0/A1 rows restored');}
});
// P1-4 follow-up: one sentence above every tool's detail tables (numerical check only; the disposition stays not evaluated).
function limitsTable(id,prefix,limits){
  if(!limits||!limits.length)return '';
  const fx=(v,d=4)=>exact(v,d);
  return `<div class="scroll-table"><table class="trace-table" id="${id}"><thead><tr><th>Clause</th><th>Condition</th><th>Value</th><th>Status</th></tr></thead><tbody>${limits.map(l=>`<tr data-${prefix}-limit="${esc(l.clause)}"><td class="mono">${esc(l.clause)}</td><td>${esc(l.condition)}</td><td class="mono">${l.value==null?'—':typeof l.value==='number'?fx(l.value,4):esc(String(l.value))}</td><td>${l.satisfied?'satisfied':'not satisfied'}${l.note?` · ${esc(l.note)}`:''}</td></tr>`).join('')}</tbody></table></div>`;
}
function toolSummary(tool,r){
  if(!r)return '';
  const st=x=>String(x||'').replaceAll('_',' ');
  const inside=x=>x==='within_envelope'?'inside the FAD envelope':x==='outside_envelope'?'outside the FAD envelope':x==='incomplete'?'incomplete (Table 9.3 ξ not available)':st(x);
  const n=(v,d=4)=>v==null?'—':sig(v,d);
  let text;
  if(tool==='coa'){const su=r.surfaces||{},a=k=>su[k]?(su[k].coa??su[k].coa_elastic):null;text=`Crack opening area ${n(a('inside'))} ${r.area_unit} at the inside surface and ${n(a('outside'))} ${r.area_unit} at the outside surface${r.plasticity_factor!=null?`, with the plasticity factor ${n(r.plasticity_factor)} applied`:' (elastic)'}.`;}
  else if(tool==='growth'){const rl=r.remaining_life||{};text=`After ${fmt(r.cycles,0)} cycles the flaw is a = ${n(r.a)} ${r.unit}, c = ${n(r.c)} ${r.unit} (stopped: ${st(r.stop)}); remaining life ${st(rl.status)}${rl.cycles!=null?` at ${fmt(rl.cycles,0)} cycles`:''}.`;}
  else if(tool==='lbb'){const s2=r.steps?.step_2||{},f=r.lbb_flaw||{};text=`Critical through-wall half-length ${n(s2.critical_half_length)} ${r.length_unit}; the LBB flaw c = ${n(f.half_length)} ${r.length_unit} is ${inside(f.fad_status)} (Lr ${n(f.lr)}); leak area at the LBB flaw ${n(r.leak_area_lbb_flaw?.leak_area)} ${r.area_unit}.`;}
  else if(tool==='level1'){text=`Level 1 screening: measured length ${n(r.measured_length)} ${r.length_unit} against the allowable ${n(r.allowable_length)} ${r.length_unit} (curve ${esc(String(r.material_curve))}, Tref ${n(r.reference_temperature)} ${r.temperature_unit}) — ${st(r.status)}${r.blocking?.length?`; ${r.blocking.length} blocking check${r.blocking.length>1?'s':''}`:''}.`;}
  else{
    const pts=(r.points||[]).map(p=>[p.position||p.surface,p.fad?.kr]).filter(([,k])=>k!=null);
    if(!pts.length&&r.fad?.kr!=null)pts.push(['deepest',r.fad.kr]);
    const status=r.fad_status||r.fad?.status;
    text=`Lr = ${n(r.lr)}${r.lr_max!=null?` (cut-off ${n(r.lr_max)})`:''}; Kr = ${pts.map(([p,k])=>`${n(k)} (${st(p)})`).join(', ')||'—'} — ${inside(status)}.`;
  }
  return `<p class="result-summary" data-tool-summary="${esc(tool)}">${esc(text)} <span class="muted">Numerical check only; disposition not evaluated.</span></p>`;
}
function toolSaveBar(tool){
  const projects=(state.projects||[]).filter(p=>!p.archived_at);
  if(!projects.length)return `<div class="tool-save"><p class="field-help">Create a project (Home) to save this result as an immutable tool-run record.</p></div>`;
  return `<details class="tool-save"><summary>Save to project… (immutable tool-run record)</summary><div class="tool-save-form">
    <label>Project <select data-save-project>${projects.map(p=>`<option value="${esc(p.id)}">${esc(p.name)}</option>`).join('')}</select></label>
    <label>Title <input data-save-title maxlength="200" placeholder="e.g. Nozzle N3 corner crack"></label>
    <button type="button" class="button primary" data-save-tool="${esc(tool)}">Save tool run</button>
    <span class="field-help">The server revalidates the exact request, recalculates and verifies the previewed fingerprint before the atomic save. Reopening never recalculates; disposition stays not evaluated.</span></div></details>`;
}
async function saveToolRun(btn){
  const tool=btn.dataset.saveTool,preview=state.toolPreviews[tool];
  if(!preview){status('Calculate first, then save the fresh result.');return;}
  const wrap=btn.closest('.tool-save');
  const title=(wrap.querySelector('[data-save-title]').value||'').trim()||`${tool} tool run`;
  const project_id=wrap.querySelector('[data-save-project]').value;
  btn.dataset.key||=crypto.randomUUID();   // a retry after a failed save reuses the same key (idempotent)
  btn.disabled=true;
  try{
    const record=await api('/api/tool-runs',{method:'POST',body:JSON.stringify({tool,request:preview.request,title,
      project_id,expected_fingerprint:preview.fingerprint,idempotency_key:btn.dataset.key})});
    delete btn.dataset.key;state.toolRuns=null;
    status(`Saved tool run “${record.title}” (${record.id.slice(0,8)}) to ${record.project_name}. Open it under Records › Tool runs.`);
  }catch(error){showError(error);}
  finally{btn.disabled=false;}
}
function toolRunDetail(r){
  const result=r.result||{};
  const scalars=Object.entries(result).filter(([k,v])=>['number','string','boolean'].includes(typeof v)
    &&!['fad_svg','fingerprint','tool'].includes(k)&&String(v).length<=120);
  return `<div class="card" id="toolrun-record"><div class="card-head"><h2>${esc(r.title)}</h2><span class="chip">SAVED TOOL RUN · IMMUTABLE</span></div><div class="card-body">
    <p class="plain-note">${esc(r.tool_name)} · saved ${esc(r.created_at)} · project ${esc(r.project_name||r.project_id||'—')} · app ${esc(r.app_version)} · record ${esc(r.record_version)}${Object.entries(r.calculator_versions||{}).map(([k,v])=>` · ${esc(k)} ${esc(v)}`).join('')}<br>Fingerprint <span class="mono">${esc(r.fingerprint)}</span>${r.source?`<br>Source: ${esc(r.source)}`:''}</p>
    <div class="method-actions"><button type="button" class="button" id="toolrun-back">Back to the list</button>
      <a class="button" href="/api/tool-runs/${esc(r.id)}/report" target="_blank" rel="noopener">Printable report</a><a class="button" href="/api/tool-runs/${esc(r.id)}/report.pdf" target="_blank" rel="noopener">PDF ↓</a><a class="button quiet" id="tool-rerun" href="/api/rerun/tool_run/${esc(r.id)}/report" target="_blank" rel="noopener">Re-run ↗</a>
      <a class="button" href="/api/tool-runs/${esc(r.id)}" target="_blank" rel="noopener" download="tool-run-${esc(r.id.slice(0,8))}.json">Exact JSON</a></div>
    ${result.fad_svg?`<div class="chart-wrap">${result.fad_svg}</div>`:''}
    <div id="review-card" data-type="tool_run" data-id="${esc(r.id)}"></div><div id="comments-card" data-type="tool_run" data-id="${esc(r.id)}"></div>
    <div class="scroll-table"><table class="trace-table"><tbody>${scalars.map(([k,v])=>`<tr><td>${esc(k)}</td><td class="mono">${esc(String(v))}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${(result.notes||[]).map(esc).join('<br>')}</div>
    <p class="field-help">Shown from the stored record — nothing is recalculated. A tool run is a numerical result with its original scope (disposition not evaluated), not an engineering approval.</p></div></div>`;
}
function toolRunsView(){
  if(state.toolRunOpen)return toolRunDetail(state.toolRunOpen);
  const list=state.toolRuns,projects=state.projects||[];
  return `<div class="card" id="toolruns-card"><div class="card-head"><h2>Saved tool runs</h2><span class="chip">IMMUTABLE RECORDS</span></div><div class="card-body">
    <p class="plain-note">Calculator results saved to a project as permanent records. Each save rechecked and recalculated the exact inputs and confirmed the result matches the preview; reopening reads the stored record only.</p>
    <div class="field-grid"><div><label for="toolruns-project">Project</label><select id="toolruns-project">${[`<option value="">All projects</option>`,...projects.map(p=>`<option value="${esc(p.id)}" ${state.toolRunsProject===p.id?'selected':''}>${esc(p.name)}</option>`)].join('')}</select></div></div>
    ${list?list.items.length?`<div class="scroll-table"><table class="trace-table" id="toolruns-table"><thead><tr><th>Saved (UTC)</th><th>Title</th><th>Tool</th><th>Project</th><th>FAD status</th><th></th></tr></thead><tbody>${list.items.map(r=>`<tr><td class="mono">${esc(r.created_at.slice(0,19).replace('T',' '))}</td><td>${esc(r.title)}</td><td>${esc(r.tool_name)}</td><td>${esc(r.project_name||'—')}</td><td>${esc(r.fad_status?String(r.fad_status).replaceAll('_',' '):'—')}</td><td><button type="button" class="button" data-open-tool-run="${esc(r.id)}">Open</button></td></tr>`).join('')}</tbody></table></div><p class="field-help">${list.total} saved tool run(s)${list.total>list.items.length?` · showing the latest ${list.items.length}`:''}.</p>`:'<div class="empty-result">No saved tool runs yet. Calculate in any tool tab and use “Save to project…”.</div>':'<div class="empty-result">Loading saved tool runs…</div>'}
  </div></div>`;
}
function bindToolRuns(){
  const back=$('#toolrun-back');
  if(back){back.onclick=()=>{state.toolRunOpen=null;render();};return;}
  const select=$('#toolruns-project');
  if(select)select.onchange=()=>{state.toolRunsProject=select.value;state.toolRuns=null;render();};
  document.querySelectorAll('[data-open-tool-run]').forEach(b=>b.onclick=()=>perform(async()=>{
    state.toolRunOpen=await api('/api/tool-runs/'+b.dataset.openToolRun);render();
  }));
  if(!state.toolRuns)perform(async()=>{
    state.toolRuns=await api('/api/tool-runs'+(state.toolRunsProject?`?project_id=${encodeURIComponent(state.toolRunsProject)}`:''));
    render();
  });
}

const STALE_TARGETS={multipleFlawResult:['multiple-flaw-result'],growthResult:['growth-result'],throughWallResult:['tw-result'],level1Result:['l1-result'],
  circResult:['cc-result','cc-figure-card'],lcResult:['lc-result','lc-figure-card'],chResult:['ch-result'],teResult:['te-result'],glResult:['gl-result'],lbbResult:['lbb-result'],infiniteResult:['inf-result'],coaResult:['coa-result'],sphResult:['sp-result','sp-figure-card'],
  plResult:['pl-result','pl-figure-card'],phResult:['ph-result','ph-figure-card'],brResult:['br-result','br-figure-card'],rgResult:['rg-result','rg-figure-card'],fwResult:['fw-result','fw-figure-card'],wfResult:['wf-result','wf-figure-card'],saResult:['sa-result'],nzResult:['nz-result','nz-figure-card'],emResult:['em-result','em-figure-card']};
function staleTool(key){
  state[key]=null;
  for(const id of STALE_TARGETS[key]||[]){
    const el=document.getElementById(id);
    if(!el||el.dataset.stale)continue;
    if(id.endsWith('figure-card')){el.remove();continue;}
    el.dataset.stale='1';
    const head=el.querySelector(':scope > .card-head');
    if(head){const chip=head.querySelector('.chip');if(chip){chip.textContent='INPUTS CHANGED';chip.classList.add('amber');}while(head.nextSibling)head.nextSibling.remove();}
    else el.innerHTML='';
    el.insertAdjacentHTML('beforeend','<div class="empty-result" data-stale-note>Inputs changed since the last calculation. Calculate again for current results.</div>');
  }
}
// ---------------------------------------------------------------- Annex 9B.2 / 9C.2 stress analysis (0.98.4)
function saForm(){
  const i=state.inputs;
  if(!state.saForm)state.saForm={unit_system:i.unit_system,use_profile:true,profile_kind:'points',thickness:i.thickness,points:'',c0:0,c1:0,c2:0,c3:0,c4:0,misalignment_rb:null,
    use_net_section:false,ns_sigma5:0,ns_sigma6:0,ns_inside_radius:i.inside_radius,ns_x_over_t:0,ns_xg:0,ns_yg:0,
    use_shell:true,component:'cylinder_longitudinal',inside_radius:i.inside_radius,depth:i.depth,half_length:i.half_length,c_factor:0.85,crack_area:null,reference_area:null,
    use_collapse:false,yield_strength:i.yield_strength,sigma_ref:null,load:null,yield_load:null,kr:null,lr_max:1,solution:'',gross_collapse_load:null,cracked_section_collapse_load:null,source:''};
  return state.saForm;
}
function saView(){
  const f=saForm(),r=state.saResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi';
  const num=(k,label,unit)=>`<div><label for="sa-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="sa-${k}" data-sa="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="sa-${k}">${esc(label)}</label><select id="sa-${k}" data-sa-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const chk=(k,label)=>`<div class="wide"><label><input type="checkbox" id="sa-${k}" data-sa-check="${k}" ${f[k]?'checked':''}> ${esc(label)}</label></div>`;
  const fx=(v,d=5)=>v==null?'—':exact(v,d);
  const prof=f.use_profile?`${sel('profile_kind','Stress distribution normal to the crack',[['points','Entered through-wall points (Eqs. 9B.1/9B.2; fourth-order fit with five or more points)'],['polynomial','Fourth-order polynomial σ0 … σ4 (Eqs. 9B.3–9B.5)']])}${num('thickness','Thickness, t',L)}
    ${f.profile_kind==='points'?`<div class="wide"><label for="sa-points">Points "x, σ" per line (x from the cracked surface, first at 0, last at t)</label><textarea id="sa-points" data-sa="points" rows="4">${esc(f.points||'')}</textarea></div>`:[0,1,2,3,4].map(i=>num('c'+i,'σ'+i,S)).join('')}
    ${num('misalignment_rb','Misalignment ratio Rb (Eq. 9B.7, optional; from Part 8)','')}${chk('use_net_section','Net-section terms of Eq. 9B.6 (circumferential crack: σ5·yg/(Ri + t) + σ6·xg/(Ri + t) at x/t and (xg, yg))')}
    ${f.use_net_section?`${num('ns_sigma5','σ5 (net-section bending)',S)}${num('ns_sigma6','σ6',S)}${num('ns_inside_radius','Inside radius Ri for Eq. 9B.6',L)}${num('ns_x_over_t','Position x/t (0 to 1)','')}${num('ns_xg','xg',L)}${num('ns_yg','yg',L)}`:''}`:'';
  const shell=f.use_shell?`${sel('component','Shell and through-wall crack',[['cylinder_longitudinal','Cylinder · longitudinal crack (Eqs. 9C.8–9C.13)'],['cylinder_circumferential','Cylinder · circumferential crack (Eq. 9C.14)'],['sphere','Sphere (Eqs. 9C.15/9C.16)']])}
    ${num('inside_radius','Inside radius, Ri',L)}${num('half_length','Crack half-length, c',L)}${num('depth','Surface-crack depth, a (blank = through-wall only)',L)}${num('c_factor','Eq. 9C.17 area factor C (1.0 rectangular, 0.67 parabolic, 0.85 fit)','')}
    ${num('crack_area','Crack area A for Eq. 9C.21 (optional, with the reference area)',L+'²')}${num('reference_area','Reference area A0 (t × 2c for a uniform wall)',L+'²')}`:'';
  const coll=f.use_collapse?`${num('yield_strength','Yield strength, σys',S)}${num('sigma_ref','Reference stress, σref (Eq. 9C.25)',S)}${num('load','or applied load P (Eq. 9C.24)','')}${num('yield_load','and yield load Ply','')}
    ${num('kr','Kr of the assessment point (Figure 9C.1 zone, optional)','')}${num('lr_max','Lr cut-off, Lr(max)','')}<div><label for="sa-solution">Reference-stress solution (collapse type, optional)</label><input id="sa-solution" data-sa="solution" maxlength="20" value="${esc(f.solution||'')}"></div>
    ${num('gross_collapse_load','Gross collapse load away from the crack (9C.2.5.4, optional)','')}${num('cracked_section_collapse_load','Collapse load of the cracked section','')}`:'';
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Stress analysis · Annex 9B.2 / 9C.2</h2><span class="chip amber">HELPERS · NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="sa-basis"><p class="method-line">Membrane and bending stresses from a through-wall distribution, surface correction (bulging) factors, the load ratio and the Figure 9C.1 failure regions. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>Stress distributions (9B.2.2/9C.2.2): statically equivalent membrane and bending stresses of entered points by Eqs. 9B.1/9B.2 (piecewise-linear σ(x)), the fourth-order fit of Eq. 9B.3 (least squares, EDR-E12) with Eqs. 9B.4/9B.5, the Eq. 9B.6 net-section terms and Eq. 9B.7 misalignment bending. Surface correction (9B.2.3/9C.2.3): λ (9C.7); Mt by the recommended data fits (9C.8 longitudinal, 9C.14 circumferential, 9C.15 sphere) with the approximate (9C.9/9C.10, 9C.16), upper-bound (9C.11) and general G0/Gp (9C.12/9C.13) forms for comparison; surface cracks by Ms<sup>L</sup> (9C.17) and Ms<sup>NS</sup> (9C.18–9C.21), net section recommended (9C.23). Load ratio (9C.24–9C.26); the Figure 9C.1 zones with boundaries read from the figure (EDR-C106); the collapse type of each reference-stress solution (9C.2.5.2, EDR-C107); the structural cut-off (9C.2.5.4). Nothing here evaluates acceptance.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${chk('use_profile','Stress distribution (9B.2.2)')}${prof}${chk('use_shell','Surface correction factors (9C.2.3)')}${shell}${chk('use_collapse','Load ratio and collapse (9C.2.4 / 9C.2.5)')}${coll}
    <div class="wide"><label for="sa-source">Input source / notes</label><input id="sa-source" data-sa="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="sa-run" class="button primary">Calculate</button><button type="button" id="sa-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack"><div class="card" id="sa-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?'CALCULATED':'NOT CALCULATED'}</span></div>${r?saResult(r,L,S)+toolSaveBar('stress_analysis'):'<div class="empty-result">Tick the blocks you need, enter their inputs, then calculate.</div>'}</div></div></div>`;
}
function saResult(r,L,S){
  const fx=(v,d=5)=>v==null?'—':exact(v,d);
  let html='<div class="card-body">';
  if(r.profile){const p=r.profile,fit=p.fit;html+=`<p class="plain-note" id="sa-profile"><b>Stress distribution (${esc(p.kind)}):</b> σm = ${fx(p.membrane,6)} ${esc(S)}, σb = ${fx(p.bending,6)} ${esc(S)} (${esc(p.integrated.method)}, Eqs. ${esc(p.integrated.equations.join('/'))})${fit?`<br>Fourth-order fit (Eq. 9B.3): σ0…σ4 = ${fit.coefficients.map(c=>fx(c,5)).join(', ')} · max |error| ${fx(fit.max_abs_error,3)} · Eqs. 9B.4/9B.5: σm = ${fx(fit.membrane,6)}, σb = ${fx(fit.bending,6)}`:''}${p.net_section?`<br>Eq. 9B.6 at x/t = ${fx(p.net_section.x_over_t,3)}, (xg, yg) = (${fx(p.net_section.xg,4)}, ${fx(p.net_section.yg,4)}): σ = ${fx(p.net_section.value,6)} ${esc(S)}`:''}${p.misalignment?`<br>Eq. 9B.7: σb = σm·Rb = ${fx(p.misalignment.bending,6)} ${esc(S)} (Rb = ${fx(p.misalignment.rb,4)})`:''}<br>${p.notes.map(esc).join('<br>')}</p>`;}
  if(r.shell){const s=r.shell,tw=s.through_wall;html+=`<p class="plain-note" id="sa-shell"><b>Surface correction (${esc(s.component.replaceAll('_',' '))}):</b> λ = ${fx(s.lambda,5)} (9C.7) · Mt = ${fx(tw.fit.value,5)} (Eq. ${esc(tw.fit.equation)}, recommended)${tw.approximate?` · approximate ${fx(tw.approximate.value,5)} (${esc(tw.approximate.equation)})`:''}${tw.upper_bound?` · upper bound ${fx(tw.upper_bound.value,5)} (9C.11)`:''}<br>General form (9C.12/9C.13): inside ${tw.general.inside.available?`G0 = ${fx(tw.general.inside.mt_membrane,5)}${tw.general.inside.mt_pressure!=null?`, Gp = ${fx(tw.general.inside.mt_pressure,5)}`:''}`:esc(tw.general.inside.reason)}; outside ${tw.general.outside.available?`G0 = ${fx(tw.general.outside.mt_membrane,5)}${tw.general.outside.mt_pressure!=null?`, Gp = ${fx(tw.general.outside.mt_pressure,5)}`:''}`:esc(tw.general.outside.reason)}${s.surface?`<br><b>Surface crack</b> a/t = ${fx(s.surface.a_over_t,4)} · λa = ${fx(s.surface.lambda_a,5)} (9C.19) · Mt(λa) = ${fx(s.surface.mt_lambda_a,5)} · Ms<sup>L</sup> = ${fx(s.surface.local.value,5)} (9C.17, C = ${fx(s.surface.c_factor,3)}) · Ms<sup>NS</sup> = ${fx(s.surface.net_section.value,5)} (9C.18, recommended) · elliptical ${fx(s.surface.net_section_elliptical.value,5)} (9C.20)${s.surface.net_section_areas?` · areas ${fx(s.surface.net_section_areas.value,5)} (9C.21)`:''}<br>${esc(s.surface.comparison)}`:''}<br>${s.notes.map(esc).join('<br>')}</p>`;}
  if(r.collapse){const c=r.collapse;html+=`<p class="plain-note" id="sa-collapse"><b>Load ratio:</b> σref = ${fx(c.sigma_ref,6)} ${esc(S)} · Lr = ${fx(c.lr,5)} (Eq. 9C.25${c.load_ratio_from_loads!=null?`; P/Ply = ${fx(c.load_ratio_from_loads,5)}, Eqs. 9C.24/9C.26`:''}) · cut-off ${fx(c.lr_max,3)}${c.zone?`<br><b>Figure 9C.1:</b> ${esc(c.zone.title)} · ${c.zone.acceptable?'inside the acceptable region':'outside the acceptable region'}${c.zone.plasticity_enhancement!=null?` · plasticity enhancement 1 − Kr(line) = ${fx(c.zone.plasticity_enhancement,4)}`:''}`:''}${c.collapse_type?`<br><b>Collapse type (9C.2.5.2):</b> ${esc(c.collapse_type.solution)} · ${esc(c.collapse_type.type.replaceAll('_',' '))} — ${esc(c.collapse_type.basis)}`:''}${c.structural_cutoff?`<br><b>Structural cut-off (9C.2.5.4):</b> ${fx(c.structural_cutoff.value,4)} · ${esc(c.structural_cutoff.note)}`:''}<br>${c.notes.map(esc).join('<br>')}</p>`;}
  html+=`<div class="source-note">Eqs. ${esc(r.equations.join(', '))}<br>${r.notes.map(esc).join('<br>')}</div><details class="method-notes" id="sa-guidance"><summary>Annex 9B.1–9B.2 and 9C.1–9C.2 guidance recorded with this result</summary><p>${r.guidance.map(g=>`<b>${esc(g.clause)}</b> ${esc(g.statement)}`).join('<br>')}</p></details></div>`;
  return html;
}
function saPoints(text){
  return String(text||'').split(/\n+/).map(l=>l.trim()).filter(Boolean).map(l=>l.split(/[,\s;]+/).map(Number));
}
function bindSa(){
  const f=saForm();
  document.querySelectorAll('[data-sa]').forEach(el=>el.oninput=()=>{const k=el.dataset.sa;f[k]=el.tagName==='TEXTAREA'?el.value:toolValue(el,f);staleTool('saResult');});
  document.querySelectorAll('[data-sa-select]').forEach(el=>el.onchange=()=>{f[el.dataset.saSelect]=el.value;state.saResult=null;render();});
  document.querySelectorAll('[data-sa-check]').forEach(el=>el.onchange=()=>{f[el.dataset.saCheck]=el.checked;state.saResult=null;render();});
  $('#sa-from-assessment').onclick=()=>{state.saForm=null;state.saResult=null;render();};
  $('#sa-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,source:f.source||''};
    if(f.use_profile){body.profile={kind:f.profile_kind,thickness:f.thickness,...(f.profile_kind==='points'?{points:saPoints(f.points)}:{coefficients:[0,1,2,3,4].map(i=>f['c'+i]||0)}),...(f.misalignment_rb!=null?{misalignment_rb:f.misalignment_rb}:{}),
      ...(f.use_net_section?{net_section:{sigma5:f.ns_sigma5||0,sigma6:f.ns_sigma6||0,inside_radius:f.ns_inside_radius,x_over_t:f.ns_x_over_t||0,xg:f.ns_xg||0,yg:f.ns_yg||0}}:{})};}
    if(f.use_shell){body.shell={component:f.component,inside_radius:f.inside_radius,thickness:f.thickness,half_length:f.half_length,c_factor:f.c_factor??0.85,...(f.depth!=null?{depth:f.depth}:{}),
      ...(f.crack_area!=null&&f.reference_area!=null?{crack_area:f.crack_area,reference_area:f.reference_area}:{})};}
    if(f.use_collapse){body.collapse={yield_strength:f.yield_strength,lr_max:f.lr_max??1,solution:f.solution||''};for(const k of ['sigma_ref','load','yield_load','kr','gross_collapse_load','cracked_section_collapse_load'])if(f[k]!=null)body.collapse[k]=f[k];}
    state.saResult=await api('/api/stress-analysis',{method:'POST',body:JSON.stringify(body)});render();status('Stress analysis calculated · FFS acceptance not evaluated');
  });
}
// ---------------------------------------------------------------- the 9B.14 weight-function solutions (arbitrary stress)
const WF_FAMILIES=[['plate_semi','Plate · semi-elliptical · KPSCE3'],['plate_infinite','Plate · infinite length · KPSCL2'],
  ['cyl_long_semi','Cylinder · longitudinal semi-elliptical · KCSCLE3'],['cyl_long_infinite','Cylinder · longitudinal infinite · KCSCLL3'],
  ['cyl_circ_semi','Cylinder · circumferential semi-elliptical · KCSCCE3'],['cyl_circ_360','Cylinder · circumferential 360° · KCSCCL3'],
  ['sphere_semi','Sphere · semi-elliptical · KSSCCE3'],['sphere_360','Sphere · 360° · KSSCCL3']];
function wfForm(){
  const i=state.inputs;
  if(!state.wfForm)state.wfForm={unit_system:i.unit_system,family:'plate_semi',surface:'inside',inside_radius:i.inside_radius,thickness:i.thickness,
    depth:i.depth,half_length:i.half_length,half_width:null,pressure:0,restraint:'pin_jointed',plate_coefficients:'table_9b_12',crack_front_angle:null,
    rows:[[0,0],[0.25,0],[0.5,0],[0.75,0],[1,0]],residual_stress:0,
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.wfForm;
}
function wfView(){
  const f=wfForm(),r=state.wfResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const fam=f.family,semi=fam.endsWith('semi'),shell=!fam.startsWith('plate'),plate=fam.startsWith('plate'),circ=fam.startsWith('cyl_circ');
  const num=(k,label,unit)=>`<div><label for="wf-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="wf-${k}" data-wf="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options,wide=false)=>`<div${wide?' class="wide"':''}><label for="wf-${k}">${esc(label)}</label><select id="wf-${k}" data-wf-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const rows=f.rows.map((row,i)=>`<tr><td><input aria-label="x/t ${i+1}" data-wf-row="${i}" data-wf-col="0" type="number" step="any" min="0" max="1" value="${row[0]??''}"></td>
    <td><input aria-label="stress ${i+1}" data-wf-row="${i}" data-wf-col="1" type="number" step="any" value="${row[1]??''}"></td>
    <td>${f.rows.length>2?`<button type="button" class="button" data-wf-remove="${i}">✕</button>`:''}</td></tr>`).join('');
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Arbitrary stress · 9B.14 weight function</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="wf-basis"><p class="method-line">The eight arbitrary-stress weight-function solutions (9B.14): K = ∫h(x,a)σ(x)dx over the entered through-wall stress. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>The eight arbitrary-stress solutions (KPSCL2, KPSCE3, KCSCLL3, KCSCCL3, KCSCLE3, KCSCCE3, KSSCCL3, KSSCCE3): K = ∫h(x,a)σ(x)dx (Eq. 9B.261) with the weight functions of Eqs. 9B.262/9B.263 and M/N from the family's tabulated G<sub>0</sub>/G<sub>1</sub> (Eqs. 9B.267–9B.272). Enter σ(x) as points over the full wall (x from the cracked surface, piecewise linear; include any crack-face pressure in σ). A uniform entry reproduces σ<sub>0</sub>G<sub>0</sub>√(πa/Q) exactly. The reference stress is the family's own, with P<sub>m</sub>/P<sub>b</sub> from Eqs. 9C.1/9C.2. Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('family','Component and crack',WF_FAMILIES,true)}
    ${shell?sel('surface','Cracked surface',[['inside','Inside'],['outside','Outside']]):''}
    ${shell?num('inside_radius','Inside radius, Ri',L):''}${num('thickness','Thickness, t',L)}${num('depth','Crack depth, a',L)}
    ${semi?num('half_length','Crack half-length, c',L):''}${fam==='plate_semi'?num('half_width','Plate half-width, W (blank = wide)',L):''}
    ${circ?num('pressure','Internal pressure for σmc (reference stress only)',S):''}
    ${fam==='plate_semi'?sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Pin-jointed · Eq. 9C.31'],['bending_restraint','Bending restraint · Eq. 9C.30'],['normal_restraint','Normal restraint · g = 1']]):''}
    ${fam==='plate_semi'?sel('plate_coefficients','KPSCE3 weight function',[['table_9b_12','9B.14.3 with G0/G1 from Table 9B.12 at t/Ri = 0'],['closed_form','9B.3.6 closed form, Eqs. 9B.49–9B.70 (0.1 < a/c ≤ 1, a/t ≤ 0.8)']],true):''}
    ${semi&&!(fam==='plate_semi'&&f.plate_coefficients==='closed_form')?num('crack_front_angle','Crack-front angle φ for the 9B.14.4 diagnostic (degrees, 0–90 exclusive; blank = none)',''):''}
    ${num('residual_stress','Residual stress (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('wf',f)}
    ${sel('deepest_constraint','Deepest point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${semi?sel('tip_constraint','Surface point',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']]):''}${num('lr_max','Lr cut-off (Lr,max)','')}
    </div>
    <span class="field-caption" style="margin-top:14px">Through-wall stress σ(x): points (x/t, σ in ${esc(S)}), first at 0, last at 1, piecewise linear</span>
    <div class="scroll-table"><table class="coefficient-table"><thead><tr><th>x/t</th><th>σ</th><th></th></tr></thead><tbody>${rows}</tbody></table></div>
    <div class="method-actions"><button type="button" id="wf-add" class="button">+ Add point</button></div>
    <div class="field-grid" style="margin-top:10px"><div class="wide"><label for="wf-source">Stress distribution source</label><input id="wf-source" data-wf="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="wf-run" class="button primary">Calculate</button><button type="button" id="wf-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="wf-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="wf-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="wf-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('weight_function',r)}${r?wfResult(r)+toolSaveBar('weight_function'):'<div class="empty-result">Enter the geometry and the stress points, then calculate.</div>'}</div>
    ${wfGeneralView()}</div></div>`;
}
function wfGeneralView(){
  const rows=[['Sleeve-reinforced cylinders · 9B.10','Crack A (circumferential): KCTCC1/2, KCSCCL3, KCSCCE3, KCECCL, KCECCE · Crack B (longitudinal): KCTCL, KCSCLL3, KCSCLE3, KCECLL, KCECLE','This tab (…3 forms), Through-wall and Embedded crack tabs; reference stresses per 9C.10'],
    ['Clad or weld-overlayed plates and shells · 9B.13','Plates: KPSCE3 · Cylinders: KCSCLL3, KCSCLE3 · Spheres: KSSCCL3, KSSCCE3','This tab, with σ(x) capturing the clad-interface gradient; reference stresses per 9C.13 (modulus within 25%)']];
  return `<div class="card" id="wf-general"><div class="card-head"><h2>Pointer solutions · 9B.10, 9B.13</h2></div><div class="card-body"><p class="plain-note">Sleeve-reinforced cylinders and clad components have no solutions of their own: the code points to the solutions below with the stress normal to the crack plane, σ(x), from a stress analysis of the uncracked component (9B.10/9C.10, 9B.13/9C.13). For a thermal gradient at a clad interface the code names the weight-function method as the only effective method.</p></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Component</th><th>Code solutions</th><th>In the workbench</th></tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
}
function wfResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={deepest:'Deepest point',surface:'Surface point'};
  return `<div class="card-body"><p class="plain-note" id="wf-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} (h per 9B.262/9B.263) · a/t = ${fx(r.a_over_t,4)}${r.a_over_c!=null?` · a/c = ${fx(r.a_over_c,4)}`:''} · Q = ${fx(r.q,5)} · fw = ${fx(r.fw,5)}<br>Pm = ${fx(r.pm,6)}, Pb = ${fx(r.pb,6)} ${esc(r.stress_unit)} (Eqs. 9C.1/9C.2) · σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)}</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>G<sub>0</sub> / G<sub>1</sub></th><th>M/N<sub>1..3</sub></th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${fx(p.g0,5)} / ${fx(p.g1,5)}</td><td class="mono">${fx(p.wf.m1,4)}, ${fx(p.wf.m2,4)}, ${fx(p.wf.m3,4)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    ${r.crack_front?`<div class="card-body" id="wf-crack-front"><p class="plain-note"><b>Crack-front angle φ = ${fx(r.crack_front.angle_degrees,3)}° (9B.14.4 / 9B.14.5(c), ${r.crack_front.kernel_form==='adopted'?'adopted kernel, EDR-H74 — not in this tool’s FAD, which keeps the endpoints':'as printed, diagnostic — not in the FAD'}):</b> G0 = ${fx(r.crack_front.g0,5)}, G1 = ${fx(r.crack_front.g1,5)} at β = 2φ/π · M1–M4 = ${['m1','m2','m3','m4'].map(k=>fx(r.crack_front.wf[k],4)).join(', ')} (Eqs. 9B.290–9B.293) · G2–G4 ${r.crack_front.g2_g4?'':'printed '}${(r.crack_front.g2_g4||r.crack_front.g2_g4_printed).map(v=>fx(v,4)).join(', ')} (Eqs. 9B.281–9B.289), integrated ${r.crack_front.g2_g4_integrated.map(v=>fx(v,4)).join(', ')}<br>K by Eq. 9B.300 = ${kShow(r.crack_front.k_weight_function,r.k_unit)}${r.crack_front.k_polynomial_9b_274!=null?` · K by Eq. 9B.274 with the quartic fit = ${kShow(r.crack_front.k_polynomial_9b_274,r.k_unit)}`:''} · identity ratios: uniform ${fx(r.crack_front.identity.uniform_ratio,4)}, linear ${fx(r.crack_front.identity.linear_ratio,4)} (1.000 expected)${r.crack_front.as_printed?` · the 2021 printed forms give ${fx(r.crack_front.as_printed.identity.uniform_ratio,4)} and ${fx(r.crack_front.as_printed.identity.linear_ratio,4)}, K = ${kShow(r.crack_front.as_printed.k_weight_function,r.k_unit)}`:' (EDR-C123)'}</p></div>`:''}
    <div class="source-note">${r.notes.map(esc).join('<br>')}</div>`;
}
function bindWf(){
  const f=wfForm();
  document.querySelectorAll('[data-wf]').forEach(el=>el.oninput=()=>{const k=el.dataset.wf;f[k]=toolValue(el,f);staleTool('wfResult');});
  document.querySelectorAll('[data-wf-row]').forEach(el=>el.oninput=()=>{f.rows[Number(el.dataset.wfRow)][Number(el.dataset.wfCol)]=el.value===''?null:Number(el.value);staleTool('wfResult');});
  document.querySelectorAll('[data-wf-remove]').forEach(b=>b.onclick=()=>{f.rows.splice(Number(b.dataset.wfRemove),1);staleTool('wfResult');render();});
  $('#wf-add').onclick=()=>{f.rows.push([null,null]);staleTool('wfResult');render();};
  document.querySelectorAll('[data-wf-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.wfSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5);
      for(const k2 of ['inside_radius','thickness','depth','half_length','half_width'])f[k2]=Lc(f[k2]);
      for(const k2 of ['pressure','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);f.toughness=Kc(f.toughness);
      f.rows=f.rows.map(([x,s])=>[x,s==null?s:Sc(s)]);}
    f[k]=el.value;state.wfResult=null;render();});
  $('#wf-from-assessment').onclick=()=>{state.wfForm=null;state.wfResult=null;render();};
  $('#wf-run').onclick=()=>perform(async()=>{
    const fam=f.family,semi=fam.endsWith('semi'),shell=!fam.startsWith('plate');
    const body={unit_system:f.unit_system,family:fam,surface:f.surface,
      ...(shell?{inside_radius:f.inside_radius}:{}),thickness:f.thickness,depth:f.depth,...(semi?{half_length:f.half_length}:{}),
      ...(fam==='plate_semi'&&f.half_width?{half_width:f.half_width}:{}),...(fam==='plate_semi'?{plate_coefficients:f.plate_coefficients||'table_9b_12'}:{}),pressure:f.pressure||0,restraint:f.restraint,
      ...(f.crack_front_angle!=null&&f.crack_front_angle!==''?{crack_front_angle:f.crack_front_angle}:{}),stress_points:f.rows,residual_stress:f.residual_stress||0,yield_strength:f.yield_strength,toughness:f.toughness,
      deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.wfResult=await api('/api/weight-function',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- cracks at fillet welds (9B.12.1, 9C.12.1)
function fwForm(){
  const i=state.inputs;
  if(!state.fwForm)state.fwForm={unit_system:i.unit_system,thickness:i.thickness,depth:per(i.thickness,t=>Math.round(t*0.2*1e6)/1e6),half_length:per(i.thickness,t=>Math.round(t*0.8*1e6)/1e6),
    half_width:null,weld_toe_radius:per(i.thickness,t=>Math.round(t*0.03*1e6)/1e6),weld_angle_degrees:45,attachment_length:i.thickness,
    membrane_stress:0,bending_stress:0,crack_face_pressure:0,residual_stress:0,restraint:'pin_jointed',
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.fwForm;
}
function fwView(){
  const f=fwForm(),r=state.fwResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="fw-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="fw-${k}" data-fw="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="fw-${k}">${esc(label)}</label><select id="fw-${k}" data-fw-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Fillet weld crack · KFWSCE1</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="fw-basis"><p class="method-line">A semi-elliptical surface crack at the weld toe of a fillet-welded tee joint (KFWSCE1, Eq. 9B.250, Figure 9B.33). Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>A semi-elliptical surface crack at the weld toe of a fillet-welded tee joint (Figure 9B.33): K = (M<sub>km</sub>M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>) + M<sub>kb</sub>M<sub>b</sub>σ<sub>b</sub>)(πa/Q)<sup>1/2</sup> (Eq. 9B.250), with M<sub>m</sub>/M<sub>b</sub> from 9B.3.4.1 and the weld-toe factors M<sub>km</sub>/M<sub>kb</sub> from Eqs. 9B.251–9B.260 (Table 9B.22) at the deepest and surface points. Limits: a/t ≤ 0.8 (paired plate solution), a/c ≤ 1, 0.01 ≤ r<sub>w</sub>/t ≤ 0.07, 30° ≤ α ≤ 60°, 0.16 ≤ L/t ≤ 4. Reference stress: 9C.3.4.1 with σ<sub>m</sub>, σ<sub>b</sub>. Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('restraint','Bending restraint (9C.3.4)',[['pin_jointed','Negligible, pin-jointed · Eq. 9C.31 (conservative)'],['bending_restraint','Bending restraint · Eq. 9C.30 with g'],['normal_restraint','Normal bending restraint · g = 1']])}
    ${num('thickness','Plate thickness, t',L)}${num('depth','Crack depth, a',L)}${num('half_length','Crack half-length, c',L)}${num('half_width','Plate half-width, W (blank = wide plate)',L)}
    ${num('weld_toe_radius','Weld-toe radius, rw',L)}${num('weld_angle_degrees','Weld angle, α (degrees, 30–60)','°')}${num('attachment_length','Attachment footprint length, L',L)}
    ${num('membrane_stress','Membrane stress, σm',S)}${num('bending_stress','Bending stress, σb (tension at the toe)',S)}${num('crack_face_pressure','Crack-face pressure, pc',S)}
    ${num('residual_stress','Residual stress (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('fw',f)}
    ${sel('deepest_constraint','Deepest point (source B)',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${sel('tip_constraint','Surface point (source A)',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="fw-source">Input source / notes</label><input id="fw-source" data-fw="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="fw-run" class="button primary">Calculate</button><button type="button" id="fw-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="fw-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="fw-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="fw-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('fillet',r)}${r?fwResult(r)+limitsTable('fw-limits','fw',r.limits)+toolSaveBar('fillet'):'<div class="empty-result">Enter the joint geometry and the stresses, then calculate.</div>'}</div>
    ${fwGeneralView()}</div></div>`;
}
function fwGeneralView(){
  const rows=[['Flat plate tee junctions','KPTC, KPSCE3, KPECL, KPECE2','KPTC (Plate crack tab), KPSCE3 (Arbitrary stress tab), KPECL/KPECE2 (Embedded crack tab)'],
    ['Longitudinal tee junctions in cylinders','KCTCL, KCSCLL3, KCSCLE3, KCECLL, KCECLE','KCTCL (Through-wall tab), KCSCLL3/KCSCLE3 (Arbitrary stress tab), KCECLL/KCECLE (Embedded crack tab)'],
    ['Circumferential tee junctions in cylinders','KCTCC1, KCTCC2, KCSCCL3, KCSCCE3, KCECCL, KCECCE','KCTCC1/2 (Through-wall tab), KCSCCL3/KCSCCE3 (Arbitrary stress tab), KCECCL/KCECCE (Embedded crack tab)'],
    ['Circumferential tee junctions in spheres','KSTC, KSSCCL3, KSECCL, KSECCE','KSTC (Sphere crack tab), KSSCCL3 (Arbitrary stress tab), KSECCL/KSECCE (Embedded crack tab)']];
  return `<div class="card" id="fw-general"><div class="card-head"><h2>General tee junctions · 9B.12.2</h2></div><div class="card-body"><p class="plain-note">For tee junctions in pressure-containing components beyond the Table 9B.22 domain, the code points to the plate, cylinder and sphere solutions with σ(x) from a stress analysis of the uncracked junction, including the weld geometry of Figure 9B.33(b) (9B.12.2; reference stresses per 9C.12.1.3). The weight-function forms (…3) are in the Arbitrary stress · 9B.14 tab.</p></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Junction</th><th>Code solutions</th><th>In the workbench</th></tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
}
function fwResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={deepest:'Deepest point (source B)',surface:'Surface point (source A)'};
  return `<div class="card-body"><p class="plain-note" id="fw-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · a/t = ${fx(r.a_over_t,4)} · a/c = ${fx(r.a_over_c,4)} · rw/t = ${fx(r.rw_over_t,4)} · L/t = ${fx(r.l_over_t,4)} · Q = ${fx(r.q,5)}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>M<sub>km</sub> / M<sub>kb</sub></th><th>M<sub>m</sub> / M<sub>b</sub></th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${fx(p.mkm.mk,5)} / ${fx(p.mkb.mk,5)}</td><td class="mono">${fx(p.mm,5)} / ${fx(p.mb,5)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}</div>`;
}
function bindFw(){
  const f=fwForm();
  document.querySelectorAll('[data-fw]').forEach(el=>el.oninput=()=>{const k=el.dataset.fw;f[k]=toolValue(el,f);staleTool('fwResult');});
  document.querySelectorAll('[data-fw-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.fwSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5);
      for(const k2 of ['thickness','depth','half_length','half_width','weld_toe_radius','attachment_length'])f[k2]=Lc(f[k2]);
      for(const k2 of ['membrane_stress','bending_stress','crack_face_pressure','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.fwResult=null;render();});
  $('#fw-from-assessment').onclick=()=>{state.fwForm=null;state.fwResult=null;render();};
  $('#fw-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,thickness:f.thickness,depth:f.depth,half_length:f.half_length,...(f.half_width?{half_width:f.half_width}:{}),
      weld_toe_radius:f.weld_toe_radius,weld_angle_degrees:f.weld_angle_degrees,attachment_length:f.attachment_length,
      membrane_stress:f.membrane_stress||0,bending_stress:f.bending_stress||0,crack_face_pressure:f.crack_face_pressure||0,residual_stress:f.residual_stress||0,
      restraint:f.restraint,yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.fwResult=await api('/api/fillet-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- cracks at holes in plates (9B.4, 9C.4)
const PH_KINDS=[['tc1','Through-wall, single crack · KPHTC1'],['tc2','Through-wall, two symmetric cracks · KPHTC2'],['sc1','Surface crack in the hole bore · KPHSC1'],['sc2','Corner crack · KPHSC2']];
function phForm(){
  const i=state.inputs;
  if(!state.phForm)state.phForm={unit_system:i.unit_system,kind:'sc2',cracks:'two',thickness:i.thickness,hole_radius:i.thickness,
    half_length:per(i.thickness,t=>Math.round(t*0.4*1e6)/1e6),depth:per(i.thickness,t=>Math.round(t*0.3*1e6)/1e6),half_width:null,biaxiality:0,
    membrane_stress:0,bending_stress:0,crack_face_pressure:0,residual_stress:0,
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.phForm;
}
function phView(){
  const f=phForm(),r=state.phResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in',tc=f.kind.startsWith('tc');
  const num=(k,label,unit)=>`<div><label for="ph-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="ph-${k}" data-ph="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="ph-${k}">${esc(label)}</label><select id="ph-${k}" data-ph-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Crack at a hole in a plate · 9B.4</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="ph-basis"><p class="method-line">A crack at a circular hole in a plate: ${tc?(f.kind==='tc1'?'through-wall single edge crack · KPHTC1':'through-wall double edge crack · KPHTC2'):f.kind==='sc1'?'surface crack in the bore · KPHSC1':'corner crack · KPHSC2'}. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>${tc?'A through-wall crack at the edge of a circular hole (Figures 9B.7/9B.8): K = M<sub>m</sub>(σ<sub>m</sub> + p<sub>c</sub>)(πc)<sup>1/2</sup> + M<sub>b</sub>σ<sub>b</sub>(π(R<sub>h</sub> + c))<sup>1/2</sup> with M<sub>m</sub> = F<sub>1</sub> + B·F<sub>2</sub> (Eqs. 9B.97–9B.108); B is the biaxiality ratio of Figures 9B.7(b)/9B.8(b) (0 = uniaxial). Infinite-plate fits; c is measured from the hole edge.':f.kind==='sc1'?'A semi-elliptical surface crack in the bore of a circular hole, membrane stress only (Figure 9B.9, Eqs. 9B.109–9B.120): the two-crack solution is the baseline; a single crack uses n = 1 in f<sub>w</sub> and applies the Eq. 9B.120 factor. Limits: 0 &lt; a/t &lt; 1, 0.2 ≤ a/c ≤ 2, 0.5 ≤ R<sub>h</sub>/t ≤ 2, (R<sub>h</sub> + c)/W &lt; 0.5.':'A quarter-elliptical corner crack at a circular hole, membrane and bending stress (Figure 9B.10, Eqs. 9B.121–9B.156): the two-crack solution is the baseline; a single crack uses n = 1 in f<sub>w</sub> and applies the Eq. 9B.120 factor. Limits: 0 &lt; a/t &lt; 1 (bending a/t ≤ 0.8), 0.2 ≤ a/c ≤ 2, 0.5 ≤ R<sub>h</sub>/t ≤ 2, (R<sub>h</sub> + c)/W &lt; 0.5.'} Reference stress: 9C.4 (${tc?'Eq. 9C.27 with α by 9C.41/9C.42':f.kind==='sc1'?'Eq. 9C.43':'Eq. 9C.27 with α by 9C.46'}). Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('kind','Crack configuration',PH_KINDS)}${sel('cracks','Number of cracks',[['two','Two symmetric cracks'],['one','One crack']])}
    ${num('thickness','Plate thickness, t',L)}${num('hole_radius','Hole radius, Rh',L)}${num('half_length',tc?'Crack length from the hole edge, c':'Crack half-length (quarter length for the corner crack), c',L)}
    ${tc?num('biaxiality','Biaxiality ratio, B (0 = uniaxial)',''):num('depth','Crack depth, a',L)}${tc?'':num('half_width','Plate half-width, W (blank = wide plate)',L)}
    ${num('membrane_stress','Membrane stress, σm',S)}${f.kind==='sc1'?'':num('bending_stress','Bending stress, σb',S)}${num('crack_face_pressure','Crack-face pressure, pc',S)}
    ${num('residual_stress','Residual stress (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('ph',f)}
    ${sel('deepest_constraint',tc?'Crack tip constraint':'Deepest point constraint',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${tc?'':sel('tip_constraint','Surface point constraint',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="ph-source">Input source / notes</label><input id="ph-source" data-ph="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="ph-run" class="button primary">Calculate</button><button type="button" id="ph-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="ph-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="ph-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="ph-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('hole',r)}${r?phResult(r)+toolSaveBar('hole'):'<div class="empty-result">Enter the hole and crack geometry and the stresses, then calculate.</div>'}</div></div></div>`;
}
function phResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={tip:'Crack tip',deepest:'Deepest point',surface:'Surface point'};
  const geo=r.zeta!=null?`ζ = c/R<sub>h</sub> = ${fx(r.zeta,4)}`:`a/t = ${fx(r.a_over_t,4)} · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}`;
  return `<div class="card-body"><p class="plain-note" id="ph-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · ${geo} · R<sub>h</sub>/t = ${fx(r.rh_over_t,4)} · ${esc(r.cracks==='one'?'one crack':'two symmetric cracks')}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>M<sub>m</sub></th><th>M<sub>b</sub></th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${fx(p.factors.mm,5)}</td><td class="mono">${fx(p.factors.mb,5)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}</div>
    ${r.limits?`<div class="scroll-table"><table class="trace-table" id="ph-limits"><thead><tr><th>Clause</th><th>Condition</th><th>Value</th><th>Status</th></tr></thead><tbody>${r.limits.map(l=>`<tr data-ph-limit="${esc(l.clause)}"><td class="mono">${esc(l.clause)}</td><td>${esc(l.condition)}</td><td class="mono">${l.value==null?'—':typeof l.value==='number'?fx(l.value,4):esc(String(l.value))}</td><td>${l.satisfied?'satisfied':'not satisfied'}${l.note?` · ${esc(l.note)}`:''}</td></tr>`).join('')}</tbody></table></div>`:''}`;
}
function bindPh(){
  const f=phForm();
  document.querySelectorAll('[data-ph]').forEach(el=>el.oninput=()=>{const k=el.dataset.ph;f[k]=toolValue(el,f);staleTool('phResult');});
  document.querySelectorAll('[data-ph-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.phSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5);
      for(const k2 of ['thickness','hole_radius','half_length','depth','half_width'])f[k2]=Lc(f[k2]);
      for(const k2 of ['membrane_stress','bending_stress','crack_face_pressure','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);f.toughness=Kc(f.toughness);}
    if(k==='kind'){if(el.value==='tc1')f.cracks='one';if(el.value==='tc2')f.cracks='two';if(el.value==='sc1')f.bending_stress=0;}
    f[k]=el.value;state.phResult=null;render();});
  $('#ph-from-assessment').onclick=()=>{state.phForm=null;state.phResult=null;render();};
  $('#ph-run').onclick=()=>perform(async()=>{
    const tc=f.kind.startsWith('tc');
    const body={unit_system:f.unit_system,kind:f.kind,cracks:f.cracks,thickness:f.thickness,hole_radius:f.hole_radius,half_length:f.half_length,
      ...(tc?{biaxiality:f.biaxiality||0}:{depth:f.depth,...(f.half_width?{half_width:f.half_width}:{})}),
      membrane_stress:f.membrane_stress||0,bending_stress:(f.kind==='sc1'?0:f.bending_stress)||0,crack_face_pressure:f.crack_face_pressure||0,residual_stress:f.residual_stress||0,
      yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.phResult=await api('/api/hole-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- ring-stiffened cylinders (9B.9, 9C.9)
function rgForm(){
  const i=state.inputs;
  if(!state.rgForm)state.rgForm={unit_system:i.unit_system,configuration:'internal_pressure',cracks:'one',inside_radius:i.inside_radius,thickness:i.thickness,depth:per(i.thickness,t=>Math.round(t*0.4*1e6)/1e6),ring_area:per(i.thickness,t=>Math.round(4*t**2*1e6)/1e6),
    pressure:i.pressure,stress_id:0,stress_od:0,residual_stress:0,yield_strength:i.yield_strength,toughness:i.toughness,constraint:'plane_strain',lr_max:1,source:''};
  return state.rgForm;
}
function rgView(){
  const f=rgForm(),r=state.rgResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="rg-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="rg-${k}" data-rg="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="rg-${k}">${esc(label)}</label><select id="rg-${k}" data-rg-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Ring-stiffened cylinder · ${f.cracks==='both'?'KRCSCCL2':'KRCSCCL1'}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="rg-basis"><p class="method-line">A 360° circumferential surface crack at a ring-stiffener fillet-weld toe (${f.cracks==='both'?'KRCSCCL2':'KRCSCCL1'}, Figure 9B.28, Table 9B.21). Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>A 360° circumferential surface crack at the toe of a fillet weld of a ring stiffener (Figure 9B.28): K = pM<sub>p</sub>(πa)<sup>1/2</sup> with M<sub>p</sub> from Table 9B.21 (0.2 ≤ a/t ≤ 0.8, 1 ≤ A<sub>r</sub>/t² ≤ 32, R<sub>i</sub>/t clamped to 10–300); the fillet-weld effect is included. ${f.configuration==='external_vacuum'?'For an external ring under partial or full vacuum the same K solution applies with p = |Δp| and is conservative: the shell membrane stress is compressive and only the local attachment bending is tensile (9B.9.1.2(f)). |Δp| enters K only; the reference stress takes σ<sub>mc</sub> = 0 (Eq. 9C.83 — the pR<sub>i</sub>/t hoop term applies only with internal pressure).':'Internal ring under internal pressure (9B.9.1.2(e)).'} Reference stress: RCSCCL2 (9C.5.8.1) with P<sub>m</sub> and P<sub>b</sub> from the axial surface stresses at the ring (Eqs. 9C.114/9C.115). Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('configuration','Configuration (Figure 9B.28)',[['internal_pressure','Internal ring · internal pressure (a)'],['external_vacuum','External ring · partial or full vacuum (b)']])}${sel('cracks','Cracks',[['one','At one fillet-weld toe · KRCSCCL1'],['both','At both fillet-weld toes · KRCSCCL2']])}
    ${num('inside_radius','Inside radius, Ri',L)}${num('thickness','Shell thickness, t',L)}${num('depth','Crack depth, a',L)}${num('ring_area','Ring cross-sectional area, Ar',L+'²')}
    ${num('pressure',f.configuration==='external_vacuum'?'Pressure differential magnitude, |Δp|':'Internal pressure, p',S)}${num('stress_id','Axial stress at the ring, inside surface σs,ID',S)}${num('stress_od','Axial stress at the ring, outside surface σs,OD',S)}
    ${num('residual_stress','Residual stress (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('rg',f)}
    ${sel('constraint','Crack-tip condition',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="rg-source">Input source / notes</label><input id="rg-source" data-rg="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="rg-run" class="button primary">Calculate</button><button type="button" id="rg-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="rg-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="rg-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="rg-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('ring',r)}${r?rgResult(r)+limitsTable('rg-limits','rg',r.limits)+toolSaveBar('ring'):'<div class="empty-result">Enter the geometry, pressure and ring stresses, then calculate.</div>'}</div></div></div>`;
}
function rgResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress,p=r.points[0];
  return `<div class="card-body"><p class="plain-note" id="rg-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · Ri/t = ${fx(r.ri_over_t,5)} · Ar/t² = ${fx(r.ar_over_t2,5)} · a/t = ${fx(r.a_over_t,4)} · Mp = ${fx(p.mp,6)} (Table 9B.21, ${r.table_lookup.corners.length} corners)<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (Pm ${fx(ref.pm,6)}, Pb ${fx(ref.pb,6)}, σmc ${fx(ref.sigma_mc,6)}; Eq. 9C.77) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    <tr><td>Crack front (360°)</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr></tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}</div>`;
}
function bindRg(){
  const f=rgForm();
  document.querySelectorAll('[data-rg]').forEach(el=>el.oninput=()=>{const k=el.dataset.rg;f[k]=toolValue(el,f);staleTool('rgResult');});
  document.querySelectorAll('[data-rg-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.rgSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5);
      for(const k2 of ['inside_radius','thickness','depth'])f[k2]=Lc(f[k2]);f.ring_area=f.ring_area==null?null:toSI?f.ring_area*645.16:f.ring_area/645.16;
      for(const k2 of ['pressure','stress_id','stress_od','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.rgResult=null;render();});
  $('#rg-from-assessment').onclick=()=>{state.rgForm=null;state.rgResult=null;render();};
  $('#rg-run').onclick=()=>perform(async()=>{
    const body={unit_system:f.unit_system,configuration:f.configuration||'internal_pressure',cracks:f.cracks,inside_radius:f.inside_radius,thickness:f.thickness,depth:f.depth,ring_area:f.ring_area,pressure:f.pressure??0,
      stress_id:f.stress_id||0,stress_od:f.stress_od||0,residual_stress:f.residual_stress||0,yield_strength:f.yield_strength,toughness:f.toughness,constraint:f.constraint,lr_max:f.lr_max,source:f.source||''};
    state.rgResult=await api('/api/ring-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- round bars and bolts (9B.11, 9C.11)
function brForm(){
  const i=state.inputs;
  if(!state.brForm)state.brForm={unit_system:i.unit_system,shape:'straight',loading:'stress',radius:i.thickness,depth:per(i.thickness,t=>t/2),membrane_stress:0,bending_stress:0,axial_force:0,bending_moment:0,
    residual_stress:0,yield_strength:i.yield_strength,toughness:i.toughness,constraint:'plane_strain',lr_max:1,source:''};
  return state.brForm;
}
function brView(){
  const f=brForm(),r=state.brResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in',F=si?'N':'lbf',M=si?'N·mm':'lbf·in';
  const num=(k,label,unit)=>`<div><label for="br-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="br-${k}" data-br="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="br-${k}">${esc(label)}</label><select id="br-${k}" data-br-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const ids={'360':'KBSCL','straight':'KBSCS','semi_circular':'KBSCC','bolt':'KBSC'},bolt=f.shape==='bolt',R=bolt?'Rth':'Ro';
  const basis={'360':'360° surface crack, Eqs. 9B.228–9B.231 (ζ = 1 − a/Ro < 1); reference stress Eqs. 9C.116–9C.118',
    straight:'straight-front surface crack, Eqs. 9B.234–9B.237 (0.0625 ≤ a/2Ro ≤ 0.625); reference stress Eqs. 9C.121–9C.123',
    semi_circular:'semi-circular surface crack, Eqs. 9B.240–9B.245 (a/2Ro ≤ 0.6); reference stress 9C.11.2 for an equivalent straight front',
    bolt:'UNF bolt, crack at the thread root, Eqs. 9B.246–9B.249 (0.004 ≤ a/2Rth ≤ 0.5); reference stress 9C.11.2 with Rth (the bending solution excludes the thread effect)'}[f.shape];
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Round bar or bolt · ${ids[f.shape]}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <p class="plain-note" id="br-basis">A surface crack of depth a in a round bar of radius R<sub>o</sub> or a bolt of thread-root radius R<sub>th</sub> (Figures 9B.30–9B.32): ${basis}. σ<sub>b</sub> is the outer-fibre bending stress, tensile at the crack. Applicability is not established.</p>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('shape','Crack and component',[['straight','Round bar · straight front · KBSCS'],['semi_circular','Round bar · semi-circular · KBSCC'],['360','Round bar · 360° · KBSCL'],['bolt','Bolt · thread root · KBSC']])}
    ${num('radius',bolt?'Thread-root radius, Rth':'Bar radius, Ro',L)}${num('depth','Crack depth, a',L)}
    ${sel('loading','Loading entered as',[['stress','Membrane and bending stress'],['force_moment','Axial force and bending moment']])}
    ${f.loading==='stress'?num('membrane_stress','Membrane stress, σm',S)+num('bending_stress','Bending stress, σb',S):num('axial_force',`Axial force, F (σm = F/π${R}²)`,F)+num('bending_moment',`Bending moment, M (σb = 4M/π${R}³)`,M)}
    ${num('residual_stress','Residual stress (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('br',f)}
    ${sel('constraint','Crack-tip condition',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="br-source">Input source / notes</label><input id="br-source" data-br="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="br-run" class="button primary">Calculate</button><button type="button" id="br-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="br-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="br-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="br-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('bar',r)}${r?brResult(r)+limitsTable('br-limits','br',r.limits)+toolSaveBar('bar'):'<div class="empty-result">Enter the geometry and loading, then calculate.</div>'}</div></div></div>`;
}
function brResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress,p=r.points[0],f=p.factors;
  return `<div class="card-body"><p class="plain-note" id="br-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · ζ = ${fx(f.zeta,5)} · Mm = ${fx(f.mm,5)} · Mb = ${fx(f.mb,5)} · σm = ${fx(r.membrane_stress,6)}, σb = ${fx(r.bending_stress,6)} ${esc(r.stress_unit)}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (Eqs. ${esc(ref.equations.join(', '))}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    <tr><td>Deepest point</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr></tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>`;
}
function bindBr(){
  const f=brForm();
  document.querySelectorAll('[data-br]').forEach(el=>el.oninput=()=>{const k=el.dataset.br;f[k]=toolValue(el,f);staleTool('brResult');});
  document.querySelectorAll('[data-br-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.brSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5),
      Fc=v=>v==null?v:toSI?v*4.4482216152605:v/4.4482216152605,Mc=v=>v==null?v:toSI?v*4.4482216152605*25.4:v/(4.4482216152605*25.4);
      for(const k2 of ['radius','depth'])f[k2]=Lc(f[k2]);for(const k2 of ['membrane_stress','bending_stress','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);
      f.axial_force=Fc(f.axial_force);f.bending_moment=Mc(f.bending_moment);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.brResult=null;render();});
  $('#br-from-assessment').onclick=()=>{state.brForm=null;state.brResult=null;render();};
  $('#br-run').onclick=()=>perform(async()=>{
    const stress=f.loading==='stress';
    const body={unit_system:f.unit_system,shape:f.shape,loading:f.loading,radius:f.radius,depth:f.depth,
      ...(stress?{membrane_stress:f.membrane_stress||0,bending_stress:f.bending_stress||0}:{axial_force:f.axial_force||0,bending_moment:f.bending_moment||0}),
      residual_stress:f.residual_stress||0,yield_strength:f.yield_strength,toughness:f.toughness,constraint:f.constraint,lr_max:f.lr_max,source:f.source||''};
    state.brResult=await api('/api/bar-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- nozzle corner cracks (9B.8, 9C.8)
function nzForm(){
  const i=state.inputs;
  if(!state.nzForm)state.nzForm={unit_system:i.unit_system,shell:'cylinder',loading:'membrane',thickness:i.thickness,nozzle_thickness:i.thickness,nozzle_diameter:per(i.inside_radius,r=>r/2),depth:per(i.thickness,t=>t/4),
    nominal_stress:0,scf:1,stress:[0,0,0,0],crack_face_pressure:0,reference_membrane_stress:null,residual_stress:0,residual:[0,0,0,0],
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.nzForm;
}
function nzView(){
  const f=nzForm(),r=state.nzResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in',cubic=f.loading==='cubic';
  const num=(k,label,unit)=>`<div><label for="nz-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="nz-${k}" data-nz="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="nz-${k}">${esc(label)}</label><select id="nz-${k}" data-nz-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const units=[S,`${S}/${L}`,`${S}/${L}²`,`${S}/${L}³`];
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)}: σ(x) = σ0 + σ1x + σ2x² + σ3x³, x along the bisector from the corner (Eq. 9B.225)</span><div class="coefficient-row">${[0,1,2,3].map(i=>`<div><label for="nz-${key}-${i}">σ${i} (${esc(units[i])})</label><input id="nz-${key}-${i}" data-nz-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Nozzle corner crack · ${cubic?'KNCC2':'KNCC1'}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="nz-basis"><p class="method-line">A quarter-circular corner crack at the inside corner of a nozzle (${cubic?'KNCC2':'KNCC1'}, Figures 9B.26/9B.27). Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>A quarter-circular corner crack of radius a at the inside corner of a nozzle (crack G of Figure 9B.26, Figure 9B.27): ${cubic?'KNCC2, Eq. 9B.224, at the bisector φ = π/4 with a/t and a/t<sub>n</sub> ≤ 0.5 (9B.8.2)':'KNCC1, Eqs. 9B.216–9B.222, with the theoretical stress concentration factor k<sub>tn</sub> = σ<sub>max</sub>/σ<sub>nom</sub> (Eq. 9B.223), at the bisector and the wall surfaces (9B.8.1)'}; reference stress Eqs. 9C.111–9C.113. d<sub>n</sub> is measured between the nozzle wall mid-planes. The corner stress must come from a stress analysis of the uncracked nozzle. Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('shell','Nozzle in a',[['cylinder','Cylindrical shell · Eq. 9B.221'],['sphere','Spherical shell · Eq. 9B.220'],['plate','Plate · Eq. 9B.222']])}
    ${sel('loading','Stress at the corner',[['membrane','Membrane σnom with ktn · KNCC1'],['cubic','Cubic polynomial · KNCC2']])}
    ${num('thickness','Shell thickness, t',L)}${num('nozzle_thickness','Nozzle thickness, tn',L)}${num('nozzle_diameter','Nozzle diameter between mid-planes, dn',L)}${num('depth','Corner crack radius, a',L)}
    ${cubic?coeffs('stress','Primary stress'):num('nominal_stress','Nominal membrane stress, σnom',S)+num('scf','Stress concentration factor, ktn','')}${num('crack_face_pressure','Crack-face pressure, pc',S)}
    ${num('reference_membrane_stress',cubic?'Pm for the reference stress (blank = Eq. 9C.4 over t)':'Pm for the reference stress (blank = σnom)',S)}
    ${cubic?coeffs('residual','Residual stress (optional)'):num('residual_stress','Residual stress at the corner (uniform, optional)',S)}${num('yield_strength','Yield strength',S)}${kmatNum('nz',f)}
    ${sel('deepest_constraint','Bisector point (φ = π/4)',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${cubic?'':sel('tip_constraint','Wall-surface points (φ = 0, π/2)',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="nz-source">Input source / notes</label><input id="nz-source" data-nz="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="nz-run" class="button primary">Calculate</button><button type="button" id="nz-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="nz-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="nz-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="nz-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('nozzle',r)}${r?nzResult(r)+limitsTable('nz-limits','nz',r.limits)+toolSaveBar('nozzle'):'<div class="empty-result">Enter the geometry and the stress at the corner, then calculate.</div>'}</div>
    ${nzGeneralView()}</div></div>`;
}
function nzGeneralView(){
  const rows=[['A','Nozzle neck or branch, circumferential','KCTCC1, KCTCC2, KCSCCL3, KCSCCE3, KCECCL, KCECCE','KCTCC1/2 (Through-wall tab), KCSCCL3/KCSCCE3 (Arbitrary stress tab), KCECCL/KCECCE (Embedded crack tab)'],
    ['B','Nozzle neck or branch, longitudinal','KCTCL, KCSCLL3, KCSCLE3, KCECLL, KCECLE','KCTCL (Through-wall tab), KCSCLL3/KCSCLE3 (Arbitrary stress tab), KCECLL/KCECLE (Embedded crack tab)'],
    ['D and F','Shell or run pipe','KPTC, KPSCE3, KPECL, KPECE2','KPTC (Plate crack tab), KPSCE3 (Arbitrary stress tab), KPECL/KPECE2 (Embedded crack tab)'],
    ['E and C','Shell or run pipe','KPTC, KPSCE3, KPECL, KPECE2','KPTC (Plate crack tab), KPSCE3 (Arbitrary stress tab), KPECL/KPECE2 (Embedded crack tab)'],['G','Inside corner','KNCC1, KNCC2','This tab']];
  return `<div class="card" id="nz-general"><div class="card-head"><h2>Other cracks at nozzles · 9B.8.3</h2></div><div class="card-body"><p class="plain-note">For cracks A–F of Figure 9B.26 the code uses the cylinder and plate solutions with the stress normal to the crack plane from a stress analysis of the uncracked nozzle (9B.8.3, 9C.8.3); the weight-function forms (…3) are in the Arbitrary stress · 9B.14 tab.</p></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Crack</th><th>Location</th><th>Code solutions</th><th>In the workbench</th></tr></thead><tbody>${rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table></div></div>`;
}
function nzResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={bisector:'Bisector (φ = π/4)',surface:'Wall surfaces (φ = 0, π/2)'};
  const ftext=f=>'mf' in f?`Mf ${fx(f.mf)} · Mb ${fx(f.mb)} · kta ${fx(f.kta)} · B ${fx(f.b,4)}`:`terms ${f.terms.map(v=>fx(v)).join(' / ')}`;
  return `<div class="card-body"><p class="plain-note" id="nz-summary">${esc(r.solution)} · K by Eq. ${esc(r.k_equation)} · a/t = ${fx(r.a_over_t,4)} · a/tn = ${fx(r.a_over_tn,4)}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (Eq. 9C.111, Pm = ${fx(ref.pm,6)} from ${esc(ref.pm_basis)}) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>Factors</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${ftext(p.factors)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: rn ${fx(ref.rn,5)} · q ${fx(ref.q,5)} · A ${fx(ref.area,5)} · net area ${fx(ref.net_area,5)}.</div>`;
}
function bindNz(){
  const f=nzForm();
  document.querySelectorAll('[data-nz]').forEach(el=>el.oninput=()=>{const k=el.dataset.nz;f[k]=toolValue(el,f);staleTool('nzResult');});
  document.querySelectorAll('[data-nz-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.nzCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('nzResult');});
  document.querySelectorAll('[data-nz-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.nzSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',sf=0.006894757293168361,Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*sf:v/sf,Kc=v=>v==null?v:toSI?v*sf*0.0254**0.5:v/(sf*0.0254**0.5);
      // σi carries stress/length^i (Eq. 9B.225 uses x, not x/t).
      const Pc=(v,i)=>v==null?v:toSI?v*sf/25.4**i:v/sf*25.4**i;
      for(const k2 of ['thickness','nozzle_thickness','nozzle_diameter','depth'])f[k2]=Lc(f[k2]);for(const k2 of ['nominal_stress','crack_face_pressure','reference_membrane_stress','residual_stress','yield_strength'])f[k2]=Sc(f[k2]);
      f.stress=f.stress.map(Pc);f.residual=f.residual.map(Pc);f.toughness=Kc(f.toughness);}
    f[k]=el.value;state.nzResult=null;render();});
  $('#nz-from-assessment').onclick=()=>{state.nzForm=null;state.nzResult=null;render();};
  $('#nz-run').onclick=()=>perform(async()=>{
    const cubic=f.loading==='cubic';
    const body={unit_system:f.unit_system,shell:f.shell,loading:f.loading,thickness:f.thickness,nozzle_thickness:f.nozzle_thickness,nozzle_diameter:f.nozzle_diameter,depth:f.depth,
      ...(cubic?{stress:f.stress,...(f.residual.some(v=>v)?{residual_profile:f.residual}:{})}:{nominal_stress:f.nominal_stress||0,scf:f.scf??1,residual_stress:f.residual_stress||0}),
      crack_face_pressure:f.crack_face_pressure||0,reference_membrane_stress:f.reference_membrane_stress??null,yield_strength:f.yield_strength,toughness:f.toughness,
      deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.nzResult=await api('/api/nozzle-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
// ---------------------------------------------------------------- embedded cracks (9B.3.7–9B.3.9, 9B.5.16–9B.5.19, 9B.6.8/9B.6.9)
function emForm(){
  const i=state.inputs;
  if(!state.emForm)state.emForm={unit_system:i.unit_system,component:'plate',orientation:'longitudinal',shape:'elliptical',loading:'membrane_bending',thickness:i.thickness,depth:per(i.depth,a=>a/2),d1:per(i.thickness,t=>t/2),
    half_length:i.half_length,half_width:null,inside_radius:i.inside_radius,membrane_stress:0,bending_stress:0,stress:[0,0,0,0,0],crack_face_pressure:0,residual:[0,0,0,0,0],
    yield_strength:i.yield_strength,toughness:i.toughness,deepest_constraint:'plane_strain',tip_constraint:'plane_stress',lr_max:1,source:''};
  return state.emForm;
}
function emView(){
  const f=emForm(),r=state.emResult,si=f.unit_system==='SI',L=si?'mm':'in',S=si?'MPa':'psi',K=si?'MPa√m':'psi√in';
  const num=(k,label,unit)=>`<div><label for="em-${k}">${esc(label)}${unit?` (${esc(unit)})`:''}</label><input id="em-${k}" data-em="${k}" type="number" step="any" value="${f[k]??''}"></div>`;
  const sel=(k,label,options)=>`<div><label for="em-${k}">${esc(label)}</label><select id="em-${k}" data-em-select="${k}">${options.map(([v,l])=>`<option value="${v}" ${String(f[k])===v?'selected':''}>${esc(l)}</option>`).join('')}</select></div>`;
  const coeffs=(key,label)=>`<div class="wide"><span class="field-caption">${esc(label)} (${esc(S)}), x/t from the reference surface (x = 0)</span><div class="coefficient-row">${[0,1,2,3,4].map(i=>`<div><label for="em-${key}-${i}">σ${i}</label><input id="em-${key}-${i}" data-em-coef="${key}" data-index="${i}" type="number" step="any" value="${f[key][i]??''}"></div>`).join('')}</div></div>`;
  const ell=f.shape==='elliptical',poly=!ell||f.loading==='polynomial',plate=f.component==='plate';
  const ids={plate:ell?(poly?'KPECE2':'KPECE1'):'KPECL',cylinder:f.orientation==='longitudinal'?(ell?'KCECLE':'KCECLL'):(ell?'KCECCE':'KCECCL'),sphere:ell?'KSECCE':'KSECCL'};
  return `<div class="assessment-grid"><div class="card"><div class="card-head"><h2>Embedded crack · ${ids[f.component]}</h2><span class="chip amber">NO FFS DISPOSITION</span></div><div class="card-body basis-form">
    <div class="plain-note" id="em-basis"><p class="method-line">An embedded crack of height 2a at offset d<sub>1</sub> (${ell?'elliptical':'infinite length'}), points A and B${ell?' and C':''}; reference stress Eq. 9C.35. Applicability is not established.</p><details class="method-notes"><summary>Method notes &amp; limitations</summary><p>An embedded crack of height 2a whose centre lies at d<sub>1</sub> from the reference surface (x = 0): ${ell?(poly?'elliptical, Eq. 9B.90 with Table 9B.5 (9B.3.9)':'elliptical, Eqs. 9B.72–9B.89 (9B.3.8)'):'infinite length, Eq. 9B.71 with Table 9B.4 (9B.3.7)'}; reference stress Eq. 9C.35. Point A is the tip nearer x = 0, point B the tip nearer x = t${ell?', point C the end of the length':''}. Cylinders and spheres use the plate solution with f<sub>w</sub> = 1 when R<sub>i</sub>/t ≥ 5 (9B.5.16–9B.5.19, 9B.6.8/9B.6.9). Applicability is not established.</p></details></div>
    <div class="field-grid">${sel('unit_system','Units',[['US','US customary'],['SI','SI']])}${sel('component','Component',[['plate','Flat plate'],['cylinder','Cylinder (Ri/t ≥ 5)'],['sphere','Sphere (Ri/t ≥ 5)']])}
    ${f.component==='cylinder'?sel('orientation','Crack orientation',[['longitudinal','Longitudinal'],['circumferential','Circumferential']]):''}${sel('shape','Crack shape',[['elliptical','Elliptical (length 2c)'],['infinite','Infinite length']])}
    ${ell?sel('loading','Primary loading',[['membrane_bending','Membrane and bending · KPECE1 form'],['polynomial','Stress polynomial · KPECE2 form']]):''}
    ${num('thickness','Thickness, t',L)}${num('depth','Crack half-height, a',L)}${num('d1','Depth of the crack centre from x = 0, d1',L)}${ell?num('half_length','Half crack length, c',L):''}
    ${plate&&ell?num('half_width','Plate half-width, W (blank = infinite)',L):''}${plate?'':num('inside_radius','Inside radius, Ri',L)}
    ${poly?coeffs('stress','Primary stress σ0–σ4'):num('membrane_stress','Membrane stress, σm',S)+num('bending_stress','Bending stress, σb (tension at x = t)',S)}${num('crack_face_pressure','Crack-face pressure, pc',S)}
    ${coeffs('residual','Residual stress σ0–σ4 (optional)')}${num('yield_strength','Yield strength',S)}${kmatNum('em',f)}
    ${sel('deepest_constraint','Points A and B',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']])}${ell?sel('tip_constraint','Point C (crack end)',[['plane_strain','Plane strain · 1/(6π)'],['plane_stress','Plane stress · 1/(2π)']]):''}${num('lr_max','Lr cut-off (Lr,max)','')}
    <div class="wide"><label for="em-source">Input source / notes</label><input id="em-source" data-em="source" maxlength="2000" value="${esc(f.source||'')}"></div></div>
    <div class="method-actions"><button type="button" id="em-run" class="button primary">Calculate</button><button type="button" id="em-from-assessment" class="button">Use assessment inputs</button></div></div></div>
    <div class="column-stack">${r?`<div class="card figure-card" id="em-figure-card"><div class="card-head"><h2>Crack geometry</h2><span class="chip">${esc(r.figure.solution+' / '+r.figure.reference_solution)}</span></div><div class="flaw-schematic" id="em-figure" data-figure="${esc(r.figure.figure_figure)}">${r.figure.svg}</div><div class="schematic-caption"><span>${esc(r.figure.caption)}</span></div></div>`:''}
    <div class="card" id="em-result"><div class="card-head"><h2>Result</h2><span class="chip">${r?esc(r.fad_status.replaceAll('_',' ').toUpperCase()):'NOT CALCULATED'}</span></div>${toolSummary('embedded',r)}${r?emResult(r)+toolSaveBar('embedded'):'<div class="empty-result">Enter the geometry and loading, then calculate.</div>'}</div></div></div>`;
}
function emResult(r){
  const fx=(v,d=4)=>exact(v,4),ref=r.reference_stress;
  const names={A:'Point A (near x = 0)',B:'Point B (near x = t)',C:'Point C (crack end)'};
  const gtext=g=>'Mm' in g?`Mm ${fx(g.Mm)} · Mb ${fx(g.Mb)}`:`${fx(g.G0)} / ${fx(g.G1)} / ${fx(g.G2)} / ${fx(g.G3)} / ${fx(g.G4)}`;
  return `<div class="card-body"><p class="plain-note" id="em-summary">${esc(r.solution)} (plate solution ${esc(r.plate_solution)}) · K by Eq. ${esc(r.k_equation)} · d1/t = ${fx(r.d1_over_t,4)} · a/t = ${fx(r.a_over_t,4)}${r.a_over_c!=null?` · a/c = ${fx(r.a_over_c,4)} · Q = ${fx(r.q,5)}`:''}${r.reversed_field?' · stress field reversed (d1/t > 0.5)':''}<br>σref = ${fx(ref.sigma_ref,6)} ${esc(r.stress_unit)} (${esc(ref.branch)}, Eq. 9C.35) · Lr = ${fx(r.lr,4)} (cut-off ${fx(r.lr_max,3)})</p>
    <div class="chart-wrap">${r.fad_svg}</div></div><div class="scroll-table"><table class="trace-table"><thead><tr><th>Point</th><th>Factors</th><th>K<sub>I</sub><sup>P</sup> (${esc(kLabel(r.k_unit))})</th><th>K<sub>I</sub><sup>R</sup></th><th>Φ</th><th>K<sub>r</sub></th></tr></thead><tbody>
    ${r.points.map(p=>`<tr><td>${names[p.position]}</td><td class="mono">${gtext(p.g)}</td><td class="mono">${kShow(p.kp,r.k_unit)}</td><td class="mono">${kShow(p.k_residual,r.k_unit)}</td><td class="mono">${fx(p.fad.phi,5)}</td><td class="mono">${fx(p.fad.kr,4)}${p.fad.within_envelope===false?' ✗':''}</td></tr>`).join('')}</tbody></table></div>
    <div class="source-note">${r.notes.map(esc).join('<br>')}<br>Reference-stress terms: ${Object.entries(ref).filter(([k,v])=>typeof v==='number'&&k!=='sigma_ref').map(([k,v])=>`${esc(k)} ${fx(v,5)}`).join(' · ')}.</div>`;
}
function bindEm(){
  const f=emForm();
  document.querySelectorAll('[data-em]').forEach(el=>el.oninput=()=>{const k=el.dataset.em;f[k]=toolValue(el,f);staleTool('emResult');});
  document.querySelectorAll('[data-em-coef]').forEach(el=>el.oninput=()=>{f[el.dataset.emCoef][Number(el.dataset.index)]=el.value===''?0:Number(el.value);staleTool('emResult');});
  document.querySelectorAll('[data-em-select]').forEach(el=>el.onchange=()=>{const k=el.dataset.emSelect;
    if(k==='unit_system'&&el.value!==f.unit_system){const toSI=el.value==='SI',Lc=v=>v==null?v:toSI?v*25.4:v/25.4,Sc=v=>v==null?v:toSI?v*0.006894757293168361:v/0.006894757293168361,Kc=v=>v==null?v:toSI?v*0.006894757293168361*0.0254**0.5:v/(0.006894757293168361*0.0254**0.5);
      for(const k2 of ['thickness','depth','d1','half_length','half_width','inside_radius'])f[k2]=Lc(f[k2]);for(const k2 of ['crack_face_pressure','yield_strength','membrane_stress','bending_stress'])f[k2]=Sc(f[k2]);
      f.stress=f.stress.map(Sc);f.residual=f.residual.map(Sc);f.toughness=Kc(f.toughness);}
    f[k]=el.value;if(k==='shape'&&el.value==='infinite')f.loading='polynomial';state.emResult=null;render();});
  $('#em-from-assessment').onclick=()=>{state.emForm=null;state.emResult=null;render();};
  $('#em-run').onclick=()=>perform(async()=>{
    const ell=f.shape==='elliptical',poly=!ell||f.loading==='polynomial',plate=f.component==='plate';
    const body={unit_system:f.unit_system,component:f.component,orientation:f.orientation,shape:f.shape,loading:poly?'polynomial':'membrane_bending',thickness:f.thickness,depth:f.depth,d1:f.d1,
      half_length:ell?f.half_length:null,half_width:plate&&ell&&f.half_width?f.half_width:null,inside_radius:plate?null:f.inside_radius,
      membrane_stress:poly?0:(f.membrane_stress||0),bending_stress:poly?0:(f.bending_stress||0),stress:poly?f.stress:null,crack_face_pressure:f.crack_face_pressure||0,
      residual_profile:f.residual.some(v=>v)?f.residual:null,yield_strength:f.yield_strength,toughness:f.toughness,deepest_constraint:f.deepest_constraint,tip_constraint:f.tip_constraint,lr_max:f.lr_max,source:f.source||''};
    state.emResult=await api('/api/embedded-crack',{method:'POST',body:JSON.stringify(body)});render();
  });
}
