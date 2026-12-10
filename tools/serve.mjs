import {createServer} from "node:http";
import {createReadStream} from "node:fs";
import {stat} from "node:fs/promises";
import {fileURLToPath} from "node:url";
import {resolve,extname,sep} from "node:path";
const root=fileURLToPath(new URL("../dist/",import.meta.url)).replace(/[/\\]$/,"");
try{await stat(resolve(root,"index.html"));}catch{console.error("Build the dashboard first with npm run build.");process.exit(1);}
const mime={".html":"text/html",".mjs":"text/javascript",".css":"text/css",".json":"application/json",".pdf":"application/pdf",".svg":"image/svg+xml",".md":"text/plain"};
const port=Number(process.env.PORT||8000);
createServer(async(req,res)=>{
  try{
    if(!["GET","HEAD"].includes(req.method)){res.writeHead(405).end();return;}
    const path=decodeURIComponent(new URL(req.url,"http://localhost").pathname);
    const disk=resolve(root,"."+path+(path.endsWith("/")?"index.html":""));
    if(!disk.startsWith(root+sep)||!(await stat(disk)).isFile()){res.writeHead(404).end();return;}
    res.writeHead(200,{"Content-Type":mime[extname(disk)]||"application/octet-stream","X-Content-Type-Options":"nosniff"});
    if(req.method==="HEAD")res.end();else createReadStream(disk).on("error",()=>res.destroy()).pipe(res);
  }catch{res.writeHead(404).end();}
}).listen(port,"127.0.0.1",()=>console.log("http://127.0.0.1:"+port));
