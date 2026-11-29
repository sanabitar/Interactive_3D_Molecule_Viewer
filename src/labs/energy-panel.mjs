import {torsionModel,torsionEnergy} from '../core/energy-core.mjs';
export function energyPanel(body,atoms,bonds,orders,onAngle){
 const section=document.createElement('section');section.innerHTML='<h3 class="entitle"></h3><p class="envalue" role="status" aria-live="polite"></p><svg class="engraph" viewBox="0 0 720 230" preserveAspectRatio="none" role="img" aria-label="Relative torsional energy versus rotation angle" style="height:230px;cursor:crosshair"></svg><p class="enhelp">Click the curve to set the rotation. Energy is relative to the staggered minimum.</p><p><small class="ennote"></small></p>';
 body.querySelector('.clstatus').after(section);const graph=section.querySelector('svg'),value=section.querySelector('.envalue');let model=null;
 const add=(tag,attrs,text)=>{const el=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);if(text!==undefined)el.textContent=text;graph.append(el);return el;};
 const x=a=>60+(a+180)/360*630;
 graph.addEventListener('pointerdown',e=>{if(!model)return;const r=graph.getBoundingClientRect(),px=(e.clientX-r.left)/r.width*720;onAngle(Math.round(Math.max(-180,Math.min(180,(px-60)/630*360-180))));});
 return (front,back,angle)=>{
  model=torsionModel(atoms,bonds,orders,front,back);const none=model===null;graph.style.display=none?'none':'block';section.querySelector('.enhelp').hidden=none;section.querySelector('.ennote').hidden=none;
  section.querySelector('.entitle').textContent=none?'Conformational energy':'Conformational energy · '+model.name;
  if(none){value.textContent='No energy model for this bond. Energy curves exist for ethane and the methanol C–O bond; the rotation and Newman views work for every bond listed.';return;}
  const V=model.V3,y=e=>180-e/V*145,e=torsionEnergy(model,angle);
  section.querySelector('.ennote').textContent=model.id==='ethane'?'E = 6[1 + cos(3φ)] kJ/mol, 12 kJ/mol barrier: a teaching potential, not a force field. Reference: OpenStax, Conformations of Ethane.':'E = 2.25[1 + cos(3φ)] kJ/mol, 4.5 kJ/mol (about 1.1 kcal/mol) barrier; the measured barrier is 1.07 kcal/mol. Approximate threefold model, not a force field.';
  value.textContent=`Relative torsional energy: ${e.toFixed(2)} kJ/mol (${(e/4.184).toFixed(2)} kcal/mol) · rotation ${angle}°. `+(e<.02*V?'Near a staggered energy minimum.':e>.995*V?'Near an eclipsed energy maximum.':'Between an energy minimum and maximum.');
  graph.replaceChildren();add('text',{x:60,y:18,fill:'#d4e7df','font-size':13},'Relative energy (kJ/mol)');
  for(const energy of [0,V/3,2*V/3,V]){add('line',{x1:60,x2:690,y1:y(energy),y2:y(energy),stroke:'#355347'});add('text',{x:47,y:y(energy)+4,fill:'#d4e7df','text-anchor':'end','font-size':12},+energy.toFixed(1));}
  for(const angle of [-180,-120,-60,0,60,120,180])add('text',{x:x(angle),y:200,fill:'#d4e7df','text-anchor':'middle','font-size':12},angle+'°');
  add('text',{x:375,y:223,fill:'#d4e7df','text-anchor':'middle','font-size':13},'Rotation from loaded conformation');
  const points=Array.from({length:361},(_,i)=>`${x(i-180)},${y(torsionEnergy(model,i-180))}`).join(' ');add('polyline',{points,fill:'none',stroke:'#6de5ee','stroke-width':3});
  add('line',{x1:x(angle),x2:x(angle),y1:30,y2:180,stroke:'#ffbd76','stroke-dasharray':'4 4'});add('circle',{cx:x(angle),cy:y(e),r:6,fill:'#ffbd76',stroke:'#10231e','stroke-width':2});
 };
}
