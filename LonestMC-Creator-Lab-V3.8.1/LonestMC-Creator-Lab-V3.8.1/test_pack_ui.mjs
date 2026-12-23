import fs from 'node:fs';import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('./web/pack.js',import.meta.url),'utf8');
const {createPack}=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const nodes=new Map();globalThis.document={getElementById(id){if(!nodes.has(id))nodes.set(id,{});return nodes.get(id)}};
let call,files=[];
const sample={title:'Boss',minecraft:'1.20.1',loader:'forge',mods:[{id:'MOD',name:'Boss Mod',release:'1',type:'release',role:'core',versionId:'VER',requiredBy:[],file:{filename:'boss.jar',url:'https://cdn.modrinth.com/boss.jar',size:1000}}],issues:[],optional:[],skipped:[],token:'test',ready:true};
const p=createPack({esc:String,api:async(path,payload)=>{call={path,payload};return path==='pack/export'?{base64:'UEs='}:sample},render(){},notify(){},versions:{20:'1.20.1 Forge',21:'1.21.1 NeoForge'},getCurrent:()=>({concept:{id:'a',title:'Boss',core:['Boss Mod'],extra:['JEI'],verified:[{name:'Boss Mod',id:'MOD'}]},version:'20'}),download:(...args)=>files.push(args)});
p.fromConcept();assert.match(p.html(),/Boss Mod/);p.bind();await nodes.get('packBuild').onclick();assert.equal(call.path,'pack/build');assert.equal(call.payload.roots[0].id,'MOD');assert.match(p.html(),/boss.jar/);p.bind();nodes.get('packLoaderVersion').oninput({target:{value:'47.4.0'}});await nodes.get('packExport').onclick();assert.equal(call.path,'pack/export');assert.equal(files[0][1],'LonestMC-modpack.mrpack');console.log('Pack UI module smoke passed');
