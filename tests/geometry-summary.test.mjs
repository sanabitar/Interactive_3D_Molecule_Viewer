// Core.geometrySummary: molecular geometry MEASURED from the coordinates (angles), grouped by element, with lone-pair counts from the lone-pair module.
import test from 'node:test';import assert from 'node:assert/strict';
import {read} from './helpers/viewer-source.mjs';
import {computeLonePairs} from '../src/core/lonepairs.mjs';
import {drawnOrdersAndCharges} from '../src/core/layout2d.mjs';
const {LIB,Core,computeBonds}=new Function([read('js/foundation/constants.js'),read('js/generated/hydrogens.js'),read('js/foundation/library.js'),read('js/foundation/core.js')].join('\n')+'\nreturn {LIB,Core,computeBonds};')();
const geo=id=>{const A=LIB.find(e=>e.id===id).get().atoms.map(a=>({...a,element:a.el,resName:a.res,resSeq:a.resi,hetero:false,iCode:''})),B=computeBonds(A),o=Core.assignBondOrdersDetailed(A,B).orders,dr=drawnOrdersAndCharges(A,B,o),lp=A.map(()=>0);computeLonePairs(A,B,dr.orders,{charges:dr.charge}).forEach(l=>lp[l.atom]++);return Core.geometrySummary(A,B,lp)};
const find=(g,el,geom)=>g.groups.find(x=>x.el===el&&x.geom===geom);
test('water: O is bent (~104.5°) with 2 lone pairs',()=>{const x=find(geo('water'),'O','bent');assert.ok(x);assert.equal(x.lp,2);assert.ok(Math.abs(x.angle-104.5)<1,x.angle)});
test('ammonia: N is trigonal pyramidal with 1 lone pair',()=>{const x=find(geo('ammonia'),'N','trigonal pyramidal');assert.ok(x);assert.equal(x.lp,1);assert.ok(x.angle>105&&x.angle<108,x.angle)});
test('methane: C is tetrahedral (109.5°), no lone pairs',()=>{const x=find(geo('methane'),'C','tetrahedral');assert.ok(x&&x.lp===0&&Math.abs(x.angle-109.47)<.5)});
test('carbon dioxide and HCN are linear; H2S is bent',()=>{assert.ok(find(geo('co2'),'C','linear'));assert.ok(find(geo('hcn'),'C','linear'));assert.ok(find(geo('h2s'),'S','bent'))});
test('benzene: six trigonal planar carbons at 120°; ethene carbons trigonal planar',()=>{const x=find(geo('benzene'),'C','trigonal planar');assert.ok(x&&x.count===6&&Math.abs(x.angle-120)<.5);assert.ok(find(geo('ethene'),'C','trigonal planar'))});
test('ethane: both carbons tetrahedral; text lines are produced, most common first',()=>{const g=geo('ethane');assert.equal(find(g,'C','tetrahedral').count,2);assert.ok(g.text[0].startsWith('C tetrahedral ×2'));assert.equal(g.partial,false)});
test('heavy-atom-only models are flagged partial (neighbours of C/N/O are incomplete); structures with hydrogens are not',()=>{
 const A=LIB.find(e=>e.id==='ethanol').get().atoms.filter(a=>a.el!=='H').map(a=>({...a,element:a.el,resName:a.res,resSeq:a.resi,hetero:false,iCode:''}));
 assert.equal(Core.geometrySummary(A,computeBonds(A),null).partial,true);assert.equal(geo('ethanol').partial,false)});
