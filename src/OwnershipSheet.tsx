import {useEffect,useState} from 'react';
import {Download} from 'lucide-react';
import ClientMatrix from './ClientMatrix';
type Row={id:string;title:string;system:string;status:string;owner:string;project:string;stage:string};
export default function OwnershipSheet(){
 const [rows,setRows]=useState<Row[]>([]),[filter,setFilter]=useState(''),[error,setError]=useState('');
 useEffect(()=>{fetch('/api/assistant/ownership').then(r=>{if(!r.ok)throw new Error();return r.json()}).then(setRows).catch(()=>setError('Could not load ownership records.'))},[]);
 const visible=rows.filter(r=>Object.values(r).join(' ').toLowerCase().includes(filter.toLowerCase()));
 function exportCsv(){const fields:(keyof Row)[]=['id','title','project','owner','stage','system','status'];const cell=(v:string)=>'"'+(/^[=+@\-\t\r]/.test(v)?"'"+v:v).replace(/"/g,'""')+'"';const csv=[fields.join(','),...visible.map(r=>fields.map(k=>cell(r[k])).join(','))].join('\r\n');const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='work-ownership.csv';a.click();URL.revokeObjectURL(url)}
 return <><div className="welcome"><div className="eyeline"><span/> TEAM VISIBILITY</div><h1>Ownership sheet</h1><p>See client coverage and who owns each change.</p></div><ClientMatrix/><section className="card preflight"><div className="card-head"><h2>Change register</h2><button className="action" onClick={exportCsv} disabled={!visible.length}><Download size={16}/> Export CSV</button></div><input className="field" value={filter} onChange={e=>setFilter(e.target.value)} placeholder="Filter by project, owner or ticket"/><p>Sample records. Stages are illustrative.</p>{error&&<p role="alert">{error}</p>}<div className="table-scroll"><table className="ownership-table"><thead><tr>{['Change','Project','Owner','Stage','System'].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{visible.map(r=><tr key={r.id}><td><b>{r.id}</b><small>{r.title}</small></td><td>{r.project}</td><td>{r.owner}</td><td>{r.stage}</td><td>{r.system}</td></tr>)}</tbody></table></div></section></>;
}
