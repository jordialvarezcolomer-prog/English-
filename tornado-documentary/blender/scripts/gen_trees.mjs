// Generates tree meshes with ez-tree (MIT, D. Greenheck) and dumps raw arrays for Blender.
import fs from 'fs'; import {createRequire} from 'module';
const [,,pkg,three,out]=process.argv;
globalThis.document={createElementNS:()=>({addEventListener(){},removeEventListener(){},set src(v){}}),createElement:()=>({getContext:()=>null})};
const require=createRequire(three+'/package.json');
const Module=require('module');const o=Module._resolveFilename;
Module._resolveFilename=function(r,...a){return r==='three'?three+'/build/three.cjs':o.call(this,r,...a)};
const {Tree}=require(pkg+'/build/ez-tree.umd.cjs');
const V=[['oak_medium',101],['oak_medium',202],['oak_large',303],['ash_medium',404],['ash_large',505],['aspen_medium',606],['pine_medium',707],['bush_1',808],['bush_2',909]];
for(const [p,s] of V){const t=new Tree();t.options.copy(JSON.parse(fs.readFileSync(pkg+'/src/lib/presets/'+p+'.json')));t.options.seed=s;
 if(p.includes('oak')||p.includes('ash'))t.options.leaves.count=Math.round(t.options.leaves.count*0.8);
 t.generate();
 const d={name:p+'_'+s,bark:t.options.bark.type,leaf:t.options.leaves.type,barkScale:t.options.bark.textureScale};
 for(const [k,m] of [['b',t.branchesMesh],['l',t.leavesMesh]]){const g=m.geometry;d[k]={p:Array.from(g.attributes.position.array,x=>+x.toFixed(3)),u:Array.from(g.attributes.uv.array,x=>+x.toFixed(4)),i:Array.from(g.index.array)}}
 fs.writeFileSync(`${out}/${d.name}.json`,JSON.stringify(d));console.log(d.name,d.b.i.length/3,d.l.i.length/3)}
