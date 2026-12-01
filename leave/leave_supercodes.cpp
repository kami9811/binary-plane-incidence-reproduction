#include <algorithm>
#include <cassert>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <vector>
int main(int argc,char**argv){
 if(argc!=3)return 2;std::ifstream in(argv[1]);std::ofstream out(argv[2]);int n,levels;in>>n>>levels;assert(n<=24);
 int cap=(n/6)*4;std::vector<uint8_t>positive(1u<<n);std::vector<uint32_t>words;
 for(uint32_t x=1;x<positive.size();x++){int w=__builtin_popcount(x);if(w<=cap&&!(w%4)){positive[x]=1;words.push_back(x);}}
 for(int level=0;level<levels;level++){int d,k;in>>d>>k;for(int idx=0;idx<k;idx++){
  std::vector<int>cols;for(int x=0;x<1<<d;x++){int m;in>>m;for(int i=0;i<m;i++)cols.push_back(x);}assert(cols.size()==n);
  std::vector<uint32_t>g(d);for(int j=0;j<d;j++)for(int i=0;i<n;i++)if(cols[i]>>j&1)g[j]|=1u<<i;
  std::vector<uint32_t>C{0};for(auto v:g){int s=C.size();for(int i=0;i<s;i++)C.push_back(v^C[i]);}
  std::rotate(C.begin(),C.begin()+1,C.end());uint64_t good=0;
  for(auto v:words){bool ok=true;for(auto c:C)if(!positive[v^c]){ok=false;break;}if(ok)good++;}
  assert(good%C.size()==0);out<<d<<" "<<idx<<" "<<good/C.size()<<"\n";
 }}
 assert(in);std::cout<<"PASS direct ambient-word count"<<std::endl;
}
