const SLIDERS = [
  ["price","Price (Rs)",100,50000,100,v=>"Rs "+Number(v).toLocaleString("en-IN")],
  ["discount_pct","Discount (%)",0,70,5,v=>v+"%"],
  ["size_diff","Size vs buyer's usual (-2 smaller, +2 larger)",-2,2,1,v=>(v>0?"+":"")+v],
  ["product_return_rate","Product return rate",0,0.6,0.01,v=>Math.round(v*100)+"%"],
  ["review_rating","Average review rating",1,5,0.1,v=>v+" / 5"],
  ["size_complaints_pct","Reviews saying 'runs small/large' (%)",0,60,1,v=>v+"%"],
  ["quality_complaints_pct","Reviews with quality complaints (%)",0,60,1,v=>v+"%"],
  ["desc_mismatch","Photo/description mismatch score",0,1,0.01,v=>Number(v).toFixed(2)],
  ["cust_return_rate","Customer's past return rate",0,1,0.01,v=>Math.round(v*100)+"%"],
  ["cust_orders","Customer's past orders",0,60,1,v=>v],
  ["avg_days_to_return","Customer's usual days to return",0,30,1,v=>v+" days"],
  ["carrier_damage_rate","Carrier damage rate",0,0.3,0.005,v=>Math.round(v*1000)/10+"%"],
];
const PRESETS = {
  risky:{category:"Footwear",price:3500,discount_pct:30,size_diff:2,product_return_rate:.3,review_rating:3.4,size_complaints_pct:35,quality_complaints_pct:10,desc_mismatch:.2,cust_return_rate:.35,cust_orders:8,avg_days_to_return:3,carrier_damage_rate:.02},
  damage:{category:"Home",price:2400,discount_pct:10,size_diff:0,product_return_rate:.2,review_rating:3.9,size_complaints_pct:2,quality_complaints_pct:12,desc_mismatch:.15,cust_return_rate:.1,cust_orders:5,avg_days_to_return:12,carrier_damage_rate:.14},
  safe:{category:"Electronics",price:8000,discount_pct:0,size_diff:0,product_return_rate:.05,review_rating:4.6,size_complaints_pct:1,quality_complaints_pct:3,desc_mismatch:.05,cust_return_rate:.05,cust_orders:12,avg_days_to_return:12,carrier_damage_rate:.01},
};
const state = {category:"Apparel",price:1500,discount_pct:0,size_diff:0,product_return_rate:.1,review_rating:4,size_complaints_pct:5,quality_complaints_pct:5,desc_mismatch:.1,cust_return_rate:.1,cust_orders:5,avg_days_to_return:10,carrier_damage_rate:.02};
let lastProb = null, factorChart = null, causeChart = null, timer = null, seq = 0;
const $ = id => document.getElementById(id);
const rs = n => "Rs " + Number(n).toLocaleString("en-IN");

function buildSliders(){
  $("sliders").innerHTML = SLIDERS.map(([k,l,min,max,step]) =>
    `<div class="row"><div class="top"><span>${l}</span><b id="v_${k}"></b></div>
     <input type="range" id="s_${k}" min="${min}" max="${max}" step="${step}"></div>`).join("");
  SLIDERS.forEach(([k,,,,,fmt]) => $("s_"+k).addEventListener("input", e => {
    state[k] = Number(e.target.value); $("v_"+k).textContent = fmt(state[k]); schedule();
  }));
}
function syncInputs(){
  $("category").value = state.category;
  SLIDERS.forEach(([k,,,,,fmt]) => { $("s_"+k).value = state[k]; $("v_"+k).textContent = fmt(state[k]); });
}
function schedule(){ clearTimeout(timer); timer = setTimeout(predict, 200); }

async function predict(){
  const my = ++seq;
  try{
    const r = await fetch("/api/predict",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(state)});
    if(!r.ok) throw new Error(await r.text());
    const d = await r.json(); if(my !== seq) return; render(d);
  }catch(e){ $("prob").textContent = "Error"; console.error(e); }
}

