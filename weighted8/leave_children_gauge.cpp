#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <numeric>
#include <set>
#include <stdexcept>
#include <vector>
using V=std::vector<int>;using U=uint64_t;
struct Children{
 int d,n,m,cap;V t,active,a;std::vector<U>masks,C;std::set<V>out;
 bool more_parent(const V&v,int p,int best){
  int N=v.size();V aa(n+1),bb(n+1);
  for(int i=0;i<N;i++){
   if(i<(i^p))aa[v[i]+v[i^p]]++;
   if(i<(i^best))bb[v[i]+v[i^best]]++;
  }
  return std::lexicographical_compare(bb.rbegin(),bb.rend(),aa.rbegin(),aa.rend());
 }
 bool simple(const V&v){
  int N=v.size();std::vector<char>checked(N);
  for(int p=1;p<N;p++)if(v[p]==1&&!checked[p]){
   V dirs;for(int j=1;j<N;j++)if(j<(p^j)&&v[j]&&v[p^j])dirs.push_back(j);
   bool ok=false;
   for(int j:dirs){for(int h:dirs)if(j<h&&v[j^h]&&v[j^h^p]){
    for(int x:{p,j,h,j^h,j^p,h^p,j^h^p})checked[x]=1;ok=true;break;}
    if(ok)break;
   }
   if(!ok)return false;
  }
  return true;
 }
 struct LocalDomains{
  std::vector<std::vector<U>> dom;
  std::vector<int> ids;
  U simple_bits=0;
  int steps=0;
  bool extend(std::vector<std::vector<U>> all){
   // At a cutoff retain the parent as a possible projection.
   if(++steps>2500)return true;
   for(;;){
    bool change=false;
    for(int i=0;i<(int)all.size();i++){
     U mandatory=~U(0),possible=0;for(U v:all[i]){mandatory&=v;possible|=v;}
     for(int j=0;j<(int)all.size();j++)if(i!=j){
      bool must=mandatory&(U(1)<<ids[j]),can=possible&(U(1)<<ids[j]);
      auto&v=all[j];auto old=v.size();
      if(must||!can||all[i].size()==1){
       v.erase(std::remove_if(v.begin(),v.end(),[&](U z){
        bool adjacent=z&(U(1)<<ids[i]);
        return (must&&!adjacent)||(!can&&adjacent)||
         (all[i].size()==1 && z==all[i][0] && (z&~simple_bits)==0);
       }),v.end());
      }
      if(v.empty())return false;change|=v.size()!=old;
     }
    }
    if(!change)break;
   }
   int pick=-1;
   for(int i=0;i<(int)all.size();i++)if(all[i].size()>1&&(pick<0||all[i].size()<all[pick].size()))pick=i;
   if(pick<0)return true;
   for(U v:all[pick]){auto next=all;next[pick]={v};if(extend(std::move(next)))return true;}
   return false;
  }
 };
 bool projected_maximal(const V&v){
  int N=v.size();V ids(N,-1),support;for(int x=1;x<N;x++)if(v[x]){ids[x]=support.size();support.push_back(x);}
  LocalDomains g;
  for(int p:support)if(v[p]==1){
   g.ids.push_back(ids[p]);g.simple_bits|=U(1)<<ids[p];std::vector<U>values;V a;
   for(int x:support)if(x<(x^p)&&v[x^p])a.push_back(x);
   for(int y:a)for(int z:a)if(y<z&&v[y^z]&&v[y^z^p]){
    U plane=0;for(int h:{p,y,z,p^y,p^z,y^z,p^y^z})plane|=U(1)<<ids[h];values.push_back(plane);}
   std::sort(values.begin(),values.end());values.erase(std::unique(values.begin(),values.end()),values.end());
   if(values.empty())return false;g.dom.push_back(std::move(values));
  }
  return g.extend(g.dom);
 }

