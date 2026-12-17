const vertex = `#version 300 es
precision highp float;
layout(location=0) in vec2 uv;
uniform highp sampler2D field;
out vec3 point;
out vec3 normal;
out float crest;

float sampleAt(vec2 p) {
  return 1.33 * tanh(.86 * texture(field, p).r);
}

void main() {
  vec2 d = 1. / vec2(textureSize(field, 0));
  float h = sampleAt(uv);
  float dx = sampleAt(uv + vec2(d.x,0)) - sampleAt(uv - vec2(d.x,0));
  float dz = sampleAt(uv + vec2(0,d.y)) - sampleAt(uv - vec2(0,d.y));
  vec2 xz = (uv-.5) * vec2(2.64,2.06);
  point = vec3(xz.x, h*.073, xz.y);
  float depth = 1. - point.z*.32;
  normal = normalize(vec3(-dx*2.25, 1., -dz*2.25));
  crest = h;
  gl_Position = vec4(point.x*1.04, -.025*depth - point.z*.87 + point.y*1.33, -point.z*.4, depth);
}`

const optics = `
uniform vec2 resolution;
uniform vec2 voice;
float sq(float x) { return x*x; }
float lobe(float x, float k) { return 1. / (1. + sq(x*k)); }
vec3 tint() { return mix(vec3(.09,.77,1.), vec3(.49,.46,1.), voice.y); }
vec2 coordinates() { return (gl_FragCoord.xy-.5*resolution)/resolution.y; }
vec3 sky(vec3 r) {
  float horizon = lobe(r.y-.058+.08*r.x, 34.);
  float window = lobe(r.x+.48, 6.) * lobe(r.y-.49, 9.);
  float rim = lobe(r.x-.68, 7.) * lobe(r.y-.33, 13.);
  float strip = lobe(r.y-.78+.16*r.x, 17.) * lobe(r.x-.03, 1.3);
  vec3 c = vec3(.006,.031,.094) + vec3(.028,.09,.24)*(.5+.5*r.y);
  c += vec3(.16,.38,.63)*horizon + vec3(.42,.86,1.)*window;
  c += vec3(.48,.49,1.)*rim + vec3(.74,.94,1.)*strip;
  return c;
}`

const fragment = `#version 300 es
precision highp float;
in vec3 point;
in vec3 normal;
in float crest;
out vec4 result;
${optics}
void main() {
  vec3 n = normalize(normal);
  vec2 p = point.xz;
  vec3 eye = normalize(vec3(0.,1.,2.52)-point);
  float wave = dot(n.xz, n.xz);
  float small = 1. + .92/(1.+wave*1770.);
  vec2 chop = vec2(sin(p.y*69.+sin(p.x*13.)),sin(p.y*89.+3.*sin(p.x*5.)+2.*cos(p.y*34.+p.x*8.)));
  n.xz = n.xz * small + (.004+.008*smoothstep(.0,.02,wave))*chop;
  n = normalize(n);
  vec3 r = reflect(-eye,n);
  float angle = clamp(dot(n,eye),0.,1.);
  float fresnel = pow(1.-angle,3.);
  float strength = clamp(abs(crest)*1.12+length(n.xz)*1.77,0.,1.);
  vec3 t = tint();
  float scatter = lobe(r.y-.52,13.)*lobe(r.x+.04,2.);
  float light = lobe(r.y-.14,24.)*.69 + lobe(r.y-.72+.18*r.x,32.)*.96;
  float gleam = pow(max(0.,dot(r,normalize(vec3(.28,.64,-.64)))),45.);
  float shore = smoothstep(.25,1.15,length(p));
  vec3 col = vec3(.002,.017,.052) + sky(r)*(.40+.39*fresnel);
  col += vec3(.07,.24,.41)*lobe(p.y+.49+.04*sin(4.*p.x)+.32*n.z+.008*chop.y,31.)*lobe(p.x-.28,1.4);
  col += t * (.07*scatter + .13*fresnel + .065*crest);
  col += (1.-.44*shore)*strength * (t*(.10+.18*scatter) + light*vec3(.55,.76,.95) + gleam*.78);
  vec2 screen = coordinates();
  vec2 offset = n.xz * vec2(.81,.56) + .007 * chop;
  float path = lobe(p.x + offset.x + .025*sin(8.*p.y), 8.5);
  float haze = lobe(p.y+.44+offset.y, 2.1);
  float caustic = lobe(r.y-.356+.05*r.x, 73.) * lobe(r.x-.04, 2.4);
  float ripple = clamp(length(n.xz)*7.+abs(crest)*.6,0.,1.);
  col += vec3(.28,.66,1.) * path * haze * (.42+.38*light + .35*voice.x);
  col += vec3(.38,.84,1.) * caustic * (.065+.78*ripple);
  col += t * (.055+.31*voice.x) * exp(-4.*length(p));
  col += t * ripple * (.12+.18*scatter) * (1.-shore*.75);
  col *= 1.-.64*smoothstep(.27,.51,-screen.y)*smoothstep(.05,.53,abs(screen.x));
  float edge = (1.-smoothstep(.86,1.31,abs(p.x))) * (1.-smoothstep(.71,1.01,abs(p.y)));
  float alpha = edge*smoothstep(-.975,-.36,p.y);
  result = vec4(col*alpha, alpha);
}`

