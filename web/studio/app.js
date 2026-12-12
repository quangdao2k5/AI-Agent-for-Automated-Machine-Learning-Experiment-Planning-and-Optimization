"use strict";
const $ = id => document.getElementById(id);
const names = {macro_f1:"Macro-F1", recall:"Recall", precision:"Precision", accuracy:"Accuracy"};
const help = {macro_f1:"Cân bằng điểm F1 của cả hai lớp.", recall:"Ưu tiên tìm được nhiều mẫu thuộc lớp dương.", precision:"Ưu tiên độ chính xác của các dự đoán dương.", accuracy:"Tối đa tỷ lệ dự đoán đúng trên toàn bộ mẫu."};
const statusNames = {running:"Đang chạy",done:"Hoàn tất",error:"Gián đoạn",budget_exhausted:"Dừng theo trần API"};
const esc = value => String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const num = (x,n=4) => Number(x).toLocaleString("vi-VN",{minimumFractionDigits:n,maximumFractionDigits:n});
const money = x => num(x,8)+" USD";
const csvHint = $("fileInfo").textContent;
let upload, filename, timer, routeVersion = 0, uploadVersion = 0, submitting = false;

function options(select, values, labels = {}) {
  select.replaceChildren(...values.map(v => new Option(Object.hasOwn(labels,v) ? labels[v] : v, v)));
}
function placeholder(select, text) {
  const item = new Option(text, "", true, true);
  item.disabled = true;
  select.prepend(item);
  select.value = "";
}
function message(id, text) {
  const box = $(id);
  box.textContent = text;
  box.hidden = !text;
}
async function api(path, init) {
  let res;
  try {
    res = await fetch(path, init);
  } catch {
    throw Error("Mất kết nối với ML Studio. Kiểm tra máy chủ trên máy của bạn.");
  }
  const data = await res.json();
  if (!res.ok) {
    const err = Error(data.error || "Không đọc được phản hồi từ Studio.");
    err.status = res.status;
    throw err;
  }
  return data;
}
function updateForm() {
  let hint = "";
  if (!upload) hint = "Chọn tệp CSV hoặc dùng dữ liệu mẫu để bắt đầu.";
  else if (!$("label").value) hint = "Tệp có nhiều cột hai lớp. Hãy chọn cột nhãn cần dự đoán.";
  else if (!$("positive").value) hint = "Chọn giá trị được xem là lớp dương.";
  else {
    const kept = [...$("excludes").querySelectorAll("input:not(:checked)")];
    const invalid = kept.filter(input => Object.hasOwn(upload.feature_issues || {}, input.value));
    if (!kept.length) hint = "Giữ lại ít nhất một cột đặc trưng.";
    else if (invalid.length) hint = "Cần bỏ hoặc sửa cột: " + invalid.map(input => input.value).join(", ") + ".";
    else if (!$("form").checkValidity()) hint = "Nhập mức điểm từ 0 đến 1 cho mục tiêu đã chọn.";
  }
  $("start").disabled = submitting || Boolean(hint);
  $("startHint").textContent = submitting ? "Đang kiểm tra dữ liệu và tạo phiên…" : hint;
}
function fields(sample = false) {
  const col = $("label").value;
  const excluded = new Set([...$("excludes").querySelectorAll(":checked")].map(i => i.value));
  const labels = col ? upload.binary[col] : [];
  options($("positive"), labels);
  if (sample && labels.includes("malignant")) $("positive").value = "malignant";
  else if (labels.includes("1")) $("positive").value = "1";
  else placeholder($("positive"), "Chọn lớp dương");
  $("positive").disabled = !col;
  $("columnsBox").hidden = !col;
  const issues = upload.feature_issues || {};
  const featureNames = col ? upload.columns.filter(c => c !== col) : [];
  $("excludes").replaceChildren(...featureNames.map(name => {
    const line = document.createElement("label"), box = document.createElement("input");
    box.type = "checkbox";
    box.value = name;
    box.checked = excluded.has(name);
    const issue = Object.hasOwn(issues, name) ? " · " + issues[name] : "";
    line.append(box, document.createTextNode(name + issue));
    return line;
  }));
  $("columnsBox").open = featureNames.some(name => Object.hasOwn(issues, name) && !excluded.has(name));
  updateForm();
}
async function openFile(file) {
  const version = ++uploadVersion;
  upload = null;
  $("excludes").replaceChildren();
  $("fields").hidden = true;
  $("fileName").textContent = "Đang đọc dữ liệu…";
  $("fileInfo").textContent = csvHint;
  message("uploadError", "");
  message("error", "");
  updateForm();
  try {
    const sample = !file;
    if (sample) {
      const response = await fetch("/sample.csv");
      if (!response.ok) throw Error("Không đọc được dữ liệu mẫu.");
      file = new File([await response.blob()], "Breast Cancer Wisconsin.csv");
    }
    if (version !== uploadVersion) return;
    if (!file.size || file.size > 12 * 1024 * 1024) throw Error("Chọn tệp có dữ liệu, tối đa 12 MiB.");
    const parsed = await api("/api/upload", {method:"POST", headers:{"X-Studio":"local"}, body:file});
    if (version !== uploadVersion) return;
    upload = parsed;
    filename = file.name;
    $("fileName").textContent = filename;
    $("fileInfo").textContent = upload.rows + " hàng · " + upload.columns.length + " cột";
    const candidates = upload.columns.filter(c => Object.hasOwn(upload.binary,c));
    options($("label"), candidates);
    if (candidates.length > 1) placeholder($("label"), "Chọn cột nhãn");
    $("fields").hidden = false;
    fields(sample);
  } catch (e) {
    if (version !== uploadVersion) return;
    message("uploadError", e.message);
    $("fileName").textContent = "Chọn lại tệp CSV";
    updateForm();
  }
}
$("file").onchange = e => {
  const file = e.target.files[0];
  e.target.value = "";
  if (file) openFile(file);
};
$("drop").ondragover = e => e.preventDefault();
$("drop").ondrop = e => {
  e.preventDefault();
  if (e.dataTransfer.files[0]) openFile(e.dataTransfer.files[0]);
};
$("sample").onclick = () => openFile(null);
$("label").onchange = () => fields();
$("positive").onchange = $("excludes").onchange = updateForm;
function objective() {
  const old = $("secondary").value;
  const keys = Object.keys(names).filter(m => m !== $("metric").value);
  options($("secondary"), keys, names);
  $("secondary").value = keys.includes(old) ? old : keys.includes("precision") ? "precision" : keys[0];
  $("metricNote").textContent = help[$("metric").value];
  $("targetBox").hidden = $("target").disabled = $("mode").value !== "target";
  $("sideBox").hidden = $("minimum").disabled = !$("sideOn").checked;
  updateForm();
}
options($("metric"), Object.keys(names), names);
for (const id of ["metric","mode","sideOn"]) $(id).onchange = objective;
$("target").oninput = $("minimum").oninput = updateForm;
objective();
$("form").onsubmit = async e => {
  e.preventDefault();
  if (submitting || $("start").disabled || !upload) return;
  message("error", "");
  submitting = true;
  updateForm();
  try {
    const opts = {upload:upload.id, name:filename, label:$("label").value, positive:$("positive").value,
      metric:$("metric").value, mode:$("mode").value, target:$("target").value,
      secondary:$("sideOn").checked ? $("secondary").value : null, minimum:$("minimum").value,
      exclude:[...$("excludes").querySelectorAll(":checked")].map(x => x.value)};
    const {id} = await api("/api/runs", {method:"POST", headers:{"X-Studio":"local","Content-Type":"application/json"}, body:JSON.stringify(opts)});
    location.hash = "run/" + id;
  } catch (e) {
    message("error", e.message);
    $("error").scrollIntoView({block:"nearest"});
  } finally {
    submitting = false;
    updateForm();
  }
};
const limitText = value => String(value).replace(".",",");
function describe(g) {
  return (g.mode==="maximize"?"Tối đa ":"Đạt ")+names[g.metric]+(g.mode==="target"?" ≥ "+limitText(g.target):"")+
         (g.secondary?" · "+names[g.secondary]+" ≥ "+limitText(g.minimum):"");
}
function metricsLine(v) {
  return Object.keys(names).map(k=>names[k]+" "+num(v[k])).join(" · ");
}
const families = {logistic_regression:"Logistic Regression", random_forest:"Random Forest", extra_trees:"Extra Trees",
  svc:"SVC", knn:"KNN", gaussian_nb:"Gaussian Naive Bayes", hist_gradient_boosting:"Histogram Gradient Boosting",
  decision_tree:"Decision Tree"};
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
function curveView(s) {
  if (s.trials.length < 2) return "";
  const {metric, secondary, minimum} = s.goal;
  const points = s.trials.map(t => t.values[metric]);
  const low = Math.max(0, Math.min(...points) - 0.005);
  const high = Math.min(1, Math.max(...points) + 0.005);
  const x = i => 78 + i * 717 / (s.trials.length - 1);
  const y = v => 17 + 120 * (high - v) / (high - low);
  let best = null;
  const path = [], dots = [], labels = [];
  s.trials.forEach((trial, i) => {
    const valid = !secondary || trial.values[secondary] >= minimum;
    const v = points[i];
    if (valid) best = best === null ? v : Math.max(best, v);
    if (best !== null) path.push(x(i) + "," + y(best));
    dots.push('<circle cx="'+x(i)+'" cy="'+y(v)+'" r="5" fill="'+(valid?"#176b61":"#a65e29")+
      '"><title>Lượt '+(i+1)+' · '+esc(trial.id)+' · '+num(v,5)+(valid?"":" · dưới điều kiện phụ")+'</title></circle>');
    if (i === 0 || (i+1)%8 === 0 || (i === points.length-1 && (i%8 > 0 || points.length <= 8)))
      labels.push('<text x="'+x(i)+'" y="166" text-anchor="middle">'+(i+1)+'</text>');
  });
  const grid = [low, (low+high)/2, high].map(v =>
    '<text x="0" y="'+(y(v)+6)+'">'+num(v,3)+'</text><path d="M72 '+y(v)+' H806" stroke="#d4ded7"/>').join("");
  return '<article class="trend"><h2>'+names[metric]+' trên CV theo lượt</h2>'+
    '<div><svg viewBox="0 0 816 176" role="img" aria-label="Điểm từng lượt và điểm tốt nhất đến lượt đó. Số liệu chi tiết ở phần diễn biến.">'+
    grid+'<polyline points="'+path.join(" ")+'" fill="none" stroke="#76a240" stroke-width="3"/>'+
    dots.join("")+labels.join("")+'</svg></div><small>Chấm biểu thị điểm từng cấu hình. Đường xanh nối điểm tốt nhất đã đạt'+
    (secondary?' trong các lượt đủ điều kiện phụ. Chấm nâu là lượt dưới điều kiện phụ.':'.')+'</small></article>';
}

