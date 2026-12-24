"""Real 3D object -> transparent turntable, used by the object3d layer (floats, spins, orbits the speaker).
python model3d.py phone.glb --name phone [--tilt 12] [--size 900] [--light studio|warm|rim]     needs a .glb file (self-contained, no Draco compression)"""
import argparse, base64, pathlib
from playwright.sync_api import sync_playwright
p = argparse.ArgumentParser(); p.add_argument("glb"); p.add_argument("--name", required=True); p.add_argument("--work", default="work"); p.add_argument("--tilt", type=float, default=12); p.add_argument("--size", type=int, default=900); p.add_argument("--light", default="studio", choices=["studio", "warm", "rim"]); a = p.parse_args()
V = pathlib.Path(__file__).resolve().parent.parent / "assets/vendor/three"; out = pathlib.Path(a.work) / a.name / "turn"; out.mkdir(parents=True, exist_ok=True)
HTML = """<script type="importmap">{"imports":{"three":"/v/three.module.js","three/addons/":"/v/jsm/"}}</script><script type="module">
import * as THREE from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
window.setup=async(size,tilt,light)=>{const r=new THREE.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});r.setSize(size,size);r.toneMapping=THREE.ACESFilmicToneMapping;r.toneMappingExposure=1.15;const s=new THREE.Scene();s.environment=new THREE.PMREMGenerator(r).fromScene(new RoomEnvironment(),.03).texture;s.environmentIntensity=light==='rim'?.35:.8;
const L=(c,i,x,y,z)=>{const d=new THREE.DirectionalLight(c,i);d.position.set(x,y,z);s.add(d)};L(light==='warm'?0xffd2a0:0xffffff,2.6,3,5,4);L(light==='rim'?0x7fb0ff:0xffffff,light==='rim'?6:1.4,-5,3,-4);
const g=(await new GLTFLoader().loadAsync('/m.glb')).scene,b=new THREE.Box3().setFromObject(g),c=b.getCenter(new THREE.Vector3()),sp=b.getBoundingSphere(new THREE.Sphere());g.position.sub(c);const P=new THREE.Group();P.add(g);P.scale.setScalar(1/sp.radius);s.add(P);const cam=new THREE.PerspectiveCamera(28,1,.1,50),t=tilt*Math.PI/180,D=4.35;cam.position.set(0,Math.sin(t)*D,Math.cos(t)*D);cam.lookAt(0,0,0);
window.shot=k=>{P.rotation.y=k*Math.PI*2;r.render(s,cam);return r.domElement.toDataURL('image/webp',.92)};return true};window.ready=1</script>"""
def serve(r):
    u = r.request.url.split("http://dc.local", 1)[1]
    if u == "/": return r.fulfill(content_type="text/html", body=HTML)
    f = pathlib.Path(a.glb) if u == "/m.glb" else (V / u[3:]).resolve()
    r.fulfill(body=f.read_bytes(), content_type="text/javascript" if f.suffix == ".js" else "model/gltf-binary") if f.is_file() else r.fulfill(status=404)
with sync_playwright() as pw:
    br = pw.chromium.launch(args=["--ignore-gpu-blocklist", "--enable-unsafe-swiftshader"]); pg = br.new_page(); pg.on("pageerror", lambda e: print("error:", e)); pg.route("http://dc.local/**", serve); pg.goto("http://dc.local/"); pg.wait_for_function("window.ready"); pg.evaluate("a=>setup(...a)", [a.size, a.tilt, a.light])
    for i in range(72): (out / f"{i+1:05d}.webp").write_bytes(base64.b64decode(pg.evaluate("k=>shot(k)", i / 72).split(",", 1)[1]))
    br.close()
print("->", out, "(72 angles)")
