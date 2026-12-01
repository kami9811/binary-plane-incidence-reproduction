 // Parameter u[p] bounds the count of actual source support points
 // in a fiber. For t[p]>0 the least possible sum of the numbers of
 // distinct incident directions is at least 1, at least 3 if t[p]
 // is odd, and at least 5*k-2*t[p] for k support points.
 bool weighted_saturation(const V&v){
  const int N=v.size(),fiber=256/N;
  V u(N),cross(N),zero(N);
  for(int p=0;p<N;p++)u[p]=std::min(v[p],fiber-(p==0));
  if(N<=64)u[0]=std::min(u[0],v[0]-3);
  if(u[0]<0)return false;
  if(N==128)u[0]=std::min(u[0],1);
  for(int p=0;p<N;p++){
   if(u[p]<(v[p]+4)/5)return false;
   for(int q=1;q<p;q++)cross[p^q]+=u[p]*u[q];
  }
  int represented0=1;
  for(int p=0;p<N;p++)if(p)represented0+=u[p]*(u[p]-1)/2;
  auto lower=[&](int p,int k){
   if(!k)return 0;
   const int local_min=p==0&&N<=64?3:1;
   return std::max({local_min,(v[p]&1)?3:0,5*k-2*v[p]});
  };
  if(v[0]){
   int best=-1000;
   for(int k=(v[0]+4)/5;k<=u[0];k++)best=std::max(best,k*(k+1)/2-lower(0,k));
   represented0+=best;
  }
  if(represented0<fiber)return false;
  for(int p=1;p<N;p++){
   int best=-1000;
   for(int k=(v[p]+4)/5;k<=u[p];k++)
    best=std::max(best,(1+u[0])*k-lower(p,k));
   if(best+cross[p]<fiber)return false;
  }
  return true;
 }
