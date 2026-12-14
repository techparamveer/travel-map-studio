from pathlib import Path
p=Path('slow.py')
s=p.read_text().replace("if b<9.76:","if b<9.76:")
s=s.replace('    for j,s in enumerate(journey[1:],1):\n        if b<s.b0-1.34 or b>s.end+1.48:continue','''    # Pinned images stay in the map when the camera moves to the next stop.
    for j,s in enumerate(journey[:-1]):
        if j in [9,10,11]:continue
        if b<s.end+.38 or b>journey[j+1].end+.52:continue
        xy=proj(s.at)
        dim=169 if j else 159
        if not -90<xy[0]<1170 or not 512<xy[1]<1544:continue
        fade=ramp(b,s.end+.54,s.end+1.36)*(1-ramp(b,journey[j+1].end-.55,journey[j+1].end+.32))
        fade*=ramp(proj.cam[2],2950,5360)
        if fade>.01:
            cards[('pinned',j)]=make_card(s.hits[-1][1],xy[0],xy[1]-dim/2-10,dim,alpha=fade)
    for j,s in enumerate(journey[1:],1):
        if b<s.b0-1.34 or b>s.end+1.48:continue''')
s=s.replace("        if tag==","        if tag==")
s=s.replace("        if j==10:alpha*=ramp(b,125.04,125.40)","""        if j==9:alpha*=1-ramp(b,124.77,125.05)
        if j==10:alpha*=ramp(b,125.05,125.42)*(1.-ramp(b,128.55,128.85))
        if j==11:alpha*=ramp(b,128.88,129.14)""")
s=s.replace('    xleft=mix(40,366,merge)\n    xright=mix(1040,714,merge)\n','')
s=s.replace("    text(hud,sc,'my 2026',mix(40,a,merge)", "    text(hud,sc,'my 2026',mix(40,a,merge)")
s=s.replace('    for idx,(tag,c) in enumerate(cards.items()):','    for idx,(tag,c) in enumerate(cards.items()):')
p.write_text(s)
p=Path('globe.metal')
s=p.read_text().replace('    float4 words=hud.read(i);','''    float side=1.-smoothstep(75.,111.,min(abs(xy.x-99.),abs(xy.x-969.)));
    float band=exp(-powr(abs(xy.y-960.)/58.,2.));
    c*=1.-side*band*.38*(1.-smoothstep(74.75,75.7,time));
    float4 words=hud.read(i);''')
p.write_text(s)
