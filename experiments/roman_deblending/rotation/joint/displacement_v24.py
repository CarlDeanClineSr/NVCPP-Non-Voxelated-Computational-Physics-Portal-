"""Pixel coordinates relative to the centre of a 65 by 65 detector."""
import numpy as np
from joint_v22 import rot

DIRECTIONS=('E','NE','N','NW','W','SW','S','SE')
DISTANCES=(0,.5,1,2,4,8,12)


def shift(distance,direction):
    if distance not in DISTANCES:
        raise ValueError('unsupported displacement')
    return rot(45*DIRECTIONS.index(direction)) @ [distance,0.]


def positions(center,offset,delta,roll,width):
    if not np.isfinite(width) or width<=0:
        raise ValueError('bad FWHM')
    primary=np.add(center,delta)
    return primary,primary+rot(roll)@offset,np.add(center,offset),np.linalg.norm(delta)/width


def crop(detector,delta):
    x,y=np.rint(delta).astype(int)+32
    a=detector[y-13:y+14,x-13:x+14]
    if a.shape!=(27,27):
        raise ValueError('partial stamp')
    return a


def profile(xy,q):
    y,x=np.mgrid[-32:33,-32:33]
    a,b,h,beta=q
    p=(1+(a*(x-xy[0])+h*(y-xy[1]))**2+(b*(y-xy[1]))**2)**(-beta)
    return p/p.sum()
