from rotation import *
images=[scene(b,i) for b,(*_,n) in enumerate(DESIGN) for i in range(n)]
A,B=map(np.stack,zip(*images))
assert A.shape==(600,27,27) and B.shape==(600,7,3,27,27)
assert np.array_equal(B[:,0,0],B[:,0,2])
np.savez_compressed('NVCPP_Roll_Images.npz',A=A,B=B,angles=ANGLES,classes=CLASSES,
    design=DESIGN,columns=['gap_px','primary_to_secondary','read_noise','count'],
    block_index=[[b,i] for b,(*_,n) in enumerate(DESIGN) for i in range(n)])
