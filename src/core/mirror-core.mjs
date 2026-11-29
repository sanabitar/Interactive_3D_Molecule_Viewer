import {superpose} from './superpose.mjs';
export const reflect = atoms => atoms.map(a=>({...a,x:-a.x}));
// Enumerate graph automorphisms; only proper rotations are allowed in fitting.
export function checkMirror(atoms,bonds,orders=[],{limit=50000,tolerance=0.02}={}) {
 if(atoms.length<3 || atoms.length>80) throw Error('Use a molecule with 3–80 atoms for this teaching tool.');
 if(atoms.some(a=>![a.x,a.y,a.z].every(Number.isFinite))) throw Error('Invalid coordinates.');
 const n=atoms.length,edge=Array.from({length:n},()=>Array(n).fill(0));
 bonds.forEach(([i,j],k)=>edge[i][j]=edge[j][i]=orders[k]||1);
 const el=a=>a.element||a.el;
 const sig=atoms.map((a,i)=>el(a)+'|'+edge[i].map((v,j)=>v?`${el(atoms[j])}:${v}`:'').filter(Boolean).sort().join(','));
 const candidates=sig.map(s=>sig.flatMap((t,j)=>s===t?[j]:[]));
 const sequence=Array.from({length:n},(_,i)=>i).sort((a,b)=>candidates[a].length-candidates[b].length);
 const mirror=reflect(atoms),map=Array(n).fill(-1),used=new Set();
 let best=null,visits=0,complete=true,matched=false;
 function visit(depth){
  if(matched)return;
  if(++visits>limit){complete=false;return;}
  if(depth===n){const fit=superpose(map.map(j=>mirror[j]),atoms);if(!best||fit.rmsd<best.rmsd)best={...fit,mapping:[...map]};if(fit.rmsd<=tolerance)matched=true;return;}
  const i=sequence[depth];
  for(const j of candidates[i]){if(used.has(j))continue;let ok=true;for(let k=0;k<n;k++)if(map[k]>=0&&edge[i][k]!==edge[j][map[k]]){ok=false;break;}if(!ok)continue;
   map[i]=j;used.add(j);visit(depth+1);used.delete(j);map[i]=-1;if(matched||!complete)return;
  }
 }
 visit(0);
 return {matched,complete,best,visits,tolerance,mirror};
}
// Atom classes by iterative refinement (Morgan-style): two atoms share a class only if their element and, recursively, their neighbours (with bond orders) match.
export function atomClasses(atoms,bonds,orders=[],rounds=6){const nb=atoms.map(()=>[]);bonds.forEach(([i,j],k)=>{const o=orders[k]||1;nb[i].push([j,o]);nb[j].push([i,o]);});
 let cls=atoms.map(a=>a.element||a.el);
 for(let r=0;r<rounds;r++){const ids=new Map();cls=cls.map((c,i)=>{const s=c+'('+nb[i].map(([j,o])=>cls[j]+':'+o).sort().join(',')+')';if(!ids.has(s))ids.set(s,'#'+ids.size);return ids.get(s);});}
 return cls;}
// Stereocentre candidates: atoms with four neighbours that all belong to different classes (four different substituents). Indices into atoms.
export function chiralCentres(atoms,bonds,orders=[]){const cls=atomClasses(atoms,bonds,orders),nb=atoms.map(()=>[]);bonds.forEach(([i,j])=>{nb[i].push(j);nb[j].push(i);});
 return atoms.flatMap((_,i)=>nb[i].length===4&&new Set(nb[i].map(j=>cls[j])).size===4?[i]:[]);}
// Distance from each atom of `moving` to the nearest atom of `fixed` with the same element (Infinity if there is none): the live "does it match?" test while a molecule is moved by hand.
export function nearestSameElement(fixed,moving){const el=a=>a.element||a.el;return moving.map(m=>{let d=Infinity;for(const f of fixed)if(el(f)===el(m))d=Math.min(d,Math.hypot(f.x-m.x,f.y-m.y,f.z-m.z));return d;});}
// After a best-fit superposition: for each atom of the mirror image (index j), its distance to the original atom it was matched with (mapping[i]=j).
export function mappedDistances(original,fittedMirror,mapping){const out=Array(fittedMirror.length).fill(0);mapping.forEach((j,i)=>{const a=original[i],b=fittedMirror[j];out[j]=Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);});return out;}
