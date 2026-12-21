using System;
using System.Collections.Generic;
using System.IO;
using System.Threading.Tasks;
using V=System.Numerics.Vector3;
using static System.MathF;
using static System.Numerics.Vector3;

public static class AresStudio {
 struct Triangle { public V p,e,f,n,c,mid; public int k; }
 struct Node { public V lo,hi;public int start,count,next; }
 static Triangle[] tris;
 static Node[] nodes;
 static int top,id,W,H;
 static V pos,dir,right,up,sun;
 static float lens;
 static V read(BinaryReader br)=>new V(br.ReadSingle(),br.ReadSingle(),br.ReadSingle());
 static float axis(V p,int d)=>d==0?p.X:d==1?p.Y:p.Z;
 static IComparer<Triangle>[] comp={Comparer<Triangle>.Create((a,b)=>a.mid.X.CompareTo(b.mid.X)),Comparer<Triangle>.Create((a,b)=>a.mid.Y.CompareTo(b.mid.Y)),Comparer<Triangle>.Create((a,b)=>a.mid.Z.CompareTo(b.mid.Z))};
 static int build(int a,int b){
  int n=top++;V lo=new V(1e6f),hi=-lo,m=lo,M=hi;
  for(int i=a;i<b;i++){ref var t=ref tris[i];lo=V.Min(lo,V.Min(t.p,V.Min(t.p+t.e,t.p+t.f)));hi=V.Max(hi,V.Max(t.p,V.Max(t.p+t.e,t.p+t.f)));m=V.Min(m,t.mid);M=V.Max(M,t.mid);}
  nodes[n]=new Node{lo=lo-new V(1e-5f),hi=hi+new V(1e-5f),start=a,count=b-a};
  if(b-a>6){var s=M-m;int d=s.X>s.Y?(s.X>s.Z?0:2):(s.Y>s.Z?1:2);
   float x=axis((M+m)*.5f,d);int cut=a;
   for(int j=a;j<b;j++)if(axis(tris[j].mid,d)<x){var t=tris[j];tris[j]=tris[cut];tris[cut++]=t;}
   if(cut==a||cut==b)cut=(a+b)/2;
   nodes[n].count=0;build(a,cut);build(cut,b);
  }nodes[n].next=top;return n;
 }
 static void load(string file,int mode){
  List<Triangle> buf=new List<Triangle>();
  using(var br=new BinaryReader(File.OpenRead(file))){
   while(br.BaseStream.Position<br.BaseStream.Length){
    int st=br.ReadByte(),kind=br.ReadByte();V color=new V(br.ReadByte(),br.ReadByte(),br.ReadByte())/255f;
    int nv=br.ReadInt32(),nf=br.ReadInt32();
    if(st!=0&&st!=mode){br.BaseStream.Position+=nv*12+nf*16;continue;}
    var vs=new V[nv];for(int i=0;i<nv;i++)vs[i]=read(br);
    void push(int a,int b,int c){
     V p=vs[a],e=vs[b]-p,f=vs[c]-p,n=Cross(e,f);
     if(n.LengthSquared()<1e-17f)return;
     buf.Add(new Triangle{p=p,e=e,f=f,n=Normalize(n),c=color*color,k=kind,mid=p+(e+f)*.3333333f});
    }
    for(int j=0;j<nf;j++){int a=br.ReadInt32(),b=br.ReadInt32(),c=br.ReadInt32(),d=br.ReadInt32();push(a,b,c);if(c!=d)push(a,c,d);}
   }
  }
  tris=buf.ToArray();nodes=new Node[tris.Length];top=0;build(0,tris.Length);
 }
 static int trace(V o,V v,ref float max,bool shadow){
  V inv=V.One/(v+new V(1e-18f));int hit=-1;
  for(int i=0;i<top;){
   ref Node node=ref nodes[i];V a=(node.lo-o)*inv,b=(node.hi-o)*inv,near=V.Min(a,b),far=V.Max(a,b);
   if(Max(Max(near.X,near.Y),Max(near.Z,0))>Min(Min(far.X,far.Y),Min(far.Z,max))){i=node.next;continue;}
   i++;
   for(int j=node.start;j<node.start+node.count;j++){
    ref Triangle t=ref tris[j];if(shadow&&t.k==1)continue;
    V p=Cross(v,t.f);float det=Dot(t.e,p);if(Abs(det)<1e-11f)continue;
    V w=o-t.p;float u=Dot(w,p)/det;if(u<0||u>1)continue;
    V q=Cross(w,t.e);float y=Dot(v,q)/det;if(y<0||y+u>1)continue;
    float len=Dot(t.f,q)/det;if(len<.00012f||len>=max)continue;
    max=len;hit=j;if(shadow)return j;
   }
  }return hit;
 }
 static float rand(ref uint s){s^=s<<13;s^=s>>17;s^=s<<5;return (s&16777215)*.000000059604645f;}
 static V ball(ref uint s){
  float a=rand(ref s)*6.283185f,z=rand(ref s)*2-1,r=Sqrt(1-z*z);return new V(r*Cos(a),r*Sin(a),z);
 }
 static float hash(int x,int y){
  uint h=unchecked((uint)(x*1973+y*9277+89173));h^=h>>16;h*=0x7feb352d;h^=h>>15;h*=0x846ca68b;h^=h>>16;return (h&65535)/65535f;
 }
 static float sat(float s)=>Max(0,Min(1,s));
 static float noise(float x,float y){
  int i=(int)Floor(x),j=(int)Floor(y);float u=x-i,v=y-j;u*=u*(3-2*u);v*=v*(3-2*v);
  return (1-v)*((1-u)*hash(i,j)+u*hash(i+1,j))+v*((1-u)*hash(i,j+1)+u*hash(i+1,j+1));
 }
 static V sky(V v,bool detail){
  float z=v.Z;float x=Atan2(v.Y,v.X);
  if(id==19){
   float u=v.X/(v.Z+.7f),w=v.Y/(v.Z+.7f);
   float veil=Exp(-36*Pow(w-u*.52f+.12f,2))*(.54f*noise(8*u,8*w)+.32f*noise(u*33,w*33)+.14f*noise(u*113,w*113));
   var c=new V(.002f,.008f,.029f)+new V(.023f,.081f,.132f)*veil+new V(.006f,.016f,.039f)*(1-v.Z);
   if(detail)for(int i=0;i<2;i++){
    float k=i==0?137:51,xx=k*u,yy=k*w;int a=(int)Floor(xx),b=(int)Floor(yy);
    float h=hash(a,b);if(h<.905f)continue;
    float dx=xx-a-.2f-hash(a+312,b)*.6f,dy=yy-b-.2f-hash(a,b-83)*.6f;
    float r=(dx*dx+dy*dy)*(i==0?1:3.6f);
    c+=new V(.77f,.9f,1)*(Exp(-320*r)+.027f*Exp(-21*r))*(h-.905f)*18;
   }
   return c;
  }
  V hor=new V(1.14f,.65f,.34f),zen=new V(.095f,.243f,.428f);
  float dust=noise(x*6,z*24)*.06f+noise(x*16,z*75)*.018f;
  V bg=Lerp(hor,zen,sat(1-Exp(-Max(0,z)*4.1f)))+new V(dust);
  if(detail){
   for(int i=0;i<4;i++){
    float y=.018f-i*.039f+.052f*noise(x*7+i*17,i+6)+.016f*noise(x*32+9,i)+.009f*noise(x*146,i);
    if(z<y)bg=Lerp(new V(.65f,.327f,.18f),new V(.23f,.083f,.043f),i*.32f)+new V(.04f*noise(x*66,z*72));
   }
   if(z<-.102f)bg=new V(.36f,.126f,.061f)*(.9f+.2f*noise(x*40,z*138));
  }
  return bg;
 }
 static V shade(V v,ref uint seed,int ao){
  V o=pos,filter=V.One,add=V.Zero;
  for(int j=0;j<8;j++){
   float depth=130;int h=trace(o,v,ref depth,false);if(h<0)return add+filter*sky(v,true);
   ref var t=ref tris[h];V n=Dot(t.n,v)>0?-t.n:t.n,p=o+depth*v;o=p+v*.0004f;
   if(t.k==1){
    float fres=.019f+.29f*Pow(1+Dot(v,n),4);
    add+=filter*(id==19?new V(.029f,.09f,.13f):new V(.1f,.39f,.52f))*fres*(id==5?2.3f:1);
    filter*=id==5?new V(.69f,.94f,.98f):new V(.885f,.956f,.983f);
    continue;
   }
   V s=p+n*.00049f,l=Normalize(sun+ball(ref seed)*.031f);
   float nl=Max(0,Dot(n,l)),max=60;
   float direct=(nl>0&&trace(s,l,ref max,true)<0)?nl:0;
   float occ=0;
   for(int i=0;i<ao;i++){
    V r=Normalize(n+ball(ref seed));max=.82f;
    if(trace(s,r,ref max,true)>=0)occ+=(1-max/.82f);
   }
   float vis=1-.90f*occ/ao;
   V c=t.c;
   if(t.k==4){
    float val=.69f+.32f*noise(p.X*.6f,p.Y*.6f)+.16f*noise(p.X*6,p.Y*6)+.18f*noise(p.X*33,p.Y*33);
    c*=new V(.76f,.52f,.51f)*val;
   }
   if(t.k==5)c=new V(1,.135f,.009f);
   if(t.k==6)c*=new V(1,1.74f,1.08f);
   float top=.5f+.5f*n.Z;
   V amb=Lerp(new V(.30f,.205f,.175f),new V(.30f,.47f,.73f),top);
   if(id==19)amb=Lerp(new V(.37f,.55f,.78f),new V(.21f,.29f,.43f),top);
   if(id==15)amb+=new V(.27f,.177f,.12f);
   V warm=id==19?new V(.81f,.99f,1.21f):new V(1.34f,.986f,.716f);
   V col=c*(amb*vis+warm*direct);
   V refl=Reflect(v,n);
   float edge=Pow(1+Dot(n,v),4);
   if(t.k==2||t.k==7||t.k==5){
    bool metal=t.k==2;
    float shine=Pow(sat(Dot(refl,sun)),metal?92:38)*(metal?.86f:.12f);
    float rim=Pow(sat(Dot(refl,Normalize(new V(-.7f,.7f,.47f)))),32);
    col+=vis*(new V(.42f,.73f,1)*(edge*(metal?.23f:.07f)+rim*(metal?.34f:.045f))+warm*shine*Min(1,direct*5));
    if(metal)col+=c*vis*(.11f+.24f*Abs(refl.Z));
   }
   if(t.k==3)col+=c*2.6f+new V(.32f,.105f,.021f);
   if(id==19&&t.k==5)col+=c*.44f;
   if(id!=19)col*=new V(.81f,.86f,.93f);
   if(id==19&&t.k==2)col+=c*.10f+new V(.12f,.23f,.43f)*Pow(sat(Dot(refl,Normalize(new V(-.3f,.2f,-.94f)))),14);
   float fade=sat((Distance(pos,p)-29)/395);
   return add+filter*Lerp(col,new V(.8f,.45f,.29f),fade);
  }return add+filter*sky(v,true);
 }
 static byte encode(float c){
  c=Max(0,c);float a=c*(1.96f*c+.16f)/(c*(1.86f*c+.66f)+.165f);
  return (byte)(255*Sqrt(sat(a)));
 }
 public static byte[] Render(string file,int view,int width,int aa,int ao){
  W=width;H=width*9/16;id=view;
  load(file,view==19||view==5?1:2);
  V target;
  switch(view){
   case 19:pos=new V(12.545584f,0,8.51f);target=pos+new V(.18f,0,1.78f);lens=16;break;
   case 15:pos=new V(1.42f,-3.26f,15.8f);target=new V(-.66f,.24f,15.37f);lens=19;break;
   case 5:pos=new V(17,7,9);target=new V(8,17,1.6f);lens=32;break;
   case 17:pos=new V(-17,-32,20);target=new V(-1,.2f,8);lens=32;break;
   default:pos=new V(-8.48f,-6.6f,8.56f);target=new V(-5.99f,0,6.42f);lens=24;break;
  }
  dir=Normalize(target-pos);right=Normalize(Cross(dir,UnitZ));up=Cross(right,dir);
  sun=Normalize(view==19?new V(.65f,.87f,-.44f):view==15?new V(-.65f,.94f,.23f):view==5?new V(.87f,-.34f,.78f):new V(-.68f,-.93f,.71f));
  byte[] pixels=new byte[W*H*4];
  Parallel.For(0,H,new ParallelOptions{MaxDegreeOfParallelism=22},y=>{
   for(int x=0;x<W;x++){
    uint seed=unchecked((uint)(x+y*W+17)*2654435761u);V c=V.Zero;
    for(int i=0;i<aa;i++)for(int j=0;j<aa;j++){
     float u=(2*(x+(i+rand(ref seed))/aa)-W)/H,w=(H-2*(y+(j+rand(ref seed))/aa))/H;
     c+=shade(Normalize(dir+(right*u+up*w)*(12f/lens)),ref seed,ao);
    }
    float a=(x*2f/W-1),b=(y*2f/H-1);c*=((1-.105f*(a*a+b*b))/(aa*aa));
    int p=(x+y*W)*4;pixels[p]=encode(c.Z);pixels[p+1]=encode(c.Y);pixels[p+2]=encode(c.X);pixels[p+3]=255;
   }
  });return pixels;
 }
}
