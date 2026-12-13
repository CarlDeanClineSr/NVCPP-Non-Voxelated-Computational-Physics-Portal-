"""Separate prespecified follow-up in the 15-30 degree interval.
Seven new even angles and 300 fresh fields. Same simultaneous rule.
"""
import rotation as r
import os

r.ANGLES=(0,16,18,20,22,24,26,28)
r.DESIGN=[(5,8,6,300)]
original_scene=r.scene

def fresh(block,i):
    return original_scene(block,10000+i)

r.scene=fresh
if __name__=='__main__':
    os.makedirs('refined',exist_ok=True)
    os.chdir('refined')
    r.run(4)
