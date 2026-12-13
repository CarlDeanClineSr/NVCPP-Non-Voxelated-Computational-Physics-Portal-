"""Check seed isolation, paired noise and the two injected geometries."""
import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from noise261 import np,render,KINDS,det,patch,r

class Noise(unittest.TestCase):
    def test_streams(self):
        for i,cell,site in [(16,16,'center'),(18,22,'edge')]:
            seed=150281000+i
            with patch.object(r,'identity',return_value=(seed,cell)):
                _,_,frame=r.scene(i,'steep',site)
            for k in range(5):
                shift=det.shift(4,'N') if k==4 else np.zeros(2)
                fraction=.625 if i==16 and k==4 else 0
                kind=KINDS[i][0]
                orig,aux=frame(kind,k,shift,fraction)
                image,info=render(frame,i,kind,seed,k,shift,fraction)
                np.testing.assert_array_equal(orig,image)
                new,info=render(frame,i,kind,150282000+i*100,k,shift,fraction)
                for item in aux:np.testing.assert_array_equal(aux[item],info[item])
                self.assertFalse(np.array_equal(orig,new))
                again,_=render(frame,i,kind,150282000+i*100,k,shift,fraction)
                np.testing.assert_array_equal(new,again)
                np.testing.assert_array_equal(frame(kind,k,shift,fraction)[0],orig)
                matched,_=render(frame,i,KINDS[i][1],150282000+i*100,k,shift,fraction)
                self.assertEqual(np.array_equal(matched,new),i==16 and k<2)

if __name__=='__main__':unittest.main()
