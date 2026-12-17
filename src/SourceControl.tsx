import {useEffect,useState} from 'react';
import {GitBranch, GitPullRequest, RefreshCw, ShieldAlert, ExternalLink} from 'lucide-react';
import GitLabGroup from './GitLabGroup';

type RequestItem={provider:string;repo:string;number:number;title:string;author:string;source:string;target:string;sha:string;url?:string;draft:boolean;files?:string[]};
const sample:RequestItem[]=[
 {provider:'gitlab',repo:'platform/insights',number:934,title:'Release 3.8 integration fixes',author:'Priya Nair',source:'fix/export',target:'release/3.8',sha:'demo-a',draft:false,files:['src/export.ts','config/uat.yml']},
 {provider:'gitlab',repo:'platform/insights',number:938,title:'Update UAT export settings',author:'Daniel Kim',source:'feature/uat-config',target:'release/3.8',sha:'demo-b',draft:false,files:['config/uat.yml']},
 {provider:'github',repo:'platform/portal',number:128,title:'Improve delivery dashboard',author:'Alex Rivera',source:'feature/dashboard',target:'main',sha:'demo-c',draft:true,files:['src/dashboard.tsx']}
];
async function get(path:string){const r=await fetch('/api/source-control'+path,{signal:AbortSignal.timeout(30000)});if(!r.ok)throw new Error('Source control service unavailable or credentials lack access');return r.json()}
export default function SourceControl(){
 const [items,setItems]=useState<RequestItem[]>(sample),[demo,setDemo]=useState(true),[filter,setFilter]=useState('All'),[selected,setSelected]=useState<RequestItem|null>(null),[message,setMessage]=useState(''),[busy,setBusy]=useState(false),[status,setStatus]=useState<Record<string,{configured:boolean;repositories:number}>>({}),[overlap,setOverlap]=useState<string[]|null>(null);
 useEffect(()=>{get('/status').then(setStatus).catch(()=>setMessage('API offline. Sample data is available.'))},[]);
 async function load(){setBusy(true);setMessage('');setSelected(null);setOverlap(null);try{const live=await get('/requests');setItems(live);setDemo(false)}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}}
 async function paths(item:RequestItem){if(demo)return item.files??[];return (await get('/'+item.provider+'/'+item.repo.split('/').map(encodeURIComponent).join('/')+'/requests/'+item.number+'/files')).files as string[]}
 async function inspect(item:RequestItem){setSelected(item);setOverlap(null);setMessage('');setBusy(true);try{const own=await paths(item);const matches:string[]=[];let incomplete=false;for(const other of items.filter(x=>x.provider===item.provider&&x.repo===item.repo&&x.number!==item.number&&x.target===item.target)){try{const theirs=await paths(other);matches.push(...own.filter(f=>theirs.includes(f)).map(f=>f+' · #'+other.number))}catch{incomplete=true}}setOverlap(matches);if(incomplete)setMessage('Some requests could not be checked. Results may be incomplete.')}catch(e){setMessage((e as Error).message)}finally{setBusy(false)}}
 return <><div className="welcome"><div className="eyeline"><span/> ENGINEERING WORKSPACE</div><h1>Source control</h1><p>Review pull requests, merge requests and overlapping file changes.</p></div>
 <GitLabGroup/>
 <div className="source-status">{['GitLab','GitHub'].map(p=><div className="card" key={p}><div className="eyeline">{p.toUpperCase()}</div><h2>{status[p.toLowerCase()]?.configured?'Configured':'Not connected'}</h2><p>{status[p.toLowerCase()]?.repositories??0} configured repositories</p></div>)}</div>
 <section className="card"><div className="card-head"><div><div className="eyeline">{demo?'SAMPLE DATA':'CONNECTED REPOSITORIES'}</div><h2>Open requests</h2></div><button className="action" disabled={busy||!Object.values(status).some(s=>s.configured)} onClick={load}><RefreshCw size={15}/>{busy?'Loading':'Load live'}</button></div>
 <div className="source-filters">{['All','GitLab','GitHub'].map(p=><button key={p} className={filter===p?'current':''} onClick={()=>setFilter(p)}>{p}</button>)}{!demo&&<button onClick={()=>{setDemo(true);setItems(sample);setSelected(null);setOverlap(null);setMessage('')}}>Show sample</button>}</div>
 {items.filter(x=>filter==='All'||x.provider===filter.toLowerCase()).map(x=><button className="record" key={x.provider+x.repo+x.number} disabled={busy} onClick={()=>inspect(x)}><span className="source"><GitPullRequest size={18}/></span><span className="record-text"><b>{x.title}</b><small>{x.provider} · {x.repo} · #{x.number} · {x.author}</small></span><span className="pill">{x.draft?'Draft':'Open'}</span></button>)}
 {!items.length&&<p>No open requests returned for configured repositories.</p>}</section>
 {selected&&<section className="card preflight"><div className="eyeline">CHANGE ANALYSIS</div><h2>{selected.title}</h2><p><GitBranch size={14}/> {selected.source} → {selected.target}</p>{busy?<p>Checking changed files…</p>:overlap!==null&&<><h3><ShieldAlert size={17}/> {overlap.length?'Potential file overlap':'No file overlap found in checked requests'}</h3>{overlap.map(f=><p key={f}>{f}</p>)}<p>Shared file paths indicate coordination risk. A clean result does not guarantee a merge will succeed.</p></>}
 {selected.url&&/^https:\/\//.test(selected.url)&&<a href={selected.url} target="_blank" rel="noreferrer"><ExternalLink size={14}/> Open source request</a>}</section>}
 {message&&<p className="answer" role="status">{message}</p>}</>;
}
