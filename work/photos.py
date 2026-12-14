"""Read-only iPhone and local photo search. All derived files stay in .local."""
import argparse
import asyncio
from contextlib import asynccontextmanager
from datetime import date, datetime
from functools import cache
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageCms, ImageDraw, ImageOps
import pillow_heif

from exclude import BLOCKED, REMOVED_STOP_PHOTOS, REMOVED_STOPS
from timeline import journey, sizes, _TRIPS, _TIME_SOURCE

pillow_heif.register_heif_opener()
WORK = Path(__file__).resolve().parent
ROOT = WORK.parent
LOCAL = ROOT / '.local'
EXCLUDED = BLOCKED | REMOVED_STOP_PHOTOS
DEMO = {key: place for place in journey for key in place.photos if key not in EXCLUDED}
FORMATS = {'.jpg', '.jpeg', '.heic', '.heif', '.png'}


def eligible(path):
    p = Path(path)
    stem = p.stem.lower()
    stem = re.sub(r'^img[_-]e?', '', stem)
    return (p.suffix.lower() in FORMATS and not p.name.startswith('.')
            and not any(re.match(re.escape(key) + r'(?:$|[^0-9])', stem) for key in EXCLUDED))


def distance(a, b):
    lat, lon = map(math.radians, a)
    y, x = map(math.radians, b)
    h = math.sin((lat-y)/2)**2 + math.cos(lat)*math.cos(y)*math.sin((lon-x)/2)**2
    return 12742 * math.asin(min(1., math.sqrt(h)))


def coordinates(value):
    try:
        lat, lon = map(float, value.split(',') if isinstance(value, str) else value)
        if -90 <= lat <= 90 and -180 <= lon <= 180:
            return [lat, lon]
    except (ValueError, TypeError):
        pass
    raise ValueError('Use latitude,longitude in decimal degrees.')


def gps(exif):
    def decimal(parts, ref):
        deg, minute, sec = map(float, parts)
        return (deg + minute/60 + sec/3600) * (-1 if ref in ('S','W',b'S',b'W') else 1)
    try:
        g = exif.get_ifd(34853)
        return coordinates([decimal(g[2], g[1]), decimal(g[4], g[3])])
    except (KeyError, ValueError, TypeError, ZeroDivisionError, AttributeError):
        return None


@cache
def countries():
    import shapefile
    import numpy as np
    with shapefile.Reader(str(WORK / 'maps/ne_10m_admin_0_countries.shp')) as reader:
        result = []
        for rec in reader.iterShapeRecords():
            shape = rec.shape
            parts = list(shape.parts) + [len(shape.points)]
            points = np.array(shape.points, dtype='float32')
            result.append((shape.bbox, rec.record.NAME, [points[a:b] for a,b in zip(parts,parts[1:])]))
        return result


def locate(point):
    if not point:
        return ''
    import cv2
    lat, lon = point
    for x in journey:
        if x.name not in REMOVED_STOPS and distance(point, x.xy[::-1]) <= 10:
            return x.caption
    for (west, south, east, north), name, rings in countries():
        if west <= lon <= east and south <= lat <= north:
            if sum(cv2.pointPolygonTest(r, (lon, lat), False) >= 0 for r in rings) % 2:
                return name.lower()
    return ''


def decode(data):
    image = Image.open(io.BytesIO(data))
    info = image.getexif()
    stamp = info.get_ifd(34665).get(36867) or info.get(306)
    point = gps(info)
    image = ImageOps.exif_transpose(image)
    if profile := image.info.get('icc_profile'):
        try:
            image = ImageCms.profileToProfile(image, ImageCms.ImageCmsProfile(io.BytesIO(profile)),
                                               ImageCms.createProfile('sRGB'), outputMode='RGB')
        except ImageCms.PyCMSError:
            pass
    image = image.convert('RGB')
    image.info.clear()
    return image, str(stamp or '')[:19].replace(':','-',2), point


@asynccontextmanager
async def phone(expected=None):
    from pymobiledevice3 import usbmux
    from pymobiledevice3.lockdown import create_using_usbmux
    from pymobiledevice3.services.afc import AfcService
    connected = [d for d in await usbmux.list_devices() if d.connection_type == 'USB']
    if len(connected) != 1:
        raise ValueError('Connect exactly one unlocked, trusted iPhone by USB, then retry.')
    serial = connected[0].serial
    fingerprint = hashlib.sha256(serial.encode()).hexdigest()[:16]
    if expected and fingerprint != expected:
        raise ValueError('Reconnect the same phone used for this library.')
    async with await create_using_usbmux(serial=serial, connection_type='USB', pair_timeout=15) as paired:
        async with AfcService(paired) as afc:
            yield afc, fingerprint


async def camera_roll(afc):
    for directory in sorted(await afc.listdir('/DCIM'), reverse=True):
        if not re.fullmatch(r'\d{3}[A-Za-z0-9_]{1,8}', directory):
            continue
        parent = '/DCIM/' + directory
        for name in sorted(await afc.listdir(parent), reverse=True):
            if Path(name).name == name and eligible(name):
                yield parent + '/' + name


