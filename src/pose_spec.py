import numpy as np, os
RZ=float(os.environ.get('RZ','.955'))
CAM=np.array([.03,-.06,1.15])
HEADPOS=np.array([.045,2.02,1.93])
def SEGMENTS(LEN,lookR,C):
    aim=CAM+[0,0,.12]-HEADPOS
    head=(HEADPOS,lookR(aim,-24),1.80)
    return dict(
    a=dict(hi=True,zl=[(1.045,LEN(5)+.15),(1.13,LEN(4)),(1.40,LEN(2)+.02),(1.46,LEN(1)),(1.51,LEN(0))],headspec=head,cut=(1.035,None),
       arms=dict(
        L=dict(wrist=(.50,2.115,1.165),pole=(1.,.55,.35),len=(.78,.84),thick=1.22,fdir=(-.10,-1,-.18),palm=(0,-.15,-1),curl=C((12,62,34),(8,58,30),(5,52,30),(4,60,26),(10,14,22)),spread=C(-10,-3,2,9,0),hand=1.62,flen=1.62),
        R=dict(wrist=(-.215,1.800,RZ),pole=(-1.,.45,.45),len=(.86,.92),thick=1.22,fdir=(.16,-1,-.50),palm=(.10,-.50,-1),curl=C((-2,34,26),(-10,31,27),(-13,30,28),(-8,32,28),(2,18,24)),spread=C(-14,-5,3,12,0),hand=1.66,flen=1.66))),
    b=dict(hi=False,zl=[(1.045,LEN(9)+.15),(1.13,LEN(8)),(1.40,LEN(6)+.02),(1.445,LEN(5)-.03)],cut=(1.035,1.456),
       arms=dict(
        L=dict(wrist=(.33,3.42,.16),pole=(1,.2,.6),len=(.62,.66),thick=1.25,fdir=(.35,-1,-.35),palm=(0,-.2,-1),curl=C((4,18,12),(2,16,10),(0,16,10),(0,18,10),(4,10,10)),spread=C(-14,-5,4,14,0),hand=1.5,flen=1.5),
        R=dict(wrist=(-.98,3.05,.16),pole=(-1,.4,.7),len=(.66,.70),thick=1.25,fdir=(-.3,-1,-.35),palm=(0,-.2,-1),curl=C((4,18,12),(2,16,10),(0,16,10),(0,18,10),(4,10,10)),spread=C(-14,-5,4,14,0),hand=1.5,flen=1.5))),
    c=dict(hi=False,zl=[(.86,LEN(14)),(.98,LEN(13)),(1.10,LEN(12)),(1.40,LEN(10)+.02),(1.445,LEN(9)-.03)],cut=(None,1.456),
       arms=dict(
        L=dict(wrist=(-.50,4.24,1.32),pole=(.6,-.3,-1),len=(.52,.54),fdir=(-.75,.35,.55),palm=(.25,1,0),curl=C((10,34,20),(8,30,20),(6,30,20),(4,32,20),(8,10,10)),spread=C(-10,-3,3,10,0),hand=1.5,flen=1.6),
        R=dict(wrist=(-1.66,4.23,1.55),pole=(-.6,-.5,-1),len=(.56,.58),fdir=(.55,.4,.7),palm=(-.2,1,0),curl=C((10,34,20),(8,30,20),(6,30,20),(4,32,20),(8,10,10)),spread=C(-10,-3,3,10,0),hand=1.5,flen=1.6))))

def WELD(out,weld,LEN):
    for a,b,k in(('a','b',5),('b','c',9)):
        A,B=out[a],out[b]; va,vb=weld(A[0],A[1],A[2],B[0],B[1],B[2],LEN(k)-.07,LEN(k)+.12); out[a]=(va,A[1],A[2]); out[b]=(vb,B[1],B[2])
