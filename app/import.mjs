const LIMIT={pages:100,passages:1200,chars:700000,file:8*1024*1024};
export function cleanBid(raw,id,fallbackName) {
  if (!Array.isArray(raw?.pages)||!raw.pages.length||raw.pages.length>LIMIT.pages) throw Error("Choose a document with 1–100 pages.");
  const seen=new Set(); let count=0,chars=0;
  const pages=raw.pages.map((page,i)=>{
    if(!Array.isArray(page?.passages)) throw Error("Each page needs a passages array.");
    const passages=page.passages.map((p,j)=>{
      if (typeof p?.text!=="string"||!p.text.trim()) throw Error("Each passage needs readable text.");
      const text=p.text.trim(), key=String(p.id??("p"+(i+1)+"-"+(j+1)));
      if(!/^[\w.-]{1,45}$/.test(key)||seen.has(key)) throw Error("Passage identifiers must be unique and contain letters, digits, dots, underscores or dashes.");
      seen.add(key);chars+=text.length;count++;
      if(count>LIMIT.passages||chars>LIMIT.chars||text.length>18000)throw Error("This bid exceeds the passage or text limit. Split very long paragraphs.");
      return {id:key,text};
    });
    return {title:String(page.title||"Page "+(i+1)).slice(0,150),passages};
  });
  if (!count) throw Error("No searchable text found. Apply OCR to scanned pages before importing them.");
  return {id,name:String(raw.name||fallbackName).trim().slice(0,100)||"Imported bid",summary:"Imported for this session",pages};
}
export function textBid(text,name) {
  return {name,pages:text.replace(/\r\n/g,"\n").split(/\f|\n\s*---\s*PAGE\s*---\s*\n/i).map((page,i)=>({
    title:"Page "+(i+1),passages:page.split(/\n[\t ]*\n/).map(p=>p.replace(/\s+/g," ").trim()).filter(Boolean)
      .flatMap(s=>s.length<2400?[s]:(s.match(/.{1,1800}(?:\s|$)|\S+/g)||[s])).map((text,j)=>({id:"p"+(i+1)+"-"+(j+1),text:text.trim()}))}))};
}
export function pagePassages(lines,page) {
  const marks=lines.map((l,i)=>/^p\d+[a-z]$/.test(l.text)?i:-1).filter(i=>i>=0);
  if(marks.length) return marks.map((n,j)=>({id:lines[n].text,text:lines.slice(n+1,marks[j+1]??lines.length)
    .filter(l=>!/^Synthetic case document|^Page \d+ of \d+$/i.test(l.text) && l.y>48).map(l=>l.text).join(" ").trim()})).filter(p=>p.text);
  const blocks=[];let words=[],last=null;
  for(const line of lines) {
    if(last && (Math.abs(last.y-line.y)>Math.max(last.h*1.55,17)||words.join(" ").length>1100)) {if(words.length)blocks.push(words.join(" "));words=[];}
    words.push(line.text);last=line;
  }
  if(words.length)blocks.push(words.join(" "));
  return blocks.map((text,j)=>({id:"p"+page+"-"+(j+1),text}));
}
export async function readBidFile(file,id) {
  if (!file||file.size>LIMIT.file)throw Error("Choose a PDF, TXT or JSON file up to 8 MiB.");
  const name=file.name.replace(/\.[^.]+$/,"").replace(/[_-]/g," ").trim(),ext=file.name.split(".").pop().toLowerCase();
  let raw;
  if(ext==="json")raw=JSON.parse(await file.text());
  else if(ext==="txt")raw=textBid(await file.text(),name);
  else if(ext==="pdf") {
    const pdfjs=await import("../vendor/pdf.min.mjs");
    pdfjs.GlobalWorkerOptions.workerSrc=new URL("../vendor/pdf.worker.min.mjs",import.meta.url).href;
    const doc=await pdfjs.getDocument({data:new Uint8Array(await file.arrayBuffer()),isEvalSupported:false,useSystemFonts:true}).promise;
    try {
      if(doc.numPages>LIMIT.pages)throw Error("PDFs may contain at most 100 pages.");
      const pages=[];
      for(let i=1;i<=doc.numPages;i++) {
        const content=await (await doc.getPage(i)).getTextContent();
        const lines=[];let parts=[],y=0,h=0;
        function flush(){const text=parts.join(" ").replace(/\s+/g," ").trim();if(text)lines.push({text,y,h});parts=[];}
        for(const item of content.items){
          if(typeof item.str!=="string")continue;
          if(parts.length && Math.abs(y-item.transform[5])>2)flush();
          y=item.transform[5];h=item.height||10;parts.push(item.str);
          if(item.hasEOL)flush();
        }
        flush();pages.push({title:"Page "+i,passages:pagePassages(lines,i)});
      }
      raw={name,pages};
    }finally{await doc.destroy();}
  }else throw Error("Choose a searchable PDF, a UTF-8 text file or a single bid JSON.");
  return cleanBid(raw,id,name);
}