 bool parity_projection(const V&v){
  int N=v.size();using Row=std::array<U,5>;int d=__builtin_ctz(N);
  std::vector<std::vector<int>>at(N);std::vector<std::array<int,3>>L;V nz;
  for(int i=1;i<N;i++)if(v[i])nz.push_back(i);
  for(int a:nz)for(int b:nz)if(a<b&&b<(a^b)&&v[a^b]){
   int j=L.size();L.push_back({a,b,a^b});for(int p:{a,b,a^b})at[p].push_back(j);}
  int n=L.size();assert(n<320);std::vector<Row>P(n+1);
  auto addrow=[&](Row r){
   for(int k=4;k>=0;k--)while(r[k]){
    int j=k*64+63-__builtin_clzll(r[k]);if(!j)return false;
    if(!P[j][k]){P[j]=r;return true;}for(int h=0;h<=k;h++)r[h]^=P[j][h];
   }return true;
  };
  for(int p:nz){
   std::vector<Row>eq(d+1);eq[0][0]=v[p]&1;
   for(int j:at[p]){
    int q=N;for(int x:L[j])if(x!=p)q=std::min(q,x);int i=j+1;U bit=U(1)<<(i%64);eq[0][i/64]|=bit;
    for(int k=0;k<d;k++)if(q>>k&1)eq[1+k][i/64]|=bit;
   }
   for(auto&r:eq)if(!addrow(r))return false;
  }
  return true;
 }

 // Let S be the 1-saturating support of a minimum-rank counterexample in F2^8.
 // For each image point y all 2^(8-k) true points over y must be obtained as
 // zero, a singleton, or a sum of two distinct support points. Exactly 3s(P)
 // distinct pairs already land on P through the missing lines incident at P.
 bool saturating8(const V&v){
  const int N=(int)v.size(),fiber=256/N;
  assert(N<=256&&fiber>=1);V support(N),potential(N);
  for(int p=0;p<N;p++)support[p]=std::min(v[p],fiber-(p==0));
  potential[0]=1;
  for(int p=0;p<N;p++)if(support[p]){
   potential[p]+=support[p]-3*v[p];
   potential[0]+=support[p]*(support[p]-1)/2;
   for(int q=0;q<p;q++)potential[p^q]+=support[p]*support[q];
  }
  if(v[0]&&!support[0])return false;
  return *std::min_element(potential.begin(),potential.end())>=fiber;
 }

#include "weighted_saturation.inc"
 void insert(){
  V v(2*m);for(int i=0;i<m;i++){v[i]=t[i]-a[i];v[i+m]=a[i];}
  #ifndef ALL_PARENTS
  if(v[m]!=*std::max_element(v.begin()+1,v.end()))return;
  for(int p=1;p<2*m;p++)if(p!=m&&v[p]==v[m]&&more_parent(v,p,m))return;
  #endif
  #if defined(WEIGHTED_PREFIX)
  if(v[0]<6 || (v.size()==64 && v[0]>15))return;
  #ifndef NO_WEIGHTED_SATURATION
  if(!weighted_saturation(v))return;
  #endif
  #elif defined(WEIGHTED_FIRST_LIFT)
  if(v[0]<2 || v[0]>5 || v[m]<4 || v[m]>10)return;
  #ifndef NO_WEIGHTED_SATURATION
  if(!weighted_saturation(v))return;
  #endif
  #endif
  #ifdef SATURATING8
  if(!saturating8(v))return;
  #endif
  if(!simple(v))return;
  #ifdef PROJECTED_MAXIMAL
  if(!parity_projection(v)||!projected_maximal(v))return;
  #endif
  out.insert(std::move(v));
 }
 void split(int i,int wt){
  if(wt>cap)return;
  if(i==(int)active.size()){
   if(!wt||wt%4)return;
   U singular=0;for(int j:active)if(t[j]==1&&a[j])singular|=masks[j];
   for(U v:mandatory)if(__builtin_parityll(v&singular))return;
   for(int c=1;c<m;c++){
    int z=wt;for(int j:active)if(__builtin_parity(c&j))z+=t[j]-2*a[j];
    if(z<=0||z>cap||z%4)return;
   }
   insert();return;
  }
  int j=active[i];for(int b=0;b<=t[j];b++){a[j]=b;split(i+1,wt+b);}
 }
 bool echelon(std::vector<U>&P,U v){
  while(v){int j=63-__builtin_clzll(v);if(!P[j]){P[j]=v;return true;}v^=P[j];}return false;
 }
 std::vector<U>mandatory;
 void derive_checks(){
  V coord(m,-1);int pos=0;for(int j=0;j<m;j++){if(t[j]==1)coord[j]=pos;pos+=t[j];}
  std::vector<U>e(n);
  for(int p=1;p<m;p++)if(t[p]==1){
   V dirs;for(int j=1;j<m;j++)if(j<(j^p)&&t[j]&&t[j^p])dirs.push_back(j);
   std::vector<char>common(m,1);int nplanes=0;
   for(int y:dirs)for(int z:dirs)if(y<z&&t[y^z]&&t[y^z^p]){
    std::vector<char>present(m);for(int h:{p,y,z,p^y,p^z,y^z,p^y^z})present[h]=1;
    for(int h=1;h<m;h++)common[h]&=present[h];nplanes++;
   }
   if(!nplanes)continue;
   V points;for(int h=1;h<m;h++)if(common[h]&&coord[h]>=0)points.push_back(h);
   for(int k=1;k<(1<<(int)points.size());k++){
    int zero=0;U chk=0;for(int i=0;i<(int)points.size();i++)if(k>>i&1){zero^=points[i];chk^=U(1)<<coord[points[i]];}
    if(!zero&&echelon(e,chk))mandatory.push_back(chk);
   }
  }
 }

