"""Causal optional filtering and jump detection, with no access to true limit.
Raw estimates are always preserved. Backend comparisons do not invent order
between overlapping balls: an uncertain median fails closed.
"""
from collections import deque

class OnlineDiagnostics:
    def __init__(self,ctx,smoothing=None,jump=None):
        self.ctx=ctx;self.b=ctx.backend;self.d=ctx.dps
        self.smooth=smoothing or {};self.mode=self.smooth.get('type','none');self.window=int(self.smooth.get('window',3))
        if self.mode not in ('none','trailing_mean','trailing_median') or self.window<1 or (self.mode=='trailing_median' and self.window%2==0):raise ValueError('invalid causal smoothing')
        self.buffer=deque(maxlen=self.window);self.jump=jump or {};self.enabled=bool(jump);self.diff=deque(maxlen=int(self.jump.get('window',9)))
        if self.diff.maxlen<3:raise ValueError('jump window must be >=3')
        self.factor=ctx.number(self.jump.get('factor','10'));self.floor=ctx.number(self.jump.get('atol','1e-12'))
        if self.b.sign(self.factor,self.d)<=0 or self.b.sign(self.floor,self.d)<0:raise ValueError('invalid jump thresholds')
        self.prev=None;self.events=[]
    def median(self,values):
        b,d=self.b,self.d;ordered=list(values)
        for i in range(1,len(ordered)):
            for j in range(i,0,-1):
                a,c=ordered[j-1:j+1]
                if hasattr(a,'rad'):ordered[j-1],ordered[j]=a.min(c),a.max(c)
                elif b.sign(b.sub(a,c,d),d)>0:ordered[j-1],ordered[j]=c,a
        m=len(ordered)//2
        return ordered[m] if len(ordered)%2 else b.div(b.add(ordered[m-1],ordered[m],d),self.ctx.number(2),d)
    def observe(self,value,m,valid):
        b,d=self.b,self.d
        if not valid:
            self.buffer.clear();self.diff.clear();self.prev=None
            return value,False
        jumped=False
        if self.enabled and self.prev is not None:
            diff=b.abs_val(b.sub(value,self.prev,d),d)
            if len(self.diff)==self.diff.maxlen:
                threshold=b.mul(self.factor,self.median(self.diff),d)
                if b.sign(b.sub(self.floor,threshold,d),d)>0:threshold=self.floor
                if b.sign(b.sub(diff,threshold,d),d)>0:
                    self.events.append({'n_used':m,'delta':b.to_str(diff,d),'threshold':b.to_str(threshold,d),'event_type':'jump'})
                    jumped=True;self.buffer.clear();self.diff.clear()
            self.diff.append(diff)
        self.prev=value
        if jumped:return value,False
        if self.mode=='none':return value,True
        self.buffer.append(value)
        if len(self.buffer)<self.window:return value,False
        if self.mode=='trailing_median':return self.median(self.buffer),True
        total=self.ctx.number(0)
        for x in self.buffer:total=b.add(total,x,d)
        return b.div(total,self.ctx.number(len(self.buffer)),d),True
