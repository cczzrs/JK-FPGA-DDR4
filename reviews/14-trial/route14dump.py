import pcbnew,json,sys
b=pcbnew.LoadBoard('design/kicad/JK14.kicad_pcb');T=pcbnew.ToMM;o=b.GetDesignSettings().GetAuxOrigin()
F={}
for f in b.GetFootprints():
    ps=[]
    for p in f.Pads():
        c=p.GetPosition();bb=p.GetBoundingBox();ps.append(dict(n=p.GetNumber(),net=p.GetNetname(),x=round(T(c.x-o.x),4),y=round(T(o.y-c.y),4),w=round(T(bb.GetWidth()),4),h=round(T(bb.GetHeight()),4),drill=round(T(p.GetDrillSize().x),3),mask=round(T(p.GetSolderMaskExpansion(pcbnew.B_Mask if f.IsFlipped() else pcbnew.F_Mask)),3)))
    F[f.GetReference()]=dict(side='B' if f.IsFlipped() else 'F',x=round(T(f.GetPosition().x-o.x),4),y=round(T(o.y-f.GetPosition().y),4),a=f.GetOrientationDegrees(),fp=f.GetFPIDAsString().split(':')[-1],val=f.GetValue(),pads=ps)
json.dump(F,open('build/14/s4.json','w'))
