#include <stdint.h>
int64_t step_1d(int64_t *st,int n,int steps){int64_t *r=st;
for(int s=0;s<steps;s+=1){int64_t d0=(r[0]-r[1])>>3; r[0]-=2*d0; r[1]+=d0;
#pragma GCC unroll 16
for(int i=2;i<32;i+=2){int64_t d=(r[i]-r[i+1])>>3;r[i]-=d;r[i+1]+=d;}
#pragma GCC unroll 16
for(int i=1;i<32;i+=2){int64_t d=(r[i]-r[i+1])>>3;r[i]-=d;r[i+1]+=d;}}

int64_t t=r[0];for(int i=1;i<33;i++)t+=2*r[i];return t;}
int64_t step_2d(int64_t *q,int n,int steps){int64_t g[17][17];for(int y=0;y<17;y++)for(int x=0;x<17;x++)g[y][x]=q[y*17+x];
for(int s=0;s<steps;s+=1){for(int y=0;y<17;y++){int64_t d0=(g[y][0]-g[y][1])>>3;g[y][0]-=2*d0;g[y][1]+=d0;for(int x=2;x<16;x+=2){int64_t d=(g[y][x]-g[y][x+1])>>3;g[y][x]-=d;g[y][x+1]+=d;}for(int x=1;x<16;x+=2){int64_t d=(g[y][x]-g[y][x+1])>>3;g[y][x]-=d;g[y][x+1]+=d;}}
for(int x=0;x<17;x++){int64_t d=(g[0][x]-g[1][x])>>3;g[0][x]-=2*d;g[1][x]+=d;}
for(int y=2;y<16;y+=2){
for(int x=0;x<17;x++){int64_t d=(g[y][x]-g[y+1][x])>>3;g[y][x]-=d;g[y+1][x]+=d;}}
for(int y=1;y<16;y+=2){
for(int x=0;x<17;x++){int64_t d=(g[y][x]-g[y+1][x])>>3;g[y][x]-=d;g[y+1][x]+=d;}}}
for(int y=0;y<17;y++)for(int x=0;x<17;x++)q[y*17+x]=g[y][x];
int64_t t=g[0][0];for(int x=1;x<17;x++)t+=2*g[0][x];for(int y=1;y<17;y++){t+=2*g[y][0];for(int x=1;x<17;x++)t+=4*g[y][x];}return t;}