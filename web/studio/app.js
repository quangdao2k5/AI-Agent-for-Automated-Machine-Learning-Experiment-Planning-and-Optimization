"use strict";
const $ = id => document.getElementById(id);
const names = {macro_f1:"Macro-F1", recall:"Recall", precision:"Precision", accuracy:"Accuracy"};
const help = {macro_f1:"Cân bằng điểm F1 của cả hai lớp.", recall:"Ưu tiên tìm được nhiều mẫu thuộc lớp dương.", precision:"Ưu tiên độ chính xác của các dự đoán dương.", accuracy:"Tối đa tỷ lệ dự đoán đúng trên toàn bộ mẫu."};
const statusNames = {running:"Đang chạy",done:"Hoàn tất",error:"Gián đoạn",budget_exhausted:"Dừng theo trần API"};
const esc = value => String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const num = (x,n=4) => Number(x).toLocaleString("vi-VN",{minimumFractionDigits:n,maximumFractionDigits:n});
const money = x => num(x,8)+" USD";
let upload, filename, timer, routeVersion=0, uploadVersion=0;
function options(select, values, labels={}) {
  select.replaceChildren(...values.map(v=>new Option(labels[v]||v,v)));
}
function error(msg) { $("error").textContent=msg; $("error").hidden=!msg; if(msg)$("error").scrollIntoView({block:"nearest"}); }
async function api(path,init) {
  const res=await fetch(path,init);
  const data=await res.json();
  if(!res.ok) throw Error(data.error||"Gặp lỗi khi kết nối.");
  return data;
}
function fields() {
  const col=$("label").value;
  options($("positive"),upload.binary[col]);
  const labels=upload.binary[col];
  $("positive").value=labels.includes("malignant")?"malignant":labels.includes("1")?"1":labels[1];
  $("excludes").replaceChildren(...upload.columns.filter(c=>c!==col).map(c=>{
    const line=document.createElement("label"), input=document.createElement("input");
    input.type="checkbox";input.value=c;line.append(input,document.createTextNode(c));return line;
  }));
}
async function openFile(blob,name) {
  const v=++uploadVersion;
  $("start").disabled=true; $("fields").hidden=true; upload=null;error(""); $("fileName").textContent="Đang đọc dữ liệu…";
  try {
    const parsed=await api("/api/upload",{method:"POST",headers:{"X-Studio":"local"},body:blob});
    if(v!==uploadVersion)return;
    upload=parsed;filename=name;
    $("fileName").textContent=name;$("fileInfo").textContent=upload.rows+" hàng · "+upload.columns.length+" cột";
    options($("label"),Object.keys(upload.binary));
    $("label").value=Object.keys(upload.binary).at(-1);
    fields();$("fields").hidden=false;$("start").disabled=false;
  } catch(e){if(v===uploadVersion){error(e.message);$("fileName").textContent="Chọn lại tệp CSV";$("fileInfo").textContent="CSV UTF-8 · Hai lớp · Đặc trưng số";}}
}
$("file").onchange=e=>{if(e.target.files[0])openFile(e.target.files[0],e.target.files[0].name);};
$("drop").ondragover=e=>e.preventDefault();
$("drop").ondrop=e=>{e.preventDefault();if(e.dataTransfer.files[0])openFile(e.dataTransfer.files[0],e.dataTransfer.files[0].name);};
$("sample").onclick=async()=>{try {const r=await fetch("/sample.csv");if(!r.ok)throw Error("Không đọc được dữ liệu mẫu.");await openFile(await r.blob(),"Breast Cancer Wisconsin.csv");}catch(e){error(e.message);}};
$("label").onchange=fields;
function objective(){
  const old=$("secondary").value;
  const keys=Object.keys(names).filter(m=>m!==$("metric").value);
  options($("secondary"),keys,names);
  $("secondary").value=keys.includes(old)?old:keys.includes("precision")?"precision":keys[0];
  $("metricNote").textContent=help[$("metric").value];
  $("targetBox").hidden=$("target").disabled=$("mode").value!=="target";
  $("sideBox").hidden=$("minimum").disabled=!$("sideOn").checked;
}
options($("metric"),Object.keys(names),names);
for(const id of ["metric","mode","sideOn"])$(id).onchange=objective;
objective();
$("form").onsubmit=async e=>{
  e.preventDefault();if(!upload)return;
  error("");$("start").disabled=true;
  try{
    const opts={upload:upload.id,name:filename,label:$("label").value,positive:$("positive").value,metric:$("metric").value,
      mode:$("mode").value,target:$("target").value,secondary:$("sideOn").checked?$("secondary").value:null,
      minimum:$("minimum").value,exclude:[...$("excludes").querySelectorAll(":checked")].map(x=>x.value)};
    const {id}=await api("/api/runs",{method:"POST",headers:{"X-Studio":"local","Content-Type":"application/json"},body:JSON.stringify(opts)});
    location.hash="run/"+id;
  }catch(e){error(e.message);}finally{$("start").disabled=!upload;}
};
function describe(g) {
  return (g.mode==="maximize"?"Tối đa ":"Đạt ")+names[g.metric]+(g.mode==="target"?" ≥ "+num(g.target,2):"")+
         (g.secondary?" · "+names[g.secondary]+" ≥ "+num(g.minimum,2):"");
}
function metricsLine(v) {
  return Object.keys(names).map(k=>names[k]+" "+num(v[k])).join(" · ");
}
function groupLabel(key){
  const [kind,profile]=key.split("__");
  return ({maximize:"Maximize",target_lower_gap:"Target thấp",target_higher_gap:"Target cao"})[kind]+" · "+(profile==="numeric"?"A":"B");
}
function batchEvidence(d){
  if(!d.feedback)return "";
  const f=d.feedback, metric=names[f.metric], leader=f.leader;
  const show=p=>esc(p.id)+" · "+metric+" "+num(p.values[f.metric],4)+(p.meets_secondary?"":" (chưa đạt điều kiện phụ)");
  let html='<p><b>Dẫn đầu theo mục tiêu CV</b> · '+show(leader)+
    (f.leader_ids.length>1?' · '+f.leader_ids.length+' cấu hình đồng hạng':'')+'</p>';
  if(f.batch_best)html+='<p><b>Tốt nhất trong nhóm vừa chạy</b> · '+show(f.batch_best)+'</p>';
  if(d.stage==="search"&&d.plan.expected_min_score!=null)
    html+='<p><b>Kỳ vọng cho biến thể mới cùng họ</b> · '+metric+' ≥ '+num(d.plan.expected_min_score,4)+'</p>';
  const check=d.outcome;
  if(check){
    const labels={met:"Đạt",missed:"Chưa đạt",incomplete:"Nhóm chạy dở",not_evaluable:"Chưa đủ dữ kiện"};
    html+='<p><b>Đối chiếu kỳ vọng sau khi chạy</b> · '+labels[check.status]+
      (check.expected_min_score==null?'':' · '+metric+' '+esc(check.operator)+' '+num(check.expected_min_score,4))+
      (check.best_variant?' · Biến thể tốt nhất cùng họ: '+show(check.best_variant):'')+'</p>';
  }
  return html;
}
function draw(s){
  const m=s.goal.metric, stat=(k,v)=>'<div><small>'+k+'</small><strong>'+v+'</strong></div>';
  $("runTitle").textContent=s.name;$("runSubtitle").textContent=describe(s.goal)+" · "+s.label+" · Lớp dương "+s.positive;
  $("progress").innerHTML='<article><span class="chip">'+statusNames[s.status]+'</span><h3>'+esc(s.activity)+'</h3><progress max="24" value="'+s.trials.length+'"></progress><small>'+s.trials.length+' / 24 cấu hình · '+s.calls+' lần gọi GPT</small></article>';
  const eligible=s.trials.filter(t=>!s.goal.secondary||t.values[s.goal.secondary]>=s.goal.minimum);
  const best=eligible.length?Math.max(...eligible.map(t=>t.values[m])):null;
  const stats='<div class="statgrid">'+stat("Điểm CV tốt nhất đủ điều kiện",best===null?"—":num(best))+stat("LR khởi tạo · CV ở ngưỡng 0,50",s.baseline?num(s.baseline[m]):"…")+stat("Nhóm và trần API",s.group?groupLabel(s.group)+" / "+num(s.cap,3)+" USD":"Đang đo LR")+stat("Chi phí tính vào ngân sách",money(s.charged))+'</div>';
  const open=new Set([...$("output").querySelectorAll("details[open]")].map(d=>d.id));
  const trials=s.trials.map((t,i)=>{
    const rows=t.repeats.map((r,j)=>'<p>CV '+(j+1)+' · '+metricsLine(r)+'<br>TP '+r.TP+' · FP '+r.FP+' · FN '+r.FN+' · TN '+r.TN+'</p>').join("");
    return '<details id="trial'+i+'"><summary><b>Lượt '+(i+1)+' · '+esc(t.id)+'</b> — '+num(t.values[m])+
      '</summary><p>Ngưỡng '+num(t.cutoff,2)+' · '+metricsLine(t.values)+'</p>'+rows+'<pre>'+esc(JSON.stringify(t.config,null,2))+'</pre></details>';
  }).join("");
  const decisions=s.decisions.map((d,i)=>{
    const anchor=s.trials.find(t=>t.id===d.plan.choice);
    const role=d.plan.choice_role==="leader"?" (dẫn đầu CV)":d.plan.choice_role==="alternative"?" (thử phương án khác)":"";
    const next=anchor?s.trials.slice(d.after,d.after+8).filter(t=>t.config.model_id===anchor.config.model_id):[];
    const outcome=next.map(t=>esc(t.id)+" → "+num(t.values[m])).join(" · ");
    const options=d.choices?'<details id="choices'+i+'"><summary>'+
      (d.choices.length===1?"Python chỉ cho phép một lựa chọn":"GPT được chọn trong "+d.choices.length+" phương án")+
      '</summary><p>'+d.choices.map(esc).join(" · ")+'</p>'+
      Object.entries(d.measurements||{}).map(([id,values])=>'<p>'+esc(id)+' · '+metricsLine(values)+'</p>').join("")+'</details>':"";
    return '<article class="trace"><span class="chip">GPT · Sau lượt '+d.after+'</span><h3>'+esc(d.purpose)+'</h3><p><b>Chọn '+esc(d.plan.choice)+role+'</b> · '+esc(d.plan.reason)+'</p><p><b>Kỳ vọng</b> · '+esc(d.plan.expectation)+'</p><p><b>Bằng chứng '+esc(d.plan.evidence)+'</b> · '+metricsLine(d.evidence)+'</p>'+
      batchEvidence(d)+options+(outcome?'<p><b>Biến thể cùng họ được đo tiếp</b> · '+outcome+'</p>':'')+'</article>';
  }).join("");
  let final="";
  if(s.selected){
    const test=s.test;
    const testChecks=[];
    if(test && s.goal.mode==="target")testChecks.push(names[m]+" trên test "+(test[m]>=s.goal.target?"đạt":"thấp hơn")+" mức "+num(s.goal.target,2));
    if(test && s.goal.secondary)testChecks.push(names[s.goal.secondary]+" trên test "+(test[s.goal.secondary]>=s.goal.minimum?"đạt":"thấp hơn")+" mức "+num(s.goal.minimum,2));
    final='<article class="trace"><span class="chip">Kết quả đã khóa</span><h2>'+esc(s.winner)+' · Ngưỡng '+num(s.selected.cutoff,2)+'</h2><p>'+esc(s.stop)+'</p><p>CV · '+metricsLine(s.selected.values)+'</p>'+
      (s.goal.secondary?'<p>Điều kiện phụ trên CV: '+(s.feasible?'đạt':'chưa có cấu hình đạt')+'.</p>':'')+
      (test?'<h3>Test độc lập · '+num(test[m])+' '+names[m]+'</h3><p>'+s.test_rows+' mẫu · '+metricsLine(test)+'</p><p>TP '+test.TP+' · FP '+test.FP+' · FN '+test.FN+' · TN '+test.TN+'</p>':'')+
      (testChecks.length?'<p><b>'+testChecks.join(' · ')+'.</b></p>':'')+'<small>Chi phí theo usage '+money(s.usage)+'</small></article>';
  }
  $("output").innerHTML=stats+final+decisions+(trials?'<article><h2>Lịch sử thí nghiệm</h2>'+trials+'</article>':'');
  for(const d of $("output").querySelectorAll("details"))if(open.has(d.id))d.open=true;
}
async function route(){
  const version=++routeVersion;clearTimeout(timer);error("");
  const hash=location.hash.slice(1), match=/^run\/([a-f0-9]{32})$/.exec(hash);
  const page=match?"run":hash==="history"?"history":"setup";
  for(const id of ["setup","history","run"])$(id).hidden=id!==page;
  $("navNew").classList.toggle("active",page==="setup");$("navHistory").classList.toggle("active",page!=="setup");
  try{
    if(page==="history"){
      const list=await api("/api/history");
      if(version!==routeVersion)return;
      $("historyList").innerHTML=list.length?list.map(s=>'<article class="historyrow"><div><h3>'+esc(s.name)+'</h3><small>'+esc(describe(s.goal))+' · '+statusNames[s.status]+'</small></div><a href="#run/'+s.id+'">Xem phiên →</a></article>').join(""):'<article>Chưa có phiên nào. Chọn “Tạo thực nghiệm” để bắt đầu.</article>';
    }else if(match){
      $("output").replaceChildren();$("progress").textContent="Đang tải phiên…";
      const poll=async()=>{try{const s=await api("/api/runs/"+match[1]);if(version!==routeVersion)return;draw(s);if(s.status==="running")timer=setTimeout(poll,1400);}catch(e){if(version===routeVersion){error(e.message);timer=setTimeout(poll,5000);}}};await poll();
    }
  }catch(e){error(e.message);}
}
$("navNew").onclick=()=>{location.hash="new";};$("navHistory").onclick=()=>{location.hash="history";};
window.addEventListener("hashchange",route);route();
