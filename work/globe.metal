#include <metal_stdlib>
using namespace metal;
constexpr sampler lin(coord::normalized,address::clamp_to_edge,filter::linear,mip_filter::linear);
constexpr sampler wrap(coord::normalized,address::repeat,filter::linear,mip_filter::linear);
constant float tau=6.28318530718;
float2 rot(float2 p,float a){float s=sin(a),c=cos(a);return float2(c*p.x-s*p.y,s*p.x+c*p.y);}
float rand2(float2 p){float3 q=fract(float3(p.xyx)*float3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float3 unit(float2 l){return float3(cos(l.y)*cos(l.x),cos(l.y)*sin(l.x),sin(l.y));}
float3x3 basis(float2 l){
    float3 f=unit(l),r=float3(-sin(l.x),cos(l.x),0);
    return float3x3(r,cross(f,r),f);
}
float stars(float2 p,float w,float chance){
    float2 cell=floor(p/w);
    float b=rand2(cell);
    float2 delta=(fract(p/w)-.18-.64*float2(rand2(cell+25.2),rand2(cell+11.7)))*w;
    return smoothstep(chance,1.,b)*exp(-dot(delta,delta)*.46);
}
kernel void globe(texture2d<float> world [[texture(0)]],texture2d<float> eu [[texture(1)]],texture2d<float> us [[texture(2)]],texture2d<float> cl [[texture(3)]],texture2d<float> bath [[texture(4)]],texture2d<float> borders [[texture(5)]],texture2d<float,access::read> routes [[texture(6)]],texture2d<float,access::write> scene [[texture(7)]],texture2d<float,access::write> speed [[texture(8)]],constant float4 *p [[buffer(0)]],uint2 i [[thread_position_in_grid]]){
    float scale=p[3].w;
    bool cinema=p[7].w>.5;
    float orbit=p[7].x;
    float2 xy=(float2(i)+.5)/scale;
    if(p[7].w<1.5 && abs(xy.y-960.)>465.){scene.write(float4(0),i);speed.write(float4(0),i);return;}
    float2 uv=xy/float2(1080,1920);
    float4 eye=p[0];
    float r=eye.z;
    float2 a=rot(xy-eye.xy,-eye.w)*float2(1,-1)/r;
    float d=length(a);
    float z=sqrt(saturate(1-dot(a,a)));
    float3 vx=float3(a,z)/max(1.f,d);
    float3x3 mat=basis(p[1].xy);
    float3 n=mat*vx;
    float3 sun=unit(p[1].zw);
    float sunh=dot(n,sun);
    float lit=smoothstep(-.20,.19,sunh);
    float golden=exp(-powr(abs(sunh)*7.1,2.f));
    float3 rim=mix(float3(.044,.105,.245),float3(.25,.60,1.),lit)+golden*float3(.70,.21,-.10);
    float2 sp=rot(xy-float2(540,960),-.25*eye.w)+p[1].xy*float2(220.,-250.);
    float star=.36*stars(sp,21.,.79)+.78*stars(sp*1.24+218.,58.,.76);
    float3 sky=float3(.007,.014,.033)+float3(.015,.031,.065)*exp(-max(d-1.f,0.f)*2.6)+star*float3(.85,.92,1.);
    float dr=max(d-1.f,0.f);
    sky+=rim*(.58*exp(-dr*190.)+.33*exp(-dr*44.)+.095*exp(-dr*8.5));
    float3 c=sky;
    if(d<=1.002){
        float2 lonlat=float2(atan2(n.y,n.x),asin(clamp(n.z,-1.f,1.f)));
        float2 tc=float2(.5)+lonlat*float2(1,-2)/tau;
        float2 ll=lonlat*(360./tau);
        float lod=log2(max(.1f,1720.f/(r*scale*max(.28f,z))))+.02;
        float4 day=world.sample(lin,tc,level(lod));
        float2 e=(ll-float2(-18,69))/float2(50,-40);
        float2 u=(ll-float2(-90,63))/float2(41,-40);
        float high=smoothstep(1700.,4200.,r);
        if(high>0 && all(e>=0) && all(e<=1)){
            float blend=smoothstep(0.,.064,min(min(e.x,e.y),min(1.-e.x,1.-e.y)));
            day=mix(day,eu.sample(lin,e,level(lod+3.)),high*blend);
        }else if(high>0 && all(u>=0) && all(u<=1)){
            float blend=smoothstep(0.,.055,min(min(u.x,u.y),min(1.-u.x,1.-u.y)));
            day=mix(day,us.sample(lin,u,level(lod+3.)),high*blend);
        }
        float2 b=(ll-float2(-92,73))/float2(128,-53.33333);
        float edge=0;
        if(all(b>=0) && all(b<=1))edge=borders.sample(lin,b,level(max(.8f,lod+2.0f))).r;
        float ocean=1.-smoothstep(.004,.072,day.g-day.b*.50);
        float bas=bath.sample(lin,tc,level(lod)).r;
        float3 sea=mix(float3(.012,.088,.202),float3(.015,.38,.57),smoothstep(.018,.45,bas));
        float3 land=day.rgb*float3(1.27,1.37,1.22)+float3(.027,.038,.048);
        float3 albedo=mix(land,sea,ocean);
        float daylight=smoothstep(-.108,.085,sunh)*(.49+.57*sqrt(saturate(sunh)));
        float3 sunTint=mix(float3(1.27,.665,.395),float3(1.03,1.015,1.),smoothstep(-.01,.32,sunh));
        float3 h=normalize(sun+mat[2]);
        float nh=saturate(dot(h,n));
        float spec=ocean*(.27*powr(nh,105.)+.5*powr(nh,650.));
        float3 dayc=(albedo+spec*float3(.92,.94,1.))*daylight*sunTint;
        float city=saturate((day.a-.115)*1.33);
        float3 night=mix(float3(.017,.035,.079)+day.rgb*.047,float3(.004,.014,.04),ocean);
        night+=float3(.021,.049,.092)*day.g;
        float3 lights=(float3(1.13,.695,.32)*powr(city,.81)+float3(0,.28,.45)*city*city);
        night=night*(1.-.78*daylight)+lights*(1.-smoothstep(-.14,.07,sunh));
        c=night+dayc;
        float near=smoothstep(1050.,4100.,r);
        float2 wtc=tc+float2(.00059*p[3].z,-.00012*p[3].z);
        float cloud=cl.sample(wrap,wtc,level(lod-.48)).r;
        float cloud2=cl.sample(wrap,wtc+float2(.00039,.00047),level(lod-.46)).r;
        float density=smoothstep(.005,.89,cloud)*mix(.865,.11,near);
        float shine=max(0.f,cloud-cloud2)*.55;
        if(cinema){
            // Two cloud decks at different scales and drift rates, self-shaded
            // in the projected direction of sunlight.
            float2 flow=float2(p[3].z*.00087,-.00032*p[3].z);
            float2 wind=float2(cos(p[1].z-lonlat.x),sin(p[1].z-lonlat.x));
            float2 cu=wtc*float2(3.,1.65)+float2(.187,.075)+flow;
            cu.y=.42+.36*sin((cu.y-.42)*2.72);
            float upper=cl.sample(wrap,cu,level(lod+.38)).r;
            float lower=cl.sample(wrap,cu+.0019*wind,level(lod+.40)).r;
            float cirrus=smoothstep(.29,.91,upper);
            float relief=max(0.f,upper-lower);
            float shadow=cl.sample(wrap,wtc+.0011*wind,level(lod+.08)).r;
            c*=1.-(.19*shadow+.105*lower)*lit;
            density=saturate(smoothstep(.015,.84,cloud)*mix(.914,.222,near)
                  +cirrus*mix(.23,.20,near)*(1.-density));
            shine+=.59*max(0.f,cloud-shadow)+.31*relief;
        }
        c*=1.-smoothstep(.22,.93,cloud2)*mix(.31,.065,near);
        float3 clouds=(float3(.047,.068,.12)+float3(.93,.966,1.)*daylight*sunTint)*(1.+shine);
        if(cinema){
            clouds+=golden*float3(.27,.104,.044)*(.44+shine)+float3(.016,.022,.045)*(1.-lit);
            clouds=mix(clouds,clouds*float3(1.,.90,.82),.33*orbit*lit);
        }
        c=mix(c,clouds,density);
        float limb=powr(1.-z,2.65);
        float3 haze=float3(.074,.205,.42)*(.24+.69*lit)*(.34+.9*(1.-z));
        c=c*(1.-.26*limb)+haze*(.88-.49*near)+rim*(.55*limb+.43*exp(-z*10.));
        c+=golden*float3(.172,.048,.018)*(1.-.35*z);
        c+=float3(.68,.77,.78)*edge*(.18+.49*near);
        if(cinema){
            // Blend out the missing polar strip in the satellite mosaic.
            float polar=smoothstep(80.,86.,ll.y);
            float ice=cl.sample(wrap,n.xy*1.16+float2(.38,.42),level(2.)).r;
            float3 polarCap=mix(float3(.068,.12,.235),float3(.85,.91,1.),lit)
                            *(.75+.31*ice)+golden*float3(.25,.118,.065);
            c=mix(c,polarCap,polar);
            // Hold the city lights below the white of the type, everywhere
            // on the close map. No local darkening or shadows around a label.
            float y=dot(c,float3(.2126,.7152,.0722));
            float delta=max(0.f,y-.235);
            float rolled=min(y,.235)+.306*(1.-exp(-delta/.306));
            c*=mix(1.,rolled/max(.0001f,y),near*.97);
        }
        c=mix(c,sky,smoothstep(-1.1,1.1,(d-1.)*r*scale));
    }
    if(cinema && orbit>.001){
        // Grazing sunlight catches the atmosphere as the camera clears Earth.
        float3 localSun=transpose(mat)*sun;
        float2 lightDir=normalize(localSun.xy);
        float2 spot=a-lightDir*1.009;
        float dist=length(spot);
        float graze=orbit*smoothstep(.70,.99,length(localSun.xy));
        float edgeGlow=exp(-abs(d-1.)*30.)*exp(-dist*3.2);
        float scatter=.40*exp(-dist*5.4)+.59*exp(-dist*15.);
        float flare=exp(-abs(spot.y)*165.)*exp(-abs(spot.x)*6.);
        float3 amber=float3(1.,.59,.255);
        c+=graze*(amber*(.43*edgeGlow+scatter)+float3(1.,.9,.67)*(.27*flare+1.5*exp(-dist*64.)));
        c+=float3(.058,.149,.33)*exp(-abs(d-1.)*46.)*orbit;
    }
    float2 vv=(transpose(basis(p[3].xy))*n).xy*float2(1,-1);
    float2 next=p[2].xy+rot(vv*p[2].z,p[2].w);
    float2 velocity=mix(next-xy,(eye.xy-p[2].xy)*-.28,smoothstep(1.,1.025,d));
    velocity*=min(1.f,110.f/max(.001f,length(velocity)));
    float vign=smoothstep(.22,.72,length((uv-.5)*float2(.73,1.06)));
    c*=1.-.36*vign;
    c*=1.-.08*p[4].x;
    if(!cinema)c*=1.-.36*p[4].x*exp(-powr(abs(xy.y-1307.)/74.,2.));
    float4 ink=routes.read(i);
    c=c*(1.-ink.a)+ink.rgb;
    scene.write(float4(c,1),i);
    speed.write(float4(velocity,0,1),i);
}
float sdf(float2 pos,float2 halfsize,float radius){
    float2 q=abs(pos)-halfsize+radius;
    return min(max(q.x,q.y),0.f)+length(max(q,0.f))-radius;
}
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

kernel void finish(texture2d<float> scene [[texture(0)]],texture2d<float,access::read> speed [[texture(1)]],texture2d_array<float> photos [[texture(2)]],texture2d<float,access::read> hud [[texture(3)]],texture2d<float> cloud [[texture(4)]],texture2d<float,access::write> result [[texture(5)]],constant float4 *p [[buffer(0)]],uint2 i [[thread_position_in_grid]]){
    float2 dim=float2(1080,1920);
    float2 xy=(float2(i)+.5)/p[3].w;
    float grain=stock(xy);
    if(p[7].w<1.5 && abs(xy.y-960.)>405.){
        float3 sheet=float3(126.,195.,235.)/255.;
        result.write(float4(sheet+grain*.83*float3(1.,.97,.91),1),i);
        return;
    }
    float2 uv=xy/dim;
    float2 mot=speed.read(i).xy;

    float3 c=0;
    float speedpx=length(mot);
    int taps=clamp(int(speedpx*.89+1.5),1,41);
    float den=0;
    for(int j=0;j<taps;j++){
        float d=(float(j)+.5)/float(taps)-.5;
        float weight=1.-2.6*d*d;
        c+=scene.sample(lin,uv+mot*d/dim,level(0)).rgb*weight;den+=weight;
    }
    c/=den;
    bool cinema=p[7].w>.5;
    float fog=p[5].x;
    float veil=0.;
    float3 sunlight=0.;
    if(fog>.001){
        float travel=p[5].y;
        float2 off=(uv-.5)*float2(.083,.22)*(1.05-.65*travel);
        float2 origin=float2(p[5].z+.135*travel*p[5].w,.38+.06*travel);
        float a=cloud.sample(wrap,off+origin,level(1.1)).r;
        float b=cloud.sample(wrap,off*1.58+origin*1.25+float2(.245,.067),level(1.4)).r;
        float s=smoothstep(.07,.76,1.06*a+.68*b);
        float3 light=mix(float3(.51,.64,.785),float3(.97,.99,1.),s);
        if(cinema){
            // Wind moves the close bank much faster than the distant deck.
            float2 dir=float2(p[5].w,-.24);
            float2 bank=(uv-.5)*float2(.108,.18)*(.87-.37*travel)+
                float2(p[5].z+.16,.315)+.087*dir*travel;
            float dense=cloud.sample(wrap,bank,level(1.43)).r;
            float shade=cloud.sample(wrap,bank+float2(.0022,.0027),level(1.75)).r;
            float high=cloud.sample(wrap,bank*2.75+float2(.16,.35),level(1.25)).r;
            float depth=smoothstep(.12,.93,dense+.28*high);
            float edge=smoothstep(.08,.55,length((uv-.5)*float2(.92,1.9)));
            float blueHour=saturate(1.-dot(c,float3(.21,.72,.07))*2.3);
            float3 slate=mix(float3(.58,.70,.79),float3(.37,.51,.65),blueHour);
            sunlight=mix(slate,float3(1.,.956,.87),saturate(.79*depth+.71*(dense-shade)+.12*s));
            float cover=saturate(.68*depth+.65*s+.12*edge);
            c=mix(c,sunlight,fog*cover*.92);
            veil=fog*depth*mix(.033,.58,edge);
        }else c=mix(c,light*p[6].xyz,fog*(.06+.89*s));
    }
    float film=0.;
    int ns=int(p[4].y);
    for(int j=0;j<ns;j++){
        int id=8+j*4;
        float4 rc=p[id],ctrl=p[id+1],crop=p[id+2],vel=p[id+3];
        float2 center=rc.xy;
        float2 hs=rc.zw;
        float2 pt=rot(xy-center,-ctrl.x);
        float border=0.f;
        float radius=0.;
        float dist=sdf(pt,hs,radius);
        float2 dp=rot(vel.xy,-ctrl.x)+pt*vel.z+float2(-pt.y,pt.x)*vel.w;
        float amount=length(dp);
        if(dist>max(70.f,amount*.55+2))continue;
        if(dist>amount*.51+1.5)continue;
        int reps=clamp(int(amount*.77+.96),1,29);
        float4 out=0;
        float mip=log2(640.*crop.z/(hs.x*p[3].w))-.10;
        for(int k=0;k<reps;k++){
            float2 q=pt+dp*((k+.5)/reps-.5);
            float d=sdf(q,hs,radius);
            float aa=saturate(.5-d*p[3].w);
            float2 source=crop.xy+crop.zw*(.5+.5*q/(hs-border));
            float3 color=photos.sample(lin,source,uint(ctrl.z),level(mip)).rgb;

            out+=float4(color*aa,aa);
        }
        out*=ctrl.y/float(reps);
        c=c*(1.-out.a)+out.rgb;
        film=max(film,out.a);
    }





    float luma=dot(c,float3(.2126,.7152,.0722));
    float printStrength=.32+2.7*luma*(1.-luma);
    c=c*float3(.983,.979,.970)+float3(.013,.012,.012);
    c+=grain*mix(.92,1.14,film)*printStrength;
    if(cinema){
        float3 tone=c*(1.034-.034*c)+float3(-.004,.001,.012)*(1.-luma);
        tone+=float3(.024,.006,-.010)*smoothstep(.38,1.,luma);
        c=mix(c,tone,mix(.96,.29,film));
        c=mix(c,sunlight,veil*film);
    }else{
        float bottom=exp(-powr(abs(xy.y-1306.)/57.,2.));
        c*=1.-.33*p[4].x*bottom;
        float side=1.-smoothstep(68.,122.,min(abs(xy.x-100.),abs(xy.x-966.)));
        float band=exp(-powr(abs(xy.y-960.)/56.,2.));
        c*=1.-side*band*.40;
    }
    float4 words=hud.read(i);
    c=c*(1.-words.a)+words.rgb;
    if(cinema)c=mix(c,float3(.009,.019,.044)+grain*.12,p[7].y);
    result.write(float4(c,1),i);
}