 void cosets(){
  std::vector<U> rows(d),base(n),null(n);int pos=0;
  for(int x=0;x<m;x++)for(int j=0;j<t[x];j++,pos++)for(int k=0;k<d;k++)if(x>>k&1)rows[k]|=U(1)<<pos;
  C={0};for(U z:rows){assert(echelon(base,z)&&echelon(null,z));int old=C.size();for(int j=0;j<old;j++)C.push_back(C[j]^z);}
  for(U z:mandatory)echelon(null,z);
  std::vector<U> gens;for(int i=0;i<n;i++)if(!null[i]){
   U z=U(1)<<i;for(int j=0;j<n;j++)if(null[j]&&__builtin_parityll(null[j]&z))z^=U(1)<<j;
   if(echelon(base,z))gens.push_back(z);
  }
  assert((int)gens.size()<=n-2*d);U z=0;
  for(U i=1;i<(U(1)<<gens.size());i++){
   z^=gens[__builtin_ctzll(i)];int w=__builtin_popcountll(z);
   if(!w||w%4||w>cap)continue;
   bool good=true;for(U v:C){int h=__builtin_popcountll(z^v);if(h>cap||!h){good=false;break;}}
   if(!good)continue;for(int j:active)a[j]=__builtin_popcountll(z&masks[j]);insert();
  }
 }
 // Add an existing code row to the extension to orient the splits at an
 // independent family of column types. Orthogonality determines the
 // parities of all final pivot splits, even when their orientation is fixed.
 V order, pivot, hi, lo, gauge_basis;std::vector<U> old_rows, orth_checks;
 std::vector<V> pivot_coords;std::vector<std::vector<U>> part_masks;
 void prepare_gauge(){
  V order0;for(int j:active)if(j)order0.push_back(j);
  std::sort(order0.begin(),order0.end(),[&](int u,int v){return (t[u]%2)!=(t[v]%2)?t[u]%2>t[v]%2:t[u]>t[v];});
  auto independent=[](V& base,int x){while(x){int k=31-__builtin_clz(x);if(!base[k]){base[k]=x;return true;}x^=base[k];}return false;};
  V bg(d);gauge_basis.assign(m,0);for(int x:order0)if(independent(bg,x))gauge_basis[x]=1;
  std::sort(order0.begin(),order0.end(),[&](int u,int v){return t[u]!=t[v]?t[u]<t[v]:u<v;});
  V bp(d);for(int j:order0)if(independent(bp,j))pivot.push_back(j);else order.push_back(j);
  V basis(m,-1);basis[0]=0;for(int k=0;k<d;k++)for(int j=0;j<m;j++)if(basis[j]>=0&&!(basis[j]&(1<<k)))basis[j^pivot[k]]=basis[j]^(1<<k);
  pivot_coords.resize(m);for(int k=0;k<m;k++){assert(basis[k]>=0);for(int i=0;i<d;i++)pivot_coords[k].push_back((basis[k]>>i)&1);}
  part_masks.resize(m);int pos=0;for(int j=0;j<m;j++){for(int b=0;b<=t[j];b++)part_masks[j].push_back(((U(1)<<b)-1)<<pos);pos+=t[j];}
  for(int u=0;u<m;u++){U row=0;for(int j:active)if(__builtin_parity(u&j))row|=masks[j];old_rows.push_back(row);}
  std::sort(old_rows.begin(),old_rows.end(),[](U x,U y){return __builtin_popcountll(x)>__builtin_popcountll(y);});
 }
 void finish_gauge(int i,int wt,U word,int syn){
  if(wt>cap)return;
  if(i==(int)pivot.size()){
   if(!wt||wt%4)return;
   for(U z:mandatory)if(__builtin_parityll(z&word))return;
   for(U r:old_rows){int h=__builtin_popcountll(word^r);if(!h||h>cap)return;}
   insert();return;
  }
  int j=pivot[i],first=lo[j];if((first&1)!=pivot_coords[syn][i])first++;
  for(int b=first;b<=hi[j];b+=2){a[j]=b;finish_gauge(i+1,wt+b,word|part_masks[j][b],syn);}
 }
 void begin_gauge(int i,int wt,U word,int syn){
  if(wt>cap)return;
  if(i==(int)order.size()){finish_gauge(0,wt,word,syn);return;}
  int j=order[i];for(int b=lo[j];b<=hi[j];b++){a[j]=b;begin_gauge(i+1,wt+b,word|part_masks[j][b],syn^((b&1)?j:0));}
 }
 void run_gauge(){
  prepare_gauge();lo.resize(m);hi.resize(m);int init=1,end=std::min(t[0],cap);
#ifdef FINAL_SPACE
  init=t[0];if(t[0]>n/7||t[0]<1)return;
#endif
#ifdef WEIGHTED_FIRST_LIFT
  init=std::max(4,t[0]-5);end=std::min(10,t[0]-2);
#endif
  for(int a0=init;a0<=end;a0++){
   bool ok=true;for(int j:active)if(j){lo[j]=std::max(0,t[j]-a0);hi[j]=std::min(a0,gauge_basis[j]?t[j]/2:t[j]);
#ifdef WEIGHTED_FIRST_LIFT
   lo[j]=std::max(0,t[j]-10);hi[j]=std::min(10,gauge_basis[j]?t[j]/2:t[j]);
#endif
if(lo[j]>hi[j])ok=false;}
   if(ok){a[0]=a0;begin_gauge(0,a0,part_masks[0][a0],0);}
  }
 }

 void solve(){
  n=std::accumulate(t.begin(),t.end(),0);assert(n<=55);m=t.size();cap=4*(n/6);a.assign(m,0);masks.resize(m);int pos=0;uint64_t combinations=1;
  for(int i=0;i<m;i++)if(t[i]){active.push_back(i);masks[i]=((U(1)<<t[i])-1)<<pos;pos+=t[i];combinations*=t[i]+1;}
  if(m>1&&2*t[0]<*std::max_element(t.begin()+1,t.end())){
#ifndef ALL_PARENTS
return;
#endif
}
  #ifndef NO_PENCIL_LIFTS
  derive_checks();
  #endif
  if(d<=2){split(0,0);return;}run_gauge();
 }
};
int main(int argc,char**argv){
 if(argc!=4)return 2;std::ifstream in(argv[1]);std::ofstream out(argv[2]);int d=std::stoi(argv[3]);Children z;z.t.resize(1<<d);z.d=d;
 for(int&v:z.t)in>>v;assert(in);z.solve();
 for(auto&v:z.out){for(int x:v)out<<x<<" ";out<<"\n";}
 return 0;
}
