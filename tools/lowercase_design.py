"""Lowercase sharing Tsing's square frames, flat terminals and long horizontals.

Letter structure supplies recognition; decorative corner cuts are avoided.
The few bowl chamfers on b/d/p/q follow the existing B/D/P/R capitals.
"""
from __future__ import annotations
import pathops

X_HEIGHT, ASCENDER, DESCENDER = 560, 720, -200
LOWERCASE = set(map(ord, 'abcdefghijklmnopqrstuvwxyz'))
STROKES = {-22: (46,44), -11: (66,64), 0: (86,84), 12: (106,100),
           30: (134,118), 46: (156,128), 62: (176,136)}

def polygon(points):
    p = pathops.Path()
    p.moveTo(*points[0])
    for pt in points[1:]: p.lineTo(*pt)
    p.close()
    return p

def rect(a,b,c,d):
    return polygon([(a,b),(c,b),(c,d),(a,d)])

def union(*paths):
    p=pathops.Path()
    for part in paths:
        p=pathops.op(p,part,pathops.PathOp.UNION,fix_winding=True,clockwise=True)
    return p

def difference(a,b):
    return pathops.op(a,b,pathops.PathOp.DIFFERENCE,fix_winding=True,clockwise=True)

def stroke(points,v,h):
    p=pathops.Path()
    p.moveTo(*points[0])
    for pt in points[1:]: p.lineTo(*pt)
    p=p.transform(scaleY=v/h)
    p.stroke(v,pathops.LineCap.BUTT_CAP,pathops.LineJoin.MITER_JOIN,2)
    p.simplify(fix_winding=False,clockwise=True)
    return p.transform(scaleY=h/v)

def bowl(w,v,h,height=X_HEIGHT):
    """The same rectangular outer and inner frame as the original O."""
    return difference(rect(0,0,w,height),rect(v,h,w-v,height-h))

def shoulder(w,v,h):
    """One structural diagonal, like N; its long roof ends at a square corner."""
    return polygon([(v-16,X_HEIGHT-128),(v+164,X_HEIGHT),
                    (w,X_HEIGHT),(w,0),(w-v,0),(w-v,X_HEIGHT-h),
                    (v+164,X_HEIGHT-h),(v-16,X_HEIGHT-128-h)])