function render(d){
  const pct = Math.round(d.probability*100);
  $("prob").textContent = pct+"%";
  $("band").textContent = d.band+" risk"; $("band").className = "badge "+d.band;
  const fg = $("g-fg"); fg.setAttribute("stroke-dasharray", pct+" 100");
  fg.style.stroke = {Low:"#15803D",Medium:"#B45309",High:"#B91C1C"}[d.band];
  $("cost").textContent = rs(d.cost_at_risk);
  $("delta").textContent = lastProb===null ? "-" : ((pct-Math.round(lastProb*100))>0?"+":"")+(pct-Math.round(lastProb*100))+" pts";
  lastProb = d.probability;
  $("causes").innerHTML = d.causes.map((c,i)=>`<div class="cause ${i==0&&d.band!="Low"?"main":""}"><div class="top"><span>${c.label}</span><span>${c.share}%</span></div><div class="bar"><i style="width:${c.share}%"></i></div></div>`).join("");
  const labels = d.factors.map(f=>f.label), data = d.factors.map(f=>f.impact);
  const colors = data.map(v=>v>=0?"#B91C1C":"#15803D");
  if(!factorChart){
    factorChart = new Chart($("factorChart"),{type:"bar",data:{labels,datasets:[{data,backgroundColor:colors}]},
      options:{indexAxis:"y",plugins:{legend:{display:false},tooltip:{callbacks:{label:c=>(c.raw>=0?"Raises":"Lowers")+" risk ("+c.raw+")"}}},scales:{x:{title:{display:true,text:"Lowers risk  <  >  Raises risk"}}}}});
  } else { factorChart.data.labels=labels; factorChart.data.datasets[0].data=data; factorChart.data.datasets[0].backgroundColor=colors; factorChart.update(); }
  $("suggestions").innerHTML = d.suggestions.map((s,i)=>`<div class="sug"><div class="head"><b>${s.title}</b><span class="pri ${s.priority}">${s.priority}</span></div>
    <p>${s.text}</p><div class="meta">Owner: ${s.owner}</div>
    ${s.patch?`<button data-i="${i}">Simulate this action</button>`:""}</div>`).join("");
  document.querySelectorAll(".sug button").forEach(b=>b.onclick=()=>{
    Object.assign(state, d.suggestions[b.dataset.i].patch); syncInputs(); predict();
  });
}

document.querySelectorAll(".presets button").forEach(b=>b.onclick=()=>{
  Object.assign(state, PRESETS[b.dataset.p]); lastProb=null; syncInputs(); predict();
});
$("category").addEventListener("change", e=>{ state.category = e.target.value; schedule(); });
document.querySelectorAll(".tab").forEach(t=>t.onclick=()=>{
  document.querySelectorAll(".tab").forEach(x=>x.classList.toggle("active",x===t));
  $("predict").classList.toggle("hidden",t.dataset.tab!=="predict");
  $("dash").classList.toggle("hidden",t.dataset.tab!=="dash");
  if(t.dataset.tab==="dash") loadDash();
});

async function loadDash(){
  const [d,m] = await Promise.all([fetch("/api/dashboard").then(r=>r.json()), fetch("/api/meta").then(r=>r.json())]);
  $("k1").textContent=d.kpis.scored; $("k2").textContent=d.kpis.high; $("k3").textContent=rs(d.kpis.at_risk);
  $("k4").textContent=m.metrics.roc_auc.toFixed(2);
  const labels=Object.keys(d.causes), data=Object.values(d.causes);
  if(causeChart) causeChart.destroy();
  causeChart=new Chart($("causeChart"),{type:"bar",data:{labels,datasets:[{label:"Orders at risk",data,backgroundColor:"#0F766E"}]},options:{plugins:{legend:{display:false}}}});
  $("tbl").querySelector("tbody").innerHTML=d.top_orders.map(o=>`<tr><td>${o.id}</td><td>${o.category}</td><td>${rs(o.price)}</td><td>${Math.round(o.probability*100)}%</td><td><span class="badge ${o.band}">${o.band}</span></td><td>${o.cause}</td><td>${rs(o.cost)}</td></tr>`).join("");
}

buildSliders(); syncInputs(); predict();
