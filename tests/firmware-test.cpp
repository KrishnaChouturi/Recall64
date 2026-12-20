#include "firmware/Recall64/Recall64.ino"
#include <set>
void tap(int key){handleKey(key);renderPage();}
int main(){
 setup();now=366511;tap(MODE_KEY);tap(BACK_KEY);tap(BACK_KEY);tap(REVEAL_KEY);tap(REVEAL_KEY);tap(GO_KEY);
 assert(level==1&&mode==TACTICS&&side==2&&games[gameIndex].cut%2);
 int first=gameIndex;
 int nextType=rotation[first];assert(EEPROM.commits==1);
 memset(played,0,sizeof played);memset(rotation,0,sizeof rotation);
 lastGame=-1;level=3;mode=side=0;seeded=false;page=MENU;
 setup();assert(lastGame==first&&mode==TACTICS&&side==2&&level==1&&rotation[first]==nextType);
 assert(played[first]);tap(GO_KEY);assert(gameIndex!=first && EEPROM.commits==2);
 tap(MODE_KEY);
 for(mode=0;mode<3;mode++)for(side=0;side<3;side++)for(level=0;level<3;level++){
  memset(played,0,sizeof played);
  int size=0;for(int j=0;j<GAME_COUNT;j++)size+=matches(j,level);
  for(int cycle=0;cycle<2;cycle++){
   std::set<int> seen;
   for(int j=0;j<size;j++){
    int prev=lastGame;
    startRound();renderPage();
    assert(page==PLAYING&&matches(gameIndex,level)&&seen.insert(gameIndex).second);
    assert(j||prev!=gameIndex);
    if(prev>=0 && games[prev].family==games[gameIndex].family)
     for(int k=0;k<GAME_COUNT;k++)if(matches(k,level)&&!seen.count(k))assert(games[k].family==games[prev].family);
   }
  }
 }
 for(int k=0;k<GAME_COUNT;k++){
  const Game& g=games[k];
  for(int z=0;z<3;z++){
   mode=COMBINED;gameIndex=k;level=g.level;questionIndex=z;
   cursor=option=0;reviewed=answered=showHint=false;page=PLAYING;
   for(int x=0;x<g.cut;x++){renderPage();assert(oled.middle==moveAt(g,x));handleKey(GO_KEY);}
   assert(page==THINK);renderPage();tap(REVEAL_KEY);
   for(int v=g.cut;v<g.length;v++){
    tap(GO_KEY);assert(page==SOLUTION&&oled.middle==moveAt(g,v));
   }
   tap(GO_KEY);assert(page==QUESTION);renderPage();
   for(int x=0;x<g.q[z].correct;x++)tap(GO_KEY);
   tap(REVEAL_KEY);assert(page==FEEDBACK&&wasRight);tap(GO_KEY);

   assert(page==FINISH);
  }
 }
 assert(correctCount==3*GAME_COUNT&&attempts==correctCount);
 tap(REVEAL_KEY);assert(page==STATS);tap(GO_KEY);assert(page==MENU);
 mode=COMBINED;level=0;side=1;tap(GO_KEY);
 while(page==PLAYING)tap(GO_KEY);
 tap(BACK_KEY);assert(reviewed);tap(GO_KEY);tap(GO_KEY);tap(BACK_KEY);assert(page==THINK);
 tap(GO_KEY);while(page==SOLUTION)tap(GO_KEY);
 assert(page==QUESTION);tap(REVEAL_KEY);assert(attempts==3*GAME_COUNT && reviews==1);
 EEPROM.saved[19]^=128;lastGame=-1;restoreHistory();assert(lastGame==-1);
 puts("All firmware question flows, 27 filter combinations and two complete draws per filter passed.");
}
