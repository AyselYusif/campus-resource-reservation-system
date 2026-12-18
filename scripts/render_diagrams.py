"""Render Graphviz sources and reproducible UML-style message sequence diagrams."""
import json
from pathlib import Path
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'docs/diagrams'
for p in D.glob('*.dot'):
    subprocess.run(['dot','-Tpng','-Gdpi=160',str(p),'-o',str(p.with_suffix('.png'))],check=True)
for spec in json.loads((D/'sequence_spec.json').read_text()):
    messages=spec['messages'];n=len(messages); alt=spec.get('alt')
    height=max(4.3,1.3+.38*n+(.75 if alt else 0))
    fig,ax=plt.subplots(figsize=(10.1,height));ax.set_xlim(-.62,3.62);ax.set_ylim(-.45,n+1.8+(.95 if alt else 0));ax.invert_yaxis();ax.axis('off')
    x=[0,1,2,3]
    for i,name in enumerate(spec['lanes']):
        ax.add_patch(Rectangle((i-.32,-.28),.64,.6,facecolor='#EAF3F3',edgecolor='#237A80',lw=1.3))
        ax.text(i,.02,name,ha='center',va='center',fontsize=10,weight='bold',color='#17354C')
        ax.plot([i,i],[.34,n+1.5+(.95 if alt else 0)],'--',color='#A4B4BA',lw=.85)
    for j,(a,b,label,ret) in enumerate(messages):
        yy=j+1.04
        if a==b:
            ax.plot([a,a+.24,a+.24],[yy,yy,yy+.27],color='#344F63',lw=1)
            ax.annotate('',xy=(a,yy+.27),xytext=(a+.24,yy+.27),arrowprops=dict(arrowstyle='->',color='#344F63',lw=1))
            ax.text(a+.02,yy-.13,label,ha='left',va='bottom',fontsize=8.4,color='#17354C')
        else:
            ax.annotate('',xy=(b,yy),xytext=(a,yy),arrowprops=dict(arrowstyle='->',color='#344F63',lw=1.2,linestyle='--' if ret else '-'))
            ax.text((a+b)/2,yy-.09,label,ha='center',va='bottom',fontsize=8.5,color='#17354C')
    if alt:
        first,last,guard,error=alt
        top=first+.53;bottom=n+1.8
        ax.add_patch(Rectangle((-.48,top),3.95,bottom-top,fill=False,ec='#D77B4D',lw=1.15))
        ax.text(-.46,top-.05,'alt',fontsize=9,weight='bold',color='#D77B4D',va='bottom')
        ax.text(-.36,top+.10,'[success]',fontsize=8,color='#D77B4D',va='top')
        y=n+.62
        ax.plot([-.48,3.47],[y,y],ls='--',color='#D77B4D',lw=1)
        ax.text(-.37,y+.24,guard,fontsize=8.7,color='#D77B4D',va='top')
        ax.annotate('',xy=(0,y+.90),xytext=(2,y+.90),arrowprops=dict(arrowstyle='->',color='#D77B4D',ls='--'))
        ax.text(1,y+.80,error,ha='center',va='bottom',fontsize=8.5,color='#17354C')
    fig.suptitle(spec['title'],fontsize=13,weight='bold',color='#17354C',y=.99)
    fig.tight_layout(rect=(0,0,1,.965));fig.savefig(D/(spec['id']+'.png'),dpi=170,bbox_inches='tight',facecolor='white');plt.close(fig)
print('Rendered',len(list(D.glob('*.png'))),'diagram images.')
