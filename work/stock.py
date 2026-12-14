from pathlib import Path
import os
os.chdir(Path(__file__).parent)
src=Path('globe.metal')
g=src.read_text()
if '// Fixed coordinates' in g:
 g=g[:g.index('// Fixed coordinates')]+g[g.index('kernel void finish'):]
g=g.replace('kernel void finish',Path('stock.metal').read_text()+'\nkernel void finish')
start=g.index('    float phase=',g.index('kernel void finish')) if '    float phase=' in g else g.index('    float grain=stock(')
g=g[:start]+'''    float grain=stock(xy);
    if(abs(xy.y-960.)>405.){
        float3 sheet=float3(126.,195.,235.)/255.;
        result.write(float4(sheet+grain*.83*float3(1.,.97,.91),1),i);
        return;
    }
'''+g[g.index('    float2 uv=xy/dim;',start):]
start=g.index('    float luma=',g.index('kernel void finish'))
g=g[:start]+'''    float luma=dot(c,float3(.2126,.7152,.0722));
    float printStrength=.32+2.7*luma*(1.-luma);
    c=c*float3(.983,.979,.970)+float3(.013,.012,.012);
    c+=grain*mix(.92,1.14,film)*printStrength;
    float bottom=exp(-powr(abs(xy.y-1306.)/57.,2.));
    c*=1.-.33*p[4].x*bottom;
    float side=1.-smoothstep(68.,122.,min(abs(xy.x-100.),abs(xy.x-966.)));
    float band=exp(-powr(abs(xy.y-960.)/56.,2.));
    c*=1.-side*band*.40;
    float4 words=hud.read(i);
    c=c*(1.-words.a)+words.rgb;
    result.write(float4(c,1),i);
}
'''
src.write_text(g)
