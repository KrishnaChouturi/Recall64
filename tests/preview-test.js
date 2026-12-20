const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('wokwi/Recall64.html','utf8');
const state=new Map(),storage={setItem(k,v){state.set(k,v)},getItem(k){return state.get(k)}};
const elements={},ctx={assert,localStorage:storage,document:{body:{classList:{toggle(){}}},getElementById(id){return elements[id]||={style:{},setAttribute(){},scrollIntoView(){}}},addEventListener(){}}};
const code=html.split('<script>')[1].split('</script>')[0];
vm.runInNewContext(code,ctx);
const reloaded={document:ctx.document,localStorage:storage,assert};
vm.runInNewContext('mode=2;level=1;side=2;launch()',ctx);
vm.runInNewContext(code,reloaded);
vm.runInNewContext('assert(mode===2&&level===1&&side===2&&last>=0&&played[last]);const prev=last;launch();assert(id!==prev)',reloaded);
vm.runInNewContext(code+';launch();assert(!historyOK)',{document:ctx.document,assert});
vm.runInNewContext(code+';launch();assert(!historyOK)',{document:ctx.document,assert,localStorage:{getItem(){return "bad"},setItem(){throw Error("disabled")}}});

vm.runInNewContext(`
let starts=new Set();
for(let j=0;j<32;j++){played.fill(0);last=-1;launch();starts.add(id)}
assert(starts.size>1);
for(let m=0;m<3;m++)for(let d=0;d<3;d++)for(let c=0;c<3;c++){
 configure('mode',m);configure('level',d);configure('side',c);
 played.fill(0);
 const n=eligible().length;assert(n>0);
 for(let rep=0;rep<2;rep++){
  const drawn=new Set();
  for(let t=0;t<n;t++){
   const previous=last;start();
   assert(g.level===d&&(!c||g.pause%2===c-1)&&!drawn.has(id));
   assert(t||previous!==id);drawn.add(id)
  }
 }
 for(let t=0;t<50&&page==='moves';t++)act('n');
 if(m!==0){assert.equal(page,'think');act('r');act('n');assert.equal(i,g.pause);
  for(let x=g.pause;x<g.moves.length;x++){assert.equal(page,'solution');assert.equal(i,x);act('n')}}
 if(m!==1){assert.equal(page,'quiz');act('r');act('n')}
 assert.equal(page,'done');act('n');assert.equal(page,'moves');
 assert(g.level===d&&(!c||g.pause%2===c-1)&&mode===m);act('m');
}
mode=0;level=3;side=2;skill=streak=0;
for(let j=0;j<4;j++){
 start();while(page==='moves')act('n');
 option=(q.correct+(j>=2?1:0))%4;act('r');act('n');act('b');
 assert.equal(skill,[0,1,1,0][j])
}
`,ctx);
console.log('Random first games, fixed filters, reshuffles, next game and Auto passed.');