def draw_lowercase(char,offset):
    v,h=STROKES[offset]
    W,H=780,X_HEIGHT
    if char=='a':
        # Two-storey a: an open upper arch and a fully enclosed lower counter.
        body=W-38
        ah=min(h,114)
        p=union(bowl(body,v,min(h,110),height=326),
                rect(38,H-ah,body,H),rect(body-v,0,body,H),
                rect(body-v,0,W,min(h,110)))
    elif char in 'bdpq':
        # Selective right-side bevels come from B/D, not a generic octagon.
        cut=46
        inner_cut=24
        outer=polygon([(0,0),(W-cut,0),(W,cut),(W,H-cut),(W-cut,H),(0,H)])
        inner=polygon([(v,h),(W-v-inner_cut,h),(W-v,h+inner_cut),
                       (W-v,H-h-inner_cut),(W-v-inner_cut,H-h),(v,H-h)])
        p=difference(outer,inner)
        low,high=(0,ASCENDER) if char in 'bd' else (DESCENDER,H)
        p=union(p,rect(0,low,v,high))
        if char in 'dq': p=p.transform(scaleX=-1,translateX=W)
    elif char=='c':
        W=740
        p=union(rect(0,0,v,H),rect(0,H-h,W,H),rect(0,0,W,h))
    elif char=='e':
        W=760
        h=min(h,116)
        waist=294
        p=difference(bowl(W,v,h),rect(W-v-1,h,W+1,waist-h/2))
        p=union(p,rect(v/2,waist-h/2,W,waist+h/2))
    elif char=='f':
        W=540
        p=union(rect(135,0,135+v,ASCENDER),rect(135,ASCENDER-h,W,ASCENDER),
                rect(0,480-h,W-34,480))
    elif char=='g':
        tail_h=min(h,90)
        p=union(bowl(W,v,h),rect(W-v,DESCENDER,W,H),
                rect(60,DESCENDER,W,DESCENDER+tail_h))
    elif char=='h':
        p=union(rect(0,0,v,ASCENDER),shoulder(W,v,h))
    elif char=='i':
        W=184
        dot=max(76,min(92,v*.55+24))
        p=union(rect((W-v)/2,0,(W+v)/2,H),
                rect((W-dot)/2,ASCENDER-dot,(W+dot)/2,ASCENDER))
    elif char=='j':
        W=360
        dot=max(76,min(92,v*.55+24))
        center=W-max(v,dot)/2
        tail_h=min(h,90)
        p=union(rect(center-v/2,DESCENDER,center+v/2,H),
                rect(0,DESCENDER,center+v/2,DESCENDER+tail_h),
                rect(0,DESCENDER,v,DESCENDER+tail_h+46),
                rect(center-dot/2,ASCENDER-dot,center+dot/2,ASCENDER))
    elif char=='k':
        W=740
        low_join=H*.57-h
        upper=polygon([(v,low_join),(W,H),(W-1.6*h,H),(v,H*.57)])
        outer_x=W*.50
        inner_x=outer_x-h*1.15
        on_arm=lambda x: low_join+(x-v)*(H-low_join)/(W-v)
        leg=polygon([(inner_x,on_arm(inner_x)),(outer_x,on_arm(outer_x)),
                     (W,0),(W-1.5*h,0)])
        p=union(rect(0,0,v,ASCENDER),upper,leg)
    elif char=='l':
        W=280
        p=union(rect(0,0,v,ASCENDER),rect(0,0,W,h))
    elif char=='m':
        W=1140
        split=(W-v)/2
        p=union(rect(0,0,v,H),shoulder(split+v,v,h),
                shoulder(split+v,v,h).transform(translateX=split))
    elif char=='n':
        p=union(rect(0,0,v,H),shoulder(W,v,h))
    elif char=='o':
        p=bowl(W,v,h)
    elif char=='r':
        W=500
        p=union(rect(0,0,v,H),
                polygon([(v-16,H-128),(v+164,H),(W,H),(W,H-h),
                         (v+164,H-h),(v-16,H-128-h)]))
    elif char=='s':
        W=740
        h=min(h,116)
        p=union(rect(0,H-h,W,H),rect(0,(H-h)/2,v,H),
                rect(0,(H-h)/2,W,(H+h)/2),rect(W-v,0,W,(H+h)/2),
                rect(0,0,W,h),rect(W-v,H-h-24,W,H),rect(0,0,v,h+24))
    elif char=='t':
        W=520
        p=union(rect(142,0,142+v,650),rect(0,H-h,W-20,H),rect(142,0,W,h))
    elif char=='u':
        p=union(rect(0,0,v,H),rect(W-40-v,0,W-40,H),rect(0,0,W,h))
    elif char=='v':
        p=stroke([(v/2,H),(W/2,0),(W-v/2,H)],v,h)
    elif char=='w':
        W=1100
        p=stroke([(v/2,H),(W*.26,0),(W/2,H*.82),(W*.74,0),(W-v/2,H)],v,h)
    elif char=='x':
        W=740
        p=union(stroke([(v/2,0),(W-v/2,H)],v,h),stroke([(v/2,H),(W-v/2,0)],v,h))
    elif char=='y':
        join_y=100
        join_x=W*.44+(W-v/2-W*.44)*(join_y+118)/(H+118)
        p=union(stroke([(v/2,H),(join_x,join_y)],v,h),
                stroke([(W-v/2,H),(W*.44,-118),(W*.33,DESCENDER+h/2),
                        (W*.10,DESCENDER+h/2)],v,h))
    elif char=='z':
        W=740
        p=union(rect(0,H-h,W,H),rect(0,0,W,h),
                stroke([(W-v/2,H-h/2),(v/2,h/2)],v,h))
    else: raise ValueError(char)
    low=DESCENDER if char in 'gjpqy' else 0
    high=ASCENDER if char in 'bdfhijkl' else 650 if char=='t' else H
    p=pathops.op(p,rect(0,low,W,high),pathops.PathOp.INTERSECTION,
                 fix_winding=True,clockwise=True)
    bearing=68 if char in 'ijl' else 72
    return p.transform(translateX=bearing),W+2*bearing

def lowercase_kerning(cmap):
    pairs={}
    values={'av':-24,'aw':-20,'ay':-24,'va':-24,'vo':-20,'ve':-20,
            'wa':-18,'wo':-18,'we':-18,'ya':-24,'yo':-24,'ye':-24,
            'ta':-18,'to':-20,'te':-20,'fa':-16,'fo':-16,'fe':-16,'rn':30,
            'Ta':-36,'To':-36,'Te':-36,'Va':-30,'Vo':-26,'Wa':-24,'Wo':-24,
            'Ya':-40,'Yo':-40,'Ye':-40}
    for pair,amount in values.items():
        pairs[cmap[ord(pair[0])],cmap[ord(pair[1])]]=amount
    return pairs