function compile(gl, vert, frag) {
  const program = gl.createProgram()
  for (const [type, source] of [
    [gl.VERTEX_SHADER, vert],
    [gl.FRAGMENT_SHADER, frag]
  ]) {
    const shader = gl.createShader(type)
    gl.shaderSource(shader, source)
    gl.compileShader(shader)
    gl.attachShader(program, shader)
    gl.deleteShader(shader)
  }
  gl.linkProgram(program)
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    gl.deleteProgram(program)
    return null
  }
  const uniforms = {}
  for (const name of ['resolution', 'voice']) uniforms[name] = gl.getUniformLocation(program, name)
  return { program, uniforms }
}

function mesh(gl, water) {
  const waterPass = compile(gl, vertex, fragment)
  if (!waterPass) return null
  const { cols: w, rows: h, height } = water
  const coords = new Float32Array(w * h * 2),
    triangles = new Uint16Array((w - 1) * (h - 1) * 6)
  let k = 0
  for (let y = 0; y < h; y++)
    for (let x = 0; x < w; x++) {
      const i = y * w + x
      coords[i * 2] = (x + 0.5) / w
      coords[i * 2 + 1] = (y + 0.5) / h
      if (y < h - 1 && x < w - 1) {
        triangles[k++] = i
        triangles[k++] = i + 1
        triangles[k++] = i + w
        triangles[k++] = i + 1
        triangles[k++] = i + w + 1
        triangles[k++] = i + w
      }
    }
  const xy = gl.createBuffer(),
    elements = gl.createBuffer(),
    field = gl.createTexture()
  gl.bindBuffer(gl.ARRAY_BUFFER, xy)
  gl.bufferData(gl.ARRAY_BUFFER, coords, gl.STATIC_DRAW)
  gl.enableVertexAttribArray(0)
  gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0)
  gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, elements)
  gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, triangles, gl.STATIC_DRAW)
  gl.bindTexture(gl.TEXTURE_2D, field)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE)
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE)
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, w, h, 0, gl.RED, gl.FLOAT, null)
  const { drop } = water
  gl.useProgram(waterPass.program)
  gl.enable(gl.DEPTH_TEST)
  return {
    draw() {
      gl.viewport(0, 0, gl.drawingBufferWidth, gl.drawingBufferHeight)
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT)
      gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RED, gl.FLOAT, height)
      gl.uniform2f(waterPass.uniforms.resolution, gl.drawingBufferWidth, gl.drawingBufferHeight)
      gl.uniform2f(waterPass.uniforms.voice, drop.level, drop.tone)
      gl.drawElements(gl.TRIANGLES, k, gl.UNSIGNED_SHORT, 0)
    },
    dispose() {
      gl.deleteTexture(field)
      gl.deleteProgram(waterPass.program)
      gl.deleteBuffer(xy)
      gl.deleteBuffer(elements)
    }
  }
}

