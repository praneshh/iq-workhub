import {useEffect,useState} from 'react';
import {ArrowRight, Code2, Globe, Search, Users} from 'lucide-react';
type Change={id:string;title:string;project:string;owner:string;stage:string;system:string};
const stages=['Change request','Development','QA','Release instructions','Production'];
export default function WebsiteWorkspace({ask}:{ask:(question:string)=>void}){
 const [rows,setRows]=useState<Change[]>([]),[filter,setFilter]=useState(''),[selected,setSelected]=useState(''),[error,setError]=useState('');
 useEffect(()=>{fetch('/api/assistant/ownership').then(r=>{if(!r.ok)throw new Error();return r.json()}).then(setRows).catch(()=>setError('Project catalog unavailable.'))},[]);
 const projects=[...new Set(rows.map(r=>r.project))].filter(p=>p.toLowerCase().includes(filter.toLowerCase()));
 const current=projects.includes(selected)?selected:projects[0];
 const changes=rows.filter(r=>r.project===current);
 return <><div className="welcome"><div className="eyeline"><span/> IQVIA DELIVERY WORKSPACE</div><h1>Website projects</h1><p>Explore .NET website changes, owners and release context.</p></div>
 <section className="card"><div className="card-head"><h2>Manual release workflow</h2></div><div className="workflow-strip">{stages.map((s,i)=><div key={s}><span>{i+1}</span><b>{s}</b>{i<stages.length-1&&<ArrowRight size={14}/>}</div>)}</div><p>Jira or CSM request → GitLab branch → manual UAT QA → release instructions → manual production release.</p></section>
 <div className="website-grid"><section className="card"><div className="card-head"><h2>Project catalog</h2></div><div className="catalog-search"><Search size={16}/><input placeholder="Find a project" value={filter} onChange={e=>setFilter(e.target.value)}/></div>{projects.map(p=><button className={'catalog-item '+(p===current?'current':'')} key={p} onClick={()=>setSelected(p)}><Globe size={18}/><span>{p}</span><ArrowRight size={14}/></button>)}{error&&<p role="alert">{error}</p>}</section>
 <section className="card"><div className="eyeline">PROJECT DETAILS</div><h2>{current||'No project selected'}</h2><p>Illustrative project records for the .NET delivery team.</p>{changes.map(c=><div className="claim-row" key={c.id}><div><b>{c.id} · {c.title}</b><small><Users size={13}/> {c.owner} · {c.stage}</small></div><span className="pill">{c.system}</span></div>)}{current&&<button className="action" onClick={()=>ask('Who is working on '+current+'?')}><Code2 size={16}/> Ask about project</button>}</section></div>
 <p className="workspace-note">Sample catalog only. No network folders, UAT or production servers are connected.</p></>;
}
