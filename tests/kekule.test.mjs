// Aromatic ring bonds are DRAWN as one alternating single/double (Kekulé) structure; stored orders stay 1.5; non-ring delocalisation stays 1.5.
import test from 'node:test';import assert from 'node:assert/strict';
import {read} from './helpers/viewer-source.mjs';
const {LIB,Core,computeBonds}=new Function([read('js/foundation/constants.js'),read('js/generated/hydrogens.js'),read('js/foundation/library.js'),read('js/foundation/core.js')].join('\n')+'\nreturn {LIB,Core,computeBonds};')();
const prep=atoms=>{const A=atoms.map(a=>({...a,element:a.el,resName:a.res||'',resSeq:a.resi||0,hetero:false,iCode:''})),B=computeBonds(A),o=Core.assignBondOrdersDetailed(A,B).orders;return{A,B,o,k:Core.kekuleOrders(A,B,o)}};
const lib=id=>prep(LIB.find(e=>e.id===id).get().atoms);
const ringCheck=({A,B,o,k},ringAtoms)=>{const heavy=new Set(ringAtoms),idx=B.map((b,x)=>x).filter(x=>heavy.has(B[x][0])&&heavy.has(B[x][1]));
 for(const x of idx)assert.ok(k[x]===1||k[x]===2,'ring bond not single/double: '+k[x]);
 for(const a of ringAtoms)assert.equal(idx.filter(x=>B[x].includes(a)&&k[x]===2).length,1,'each ring atom has exactly one double bond: atom '+a)};
for(const id of['benzene','phenol','toluene','aniline'])test(id+': six ring bonds alternate: three double, three single, one double per ring carbon',()=>{
 const m=lib(id),ring=[...new Set(m.B.flatMap((b,x)=>m.o[x]===1.5?b:[]))];assert.equal(ring.length,6);ringCheck(m,ring);
 const ringBonds=m.B.map((b,x)=>x).filter(x=>m.o[x]===1.5);assert.equal(ringBonds.filter(x=>m.k[x]===2).length,3);assert.equal(ringBonds.filter(x=>m.k[x]===1).length,3)});
test('pyridine: N is part of the alternation',()=>{const m=lib('pyridine'),ring=[...new Set(m.B.flatMap((b,x)=>m.o[x]===1.5?b:[]))];assert.equal(ring.length,6);ringCheck(m,ring)});
test('imidazole: the N-H takes no double bond; the other four ring atoms are paired (C=N and C=C)',()=>{
 const m=lib('imidazole'),ring=[...new Set(m.B.flatMap((b,x)=>m.o[x]===1.5?b:[]))];assert.equal(ring.length,5);
 const nh=ring.find(i=>m.A[i].el==='N'&&m.B.filter(b=>b.includes(i)).length===3);assert.notEqual(nh,undefined);
 assert.equal(m.B.filter((b,x)=>b.includes(nh)&&m.k[x]===2).length,0);assert.equal(m.B.filter((b,x)=>m.o[x]===1.5&&m.k[x]===2).length,2)});
test('stored orders are never changed (hybridization, counts and lone pairs still see 1.5)',()=>{const m=lib('benzene');assert.equal(m.o.filter(x=>x===1.5).length,6);assert.equal(m.k.filter(x=>x===1.5).length,0);assert.deepEqual(m.o,Core.assignBondOrdersDetailed(m.A,m.B).orders)});
test('fused rings (naphthalene): every ring carbon gets exactly one double bond',()=>{
 const P=[],r=1.4,h=Math.sqrt(3)/2*r;for(const[cx]of[[0],[2*h]])for(let i=0;i<6;i++){const t=Math.PI/6+i*Math.PI/3,x=cx+r*Math.cos(t+Math.PI/6*0),y=r*Math.sin(t);if(!P.some(p=>Math.hypot(p.x-x,p.y-y)<.2))P.push({el:'C',x,y,z:0})}
 assert.equal(P.length,10);const m=prep(P);assert.equal(m.o.filter(x=>x===1.5).length,11);ringCheck(m,P.map((_,i)=>i));assert.equal(m.k.filter(x=>x===2).length,5)});
test('non-ring delocalisation is left alone: carboxylate stays 1.5',()=>{
 const m=prep([{el:'C',x:0,y:0,z:0},{el:'O',x:1.25,y:0,z:0},{el:'O',x:-.62,y:1.08,z:0},{el:'C',x:-.76,y:-1.3,z:0}]);assert.deepEqual(m.k,m.o);assert.ok(m.o.filter(x=>x===1.5).length>=2)});
test('non-aromatic and saturated molecules are untouched',()=>{for(const id of['cyclohexane','ethane','ethene','acetic','formaldehyde'])if(LIB.find(e=>e.id===id)){const m=lib(id);assert.deepEqual(m.k,m.o,id)}});
