/* full = every triangle, lossless encoding; lite = simplified, for slow phones */
import {MeshoptEncoder as E, MeshoptSimplifier as Q} from 'meshoptimizer';import fs from 'fs';import zlib from 'zlib';await E.ready;await Q.ready;
const B='../data/bin/',J=JSON.parse(fs.readFileSync('../data/data.json')),ST=28;const sum={full:0,lite:0};const F={full:{},lite:{}};
for(const d of ['full','lite'])fs.mkdirSync('../../data/'+d,{recursive:true});
function write(dir,n,v,ix){const [remap,uniq]=E.reorderMesh(ix,true,true),nv=new Uint8Array(uniq*ST);for(let k=0;k<remap.length;k++)if(remap[k]!==0xffffffff)nv.set(v.subarray(k*ST,k*ST+ST),remap[k]*ST);
 const a=E.encodeGltfBuffer(nv,uniq,ST,'ATTRIBUTES'),b=E.encodeGltfBuffer(new Uint8Array(ix.buffer,ix.byteOffset,ix.byteLength),ix.length,4,'TRIANGLES'),h=new Uint32Array([uniq,ix.length,a.length,b.length]);const o=zlib.gzipSync(Buffer.concat([Buffer.from(h.buffer),a,b]),{level:9});fs.writeFileSync(`../../data/${dir}/${n}.bin`,o);F[dir][n]=o.length;sum[dir]+=o.length;console.log(dir,n,uniq,ix.length/3,(o.length/1e6).toFixed(2)+' MB')}
for(const n in J.files){const vb=fs.readFileSync(B+n+'.v'),v=new Uint8Array(vb.buffer.slice(vb.byteOffset,vb.byteOffset+vb.byteLength)),i=fs.readFileSync(B+n+'.i'),ix=new Uint32Array(i.buffer.slice(i.byteOffset,i.byteOffset+i.byteLength));
 write('full',n,v,ix.slice());const f=new Float32Array(v.buffer);const target=Math.min(ix.length,Math.max(30000,Math.floor(ix.length*({muscle:.2,bone:.2,organ:.16,brain:.16,nerve:.16,artery:.16}[n]||.25)/3)*3));const [s]=Q.simplify(ix,f,ST/4,target,.0012,['LockBorder','ErrorAbsolute']);write('lite',n,v,s.slice())}
J.files=F;fs.writeFileSync('../../data/atlas.json',JSON.stringify(J));console.log('TOTAL MB',(sum.full/1e6).toFixed(1),(sum.lite/1e6).toFixed(1))
