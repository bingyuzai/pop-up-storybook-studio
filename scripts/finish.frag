#version 330
in vec2 uv;
uniform sampler2D scene;
uniform sampler2D depths;
uniform float focus,blur,time;
out vec4 frag;
float hash(float n){return fract(sin(n*5.347)*4537.475);}
vec3 backdrop(vec2 p){
    vec3 col=mix(vec3(.91,.79,.59),vec3(.15,.46,.46),smoothstep(.03,1.17,p.y));
    col+=vec3(.34,.235,.115)*exp(-3.7*length(p-vec2(.20,.81)));
    float pool=length(vec2(max(0.,abs(p.x-.50)-.30), (p.y-.188)*1.3));
    col-=vec3(.34,.34,.31)*exp(-8.*pool);
    for(int j=0;j<22;j++){
        float i=float(j);
        vec2 q=vec2(hash(i+7.),hash(i+31.))+.018*vec2(sin(time*.35+i),cos(time*.47+i));
        float d=length((p-q)*vec2(1.777,1.));
        float r=.014+.066*hash(i+45.);
        col+=vec3(1.,.84,.48)*(.055+.10*hash(i+92.))*(1.-smoothstep(.64*r,1.36*r,d));
    }
    return col;
}
vec4 sampleAt(vec2 p){
    float d=texture(depths,p).r;
    float z=.1002/(1.002-d);
    return vec4(texture(scene,p).rgb,z);
}
void main(){
    vec4 base=sampleAt(uv);
    vec3 c=base.rgb;
    float rad=min(.016,blur*abs(1.-focus/base.a));
    if(base.a>49.) c=backdrop(uv);
    else if(rad>.00045){
        float sum=1.;
        for(int j=1;j<33;j++){
            float i=float(j);
            vec2 p=uv+vec2(.5625*cos(i*2.4),sin(i*2.4))*sqrt(i/32.)*rad;
            vec4 v=sampleAt(clamp(p,.001,.999));
            float m=step(base.a-.48,v.a)*step(v.a,49.);
            c+=v.rgb*m; sum+=m;
        }
        c/=sum;
    }
    c=mix(c,vec3(1.,.87,.67),.038*max(0.,1.-uv.x-uv.y*.12));
    c=(c-.5)*1.042+.5;
    c*=1.035-.32*dot(uv-.5,uv-.5);
    frag=vec4(c,1.);
}
