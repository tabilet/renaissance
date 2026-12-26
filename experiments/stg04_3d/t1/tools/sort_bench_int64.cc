// Bench of the STG-04 canonical sort, the same algorithm as grid::Stg04SortParticlesCanonical
#include <cstdio>
#include <cstdlib>
#include <chrono>
#include <algorithm>
#include <sys/resource.h>
typedef double FLOAT; typedef long long PINT;
using std::min;
static int Before(const long long *t, const PINT *n, int a, int b){ if (t[a]!=t[b]) return t[a]<t[b]; return n[a]<n[b]; }
template <class T> static void Permute(T *v, const long long *idx, long long n, void *buf){ T *b=(T*)buf; for(long long i=0;i<n;i++) b[i]=v[idx[i]]; for(long long i=0;i<n;i++) v[i]=b[i]; }
int main(int argc, char **argv){
  long long n = atoll(argv[1]); int mode = atoi(argv[2]);  // 0 sorted, 1 shuffled
  FLOAT *pos[3]; double *vel[3]; for(int d=0;d<3;d++){pos[d]=new FLOAT[n]; vel[d]=new double[n];}
  double *mass=new double[n]; PINT *num=new PINT[n]; long long *type=new long long[n];
  for(long long i=0;i<n;i++){ type[i]= i < n/2 ? 1 : 3; num[i]= i % (n/2); mass[i]=i; for(int d=0;d<3;d++){pos[d][i]=i; vel[d][i]=i;} }
  if(mode){ srand(1); for(long long i=n-1;i>0;i--){ long long j=rand()%(i+1); std::swap(type[i],type[j]); std::swap(num[i],num[j]); std::swap(mass[i],mass[j]); for(int d=0;d<3;d++){std::swap(pos[d][i],pos[d][j]); std::swap(vel[d][i],vel[d][j]);} } }
  struct rusage r0; getrusage(RUSAGE_SELF,&r0);
  auto t0=std::chrono::steady_clock::now();
  int ordered=1; for(long long i=1;i<n;i++){ if(type[i-1]==type[i]&&num[i-1]==num[i]){puts("dup");return 1;} if(Before(type,num,i,i-1)){ordered=0;break;} }
  if(!ordered){
    long long *idx=new long long[n], *tmp=new long long[n]; for(long long i=0;i<n;i++) idx[i]=i; const long long N=n;
    for(long long w=1;w<N;w*=2) for(long long lo=0;lo<N;lo+=2*w){ long long mid=min(lo+w,N),hi=min(lo+2*w,N),a=lo,b=mid,k=lo;
      while(a<mid&&b<hi) tmp[k++]=Before(type,num,idx[b],idx[a])?idx[b++]:idx[a++]; while(a<mid) tmp[k++]=idx[a++]; while(b<hi) tmp[k++]=idx[b++]; for(k=lo;k<hi;k++) idx[k]=tmp[k]; }
    delete[] tmp;
    for(long long i=1;i<n;i++) if(type[idx[i-1]]==type[idx[i]]&&num[idx[i-1]]==num[idx[i]]){puts("dup");return 1;}
    void *buf=(void*)new char[8*(size_t)n];
    for(int d=0;d<3;d++){Permute(pos[d],idx,n,buf);Permute(vel[d],idx,n,buf);} Permute(mass,idx,n,buf); Permute(num,idx,n,buf); Permute(type,idx,n,buf);
    delete[](char*)buf; delete[] idx;
  }
  double s=std::chrono::duration<double>(std::chrono::steady_clock::now()-t0).count();
  struct rusage r1; getrusage(RUSAGE_SELF,&r1);
  for(long long i=1;i<n;i++) if(Before(type,num,i,i-1)){puts("not sorted");return 1;}
  printf("n=%lld mode=%s time=%.3f s maxrss_before=%ld MB maxrss_after=%ld MB extra=%ld MB (data %ld MB)\n", n, mode?"shuffled":"sorted", s, r0.ru_maxrss/1024, r1.ru_maxrss/1024, (r1.ru_maxrss-r0.ru_maxrss)/1024, (long)((size_t)n*(3*8+3*8+8+8+8))/1048576);
}