function draw(s){
  const m=s.goal.metric, stat=(k,v)=>'<div><small>'+k+'</small><strong>'+v+'</strong></div>';
  $("runTitle").textContent=s.name;$("runSubtitle").textContent=(s.agent_model ? s.agent_model+" · " : "")+describe(s.goal)+" · "+s.label+" · Lớp dương "+s.positive;
  $("progress").innerHTML='<article><span class="chip">'+statusNames[s.status]+'</span><h3>'+esc(s.activity)+'</h3><progress aria-label="Số cấu hình đã đo" max="24" value="'+s.trials.length+'"></progress><small>'+s.trials.length+' / 24 cấu hình · '+s.calls+' lần gọi GPT</small></article>';
  const eligible=s.trials.filter(t=>!s.goal.secondary||t.values[s.goal.secondary]>=s.goal.minimum);
  const best=eligible.length?Math.max(...eligible.map(t=>t.values[m])):null;
  const stats='<div class="statgrid">'+stat("Điểm CV tốt nhất đủ điều kiện",best===null?"—":num(best))+stat("LR khởi tạo · CV ở ngưỡng 0,50",s.baseline?num(s.baseline[m]):"…")+stat("Nhóm và trần API",s.group?groupLabel(s.group)+" / "+num(s.cap,3)+" USD":"Đang đo LR")+stat("Chi phí tính vào ngân sách",money(s.charged))+'</div>';
  const open=new Set([...$("output").querySelectorAll("details[open]")].map(d=>d.id));
  const trialRows=s.trials.map((t,i)=>{
    const rows=t.repeats.map((r,j)=>'<p>CV '+(j+1)+' · '+metricsLine(r)+'<br>TP '+r.TP+' · FP '+r.FP+' · FN '+r.FN+' · TN '+r.TN+'</p>').join("");
    return '<details id="trial'+i+'"><summary><b>Lượt '+(i+1)+' · '+esc(t.id)+'</b> — '+num(t.values[m])+
      '</summary><p>Ngưỡng '+num(t.cutoff,2)+' · '+metricsLine(t.values)+'</p>'+rows+'<pre>'+esc(JSON.stringify(t.config,null,2))+'</pre></details>';
  });
  const decisions=s.decisions.map((d,i)=>{
    const anchor=s.trials.find(t=>t.id===d.plan.choice);
    const role=d.plan.choice_role==="leader"?" (dẫn đầu CV)":d.plan.choice_role==="alternative"?" (thử phương án khác)":"";
    const next=anchor?s.trials.slice(d.after,d.after+8).filter(t=>t.config.model_id===anchor.config.model_id):[];
    const outcome=next.map(t=>esc(t.id)+" → "+num(t.values[m])).join(" · ");
    const options=d.choices?'<details id="choices'+i+'"><summary>'+
      (d.choices.length===1?"Python chỉ cho phép một lựa chọn":"GPT được chọn trong "+d.choices.length+" phương án")+
      '</summary><p>'+d.choices.map(esc).join(" · ")+'</p>'+
      Object.entries(d.measurements||{}).map(([id,values])=>'<p>'+esc(id)+' · '+metricsLine(values)+'</p>').join("")+'</details>':"";
    const schedule = d.planned_ids?.length ? '<p><b>Cấu hình Python xếp cho nhóm kế tiếp</b> · '+d.planned_ids.map(esc).join(" · ")+'</p>' : "";
    const prior = d.feedback?.previous_check;
    const verification = prior?.best_variant && ["met","missed"].includes(prior.status)
      ? '<p><b>Python đối chiếu kế hoạch trước</b> · '+esc(prior.family)+' · '+names[m]+' '+num(prior.best_variant.values[m],5)+
        (prior.status==="met"?" đạt ":" chưa đạt ")+num(prior.expected_min_score,5)+'. Chỉ tính các biến thể mới cùng họ.</p>' : "";
    return '<article class="trace"><span class="chip">GPT · Sau lượt '+d.after+'</span><h3>'+esc(d.purpose)+'</h3>'+verification+'<p><b>Chọn '+esc(d.plan.choice)+role+'</b> · '+esc(d.plan.reason)+'</p><p><b>Kỳ vọng</b> · '+esc(d.plan.expectation)+'</p><p><b>Bằng chứng '+esc(d.plan.evidence)+'</b> · '+metricsLine(d.evidence)+'</p>'+schedule+
      batchEvidence(d)+options+(outcome?'<p><b>Biến thể cùng họ được đo tiếp</b> · '+outcome+'</p>':'')+'</article>';
  });
  const timeline = [];
  let first = 0;
  function appendTrials(end) {
    if (end <= first) return;
    const label = end === first + 1 ? "Lượt " + end : "Lượt " + (first + 1) + "–" + end;
    const purpose = first === 0 ? "Khởi tạo và đo các cấu hình đầu tiên" : "Đo các cấu hình theo kế hoạch";
    timeline.push('<details class="batch" id="batch'+first+'"><summary><b>'+label+'</b> · '+purpose+
      '</summary>'+trialRows.slice(first,end).join("")+'</details>');
    first = end;
  }
  s.decisions.forEach((decision, i) => {
    appendTrials(decision.after);
    timeline.push(decisions[i]);
  });
  appendTrials(trialRows.length);
  let final="";
  if(s.selected){
    const test=s.test;
    const testChecks=[];
    if(test && s.goal.mode==="target")testChecks.push(names[m]+" trên test "+(test[m]>=s.goal.target?"đạt":"thấp hơn")+" mức "+limitText(s.goal.target));
    if(test && s.goal.secondary)testChecks.push(names[s.goal.secondary]+" trên test "+(test[s.goal.secondary]>=s.goal.minimum?"đạt":"thấp hơn")+" mức "+limitText(s.goal.minimum));
    const family = s.trials.find(t => t.id === s.winner)?.config.model_id;
    final='<article class="trace"><span class="chip">'+(s.status==="error" || s.status==="budget_exhausted" ? "Kết quả tại thời điểm dừng" : "Cấu hình đã chọn")+'</span><h2>'+esc(families[family] || s.winner)+' · Ngưỡng '+num(s.selected.cutoff,2)+'</h2><small>Mã cấu hình '+esc(s.winner)+'</small><p>'+esc(s.stop)+'</p><p>CV · '+metricsLine(s.selected.values)+'</p>'+
      (s.goal.secondary?'<p>Điều kiện phụ trên CV: '+(s.feasible?'đạt':'chưa có cấu hình đạt')+'.</p>':'')+
      (test?'<h3>Test độc lập · '+num(test[m])+' '+names[m]+'</h3><p>'+s.test_rows+' mẫu · '+metricsLine(test)+'</p><p>TP '+test.TP+' · FP '+test.FP+' · FN '+test.FN+' · TN '+test.TN+'</p>':'')+
      (testChecks.length?'<p><b>'+testChecks.join(' · ')+'.</b></p>':'')+'<small>Chi phí theo usage '+money(s.usage)+'</small></article>';
  }
  const focused = document.activeElement.closest("summary")?.parentElement?.id;
  $("output").innerHTML=final+stats+curveView(s)+(timeline.length?'<section class="timeline"><h2>Diễn biến thực nghiệm</h2>'+timeline.join("")+'</section>':'');
  if (s.status !== "running") {
    const link = document.createElement("a");
    link.className = "download";
    link.href = s.id === "demo" ? "/api/demo" : "/api/runs/" + s.id;
    link.download = "ml-studio-" + s.id + ".json";
    link.textContent = "Tải bản ghi phiên (.json)";
    const actions = document.createElement("div");
    actions.className = "exports";
    if (s.status === "done" && s.export === "ready") {
      const model = document.createElement("a");
      model.className = "download model";
      model.href = link.href + "/model.zip";
      model.textContent = "Tải mô hình (.zip)";
      actions.append(model);
    }
    actions.append(link);
    if (s.export === "ready" || s.export === "failed") {
      const note = document.createElement("small");
      note.textContent = s.export === "ready"
        ? "Giải nén và xem README.txt để dự đoán CSV mới bằng Python 3.11, không cần API. Giữ gói riêng tư vì mô hình có thể lưu mẫu huấn luyện. Chỉ chạy gói do bạn tạo."
        : "Không thể kiểm tra gói mô hình. Kết quả và bản ghi phiên vẫn được giữ.";
      actions.append(note);
    }
    const summary = $("output").querySelector(":scope > .trace");
    if (summary) summary.append(actions);
    else $("output").append(actions);
  }
  for(const d of $("output").querySelectorAll("details"))if(open.has(d.id))d.open=true;
  if(focused) $(focused)?.querySelector("summary")?.focus({preventScroll:true});
}
function historyRow(s) {
  const parts = [];
  if (s.updated_at) parts.push("Cập nhật " + new Date(s.updated_at * 1000).toLocaleString("vi-VN"));
  if (s.trials != null) parts.push(s.trials + "/24 cấu hình");
  if (s.test_score != null) parts.push(names[s.goal.metric] + " trên test " + num(s.test_score));
  return '<article class="historyrow"><div><small>'+esc(statusNames[s.status] || s.status)+'</small><h3>'+
    esc(s.name)+'</h3><p>'+esc(describe(s.goal))+'</p><small>'+esc(parts.join(" · "))+
    '</small></div><a href="#run/'+s.id+'">Xem phiên →</a></article>';
}
async function route() {
  const version = ++routeVersion;
  clearTimeout(timer);
  message("error", "");
  const hash = location.hash.slice(1), match = /^run\/([a-f0-9]{32})$/.exec(hash);
  const demo = hash === "demo";
  const page = (match || demo) ? "run" : hash === "history" ? "history" : "setup";
  for (const id of ["setup","history","run"]) $(id).hidden = id !== page;
  for (const [id,active] of [["navNew", page === "setup"],["navHistory",page !== "setup" && !demo],["navDemo",demo]]) {
    $(id).classList.toggle("active", active);
    if (active) $(id).setAttribute("aria-current", "page"); else $(id).removeAttribute("aria-current");
  }
  if (page === "history") {
    $("historyList").textContent = "Đang tải lịch sử…";
    try {
      const list = await api("/api/history");
      if (version !== routeVersion) return;
      $("historyList").innerHTML = list.length ? list.map(historyRow).join("") :
        '<article>Chưa có phiên nào. <a href="#new">Tạo thực nghiệm đầu tiên</a></article>';
    } catch(e) {
      if (version !== routeVersion) return;
      $("historyList").textContent = "";
      message("error", e.message);
    }
  } else if (match || demo) {
    $("runTitle").textContent = "Theo dõi phiên";
    $("runSubtitle").textContent = "";
    $("output").replaceChildren();
    $("progress").textContent = "Đang tải phiên…";
    let lastView = "";
    const poll = async () => {
      try {
        const state = await api(demo ? "/api/demo" : "/api/runs/" + match[1]);
        if (version !== routeVersion) return;
        message("error","");
        const view = JSON.stringify(state);
        if (view !== lastView) draw(state);
        lastView = view;
        if (state.status === "running") timer = setTimeout(poll, 1400);
      } catch(e) {
        if (version !== routeVersion) return;
        if (e.status === 404) {
          $("progress").innerHTML = '<article>Không tìm thấy phiên này. <a href="#history">Mở lịch sử phiên</a></article>';
          return;
        }
        message("error", e.message + " Studio sẽ thử kết nối lại sau 5 giây.");
        timer = setTimeout(poll, 5000);
      }
    };
    await poll();
  }
}
window.addEventListener("hashchange",route);
route();
