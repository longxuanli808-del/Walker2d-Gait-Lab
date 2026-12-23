#include <cmath>
#include <vector>
#include <algorithm>
#include <fstream>
#include <iostream>
#include <thread>
#include <atomic>
using namespace std;
const float pi=3.141592654f;
struct V{
 float x,y,z;
 V operator+(V o)const{return{x+o.x,y+o.y,z+o.z};}
 V operator-(V o)const{return{x-o.x,y-o.y,z-o.z};}
 V operator*(float s)const{return{x*s,y*s,z*s};}
 V operator*(V b)const{return{x*b.x,y*b.y,z*b.z};}
 float operator[](int k)const{return (&x)[k];}
 float dot(V a)const{return x*a.x+y*a.y+z*a.z;}
 V cross(V b)const{return{y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return *this*(1.f/sqrtf(max(dot(*this),1e-18f)));}
};
V hi(V a,V b){return{max(a.x,b.x),max(a.y,b.y),max(a.z,b.z)};}
V lo(V a,V b){return{min(a.x,b.x),min(a.y,b.y),min(a.z,b.z)};}
struct Vertex{V p,n;};
struct Triangle{V color;Vertex a,b,c;};
struct Tri{V o,u,v,n0,n1,n2,color,c;};
struct Node{V a,b;int i,j,r;};
vector<Node> tree;
vector<Tri> tris;
int build(int i,int j){
 const int k=tree.size();
 V a{1e5,1e5,1e5},b=a*-1,l=a,h=b;
 for(int g=i;g<j;g++){
  auto&t=tris[g];auto o=t.o,p=t.o+t.u,q=t.o+t.v;
  a=lo(a,lo(o,lo(p,q)));b=hi(b,hi(o,hi(p,q)));l=lo(l,t.c);h=hi(h,t.c);
 }
 V eps{.000001,.000001,.000001};
 tree.push_back({a-eps,b+eps,i,j,0});
 if(j-i>6){
  auto d=h-l;int dim=d.x>d.y?0:1;if(d.z>d[dim])dim=2;
  float pivot=.5f*(l[dim]+h[dim]);
  int m=partition(tris.begin()+i,tris.begin()+j,[=](const Tri&t){return t.c[dim]<pivot;})-tris.begin();
  if(m==i||m==j)m=(i+j)/2;
  build(i,m);int r=build(m,j);tree[k].r=r;
 }
 return k;
}
struct Ray{V o,d,inv;Ray(V o,V d):o(o),d(d),inv{1/(d.x+1e-16f),1/(d.y+1e-16f),1/(d.z+1e-16f)}{}};
struct Hit{float t,u,v;int idx;};
template<bool shadow>
inline bool trace(const Ray&ray,Hit&hit){
 int stack[64]={0},top=1;bool found=false;
 while(top){
  int k=stack[--top];const auto& b=tree[k];
  auto x=(b.a-ray.o)*ray.inv,y=(b.b-ray.o)*ray.inv;
  auto f=hi(x,y),n=lo(x,y);
  if(max(max(n.x,n.y),max(n.z,0.f))>min(min(f.x,f.y),min(f.z,hit.t)))continue;
  if(b.r){stack[top++]=b.r;stack[top++]=k+1;continue;}
  for(int i=b.i;i<b.j;i++){
   auto&t=tris[i];auto a=ray.d.cross(t.v);float det=t.u.dot(a);
   if(fabsf(det)<1e-12f)continue;
   float s=1.f/det;auto w=ray.o-t.o;
   float u=s*a.dot(w);if(u<-.00001f||u>1.00001f)continue;
   auto q=w.cross(t.u);float v=s*q.dot(ray.d);
   if(v<-.00001f||v+u>1.00001f)continue;
   float dist=s*q.dot(t.v);
   if(dist>1e-5f&&dist<hit.t){
    hit={dist,u,v,i}; if(shadow)return true;found=true;
   }
  }
 }
 return found;
}
float sat(float a){return min(1.f,max(a,0.f));}
thread_local unsigned int seed;
float random01(){seed^=seed<<13;seed^=seed>>17;seed^=seed<<5;return (seed>>8)*(1.f/16777216.f);}
int W,H,S,N;
float ortho,offset,cx,cy;
V xdir,ydir,cam,key,rim,fillLight;
struct Basis{
 V x,y;
 Basis(V z){V up=abs(z.y)<.98f?V{0,1,0}:V{1,0,0};x=up.cross(z).unit();y=z.cross(x);}
 V disk(float a,float r)const{return (x*cosf(a)+y*sinf(a))*r;}
};
V sample(float x,float y,int pointCount){
 float u=(x-W*.5f)*ortho/H+cx,v=(H*.5f-y)*ortho/H;
 V o=xdir*u+ydir*v+cam*4+V{0,cy,0};
 Hit hit{20};
 if(!trace<false>(Ray(o,cam*-1),hit)){
  float grad=(u*u*.40f+v*v*.40f);
  V bg=V{.813,.891,.989}-V{.135,.102,.044}*grad - V{.04,.039,.023}*(.5f-.44f*v);
  float rel=(v+cy*ydir.y);
  if(abs(rel)>.23f)return bg;
  // Soft contact shadows on the cyclorama from the actual shoe positions.
  float dark=0;
  for(auto& t:tris){ if(t.color.x>=0)break;
   float du=u-xdir.dot(t.o),dv=rel-ydir.dot(t.o),h=max(0.f,t.o.y);
   float b=.0014f+h*.049f;
   dark+=.080f*expf(-du*du/(.01f+b)-dv*dv/b)*expf(-h*8);
   dark+=.044f*expf(-du*du/.057f-dv*dv/.006f);
  }
  dark+=.14f*expf(-u*u/.215f-rel*rel/.008f);
  return bg*V{expf(-dark*1.45f),expf(-dark*1.27f),expf(-dark)};
 }
 const Tri&t=tris[hit.idx];
 V n=(t.n0*(1-hit.u-hit.v)+t.n1*hit.u+t.n2*hit.v).unit();
 if(n.dot(cam)<0)n=n*-1;
 V p=o-cam*hit.t+n*.0003f;
 float occ=0,diff=0;
 Basis hemi(n),l(key);
 float phase=random01(),ph=random01(),r0=random01(),r1=random01();
 for(int i=0;i<pointCount;i++){
  float a=(i*.61803398875f+phase)*2*pi;
  float r=(i+r0)/pointCount;
  V dir=hemi.disk(a,sqrtf(r))+n*sqrtf(1-r);
  Hit h{.29f};
  if(trace<true>(Ray(p,dir),h))occ+=1.f/(1.f+h.t*7);
  else if(dir.y<0)occ+=.76f*sat(1.f+p.y/(.24f*dir.y));
  dir=(key+l.disk((i*.61803398875f+ph)*2*pi,.64f*sqrtf((i+r1)/pointCount))).unit();
  float inc=n.dot(dir);Hit k{1.7f};
  if(inc>0&&!trace<true>(Ray(p,dir),k))diff+=inc;
 }
 float ao=max(.08f,1.f-1.13f*(occ/pointCount));
 float direct=diff/pointCount;
 V light=(V{.55,.565,.625}+V{.15,.169,.195}*n.y+V{.12,.127,.145}*max(0.f,n.dot(fillLight)))*ao;
 light=light+V{.68,.648,.55}*direct+V{.53,.495,.47}*(ao*sat(n.dot(rim)));
 float spec=powf(sat(n.dot((cam+key).unit())),15.f)*direct*.071f;
 float edge=powf(1.f-sat(n.dot(cam)),3.f);
 spec+=.12f*edge*ao*(.6f+.4f*n.y);
 spec+=.036f*powf(sat(n.dot((cam+rim).unit())),18.f)*ao;
 V col=t.color*light+V{1,.995,.97}*spec;
 col=col+V{.015,.004,.001}*((1-ao)*ao);
 return col;
}
int main(int argc,char**argv){
 ifstream in(argv[1],ios::binary);Triangle t;
 while(in.read((char*)&t,sizeof(t))){
  tris.push_back({t.a.p,t.b.p-t.a.p,t.c.p-t.a.p,t.a.n,t.b.n,t.c.n,t.color,(t.a.p+t.b.p+t.c.p)*(1/3.f)});
 }
 if(!tris.size())return 2;
 W=atoi(argv[3]);H=atoi(argv[4]);float az=atof(argv[5])*pi/180,el=atof(argv[6])*pi/180;
 S=atoi(argv[7]);N=atoi(argv[8]);ortho=atof(argv[9]);cy=atof(argv[10]);cx=atof(argv[11]);
 xdir={cosf(az),0,-sinf(az)};cam={sinf(az)*cosf(el),sinf(el),cosf(az)*cosf(el)};ydir=cam.cross(xdir);
 key=(cam*.87f-xdir*.81f+ydir*1.19f).unit();rim=(cam*-.73f+xdir*.66f+ydir*.65f).unit();fillLight=(cam*.8f+xdir*.7f+ydir*.24f).unit();
 vector<Tri> feet;
 for(int i=12;i+2<argc;i+=3){Tri a{};a.color.x=-1;a.o={(float)atof(argv[i]),(float)atof(argv[i+1]),(float)atof(argv[i+2])};feet.push_back(a);}
 tris.insert(tris.begin(),feet.begin(),feet.end());build(feet.size(),tris.size());
 vector<unsigned char> data(W*H*3);
 atomic<int> line{0};vector<thread> threads;
 auto f=[&](){
  for(;;){
   int y=line++;if(y>=H)break;
   for(int x=0;x<W;x++){
    seed=unsigned((y*W+x+1)*2654435761U);V rgb{};
    for(int a=0;a<S;a++)for(int b=0;b<S;b++)
     rgb=rgb+sample(x+(b+.5f)/S,y+(a+.5f)/S,N);
    float grain=(random01()+random01()-1)*.32f;
    for(int i=0;i<3;i++){
     float val=rgb[i]/(S*S);
     val=val>.93f?.93f+.07f*(1-expf(-14.28571f*(val-.93f))):val;
     val=val>.0031308f?1.055f*powf(val,1/2.4f)-.055f:val*12.92f;
     data[3*(y*W+x)+i]=min(255.f,max(0.f,val*255+.5f+grain));
    }
   }
  }
 };
 for(int i=0;i<6;i++)threads.emplace_back(f);
 for(auto&th:threads)th.join();
 ofstream out(argv[2],ios::binary);out.write((char*)data.data(),data.size());
}
