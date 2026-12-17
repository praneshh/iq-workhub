import {useState} from 'react';
import {Download} from 'lucide-react';
type Cell={name:string;status:string};
type Matrix={clients:string[];components:string[];cells:Record<string,Cell>};
const initial:Matrix={clients:['Client A','Client B','Client C'],components:['Escalation','SP','SP Admin','HUB API','Microsite'],cells:{
 '0:0':{name:'Alex Rivera',status:'In Dev'},'0:1':{name:'Priya Nair',status:'In UAT'},
 '1:0':{name:'Daniel Kim',status:'QA Completed'},'2:2':{name:'Alex Rivera',status:'Waiting for CAB Approval'}
}};
const storageKey='workhub-demo-client-matrix-v1';
const statuses=['','In Dev','In UAT','QA Completed','Waiting for CAB Approval','CAB Approved','Prod in Progress','Released to Prod','Blocked'];
export default function ClientMatrix(){
 const [matrix,setMatrix]=useState<Matrix>(()=>{try{const raw=localStorage.getItem(storageKey);return raw?JSON.parse(raw):initial}catch{return initial}}),[client,setClient]=useState(''),[component,setComponent]=useState('');
 function update(next:Matrix){setMatrix(next);try{localStorage.setItem(storageKey,JSON.stringify(next))}catch{/* Storage may be unavailable */}}
 function edit(key:string,field:keyof Cell,value:string){const previous=matrix.cells[key]??{name:'',status:''};update({...matrix,cells:{...matrix.cells,[key]:{...previous,[field]:value}}})}
 function add(kind:'clients'|'components',value:string){const v=value.trim();if(!v||matrix[kind].some(x=>x.toLowerCase()===v.toLowerCase()))return;update({...matrix,[kind]:[...matrix[kind],v]});kind==='clients'?setClient(''):setComponent('')}
 function exportCsv(){const escape=(s:string)=>'"'+(/^[=+@\-\t\r]/.test(s)?"'"+s:s).replace(/"/g,'""')+'"';const head=['Client',...matrix.components.flatMap(c=>[c+' Name',c+' Status'])];const rows=matrix.clients.map((c,i)=>[c,...matrix.components.flatMap((_,j)=>{const v=matrix.cells[i+':'+j];return [v?.name||'',v?.status||'']})]);const blob=new Blob(['\ufeff'+[head,...rows].map(r=>r.map(escape).join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download='client-component-tracker.csv';a.click();URL.revokeObjectURL(url)}
 return <section className="card matrix-card"><div className="card-head"><div><div className="eyeline">CLIENT TRACKER</div><h2>Client and component matrix</h2></div><button className="action" onClick={exportCsv}><Download size={15}/> Export CSV</button></div>
 <p>Each client has a name and status under each component. Edit sample cells locally in this browser.</p>
 <div className="stage-legend" aria-label="Release status sequence">{statuses.filter(Boolean).map(s=><span key={s} data-status={s}>{s}</span>)}</div>
 <div className="matrix-tools"><form onSubmit={e=>{e.preventDefault();add('clients',client)}}><input className="field" value={client} onChange={e=>setClient(e.target.value)} placeholder="New client name" maxLength={80}/><button className="link">Add client</button></form><form onSubmit={e=>{e.preventDefault();add('components',component)}}><input className="field" value={component} onChange={e=>setComponent(e.target.value)} placeholder="New component" maxLength={80}/><button className="link">Add component</button></form></div>
 <div className="table-scroll"><table className="matrix-table"><thead><tr><th rowSpan={2}>Client</th>{matrix.components.map(c=><th key={c} colSpan={2}>{c}</th>)}</tr><tr>{matrix.components.map(c=><th key={c} colSpan={2} className="subhead-cell">Name / Status</th>)}</tr></thead><tbody>{matrix.clients.map((c,i)=><tr key={c}><th>{c}</th>{matrix.components.map((component,j)=>{const key=i+':'+j,v=matrix.cells[key];return <td key={component}><div className="matrix-cell"><input aria-label={c+' '+component+' owner'} placeholder="Name" value={v?.name||''} onChange={e=>edit(key,'name',e.target.value)}/><select data-status={v?.status||""} aria-label={c+' '+component+' status'} value={v?.status||''} onChange={e=>edit(key,'status',e.target.value)}>{[...new Set([...statuses,...(v?.status?[v.status]:[])])].map(s=><option key={s} value={s}>{s||'Status'}</option>)}</select></div></td>})}</tr>)}</tbody></table></div><p className="workspace-note">Local demo only. Changes are saved in this browser when storage is available. Export a CSV to share through your approved process.</p></section>;
}
