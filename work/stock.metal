// Fixed coordinates simulate the tooth of matte paper under a raking light.
// None of the grain depends on frame number, camera position or exposure.
float pigment(float2 p) {
    uint2 xy=uint2(int2(p)+int2(65536));
    uint h=xy.x*1597334677u + xy.y*3812015801u;
    h=(h^(h>>16u))*0x7feb352du;
    h=(h^(h>>15u))*0x846ca68bu;
    return float(h^(h>>16u))*2.32830643654e-10f-.5;
}
float pulp(float2 p){
    float2 a=floor(p), f=fract(p);
    f=f*f*(3.-2.*f);
    return mix(mix(pigment(a),pigment(a+float2(1,0)),f.x),
               mix(pigment(a+float2(0,1)),pigment(a+1.),f.x),f.y);
}
float stock(float2 uv){
    float2 p=uv+float2(114.,72.);
    float2 u=float2(.869*p.x+.494*p.y,-.494*p.x+.869*p.y);
    float2 v=float2(.351*p.x-.936*p.y,.936*p.x+.351*p.y);
    float fine=pigment(floor(p));
    float mid=pulp(u*.59+19.3);
    float relief=pulp(v*.283)-pulp(v*.283+float2(.52,.37));
    float tooth=pulp(u*.102+126.1)-pulp(u*.102+126.6);
    float wash=pulp(p*.033)+.68*pulp(u*.011+.6);
    float strand=pulp(u*float2(.073,.96)+27.2)+pulp(v*float2(.82,.12)+153.8);
    float fibers=sign(strand)*smoothstep(.47,.89,abs(strand));
    float fleck=sign(fine)*smoothstep(.485,.5,abs(fine));
    return .057*fine+.070*mid+.044*relief+.024*tooth+.023*wash+.043*fibers+.028*fleck;
}
