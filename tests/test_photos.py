import asyncio
from contextlib import asynccontextmanager, redirect_stdout
from datetime import date, datetime
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PIL import Image
import pillow_heif

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'work'))
import photos
from bounce18 import Bounce18
from remix import Selection


def args(**kwargs):
    defaults = dict(demo=False, iphone=False, folder=None, tags=False, after=None, before=None,
                    near=None, radius_km=25, limit=100, query='')
    return SimpleNamespace(**{**defaults, **kwargs})


def picture(color, format='JPEG'):
    stream = io.BytesIO()
    Image.new('RGB',(80,60),color).save(stream,format)
    return stream.getvalue()


class PhotoSearch(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.library = self.root/'index'

    def test_exclusions(self):
        for key in photos.EXCLUDED:
            for prefix in ('','IMG_','IMG_E'):
                self.assertFalse(photos.eligible(prefix+key+'.HEIC'))
        self.assertFalse(photos.eligible('IMG_7894-edited.jpg'))
        self.assertTrue(photos.eligible('IMG_78940.heic'))
        self.assertFalse(photos.eligible('IMG_4567.MOV'))

    async def test_approved_demo_and_machine_search(self):
        rows = await photos.scan(args(demo=True), self.library)
        movie = Bounce18(False)
        self.assertEqual([Path(p['name']).stem for p in rows],movie.pic)
        self.assertEqual(30,len(rows))
        hits=list(photos.search(rows, args(query='amsterdam',near=[52.37,4.90],radius_km=5,
                                           after=date(2026,8,1),before=date(2026,8,31))))
        self.assertEqual(len(hits),5)
        hits[0]['tags'] = ['bridge','water']
        self.assertEqual([hits[0]], list(photos.search(hits, args(query='AmStErDam bridge'))))
        output = io.StringIO()
        with redirect_stdout(output):
            photos.gallery(self.library,hits)
        self.assertEqual(len(json.loads(output.getvalue())['sheets']),1)
        self.assertNotIn(str(ROOT),output.getvalue().split('"photos":')[-1])
        self.assertNotIn(str(ROOT),(self.library/'index.html').read_text())

    async def test_camera_roll_is_read_only(self):
        files={'IMG_1001.HEIC':picture('red','HEIF'),'IMG_1002.JPG':picture('green')}
        class Camera:
            reads=[]
            async def listdir(self,path):
                if path == '/DCIM':
                    return ['100APPLE', 'not-an-album']
                return [*files, 'IMG_7300.JPG','IMG_7894.HEIC','IMG_2000.MOV','../no.jpg']
            async def stat(self,path):
                return {'st_birthtime':datetime(2026,7,14)}
            async def get_file_contents(self,path):
                self.reads.append(path)
                return files[Path(path).name]
        camera=Camera()
        @asynccontextmanager
        async def simulated(expected=None):
            if expected:
                self.assertEqual('same-device',expected)
            yield camera,'same-device'
        with patch.object(photos,'phone',simulated):
            rows=await photos.scan(args(iphone=True),self.library)
            self.assertEqual(len(camera.reads),2)
            self.assertEqual(len(rows),2)
            catalog=json.loads((self.library/'catalog.json').read_text())
            picks=[{'id':x['id'],'place':'paris','gps':[48.86,2.35]} for x in reversed(rows)]
            dest=self.root/'selected'
            await photos.choose(catalog,picks,dest)
            items=json.loads((dest/'project.json').read_text())
            self.assertEqual([x['id'] for x in items],[x['id'] for x in picks])
            self.assertEqual(len(camera.reads),4)
            self.assertEqual(len(list(dest.glob('*.jpg'))),2)
            self.assertNotIn('/DCIM/',(dest/'project.json').read_text())
            with Image.open(dest/(picks[0]['id']+'.jpg')) as im:
                self.assertEqual(im.size,(1280,1280))
                self.assertFalse(im.getexif())
            selected=Selection(items)
            self.assertEqual(len(selected.places),1)
            self.assertFalse(selected.departures)
            with self.assertRaises(ValueError):
                await photos.choose(catalog,picks,dest)

    async def test_change_between_scan_and_import(self):
        folder=self.root/'roll'
        folder.mkdir()
        for name in ['IMG_7894.JPG','IMG_0123.jpg','IMG_0124.jpg']:
            (folder/name).write_bytes(picture('blue'))
        rows=await photos.scan(args(folder=folder),self.library)
        self.assertEqual(len(rows),1)
        item=rows[0]
        pick={'id':item['id'],'place':'London','gps':[51.5,-.13]}
        info=json.loads((self.library/'catalog.json').read_text())
        for invalid in [[], [pick,pick], ['unknown'], [item['id']], [{**pick,'gps':[100,1]}],
                        [{**pick,'place':'Macharen, Netherlands'}]]:
            with self.assertRaises(ValueError):
                photos.selected(info,invalid)
        Path(item['path']).write_bytes(picture('red'))
        with self.assertRaisesRegex(ValueError,'Source changed'):
            await photos.choose(info,[pick],self.root/'new')
        self.assertFalse((self.root/'new').exists())

    def test_geo_and_exif(self):
        class Exif:
            def get_ifd(self,key):
                return {1:'N',2:(51,30,0),3:'W',4:(0,6,0)}
        self.assertEqual(photos.gps(Exif()),[51.5,-.1])
        self.assertEqual(photos.locate((48.86,2.35)),'france')
        self.assertEqual(photos.locate((52.37,4.9)),'amsterdam, netherlands')
        self.assertLess(photos.distance([0,179.99],[0,-179.99]),3)


if __name__ == '__main__':
    unittest.main()
