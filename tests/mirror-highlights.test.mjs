import test from 'node:test';import assert from 'node:assert/strict';
import {checkMirror,chiralCentres,atomClasses,nearestSameElement,mappedDistances} from '../src/core/mirror-core.mjs';
import {read} from './helpers/viewer-source.mjs';
const tetra=els=>[[0,0,0],[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]].map(([x,y,z],i)=>({x,y,z,el:els[i]}));
const bonds=[[0,1],[0,2],[0,3],[0,4]];
test('stereocentre: four different substituents only',()=>{assert.deepEqual(chiralCentres(tetra(['C','H','F','Cl','Br']),bonds),[0]);assert.deepEqual(chiralCentres(tetra(['C','H','H','Cl','Br']),bonds),[]);assert.deepEqual(chiralCentres(tetra(['C','H','H','H','H']),bonds),[])});
test('substituents that differ only further out still make a stereocentre (CH3 vs CH2CH3)',()=>{
 const A=[...tetra(['C','H','F','C','C']),{el:'H',x:3,y:0,z:0},{el:'H',x:3,y:1,z:0},{el:'H',x:3,y:2,z:0},{el:'C',x:4,y:2,z:0},{el:'H',x:5,y:2,z:0},{el:'H',x:4,y:3,z:0}],B=[...bonds,[3,5],[3,6],[3,7],[4,8],[4,9],[4,10]];
 const cls=atomClasses(A,B);assert.notEqual(cls[3],cls[4]);assert.deepEqual(chiralCentres(A,B),[0])});
test('the library alanine has exactly one stereocentre (C-alpha); glycine, methane, water, ethane, benzene have none',()=>{
 const {LIB,Core,computeBonds}=new Function([read('js/foundation/constants.js'),read('js/generated/hydrogens.js'),read('js/foundation/library.js'),read('js/foundation/core.js')].join('\n')+'\nreturn {LIB,Core,computeBonds};')();
 const cen=id=>{const A=LIB.find(e=>e.id===id).get().atoms.map(a=>({...a,element:a.el})),B=computeBonds(A);return{A,c:chiralCentres(A,B,Core.assignBondOrdersDetailed(A,B).orders)}};
 const r=cen('alanine');assert.equal(r.c.length,1);assert.equal(r.A[r.c[0]].el,'C');for(const id of['glycine','methane','water','ethane','benzene'])assert.deepEqual(cen(id).c,[],id)});
test('nearest same-element distance: zero for identical atoms, infinite for a missing element',()=>{const a=tetra(['C','H','F','Cl','Br']);assert.ok(nearestSameElement(a,a).every(d=>d<1e-12));assert.equal(nearestSameElement(a.filter(x=>x.el!=='Br'),a)[4],Infinity)});
test('after the best fit of a chiral molecule the stereocentre matches and at least two substituents cannot',()=>{
 const a=tetra(['C','H','F','Cl','Br']),r=checkMirror(a,bonds),fitted=r.mirror.map(m=>({...m,...r.best.apply(m)})),d=mappedDistances(a,fitted,r.best.mapping);
 assert.ok(d[0]<.05);assert.ok(d.filter(x=>x>.5).length>=2,d.map(x=>x.toFixed(2)).join(' '))});
test('achiral molecule: everything matches after the best fit',()=>{const a=tetra(['C','H','H','H','H']),r=checkMirror(a,bonds),fitted=r.mirror.map(m=>({...m,...r.best.apply(m)}));assert.ok(mappedDistances(a,fitted,r.best.mapping).every(x=>x<.05))});
