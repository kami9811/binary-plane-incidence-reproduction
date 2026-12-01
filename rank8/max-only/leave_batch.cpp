#define main children_entry
#include "leave_children_gauge.cpp"
#undef main
int main(int argc,char**argv){
 if(argc!=2)return 2;int d=std::stoi(argv[1]);int j;
 while(std::cin>>j){
  Children z;z.d=d;z.t.resize(1<<d);
  for(int&x:z.t)std::cin>>x;assert(std::cin);z.solve();
  for(auto&v:z.out){std::cout<<j;for(int x:v)std::cout<<" "<<x;std::cout<<"\n";}
 }
}
