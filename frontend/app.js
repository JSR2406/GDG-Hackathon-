// Never send tokens or demo data to a hard-coded remote domain.
const API_BASE = ['localhost', '127.0.0.1'].includes(location.hostname) && location.port === '3000'
    ? `${location.protocol}//${location.hostname}:8000/api/v1` : '/api/v1';
const categories = ['textbook', 'lab equipment', 'drafting tools', 'stationery', 'clothing', 'electronics', 'dorm essentials', 'accessories', 'general'];
const sessions = new Map();
let actor = null;
const byId = id => document.getElementById(id);
const status = (id, message) => { byId(id).textContent = message; };
const value = id => byId(id).value.trim();

function option(select, val, label) {
    const node = document.createElement('option');
    node.value = val; node.textContent = label; select.append(node);
}
function card(text) {
    const node = document.createElement('div');
    node.className = 'grid-card';
    node.style.marginTop = '12px';
    node.textContent = text;
    return node;
}
function renderList(id, rows, format) {
    const container = byId(id);
    container.replaceChildren(...rows.map(row => card(format(row))));
    if (!rows.length) container.append(card('No demonstration records.'));
}
async function api(path, { method = 'GET', json, form, anonymous = false } = {}) {
    if (!anonymous && !actor) throw new Error('Create a synthetic demo session first.');
    const headers = {};
    if (!anonymous) headers.Authorization = `Bearer ${actor.access_token}`;
    if (json !== undefined) headers['Content-Type'] = 'application/json';
    const response = await fetch(API_BASE + path, {
        method, headers, ...(form ? { body: form } : json !== undefined ? { body: JSON.stringify(json) } : {}),
        signal: AbortSignal.timeout(10000)
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'Demo request rejected or unavailable');
    return data;
}
function switchTab(id) {
    document.querySelectorAll('.view-section').forEach(node => node.classList.toggle('active', node.id === id));
    document.querySelectorAll('.tab-nav [data-target]').forEach(node => node.classList.toggle('active', node.dataset.target === id));
    if (id === 'barter') void loadItems();
    if (id === 'matches') void loadMatches();
    if (id === 'lostfound') void loadLostFound();
    if (id === 'leaderboard') void loadLeaderboard();
}
function updateSession(next) {
    actor = next;
    byId('headerName').textContent = next ? next.name : 'No demo participant';
    // Remove prior actor's content rather than displaying it under a new session.
    ['matchesList','leaderboardList','lostFoundList'].forEach(id => byId(id).replaceChildren());
    ['itemResponse','imageResponse','barterResponse','matchResponse','lostFoundResponse','leaderboardResponse'].forEach(id => status(id,''));
    byId('itemSelectBarter').replaceChildren();
}
function refreshSessionSelect() {
    const select = byId('sessionSelect');
    select.replaceChildren();
    option(select, '', 'Select a participant created here');
    for (const current of sessions.values()) option(select, String(current.id), current.name);
    select.value = actor ? String(actor.id) : '';
}
document.querySelectorAll('[data-target]').forEach(node => node.addEventListener('click', () => switchTab(node.dataset.target)));
document.querySelectorAll('[data-categories]').forEach(select => categories.forEach(c => option(select, c, c)));

byId('demoForm').addEventListener('submit', async event => {
    event.preventDefault();
    try {
        const next = await api('/users/demo-session', { method:'POST', json:{consent_synthetic:byId('demoConsent').checked}, anonymous:true });
        sessions.set(next.id, next); updateSession(next); refreshSessionSelect();
        status('authResponse', 'Synthetic participant created. You can switch to other participants created in this browser tab.');
    } catch (e) { status('authResponse', e.message); }
});
byId('sessionSelect').addEventListener('change', event => updateSession(sessions.get(Number(event.target.value)) || null));

byId('checkFixture').addEventListener('click', async () => {
    try {
        if (!actor) throw new Error('Create a synthetic demo session first.');
        const canvas = document.createElement('canvas'); canvas.width = 80; canvas.height = 80;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle='#d1fae5'; ctx.fillRect(0,0,80,80);
        ctx.fillStyle='#047857'; ctx.fillRect(20,20,40,40);
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/png'));
        const form = new FormData(); form.append('file', blob, 'synthetic-geometric-fixture.png');
        form.append('consent_synthetic', 'true');
        const r = await api(`/items/users/${actor.id}/items/upload-photo`, {method:'POST', form});
        status('imageResponse', `Result: ${r.status}; confidence unavailable. ${r.message}`);
    } catch (e) { status('imageResponse', e.message); }
});
byId('itemForm').addEventListener('submit', async e => {
    e.preventDefault();
    try {
        if (!actor) throw new Error('Create a synthetic demo session first.');
        const r = await api(`/items/users/${actor.id}/items`, {method:'POST', json:{
            name:value('itemName'), category:value('itemCategory'), condition:value('itemCondition'),
            consent_synthetic:byId('itemConsent').checked
        }});
        status('itemResponse', `Synthetic listing created: ${r.name}. No classification or physical listing verified.`); e.target.reset();
    } catch (err) { status('itemResponse', err.message); }
});
async function loadItems() {
    try {
        if (!actor) throw new Error('Create a synthetic demo session first.');
        const id = actor.id;
        const rows = await api(`/items/users/${id}/items`);
        if (actor?.id !== id) return;
        const select = byId('itemSelectBarter'); select.replaceChildren(); option(select, '', 'Choose available item');
        rows.filter(row => row.status === 'available').forEach(row => option(select, String(row.id), row.name));
    } catch(e) { status('barterResponse',e.message); }
}
byId('barterIntentForm').addEventListener('submit', async e => {
    e.preventDefault();
    try {
        if (!actor) throw new Error('Create a synthetic demo session first.');
        const r = await api(`/barter/barter-intents?user_id=${actor.id}`, {method:'POST', json:{
            item_id:Number(value('itemSelectBarter')), want_category:value('wantCategory'),
            want_description:value('description')
        }});
        status('barterResponse', r.match_found ? 'Exact-category candidate reserved. Each participant can now view and accept it.' : r.message);
        await loadItems();
    } catch(err) { status('barterResponse',err.message); }
});
async function loadMatches() {
    try {
        if (!actor) throw new Error('Create a synthetic demo session first.');
        const id=actor.id;
        const rows=await api(`/matches/${id}`);
        if (actor?.id!==id) return;
        const target=byId('matchesList'); target.replaceChildren();
        for (const row of rows) {
            const node=card(`${row.type} · ${row.status} · ${row.participants.map(p=>p.user_name+' offers '+p.item_name+' and requests '+p.wants).join('; ')}`);
            if (row.status==='pending' && !row.accepted_by.includes(id)) {
                const btn=document.createElement('button'); btn.className='btn-primary'; btn.textContent='Accept demo reservation';
                btn.addEventListener('click',async()=>{
                    if(actor?.id!==id)return;
                    try { const r=await api(`/matches/${row.id}/accept?user_id=${id}`,{method:'POST'}); status('matchResponse',r.message); await loadMatches(); }
                    catch(e){status('matchResponse',e.message);}
                }); node.append(btn);
            }
            target.append(node);
        }
        if(!rows.length)target.append(card('No matches for this participant.'));
    } catch(e){status('matchResponse',e.message);}
}
byId('refreshMatches').addEventListener('click',()=>void loadMatches());
async function loadLostFound() {
    try { renderList('lostFoundList',await api('/lost-found/'),r=>`${r.type} · ${r.item_name} · ${r.description||''}`); }
    catch(e){status('lostFoundResponse',e.message);}
}
byId('lostFoundForm').addEventListener('submit',async e=>{
    e.preventDefault();
    try {
        if(!actor)throw new Error('Create a synthetic demo session first.');
        await api(`/lost-found/?user_id=${actor.id}`,{method:'POST',json:{item_name:value('lostFoundItemName'),
            category:value('lostFoundCategory'),type:value('lostFoundType'),description:value('lostFoundDescription'),
            consent_synthetic:byId('lfConsent').checked}});
        status('lostFoundResponse','Synthetic text notice created; no messages sent.'); e.target.reset(); await loadLostFound();
    }catch(err){status('lostFoundResponse',err.message);}
});
async function loadLeaderboard() {
    try{renderList('leaderboardList',await api('/eco-credits/leaderboard/top'),r=>`#${r.rank} ${r.user_name} · ${r.total_eco_credits} demo points`);}
    catch(e){status('leaderboardResponse',e.message);}
}
byId('refreshLeaderboard').addEventListener('click',()=>void loadLeaderboard());
refreshSessionSelect();
