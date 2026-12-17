const vertexSource = `#version 300 es
precision highp float;
layout(location=0) in vec4 orbit;
layout(location=1) in vec4 star;
uniform vec4 frame;
uniform vec4 motion;
uniform vec4 camera;
out vec4 light;
out vec3 streak;
out float kind;

vec3 project(vec3 p){
  vec2 plane=vec2(p.x,camera.x*p.y-camera.y*p.z);
  vec2 screen=mat2(camera.z,camera.w,-camera.w,camera.z)*plane;
  float depth=camera.y*p.y+camera.x*p.z;
  float scale=2.05/(2.05-depth);
  return vec3(screen*scale,scale);
}

void main(){
  float t=motion.x, phase=star.x, power=star.y;
  float r=orbit.x;
  float wave=motion.z*exp(-80.0*pow(abs(r-motion.w),2.0));
  float flow=sin(7.0*r-0.54*t+phase);
  float spin=orbit.w*t;
  if(orbit.w==0.0){
    spin=0.255*t+0.42*sin(0.53*t+4.8*r)+0.105*flow;
    r*=1.0+0.045*flow;
  }
  float angle=orbit.y+motion.y+spin+0.13*wave;
  vec2 dir=vec2(cos(angle),sin(angle));
  float billow=sin(2.0*angle-0.68*t+7.0*r);
  float lift=orbit.z*(1.0+0.28*billow+0.6*wave);
  lift+=r*(0.065*billow+0.038*sin(3.0*angle+0.41*t)+0.02*flow);
  vec3 pos=vec3(dir*r*(1.0+0.09*wave),lift);
  vec3 eye=project(pos);
  vec2 screen=eye.xy*frame.z;
  gl_Position=vec4(screen*vec2(frame.x,-1.0)*2.0,0.0,1.0);

  float nearSide=clamp(0.52+1.65*(eye.z-1.0),0.0,1.0);
  float mask=smoothstep(27.0,56.0,length(screen)*frame.y);
  mask*=1.0-0.76*smoothstep(0.52,0.82,orbit.x);
  float flicker=0.5+0.5*sin(phase*37.0+t*(1.9+star.z*3.6));
  flicker*=flicker;
  flicker*=flicker;
  vec3 blue=mix(vec3(0.21,0.33,0.90),vec3(0.13,0.83,1.0),smoothstep(0.0,0.72,star.z));
  vec3 tint=mix(blue,vec3(1.0,0.79,0.53),smoothstep(0.87,0.93,star.z));
  float gain=mask*(0.63+0.52*nearSide)*(1.0+wave*0.88);
  float size=eye.z*frame.w;
  kind=star.w;
  streak=vec3(0.0);
  if(kind<0.0){
    gl_PointSize=size*(13.0+24.0*power);
    light=vec4(blue*vec3(0.52,0.62,0.91),gain*0.083);
  }else if(kind>0.0){
    vec2 tail=project(pos-vec3(vec2(-pos.y,pos.x)*0.08,0.0)).xy;
    vec2 delta=eye.xy-tail;
    float span=clamp(length(delta)*frame.y*frame.z,5.0,19.0);
    float reach=span*(0.48+0.53*power+0.72*motion.z);
    gl_PointSize=2.0*reach+9.0;
    streak=vec3(normalize(delta),gl_PointSize);
    light=vec4(mix(tint,vec3(1.0),0.24),gain*(0.52+0.36*flicker));
  }else{
    gl_PointSize=clamp(size*(1.65+power*(2.6+2.0*flicker)),1.5,7.0);
    light=vec4(mix(tint,vec3(1.0),power*0.30),gain*(0.27+power*0.39+0.36*flicker));
  }
}`

const fragmentSource = `#version 300 es
precision mediump float;
in vec4 light;
in vec3 streak;
in float kind;
out vec4 outColor;
void main(){
  vec2 d=gl_PointCoord-0.5;
  float rr=dot(d,d);
  float edge=max(0.0,1.0-4.0*rr);
  float alpha;
  vec3 color=light.rgb;
  if(kind<0.0){
    alpha=edge*edge*edge;
  }else if(kind>0.0){
    vec2 px=d*streak.z;
    float u=-dot(px,streak.xy);
    float v=dot(px,vec2(-streak.y,streak.x));
    float taper=clamp(1.0-u/(0.5*streak.z-4.5),0.0,1.0);
    float trail=smoothstep(-1.0,0.5,u)*taper*exp(-v*v/(0.12+taper*0.84));
    float core=exp(-dot(px,px)*0.76);
    alpha=0.76*trail+core+0.26*exp(-dot(px,px)*0.095);
    color=mix(color,vec3(1.0,0.98,0.91),core);
  }else{
    float core=max(0.0,1.0-12.0*rr);
    alpha=0.32*edge*edge+0.78*core*core;
  }
  float a=min(0.96,light.a*alpha);
  outColor=vec4(color*a,a);
}`