function software(canvas, water) {
  const ctx = canvas.getContext('2d')
  if (!ctx) return { draw() {}, dispose() {} }
  const { cols, rows, height, drop } = water
  const texture = document.createElement('canvas')
  texture.width = cols
  texture.height = rows
  const cpu = texture.getContext('2d'),
    image = cpu.createImageData(cols, rows)
  return {
    draw() {
      const w = canvas.width,
        h = canvas.height
      for (let y = 1; y < rows - 1; y++)
        for (let x = 1; x < cols - 1; x++) {
          const i = y * cols + x,
            j = i * 4
          const dx = height[i + 1] - height[i - 1],
            dy = height[i + cols] - height[i - cols]
          const l = Math.min(1, 1.1 * Math.abs(height[i]) + 2.5 * Math.hypot(dx, dy))
          const sx = (x / (cols - 1) - 0.5) * 2.64
          const sy = (y / (rows - 1) - 0.5) * 2.06
          const beam = (sx + dx * 2.4 + 0.025 * Math.sin(8 * sy)) * 8.5
          const haze = (sy + 0.44 + dy * 2) * 2.1
          const light = (0.54 + 0.24 * drop.level) / ((1 + beam * beam) * (1 + haze * haze))
          const glint = 1 / (1 + ((sy + 0.46 + dy * 2 + 0.012 * Math.cos(x * 0.33)) * 32) ** 2)
          const reflection = light + 0.28 * glint + Math.max(0, Math.sin(Math.min(1.6, dy * 6.2)))
          image.data[j] = 8 + l * (26 + 85 * drop.tone) + reflection * 182
          image.data[j + 1] = 42 + l * (124 - 65 * drop.tone) + reflection * 193
          image.data[j + 2] = 90 + l * 172 + reflection * 208
          image.data[j + 3] =
            255 *
            Math.min(1, l * 2 + light + 0.54) *
            Math.min(1, x / 32, y / 32, (cols - x) / 32, (rows - y) / 23)
        }
      cpu.putImageData(image, 0, 0)
      ctx.clearRect(0, 0, w, h)
      ctx.drawImage(texture, -w * 0.19, h * 0.075, w * 1.38, h * 0.875)
    },
    dispose() {}
  }
}

export function waterRenderer(canvas, water) {
  const gl = canvas.getContext('webgl2', { antialias: true, alpha: true, depth: true })
  if (!gl) return software(canvas, water)
  let surface = mesh(gl, water)
  if (!surface) {
    const replacement = document.createElement('canvas')
    const fallback = software(replacement, water)
    const draw = () => {
      replacement.width = canvas.width
      replacement.height = canvas.height
      fallback.draw()
    }
    replacement.style.cssText = 'position:absolute;inset:0;width:100%;height:100%'
    canvas.after(replacement)
    return {
      draw,
      dispose() {
        replacement.remove()
      }
    }
  }
  const restore = () => {
    surface = mesh(gl, water)
    surface?.draw()
  }
  const lost = (e) => {
    e.preventDefault()
    surface = null
  }
  canvas.addEventListener('webglcontextlost', lost)
  canvas.addEventListener('webglcontextrestored', restore)
  return {
    draw() {
      surface?.draw()
    },
    dispose() {
      canvas.removeEventListener('webglcontextlost', lost)
      canvas.removeEventListener('webglcontextrestored', restore)
      surface?.dispose()
    }
  }
}
