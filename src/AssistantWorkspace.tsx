import {useEffect,useState} from 'react';
import {ArrowRight, Sparkles} from 'lucide-react';

type Source={id:string;title:string;system:string;status:string;owner:string;url?:string};
type Answer={answer:string;mode:string;sources:Source[];warnings?:string[]};
const prompts=['Show all release records','Show ownership reservations','Can I proceed with deployment?','Show CAB status','What is happening with PROJ-1842?','Show blocked Jira tickets'];
export default function AssistantWorkspace({initialQuestion=''}:{initialQuestion?:string}){
 const [question,setQuestion]=useState(''),[answer,setAnswer]=useState<Answer|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [mode,setMode]=useState('unknown');
 useEffect(()=>{fetch('/api/assistant/configuration').then(r=>r.json()).then(d=>setMode(d.mode)).catch(()=>setMode('unknown'))},[]);
 useEffect(()=>{if(initialQuestion)setQuestion(initialQuestion)},[initialQuestion]);
 async function ask(q:string){if(q.trim().length<2||busy)return;setQuestion(q);setBusy(true);setError('');setAnswer(null);try{const r=await fetch('/api/assistant/ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q}),signal:AbortSignal.timeout(30000)});const data=await r.json();if(!r.ok)throw new Error(data.detail||'Assistant unavailable');setAnswer(data)}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <><div className="welcome"><div className="eyeline"><span/> DELIVERY ASSISTANT</div><h1>Ask WorkHub</h1><p>Find change status, owners and related work in one conversation.</p></div>
 <section className="card assistant-card"><div className="eyeline"><Sparkles size={16}/> ASK A QUESTION</div><form onSubmit={e=>{e.preventDefault();ask(question)}}><textarea value={question} maxLength={1000} onChange={e=>setQuestion(e.target.value)} placeholder="For example, what is happening with PROJ-1842?"/><button className="action" disabled={busy||question.trim().length<2}>{busy?'Finding sources…':'Ask assistant'} <ArrowRight size={16}/></button></form><p>{mode==='demo'?'Demo mode uses sample records.':mode==='live'?'Live read-only mode. Results depend on configured account permissions.':'Checking connection mode…'}</p></section>
 {!answer&&<section className="card preflight"><h2>Try a question</h2><div className="prompt-list">{prompts.map(p=><button key={p} onClick={()=>ask(p)} disabled={busy}>{p} <ArrowRight size={14}/></button>)}</div></section>}
 {error&&<p className="answer" role="alert">{error}</p>}
 {answer&&<section className="card preflight" aria-live="polite"><div className="eyeline">{answer.mode==='workspace'?'WORKSPACE RECORDS':answer.mode==='model'?'MODEL ASSISTED':answer.mode==='live'?'LIVE SOURCE SUMMARY':'LOCAL DEMO ANSWER'}</div><h2>Answer</h2><p style={{whiteSpace:'pre-wrap'}}>{answer.answer}</p>{answer.warnings?.map(w=><p className="answer" key={w}>{w}. Results may be incomplete.</p>)}<h3>Supporting records</h3>{answer.sources.length?answer.sources.map(s=><div className="claim-row" key={s.id}><div><b>{s.url?.startsWith('https://')?<a href={s.url} target="_blank" rel="noreferrer">{s.id} · {s.title}</a>:`${s.id} · ${s.title}`}</b><small>{s.system} · {s.owner}</small></div><span className="pill">{s.status}</span></div>):<p>No matching sources.</p>}</section>}</>;
}
