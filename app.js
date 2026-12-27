'use strict';
const $ = sel => document.querySelector(sel);
const runs = $('#runs'), form = $('#benchmark'), notice = $('#notice');
const number = n => n.toLocaleString('id-ID');
const ms = n => n.toFixed(4).replace('.',',');
const average = series => series.reduce((sum, x)=>sum+x,0)/series.length;
const colors = ['#3065f5','#0cb399'];
let displayed = report.run;
let worker, processing = false;

function showGraph(stats) {
  for(const el of document.querySelectorAll('[data-stat]')) {
    el.textContent=number(stats[el.dataset.stat]);
  }
  const pct = count=>'('+(100*count/stats.vertices).toFixed(2).replace('.',',')+'%)';
  $('#outsidePct').textContent = pct(stats.outside);
  $('#isolatedPct').textContent = pct(stats.isolated);
  $('#density').textContent = stats.density.toFixed(5).replace('.',',');
  $('#verified').hidden = !stats.identical;
}

function drawPlot() {
  const {recursive,iterative}=displayed;
  const count=recursive.length;
  const plot=$('#plot');
  const width=plot.clientWidth, height=plot.clientHeight;
  if(!width || !height)return;
  const max=Math.max(...recursive,...iterative,0.0001);
  const magnitude=10**Math.floor(Math.log10(max/4));
  const step=[1,1.25,1.5,2,2.5,3,4,5,6,7.5,8,10].map(n=>n*magnitude).find(v=>v*4>=max)||10*magnitude;
  const top=Math.ceil(max/step)*step;
  const left=width<420?36:44, topPad=12, bottom=height-27;
  const available=width-left-8, band=available/count;
  const y=value=>bottom-(bottom-topPad)*value/top;
  const x=index=>left+band*(index+.5);
  const label=(px,py,txt,anchor='middle')=>'<text x="'+px+'" y="'+py+'" text-anchor="'+anchor+'">'+txt+'</text>';
  const svg=[];
  for(let i=0;i<=Math.round(top/step);i++) {
    const row=y(step*i);
    svg.push('<line x1="'+left+'" x2="'+(width-8)+'" y1="'+row+'" y2="'+row+'" stroke="'+(i?'#dce4f0':'#c4d0e0')+'" stroke-dasharray="'+(i?'4 4':'none')+'"/>');
    svg.push(label(left-10,row+4,number(+(step*i).toFixed(5)),'end'));
  }
  const every=Math.max(1,Math.ceil(24/band));
  for(let i=0;i<count;i++) {
    if((i===0 || (i+1)%every===0 || i===count-1) &&
       !(every>1 && i>0 && i<every && (i*band)<23) &&
       !(i<count-1 && (count-1-i)*band<23 && i>0)) {
      svg.push(label(x(i),height-5,number(i+1)));
    }
  }
  [recursive,iterative].forEach((data,k)=>{
    if(band<9) {
      const points=data.map((n,i)=>x(i)+','+y(n)).join(' ');
      svg.push('<polyline points="'+points+'" stroke="'+colors[k]+'" stroke-width="1.8" fill="none" stroke-linejoin="round"/>');
      return;
    }
    const size=Math.min(29,band*.307), gap=Math.min(5,band*.09);
    const round=Math.min(4, size*.23);
    data.forEach((n,i)=>{
      const bx=x(i)+(k?gap/2:-size-gap/2);
      const by=y(n),r=Math.min(round,bottom-by);
      const d='M'+bx+' '+bottom+' V'+(by+r)+' q0 '+(-r)+' '+r+' '+(-r)+' h'+(size-2*r)+' q'+r+' 0 '+r+' '+r+' V'+bottom+' Z';
      svg.push('<path d="'+d+'" fill="'+colors[k]+'"/>');
    });
  });
  plot.innerHTML='<svg viewBox="0 0 '+width+' '+height+'" aria-hidden="true">'+svg.join('')+'</svg>';
}
function displayResult(result) {
  displayed=result;
  const {recursive,iterative}=result;
  $('#count').textContent=number(recursive.length)+' pengujian';
  $('#avgRec').textContent=$('#meanRec').textContent=ms(average(recursive));
  $('#avgIter').textContent=$('#meanIter').textContent=ms(average(iterative));
  $('#rows').innerHTML=recursive.map((r,i)=>'<tr><th scope="row">'+number(i+1)+'</th><td>'+ms(r)+'</td><td>'+ms(iterative[i])+'</td></tr>').join('');
  $('.table-wrap').scrollTop=0;
  $('.table-wrap').classList.toggle('long',recursive.length>10);
  const source=result.os
    ?'Uji awal di '+result.os+' · Python '+result.version+' · '+result.cpus+' CPU logis · pandas '+result.pandas
    :'Uji di browser ini · Python '+result.version+' (Pyodide)'+(navigator.hardwareConcurrency?' · '+navigator.hardwareConcurrency+' CPU logis':'');
  $('#environment').textContent=source+' · Waktu pemrosesan awal data tidak dihitung.';
  drawPlot();
}
function message(text='',error=false) {
  notice.textContent=text;
  notice.classList.toggle('error',error);
  notice.hidden=!text;
}
function sync() {
  $('#minus').disabled=processing || runs.valueAsNumber<=1;
  $('#plus').disabled=processing || runs.valueAsNumber>=1000;
  $('#run').disabled=runs.disabled=processing;
  $('#run span').textContent=processing?'Menguji…':'Jalankan';
  $('#results').setAttribute('aria-busy',String(processing));
}
function failed(){
  worker?.terminate();
  worker=null;
  processing=false;
  sync();
  message('Python gagal dijalankan di browser ini. Hasil sebelumnya tetap ditampilkan. Coba muat ulang halaman dan jalankan lagi.',true);
}
function launch(count){
  processing=true;
  sync();
  message(worker?'Menjalankan kedua metode DFS…':'Memuat Python untuk menjalankan benchmark di browser ini…');
  try{
    if(!worker) {
      worker=new Worker('./worker.js');
      worker.onerror=failed;
      worker.onmessage=({data})=>{
        if(data.type==='start')message('Menjalankan '+number(runs.valueAsNumber)+' pengujian untuk setiap metode…');
        if(data.type==='failed')failed();
        if(data.type==='done'){
          processing=false;
          displayResult(data.result);
          sync();
          message();
        }
      };
    }
    worker.postMessage({runs:count,stats:report.stats});
  } catch(e) {failed()}
}
function handleEdit(){
  runs.removeAttribute('aria-invalid');
  message();
  sync();
}
runs.addEventListener('input',handleEdit);
for (const [name,direction] of [['minus',-1],['plus',1]]) {
  $('#'+name).onclick=()=>{
    const current=Number.isFinite(runs.valueAsNumber)?Math.trunc(runs.valueAsNumber):0;
    runs.value=Math.max(1,Math.min(1000,current+direction));
    handleEdit();
  };
}
form.onsubmit=e=>{
  e.preventDefault();
  if(processing)return;
  if(!runs.validity.valid || !Number.isInteger(runs.valueAsNumber)){
    runs.setAttribute('aria-invalid','true');
    message('Masukkan bilangan bulat dari 1 sampai 1.000.',true);
    runs.focus();
    return;
  }
  launch(runs.valueAsNumber);
};

showGraph(report.stats);
runs.value=displayed.recursive.length;
displayResult(displayed);
sync();
new ResizeObserver(drawPlot).observe($('#plot'));