const hazeCount=680
const starCount=13500
const trailCount=108
const count=hazeCount+starCount+trailCount

function makeDisk(){
 const points=new Float32Array(count*8)
 let seed=137581
 const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 const scatter=()=>random()+random()+random()-1.5
 const tau=2*Math.PI
 for(let i=0;i<count;i++){
  const kind=i<hazeCount?-1:i<hazeCount+starCount?0:1
  const free=kind===1||kind===0&&random()<0.235
  const pick=random()
  const arm=pick<0.47?0:pick<0.8?1:2
  const branch=random()
  const r=random()<0.56?0.29+scatter()*0.143:0.105+0.695*random()
  const radius=Math.max(0.085,r)
  const fiber=branch<0.56?0:branch<0.8?1:-1
  const bend=Math.sin(radius*15+arm*3.8)
  const width=0.085+0.08*(1+bend)+(fiber===0?0:0.12)
  const fork=fiber*(0.34+0.21*Math.sin(radius*12+arm))
  const theta=free?random()*tau:[0.2,2.55,4.18][arm]-2.68*Math.log(radius/0.25)+0.14*bend+fork+scatter()*width
  const depth=scatter()*(free?0.115:0.032+width*0.095)+fiber*0.016
  const speed=free?0.084+0.115/(radius+0.105):0
  const power=random()
  points.set([radius,theta,depth,speed,random()*tau,kind===0?power**3:power,random(),kind],i*8)
 }
 return points
}

export function createStardust(canvas,paused){
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:false,depth:false,premultipliedAlpha:true})
 if(!gl)return null
 const program=gl.createProgram()
 if(!program)return null
 for(const [type,source] of [[gl.VERTEX_SHADER,vertexSource],[gl.FRAGMENT_SHADER,fragmentSource]]){
  const shader=gl.createShader(type)
  if(!shader){gl.deleteProgram(program);return null}
  gl.shaderSource(shader,source)
  gl.compileShader(shader)
  gl.attachShader(program,shader)
  gl.deleteShader(shader)
 }
 gl.linkProgram(program)
 if(!gl.getProgramParameter(program,gl.LINK_STATUS)){gl.deleteProgram(program);return null}
 const buffer=gl.createBuffer()
 if(!buffer){gl.deleteProgram(program);return null}
 gl.useProgram(program)
 gl.bindBuffer(gl.ARRAY_BUFFER,buffer)
 gl.bufferData(gl.ARRAY_BUFFER,makeDisk(),gl.STATIC_DRAW)
 for(let i=0;i<2;i++){
  gl.vertexAttribPointer(i,4,gl.FLOAT,false,32,i*16)
  gl.enableVertexAttribArray(i)
 }
 gl.enable(gl.BLEND)
 gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA)
 gl.clearColor(0,0,0,0)
 const frame=gl.getUniformLocation(program,'frame')
 const motion=gl.getUniformLocation(program,'motion')
 const camera=gl.getUniformLocation(program,'camera')
 let lastTime=-1,lastAngle,lastTilt,lastZoom,lastBurst,spin=0,disposed=false
 return {
  draw(t,a,r,z,w,h,burst=0){
   if(disposed||w<=0||h<=0)return
   const resize=canvas.width!==w||canvas.height!==h
   if(paused()&&!resize&&lastTime===t&&lastAngle===a&&lastTilt===r&&lastZoom===z&&lastBurst===burst)return
   if(resize){canvas.width=w;canvas.height=h}
   if(resize||lastTime<0)gl.viewport(0,0,w,h)
   const pulse=Math.sin(Math.PI*burst)
   if(lastTime>=0)spin+=Math.min(0.12,Math.max(0,t-lastTime))*pulse*0.89
   lastTime=t;lastAngle=a;lastTilt=r;lastZoom=z;lastBurst=burst
   const tilt=Math.max(-1.04,Math.min(1.04,r*0.87-0.12+0.18*Math.sin(t*0.37)-pulse*0.17))
   const roll=-0.19+0.15*Math.sin(t*0.28)+0.12*Math.sin(a*0.8)+0.14*pulse
   const scale=z*(1+0.042*Math.sin(t*0.46)+0.075*pulse)
   gl.clear(gl.COLOR_BUFFER_BIT)
   gl.uniform4f(frame,h/w,h,scale,Math.min(1.2,Math.max(0.84,h/485)))
   gl.uniform4f(motion,t,a+spin,pulse,0.07+0.73*(1-burst))
   gl.uniform4f(camera,Math.cos(tilt),Math.sin(tilt),Math.cos(roll),Math.sin(roll))
   gl.drawArrays(gl.POINTS,0,count)
  },
  destroy(){
   if(disposed)return
   disposed=true
   gl.useProgram(null)
   gl.deleteBuffer(buffer)
   gl.deleteProgram(program)
  }
 }
}
