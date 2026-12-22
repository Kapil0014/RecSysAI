const $=id=>document.getElementById(id);
let catalog=[],picks=[],revision=0;
function el(tag,text){
  const node=document.createElement(tag);
  node.textContent=text;
  return node;
}
function action(text,run){
  const b=el('button',text);
  b.onclick=run;
  return b;
}
function add(movie){
  if(picks.length>=10||picks.includes(movie.movieId))return;
  picks.push(movie.movieId);
  $('find').value='';
  refresh();
}
function search(){
  const q=$('find').value.toLowerCase().trim();
  const matches=catalog.filter(m=>!picks.includes(m.movieId)&&m.title.toLowerCase().includes(q));
  $('options').replaceChildren(...matches.slice(0,6).map(m=>action('+ '+m.title,()=>add(m))));
  if(!matches.length)$('options').textContent='No titles found.';
  if(picks.length===10)$('options').textContent='Remove a pick to add another.';
}
async function refresh(){
  const request=++revision;
  $('picks').replaceChildren(...picks.map(id=>action(catalog.find(m=>m.movieId===id).title+' ×',()=>{
    picks=picks.filter(i=>i!==id);refresh();
  })));
  search();
  $('results').replaceChildren();
  $('status').textContent='Ranking films…';
  try{
    const response=await fetch('/api/recommend',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({picks:picks.map(Number),genre:$('genre').value,mode:$('mode').value})});
    if(!response.ok)throw Error();
    const data=await response.json();
    if(request!==revision)return;
    $('heading').textContent=data.cold_start?'Popular films':'Your shortlist';
    $('status').textContent=data.cold_start?'Start with popular titles. Add a favorite to personalize.':
      'Based on '+picks.length+' selections · Open any breakdown to see its ranking signals.';
    if(!data.results.length)$('status').textContent='No remaining films in this genre.';
    data.results.forEach((m,i)=>{
      const row=el('article',''),info=el('div',''),why=el('details','');
      why.append(el('summary','Score breakdown'),el('p',['Collaborative','Genre','Popularity'].map((k,j)=>k+' '+m.components[j].toFixed(3)).join('  ·  ')));
      info.append(el('b',m.title),el('small',m.genres.split('|').join(' · ')+' / '+m.likes+' likes'),why);
      row.append(el('span',String(i+1).padStart(2,'0')),info);
      if(picks.length<10)row.append(action('+ Pick',()=>add(m)));
      $('results').append(row);
    });
  }catch{if(request===revision)$('status').textContent='Ranking failed. Check your server and try again.'}
}
async function init(){
  const data=await (await fetch('/api/catalog')).json();
  catalog=data.movies;
  data.genres.forEach(g=>$('genre').add(new Option(g,g)));
  $('benchmark').textContent=Object.entries(data.metrics).map(([k,v])=>k+' NDCG@10 '+v['ndcg@10'].toFixed(3)).join('  ·  ');
  $('demo').onclick=()=>{picks=['2571','260','1196','79132','589'];$('find').value='';$('genre').value='';$('mode').value='hybrid';refresh()};
  $('clear').onclick=()=>{picks=[];$('find').value='';$('genre').value='';$('mode').value='hybrid';refresh()};
  $('find').oninput=search;
  $('genre').onchange=$('mode').onchange=refresh;
  refresh();
}
init().catch(()=>$('status').textContent='Catalog unavailable. Start the API and reload.');
