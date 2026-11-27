// Atomic radii: published values, covalent < van der Waals, H visibly smaller than the heavy atoms in every size mode,
// the viewer's constants.js carries exactly the numbers of src/core/radii.mjs, and the session accepts the atom-size setting.
import test from 'node:test';import assert from 'node:assert/strict';
import {VDW_RADII,COV_RADII,vdwRadius,covalentRadius,displayRadius,labRadius} from '../src/core/radii.mjs';
import {validateSession} from '../src/core/session.mjs';
import {read} from './helpers/viewer-source.mjs';
const C=new Function(read('js/foundation/constants.js').replace(/^const \$=.*$/m,'const $=()=>null;')+';return{VDW,COV,atomRadiusFn,SIZE_MODES}')();
test('published radii for the common elements',()=>{
 const v={H:1.2,C:1.7,N:1.55,O:1.52,F:1.47,P:1.8,S:1.8,Cl:1.75,Br:1.85,I:1.98},c={H:.31,C:.76,N:.71,O:.66,F:.57,P:1.07,S:1.05,Cl:1.02,Br:1.2,I:1.39};
 for(const[k,x]of Object.entries(v))assert.equal(vdwRadius(k),x,'vdW '+k);for(const[k,x]of Object.entries(c))assert.equal(covalentRadius(k),x,'cov '+k)});
test('covalent radius is smaller than van der Waals radius for every element',()=>{for(const k of Object.keys(COV_RADII)){assert.ok(k in VDW_RADII,k);assert.ok(COV_RADII[k]<VDW_RADII[k],k)}});
test('hydrogen is visibly smaller than C, N, O, P, S and the halogens in every size mode and in the labs',()=>{
 for(const m of['bs','cov','sf'])for(const e of['C','N','O','F','P','S','Cl','Br','I'])assert.ok(displayRadius('H',m)<displayRadius(e,m)*.85,`${m}: H vs ${e}`);
 for(const e of['C','N','O','F','P','S','Cl','Br','I'])assert.ok(labRadius('H')<labRadius(e)*.85,'lab H vs '+e)});
test('space-filling draws true van der Waals radii; covalent mode true covalent radii; ball and stick a quarter of vdW',()=>{
 assert.equal(displayRadius('C','sf'),1.7);assert.equal(displayRadius('H','sf'),1.2);assert.equal(displayRadius('C','cov'),.76);assert.ok(Math.abs(displayRadius('O','bs')-.38)<1e-9);
 assert.ok(displayRadius('H','sf')/displayRadius('C','sf')-1.2/1.7<1e-9)});
test('viewer constants.js has the same radii and size modes as src/core/radii.mjs',()=>{
 assert.deepEqual(C.VDW,VDW_RADII);assert.deepEqual(C.COV,COV_RADII);
 for(const m of['bs','cov','sf'])for(const e of Object.keys(VDW_RADII))assert.ok(Math.abs(C.atomRadiusFn(m)({el:e})-displayRadius(e,m))<1e-9,m+' '+e)});
test('session: atom size is optional, defaults to ball and stick and rejects unknown values',()=>{
 const base=o=>JSON.stringify({laura:'0.3',structure:{id:'x',name:'x',builtin:true},settings:o});
 assert.equal(validateSession(base({})).session.settings.atomsize,'bs');assert.equal(validateSession(base({atomsize:'sf'})).session.settings.atomsize,'sf');assert.equal(validateSession(base({atomsize:'huge'})).ok,false)});
