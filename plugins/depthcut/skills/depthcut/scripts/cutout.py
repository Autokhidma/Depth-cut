"""Object photo -> trimmed transparent PNG.  python cutout.py photo.jpg [more.jpg]  (needs: pip install rembg)
Picks up fine edges with the isnet model (from rembg's GitHub release)."""
import sys, pathlib
from PIL import Image, ImageOps
from rembg import remove, new_session
s = new_session("isnet-general-use")
for f in map(pathlib.Path, sys.argv[1:]):
    im = remove(ImageOps.exif_transpose(Image.open(f)).convert("RGB"), session=s, post_process_mask=True); im = im.crop(im.getbbox())
    im.thumbnail((1400, 1400)); o = f.with_name(f.stem + ".cut.png"); im.save(o); print("->", o, im.size)
