// js/viewer/picking.js: Mouse picking and the hover tooltip, and the render loop. renderLoop() is only defined here; main.js starts it.
// ---------- picking ----------
const rc=new THREE.Raycaster(),mp=new THREE.Vector2();let down=null;
function pick(e){if(!aMesh)return-1;const r=ren.domElement.getBoundingClientRect();mp.set((e.clientX-r.left)/r.width*2-1,-(e.clientY-r.top)/r.height*2+1);rc.setFromCamera(mp,cam);const h=rc.intersectObject(aMesh)[0];return h?aMesh.userData.map[h.instanceId]:-1}
// ---------- box selection ----------
// Shift + drag draws a box and ADDS every atom inside it to the selection; Shift + Alt + drag REMOVES them. Ball and stick view only (Chains selects whole chains by clicking).
let mq=null;const mqBox=document.createElement('div');mqBox.id='mq';if(typeof vp!=='undefined'&&vp)vp.append(mqBox);
function drawBox(e){const r=vp.getBoundingClientRect(),x0=Math.min(mq.x,e.clientX),y0=Math.min(mq.y,e.clientY);Object.assign(mqBox.style,{display:'block',left:x0-r.left+'px',top:y0-r.top+'px',width:Math.abs(e.clientX-mq.x)+'px',height:Math.abs(e.clientY-mq.y)+'px'});mqBox.classList.toggle('rm',mq.alt)}
function endBox(e){const m=mq;mq=null;mqBox.style.display='none';if(ctl)ctl.enabled=true;if(!m||!mol||Math.hypot(e.clientX-m.x,e.clientY-m.y)<5)return;
 const r=ren.domElement.getBoundingClientRect(),x0=Math.min(m.x,e.clientX),x1=Math.max(m.x,e.clientX),y0=Math.min(m.y,e.clientY),y1=Math.max(m.y,e.clientY),v=new THREE.Vector3(),hit=[];
 for(const i of vis){const a=mol.atoms[i];v.set(a.x-cen.x,a.y-cen.y,a.z-cen.z).project(cam);if(v.z>1||v.z<-1)continue;const px=r.left+(v.x+1)/2*r.width,py=r.top+(1-v.y)/2*r.height;if(px>=x0&&px<=x1&&py>=y0&&py<=y1)hit.push(i)}
 if(!hit.length){toast('No atoms inside the box.');return}
 if(m.alt){const h=new Set(hit);sel=sel.filter(i=>!h.has(i))}else sel=[...new Set([...sel,...hit])];
 refreshSel();toast((m.alt?'Removed ':'Added ')+hit.length+' atom'+(hit.length>1?'s':'')+(m.alt?' from':' to')+' the selection ('+sel.length+' selected).',2500)}
if(ren){const cv=ren.domElement;cv.addEventListener('pointerdown',e=>{if(e.shiftKey&&e.button===0&&mol&&ro.st==='bs'){if(ctl)ctl.enabled=false;mq={x:e.clientX,y:e.clientY,alt:e.altKey};down=null;try{cv.setPointerCapture(e.pointerId)}catch(x){}e.preventDefault();return}down=[e.clientX,e.clientY]},true);cv.addEventListener('pointercancel',()=>{mq=null;mqBox.style.display='none';if(ctl)ctl.enabled=true});
cv.addEventListener('pointerup',e=>{if(mq){endBox(e);down=null;return}if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>4)return;const i=pick(e);if(i<0)return;if(ro.st==='tb'){const c=mol.atoms[i].chain,ids=vis.filter(j=>mol.atoms[j].chain===c),all=ids.every(j=>sel.includes(j));sel=all?sel.filter(j=>!ids.includes(j)):[...new Set([...sel,...ids])]}else{const k=sel.indexOf(i);if(k>=0)sel.splice(k,1);else{sel.push(i)}}refreshSel()});
let busy=0;cv.addEventListener('pointermove',e=>{if(mq){drawBox(e);return}if(busy)return;busy=1;requestAnimationFrame(()=>{busy=0;const i=pick(e),t=$('#tip');if(i<0){t.style.display='none';return}const a=mol.atoms[i],r=vp.getBoundingClientRect();t.textContent=ro.st==='tb'?`Chain ${a.chain||'—'}${a.res?' · '+a.res+a.resi:''}`:`${a.el} ${a.name}${a.res?' · '+a.res+a.resi:''}${mol.hyb[i]?' · '+mol.hyb[i]:''}`;t.style.display='block';t.style.left=e.clientX-r.left+12+'px';t.style.top=e.clientY-r.top+12+'px'})});cv.addEventListener('pointerleave',()=>$('#tip').style.display='none')}
// The render loop is only DEFINED here; main.js starts it (start-up side effects live in main.js, so no file can run before something it needs exists).
function renderLoop(){requestAnimationFrame(renderLoop);if(ren){ctl.update();ren.render(scene,cam);updateLabels()}}
