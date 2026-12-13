#version 330
in vec2 uv;
in vec3 world;
uniform bool depthOnly;
uniform mat4 light;
uniform sampler2D art;
uniform sampler2D other;
uniform sampler2DShadow shade;
uniform vec3 tint;
uniform int kind;
uniform float time;
uniform bool water;
out vec4 frag;
float shadow(){
    vec3 p=(light*vec4(world,1.)).xyz*.5+.5;
    float total=0.;
    for(int j=0;j<16;j++){
        float a=float(j)*2.4;
        vec2 o=vec2(cos(a),sin(a))*sqrt(float(j))*.00063;
        total+=texture(shade,p+vec3(o,-.00195));
    }
    return total/16.;
}
float grain(vec2 p){
    vec3 v=fract(p.xyx*vec3(.1031,.103,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
}
void main(){
    if(kind==7){
        if(abs(world.x)>5.96||abs(world.z)>2.97)discard;
        float a=max(0.,1.-length(uv*2.-1.));
        frag=vec4(.21,.066,.015,a*a*.52*tint.x);
        return;
    }
    vec4 ink=texture(art,uv);
    if(kind==6 && !gl_FrontFacing)ink=texture(other,vec2(1.-uv.x,uv.y));
    if(ink.a<.48)discard;
    if(depthOnly){frag=vec4(1.);return;}
    vec3 c=tint*ink.rgb/ink.a;
    if(kind==4) c=vec3(.86,.65,.42);
    if(kind==1||kind==6){
        float edge=min(min(uv.x,1.-uv.x)*12.,min(uv.y,1.-uv.y)*6.);
        float spine=abs(uv.x-.5)*12.;
        c=mix(vec3(.98,.90,.75),c,smoothstep(.102,.122,edge));
        c=mix(c,vec3(.84,.58,.29),1.-smoothstep(.003,.016,abs(edge-.056)));
        c*=1.-.23*exp(-11.*spine);
        if(kind==6){
            vec3 n=normalize(cross(dFdx(world),dFdy(world)));
            c*=.80+.23*abs(dot(n,normalize(vec3(-.6,1.,.38))));
        }
    }
    if(water && kind==1 && c.b>c.r*1.16 && c.b>.51){
        float k=sin(uv.y*160.+uv.x*50.+time*4.)+cos(uv.x*151.-uv.y*103.+time*2.)+sin(uv.x*222.+time*3.);
        c+=vec3(.27,.21,.12)*smoothstep(2.35,2.97,k);
    }
    if(kind==2)c*=.91+.068*cos(world.y*190.)*max(0.,1.-fwidth(world.y)*32.)+.018*cos(world.y*171.);
    if(kind==3)c*=.95+.06*cos(uv.y*6.28);
    if(kind!=4){
        c*=mix(vec3(.77,.715,.68),vec3(1.025,1.006,.98),shadow());
        c*=1.-.048*world.x/6.;
        c+=.022*(grain(floor(uv*1400.))-.5);
    }
    frag=vec4(c,1.);
}
