#include <stdint.h>
#include <string.h>
int dedup(uint32_t *a,int n){
 for(int k=n/2;k>=2;--k){
  int s=0;
  while(s+2*k<=n){
   int end=n-2*k;
   if(k>=4){
    while(s<=end){
     uint64_t x,y,z,t; memcpy(&x,a+s,8);memcpy(&y,a+s+k,8);memcpy(&z,a+s+k-2,8);memcpy(&t,a+s+2*k-2,8);
     if(((x^y)|(z^t))==0 && !memcmp(a+s,a+s+k,k*4))break;
     ++s;
    }
   }else{while(s<=end && memcmp(a+s,a+s+k,k*4))++s;}
   if(s>end)break;
   memmove(a+s+k,a+s+2*k,(n-s-2*k)*4);n-=k;
  }
 }
 return n;
}
