function makeRanker(d,inv){
 const {movies,users,denom}=d,n=Math.sqrt(inv.length);
 const ids=new Map(movies.map((m,i)=>[m.movieId,i]));
 const tags=movies.map(m=>m.genres.split('|').filter(g=>!g.startsWith('(')));
 const maxLikes=Math.max(...users.map(u=>u.length));
 const methods={hybrid:d.weights,ease:[1,0,0],similar:[0,1,0],popular:[0,0,1]};
 return (picks,mode,genre)=>{
  const selected=picks.map(id=>ids.get(id)),cold_start=!picks.length;
  const w=methods[cold_start?'popular':mode],z=new Float64Array(n);
  for(const i of selected)for(const u of users[i])for(let j=0;j<n;j++)z[j]+=inv[u*n+j];
  const cf=users.map((list,i)=>selected.includes(i)?0:list.reduce((a,j)=>a+z[j],0)/denom[i]);
  const max=Math.max(1e-9,...cf),rows=[];
  for(let i=0;i<movies.length;i++){
   if(selected.includes(i)||(genre&&!tags[i].includes(genre)))continue;
   let content=0;
   for(const k of selected){
    const overlap=tags[i].filter(g=>tags[k].includes(g)).length;
    content+=overlap/Math.sqrt(Math.max(1,tags[i].length*tags[k].length));
   }
   const pop=users[i].length/maxLikes;
   const components=cold_start?[0,0,pop]:[w[0]*cf[i]/max,w[1]*content/selected.length,w[2]*pop];
   rows.push({i,components,score:components.reduce((a,b)=>a+b,0)});
  }
  rows.sort((a,b)=>b.score-a.score);
  return {cold_start,results:rows.slice(0,10).map(({i,components})=>({...movies[i],likes:users[i].length,components}))};
 };
}
if(typeof module!=='undefined')module.exports=makeRanker;
