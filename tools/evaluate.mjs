import {readFileSync,writeFileSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {buildIndex,retrieve,evaluate,CREDIT} from "../app/engine.mjs";
const root=new URL("../",import.meta.url), read=p=>JSON.parse(readFileSync(new URL(p,root),"utf8"));
const mean=v=>v.length?v.reduce((n,x)=>n+x,0)/v.length:0, round=x=>Math.round(x*10000)/10000;

export function rankedMetrics(ids,relevant,k=3) {
  const gold=new Set(relevant);
  if (!gold.size) return null;
  let found=0,ap=0,dcg=0,hits=0;
  for (const [i,id] of ids.entries()) if (gold.has(id)) {
    found++; ap+=found/(i+1);
    if (i<k) {dcg+=1/Math.log2(i+2); hits++;}
  }
  const ideal=Array.from({length:Math.min(k,gold.size)},(_,i)=>1/Math.log2(i+2)).reduce((a,b)=>a+b,0);
  return {precisionAt3:hits/k,recallAt3:hits/gold.size,MAP:ap/gold.size,nDCGAt3:dcg/ideal};
}
export function benchmark(bids,rubric,judgments) {
  const actual=evaluate(bids,rubric),gold=new Map(judgments.map(j=>[j.bid+"/"+j.req,j]));
  if (gold.size!==judgments.length||gold.size!==bids.length*rubric.requirements.length) throw Error("Expected one unique judgment per cell.");
  const grades=["full","partial","absent"],confusion=Object.fromEntries(grades.map(g=>[g,{full:0,partial:0,absent:0}]));
  const batches={bm25:[],hybrid:[]}, errors=[],ranks=[];
  for (const bid of bids) {
    const idx=buildIndex(bid,rubric.requirements),pred=actual.find(b=>b.id===bid.id);
    let reference=0;
    for (const [i,r] of rubric.requirements.entries()) {
      const j=gold.get(bid.id+"/"+r.id), row=pred.rows[i];
      if (!j||!grades.includes(j.grade)||j.relevant.some(id=>!idx.passages.some(p=>p.id===id))) throw Error("Bad judgment for "+bid.id+"/"+r.id);
      for (const mode of Object.keys(batches)) {
        const m=rankedMetrics(retrieve(idx,r,i,mode).map(h=>h.p.id),j.relevant);
        if(m) batches[mode].push(m);
      }
      confusion[j.grade][row.grade]++; reference+=r.weight*CREDIT[j.grade];
      if(row.grade!==j.grade) errors.push({bid:bid.id,requirement:r.id,predicted:row.grade,reference:j.grade});
    }
    ranks.push({id:bid.id,bid:bid.name,predicted:pred.score,reference});
  }
  const retrieval={};
  for (const [mode,batch] of Object.entries(batches)) retrieval[mode]=Object.fromEntries(["precisionAt3","recallAt3","MAP","nDCGAt3"].map(k=>[k,round(mean(batch.map(b=>b[k])))]));
  let concordantPairs=0,totalPairs=0;
  for(let i=0;i<ranks.length;i++) for(let j=i+1;j<ranks.length;j++) {
    totalPairs++; if(Math.sign(ranks[i].predicted-ranks[j].predicted)===Math.sign(ranks[i].reference-ranks[j].reference)) concordantPairs++;
  }
  return {queries:gold.size,positiveQueries:batches.hybrid.length,emptyQueries:gold.size-batches.hybrid.length,retrieval,
    accuracy:round(1-errors.length/gold.size),macroF1:round(mean(grades.map(g=>{
      const denom=Object.values(confusion[g]).reduce((a,b)=>a+b,0)+grades.reduce((n,x)=>n+confusion[x][g],0);
      return denom?2*confusion[g][g]/denom:0;}))),confusion,scoreMAE:round(mean(ranks.map(r=>Math.abs(r.predicted-r.reference)))),concordantPairs,totalPairs,ranks,errors};
}
if(process.argv[1]===fileURLToPath(import.meta.url)){
  const result=JSON.stringify(benchmark(read("data/bids.json"),read("data/rubric.json"),read("evaluation/judgments.json")),null,2)+"\n";
  if(process.argv.includes("--write"))writeFileSync(new URL("evaluation/results.json",root),result);
  else if(process.argv.includes("--check")){if(readFileSync(new URL("evaluation/results.json",root),"utf8")!==result)throw Error("Stored results differ");console.log("Stored results reproduced.");}
  else process.stdout.write(result);
}
