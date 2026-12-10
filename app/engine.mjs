const STOP=new Set("a an the and for are as at by from in of on or our that the their this through to with is its a them them each be an it under provide give identify show".split(" "));
const NUMBERS={one:1,two:2,three:3,four:4,five:5,six:6,seven:7,eight:8,nine:9};
const MONTHS="january february march april may june july august september october november december".split(" ");
export const LABEL={full:"Fully met",partial:"Partially met",absent:"Not addressed"};
export const CREDIT={full:1,partial:0.5,absent:0};

export function normalize(text) {
  return text.normalize("NFKD").toLowerCase().replace(/[\u0300-\u036f]/g,"")
    .replace(/[’']/g,"").replace(/[-\u2010\u2011\u2013\u2014]/g," ")
    .replace(/(?<=\d),(?=\d{3}\b)/g,"").replace(/\b(\d{1,2})(?:st|nd|rd|th)\b/g,"$1")
    .replace(/\b(one|two|three|four|five|six|seven|eight|nine)\b/g,w=>NUMBERS[w])
    .replace(/\b(\d{1,2})[./](\d{1,2})[./](\d{4})\b/g,(s,d,m,y)=>MONTHS[+m-1]?d+" "+MONTHS[+m-1]+" "+y:s)
    .replace(/\b(\d{4}) (\d{2}) (\d{2})\b/g,(s,y,m,d)=>MONTHS[+m-1]?(+d)+" "+MONTHS[+m-1]+" "+y:s)
    .replace(/\s+/g," ").trim();
}

function tokens(text) {
  return (normalize(text).match(/[a-z0-9]+/g)||[]).filter(t=>!STOP.has(t)).map(t=>
    t.length>4 && t.endsWith("ies") ? t.slice(0,-3)+"y" :
    t.length>3 && t.endsWith("s") && !t.endsWith("ss") ? t.slice(0,-1) : t);
}

export function buildIndex(bid,requirements) {
  const passages=bid.pages.flatMap((page,i)=>page.passages.map(p=>{
    const normalized=normalize(p.text), terms=tokens(p.text), words=new Map();
    for (const w of terms) words.set(w,(words.get(w)||0)+1);
    const concepts=requirements.map(r=>r.aliases.reduce((n,s)=>n+Number(normalized.includes(normalize(s))),0));
    return {...p,page:i+1,pageTitle:page.title,normalized,words,length:terms.length,concepts,norm:Math.hypot(...concepts)};
  }));
  const df=new Map();
  for (const p of passages) for (const w of p.words.keys()) df.set(w,(df.get(w)||0)+1);
  return {passages,df,meanLength:passages.reduce((n,p)=>n+p.length,0)/Math.max(passages.length,1)};
}

export function retrieve(index,r,dimension,mode="hybrid") {
  const query=new Set(tokens(r.title+" "+r.description)), n=index.passages.length;
  const ranked=index.passages.map(p=>{
    let lexical=0;
    for (const term of query) {
      const tf=p.words.get(term)||0;
      if (!tf) continue;
      const df=index.df.get(term), idf=Math.log(1+(n-df+0.5)/(df+0.5));
      lexical+=idf*(tf*2.2)/(tf+1.2*(0.25+0.75*p.length/(index.meanLength||1)));
    }
    return {p,lexical,semantic:p.norm?p.concepts[dimension]/p.norm:0};
  });
  const max=Math.max(0,...ranked.map(h=>h.lexical))||1;
  for (const h of ranked) h.score=mode==="bm25"?h.lexical/max:0.55*h.lexical/max+0.45*h.semantic;
  return ranked.sort((a,b)=>b.score-a.score||a.p.page-b.p.page||a.p.id.localeCompare(b.p.id));
}

function validity(text,check) {
  let start=null, finish=null;
  const date=/\b(\d{1,2}) (january|february|march|april|may|june|july|august|september|october|november|december) (\d{4})\b/g;
  for (const m of text.matchAll(date)) {
    const iso=m[3]+"-"+String(MONTHS.indexOf(m[2])+1).padStart(2,"0")+"-"+m[1].padStart(2,"0");
    const d=new Date(iso+"T00:00:00Z");
    if (!Number.isFinite(+d)||d.toISOString().slice(0,10)!==iso) continue;
    const before=text.slice(Math.max(0,m.index-55),m.index);
    if (/(?:valid from|starts? on|effective from)\s*$/.test(before)) start=iso;
    if (/(?:until|through|ending|ends?(?: on)?|expires?(?: on)?|expired(?: on)?|expiry(?: date)?(?: (?:is|of|on))?|valid to|to)\s*$/.test(before)) finish=iso;
    if (!finish && check.dateRole==="licence" && /(?:covers?|valid (?:at|on)) (?:the )?(?:bid closing (?:date )?(?:of )?)?\s*$/.test(before) && iso===check.dateTarget) finish=iso;
  }
  return {met:Boolean(finish && finish>=check.dateTarget && (!start||start<=check.dateTarget)),
    adverse:Boolean((finish && finish<check.dateTarget)||(start && start>check.dateTarget))};
}

const NEG=/\b(?:no|neither|never|without|does not|do not|cannot|not yet)\b[^.;!?]{0,38}$/;
function recognized(c,text) {
  if (c.dateTarget) return validity(text,c).met;
  const units=c.scope==="passage"?[text]:text.split(/[.!?;](?:\s|$)/);
  return units.some(s=>{
    const m=new RegExp(c.pattern,"i").exec(s);
    if (!m || (c.exclude && new RegExp(c.exclude,"i").test(s))) return false;
    const prefix=s.slice(0,m.index);
    if (NEG.test(prefix)||/\b(?:does not|do not|will not|cannot)\b[^,.;!?]*$/.test(prefix)) return false;
    return !/\b(outside our offer|is excluded|are excluded|cannot be (?:provided|accepted))\b/.test(s);
  });
}
function exceptions(r,text) {
  const flags=new Set();
  for (const expr of r.adverse) {
    const m=new RegExp(expr,"i").exec(text);
    if (m&&!NEG.test(text.slice(0,m.index))) flags.add("Qualification in the bid");
  }
  for (const c of r.checks) if (c.dateTarget && validity(text,c).adverse) flags.add("Validity does not cover the required date");
  return [...flags];
}
function citation(h) {
  return {id:h.p.id,page:h.p.page,pageTitle:h.p.pageTitle,text:h.p.text,retrievalScore:+h.score.toFixed(4)};
}
export function assessRequirement(index,r,dimension) {
  const ranked=retrieve(index,r,dimension),evidence=[],covered=new Set(),qualifications=[];
  for (const [i,h] of ranked.entries()) {
    if (!h.p.concepts[dimension]) continue;
    const alerts=exceptions(r,h.p.normalized);
    if (i>=5&&!alerts.length) continue;
    const matched=r.checks.filter(c=>recognized(c,h.p.normalized)).map(c=>c.label);
    if (!matched.length&&!alerts.length) continue;
    for (const label of matched) covered.add(label);
    const ref=citation(h);
    evidence.push({...ref,matched,alerts});
    for (const reason of alerts) qualifications.push({id:ref.id,page:ref.page,reason});
  }
  const missing=r.checks.filter(c=>!covered.has(c.label)).map(c=>c.label);
  const grade=!covered.size?"absent":(!missing.length&&!qualifications.length?"full":"partial");
  const refs=evidence.map(e=>"p."+e.page+" §"+e.id).join(", ");
  const question=grade==="full"?null:"Could you "+r.request+"? "+(refs?"Review "+refs+". ":"No supporting bid passage was identified. ")+"Tender p."+r.page+", "+r.clause+".";
  return {id:r.id,title:r.title,category:r.category,weight:r.weight,grade,points:r.weight*CREDIT[grade],covered:[...covered],
    missing,qualifications,evidence,nearest:ranked.slice(0,3).filter(h=>h.score>0).map(citation),
    risk:grade==="full"?null:r.risk,question,sourcePage:r.page,sourceClause:r.clause};
}
export function evaluate(bids,rubric) {
  const results=bids.map(bid=>{
    const idx=buildIndex(bid,rubric.requirements), rows=rubric.requirements.map((r,i)=>assessRequirement(idx,r,i));
    const counts={full:0,partial:0,absent:0};
    for (const row of rows) counts[row.grade]++;
    return {id:bid.id,name:bid.name,score:rows.reduce((n,r)=>n+r.points,0),counts,rows};
  }).sort((a,b)=>b.score-a.score||a.name.localeCompare(b.name));
  return results.map(b=>({...b,rank:1+results.findIndex(other=>other.score===b.score)}));
}
