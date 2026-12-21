from penguin12 import *
import penguin4 as original
from matplotlib.colors import to_rgb
from trimesh.visual.material import PBRMaterial
from trimesh.visual import TextureVisuals
from PIL import Image,ImageFilter,ImageDraw
OUT=Path('Winter-Penguin-v12')

def roll(cs,h,r):
    # Convex profiles with a flat base and tangential quarter-round shoulder
    return m.Manifold.batch_hull([solid(cs,.025)]+[solid(cs.offset(-r*(1-np.cos(a))),.025,h-.025-r+r*np.sin(a)) for a in np.linspace(0,np.pi/2,13)])
def bean(rx,ry,h,x,y):
    return m.Manifold.sphere(1,64).scale((rx,ry,h-.4)).trim_by_plane((0,0,1),0).translate((x,y,.4)) + solid(E(rx,ry,x,y,64),.4)
def pair(fn): return munion(fn(s) for s in [-1,1])
navy='#273448'; ice='#fff9ee'; peach='#ff8a32'; rose='#ff91ad'
mask=pair(lambda i:roll(E(16,14,14*i,35),3.2,3.15))
clear=holes.offset(.5,m.JoinType.Round)
belly=(roll(R(84,48,10,0,-6),2,1.95)+roll(E(35,18,0,-20),2,1.95))-solid(clear+window.offset(.65,m.JoinType.Round)+bolt_holes.offset(2.5),4)
beakCS=m.CrossSection([[(-8,0),(0,-7),(8,0),(0,2)]]).offset(1)
beak=(roll(beakCS,1.1,1.05)+bean(4.9,2.75,4.5,0,-1.25)).hull()
def arc(i):
    pts=[(i*16+u,39.1-2.35*(u/4.2)**2) for u in np.linspace(-4.2,4.2,15)]
    pieces=[roll(circ(x,y,1.24,24),1.65,1.04) for x,y in pts]
    return munion((s+t).hull() for s,t in zip(pieces,pieces[1:]))
eyes=pair(arc)
cheeks=pair(lambda i:bean(4.4,2.2,1.35,i*25,31))
mask-=solid((cheeks.slice(.1)+beakCS.translate((0,33))+eyes.slice(.1)).offset(.14),2,2.8)
def clip(side):
    prof=m.CrossSection([[(3.6,0),(4.5,0),(4.98,.75),(4.98,1.04),(4.5,1.4),(4.5,5.7),(3.6,5.7)]])
    hook=solid(prof,2.8).rotate((90,0,0)).translate((0,1.4,0))
    return hook if side>0 else hook.mirror((1,0,0))
mask-=solid(slots,8,-.1)
beak=beak.translate((0,0,5.4))+pair(clip)
plain=beak ^ solid(rect(-12,-12,12,12),6,5.4)
(lambda *a,**k:None)('Optional-glue-beak',plain.translate((0,0,-5.4)))
mask-=solid(mask_keys,1.3,-.1)
belly-=solid(belly_keys,1.2,-.1)
toe=R(26,12.8,6.35,0,0,24)
cap=m.Manifold.batch_hull([solid(toe.offset(-inset),.04,z) for inset,z in [(3,-12),(1,-10),(0,-8),(0,-1.6),(.6,-.6),(1.6,-.04)]])
def push_foot(lip):
    arm=across([(3.5,-.4),(6.15,-.4),(5.75,1.1),(5.75,10.7),(lip,11.7),(lip,12.1),(5.28,13.8),(4.1,13.8),(4.1,1.1)],6)
    return cap+arm+arm.mirror((1,0,0))
foot=push_foot(6.38)
boots=pair(lambda i:from_front(foot,i))
(lambda *a,**k:None)('Test-foot-and-socket',foot.translate((0,0,12))+test_block.translate((0,19,0)),2)
def flex_tabs(p):
    q=p.copy()
    q[:,0]-=np.sign(p[:,0])*.49*np.clip((p[:,2]-.5)/11.2,0,1)**1.6
    return q
probe=from_front(foot.refine_to_length(.75).warp_batch(flex_tabs),1)
block=test_block.translate((15.7,-46.6,Z_OUT-16.6))
for gap in np.linspace(0,14,71):
    assert (probe.translate((0,0,gap))^block).volume()<1e-5,gap
assert (from_front(foot,1)^block).volume()<1e-5
assert (boots.translate((0,0,1.5))^tray).volume()>.2
print('Foot insertion clears with prescribed flex; released detents engage')
assert (boots^face).volume()<1e-5 and (boots^tray).volume()<1e-5
assert boots.bounding_box()[1]>-54 and boots.bounding_box()[5]>Z_OUT+11
assert (boots^solid(bolt_holes.offset(2),65)).volume()<1e-5
assert (solid(rect(-21,-56,21,-55.9),Z_IN)-tray).volume()<1e-5
trim=[('Belly',belly,ice,0),('Mask',mask,ice,0),('Eyes',eyes,navy,2.8),('Cheeks',cheeks,rose,2.8),('Beak',beak.translate((0,33,0)),peach,-2.6)]
assert (beak.translate((0,33,Z_OUT-2.6))^(face+tray+munion(stack().values()))).volume()<1e-5
for n,p,c,z in trim:
    print(n,round((p.slice(.1)-outline).area(),3),'overhang',flush=True)
    assert (p^solid(bolt_holes.offset(1.6),10)).volume()<.001,n
for (n,p,c,z),(k,q,d,u) in combinations(trim,2):
    assert (p.translate((0,0,z))^q.translate((0,0,u))).volume()<.001,(n,k)
for k,v in seated(plunger_set(PLUNGER_L)).items():
    for a in np.arange(0,2*np.pi,.55):
        assert (v.translate((.29*np.cos(a),.29*np.sin(a),-0.6)) ^ belly.translate((0,0,Z_OUT))).volume()<.001
(lambda *a,**k:None)('4-Ivory',belly+mask,2)
(lambda *a,**k:None)('Optional-round-face-only',mask,1)
(lambda *a,**k:None)('5-Eyes',eyes,2)
(lambda *a,**k:None)('6-Feet',pair(lambda i:foot.translate((15.7*i,0,12))),2)
(lambda *a,**k:None)('Optional-gentle-feet',pair(lambda i:push_foot(6.2).translate((15.7*i,0,12))),2)
(lambda *a,**k:None)('6B-Snap-beak',beak,1)
(lambda *a,**k:None)('7-Cheeks',cheeks,2)
