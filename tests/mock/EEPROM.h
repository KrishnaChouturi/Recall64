#pragma once
#include <cstring>
struct MockEEPROM {
  uint8_t saved[4096]={}, data[4096]={};
  int commits=0;
  void begin(int n){assert(n<=4096); memcpy(data,saved,n);}
  uint8_t read(int i){return data[i];}
  void write(int i,uint8_t x){data[i]=x;}
  template<class T> void get(int i,T &v){memcpy(&v,data+i,sizeof(T));}
  template<class T> void put(int i,const T &v){memcpy(data+i,&v,sizeof(T));}
  bool commit(){memcpy(saved,data,sizeof data);++commits;return true;}
} EEPROM;
