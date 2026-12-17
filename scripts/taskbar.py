"""Local visual detector for the Windows taskbar. Never persist screen frames."""
import ctypes
from ctypes import wintypes
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageGrab

user=ctypes.windll.user32
user.SetProcessDPIAware()
reference=np.asarray(Image.open(Path(__file__).with_name("weixin-reference.png")).convert("RGB"))
templates=[cv2.resize(reference,(n,n)) for n in (30,24,32,36,40,48,20)]

def capture():
    h=user.FindWindowW("Shell_TrayWnd",None)
    rect=wintypes.RECT()
    if not h or not user.GetWindowRect(h,ctypes.byref(rect)):
        return None
    box=rect.left,rect.top,rect.right,rect.bottom
    if not 20<=rect.bottom-rect.top<=160:
        return None
    return np.asarray(ImageGrab.grab(box,all_screens=True))

def locate(frame):
    if frame is None: return None
    height,width=frame.shape[:2]
    best=None
    for t in templates:
        n=len(t)
        if n*1.25>height or width<n: continue
        _,score,_,(x,y)=cv2.minMaxLoc(cv2.matchTemplate(frame,t,cv2.TM_CCOEFF_NORMED))
        if score>.68 and (best is None or score>best[0]):
            best=score,x,y,n
        if score>.94: break
    return best

def detect(frame):
    match=locate(frame)
    if not match: return None
    _,x,y,n=match
    h,w=frame.shape[:2]
    if x<n//3 or x+n+n//3>=w: return None
    # Windows attention underline, corner badge, or tinted button on both sides.
    r,g,b=cv2.split(frame.astype(np.int16))
    red=(r>145)&(r-g>52)&(r-b>38)
    line=red[y+n:min(h,y+n+n//2),x:x+n]
    corner=red[max(0,y-n//4):y+n//2,x+n//2:x+n+n//4]
    tint=(r-g>16)&(r-b>12)&(r>75)
    left=tint[y:y+n,x-n//4:x-2]
    right=tint[y:y+n,x+n+2:x+n+n//4]
    return bool(line.sum()>=max(5,n//3) or corner.sum()>=n or
                (left.mean()>.65 and right.mean()>.65))

class Monitor:
    def __init__(self):
        self.last=None
        self.count=0
        self.state=None
    def sample(self,value):
        if value is None:
            self.count=0
            return self.state
        self.count=self.count+1 if value==self.last else 1
        self.last=value
        if self.count>=(2 if value else 5) or self.state is None:
            self.state=value
        return self.state
