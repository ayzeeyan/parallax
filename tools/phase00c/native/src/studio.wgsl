struct Lamp { pos: vec4f, color: vec4f, u: vec4f, v: vec4f }
struct Rig {
    vp: mat4x4f,
    camera: vec4f,
    meter: array<vec4f,11>,
    lights: array<Lamp,4>,
}
@group(0) @binding(0) var<uniform> rig: Rig;
struct Surface {
    @builtin(position) clip: vec4f,
    @location(0) p: vec3f,
    @location(1) normal: vec3f,
    @location(2) base: vec4f,
    @location(3) emit: vec4f,
}
@vertex fn vs(@location(0) p:vec4f, @location(1) n:vec4f, @location(2) base:vec4f,
              @location(3) emit:vec4f)->Surface {
    var o:Surface;
    o.p = p.xyz + vec3f(0,0,p.w*rig.camera.w);
    o.clip = rig.vp * vec4f(o.p,1);
    o.clip.z = 0.5*(o.clip.z + o.clip.w);
    o.normal = n.xyz;
    o.base = base;
    o.emit = emit;
    if n.w >= 0 {
        let i = u32(n.w);
        o.emit = vec4f(emit.rgb * rig.meter[i/4u][i%4u],emit.w);
    }
    return o;
}

// Integrate four rectangular emitters with stratified fixed quadrature.
@fragment fn fs(s:Surface)->@location(0) vec4f {
    let pi = 3.14159265;
    let n = normalize(s.normal);
    let v = normalize(rig.camera.xyz-s.p);
    let nv = max(0.001,dot(n,v));
    let a = max(0.07,s.emit.w*s.emit.w);
    let k = (s.emit.w+1)*(s.emit.w+1)*0.125;
    let f0 = mix(vec3f(0.04),s.base.rgb,s.base.w);
    var color = s.base.rgb * vec3f(0.12,0.15,0.18);
    for (var i=0;i<4;i++) {
        let l = rig.lights[i];
        let front = cross(l.u.xyz,l.v.xyz);
        for (var j=0;j<24;j++) {
            let uv = (vec2f(f32(j%4),f32(j/4))+0.5)/vec2f(4,6)-0.5;
            let d = l.pos.xyz + l.u.xyz*l.u.w*uv.x + l.v.xyz*l.v.w*uv.y - s.p;
            let wi = normalize(d);
            let h = normalize(wi+v);
            let nl = saturate(dot(n,wi));
            let nh = saturate(dot(n,h));
            let fresnel = f0+(1-f0)*pow(1-saturate(dot(h,v)),5.0);
            let denom = nh*nh*(a*a-1)+1;
            let distr = a*a/(pi*denom*denom);
            let spec = distr*fresnel/(4*(nv*(1-k)+k)*(nl*(1-k)+k));
            let diffuse = s.base.rgb*(1-fresnel)*(1-s.base.w)/pi;
            color += (spec+diffuse)*nl*l.color.rgb*l.pos.w*saturate(dot(front,wi))/(24*pi*dot(d,d));
        }
    }
    // Contact approximations only, attached to the two known footprints.
    if s.p.y < 0.06 {
        let q = abs(s.p.xz-vec2f(0,rig.camera.w))-vec2f(0.82,0.39);
        color *= 0.16+0.84*smoothstep(0.0,0.49,length(max(q,vec2f(0))));
    }
    if s.p.y < -0.74 {
        let q = abs(s.p.xz)-vec2f(1.58,3.9);
        color *= 0.12+0.88*smoothstep(0.21,1.6,length(max(q,vec2f(0))));
    }
    let x = color+s.emit.rgb;
    return vec4f(saturate(x*(2.51*x+0.03)/(x*(2.43*x+0.59)+0.14)),1);
}
