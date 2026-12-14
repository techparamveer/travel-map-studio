"""Render a local selection, using the original globe, split title and stepped cards."""
import argparse
from datetime import datetime, timedelta
import json
import math
import os
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

# The original renderer changes cwd on import. Resolve CLI paths from the caller.
CALLER = Path.cwd()
from photos import LOCAL, WORK, coordinates, distance, slug
from bounce18 import Bounce18
from cinema import Cinema
from exclude import REMOVED_STOPS
from paper import Cut, bump, mix, mixlight, pockets, ramp, v, wh
from screen import Engine, sizes
from timeline import Visit, sun


class Selection(Bounce18):
    full_bleed = False

    def __init__(self, rows, hold=1.1):
        if not 1 <= len(rows) <= 60 or not .85 <= hold <= 10:
            raise ValueError('Choose 1–60 photos and a hold of 0.85–10 seconds.')
        self.pic, self.places, self.sites, self.lights = [], [], [], []
        self.f, self.departures, self.steps = [], {}, []
        self.left_title = 'my ' + str(datetime.fromisoformat(rows[0]['date']).year)
        frame = 25
        for i, item in enumerate(rows):
            key = item['id']
            label = item['place'].strip().lower()
            if not re.fullmatch('[0-9a-f]{12}', key) or key in self.pic:
                raise ValueError('Invalid or repeated photo ID.')
            if not label or len(label)>40 or label.split(',')[0].strip() in REMOVED_STOPS:
                raise ValueError('Check place labels.')
            lat, lon = coordinates(item['gps'])
            aspect = float(item['aspect'])
            if not math.isfinite(aspect) or aspect <= 0:
                raise ValueError('Invalid aspect ratio.')
            sizes[key] = aspect
            pockets[key] = ((.78,.2),(.2,.76),(.2,.2),(.78,.76))[i%4]
            self.pic.append(key)
            # When the phone provides only wall time, estimate solar time by longitude.
            local = datetime.fromisoformat(item['date'])
            self.lights.append(v(sun(local - timedelta(hours=lon/15))))
            km = distance((lat,lon), self.places[-1].xy[::-1]) if i else 0
            if not i or label != self.places[-1].name or km > 20:
                self.places.append(Visit(label, '', (key,), (lon,lat)))
                if i:
                    self.departures[i] = frame
                    frame += round(self.fps * (1.05+min(1.25, km/4200)))
            self.sites.append(len(self.places)-1)
            self.f.append(frame)
            self.steps.append([frame+d for d in (0,2,4,6,8,10)])
            frame += round(hold*self.fps)
        self.outro = frame/self.fps
        self.N = frame + 66
        self.end = self.N+10
        self.length = self.N/self.fps

    def phase(self, t):
        return (t-self.outro)*2

    def effects(self, t):
        return Cinema.effects(self, t)

    def rig(self, t):
        n = t*self.fps
        j = self.idx(n)
        lon, lat = self.places[self.sites[j]].xy
        light = self.lights[j]
        fog = (0.,0.,0.,1.)
        zoom = 10500.
        flight = self.flight(n)
        if flight:
            k, u = flight
            dest = self.places[self.sites[k]]
            km = distance((lat,lon),dest.xy[::-1])
            p = ramp(u,.12,.88)
            lon += ((dest.xy[0]-lon+180)%360-180)*p
            lat = mix(lat, dest.xy[1], p)
            altitude = max(580., 4600/(1+km/350))
            rise = ramp(u,0.,.46)-ramp(u,.54,1.)
            zoom = math.exp(mix(math.log(zoom),math.log(altitude),rise))
            light = mixlight(light,self.lights[k],p)
            fog = (.72*bump(u,.04,.96),u,.48,(-1.)**k)
        elif j and j not in self.departures:
            light = mixlight(self.lights[j-1],light,ramp(n-self.f[j],0.,6.))
        if j==0 and n<self.f[0]:
            zoom = math.exp(mix(math.log(690.),math.log(zoom),ramp(n,0.,self.f[0])))
        if t >= self.outro:
            pull = ramp(self.phase(t),0.,4.9)
            zoom = math.exp(mix(math.log(zoom),math.log(394.),pull))
            lon -= 12*pull
            lat *= 1-.29*pull
            light = mixlight(light,v([math.radians(lon-21),math.radians(lat*.4)]),pull)
            fog = (.64*bump(pull,0.,1.),pull,.38,1.)
        cam = v([540.,960.,zoom,0.,math.radians(lon),math.radians(lat)])
        return cam, light, fog, 1.

    def pictures(self,t,proj,width):
        if t < self.outro:
            return super().pictures(t,proj,width)
        phase = self.phase(t)
        cards = Cut.pictures(self,t,proj,width*(1.-.78*ramp(phase,0.,2.)))
        for c in cards.values():
            c.alpha *= 1.-ramp(phase,.45,2.25)
        return cards


def export(folder, audio, hold):
    movie = Selection(json.loads((folder/'project.json').read_text()), hold)
    engine = Engine(976/1080, photo_keys=movie.pic, photo_dir=folder)
    top = (engine.h-720)//2
    dest = folder/'travel-map.mp4'
    with TemporaryDirectory(dir=folder) as tmp:
        output = Path(tmp)/dest.name
        args = ['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pixel_format','rgba',
                '-video_size','976x720','-framerate',str(movie.fps),'-i','pipe:0',
                '-stream_loop','-1','-i',audio,'-t',str(movie.length),'-map','0:v','-map','1:a:0',
                '-map_metadata','-1','-map_chapters','-1','-c:v','libx264','-preset','fast',
                '-pix_fmt','yuv420p','-crf','16','-c:a','aac','-b:a','192k',
                '-af',f'afade=t=out:st={movie.length-.6}:d=0.6','-movflags','+faststart',output]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
            for n in range(movie.N):
                frame = movie.render(engine,n)
                encoder.stdin.write(memoryview(frame[top:top+720]))
            encoder.stdin.close()
            if encoder.wait():
                raise RuntimeError('FFmpeg encoding failed.')
        output.replace(dest)
    print(dest)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=slug)
    parser.add_argument('--audio', type=Path, default=WORK/'audio/Avalon.m4a')
    parser.add_argument('--hold', type=float, default=1.1, help='Seconds per card, excluding flights')
    args = parser.parse_args()
    export(LOCAL/'projects'/args.project, (CALLER / args.audio.expanduser()).resolve(strict=True), args.hold)
