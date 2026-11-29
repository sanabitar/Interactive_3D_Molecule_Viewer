import {projectionBasis,newmanBranches} from './conformation-core.mjs';
export function ethanePhase(atoms,bonds,orders,front,back){
 const el=i=>atoms[i].element||atoms[i].el;
 if(atoms.length!==8||el(front)!=='C'||el(back)!=='C'||bonds.length!==7||orders.some(o=>o!==1))return null;
 const adj=atoms.map(()=>[]);for(const [a,b] of bonds){adj[a].push(b);adj[b].push(a);}
 if(!adj[front].includes(back)||adj[front].length!==4||adj[back].length!==4)return null;
 if(atoms.some((_,i)=>i!==front&&i!==back&&(el(i)!=='H'||adj[i].length!==1||![front,back].includes(adj[i][0]))))return null;
 const branches=newmanBranches(atoms,bonds,front,back,projectionBasis(atoms,front,back));
 if(branches.length!==6||branches.some(b=>b.axial))return null;
 for(const side of [0,1]){const a=branches.filter(b=>b.side===side).map(b=>b.angle).sort((a,b)=>a-b);for(let i=0;i<3;i++){const gap=(a[(i+1)%3]-a[i]+Math.PI*2)%(Math.PI*2);if(Math.abs(gap-2*Math.PI/3)>.08)return null;}}
 return (branches.find(b=>b.side===1).angle-branches.find(b=>b.side===0).angle)*180/Math.PI;
}
// Approximate threefold torsional teaching potential: 0 staggered, 12 kJ/mol eclipsed.
// Our projection basis has opposite angular handedness to the positive Rodrigues rotation.
export function ethaneEnergy(rotation,phase){return 6*(1+Math.cos(3*(phase-rotation)*Math.PI/180));}
// Torsion models. Each is an approximate threefold potential E = V3/2 (1 + cos 3 theta): 0 at the staggered minimum, V3 eclipsed.
// ethane (all atoms): V3 = 12 kJ/mol (the existing teaching model). methanol C-O: V3 = 4.5 kJ/mol (about 1.1 kcal/mol; the measured barrier is 1.07 kcal/mol).
// Returns {id,name,V3,phase} or null when the structure is not exactly a supported molecule (other molecules and distorted geometries have no validated model here).
export function torsionModel(atoms,bonds,orders,front,back){
 const ph=ethanePhase(atoms,bonds,orders,front,back);if(ph!==null)return {id:'ethane',name:'ethane teaching model',V3:12,phase:ph};
 const el=i=>atoms[i].element||atoms[i].el;
 if(atoms.length!==6||bonds.length!==5||orders.some(o=>o!==1)||!((el(front)==='C'&&el(back)==='O')||(el(front)==='O'&&el(back)==='C')))return null;
 const adj=atoms.map(()=>[]);for(const [a,b] of bonds){adj[a].push(b);adj[b].push(a);}
 const c=el(front)==='C'?front:back,o=c===front?back:front,isH=j=>el(j)==='H'&&adj[j].length===1;
 if(!adj[c].includes(o)||adj[c].length!==4||adj[o].length!==2||adj[c].filter(j=>j!==o).some(j=>!isH(j))||adj[o].filter(j=>j!==c).some(j=>!isH(j)))return null;
 const branches=newmanBranches(atoms,bonds,front,back,projectionBasis(atoms,front,back));
 if(branches.length!==4||branches.some(b=>b.axial))return null;
 const methyl=branches.filter(b=>b.side===(c===front?0:1)),hydroxyl=branches.find(b=>b.side===(c===front?1:0)),ang=methyl.map(b=>b.angle).sort((x,y)=>x-y);
 for(let i=0;i<3;i++)if(Math.abs((ang[(i+1)%3]-ang[i]+Math.PI*2)%(Math.PI*2)-2*Math.PI/3)>.12)return null;
 const rear=c===front?hydroxyl:methyl[0],fr=c===front?methyl[0]:hydroxyl;   // phase = rear branch angle - front branch angle, as for ethane; any methyl H gives the same value modulo 120 degrees
 return {id:'methanol',name:'methanol C–O, approximate threefold model',V3:4.5,phase:(rear.angle-fr.angle)*180/Math.PI};
}
export const torsionEnergy=(model,rotation)=>model.V3/2*(1+Math.cos(3*(model.phase-rotation)*Math.PI/180));
