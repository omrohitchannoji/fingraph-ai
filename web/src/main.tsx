import React, {useEffect, useRef, useState} from 'react';
import {createRoot} from 'react-dom/client';
import cytoscape from 'cytoscape';
import './style.css';

type GraphData = {nodes:cytoscape.ElementDefinition[];edges:cytoscape.ElementDefinition[];truncated?:boolean};
type Evidence = {txn_id:string;from_id:string;to_id:string;amount:string;currency:string;timestamp:string;memo:string};
type Result = {id:string;mode:string;status:string;stop_reason:string;summary:string;error?:string;evidence:Evidence[];alerts:{id:string;pattern:string;account:string;amount:string;currency:string;interpretation:string}[];paths:{id:string;transaction_ids:string[]}[];actions:{tool:string;input?:unknown;output:unknown}[];graph:GraphData;elapsed_seconds:number;retrieval_mode:string;limitations:string[]};
type Status = {transactions:number;graph_nodes:number;retrieval:string;extraction:string;agent:string;stream:string;retrieval_warning?:string};
const examples = [
  ['Circular flow','Check whether D-A participates in a circular transaction path.'],
  ['Near-threshold transfers','Inspect D-S for near-threshold transfers within 24 hours.'],
  ['Multi-hop lineage','Trace the time-ordered path from D-START to D-END.'],
  ['Incoming aggregation','Find fan-in patterns involving D-HUB within 24 hours.'],
  ['Outgoing dispersion','Find fan-out patterns from D-DIST within 24 hours.']
];
async function request<T>(path:string,options?:RequestInit):Promise<T>{
  const r = await fetch('/api'+path,options);
  const data = await r.json();
  if(!r.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${r.status})`);
  return data;
}
function Network({data}:{data:GraphData|null}){
  const ref=useRef<HTMLDivElement>(null);
  useEffect(()=>{
    if(!ref.current||!data)return;
    const cy=cytoscape({container:ref.current,elements:[...data.nodes,...data.edges],layout:{name:'cose',animate:false},style:[
      {selector:'node',style:{'background-color':'#245e60',label:'data(label)',color:'#1b3033','font-size':11,'text-valign':'bottom','text-margin-y':8,width:25,height:25}},
      {selector:'edge',style:{width:1.5,'line-color':'#b5c9c8','target-arrow-color':'#739594','target-arrow-shape':'triangle','curve-style':'bezier',label:'data(txn_id)','font-size':8,'text-background-color':'#fff','text-background-opacity':0.8}},
      {selector:':selected',style:{'background-color':'#bd6b30','line-color':'#bd6b30','target-arrow-color':'#bd6b30'}}
    ]});
    return ()=>cy.destroy();
  },[data]);
  return <div ref={ref} className="network" aria-label="Interactive transaction graph"/>;
}
function App(){
 const [status,setStatus]=useState<Status|null>(null),[graph,setGraph]=useState<GraphData|null>(null),[result,setResult]=useState<Result|null>(null);
 const [query,setQuery]=useState(examples[0][1]),[mode,setMode]=useState('agent'),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const [tab,setTab]=useState('evidence');
 const [token,setToken]=useState(''),[history,setHistory]=useState<{id:string;created_at:string}[]>([]),[showHistory,setShowHistory]=useState(false);
 useEffect(()=>{Promise.all([request<Status>('/status'),request<GraphData>('/graph')]).then(([s,g])=>{setStatus(s);setGraph(g)}).catch(e=>setError(e.message));},[]);
 async function investigate(){setBusy(true);setError('');setResult(null);try{const r=await request<Result>('/investigate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query,mode})});setResult(r);setGraph(r.graph);}catch(e){setError((e as Error).message);}finally{setBusy(false);}}
 async function loadHistory(){try{setHistory(await request('/history',{headers:{Authorization:`Bearer ${token}`}}));setError('');}catch(e){setError((e as Error).message);}}
 async function openHistory(id:string){try{const r=await request<Result>('/history/'+id,{headers:{Authorization:`Bearer ${token}`}});setResult(r);setGraph(r.graph);}catch(e){setError((e as Error).message);}}
 return <div className="shell">
  <aside><div className="brand">TI<span>Transaction<br/>Intelligence</span></div><div className="nav-label">WORKSPACE</div><button className={!showHistory?'nav active':'nav'} onClick={()=>setShowHistory(false)}>Investigator</button><button className={showHistory?'nav active':'nav'} onClick={()=>setShowHistory(true)}>Investigation history</button><div className="sidebar-bottom">Agentic GraphRAG<br/><span>Synthetic financial dataset</span></div></aside>
  <main><header><div><span className="eyebrow">FINANCIAL NETWORK ANALYSIS</span><h1>Follow the evidence.</h1><p>Explore transfers, trace connected accounts, and review the records behind every finding.</p></div><span className="pill">PORTFOLIO DEMO</span></header>
   <div className="stats">{[['Transactions',status?.transactions??'—'],['Graph nodes',status?.graph_nodes??'—'],['Retrieval',status?.retrieval??'Unavailable'],['Agent',status?.agent??'Unavailable']].map(([label,value])=><div key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
   {error&&<div role="alert" className="error">{error}</div>}
   {status?.retrieval_warning&&<p className="notice">{status.retrieval_warning}</p>}
   {showHistory?<section className="panel"><h2>Saved investigations</h2><p>Administrator access is required. The token is held only in this page's memory.</p><div className="row"><input type="password" value={token} onChange={e=>setToken(e.target.value)} placeholder="Administrator token" aria-label="Administrator token"/><button onClick={loadHistory}>Load history</button></div>{history.map(h=><button className="history-row" key={h.id} onClick={()=>openHistory(h.id)}>{new Date(h.created_at).toLocaleString()} · {h.id}</button>)}</section>:<section className="panel"><div className="section-heading"><h2>Open an investigation</h2><select value={mode} onChange={e=>setMode(e.target.value)} aria-label="Investigation mode"><option value="agent">Bedrock agent</option><option value="explore">Explore evidence (no LLM)</option></select></div><div className="row"><textarea value={query} onChange={e=>setQuery(e.target.value)} maxLength={1000} aria-label="Investigation question"/><button disabled={busy||query.trim().length<3} onClick={investigate}>{busy?'Investigating…':'Investigate →'}</button></div><div className="examples">{examples.map(([name,q])=><button key={name} onClick={()=>setQuery(q)} disabled={busy}>{name}</button>)}</div><p className="small">{busy?'The agent is gathering evidence. Results and tool actions will appear when the run finishes.':mode==='explore'?'Exploration retrieves records only. It does not run an autonomous investigation.':'The agent can search, traverse paths, scan patterns, and finish with cited evidence.'}</p></section>}
   <div className="workspace"><section className="panel graph-panel"><div className="section-heading"><h2>Transaction network</h2><span className="small">{result?'Selected evidence':'Dataset overview'}</span></div><Network data={graph}/>{graph?.truncated&&<p className="notice">Graph view is limited to the first 300 transactions.</p>}<p className="small">Drag to pan · Scroll to zoom · Select a node or transfer</p></section><section className="panel findings"><h2>Investigation findings</h2>{result?<><span className="pill">{result.status.replaceAll('_',' ')}</span><p>{result.summary}</p>{result.error&&<p className="error">{result.error}</p>}<p className="small">{result.elapsed_seconds}s · {result.stop_reason} · {result.retrieval_mode}</p>{result.alerts.map(a=><div className="finding" key={a.id}><strong>{a.pattern.replaceAll('_',' ')} · {a.account}</strong><p>{a.currency} {a.amount} gross transfer volume</p><small>{a.interpretation}</small></div>)}{result.paths.map(p=><div className="finding" key={p.id}><strong>Time-ordered path</strong><p>{p.transaction_ids.join(' → ')}</p></div>)}</>:<p className="muted">Run a question to see selected records, detected patterns, and supporting paths.</p>}</section></div>
   {result&&<section className="panel"><div className="tabs"><button className={tab==='evidence'?'chosen':''} onClick={()=>setTab('evidence')}>Evidence ({result.evidence.length})</button><button className={tab==='actions'?'chosen':''} onClick={()=>setTab('actions')}>Tool actions ({result.actions.length})</button></div>{tab==='evidence'?<div className="table-scroll"><table><thead><tr>{['Transaction','From → To','Amount','Time (UTC)','Memo'].map(h=><th key={h}>{h}</th>)}</tr></thead><tbody>{result.evidence.map(r=><tr key={r.txn_id}><td>{r.txn_id}</td><td>{r.from_id} → {r.to_id}</td><td>{r.currency} {r.amount}</td><td>{new Date(r.timestamp).toISOString()}</td><td>{r.memo}</td></tr>)}</tbody></table>{!result.evidence.length&&<p>No supporting records selected.</p>}</div>:result.actions.map((a,i)=><details key={i}><summary>{i+1}. {a.tool}</summary><pre>{JSON.stringify({input:a.input,output:a.output},null,2)}</pre></details>)}</section>}
   <footer>Patterns identify records for review. They do not establish fraud, intent, or regulatory violations.</footer>
  </main></div>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><App/></React.StrictMode>);
