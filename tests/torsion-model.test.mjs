import test from 'node:test';import assert from 'node:assert/strict';
import {torsionModel,torsionEnergy,ethanePhase,ethaneEnergy} from '../src/core/energy-core.mjs';
import {rotateBond,movingSide} from '../src/core/conformation-core.mjs';
import {read} from './helpers/viewer-source.mjs';
const {LIB,Core,computeBonds}=new Function([read('js/foundation/constants.js'),read('js/generated/hydrogens.js'),read('js/foundation/library.js'),read('js/foundation/core.js')].join('\n')+'\nreturn {LIB,Core,computeBonds};')();
const load=id=>{const A=LIB.find(e=>e.id===id).get().atoms.map(a=>({...a,element:a.el})),B=computeBonds(A);return{A,B,o:Core.assignBondOrdersDetailed(A,B).orders}};
const idx=(A,el)=>A.findIndex(a=>a.el===el);
test('ethane keeps the existing model exactly (V3 12 kJ/mol, same energies)',()=>{const {A,B,o}=load('ethane'),m=torsionModel(A,B,o,0,1);assert.equal(m.id,'ethane');assert.equal(m.V3,12);for(const r of[-180,-70,0,33,120])assert.ok(Math.abs(torsionEnergy(m,r)-ethaneEnergy(r,ethanePhase(A,B,o,0,1)))<1e-12)});
test('methanol C-O: model found; 0 at staggered, 4.5 kJ/mol eclipsed, period 120 degrees, range 0..4.5',()=>{
 const {A,B,o}=load('methanol'),c=idx(A,'C'),ox=idx(A,'O'),m=torsionModel(A,B,o,c,ox);assert.equal(m.id,'methanol');assert.equal(m.V3,4.5);
 let lo=1e9,hi=-1;for(let r=-180;r<=180;r++){const e=torsionEnergy(m,r);lo=Math.min(lo,e);hi=Math.max(hi,e);assert.ok(Math.abs(e-torsionEnergy(m,r+120))<1e-9)}assert.ok(lo<1e-3&&Math.abs(hi-4.5)<1e-3,lo+' '+hi)});
test('methanol: the model energy follows the real geometry (rotate the bond; recomputing the model from the rotated coordinates gives the same energy)',()=>{
 const {A,B,o}=load('methanol'),c=idx(A,'C'),ox=idx(A,'O'),m=torsionModel(A,B,o,c,ox),mv=movingSide(A.length,B,c,ox);
 for(const r of[17,60,95,-140]){const R=rotateBond(A,c,ox,mv,r),m2=torsionModel(R,B,o,c,ox);assert.ok(Math.abs(torsionEnergy(m,r)-torsionEnergy(m2,0))<1e-6,'rotation '+r)}});
test('methanol: viewing from O toward C gives the same energy as from C toward O',()=>{
 const {A,B,o}=load('methanol'),c=idx(A,'C'),ox=idx(A,'O'),a=torsionModel(A,B,o,c,ox),b=torsionModel(A,B,o,ox,c);assert.ok(b);assert.ok(Math.abs(torsionEnergy(a,0)-torsionEnergy(b,0))<1e-6);
 const mvA=movingSide(A.length,B,c,ox),mvB=movingSide(A.length,B,ox,c),RA=rotateBond(A,c,ox,mvA,40),RB=rotateBond(A,ox,c,mvB,-40);
 assert.ok(Math.abs(torsionEnergy(torsionModel(RA,B,o,c,ox),0)-torsionEnergy(torsionModel(RB,B,o,ox,c),0))<1e-6)});
test('no model for other molecules or bonds: ethanol, acetic acid, methanol with a missing hydrogen',()=>{
 for(const id of['ethanol','acetic','glycine','toluene']){const {A,B,o}=load(id);for(let a=0;a<A.length;a++)for(let b=0;b<A.length;b++)if(B.some(([i,j])=>i===a&&j===b))assert.equal(torsionModel(A,B,o,a,b),null,id)}
 const {A,B,o}=load('methanol');assert.equal(torsionModel(A.slice(0,5),B.filter(([i,j])=>i<5&&j<5),o,idx(A,'C'),idx(A,'O')),null)});