async def sources(args, meta):
    if args.iphone:
        async with phone() as (afc, fingerprint):
            meta.update(source='iphone', device=fingerprint)
            async for path in camera_roll(afc):
                try:
                    stat = await afc.stat(path)
                    yield path, stat['st_birthtime'], afc.get_file_contents
                except Exception as exc:
                    print('Skipped', Path(path).name, type(exc).__name__, file=sys.stderr)
    else:
        async def read(path):
            return Path(path).read_bytes()
        if args.demo:
            meta.update(source='demo')
            paths = [WORK / 'original' / (key+'.jpg') for key in DEMO]
        else:
            directory = args.folder.resolve(strict=True)
            if not directory.is_dir():
                raise ValueError('Select a photo directory.')
            meta.update(source='folder', root=str(directory))
            paths = sorted((p for p in directory.rglob('*') if eligible(p) and p.is_file()
                            and not p.is_symlink() and LOCAL not in p.parents), reverse=True)
        for path in paths:
            yield str(path), datetime.fromtimestamp(path.stat().st_mtime), read


def in_range(day, args):
    return (not args.after or args.after <= day) and (not args.before or day <= args.before)


def save_json(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    temp.replace(path)


def classify(folder, rows):
    tool = LOCAL / 'bin/classify'
    src = ROOT / 'tools/classify.swift'
    if not tool.exists() or tool.stat().st_mtime < src.stat().st_mtime:
        tool.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['xcrun', 'swiftc', '-O', src, '-o', tool], check=True)
    inputs = ''.join(str(folder / p['preview'])+'\n' for p in rows)
    output = subprocess.run([tool], input=inputs, text=True, capture_output=True, check=True)
    if output.stderr:
        print(output.stderr, file=sys.stderr)
    for item, tags in zip(rows, output.stdout.splitlines(), strict=True):
        item['tags'] = tags.split('\t') if tags else []


async def scan(args, folder):
    catalog = {'photos': []}
    (folder / 'thumbs').mkdir(parents=True, exist_ok=True)
    found = set()
    async for path, fallback, read in sources(args, catalog):
        try:
            data = await read(path)
            digest = hashlib.sha256(data).hexdigest()
            if digest in found:
                continue
            image, stamp, point = decode(data)
            key = Path(path).stem
            if args.demo:
                place = DEMO[key].caption
                point = list(DEMO[key].xy[::-1])
                stamp = _TRIPS[_TIME_SOURCE.get(key, key)]['localtime']
                ratio = sizes[key]
            else:
                ratio = image.width/image.height
                place = locate(point)
            try:
                taken = datetime.fromisoformat(stamp)
            except ValueError:
                taken = fallback
            if not in_range(taken.date(), args):
                continue
            uid = digest[:12]
            preview = 'thumbs/'+uid+'.jpg'
            image.resize((round(440*min(1,ratio)), round(440*min(1,1/ratio))),
                         Image.Resampling.LANCZOS).save(folder / preview, quality=87)
            catalog['photos'].append(dict(id=uid, sha256=digest, path=path, name=Path(path).name,
                date=taken.isoformat(timespec='seconds'), place=place, gps=point, aspect=ratio,
                preview=preview, tags=[]))
            found.add(digest)
            if args.limit and len(found) >= args.limit:
                break
        except (OSError, ValueError, KeyError, TypeError, SyntaxError) as exc:
            print('Skipped', Path(path).name, type(exc).__name__, file=sys.stderr)
    if not found:
        raise ValueError('No matching photos. The previous library has been left intact.')
    rows = catalog['photos']
    if args.tags:
        classify(folder, rows)
    save_json(folder / 'catalog.json', catalog)
    return rows


def search(rows, args):
    for row in rows:
        words = ' '.join([row['id'], row['name'], row['place'], row['date'], *row['tags']]).casefold()
        if not all(term in words for term in args.query.casefold().split()):
            continue
        if not in_range(date.fromisoformat(row['date'][:10]), args):
            continue
        if args.near and (not row['gps'] or distance(args.near, row['gps']) > args.radius_km):
            continue
        yield row


