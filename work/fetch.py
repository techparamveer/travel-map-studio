from exclude import BLOCKED, REMOVED_STOP_PHOTOS
import asyncio,io,json,os
from pathlib import Path
from PIL import Image,ImageCms,ImageOps
import pillow_heif
from pymobiledevice3.lockdown import create_using_usbmux
from pymobiledevice3.services.afc import AfcService
pillow_heif.register_heif_opener()
os.chdir(Path(__file__).parent)
keys=json.load(open('art/sizes.json'))
async def fetch():
 async with await create_using_usbmux() as ph:
  async with AfcService(ph) as a:
   for num in [117,118,121]:
    root=f'/DCIM/{num}APPLE'
    files=await a.listdir(root)
    for key in keys:
     k=key if key!='mtn' else '1714'
     if (110 if int(k)>6000 else 120)+int(k[0])!=num:continue
     if k in BLOCKED | REMOVED_STOP_PHOTOS: continue
     fn=[f for f in files if f.startswith('IMG_'+k+'.') and f.upper().endswith(('.HEIC','.JPG','.JPEG'))]
     if not fn:print('missing',k);continue
     if Path('original/'+key+'.jpg').is_file():continue
     b=await a.get_file_contents(root+'/'+fn[0])
     img=ImageOps.exif_transpose(Image.open(io.BytesIO(b)))
     if img.info.get('icc_profile'):img=ImageCms.profileToProfile(img,ImageCms.ImageCmsProfile(io.BytesIO(img.info['icc_profile'])),ImageCms.createProfile('sRGB'),outputMode='RGB')
     keys[key]=img.width/img.height
     img.resize((1280,1280),Image.Resampling.LANCZOS).save('original/'+key+'.jpg',quality=99,subsampling=0)
     print(k,img.size,flush=True)
if __name__=='__main__':
 asyncio.run(fetch())
 Path('original/sizes.json').write_text(json.dumps(keys,indent=2))
