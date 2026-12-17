const records = [
  {type:'jira',id:'PROJ-1842',title:'Customer Insights API: release readiness',meta:'Updated 38 min ago · High priority',status:'Blocked',cls:'blocked'},
  {type:'gitlab',id:'!934',title:'Release 3.8.0 — integration test fixes',meta:'GitLab · Awaiting your review',status:'Review',cls:'review'},
  {type:'csm',id:'CSM-8910',title:'Data export delay reported by customer',meta:'CSM · Linked to PROJ-1842',status:'Waiting',cls:'waiting'},
  {type:'jira',id:'PROJ-1817',title:'Document API error contract',meta:'Due today · Platform team',status:'In progress',cls:'progress'},
  {type:'jira',id:'PROJ-1798',title:'Add audit event for export completion',meta:'Due 19 Dec · Medium priority',status:'In progress',cls:'progress'},
  {type:'gitlab',id:'!921',title:'Refactor auth middleware',meta:'GitLab · Awaiting approval',status:'Review',cls:'review'},
  {type:'csm',id:'CSM-8831',title:'Customer cannot download report',meta:'CSM · SLA due tomorrow',status:'Waiting',cls:'waiting'},
  {type:'jira',id:'PROJ-1762',title:'Update service ownership record',meta:'Due 22 Dec · Low priority',status:'In progress',cls:'progress'}
];
const glyph = {jira:'J',gitlab:'◆',csm:'C'};
function render(target, list) {
  target.innerHTML = list.map(r => `<div class="item" data-id="${r.id}"><span class="type ${r.type}">${glyph[r.type]}</span><div class="item-copy"><b>${r.id} · ${r.title}</b><small>${r.meta}</small></div><span class="status ${r.cls}">${r.status}</span></div>`).join('');
  document.querySelectorAll('.item').forEach(x => x.onclick = () => toast(`${x.dataset.id} opened — connector action will be available in the next phase.`));
}
render(document.getElementById('focus'), records.slice(0,4));
render(document.getElementById('allWork'), records);
let timer;
function toast(msg) { const el=document.getElementById('toast'); el.textContent=msg; el.classList.add('show'); clearTimeout(timer); timer=setTimeout(()=>el.classList.remove('show'),3000); }
const q=document.getElementById('query'), suggestions=document.querySelector('.suggestions');
q.onfocus=()=>suggestions.style.display='block';
document.addEventListener('click',e=>{if(!e.target.closest('.search'))suggestions.style.display='none';});
document.querySelectorAll('.suggestions button').forEach(b=>b.onclick=()=>{q.value=b.dataset.q;suggestions.style.display='none';q.focus();});
function search() {
  let term=q.value.trim().toLowerCase();
  if(!term) return toast('Type a question or search term first.');
  term=term.replace('what is the status of ','').replace('?','');
  const found=records.filter(r=>`${r.id} ${r.title} ${r.meta}`.toLowerCase().includes(term));
  if(found.length){render(document.getElementById('focus'),found);toast(`Found ${found.length} relevant result${found.length>1?'s':''} with source references.`);}
  else toast('No matching demo records. Try PROJ-1842 or CSM-8910.');
}
document.getElementById('searchBtn').onclick=search;
q.onkeydown=e=>{if(e.key==='Enter')search();};
document.onkeydown=e=>{if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();q.focus();}};
const claims=[
  {resource:'UAT / Customer Insights API',owner:'Priya Nair',team:'Platform · PROJ-1842',time:'18 min remaining',state:'active',initials:'PN'},
  {resource:'release/3.8.0',owner:'Daniel Kim',team:'Release · !934',time:'1 hr 12 min remaining',state:'active',initials:'DK'},
  {resource:'UAT / reporting-export',owner:'You',team:'Platform · PROJ-1798',time:'You own this',state:'mine',initials:'AR'}
];
function renderClaims(){document.getElementById('claims').innerHTML=claims.map(c=>`<div class="claim"><span class="claim-avatar ${c.state}">${c.initials}</span><div class="claim-copy"><b>${c.resource}</b><small>${c.owner} · ${c.team}</small></div><span class="claim-time ${c.state}">${c.time}</span><button class="claim-action">${c.state==='mine'?'Release':'Contact'}</button></div>`).join('');document.querySelectorAll('.claim-action').forEach((b,i)=>b.onclick=()=>{if(claims[i].state==='mine'){claims.splice(i,1);renderClaims();toast('Claim released. The resource is available to the team.');}else toast(`Draft ready: ask ${claims[i].owner} to coordinate before changing this resource.`);});}
renderClaims();
function view(name){document.querySelectorAll('.page').forEach(x=>x.classList.add('hidden'));document.getElementById(name).classList.remove('hidden');document.getElementById('crumb').textContent=name==='overview'?'Overview':name==='work'?'My work':name==='guard'?'Change Guard':name==='settings'?'Connections':'Knowledge';document.querySelectorAll('.nav[data-view]').forEach(x=>x.classList.toggle('active',x.dataset.view===name));}
document.querySelectorAll('.nav[data-view]').forEach(b=>b.onclick=()=>view(b.dataset.view));
document.querySelectorAll('.filter').forEach(b=>b.onclick=()=>{view('work');const found=records.filter(r=>r.type===b.dataset.type);render(document.getElementById('allWork'),found);toast(`Showing ${found.length} ${b.dataset.type.toUpperCase()} records.`);});
document.getElementById('viewAll').onclick=()=>view('work');
document.getElementById('create').onclick=()=>toast('Create-item flow is ready for connector wiring.');
document.getElementById('knowledgeSearch').onclick=()=>{view('overview');q.focus();};
document.getElementById('refreshClaims').onclick=()=>{renderClaims();toast('Claims refreshed just now.');};
document.getElementById('claimNew').onclick=()=>{view('guard');document.getElementById('resourceInput').focus();toast('Enter the shared resource you want to reserve.');};
document.getElementById('checkConflict').onclick=()=>{const value=document.getElementById('resourceInput').value.trim().toLowerCase();const result=document.getElementById('conflictResult');if(!value){result.className='conflict-result warn-result';result.textContent='Enter a resource first.';return;}const match=claims.find(c=>`${c.resource} ${c.team}`.toLowerCase().includes(value));if(match){result.className='conflict-result conflict';result.innerHTML=`<b>Conflict found</b><br>${match.resource} is claimed by ${match.owner} (${match.team}). Contact them before changing or deploying.`;}else{result.className='conflict-result clear';result.innerHTML='<b>No active claim found</b><br>You can request this resource, subject to the team policy and final server-side check.';}};
