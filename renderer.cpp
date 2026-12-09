// Small toon rasteriser: 2x2 MSAA via a visibility buffer, sun shadow map, procedural ground and sky, ink outlines.
#include <cmath>
#include <cstdint>
#include <cstring>
#include <vector>
#include <algorithm>
struct V3{float x,y,z;};
static inline V3 operator+(V3 a,V3 b){return {a.x+b.x,a.y+b.y,a.z+b.z};}
static inline V3 operator-(V3 a,V3 b){return {a.x-b.x,a.y-b.y,a.z-b.z};}
static inline V3 operator*(V3 a,float s){return {a.x*s,a.y*s,a.z*s};}
static inline V3 mul(V3 a,V3 b){return {a.x*b.x,a.y*b.y,a.z*b.z};}
static inline float dot(V3 a,V3 b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline V3 nrm(V3 a){float l=std::sqrt(dot(a,a))+1e-9f;return a*(1.f/l);}
static inline V3 lerp3(V3 a,V3 b,float t){return a+(b-a)*t;}
static inline float c01(float x){return x<0?0:x>1?1:x;}
static inline float sstep(float a,float b,float x){float t=c01((x-a)/(b-a));return t*t*(3-2*t);}
enum{UNLIT=1,ATEST=2,BLEND=4,NOCAST=8,NOLINE=16,GROUND=32,SPRITE=64,NOFOG=128,SOFT=256};
struct Tex{int w=0,h=0;std::vector<uint8_t>d;};
static Tex TEX[512];
struct In{float v[3][11];int tex,flags,obj;float alpha;};
static std::vector<In> SCENE;
struct ST{float x[3],y[3],iw[3];float a[3][11];float inv;int tex,flags,obj;float alpha;};
static float P[128];
extern "C" void set_texture(int id,int w,int h,const uint8_t*rgba){TEX[id].w=w;TEX[id].h=h;TEX[id].d.assign(rgba,rgba+(size_t)w*h*4);}
extern "C" void begin_frame(const float*params){std::memcpy(P,params,sizeof(P));SCENE.clear();}
extern "C" void draw(const float*v,int ntri,int tex,int flags,int obj,float alpha){
  for(int i=0;i<ntri;i++){In t;std::memcpy(t.v,v+i*33,33*sizeof(float));t.tex=tex;t.flags=flags;t.obj=obj;t.alpha=alpha;SCENE.push_back(t);}
}
static inline void sample(const Tex&t,float u,float v,float*o){
  float x=c01(u)*(t.w-1),y=c01(v)*(t.h-1);int x0=(int)x,y0=(int)y,x1=std::min(x0+1,t.w-1),y1=std::min(y0+1,t.h-1);float fx=x-x0,fy=y-y0;
  const uint8_t*a=&t.d[(y0*t.w+x0)*4],*b=&t.d[(y0*t.w+x1)*4],*c=&t.d[(y1*t.w+x0)*4],*d=&t.d[(y1*t.w+x1)*4];
  for(int k=0;k<4;k++)o[k]=((a[k]*(1-fx)+b[k]*fx)*(1-fy)+(c[k]*(1-fx)+d[k]*fx)*fy)/255.f;
}
// ---------- shadow map ----------
static const int SM=2048;
static std::vector<float> SMAP(SM*SM);
static inline V3 toLight(V3 p){const float*M=&P[37];return {M[0]*p.x+M[1]*p.y+M[2]*p.z+M[3],M[4]*p.x+M[5]*p.y+M[6]*p.z+M[7],M[8]*p.x+M[9]*p.y+M[10]*p.z+M[11]};}
static void shadowPass(){
  std::fill(SMAP.begin(),SMAP.end(),1e9f);
  for(const In&t:SCENE){ if(t.flags&(NOCAST|BLEND))continue;
    float x[3],y[3],z[3];for(int i=0;i<3;i++){V3 s=toLight({t.v[i][0],t.v[i][1],t.v[i][2]});x[i]=(s.x*0.5f+0.5f)*SM;y[i]=(s.y*0.5f+0.5f)*SM;z[i]=s.z;}
    float area=(x[1]-x[0])*(y[2]-y[0])-(y[1]-y[0])*(x[2]-x[0]);if(std::fabs(area)<1e-6f)continue;float ia=1.f/area;
    int mnx=std::max(0,(int)std::floor(std::min({x[0],x[1],x[2]}))),mxx=std::min(SM-1,(int)std::ceil(std::max({x[0],x[1],x[2]})));
    int mny=std::max(0,(int)std::floor(std::min({y[0],y[1],y[2]}))),mxy=std::min(SM-1,(int)std::ceil(std::max({y[0],y[1],y[2]})));
    for(int j=mny;j<=mxy;j++)for(int i=mnx;i<=mxx;i++){float px=i+0.5f,py=j+0.5f;
      float l0=((x[2]-x[1])*(py-y[1])-(y[2]-y[1])*(px-x[1]))*ia,l1=((x[0]-x[2])*(py-y[2])-(y[0]-y[2])*(px-x[2]))*ia,l2=1-l0-l1;
      if(l0<0||l1<0||l2<0)continue;float d=l0*z[0]+l1*z[1]+l2*z[2];float&D=SMAP[j*SM+i];if(d>=D)continue;
      if((t.flags&ATEST)&&t.tex>=0){float u=l0*t.v[0][6]+l1*t.v[1][6]+l2*t.v[2][6],v=l0*t.v[0][7]+l1*t.v[1][7]+l2*t.v[2][7],o[4];sample(TEX[t.tex],u,v,o);if(o[3]<0.5f)continue;}
      D=d;}
  }
}
static inline float shadowAt(V3 p,float bias){
  V3 s=toLight(p);float x=(s.x*0.5f+0.5f)*SM-0.5f,y=(s.y*0.5f+0.5f)*SM-0.5f;int i=(int)std::floor(x),j=(int)std::floor(y);
  if(i<0||j<0||i>=SM-1||j>=SM-1)return 1;float fx=x-i,fy=y-j;float d=s.z-bias;
  float a=d<=SMAP[j*SM+i],b=d<=SMAP[j*SM+i+1],c=d<=SMAP[(j+1)*SM+i],e=d<=SMAP[(j+1)*SM+i+1];
  return (a*(1-fx)+b*fx)*(1-fy)+(c*(1-fx)+e*fx)*fy;
}
// ---------- noise ----------
static inline float hsh(int x,int y){uint32_t h=(uint32_t)x*374761393u+(uint32_t)y*668265263u;h=(h^(h>>13))*1274126177u;return ((h^(h>>16))&0xffffff)/16777215.f;}
static inline float vnoise(float x,float y){int i=(int)std::floor(x),j=(int)std::floor(y);float fx=x-i,fy=y-j;fx=fx*fx*(3-2*fx);fy=fy*fy*(3-2*fy);
  return (hsh(i,j)*(1-fx)+hsh(i+1,j)*fx)*(1-fy)+(hsh(i,j+1)*(1-fx)+hsh(i+1,j+1)*fx)*fy;}
static inline float crackDist(float x,float y){int i=(int)std::floor(x),j=(int)std::floor(y);float f1=9,f2=9;
  for(int b=-1;b<=1;b++)for(int a=-1;a<=1;a++){float cx=i+a+0.15f+0.7f*hsh(i+a,j+b),cy=j+b+0.15f+0.7f*hsh(i+a+91,j+b+17);float d=(cx-x)*(cx-x)+(cy-y)*(cy-y);
    if(d<f1){f2=f1;f1=d;}else if(d<f2)f2=d;}
  return std::sqrt(f2)-std::sqrt(f1);}
static V3 groundColor(V3 p,V3 base,float dist){
  float n1=vnoise(p.x*0.45f,p.z*0.45f),n2=vnoise(p.x*3.1f,p.z*3.1f);
  base=base*(0.90f+0.14f*n1+0.08f*n2);
  float detail=c01(1.f-(dist-9.f)/16.f);
  if(detail>0){ // pebbles
    int i=(int)std::floor(p.x*5),j=(int)std::floor(p.z*5);float h=hsh(i,j);
    if(h>0.86f){float cx=(i+0.5f)/5,cz=(j+0.5f)/5,r=0.02f+0.05f*(h-0.86f)*4;float d=std::sqrt((p.x-cx)*(p.x-cx)+(p.z-cz)*(p.z-cz));if(d<r)base=lerp3(base,base*(h>0.93f?1.25f:0.72f),detail);}
  }
  float dry=P[53];
  if(dry>0.01f&&detail>0){float wob=vnoise(p.x*4,p.z*4)*0.12f;float e=crackDist(p.x*1.7f+wob,p.z*1.7f-wob);float w=0.058f*dry;
    float k=1.f-sstep(w*0.55f,w,e);base=lerp3(base,base*0.45f,k*detail);}
  float wet=P[54];
  if(wet>0.01f){base=base*(1-0.32f*wet);float pd=sstep(0.58f,0.62f,vnoise(p.x*0.7f+7,p.z*0.7f+3))*wet;V3 sky={P[58],P[59],P[60]};base=lerp3(base,sky*0.85f,pd*0.75f);}
  return base;
}
// ---------- shading ----------
static V3 shade(const ST&t,float px,float py,float*texA){
  float l0=((t.x[2]-t.x[1])*(py-t.y[1])-(t.y[2]-t.y[1])*(px-t.x[1]))*t.inv,l1=((t.x[0]-t.x[2])*(py-t.y[2])-(t.y[0]-t.y[2])*(px-t.x[2]))*t.inv,l2=1-l0-l1;
  float w0=l0*t.iw[0],w1=l1*t.iw[1],w2=l2*t.iw[2],s=w0+w1+w2;if(std::fabs(s)<1e-12f)s=1e-12f;w0/=s;w1/=s;w2/=s;
  float a[11];for(int k=0;k<11;k++)a[k]=w0*t.a[0][k]+w1*t.a[1][k]+w2*t.a[2][k];
  V3 p={a[0],a[1],a[2]},n={a[3],a[4],a[5]},col={a[8],a[9],a[10]};
  if(texA)*texA=1;
  if(t.tex>=0){float o[4];sample(TEX[t.tex],a[6],a[7],o);
    if((t.flags&ATEST)&&o[3]>0.02f){float k=1.f/std::max(o[3],0.5f);col=mul(col,{c01(o[0]*k),c01(o[1]*k),c01(o[2]*k)});} else col=mul(col,{o[0],o[1],o[2]});
    if(texA)*texA=o[3];}
  V3 cam={P[16],P[17],P[18]},view=cam-p;float dist=std::sqrt(dot(view,view));
  V3 sun={P[19],P[20],P[21]},sunc={P[22],P[23],P[24]};
  if(t.flags&GROUND)col=groundColor(p,col,dist);
  if(t.flags&SPRITE){V3 tint={P[82],P[83],P[84]};float sh=shadowAt(p+sun*0.35f,0.12f);col=mul(col,tint)*(0.84f+0.16f*sh);}
  else if(!(t.flags&UNLIT)){
    n=nrm(n);if(dot(n,view)<0)n=n*-1.f;float ndl=dot(n,sun);
    float lit=sstep(-0.02f,0.22f,ndl);if(lit>0)lit*=shadowAt(p+n*0.035f,0.03f);
    V3 sa={P[25],P[26],P[27]},ga={P[28],P[29],P[30]};V3 amb=lerp3(ga,sa,n.y*0.5f+0.5f);
    V3 li=amb+sunc*(lit*(0.8f+0.2f*c01(ndl)));col=mul(col,li);
    float rim=1.f-c01(dot(n,view)/(dist+1e-6f));if(t.flags&SOFT)col=col+sa*(rim*rim*0.18f);
  }
  if(!(t.flags&NOFOG)){float f=c01((dist-P[34])/(P[35]-P[34]))*P[36];col=lerp3(col,{P[31],P[32],P[33]},f);}
  return col;
}
// ---------- sky ----------
struct Cloud{float az,el,s;};
static std::vector<Cloud> CL;
static void initClouds(){if(!CL.empty())return;for(int i=0;i<46;i++){float az=-3.14159f+6.28318f*((i*0.618034f)-std::floor(i*0.618034f));float el=0.07f+0.50f*hsh(i,5);float s=0.035f+0.05f*hsh(i,9);CL.push_back({az,el,s});}}
static const float CX[6][3]={{-1.35f,0.0f,0.62f},{-0.6f,0.30f,0.82f},{0.15f,0.48f,1.0f},{0.95f,0.22f,0.80f},{1.6f,-0.02f,0.55f},{0.1f,-0.02f,0.9f}};
static V3 skyColor(float sx,float sy,int W,int H){
  float th=P[79],asp=P[80];float nx=(sx/W)*2-1,ny=1-(sy/H)*2;
  V3 r={P[70],P[71],P[72]},u={P[73],P[74],P[75]},f={P[76],P[77],P[78]};
  V3 d=nrm(f+r*(nx*th*asp)+u*(ny*th));
  V3 top={P[55],P[56],P[57]},hor={P[58],P[59],P[60]};
  float el=std::asin(std::max(-1.f,std::min(1.f,d.y))),az=std::atan2(d.x,-d.z);
  V3 col=lerp3(hor,top,sstep(0.0f,0.55f,el));
  V3 sv={P[85],P[86],P[87]},sc={P[62],P[63],P[64]};float cs=c01(dot(d,sv));float ang=std::acos(cs);float sr=P[61];
  if(sr>0){ if(ang<sr*5){float g=std::exp(-(ang*ang)/(sr*sr*4.5f));col=lerp3(col,sc,g*0.55f);} col=lerp3(col,sc,c01((sr-ang)/0.0016f+0.5f)); }
  int N=(int)(P[65]*CL.size());V3 cc={P[66],P[67],P[68]};float t=P[69];float px=2*th/H;
  for(int i=0;i<N;i++){const Cloud&c=CL[i];float s=c.s;float de=el-c.el;if(std::fabs(de)>s*1.8f)continue;
    float da=az-(c.az+t*0.006f);while(da>3.14159f)da-=6.28318f;while(da<-3.14159f)da+=6.28318f;if(std::fabs(da)>s*2.4f)continue;
    float best=-9;for(int k=0;k<6;k++){float dx=da-CX[k][0]*s,dy=de-CX[k][1]*s;float q=CX[k][2]*s-std::sqrt(dx*dx+dy*dy);if(q>best)best=q;}
    float flat=de+0.28f*s;best=std::min(best,flat);
    if(best>-px){float cov=c01(best/px+0.5f);V3 cl=lerp3(cc*0.86f,cc,sstep(-0.2f*s,0.25f*s,de));col=lerp3(col,cl,cov*0.96f);}
  }
  return col;
}
// ---------- main ----------
extern "C" void render(uint8_t*out,int W,int H){
  initClouds();shadowPass();
  const int SW=W*2,SH=H*2;
  static std::vector<float> Z;static std::vector<int> ID;Z.assign((size_t)SW*SH,0.f);ID.assign((size_t)SW*SH,-1);
  static std::vector<ST> TR;TR.clear();static std::vector<ST> BL;BL.clear();
  const float*M=P;const float NEAR_=0.08f;
  for(const In&t:SCENE){
    struct C{float x,y,w;float a[11];};C poly[8],tmp[8];int n=3;
    for(int i=0;i<3;i++){const float*v=t.v[i];poly[i].x=M[0]*v[0]+M[1]*v[1]+M[2]*v[2]+M[3];poly[i].y=M[4]*v[0]+M[5]*v[1]+M[6]*v[2]+M[7];poly[i].w=M[12]*v[0]+M[13]*v[1]+M[14]*v[2]+M[15];std::memcpy(poly[i].a,v,11*sizeof(float));}
    if(poly[0].w<NEAR_&&poly[1].w<NEAR_&&poly[2].w<NEAR_)continue;
    int m=0;for(int i=0;i<n;i++){C&a=poly[i],&b=poly[(i+1)%n];bool ia=a.w>=NEAR_,ib=b.w>=NEAR_;if(ia)tmp[m++]=a;
      if(ia!=ib){float u=(NEAR_-a.w)/(b.w-a.w);C c;c.x=a.x+(b.x-a.x)*u;c.y=a.y+(b.y-a.y)*u;c.w=NEAR_;for(int k=0;k<11;k++)c.a[k]=a.a[k]+(b.a[k]-a.a[k])*u;tmp[m++]=c;}}
    for(int f=1;f+1<m;f++){
      ST s;int idx[3]={0,f,f+1};
      for(int i=0;i<3;i++){const C&c=tmp[idx[i]];float iw=1.f/c.w;s.x[i]=(c.x*iw*0.5f+0.5f)*SW;s.y[i]=(0.5f-c.y*iw*0.5f)*SH;s.iw[i]=iw;std::memcpy(s.a[i],c.a,11*sizeof(float));}
      float area=(s.x[1]-s.x[0])*(s.y[2]-s.y[0])-(s.y[1]-s.y[0])*(s.x[2]-s.x[0]);if(std::fabs(area)<1e-4f)continue;s.inv=1.f/area;
      s.tex=t.tex;s.flags=t.flags;s.obj=t.obj;s.alpha=t.alpha;
      if(std::max({s.x[0],s.x[1],s.x[2]})<0||std::min({s.x[0],s.x[1],s.x[2]})>=SW||std::max({s.y[0],s.y[1],s.y[2]})<0||std::min({s.y[0],s.y[1],s.y[2]})>=SH)continue;
      if(t.flags&BLEND)BL.push_back(s);else TR.push_back(s);
    }
  }
  // visibility
  for(int id=0;id<(int)TR.size();id++){const ST&s=TR[id];
    int mny=std::max(0,(int)std::floor(std::min({s.y[0],s.y[1],s.y[2]}))),mxy=std::min(SH-1,(int)std::ceil(std::max({s.y[0],s.y[1],s.y[2]})));
    float A0=-(s.y[2]-s.y[1])*s.inv,B0=(s.x[2]-s.x[1])*s.inv,A1=-(s.y[0]-s.y[2])*s.inv,B1=(s.x[0]-s.x[2])*s.inv;
    float C0=-(A0*s.x[1]+B0*s.y[1]),C1=-(A1*s.x[2]+B1*s.y[2]);
    float mnxf=std::max(0.f,std::floor(std::min({s.x[0],s.x[1],s.x[2]}))),mxxf=std::min((float)SW-1,std::ceil(std::max({s.x[0],s.x[1],s.x[2]})));
    bool at=(s.flags&ATEST)&&s.tex>=0;
    for(int j=mny;j<=mxy;j++){float py=j+0.5f;
      float lo=mnxf,hi=mxxf;
      float r0=B0*py+C0,r1=B1*py+C1,r2=1-r0-r1,A2=-A0-A1;
      float AA[3]={A0,A1,A2},RR[3]={r0,r1,r2};bool empty=false;
      for(int k=0;k<3;k++){if(AA[k]>1e-12f){float x=-RR[k]/AA[k]-0.5f;if(x>lo)lo=std::ceil(x-1e-3f);}else if(AA[k]<-1e-12f){float x=-RR[k]/AA[k]-0.5f;if(x<hi)hi=std::floor(x+1e-3f);}else if(RR[k]<0)empty=true;}
      if(empty||hi<lo)continue;
      int i0=(int)lo,i1=(int)hi;float*zr=&Z[(size_t)j*SW];int*ir=&ID[(size_t)j*SW];
      float px0=i0+0.5f;float l0=A0*px0+r0,l1=A1*px0+r1;
      float iw=l0*s.iw[0]+l1*s.iw[1]+(1-l0-l1)*s.iw[2],diw=A0*(s.iw[0]-s.iw[2])+A1*(s.iw[1]-s.iw[2]);
      for(int i=i0;i<=i1;i++,iw+=diw){
        if(iw<=zr[i])continue;
        if(at){float px=i+0.5f;float a0=A0*px+r0,a1=A1*px+r1,a2=1-a0-a1;float w0=a0*s.iw[0],w1=a1*s.iw[1],w2=a2*s.iw[2],q=w0+w1+w2;
          float u=(w0*s.a[0][6]+w1*s.a[1][6]+w2*s.a[2][6])/q,v=(w0*s.a[0][7]+w1*s.a[1][7]+w2*s.a[2][7])/q;const Tex&T=TEX[s.tex];
          int tx=std::max(0,std::min(T.w-1,(int)(u*(T.w-1)+0.5f))),ty=std::max(0,std::min(T.h-1,(int)(v*(T.h-1)+0.5f)));if(T.d[(ty*T.w+tx)*4+3]<128)continue;}
        zr[i]=iw;ir[i]=id;
      }
    }
  }
  // resolve
  static std::vector<float> col;col.assign((size_t)W*H*3,0.f);
  static std::vector<float> PZ;PZ.assign((size_t)W*H,0.f);
  static std::vector<int> PO;PO.assign((size_t)W*H,-1);static std::vector<int> PF;PF.assign((size_t)W*H,NOLINE);
  for(int y=0;y<H;y++)for(int x=0;x<W;x++){
    int ids[4];float zz[4];int k=0;for(int dy=0;dy<2;dy++)for(int dx=0;dx<2;dx++){size_t q=(size_t)(2*y+dy)*SW+(2*x+dx);ids[k]=ID[q];zz[k]=Z[q];k++;}
    V3 acc={0,0,0};
    if(ids[0]==ids[1]&&ids[0]==ids[2]&&ids[0]==ids[3]){
      acc=ids[0]<0?skyColor(x+0.5f,y+0.5f,W,H):shade(TR[ids[0]],2*x+1.f,2*y+1.f,nullptr);
    }else{
      bool done[4]={0,0,0,0};
      for(int a=0;a<4;a++){if(done[a])continue;int cnt=0;for(int b=a;b<4;b++)if(!done[b]&&ids[b]==ids[a]){done[b]=true;cnt++;}
        V3 c=ids[a]<0?skyColor(x+0.5f,y+0.5f,W,H):shade(TR[ids[a]],2*x+(a&1)+0.5f,2*y+(a>>1)+0.5f,nullptr);acc=acc+c*(cnt*0.25f);}
    }
    size_t q=(size_t)y*W+x;col[q*3]=acc.x;col[q*3+1]=acc.y;col[q*3+2]=acc.z;
    int best=-1;float bz=0;for(int a=0;a<4;a++)if(ids[a]>=0&&zz[a]>bz){bz=zz[a];best=ids[a];}
    if(best>=0){PZ[q]=bz;PO[q]=TR[best].obj;PF[q]=TR[best].flags;}
  }
  // ink outlines on silhouettes of near objects
  float ink=P[81];
  if(ink>0){static std::vector<uint8_t> E;E.assign((size_t)W*H,0);const int R=2;
    for(int y=R;y<H-R;y++)for(int x=R;x<W-R;x++){size_t q=(size_t)y*W+x;if(PF[q]&NOLINE)continue;if(PZ[q]<1.f/38.f)continue;
      const size_t nb[4]={q-R,q+R,q-(size_t)R*W,q+(size_t)R*W};
      for(int k=0;k<4;k++){size_t o=nb[k];if(PO[o]!=PO[q]&&PZ[o]<PZ[q]*0.975f){E[q]=1;break;}}}
    for(size_t q=0;q<(size_t)W*H;q++)if(E[q]){float far_=c01((1.f/PZ[q]-10.f)/28.f);float k=ink*(1-far_*0.8f);col[q*3]+= (0.14f-col[q*3])*k;col[q*3+1]+=(0.07f-col[q*3+1])*k;col[q*3+2]+=(0.13f-col[q*3+2])*k;}
  }
  // blended geometry (rain, dust, glows, contact shadows)
  for(const ST&s:BL){
    float x[3],y[3];for(int i=0;i<3;i++){x[i]=s.x[i]*0.5f;y[i]=s.y[i]*0.5f;}
    float area=(x[1]-x[0])*(y[2]-y[0])-(y[1]-y[0])*(x[2]-x[0]);if(std::fabs(area)<1e-5f)continue;float ia=1.f/area;
    int mnx=std::max(0,(int)std::floor(std::min({x[0],x[1],x[2]}))),mxx=std::min(W-1,(int)std::ceil(std::max({x[0],x[1],x[2]})));
    int mny=std::max(0,(int)std::floor(std::min({y[0],y[1],y[2]}))),mxy=std::min(H-1,(int)std::ceil(std::max({y[0],y[1],y[2]})));
    for(int j=mny;j<=mxy;j++)for(int i=mnx;i<=mxx;i++){float px=i+0.5f,py=j+0.5f;
      float l0=((x[2]-x[1])*(py-y[1])-(y[2]-y[1])*(px-x[1]))*ia,l1=((x[0]-x[2])*(py-y[2])-(y[0]-y[2])*(px-x[2]))*ia,l2=1-l0-l1;
      if(l0<0||l1<0||l2<0)continue;float iw=l0*s.iw[0]+l1*s.iw[1]+l2*s.iw[2];size_t q=(size_t)j*W+i;if(iw<PZ[q]*0.998f)continue;
      float ta=1;V3 c=shade(s,px*2,py*2,&ta);float a=c01(s.alpha*ta);
      col[q*3]+=(c.x-col[q*3])*a;col[q*3+1]+=(c.y-col[q*3+1])*a;col[q*3+2]+=(c.z-col[q*3+2])*a;}
  }
  // grade
  float sat=P[88],con=P[89],vig=P[90];
  for(int y=0;y<H;y++){float vy=(y-H*0.5f)/(H*0.5f);for(int x=0;x<W;x++){float vx=(x-W*0.5f)/(W*0.5f);size_t q=(size_t)y*W+x;
    float r=col[q*3],g=col[q*3+1],b=col[q*3+2];float l=0.299f*r+0.587f*g+0.114f*b;
    r=l+(r-l)*sat;g=l+(g-l)*sat;b=l+(b-l)*sat;r=(r-0.5f)*con+0.5f;g=(g-0.5f)*con+0.5f;b=(b-0.5f)*con+0.5f;
    float v=1.f-vig*sstep(0.55f,1.45f,std::sqrt(vx*vx*0.8f+vy*vy*0.7f));
    out[q*3]=(uint8_t)(c01(r*v)*255+0.5f);out[q*3+1]=(uint8_t)(c01(g*v)*255+0.5f);out[q*3+2]=(uint8_t)(c01(b*v)*255+0.5f);}}
}
