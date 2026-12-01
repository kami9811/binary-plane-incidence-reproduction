#include <algorithm>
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
 void insert(){
  V v(2*m);for(int i=0;i<m;i++){v[i]=t[i]-a[i];v[i+m]=a[i];}
  #ifndef ALL_PARENTS
  if(v[m]!=*std::max_element(v.begin()+1,v.end()))return;
  for(int p=1;p<2*m;p++)if(p!=m&&v[p]==v[m]&&more_parent(v,p,m))return;
  #endif
  if(!simple(v))return;
  out.insert(std::move(v));
 }
 void split(int i,int wt){
  if(wt>cap)return;
  if(i==(int)active.size()){
   if(!wt||wt%4)return;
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
 void cosets(){
  std::vector<U> rows(d),base(n),null(n);int pos=0;
  for(int x=0;x<m;x++)for(int j=0;j<t[x];j++,pos++)for(int k=0;k<d;k++)if(x>>k&1)rows[k]|=U(1)<<pos;
  C={0};for(U z:rows){assert(echelon(base,z)&&echelon(null,z));int old=C.size();for(int j=0;j<old;j++)C.push_back(C[j]^z);}
  std::vector<U> gens;for(int i=0;i<n;i++)if(!null[i]){
   U z=U(1)<<i;for(int j=0;j<n;j++)if(null[j]&&__builtin_parityll(null[j]&z))z^=U(1)<<j;
   if(echelon(base,z))gens.push_back(z);
  }
  assert((int)gens.size()==n-2*d);U z=0;
  for(U i=1;i<(U(1)<<gens.size());i++){
   z^=gens[__builtin_ctzll(i)];int w=__builtin_popcountll(z);
   if(!w||w%4||w>cap)continue;
   bool good=true;for(U v:C){int h=__builtin_popcountll(z^v);if(h>cap||!h){good=false;break;}}
   if(!good)continue;for(int j:active)a[j]=__builtin_popcountll(z&masks[j]);insert();
  }
 }
 void solve(){
  n=std::accumulate(t.begin(),t.end(),0);assert(n<=55);m=t.size();cap=4*(n/6);a.assign(m,0);masks.resize(m);int pos=0;uint64_t combinations=1;
  for(int i=0;i<m;i++)if(t[i]){active.push_back(i);masks[i]=((U(1)<<t[i])-1)<<pos;pos+=t[i];combinations*=t[i]+1;}
  if(combinations<(uint64_t(1)<<(n-2*d)))split(0,0);else cosets();
 }
};
int main(int argc,char**argv){
 if(argc!=4)return 2;std::ifstream in(argv[1]);std::ofstream out(argv[2]);int d=std::stoi(argv[3]);Children z;z.t.resize(1<<d);z.d=d;
 for(int&v:z.t)in>>v;assert(in);z.solve();
 for(auto&v:z.out){for(int x:v)out<<x<<" ";out<<"\n";}
}
