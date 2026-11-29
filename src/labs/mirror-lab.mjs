import {labRadius} from '../core/radii.mjs';
import {reflect,checkMirror,chiralCentres,nearestSameElement,mappedDistances} from '../core/mirror-core.mjs';
const style=document.createElement('style');style.textContent=`#mirrorLab{background:var(--sf,#17231f);color:var(--tx,#fff);border:1px solid var(--bd,#777);border-radius:16px;width:min(1500px,97vw);max-height:96vh;overflow:auto;padding:12px 18px}#mirrorLab::backdrop{background:#000a}#mirrorLab h2{margin:4px 0}#mirrorLab h3{margin:6px 0 4px;font-size:15px}#mirrorLab .mlviews{display:flex;gap:14px}#mirrorLab .mlpane{flex:1;min-width:0}#mirrorLab canvas{width:100%;height:min(64vh,720px);display:block;touch-action:none;cursor:grab;border-radius:8px}#mirrorLab canvas:active{cursor:grabbing}#mirrorLab button{margin:4px}#mirrorLab p{line-height:1.45;margin:6px 0}#mirrorLab .mlkeys,#mirrorLab .mllegend{font-size:13px;opacity:.85}#mirrorLab .mllegend .g{color:#ffd400}#mirrorLab .mllegend .r{color:#ff6b6b}#mirrorLab .mlresult{font-weight:600;min-height:1.4em} @media(max-width:650px){#mirrorLab .mlviews{flex-direction:column}#mirrorLab canvas{height:300px}}`;document.head.append(style);
const button=document.createElement('button');button.className='ib';button.setAttribute('aria-label','Mirror lab');button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 3v18" stroke-dasharray="2 2.4"/><path d="M9 7 4 17h5zM15 7l5 10h-5z"/></svg>';button.title='Mirror image: rotate and move each copy, overlay them, and see which atoms stop them superimposing';document.querySelector('#inf').before(button);
// rotate vector v by quaternion q (same formula as three.js applyQuaternion)
const rot=(q,v)=>{const ix=q.w*v.x+q.y*v.z-q.z*v.y,iy=q.w*v.y+q.z*v.x-q.x*v.z,iz=q.w*v.z+q.x*v.y-q.y*v.x,iw=-q.x*v.x-q.y*v.y-q.z*v.z;return {x:ix*q.w+iw*-q.x+iy*-q.z-iz*-q.y,y:iy*q.w+iw*-q.y+iz*-q.x-ix*-q.z,z:iz*q.w+iw*-q.z+ix*-q.y-iy*-q.x};};
const MISS=.5;   // angstrom: an atom further than this from a matching atom is drawn with a red halo
button.onclick=()=>{
 const source=window.lauraMirrorSource();if(!source)return;
 const T=window.THREE;if(!T?.OrbitControls){alert('The 3D engine is not available. Check your internet connection and reload.');return;}
 const atoms=source.atoms.map(a=>({...a})),bonds=source.bonds.map(b=>[...b]),orders=[...source.orders];
 if(atoms.length>80||atoms.length<3){alert('Mirror lab supports molecules with 3–80 atoms. Choose a small molecule such as alanine, methane, or water.');return;}
 const el=a=>a.element||a.el,tag=i=>el(atoms[i])+(atoms[i].serial??i+1),centres=chiralCentres(atoms,bonds,orders);
 const dialog=document.createElement('dialog');dialog.id='mirrorLab';dialog.setAttribute('aria-label','Molecular mirror lab');
 dialog.innerHTML='<button class="mlclose" style="float:right;position:sticky;top:0;z-index:5" aria-label="Close mirror lab">×</button><h2>Chirality & mirror images</h2><p class="mlname"></p>'
  +'<div class="mlviews"><section class="mlpane"><h3>Original</h3><div class="mlhost"></div></section><section class="mlpane"><h3>Mirror image</h3><div class="mlhost"></div></section></div>'
  +'<div class="mlbar"><button class="mlcheck">Check superimposability</button><button class="mloverlay" aria-pressed="false">Overlay on original</button><button class="mlreset">Reset</button> <span class="mlkeys">Drag: rotate · Shift/right-drag: move · Wheel: zoom · Arrow keys when focused</span></div>'
  +'<p class="mlresult" role="status" aria-live="polite"></p><p class="mllegend"><span class="g">◯ stereocentre</span> · <span class="r">● atom with no matching atom beneath it</span> · cyan ghost = the original</p>'
  +'<details class="td"><summary><b>About</b></summary><p>Reflects the molecule through a plane. Move each copy by hand, overlay them, or test whether rotation and translation alone can superimpose them: a chiral molecule cannot, an achiral one can. Rigid geometry only, 3–80 atoms; the result depends on the loaded conformation. Stereocentres are atoms with four different substituents.</p></details>';
 dialog.querySelector('.mlname').textContent=source.name+' · '+atoms.length+' atoms'+(centres.length?' · stereocentre'+(centres.length>1?'s':'')+': '+centres.map(tag).join(', '):' · no stereocentre');
 document.body.append(dialog);dialog.showModal();{let dn=false;const out=e=>{const r=dialog.getBoundingClientRect();return e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom};dialog.addEventListener('mousedown',e=>{dn=out(e)});dialog.addEventListener('click',e=>{if(dn&&out(e))dialog.close();dn=false});}
 const colors={H:0xffffff,C:0x929b9d,N:0x3050f8,O:0xff3030,F:0x50d050,Cl:0x30cc30,Br:0xa84025,I:0xa050d0,S:0xffd62a,P:0xff8000};
 const centroid=A=>{const c={x:0,y:0,z:0};A.forEach(a=>{c.x+=a.x;c.y+=a.y;c.z+=a.z});c.x/=A.length;c.y/=A.length;c.z/=A.length;return c;};
 const center=centroid(atoms),radius=Math.max(1,...atoms.map(a=>Math.hypot(a.x-center.x,a.y-center.y,a.z-center.z))),camZ=radius*2.9+2.2;
 const ghostAtoms=atoms.map(a=>({el:el(a),x:a.x-center.x,y:a.y-center.y,z:a.z-center.z}));
 const views=[],out=dialog.querySelector('.mlresult');
 function build(A,tint,opacity=1,markers=false){const group=new T.Group(),halos=[];const material=color=>new T.MeshStandardMaterial({color,transparent:opacity<1,opacity,roughness:.5});
  A.forEach((a,i)=>{const r=labRadius(el(a)),sphere=new T.Mesh(new T.SphereGeometry(r,20,14),material(tint??colors[el(a)]??0xff80cc));sphere.position.set(a.x,a.y,a.z);group.add(sphere);
   if(markers){const h=new T.Mesh(new T.SphereGeometry(r+.17,16,12),new T.MeshBasicMaterial({color:0xff3030,transparent:true,opacity:.5,depthWrite:false}));h.position.set(a.x,a.y,a.z);h.visible=false;group.add(h);halos[i]=h;
    if(centres.includes(i)){const ring=new T.Mesh(new T.SphereGeometry(r+.3,14,10),new T.MeshBasicMaterial({color:0xffd400,wireframe:true}));ring.position.set(a.x,a.y,a.z);group.add(ring);}}});
  bonds.forEach(([i,j])=>{const a=new T.Vector3(A[i].x,A[i].y,A[i].z),b=new T.Vector3(A[j].x,A[j].y,A[j].z),d=b.clone().sub(a);if(d.length()<1e-8)return;const mesh=new T.Mesh(new T.CylinderGeometry(.075,.075,d.length(),12),material(tint??0xb5bfc0));mesh.position.copy(a.add(b).multiplyScalar(.5));mesh.quaternion.setFromUnitVectors(new T.Vector3(0,1,0),d.normalize());group.add(mesh);});
  return {group,halos};}
 function clear(v){for(const {g,p} of v.groups){p.remove(g);g.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});}v.groups=[];v.halos=[];}
 // Show atoms A in view v. The molecule hangs from v.pivot (rotated / moved by hand); with ghost=true the original is drawn fixed and transparent underneath.
 function display(v,A,ghost=false){clear(v);const c=centroid(A),b=build(A,undefined,1,true);b.group.position.set(-c.x,-c.y,-c.z);v.pivot.add(b.group);v.groups.push({g:b.group,p:v.pivot});v.halos=b.halos;
  v.pivot.quaternion.identity();v.pivot.position.set(0,0,0);v.local=A.map(a=>({x:a.x-c.x,y:a.y-c.y,z:a.z-c.z}));v.els=A.map(el);v.ghost=ghost;
  if(ghost){const g=build(atoms,0x00ffff,.3).group;g.position.set(-center.x,-center.y,-center.z);v.scene.add(g);v.groups.push({g,p:v.scene});}}
 const world=v=>v.local.map((l,k)=>{const r=rot(v.pivot.quaternion,l);return {el:v.els[k],x:r.x+v.pivot.position.x,y:r.y+v.pivot.position.y,z:r.z+v.pivot.position.z};});
 const showFlags=(v,flags)=>{v.halos.forEach((h,k)=>{h.visible=!!flags[k];});};
 // live test while the mirror is moved by hand: an atom is flagged when no atom of the same element in the original lies within MISS of it
 let lastN=-1;function live(v){const flags=nearestSameElement(ghostAtoms,world(v)).map(d=>d>MISS),n=flags.filter(Boolean).length;showFlags(v,flags);if(n!==lastN){lastN=n;out.textContent=n?`${n} of ${atoms.length} atoms do not match the original (red): `+flags.flatMap((f,k)=>f?[tag(k)]:[]).slice(0,8).join(', ')+(n>8?' …':''):'All atoms sit on a matching atom of the original.';}}
 function drag(v,i){const c=v.renderer.domElement;let last=null,mode='';c.tabIndex=0;c.setAttribute('aria-label',(i?'Mirror image':'Original')+': drag to rotate, shift-drag to move');
  const turn=(dx,dy)=>{v.pivot.quaternion.premultiply(new T.Quaternion().setFromEuler(new T.Euler(dy,dx,0,'XYZ')));changed();};
  const move=(dx,dy)=>{const s=2*Math.tan(v.camera.fov*Math.PI/360)*v.camera.position.z/Math.max(1,c.clientHeight);v.pivot.position.x+=dx*s;v.pivot.position.y-=dy*s;changed();};
  const changed=()=>{if(i&&v.ghost)live(v);};
  c.addEventListener('pointerdown',e=>{try{c.setPointerCapture(e.pointerId);}catch(x){}last=[e.clientX,e.clientY];mode=e.shiftKey||e.button===2||e.button===1?'move':'turn';c.focus({preventScroll:true});e.preventDefault();});
  c.addEventListener('contextmenu',e=>e.preventDefault());
  c.addEventListener('pointermove',e=>{if(!last)return;const dx=e.clientX-last[0],dy=e.clientY-last[1];last=[e.clientX,e.clientY];if(mode==='move')move(dx,dy);else turn(dx*.01,dy*.01);});
  for(const t of['pointerup','pointercancel'])c.addEventListener(t,()=>{last=null;});
  c.addEventListener('keydown',e=>{const k={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];if(!k)return;e.preventDefault();if(e.shiftKey)move(k[0]*10,k[1]*10);else turn(k[0]*.1745,k[1]*.1745);});}
 try{dialog.querySelectorAll('.mlhost').forEach((host,i)=>{const renderer=new T.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));host.append(renderer.domElement);const scene=new T.Scene();scene.background=new T.Color(0x10231e);scene.add(new T.HemisphereLight(0xffffff,0x445544,1.8));const light=new T.DirectionalLight(0xffffff,1);light.position.set(4,7,8);scene.add(light);
   const camera=new T.PerspectiveCamera(42,1,.01,1000),controls=new T.OrbitControls(camera,renderer.domElement);controls.enableRotate=false;controls.enablePan=false;   // the mouse turns the molecule; the wheel zooms
   const pivot=new T.Group();scene.add(pivot);const v={renderer,scene,camera,controls,pivot,groups:[],halos:[],local:[],els:[],ghost:false};views.push(v);drag(v,i);});}
 catch(error){views.forEach(v=>{v.controls.dispose();v.renderer.dispose();});dialog.remove();alert('Unable to start mirror lab: '+error.message);return;}
 const setCamera=()=>views.forEach(v=>{v.camera.position.set(0,0,camZ);v.controls.target.set(0,0,0);v.controls.update();});
 const overlayBtn=dialog.querySelector('.mloverlay');
 const setOverlay=on=>{overlayBtn.setAttribute('aria-pressed',on);overlayBtn.classList.toggle('on',on);};
 const reset=()=>{lastN=-1;display(views[0],atoms);display(views[1],reflect(atoms));setCamera();setOverlay(false);out.textContent='';};reset();
 overlayBtn.onclick=()=>{if(overlayBtn.getAttribute('aria-pressed')==='true'){reset();return;}lastN=-1;display(views[1],reflect(atoms),true);setOverlay(true);live(views[1]);};
 dialog.querySelector('.mlcheck').onclick=()=>{try{const r=checkMirror(atoms,bonds,orders);
   if(!r.best){out.textContent='No atom matching was possible for this molecule.';return;}
   const fitted=r.mirror.map(a=>({...a,...r.best.apply(a)}));display(views[1],fitted,true);setOverlay(true);lastN=-1;
   const d=mappedDistances(atoms,fitted,r.best.mapping),bad=d.flatMap((x,j)=>x>MISS?[j]:[]);showFlags(views[1],d.map(x=>x>MISS));
   const verdict=r.matched?'Superimposable':r.complete?'Not superimposable':'Inconclusive (search limit reached)';
   out.textContent=`${verdict} · best RMSD ${r.best.rmsd.toFixed(3)} Å`+(bad.length?` · red: ${bad.slice(0,8).map(tag).join(', ')}${bad.length>8?' …':''} cannot be placed on a matching atom`:'');
  }catch(error){out.textContent=error.message;}};
 dialog.querySelector('.mlreset').onclick=reset;dialog.querySelector('.mlclose').onclick=()=>dialog.close();
 let frame;function animate(){for(const v of views){const canvas=v.renderer.domElement,w=canvas.clientWidth,h=canvas.clientHeight;v.renderer.setSize(w,h,false);v.camera.aspect=w/h;v.camera.updateProjectionMatrix();v.controls.update();v.renderer.render(v.scene,v.camera);}frame=requestAnimationFrame(animate);}animate();
 dialog.addEventListener('close',()=>{cancelAnimationFrame(frame);views.forEach(v=>{clear(v);v.controls.dispose();v.renderer.dispose();v.renderer.forceContextLoss();});dialog.remove();button.focus();},{once:true});
};
