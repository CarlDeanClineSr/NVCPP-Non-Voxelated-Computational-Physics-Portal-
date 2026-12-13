"""Compare D and changed E views at a common residual scale."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import sys

def plot(root):
    data=np.load(root/'residuals.npz')
    rows=[('00','D'),('00','NE_0'),('15','D'),('15','NW_0.375'),('15','NW_0.5'),('15','NW_0.625'),('15','W_0.625')]
    fig,axs=plt.subplots(7,4,figsize=(9,14))
    for i,(field,key) in enumerate(rows):
        for c,(arm,m) in enumerate([('V25','fixed'),('A','fixed'),('undo_flip','fixed'),('A','sky')]):
            ax=axs[i,c]
            z=data[field+arm+key+m]
            im=ax.imshow(z,vmin=-60,vmax=60,cmap='RdBu_r',origin='lower',interpolation='nearest')
            ax.set_xticks([])
            ax.set_yticks([])
            if not c:ax.set_ylabel(field+'   '+('D' if key=='D' else 'E '+key.replace('_',' ')),rotation=0,ha='right',va='center')
            if not i:ax.set_title(['V2.5 fixed','V2.6-A fixed','A labels restored','V2.6-A sky'][c],fontsize=11)
    fig.subplots_adjust(left=.19,right=.98,top=.93,bottom=.07,hspace=.08,wspace=.07)
    fig.suptitle('Fields 00 and 15   /   Observed minus predicted counts',y=.976)
    fig.colorbar(im,cax=fig.add_axes([.28,.035,.54,.012]),orientation='horizontal',extend='both')
    fig.savefig(root/'residuals.png',dpi=130)
if __name__=='__main__':plot(Path(sys.argv[1]))
