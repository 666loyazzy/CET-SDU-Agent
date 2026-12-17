export function createNebula(canvas){
 const gl=canvas.getContext('webgl2',{alpha:true,depth:false,antialias:false})
 const pane=canvas.parentElement
 const program=gl?.createProgram()
 let enabled=!!program,uniforms
 const release=()=>{if(program)gl.deleteProgram(program)}
 if(enabled){
  for(const [type,code] of [[gl.VERTEX_SHADER,`#version 300 es
  out vec2 uv;
  void main(){
    vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    uv=p;
    gl_Position=vec4(p*2.-1.,0.,1.);
  }`],[gl.FRAGMENT_SHADER,`#version 300 es
  precision highp float;
  in vec2 uv;
  uniform vec4 phase;
  uniform float aspect;
  out vec4 outColor;
  float hash(vec3 v){
    v=fract(v*.1031);
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
  }
  float noise(vec3 p){
    vec3 n=floor(p),f=fract(p);
    f=f*f*(3.-2.*f);
    vec2 s=vec2(0.,1.);
    return mix(mix(mix(hash(n),hash(n+s.yxx),f.x),mix(hash(n+s.xyx),hash(n+s.yyx),f.x),f.y),
               mix(mix(hash(n+s.xxy),hash(n+s.yxy),f.x),mix(hash(n+s.xyy),hash(n+s.yyy),f.x),f.y),f.z);
  }
  float gas(vec3 p){
    return noise(p)*.56+noise(2.11*p+1.37)*.27+noise(4.53*p)*.12+noise(9.1*p)*.05;
  }
  void main(){
    float t=phase.x;
    vec2 p=(uv-.5)*vec2(aspect,1.)/phase.w;
    vec3 eye=vec3(.24*sin(phase.y),phase.z*.16,-1.6);
    vec3 dir=normalize(vec3(p,1.48));
    vec3 col=vec3(0.);
    float alpha=0.;
    float edge=smoothstep(.08,.62,length(p));
    for(int i=0;i<6;i++){
      float d=1.04+float(i)*.22;
      vec3 pt=eye+dir*d;
      vec3 q=pt*vec3(3.,3.6,2.)+vec3(-.21*t,.08*t,.09*t);
      float vortex=gas(q+vec3(0.,0.,sin(t*.31)*.66));
      float detail=gas(q*1.86+vortex*2.85);
      float band=abs(pt.y-.17*sin(pt.x*4.-t*.47)-.1*sin(2.65*pt.z+t*.3));
      float density=smoothstep(.46,.83,detail+.18*vortex)*(.26+band)*edge*.66;
      vec3 tint=mix(vec3(.065,.49,.94),vec3(.57,.2,.99),smoothstep(-.5,.62,p.x-p.y+.26*sin(.6*t)));
      col+=(1.-alpha)*tint*density*(.7+1.65*pow(detail,3.));
      alpha+=(1.-alpha)*density;
    }
    outColor=vec4(col*.86,alpha);
  }`]]){
   const shader=gl.createShader(type)
   gl.shaderSource(shader,code);gl.compileShader(shader)
   if(!gl.getShaderParameter(shader,gl.COMPILE_STATUS))enabled=false
   gl.attachShader(program,shader);gl.deleteShader(shader)
  }
  gl.linkProgram(program)
  enabled=enabled&&gl.getProgramParameter(program,gl.LINK_STATUS)
  if(enabled){
   gl.useProgram(program)
   uniforms=['phase','aspect'].map(name=>gl.getUniformLocation(program,name))
  }
 }
 let last=-1
 return {draw(t,angle,tilt,scale,burst){
  const x=3.9*Math.sin(t*.61)+2.1*Math.sin(angle)
  const y=3.1*Math.sin(t*.74)+1.65*Math.sin(tilt)
  pane.style.setProperty('--cloud-x',x.toFixed(2)+'%')
  pane.style.setProperty('--cloud-y',y.toFixed(2)+'%')
  pane.style.setProperty('--cloud-scale',(1.17+scale*.044+.035*Math.cos(t*.85)+burst*.11).toFixed(3))
  pane.style.setProperty('--cloud-turn',(2.7*Math.sin(t*.55)+Math.sin(angle)*2).toFixed(2)+'deg')
  if(!enabled||gl.isContextLost())return
  const w=canvas.clientWidth,h=canvas.clientHeight
  if(!w||!h)return
  const size=Math.min(.46,490/w)
  if(canvas.width!==Math.round(w*size)||canvas.height!==Math.round(h*size)){
   canvas.width=Math.round(w*size);canvas.height=Math.round(h*size)
   gl.viewport(0,0,canvas.width,canvas.height)
  }else if(t!==last&&t-last<.06)return
  last=t
  gl.uniform4f(uniforms[0],t*1.38,angle,tilt,.85+.15*scale+.17*burst)
  gl.uniform1f(uniforms[1],w/h)
  gl.drawArrays(gl.TRIANGLES,0,3)
 },destroy:release}
}
