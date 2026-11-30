'use strict';
// KosmoTIC City · Capa navideña V0.1 (borrador, reversible)
// Ambientación estacional sobre la imagen original de la ciudad, sin tocar
// edificios, rótulos ni contenidos. Propuesta de Instinct bajo dirección de
// Antonio Alarcón Izquierdo (30/11/2026): capa sencilla y desactivable,
// respetando «reducir movimiento». Referencia visual: vídeo navideño v4
// aportado por Antonio (guirnaldas y luces multicolor sobre la City original).
// No se publica ni se fusiona sin autorización expresa de Antonio.
(function(){
const CONFIG={
  // Ventana estacional (mes/día, hora local del visitante). Fuera de la
  // ventana la capa queda apagada salvo elección manual del visitante.
  inicio:{mes:12,dia:1},
  fin:{mes:1,dia:7}, // se apaga al llegar el 7 de enero
  copos:36,          // nieve ligera sobre la escena
  luces:26           // puntos de luz de guirnalda en el borde superior
};
const KEY='city-navidad';
const reduced=()=>matchMedia('(prefers-reduced-motion: reduce)').matches;
function enTemporada(ahora){
  const m=ahora.getMonth()+1,d=ahora.getDate();
  const despuesInicio=m>CONFIG.inicio.mes||(m===CONFIG.inicio.mes&&d>=CONFIG.inicio.dia);
  const antesFin=m<CONFIG.fin.mes||(m===CONFIG.fin.mes&&d<CONFIG.fin.dia);
  // La ventana cruza el cambio de año (dic → ene).
  return despuesInicio||antesFin;
}
function estadoGuardado(){
  try{return localStorage.getItem(KEY)}catch(e){return null}
}
function guardar(v){
  try{localStorage.setItem(KEY,v)}catch(e){}
}
function construirCapa(scene){
  const capa=document.createElement('div');
  capa.className='navidad-capa';
  capa.setAttribute('aria-hidden','true');
  const guirnalda=document.createElement('div');
  guirnalda.className='navidad-guirnalda';
  const colores=['#ffd27a','#7ae0ff','#ff8a8a','#9dffb0','#e0aaff'];
  for(let i=0;i<CONFIG.luces;i++){
    const luz=document.createElement('i');
    luz.style.left=(1+(i*(98/CONFIG.luces)))+'%';
    luz.style.setProperty('--tono',colores[i%colores.length]);
    luz.style.setProperty('--fase',(i%7)*0.37+'s');
    guirnalda.appendChild(luz);
  }
  capa.appendChild(guirnalda);
  if(!reduced()){
    const nieve=document.createElement('div');
    nieve.className='navidad-nieve';
    for(let i=0;i<CONFIG.copos;i++){
      const copo=document.createElement('i');
      copo.style.left=((i*97/CONFIG.copos)+(i%5))+'%';
      copo.style.setProperty('--caida',(7+(i%6)*1.7)+'s');
      copo.style.setProperty('--deriva',((i%2?1:-1)*(8+(i%5)*4))+'px');
      copo.style.setProperty('--tam',(2+(i%3))+'px');
      copo.style.setProperty('--retraso',(-(i%13))+'s');
      nieve.appendChild(copo);
    }
    capa.appendChild(nieve);
  }
  // La capa se inserta justo después de la imagen: los accesos (hotspots e
  // iconmenu) quedan por encima y siguen siendo usables.
  const img=scene.querySelector('img');
  if(img&&img.nextSibling){scene.insertBefore(capa,img.nextSibling)}
  else{scene.appendChild(capa)}
  return capa;
}
function init(){
  const scene=document.getElementById('mapa-visual');
  if(!scene||scene.hidden)return;
  let activa=estadoGuardado();
  if(activa===null){activa=enTemporada(new Date())?'on':'off'}
  const boton=document.createElement('button');
  boton.type='button';
  boton.className='navidad-toggle';
  boton.setAttribute('aria-pressed',activa==='on'?'true':'false');
  const etiqueta=()=>{boton.textContent=activa==='on'?'✨ Ambiente navideño: activado':'✨ Ambiente navideño: desactivado'};
  etiqueta();
  let capa=null;
  function aplicar(){
    if(activa==='on'&&!capa){capa=construirCapa(scene)}
    if(activa==='off'&&capa){capa.remove();capa=null}
    boton.setAttribute('aria-pressed',activa==='on'?'true':'false');
    etiqueta();
  }
  boton.addEventListener('click',()=>{
    activa=activa==='on'?'off':'on';
    guardar(activa);
    aplicar();
  });
  scene.parentNode.insertBefore(boton,scene);
  aplicar();
}
if(document.readyState==='loading'){document.addEventListener('DOMContentLoaded',init)}
else{init()}
})();