def gallery(folder, rows):
    public = [{k:v for k,v in row.items() if k not in ('path','sha256')} for row in rows]
    html = (WORK / 'picker.html').read_text()
    payload = json.dumps(public, ensure_ascii=False).replace('<', r'\u003c')
    (folder / 'index.html').write_text(html.replace('/*CATALOG*/[]', payload))
    for start in range(0, len(rows), 24):
        part = rows[start:start+24]
        sheet = Image.new('RGB', (1000, 215*math.ceil(len(part)/4)), '#121719')
        draw = ImageDraw.Draw(sheet)
        for i, item in enumerate(part):
            x,y = (i%4)*250,(i//4)*215
            with Image.open(folder / item['preview']) as image:
                image.thumbnail((238,167))
                sheet.paste(image, (x+(250-image.width)//2, y+5+(167-image.height)//2))
            draw.text((x+9,y+174),item['id']+'   '+item['date'][:10],fill='white',font_size=14)
            draw.text((x+9,y+193),item['place'][:31],fill='#bcd7ce',font_size=13)
        sheet.save(folder / f'sheet-{start//24+1}.jpg', quality=90)
    print(json.dumps(dict(picker=str(folder/'index.html'), count=len(rows),
                          sheets=[str(folder/f'sheet-{i+1}.jpg') for i in range(math.ceil(len(rows)/24))],
                          photos=public), ensure_ascii=False))


def selected(catalog, picks):
    index = {p['id']:p for p in catalog['photos']}
    result = []
    seen = set()
    if not isinstance(picks, list) or not 1 <= len(picks) <= 60:
        raise ValueError('Select between 1 and 60 photos for a single edit.')
    for pick in picks:
        key = pick.get('id') if isinstance(pick, dict) else pick
        if not isinstance(key, str) or key not in index or key in seen:
            raise ValueError('Unknown or duplicate photo ID. Check the selected library.')
        item = index[key].copy()
        if not eligible(item['path']) or not eligible(item['name']):
            raise ValueError('Excluded photo.')
        if isinstance(pick, dict):
            item['place'] = str(pick.get('place', item['place'])).strip()
            item['gps'] = pick.get('gps', item['gps'])
        label = item['place']
        if not label or len(label)>40 or label.split(',')[0].strip().casefold() in REMOVED_STOPS:
            raise ValueError(f'Give {key} an allowed place name of 1–40 characters.')
        if not item['gps']:
            raise ValueError(f'Add GPS coordinates for {key} in the picker.')
        item['gps'] = coordinates(item['gps'])
        seen.add(key)
        result.append(item)
    return result


@asynccontextmanager
async def reader(catalog):
    if catalog['source'] == 'iphone':
        async with phone(catalog['device']) as (afc, _):
            async def read(path):
                if not path.startswith('/DCIM/') or '..' in Path(path).parts:
                    raise ValueError('Invalid camera roll path.')
                return await afc.get_file_contents(path)
            yield read
    else:
        base = WORK/'original' if catalog['source']=='demo' else Path(catalog['root'])
        async def read(path):
            source = Path(path).resolve(strict=True)
            if not source.is_relative_to(base):
                raise ValueError('Invalid source folder.')
            return source.read_bytes()
        yield read


async def choose(catalog, picks, dest):
    rows = selected(catalog, picks)
    if dest.exists():
        raise ValueError('Project already exists. Pick another --project name.')
    dest.parent.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=dest.parent) as tmp:
        staged = Path(tmp)
        async with reader(catalog) as read:
            for item in rows:
                data = await read(item['path'])
                if hashlib.sha256(data).hexdigest() != item['sha256']:
                    raise ValueError('Source changed. Scan again and review the new previews.')
                image, _, _ = decode(data)
                image.resize((1280,1280), Image.Resampling.LANCZOS).save(
                    staged/(item['id']+'.jpg'), quality=98, subsampling=0)
        save_json(staged/'project.json', [{k:p[k] for k in ('id','place','gps','date','aspect')} for p in rows])
        staged.rename(dest)
    print(dest/'project.json')


def slug(name):
    if not re.fullmatch('[A-Za-z0-9_-]{1,64}', name):
        raise ValueError('Use letters, digits, hyphens or underscores.')
    return name


async def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--library', type=slug, default='phone')
    sub = parser.add_subparsers(dest='action', required=True)
    scan_cmd = sub.add_parser('scan')
    src = scan_cmd.add_mutually_exclusive_group(required=True)
    src.add_argument('--iphone', action='store_true')
    src.add_argument('--folder', type=Path)
    src.add_argument('--demo', action='store_true')
    scan_cmd.add_argument('--tags', action='store_true', help='Classify thumbnails with Apple Vision')
    scan_cmd.add_argument('--limit', type=int, default=100, help='Maximum matches, 0 for all')
    find = sub.add_parser('search')
    for cmd in (scan_cmd, find):
        cmd.add_argument('--after', type=date.fromisoformat)
        cmd.add_argument('--before', type=date.fromisoformat)
    find.add_argument('query', nargs='?', default='')
    find.add_argument('--near', type=coordinates, metavar='LAT,LON')
    find.add_argument('--radius-km', type=float, default=25.)
    pick = sub.add_parser('choose')
    pick.add_argument('ids', nargs='*')
    pick.add_argument('--file', type=Path)
    pick.add_argument('--project', type=slug, required=True)
    args = parser.parse_args()
    folder = LOCAL/'photos'/args.library
    if args.action == 'scan':
        if args.limit < 0:
            parser.error('--limit must be positive or zero')
        rows = await scan(args, folder)
    else:
        catalog = json.loads((folder/'catalog.json').read_text())
        if args.action == 'choose':
            if bool(args.ids) == bool(args.file):
                parser.error('Pass photo IDs in order or one --file.')
            picks = json.loads(args.file.read_text()) if args.file else args.ids
            return await choose(catalog, picks, LOCAL/'projects'/args.project)
        rows = list(search(catalog['photos'], args))
    gallery(folder, rows)


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
