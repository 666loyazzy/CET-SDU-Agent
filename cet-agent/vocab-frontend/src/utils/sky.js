export function mountSky(el,canvas,dust,_background,state,onZoom){
 const c=canvas.getContext('2d'),tau=Math.PI*2
 let burst=0,groupId=-1,held=false,w=0,h=0,d=1,frame=0,angle=0,tilt=-.64,zoom=1,last=0,tick=0,inertia=0,grab=null,previous='',dirty=true
 const observer=new ResizeObserver(()=>{
  w=el.clientWidth;h=el.clientHeight;d=Math.min(1.7,devicePixelRatio||1)
  canvas.width=w*d;canvas.height=h*d;c.setTransform(d,0,0,d,0,0);dirty=true;plateDirty=true
 })
 observer.observe(el)
 // The graticule and star field live on the static canvas, behind all hit targets.
 const plate=dust.getContext('2d')
 let pen,accent,wire,paper,gold,orange,plateTheme,plateDirty=true
 function drawPlate(x,y){
  const g=plate, radius=Math.min(x,y)*.85, small=w<560
  dust.width=canvas.width;dust.height=canvas.height
  g.setTransform(d,0,0,d,0,0)
  g.save()
  g.translate(x,y)
  function line(a,b,u,v){g.moveTo(a,b);g.lineTo(u,v)}
  function ring(r,start,end,color,alpha,weight=1){
   g.beginPath();g.arc(0,0,r,start,end)
   g.lineWidth=weight;g.globalAlpha=alpha;g.strokeStyle=color;g.stroke()
  }
  function radial(a,inner,outer){
   const u=Math.cos(a),v=Math.sin(a)
   line(inner*u,inner*v,outer*u,outer*v)
  }
  // Stable, sparse detail outside the reading area. Do not move it on resize or pause.
  let seed=1927
  const random=()=>((seed=seed*16807%2147483647)/2147483647)
  for(let i=0;i<Math.min(145,w*h/4200);i++){
   const u=(random()*2-1)*(x-16),v=(random()*2-1)*(y-18)
   if(Math.abs(v)>y-43 || Math.hypot(u,v)<radius*.55)continue
   const size=random()
   g.fillStyle=i%5===0?orange:i%3===0?wire:pen
   g.globalAlpha=.19+size*.25
   g.beginPath();g.arc(u,v,.52+size*.68,0,tau);g.fill()
  }
  for(const [a,b,n] of [[-.79,-.49,4],[.77,.54,4],[-.86,.34,3],[.84,-.61,3],[-.34,-.76,2.7],[.36,.79,3.2]]){
   const u=a*x,v=b*y
   g.fillStyle=n===4?orange:wire;g.globalAlpha=.84
   g.beginPath()
   for(let i=0;i<8;i++){
    const len=i%2?n*.31:n,angle=tau*i/8
    g.lineTo(u+Math.cos(angle)*len,v+Math.sin(angle)*len)
   }
   g.fill()
  }
  g.strokeStyle=pen;g.globalAlpha=.17;g.lineWidth=1
  g.beginPath();line(-x,0,x,0);line(0,-y,0,y);g.stroke()
  ring(radius,0,tau,pen,.12)
  ring(radius*.68,0,tau,wire,.23)
  g.setLineDash([2,5])
  ring(radius*.94,0,tau,pen,.17)
  ring(radius*.48,0,tau,pen,.18)
  g.setLineDash([])
  const ticks=small?90:144
  g.beginPath()
  for(let i=0;i<ticks;i++)radial(i*tau/ticks,radius-(i%6?3:9),radius)
  g.strokeStyle=pen;g.globalAlpha=.29;g.stroke()
  for(let i=0;i<4;i++){
   const a=i*tau/4
   g.beginPath();radial(a,radius-12,radius+7)
   g.strokeStyle=accent;g.globalAlpha=.76;g.stroke()
   ring(radius+4,a+.04,a+.22,i%2?wire:orange,.83,2)
  }
  // The registration marks share their inset with the zoom controls.
  for(const i of [-1,1])for(const j of [-1,1]){
   const u=(x-7)*i,v=(y-7)*j
   g.beginPath();line(u-i*12,v,u,v);line(u,v,u,v-j*12)
   g.globalAlpha=.8;g.strokeStyle=orange;g.lineWidth=1.5;g.stroke()
  }
  g.restore()
 }
 function orbits(x,y,rx,ry){
  c.save();c.translate(x,y-21)
  c.strokeStyle=wire;c.lineWidth=1;c.globalAlpha=.26
  c.beginPath();c.ellipse(0,0,rx,ry,0,0,tau);c.stroke()
  // Two inclined ellipses make the depth readable even when rotation is paused.
  c.translate(0,21)
  for(const side of [-1,1]){
   c.strokeStyle=side===1?gold:wire;c.globalAlpha=.22
   c.setLineDash(side===1?[4,6]:[])
   const phi=side*.34, u=rx*.94, v=ry*.51
   c.beginPath();c.ellipse(0,0,u,v,phi,0,tau);c.stroke()
   c.save();c.rotate(phi)
   const a=angle*side+.58+side*1.32
   c.fillStyle=c.strokeStyle;c.globalAlpha=.76
   c.beginPath();c.arc(u*Math.cos(a),v*Math.sin(a),2.35,0,tau);c.fill()
   c.restore()
  }
  c.restore()
 }
 function jewel(x,y,color,active,practice){
  c.save();c.translate(x,y)
  c.globalAlpha=1;c.strokeStyle=color;c.lineWidth=1.5
  c.fillStyle=active?color:paper
  if(active){
   c.beginPath();c.arc(0,0,10,0,tau);c.fillStyle=paper;c.fill()
   c.strokeStyle=orange;c.stroke();c.fillStyle=color
  }
  const r=practice?4.2:5
  if(practice)c.rotate(Math.PI/4)
  c.fillRect(-r,-r,2*r,2*r);c.strokeRect(-r,-r,2*r,2*r)
  if(active){c.fillStyle=paper;c.fillRect(-1.6,-1.6,3.2,3.2)}
  c.restore()
 }
 function corona(x,y,r){
  c.save();c.translate(x,y)
  c.globalAlpha=1;c.fillStyle=paper
  c.beginPath();c.arc(0,0,r+6,0,tau);c.fill()
  c.strokeStyle=pen;c.globalAlpha=.48;c.lineWidth=1;c.stroke()
  c.save();c.rotate(-.38)
  // Orthographic globe: only the visible halves of the meridians are projected.
  c.fillStyle=orange;c.globalAlpha=.13
  c.beginPath();c.arc(0,0,r,0,tau);c.fill()
  c.strokeStyle=accent;c.globalAlpha=.91;c.lineWidth=1.15;c.stroke()
  c.beginPath();c.strokeStyle=orange;c.lineWidth=1.1;c.globalAlpha=.95
  for(let j=-3;j<=3;j++){
   const v=Math.sin(j*tau/16)*r,extent=Math.sqrt(r*r-v*v)
   c.moveTo(-extent,v);c.quadraticCurveTo(0,v+extent*.32,extent,v)
  }
  for(let i=0;i<9;i++){
   const k=Math.cos((Math.PI*i/9+angle*.48)%Math.PI)
   c.moveTo(0,-r)
   c.ellipse(0,0,Math.abs(k)*r,r,0,-Math.PI/2,Math.PI/2,k<0)
  }
  c.stroke()
  c.globalAlpha=.92;c.strokeStyle=accent;c.lineWidth=1.4
  c.beginPath();c.ellipse(0,0,r*1.55,r*.27,0,0,tau);c.stroke()
  c.fillStyle=orange;c.beginPath();c.arc(r*1.55,0,2.3,0,tau);c.fill()
  c.restore()
  c.rotate(angle*.65)
  for(let i=0;i<3;i++){
   c.rotate(tau/3)
   c.lineWidth=2.4;c.strokeStyle=[orange,gold,wire][i]
   c.beginPath();c.arc(0,0,r+10,.06,1.07);c.stroke()
  }
  c.restore()
 }


 function render(t){
  frame=requestAnimationFrame(render)
  if(!w||!h||document.hidden||t-last<30)return
  const {paused,group,active,testing}=state()
  const theme=document.documentElement.dataset.theme
  const key=[theme,paused,group?.id,active,testing].join(':')
  if(groupId!==group?.id){
   burst=paused?0:1;groupId=group?.id
  }
  if(paused)burst=0
  if(paused&&!dirty&&key===previous){last=t;return}
  previous=key
  const dt=Math.min(.12,(t-last)/1000);last=t;dirty=false
  if(!paused){
   if(!held)tick+=dt
   burst=Math.max(0,burst-dt*.96)
   if(!grab&&!held){angle+=dt*(.174+inertia+.037*Math.sin(tick*1.17));inertia*=Math.exp(-6*dt)}
  }
  const dark=theme==='dark'
  pen=dark?'#e3e1d9':'#27251c'
  accent=dark?'#ff9d61':'#913e0a'
  wire=dark?'#67a6a1':'#356864'
  paper=dark?'#212827':'#f4eee2'
  c.clearRect(0,0,w,h)
  const x=w*.5,y=h*.5
  orange='#e07639'
  gold=dark?'#d4ae53':'#94701f'
  if(plateDirty||theme!==plateTheme){
   drawPlate(x,y);plateDirty=false;plateTheme=theme
  }
  if(!group)return
  const labels=el.querySelectorAll('[data-ray]')
  const count=labels.length
  const compact=w<440
  const width=Math.min(230,Math.floor(w*(testing?.75:count>6?.254:compact?.315:.303)))
  const level=count>6?Math.max(1.06,zoom):zoom
  const orbitX=Math.min((w-width-8)/2,w*.305*level),orbitY=Math.min(h*.5-76,h*.328*level)
  const vertical=orbitY*(.84+.16*Math.cos(tilt))
  if(!testing)orbits(x,y,orbitX,vertical)
  const points=[]
  for(let i=0;i<count;i++){
   const label=labels[i],a=angle+i*tau/count-1.87-.57*burst**2
   const depth=-Math.sin(a)*Math.sin(.72-tilt*.39)
   const drift=.977+.036*Math.cos(a*3+angle*4.5)-.33*burst**3
   const px=testing?x:x+orbitX*Math.cos(a)*(1+.125*depth)*drift,py=testing?y-28:y-21+vertical*Math.sin(a)*drift
   const scale=(.96+.104*depth)*(1-.36*burst**3)
   const practice=label.dataset.kind==='practice'
   const tint=i===active?accent:practice?gold:wire
   const selected=i===active
   const nx=px-x,ny=py-y
   const bend=.21+.065*Math.sin(tick*1.83+i)
   const cx=x+nx*.52-ny*bend,cy=y+ny*.52+nx*bend
   const path=new Path2D()
   path.moveTo(x,y);path.quadraticCurveTo(cx,cy,px,py)
   c.strokeStyle=tint;c.lineWidth=selected?1.7:1
   c.setLineDash(practice?[3,5]:[])
   c.globalAlpha=selected?.86:.56;c.stroke(path);c.setLineDash([])
   if(selected&&!testing){
    const f=.62, m=1-f
    const dotX=m*m*x+2*m*f*cx+f*f*px, dotY=m*m*y+2*m*f*cy+f*f*py
    c.beginPath();c.arc(dotX,dotY,3.2,0,tau)
    c.fillStyle=orange;c.fill();c.strokeStyle=paper;c.lineWidth=1;c.stroke()
   }
   points.push([px,py,tint,selected,practice])
   label.style.opacity=String(1-.84*burst**3)
   if(label.style.width!==width+'px')label.style.width=width+'px'
   label.style.transform='translate3d('+px.toFixed(1)+'px,'+py.toFixed(1)+'px,0) translate(-50%,0) scale('+scale.toFixed(3)+')'
  }
  for(const point of points)jewel(...point)
  if(!testing)corona(x,y,(compact?16:23)*(1+.18*burst))
 }
 function changeZoom(v){zoom=Math.min(1.3,Math.max(.79,zoom*v));onZoom?.(zoom);dirty=true}
 canvas.onpointerdown=e=>{
  if(e.button!==0)return
  held=false
  canvas.setPointerCapture(e.pointerId);inertia=0
  grab=[e.clientX,e.clientY,angle,tilt]
 }
 canvas.onpointermove=e=>{
  if(!grab)return
  const a=grab[2]+(e.clientX-grab[0])*.009
  inertia=state().paused?0:Math.min(1.8,Math.max(-1.8,(a-angle)*30))
  angle=a;tilt=Math.min(1.26,Math.max(-1.26,grab[3]+(e.clientY-grab[1])*.01));dirty=true
 }
 canvas.onlostpointercapture=()=>{grab=null}
 canvas.onwheel=e=>{e.preventDefault();changeZoom(Math.exp(-e.deltaY*.001))}
 frame=requestAnimationFrame(render)
 return {hold(value){held=value},zoom:changeZoom,reset(){angle=0;zoom=1;onZoom?.(zoom);tilt=-.64;inertia=0;dirty=true},
 destroy(){cancelAnimationFrame(frame);observer.disconnect();canvas.onwheel=canvas.onpointerdown=canvas.onpointermove=canvas.onlostpointercapture=null}}
}
