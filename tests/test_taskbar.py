import runtime_path
import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import taskbar as t

class TestTaskbar(unittest.TestCase):
    def test_movement_and_flash(self):
        m=t.Monitor()
        for x in (45,200,85):
            f=t.np.full((60,300,3),238,t.np.uint8)
            f[15:45,x:x+30]=t.reference
            self.assertIs(m.sample(t.detect(f)),False)
        f[50:54,90:108]=(196,43,28)
        self.assertIs(m.sample(t.detect(f)),False)
        self.assertIs(m.sample(t.detect(f)),True)
        self.assertIs(m.sample(t.detect(None)),True)
        f[:]=238
        self.assertIsNone(t.detect(f))
        f[15:45,85:115]=t.reference
        for _ in range(5): m.sample(t.detect(f))
        self.assertIs(m.state,False)
        f[10:22,108:120]=(245,30,25)
        self.assertIs(t.detect(f),True)

if __name__=="__main__": unittest.main()


