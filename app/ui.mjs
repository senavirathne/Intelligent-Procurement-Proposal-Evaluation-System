import {evaluate,LABEL} from "./engine.mjs";
import {readBidFile} from "./import.mjs";

const el=id=>document.getElementById(id);
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const option=(value,text,selected)=>`<option value="${esc(value)}" ${value===selected?"selected":""}>${esc(text)}</option>`;
const chip=(r,bid)=>`<a class="chip ${r.grade}" href="#evidence/${encodeURIComponent(bid)}/${r.id}">${LABEL[r.grade]}</a>`;
const original=(r)=>`<a href="${rubric.source}#page=${r.page}" target="_blank" rel="noreferrer">CBSL tender, p.${r.page}</a>`;
const head=(title,description,action="")=>`<div class="head"><div><p class="eyebrow">Centre for Banking Studies · Catering</p><h1>${title}</h1><p class="subtitle">${description}</p></div>${action}</div>`;
const section=(body,cls="")=>`<section class="panel ${cls}">${body}</section>`;
const list=(arr)=>arr.length?`<ul class="checks">${arr.map(x=>"<li>"+esc(x)+"</li>").join("")}</ul>`:'<p class="hint">None identified.</p>';
let rubric,bids,results,originalIds,serial=0,importMessage="",importError=false,selectedBid="saffron",selectedReq="E1",left="saffron",right="palmyra",queueBid="all",queueGrade="all",matrixCategory="all",importing=false;
const rowOf=(id,req)=>results.find(b=>b.id===id)?.rows.find(r=>r.id===req);
const reqOf=id=>rubric.requirements.find(r=>r.id===id);
const pdfPath=id=>"coursework/documents/"+id+".pdf";
const byBid=id=>results.find(r=>r.id===id);
const bidOptions=id=>results.map(b=>option(b.id,b.name,id)).join("");
function metric(label,value,detail,cls=""){return `<div class="metric ${cls}"><div class="k">${label}</div><strong>${value}</strong><div class="detail">${detail}</div></div>`;}
function overview(){
  const top=results[0], issues=results.flatMap(b=>b.rows.filter(r=>r.grade!=="full")), tied=results.filter(b=>b.score===top.score);
  const risk=top.rows.find(r=>r.grade!=="full");
  const keyRisk=risk?`<p><b>${esc(top.name)}</b> still needs review for ${esc(risk.title.toLowerCase())}. ${esc(risk.risk)}</p><a href="#evidence/${top.id}/${risk.id}">Inspect supporting evidence</a>`:`<p>Compare the exhibits for the leading bid with the original tender before making a recommendation.</p><a href="#evidence/${top.id}/E1">Inspect supporting evidence</a>`;
  const matrix=rubric.requirements.filter(r=>matrixCategory==="all"||r.category===matrixCategory).map(r=>`<tr><td><span class="ref">${r.id}</span>${esc(r.title)}</td><td>${r.weight}</td>${results.map(b=>"<td>"+chip(rowOf(b.id,r.id),b.id)+"</td>").join("")}</tr>`).join("");
  return head("Evaluation overview","Compare the bids against 12 weighted requirements from the CBS catering tender.",'<button id="export">Export audit</button>')+
    `<div class="metrics">${metric("Leading score",top.score+' <small>/ 100</small>',tied.length>1?tied.length+' bids tied':esc(top.name),"leader")}${metric("Proposals",bids.length,"In this evaluation")}${metric("Open clarifications",issues.length,"Requirement–bid pairs")}</div>
    <div class="split">${section('<h2>Proposal ranking</h2><p class="hint">Weighted evidence coverage · 100 points available</p><ol class="ranking">'+results.map(b=>`<li class="rankline"><span class="num">${String(b.rank).padStart(2,"0")}</span><div><a href="#evidence/${b.id}/E1">${esc(b.name)}</a><div class="bar"><i style="width:${b.score}%"></i></div></div><b>${b.score}</b></li>`).join("")+"</ol>")}${section('<p class="eyebrow">Committee guidance</p><h2>Next review</h2>'+keyRisk,"guidance")}</div>`+
    section(`<div class="panel-head"><div><h2>Requirement coverage</h2><p class="hint">Select a status to see the passage and the scoring checks.</p></div><label class="field">Category<select id="category">${["all","Eligibility","Service delivery","Commercial"].map(v=>option(v,v==="all"?"All categories":v,matrixCategory)).join("")}</select></label></div><div class="scroll"><table class="matrix"><thead><tr><th>Requirement</th><th>Weight</th>${results.map(b=>"<th>"+esc(b.name)+"</th>").join("")}</tr></thead><tbody>${matrix}</tbody></table></div>`);
}
function evidence(){
  const b=byBid(selectedBid),r=reqOf(selectedReq),row=rowOf(selectedBid,selectedReq);
  const passages=row.evidence.map(e=>`<article class="evidence"><div class="tagline"><strong class="ref">${originalIds.has(b.id)?'<a href="'+pdfPath(b.id)+'#page='+e.page+'" target="_blank" rel="noreferrer">p.'+e.page+' · §'+esc(e.id)+'</a>':'p.'+e.page+' · §'+esc(e.id)}</strong><span>${e.alerts.length?"Qualification":esc(e.pageTitle)}</span></div><blockquote>${esc(e.text)}</blockquote><p class="hint">${esc([...e.matched,...e.alerts].join(" · "))}</p></article>`).join("");
  return head("Evidence explorer","Follow a selected finding from the tender clause to its supporting bid passages.")+
    `<div class="filters"><label>Proposal<select id="bid-select">${bidOptions(b.id)}</select></label><label>Requirement<select id="req-select">${rubric.requirements.map(v=>option(v.id,v.id+" · "+v.title,r.id)).join("")}</select></label></div>`+
    section(`<div class="panel-head"><div><p class="eyebrow">${r.id} · ${esc(r.category)}</p><h2>${esc(r.title)}</h2></div><span class="chip ${row.grade}">${LABEL[row.grade]}</span></div><p>${esc(r.description)}</p><p class="hint">${original(r)} · ${esc(r.clause)} · ${row.points} / ${row.weight} points</p>
    <div class="subgrid"><div><h3>Supported checks</h3>${list(row.covered)}</div><div><h3>Missing checks</h3>${list(row.missing)}</div></div>
    ${row.question?'<div class="finding alert"><b>Clarification for the vendor</b><p>'+esc(row.question)+'</p></div>':''}`)+
    section(`<h2>Cited evidence</h2><p class="hint">${esc(b.name)} · ${row.evidence.length} cited passage${row.evidence.length===1?"":"s"}</p>${passages||'<p class="note">No passage supported a scoring check. The original requirement is linked above.</p>'}
    <details><summary>Top retrieval candidates</summary><p class="hint">Similarity ranks passages for review. A candidate can score zero compliance points.</p>${row.nearest.map(e=>`<div class="evidence"><b class="ref">p.${e.page} §${esc(e.id)} · ${e.retrievalScore.toFixed(3)}</b><p>${esc(e.text)}</p></div>`).join("")||"<p>No matching candidate.</p>"}</details>`);
}
function compare(){
  const a=byBid(left),b=byBid(right);
  const card=x=>`<div class="scorecard"><p class="eyebrow">Rank ${x.rank}</p><h2>${esc(x.name)}</h2><strong>${x.score}</strong> <small>/ 100</small><div class="bar"><i style="width:${x.score}%"></i></div><p class="hint">${x.counts.full} fully met · ${x.counts.partial} partially met · ${x.counts.absent} not addressed</p></div>`;
  return head("Compare bids","Compare proposals under the same weights and inspect the evidence behind a difference.")+
    `<div class="filters"><label>First proposal<select id="compare-a">${bidOptions(left)}</select></label><label>Second proposal<select id="compare-b">${bidOptions(right)}</select></label></div><div class="subgrid">${card(a)}${card(b)}</div>`+
    section(`<h2>Side-by-side findings</h2><p class="hint">${a.score===b.score?"These bids have equal weighted scores.":esc(a.score>b.score?a.name:b.name)+" leads by "+Math.abs(a.score-b.score)+" points."} Select a status for the cited evidence.</p><div class="scroll"><table><thead><tr><th>Requirement</th><th>${esc(a.name)}</th><th>${esc(b.name)}</th></tr></thead><tbody>${rubric.requirements.map(r=>`<tr><td><b>${r.id}</b> · ${esc(r.title)}</td>${[a,b].map(v=>`<td>${chip(rowOf(v.id,r.id),v.id)} <small>${rowOf(v.id,r.id).points}/${r.weight}</small></td>`).join("")}</tr>`).join("")}</tbody></table></div>`);
}
function questions(){
  const rows=results.filter(b=>queueBid==="all"||b.id===queueBid).flatMap(b=>b.rows.filter(r=>r.question&&(queueGrade==="all"||r.grade===queueGrade)).map(r=>({b,r})));
  rows.sort((a,b)=>(b.r.weight-b.r.points)-(a.r.weight-a.r.points));
  return head("Clarifications","Questions are ordered by the weighted points still at issue.")+
    `<div class="filters"><label>Proposal<select id="queue-bid">${option("all","All proposals",queueBid)+bidOptions(queueBid)}</select></label><label>Finding<select id="queue-grade">${["all","partial","absent"].map(g=>option(g,LABEL[g]||"All findings",queueGrade)).join("")}</select></label></div>`+
    section(`<h2>Vendor questions <span class="ref">(${rows.length})</span></h2>${rows.map(({b,r})=>`<article class="question"><div class="tagline"><b>${esc(b.name)} · ${r.id}</b>${chip(r,b.id)}</div><h3>${esc(r.title)}</h3><p>${esc(r.question)}</p><p class="hint">${esc(r.risk)}</p></article>`).join("")||'<p>No open questions for these filters.</p>'}`);
}
function documents(){
  return head("Case documents","Open the reference files or add a proposal for a session-only comparison.")+
  section(`<h2>Import a proposal</h2><p>Choose a searchable PDF, a text file, or a single bid JSON. Your browser extracts and scores its contents. Refreshing clears the imported bid.</p><label class="field">Proposal file <input class="fileinput" id="bid-file" type="file" accept=".pdf,.txt,.json" ${importing?"disabled":""}></label><p class="hint">Up to 8 MiB and 100 pages. In text files, put a blank line between passages and <code>--- PAGE ---</code> between pages. Scanned images need OCR.</p><p id="file-feedback" class="feedback ${importError?'error':''}" role="status">${esc(importMessage)}</p>`)+
  section(`<h2>Tender and bids</h2><div class="docrow"><div><b>CBS catering tender</b><p class="hint">Primary source · 25 February 2024 · 16 pages</p></div><a href="${rubric.source}" target="_blank" rel="noreferrer">Open tender</a></div><div class="docrow"><div><b>Adapted coursework RFP</b><p class="hint">Twelve numbered requirements with academic weights</p></div><a href="coursework/documents/tender-brief.pdf" target="_blank" rel="noreferrer">Open PDF</a></div>${bids.map(b=>`<div class="docrow"><div><b>${esc(b.name)}</b><p class="hint">${b.pages.length} page${b.pages.length===1?"":"s"} · ${esc(b.summary)}</p></div>${originalIds.has(b.id)?'<a href="'+pdfPath(b.id)+'" target="_blank" rel="noreferrer">Open PDF</a>':'<button data-remove="'+b.id+'">Remove</button>'}</div>`).join("")}`)+
  section(`<h2>How scoring works</h2><p>Each requirement receives its full weight, half its weight, or zero. A qualification can cap a finding at half credit. Each score reflects the claims the engine identified. The committee verifies original documents, authenticity and unscored tender terms.</p><p class="hint">The historical tender names cost, quality and financial soundness. The numeric weights belong to this coursework. The dashboard uses BM25 retrieval and a catering vocabulary. Clarification drafts are assembled from the cited passages and missing checks.</p><div class="actions"><a href="coursework/documents/source-map.md">Source coverage map</a><a href="data/rubric.json">Machine-readable rubric</a></div>`);
}
function render(){
  const [raw,bid,req]=location.hash.slice(1).split("/"),routes={overview,evidence,compare,questions,documents};
  const view=Object.hasOwn(routes,raw)?raw:"overview";
  if(view==="evidence"){if(byBid(bid))selectedBid=bid;if(reqOf(req))selectedReq=req;}
  for(const link of document.querySelectorAll("nav a")){
    if(link.dataset.view===view)link.setAttribute("aria-current","page");else link.removeAttribute("aria-current");
  }
  el("content").innerHTML=routes[view]();document.title=el("content").querySelector("h1").textContent+" · TenderLens";
}
function recalculate(){results=evaluate(bids,rubric);}
function audit(){
  const body={schema:"tenderlens-audit-v1",rubricVersion:rubric.version,source:rubric.source,caseReference:rubric.reference,generatedAt:new Date().toISOString(),rankings:results};
  const url=URL.createObjectURL(new Blob([JSON.stringify(body,null,2)],{type:"application/json"}));
  const link=Object.assign(document.createElement("a"),{href:url,download:"tenderlens-audit.json"});link.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
}
document.addEventListener("change",async event=>{
  const target=event.target,v=target.value;
  switch(target.id){
    case "category":matrixCategory=v;break;
    case "bid-select":location.hash="evidence/"+v+"/"+selectedReq;return;
    case "req-select":location.hash="evidence/"+selectedBid+"/"+v;return;
    case "compare-a":if(v===right)right=left;left=v;break;
    case "compare-b":if(v===left)left=right;right=v;break;
    case "queue-bid":queueBid=v;break;
    case "queue-grade":queueGrade=v;break;
    case "bid-file":{
      const file=target.files?.[0];if(!file||importing)return;
      if(bids.length>=15){importError=true;importMessage="Remove an imported bid before adding another.";render();return;}
      importing=true;importError=false;importMessage="Reading and evaluating "+file.name+"…";render();
      try{const bid=await readBidFile(file,"import-"+(++serial));bids.push(bid);recalculate();importMessage=bid.name+" added. Score "+byBid(bid.id).score+"/100. Open Compare bids to review it.";}
      catch(err){importError=true;importMessage=err.message||"The file could not be read.";}
      finally{importing=false;}break;
    }
    default:return;
  }render();
});
document.addEventListener("click",e=>{
  const button=e.target.closest("button");if(!button)return;
  if(button.id==="export"){audit();return;}
  const id=button.dataset.remove;
  if(id&&!originalIds.has(id)){
    bids=bids.filter(b=>b.id!==id);if(selectedBid===id)selectedBid="saffron";if(queueBid===id)queueBid="all";
    if([left,right].includes(id)){left="saffron";right="palmyra";}
    recalculate();importError=false;importMessage="Proposal removed from this session.";render();
  }
});
async function start(){
  const load=async path=>{const response=await fetch(path);if(!response.ok)throw Error("Could not load "+path);return response.json();};
  [rubric,bids]=await Promise.all([load("data/rubric.json"),load("data/bids.json")]);
  originalIds=new Set(bids.map(b=>b.id));recalculate();render();
  window.addEventListener("hashchange",()=>{render();window.scrollTo(0,0);});
}
start().catch(e=>{el("content").textContent="Could not load the case. "+e.message;});
