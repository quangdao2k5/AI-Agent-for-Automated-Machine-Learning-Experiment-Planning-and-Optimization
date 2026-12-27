"use strict";
const $ = id => document.getElementById(id);
const names = {macro_f1:"Macro-F1", recall:"Recall", precision:"Precision", accuracy:"Accuracy"};
const help = {macro_f1:"Cân bằng điểm F1 của cả hai lớp.", recall:"Ưu tiên tìm được nhiều mẫu thuộc lớp dương.", precision:"Ưu tiên độ chính xác của các dự đoán dương.", accuracy:"Tối đa tỷ lệ dự đoán đúng trên toàn bộ mẫu."};
const statusNames = {running:"Đang chạy",done:"Hoàn tất",error:"Gián đoạn",budget_exhausted:"Dừng theo trần API"};
const esc = value => String(value).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"})[c]);
const num = (x,n=5) => Number(x).toLocaleString("vi-VN",{minimumFractionDigits:n,maximumFractionDigits:n});
const money = x => num(x,8)+" USD";
const csvHint = $("fileInfo").textContent;
function strategyHint() {
  $("strategyNote").textContent=$("strategy").value==="hypothesis-v1"
    ?"Từ lượt 9, GPT xem kết quả vừa đo, chọn một thay đổi và dự báo tác động. Studio kiểm tra dự báo trước khi chọn ngưỡng. Tối đa 16 lần gọi GPT trong trần của phiên."
    :"GPT chọn hướng sau lượt 8 và 16, rồi chọn ngưỡng cuối phiên. Studio lên lịch thử cả nhóm. Tối đa 3 lần gọi GPT.";
}
$("strategy").onchange=strategyHint;
window.addEventListener("pageshow",strategyHint);
strategyHint();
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
    const opts = {upload:upload.id, name:filename, strategy:$("strategy").value, label:$("label").value, positive:$("positive").value,
      metric:$("metric").value, mode:$("mode").value, target:$("target").value.replace(",","."),
      secondary:$("sideOn").checked ? $("secondary").value : null, minimum:$("minimum").value.replace(",","."),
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
// Read only the recorded search. Test scores are deliberately absent from these helpers.
const familyName = t => families[t.config.model_id] || t.config.model_id;
const eligibleFor = (t,g) => !g.secondary || t.values[g.secondary] >= g.minimum;
function sideScore(t,g) {
  if (!g.secondary) return "";
  return names[g.secondary]+" "+num(t.values[g.secondary])+
    (eligibleFor(t,g)?" ≥ ":" < ")+limitText(g.minimum);
}
function profileReason(s) {
  if (s.group.endsWith("__numeric")) return "Tối đa 30 đặc trưng, không thiếu giá trị, mỗi lớp chiếm ít nhất 20%.";
  if (s.features>30) return s.features+" đặc trưng, vượt giới hạn 30 của nhóm A.";
  const r=s.trials?.[0]?.repeats?.[0];
  if (s.evaluation==="full_cv" && r && s.rows>0 && r.TP+r.FN+r.TN+r.FP===s.rows) {
    const minority=Math.min(r.TP+r.FN,r.TN+r.FP);
    if (minority/s.rows<.2) return "Lớp ít mẫu chiếm "+num(100*minority/s.rows,2)+"% (dưới 20%).";
  }
  return "Hơn 30 đặc trưng, có giá trị thiếu hoặc một lớp chiếm dưới 20%.";
}
function budgetView(s) {
  if (!s.group) return '<div class="budget"><small>Trần API cho cả phiên</small><strong>Đang xác định</strong></div>';
  const a=s.group.endsWith("__numeric");
  const profile=profileReason(s);
  return '<div class="budget"><small>Trần API cho cả phiên · Nhóm '+(a?'A':'B')+'</small>'+
    '<strong>'+num(s.cap,3)+' USD</strong><small>'+profile+'</small></div>';
}

// Mirror studio_feedback.ranking for a prefix of the trace, including secondary constraints and ties.
function compareTrials(a,b,g) {
  const okA=eligibleFor(a,g), okB=eligibleFor(b,g);
  if (okA!==okB) return okA?1:-1;
  const primary=a.values[g.metric]-b.values[g.metric];
  const side=g.secondary?a.values[g.secondary]-b.values[g.secondary]:0;
  return okA ? primary || side : side || primary;
}
function leading(rows,g) {
  return rows.reduce((best,t)=>!best || compareTrials(t,best,g)>0?t:best,null);
}
const byId = (s,id) => s.trials.find(t=>t.id===id);
const turnOf = (s,t) => s.trials.indexOf(t)+1;
const reference = (s,t) => esc(familyName(t))+' ở lượt '+turnOf(s,t)+' ('+num(t.values[s.goal.metric],5)+')';
const searchDecision = (s,d) => d.stage==="search" || (!d.stage && !!byId(s,d.plan.choice));
const scheduledBy = (s,i) => s.decisions.find(d=>searchDecision(s,d) &&
  d.after<=i && d.planned_ids?.[i-d.after]===s.trials[i].id);
const warmup = {
  decision_tree:"Thử chia dữ liệu theo từng điều kiện để tìm ranh giới mà mô hình tuyến tính có thể bỏ sót.",
  random_forest:"Kết hợp dự đoán của nhiều cây để xem kết quả có tốt hơn khi chỉ dùng một cây.",
  extra_trees:"Thử nhiều cây với ngưỡng chia ngẫu nhiên để so sánh với Random Forest.",
  hist_gradient_boosting:"Thử huấn luyện cây nối tiếp, mỗi cây tập trung sửa sai số của các cây trước.",
  svc:"Thử một ranh giới phi tuyến để tách hai lớp bằng máy vectơ hỗ trợ (SVC).",
  knn:"Thử dự đoán theo nhãn của các mẫu gần nhất để kiểm tra mức độ tương đồng trong từng lớp.",
  gaussian_nb:"Thử phân loại theo phân bố của từng đặc trưng với giả định chúng độc lập khi đã biết nhãn."
};
const paramLabels = {
  C:"Mức phạt sai số (C)", gamma:"Hệ số gamma", class_weight:"Trọng số lớp",
  min_samples_leaf:"Số mẫu tối thiểu ở mỗi lá", max_depth:"Độ sâu tối đa", max_features:"Số đặc trưng mỗi lần chia",
  n_estimators:"Số cây", max_iter:"Số vòng học", learning_rate:"Tốc độ học", l2_regularization:"Hệ số L2",
  max_leaf_nodes:"Số lá tối đa", n_neighbors:"Số láng giềng", weights:"Cách bỏ phiếu",
  p:"Bậc khoảng cách (p)", var_smoothing:"Hệ số làm trơn phương sai"
};
function changedSettings(from,to) {
  const params=t=>({...t.config.hyperparameters,class_weight:t.config.class_weight});
  const a=params(from), b=params(to);
  const words={balanced:"cân bằng",uniform:"đều",distance:"theo khoảng cách",sqrt:"căn bậc hai",log2:"log₂"};
  const desc=(k,v)=>v==null?(k==="class_weight"?"đều":"không giới hạn"):
    k==="max_features"&&v===1?"tất cả":esc(words[v]??(typeof v==="number"?limitText(v):v));
  return Object.keys(b).filter(k=>a[k]!==b[k]).map(k=>
    esc(paramLabels[k]||k)+' đổi từ '+desc(k,a[k])+' sang '+desc(k,b[k])).join('. ');
}
function trialRationale(s,i) {
  if (sequential(s) && i>=8 && planAt(s,i)) return hypothesisView(s,planAt(s,i));
  const t=s.trials[i], g=s.goal, prev=s.trials.slice(0,i), m=g.metric;
  const d=scheduledBy(s,i);
  const anchor=d && byId(s,d.plan.choice);
  let source, reason, action;
  if (i<8) {
    source=i===0?"Mốc ban đầu":"Lịch khởi tạo";
    reason=i===0?"Studio dùng Logistic Regression làm mốc để so sánh với các mô hình còn lại.":
      "Studio thử lần lượt tám họ mô hình trên cùng dữ liệu. Hệ thống đã xếp lượt này trước khi biết điểm lượt "+i+".";
    action=warmup[t.config.model_id] || "Đo cấu hình đầu tiên của họ này.";
    if (i===0 && s.baseline) {
      action='Ở ngưỡng 0,50, điểm '+names[m]+' là '+num(s.baseline[m])+'. '+
        (t.cutoff!==.5?'Khi so các ngưỡng, Studio chọn '+num(t.cutoff,2)+' cho lượt này.':'Lượt này giữ ngưỡng 0,50.');
    }
  } else if (anchor && prev.includes(anchor)) {
    const priority=anchor.config.model_id===t.config.model_id;
    const same=prev.slice(0,d.after).filter(p=>p.config.model_id===t.config.model_id);
    const base=priority?anchor:leading(same,g);
    source=(priority?"GPT chọn hướng":"Python xếp xen kẽ")+" sau lượt "+d.after;
    reason="GPT chọn "+reference(s,anchor)+" làm mốc"+
      (d.plan.choice_role==="leader"?". Cấu hình này nằm trong nhóm dẫn đầu CV.":" để thử hướng khác với cấu hình dẫn đầu.");
    if (!priority && base) reason+=" Python chọn thêm "+reference(s,base)+" theo thứ hạng CV của các họ còn biến thể.";
    const prior=d.feedback?.previous_check;
    if (priority && prior?.best_variant) {
      const changed=prior.family!==anchor.config.model_id;
      reason="Biến thể "+esc(families[prior.family]||prior.family)+" tốt nhất vừa đạt "+num(prior.best_variant.values[m],5)+
        ". GPT "+(changed?"chuyển sang ":"tiếp tục với ")+reference(s,anchor)+".";
    }
    if (priority && d.plan.expected_min_score!=null) {
      const expected=d.plan.expected_min_score;
      reason+=" GPT dự báo ít nhất một biến thể mới "+(expected===1?"đạt điểm tối đa":'đạt mức '+num(expected,5)+' trở lên')+
        (g.secondary?" và thỏa điều kiện phụ":"")+".";
    }
    const diff=base && changedSettings(base,t);
    action=(priority?"Python thử cấu hình tiếp theo của họ "+esc(familyName(anchor))+".":"Thử một phương án khác để đối chiếu với "+esc(familyName(anchor))+".")+
      (diff?" So với lượt "+turnOf(s,base)+", "+diff[0].toLocaleLowerCase("vi")+diff.slice(1)+".":"");
  } else {
    source="Phiên lưu trước đây";
    reason="Bản ghi không có lịch chi tiết cho lượt này nên chưa thể xác định lý do chọn.";
    action="Thử "+esc(familyName(t))+" ở ngưỡng "+num(t.cutoff,2)+".";
  }
  const last=leading(prev,g), valid=eligibleFor(t,g);
  let result;
  if (!valid) {
    result="Lượt này chưa đủ điều kiện phụ.";
  } else if (!last || !eligibleFor(last,g)) {
    result=last?"Đây là lượt đầu đạt điều kiện phụ.":"Điểm này làm mốc so sánh với các lượt sau.";
  } else {
    const order=compareTrials(t,last,g);
    result=order>0?"Vượt "+reference(s,last)+", tạm dẫn đầu.":
      order===0?"Đồng hạng với "+reference(s,last)+". Giữ cấu hình đạt trước.":
      "Chưa vượt "+reference(s,last)+". Giữ cấu hình dẫn đầu.";
  }
  if (anchor && anchor.config.model_id===t.config.model_id && d.plan.expected_min_score!=null) {
    const floor=d.plan.expected_min_score;
    const met=valid && (d.plan.expected_operator===">"?t.values[m]>floor:t.values[m]>=floor);
    result+=met?" Lượt này đạt mức GPT dự báo.":"Riêng lượt này chưa đạt dự báo.";
  }
  const next=s.trials[i+1], after=s.decisions.find(p=>p.after===i+1);
  let follow="";
  if (after?.stage==="hypothesis") {
    follow="GPT đề xuất "+editLabel(after,s.features)+" cho "+esc(families[after.family])+".";
  } else if (after && searchDecision(s,after)) {
    const chosen=byId(s,after.plan.choice);
    if(chosen) follow="GPT xem kết quả đến lượt "+(i+1)+" và chọn "+reference(s,chosen)+" cho nhóm sau.";
  } else if (after) {
    follow="Sau khi khóa mô hình, GPT chọn ngưỡng "+num(after.plan.choice,2)+" dựa trên CV.";
  } else if (next && (i<7 || d?.planned_ids?.[i+1-d.after]===next.id)) {
    follow="Lượt "+(i+2)+" thử "+esc(familyName(next))+" theo lịch đã lập"+(d?" sau lượt "+d.after:" từ đầu")+".";
  } else if (!next) {
    follow=s.status==="running"?esc(s.activity):esc(s.stop||s.activity);
  }
  return '<div class="why"><div><b>'+source+'</b>'+reason+'</div><div><b>Thử điều gì?</b>'+action+
    '</div><div><b>'+names[m]+' trên CV · '+num(t.values[m],5)+'</b>Ngưỡng '+num(t.cutoff,2)+
    (g.secondary?' · '+sideScore(t,g):'')+'. '+result+'</div></div>'+
    (follow?'<p class="follow"><b>'+(next||after||s.status==="running"?"Tiếp theo":"Kết thúc")+'</b> '+follow+'</p>':"");
}

function afterWarmup(s,winner) {
  if (!sequential(s) || s.evaluation!=="full_cv" || s.trials.length<=8 || !s.feasible) return "";
  const g=s.goal, start=leading(s.trials.slice(0,8),g);
  if (!eligibleFor(start,g)) return " Sau 8 lượt đầu chưa có cấu hình đạt điều kiện phụ.";
  if (start===winner) return " Các lượt sau khởi tạo chưa vượt được cấu hình này.";
  const metric=winner.values[g.metric]===start.values[g.metric]?g.secondary:g.metric;
  if (!metric) return "";
  const diff=winner.values[metric]-start.values[metric];
  return " So với lượt "+turnOf(s,start)+" dẫn đầu sau 8 lượt đầu, "+
    (metric===g.metric?"":names[g.metric]+" giữ nguyên, ")+names[metric]+" tăng từ "+
    num(start.values[metric])+" lên "+num(winner.values[metric])+" ("+changeScore(diff)+").";
}
function winnerReason(s) {
  const winner=byId(s,s.winner);
  if (!winner) return "";
  const ties=s.trials.filter(t=>compareTrials(t,winner,s.goal)===0);
  const at=turnOf(s,winner);
  let text="Studio chọn lượt "+at+" theo kết quả kiểm định chéo (CV) trên "+
    (s.evaluation==="full_cv"?"toàn bộ dữ liệu.":"tập phát triển.");
  if (s.goal.mode==="maximize" && winner.values[s.goal.metric]===1 && at<s.trials.length && eligibleFor(winner,s.goal)) {
    text+=" Lượt này đã đạt điểm tối đa. Chế độ tìm điểm cao nhất vẫn tiếp tục theo lịch vì không đặt ngưỡng dừng sớm.";
  }
  if (ties.length>1) {
    text+=" Các lượt "+ties.map(t=>turnOf(s,t)).join(", ")+" đồng hạng nên giữ lượt đạt trước.";
  } else if (!s.feasible && s.goal.secondary) {
    text+=" Chưa có lượt đạt điều kiện phụ nên hệ thống ưu tiên điểm "+names[s.goal.secondary]+" cao nhất.";
  }
  if (winner.cutoff!==s.selected.cutoff)
    text+=" Sau khi khóa mô hình, ngưỡng phân loại đổi từ "+num(winner.cutoff,2)+" sang "+num(s.selected.cutoff,2)+".";
  if(s.test) text+=" Phiên này giữ riêng tập test để đánh giá sau khi chọn cấu hình.";
  return '<p class="winnerReason">'+text+afterWarmup(s,winner)+"</p>";
}

function decisionView(s,d,i) {
  const search=searchDecision(s,d), anchor=search && byId(s,d.plan.choice);
  const m=s.goal.metric, f=d.feedback, prior=f?.previous_check;
  const last=s.decisions.slice(0,i).findLast(p=>searchDecision(s,p));
  const before=last && byId(s,last.plan.choice);
  const verb=before && anchor?(before.config.model_id===anchor.config.model_id?"Giữ hướng ":"Đổi từ "+esc(familyName(before))+" sang "):"Ưu tiên ";
  const title=anchor?verb+esc(familyName(anchor))+" từ lượt "+turnOf(s,anchor):
    search?esc(d.purpose):"Chốt ngưỡng phân loại "+num(d.plan.choice,2);
  let body="";
  if (prior?.best_variant && ["met","missed"].includes(prior.status)) {
    body+='<p><b>Python đối chiếu kế hoạch trước</b> · Biến thể mới tốt nhất của '+esc(families[prior.family]||prior.family)+
      ' đạt '+num(prior.best_variant.values[m],5)+(prior.status==="met"?", đạt ":", chưa đạt ")+"mức dự báo "+num(prior.expected_min_score,5)+".</p>";
  }
  if (anchor) {
    const best=byId(s,f?.leader?.id);
    if (best) body+="<p><b>Kết quả đến lượt "+d.after+"</b> · "+reference(s,best)+" dẫn đầu"+
      (f.leader_ids.length>1?" cùng "+(f.leader_ids.length-1)+" cấu hình khác":"")+
      (f.leader.meets_secondary?".":". Chưa có lượt đạt điều kiện phụ.")+"</p>";
    if (d.planned_ids?.length) {
      const scheduled=d.planned_ids.map((id,j)=>byId(s,id)?.config.model_id===anchor.config.model_id?d.after+j+1:null).filter(Boolean);
      body+="<p><b>Quyết định</b> · GPT chọn "+reference(s,anchor)+" làm mốc. Python xếp xen kẽ các biến thể của họ này với tối đa ba họ khác theo thứ hạng CV."+
        (scheduled.length?" Các lượt đã thử cùng họ gồm "+scheduled.join(", ")+".":"")+"</p>";
    }
    if (d.plan.expected_min_score!=null)
      body+='<p><b>Dự báo trước khi chạy</b> · Ít nhất một biến thể mới của '+esc(familyName(anchor))+' đạt '+names[m]+
        ' ≥ '+num(d.plan.expected_min_score,5)+(s.goal.secondary?' và đạt điều kiện phụ':'')+'.</p>';
    if (d.outcome) {
      const c=d.outcome, bestVariant=byId(s,c.best_variant?.id);
      const labels={met:"Đạt dự báo",missed:"Chưa đạt dự báo",incomplete:"Nhóm chạy dở",not_evaluable:"Chưa đủ dữ kiện"};
      body+='<p class="outcome"><b>Đối chiếu kỳ vọng sau khi chạy</b> · '+labels[c.status]+
        (bestVariant?". Biến thể tốt nhất là "+reference(s,bestVariant):"")+".</p>";
    }
  } else if (!search && d.choices) {
    const win=byId(s,s.winner);
    const equal=d.choices.every(k=>d.measurements[k][m]===d.measurements[d.plan.choice][m]);
    body+="<p>"+(win?"Python đã chọn "+reference(s,win)+". ":"")+
      (d.choices.length===1?"Chỉ có một ngưỡng đủ điều kiện.":'GPT so sánh '+d.choices.length+' ngưỡng phân loại đủ điều kiện.'+
        (equal?" Tất cả đều đạt "+names[m]+" "+num(d.measurements[d.plan.choice][m],5)+".":""))+
      " Với điểm dự đoán từ "+num(d.plan.choice,2)+" trở lên, mô hình xếp mẫu vào lớp dương.</p>";
  }
  const options=d.choices?'<details id="choices'+i+'"><summary>Xem '+d.choices.length+' lựa chọn và số đo GPT nhận được</summary>'+
    '<p>'+d.choices.map(esc).join(" · ")+'</p>'+
    Object.entries(d.measurements||{}).map(([id,values])=>'<p>'+esc(id)+' · '+metricsLine(values)+'</p>').join("")+'</details>':"";
  const schedule=d.planned_ids?.length?'<p><b>Lịch Python đã xếp</b> · '+d.planned_ids.map(esc).join(" · ")+'</p>':"";
  return '<article class="trace" id="decision'+i+'"><span class="chip">GPT · Sau lượt '+d.after+'</span><h3>'+title+'</h3>'+body+
    '<details id="reason'+i+'"><summary>Lý do và dự báo do GPT trả lời</summary><p>'+esc(d.plan.reason)+'</p><p>'+esc(d.plan.expectation)+
    '</p><p><b>Bằng chứng '+esc(d.plan.evidence)+'</b> · '+metricsLine(d.evidence)+'</p>'+schedule+'</details>'+options+'</article>';
}

function phasePicker(s) {
  if (s.trials.length<=8) return "";
  if (sequential(s)) return hypothesisSummary(s);
  return '<div class="phases">'+[0,8,16].filter(i=>s.trials[i]).map(i=>{
    const d=scheduledBy(s,i), t=d && byId(s,d.plan.choice);
    const label=i===0?"So sánh ban đầu":t?"Ưu tiên "+esc(familyName(t)):"Đo biến thể";
    return '<button type="button" id="phase'+i+'" data-phase="'+i+'"><small>Lượt '+(i+1)+'–'+
      Math.min(i+8,s.trials.length)+'</small>'+label+'</button>';
  }).join("")+'</div>';
}

// Keep the selected point across live polls, reset it when navigating to a different session.
let activeTrial=null, manualSelection=false;
function inspectTrial(s,i) {
  const t=s.trials[i];
  if (!t || !$("inspector")) return;
  activeTrial=i;
  $("output").querySelectorAll("[data-jump]").forEach(p=>p.setAttribute("aria-pressed",String(Number(p.dataset.jump)===i)));
  $("output").querySelectorAll("[data-point]").forEach(p=>p.setAttribute("aria-pressed",String(Number(p.dataset.point)===i)));
  $("output").querySelectorAll("[data-phase]").forEach(p=>p.setAttribute("aria-pressed",String(Number(p.dataset.phase)===i-i%8)));
  $("trialTitle").textContent="Lượt "+(i+1)+" · "+familyName(t);
  $("trialReason").innerHTML=trialRationale(s,i);
  $("earlier").disabled=i===0;
  $("later").disabled=i===s.trials.length-1;
  if (sequential(s)) {
    $("openDecision").hidden=!planAt(s,i);
    $("openDecision").textContent="Dữ liệu GPT nhận và đề xuất gốc ↓";
    $("openDecision").onclick=()=>openTrialSection(i,"evidence");
    return;
  }
  const d=s.decisions.find(d=>d.after===i+1) || scheduledBy(s,i);
  $("openDecision").hidden=!d;
  if (d) {
    $("openDecision").textContent="Lý do GPT đưa ra sau lượt "+d.after+" ↓";
    $("openDecision").onclick=()=>{
      const index=s.decisions.indexOf(d);
      $("reason"+index).open=true;
      $("reason"+index).querySelector("summary").focus({preventScroll:true});
      $("decision"+index).scrollIntoView({block:"start"});
    };
  }
}
function openTrialSection(i,prefix) {
  const entry=$("trial"+i);
  const details=$(prefix+i);
  entry.closest(".batch").open=true;
  entry.open=true;
  details.open=true;
  details.querySelector("summary").focus({preventScroll:true});
  (prefix==="raw"?entry:details).scrollIntoView({block:"start"});
}
function connectCurve(s) {
  if (!$("inspector")) return;
  const show=i=>{manualSelection=true;inspectTrial(s,i);};
  for (const p of $("output").querySelectorAll("[data-jump]")) p.onclick=()=>show(Number(p.dataset.jump));
  const nodes=$("output").querySelectorAll("[data-point]");
  for (const p of $("output").querySelectorAll("[data-phase]")) p.onclick=()=>show(Number(p.dataset.phase));
  for (const p of nodes) {
    const i=Number(p.dataset.point);
    p.onclick=()=>show(i);
    p.onkeydown=event=>{
      const j=i+(event.key==="ArrowRight"?1:event.key==="ArrowLeft"?-1:0);
      if (j===i && !["Enter"," "].includes(event.key)) return;
      event.preventDefault();
      if (nodes[j]) {nodes[j].focus();show(j);}
    };
  }
  $("earlier").onclick=()=>show(activeTrial-1);
  $("later").onclick=()=>show(activeTrial+1);
  $("openTrial").onclick=()=>openTrialSection(activeTrial,"raw");
  let focus=activeTrial;
  if (sequential(s) && !manualSelection) {
    const winner=s.evaluation==="full_cv" && byId(s,s.winner);
    if (s.status==="running") focus=s.trials.length-1;
    else if (winner) focus=s.trials.indexOf(winner);
    else focus=s.decisions.find(d=>d.outcome?.new_leader)?.after;
  }
  inspectTrial(s,focus??(s.trials.length>8?8:0));
}

function curveView(s) {
  if (s.trials.length < 2) return "";
  const {metric, secondary, minimum} = s.goal;
  const points = s.trials.map(t => t.values[metric]);
  const low = Math.max(0, Math.min(...points) - 0.005);
  const high = Math.min(1, Math.max(...points) + 0.005);
  const x = i => 82 + i * 710 / (s.trials.length - 1);
  const y = v => 17 + 120 * (high - v) / (high - low);
  let best = null;
  const path = [], dots = [], labels = [];
  s.trials.forEach((trial, i) => {
    const valid = !secondary || trial.values[secondary] >= minimum;
    const v = points[i];
    if (valid) best = best === null ? v : Math.max(best, v);
    if (best !== null) path.push(x(i) + "," + y(best));
    const label='Lượt '+(i+1)+' · '+esc(familyName(trial))+' · '+names[metric]+' '+num(v,5)+
      (secondary?' · '+esc(sideScore(trial,s.goal)):"");
    dots.push('<g role="button" tabindex="0" id="point'+i+'" data-point="'+i+'" aria-label="'+label+
      '" transform="translate('+x(i)+' '+y(v)+')"><title>'+label+'</title>'+
      '<rect x="-14" y="-14" width="28" height="28" fill="transparent"/>'+
      '<circle r="5" class="'+(valid?"eligible":"ineligible")+'" fill="'+(valid?"#176b61":"#a65e29")+'"/></g>');
    if (i === 0 || (i+1)%8 === 0 || (i === points.length-1 && (i%8 > 0 || points.length <= 8)))
      labels.push('<text x="'+x(i)+'" y="166" text-anchor="middle">'+(i+1)+'</text>');
  });
  const grid = [low, (low+high)/2, high].map(v =>
    '<text x="0" y="'+(y(v)+6)+'">'+num(v,3)+'</text><path d="M72 '+y(v)+' H806" stroke="#d4ded7"/>').join("");
  return '<article class="trend"><h2>'+names[metric]+' trên CV theo lượt</h2>'+
    '<p class="hint">Chọn một chấm để xem vì sao hệ thống thử cấu hình đó. Đường xanh nối điểm tốt nhất'+
    (secondary?' trong các lượt đủ điều kiện phụ. Chấm nâu là lượt dưới điều kiện phụ.':'.')+'</p>'+
    phasePicker(s)+'<div class="plot"><svg viewBox="0 0 816 176" role="group" aria-label="Chọn lượt thực nghiệm">'+
    grid+'<polyline points="'+path.join(" ")+'" fill="none" stroke="#76a240" stroke-width="3"/>'+
    dots.join("")+labels.join("")+'</svg></div>'+
    '<section id="inspector"><div class="chooser"><h3 id="trialTitle" aria-live="polite"></h3><div>'+
    '<button id="earlier" type="button" aria-label="Lượt trước">← Trước</button>'+
    '<button id="later" type="button" aria-label="Lượt sau">Sau →</button></div></div>'+
    '<div id="trialReason"></div><div class="inspectLinks"><button class="link" id="openTrial" type="button">Cấu hình và số đo ↓</button>'+
    '<button class="link" id="openDecision" type="button" hidden></button></div></section></article>';
}

function draw(s){
  const m=s.goal.metric, stat=(k,v)=>'<div><small>'+k+'</small><strong>'+v+'</strong></div>';
  $("runTitle").textContent=s.name;$("runSubtitle").textContent=(s.agent_model ? s.agent_model+" · " : "")+describe(s.goal)+" · "+s.label+" · Lớp dương "+s.positive;
  $("runSubtitle").textContent+=sequential(s)?" · Kiểm chứng từng lượt":" · Theo nhóm · 079";
  $("progress").innerHTML='<article><span class="chip">'+statusNames[s.status]+'</span><h3>'+esc(s.activity)+'</h3><progress aria-label="Số cấu hình đã đo" max="24" value="'+s.trials.length+'"></progress><small>'+s.trials.length+' / 24 cấu hình · '+s.calls+' lần gọi GPT</small></article>';
  const eligible=s.trials.filter(t=>!s.goal.secondary||t.values[s.goal.secondary]>=s.goal.minimum);
  const best=eligible.length?Math.max(...eligible.map(t=>t.values[m])):null;
  const stats='<div class="statgrid">'+stat("Điểm CV tốt nhất đủ điều kiện",best===null?"—":num(best))+
    stat("Logistic Regression · ngưỡng 0,50",s.baseline?num(s.baseline[m]):"…")+
    budgetView(s)+
    stat("Chi phí tính vào ngân sách",money(s.charged))+'</div>';
  const open=new Set([...$("output").querySelectorAll("details[open]")].map(d=>d.id));
  const trialRows=s.trials.map((t,i)=>{
    const rows=t.repeats.map((r,j)=>'<p>CV '+(j+1)+' · '+metricsLine(r)+'<br>TP '+r.TP+' · FP '+r.FP+' · FN '+r.FN+' · TN '+r.TN+'</p>').join("");
    return '<details id="trial'+i+'" class="trial"><summary><b>Lượt '+(i+1)+' · '+esc(familyName(t))+'</b> — '+num(t.values[m])+
      '</summary>'+trialRationale(s,i)+(sequential(s)&&planAt(s,i)?evidenceDetails(s,planAt(s,i)):"")+
      '<p>Ngưỡng '+num(t.cutoff,2)+' · '+metricsLine(t.values)+'</p>'+
      '<details id="raw'+i+'"><summary>Chi tiết kiểm định chéo và cấu hình '+esc(t.id)+'</summary>'+rows+
      '<pre>'+esc(JSON.stringify(t.config,null,2))+'</pre></details></details>';
  });
  const timeline = [];
  let first = 0;
  function appendTrials(end) {
    if (end <= first) return;
    const label = end === first + 1 ? "Lượt " + end : "Lượt " + (first + 1) + "–" + end;
    const purpose = first === 0 ? "Lịch khởi tạo cố định" : sequential(s)?"Một giả thuyết cho mỗi lượt":"Thử các biến thể theo kế hoạch sau lượt "+first;
    timeline.push('<details class="batch" id="batch'+first+'"><summary><b>'+label+'</b> · '+purpose+
      '</summary>'+trialRows.slice(first,end).join("")+'</details>');
    first = end;
  }
  if (sequential(s)) {
    for(let end=8;end<=trialRows.length;end+=8) appendTrials(end);
  } else {
    s.decisions.forEach((decision, i) => {
      appendTrials(decision.after);
      timeline.push(decisionView(s,decision,i));
    });
  }
  appendTrials(trialRows.length);
  const pending=sequential(s)&&planAt(s,trialRows.length);
  if(pending) timeline.push('<article><h3>Đề xuất cho lượt '+(pending.after+1)+'</h3>'+hypothesisView(s,pending)+'</article>');
  let final="";
  if(s.selected){
    const test=s.test;
    const full=s.evaluation==="full_cv";
    const training=full && s.export==="ready" && s.train_rows===s.rows
      ? '<h3>Mô hình tải về đã học trên '+num(s.train_rows,0)+'/'+num(s.rows,0)+' mẫu (100%).</h3>' : '';
    const cvNote=full
      ? '<p>Mỗi mẫu được dự đoán khi nằm ngoài phần huấn luyện của lượt chia đó. Điểm CV dùng để chọn mô hình và ngưỡng. Chưa có điểm trên dữ liệu độc lập.</p>' : '';
    const testChecks=[];
    if(test && s.goal.mode==="target")testChecks.push(names[m]+" trên test "+(test[m]>=s.goal.target?"đạt":"thấp hơn")+" mức "+limitText(s.goal.target));
    if(test && s.goal.secondary)testChecks.push(names[s.goal.secondary]+" trên test "+(test[s.goal.secondary]>=s.goal.minimum?"đạt":"thấp hơn")+" mức "+limitText(s.goal.minimum));
    const family = s.trials.find(t => t.id === s.winner)?.config.model_id;
    final='<article class="trace"><span class="chip">'+(s.status==="error" || s.status==="budget_exhausted" ? "Kết quả tại thời điểm dừng" : "Cấu hình đã chọn")+'</span><h2>'+esc(families[family] || s.winner)+' · Ngưỡng '+num(s.selected.cutoff,2)+'</h2><small>Mã cấu hình '+esc(s.winner)+'</small>'+winnerReason(s)+
      (s.stop && s.activity!==s.stop?'<p>'+esc(s.stop)+'</p>':'')+'<p>CV · '+metricsLine(s.selected.values)+'</p>'+
      (s.goal.secondary?'<p>'+(s.feasible?'Đạt điều kiện phụ':'Chưa đạt điều kiện phụ')+' trên CV · '+sideScore(s.selected,s.goal)+'.</p>':'')+
      training+cvNote+
      (test?'<h3>Test độc lập · '+num(test[m])+' '+names[m]+'</h3><p>'+s.test_rows+' mẫu · '+metricsLine(test)+'</p><p>TP '+test.TP+' · FP '+test.FP+' · FN '+test.FN+' · TN '+test.TN+'</p>':'')+
      (testChecks.length?'<p><b>'+testChecks.join(' · ')+'.</b></p>':'')+'<small>Chi phí theo usage '+money(s.usage)+'</small></article>';
  }
  const focused = document.activeElement.closest("summary")?.parentElement?.id;
  const control = $("output").contains(document.activeElement) ? document.activeElement.id : null;
  $("output").innerHTML=final+stats+curveView(s)+(timeline.length?'<section class="timeline"><h2>Diễn biến thực nghiệm</h2>'+timeline.join("")+'</section>':'');
  connectCurve(s);
  if (s.status !== "running") {
    const link = document.createElement("a");
    link.className = "download";
    link.href = ["demo","demo-steps"].includes(s.id) ? "/api/"+s.id : "/api/runs/" + s.id;
    link.download = "ml-studio-" + s.id + ".json";
    link.textContent = "Tải bản ghi phiên (.json)";
    const actions = document.createElement("div");
    actions.className = "exports";
    if (["done","budget_exhausted"].includes(s.status) && s.export === "ready") {
      const model = document.createElement("a");
      model.className = "download model";
      model.href = link.href + "/model.zip";
      model.textContent = s.status==="budget_exhausted"?"Tải mô hình khi dừng (.zip)":"Tải mô hình (.zip)";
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
  else if(control) $(control)?.focus({preventScroll:true});
}
function historyRow(s) {
  const parts = [];
  if(s.strategy) parts.push(sequential(s)?"Kiểm chứng từng lượt":"Theo nhóm · 079");
  if (s.updated_at) parts.push("Cập nhật " + new Date(s.updated_at * 1000).toLocaleString("vi-VN"));
  if (s.trials != null) parts.push(s.trials + "/24 cấu hình");
  if (s.cv_score != null) parts.push(names[s.goal.metric] + " trên CV " + num(s.cv_score));
  else if (s.test_score != null) parts.push(names[s.goal.metric] + " trên test " + num(s.test_score));
  return '<article class="historyrow"><div><small>'+esc(statusNames[s.status] || s.status)+'</small><h3>'+
    esc(s.name)+'</h3><p>'+esc(describe(s.goal))+'</p><small>'+esc(parts.join(" · "))+
    '</small></div><a href="#run/'+s.id+'">Xem phiên →</a></article>';
}
async function route() {
  const version = ++routeVersion;
  clearTimeout(timer);
  message("error", "");
  const hash = location.hash.slice(1), match = /^run\/([a-f0-9]{32})(?:\/([1-9]|1\d|2[0-4]))?$/.exec(hash);
  const demoMatch = /^(demo-steps|demo)(?:\/([1-9]|1\d|2[0-4]))?$/.exec(hash);
  const demo = demoMatch?.[1];
  const requestedTrial = match?.[2] || demoMatch?.[2];
  $("demoNote").hidden=!demo;
  if (demo) {
    $("otherDemo").href=demo==="demo"?"#demo-steps":"#demo";
    $("otherDemo").textContent=demo==="demo"?"Xem mẫu từng lượt trên Taiwanese Bankruptcy":"Xem mẫu 079 trên Breast Cancer";
  }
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
    activeTrial=requestedTrial?Number(requestedTrial)-1:null;
    manualSelection=activeTrial!==null;
    $("runTitle").textContent = "Theo dõi phiên";
    $("runSubtitle").textContent = "";
    $("output").replaceChildren();
    $("progress").textContent = "Đang tải phiên…";
    let lastView = "";
    const poll = async () => {
      try {
        const state = await api(demo ? "/api/"+demo : "/api/runs/" + match[1]);
        if (version !== routeVersion) return;
        message("error","");
        const view = JSON.stringify(state);
        if (view !== lastView) {
          if (!lastView && activeTrial!==null && !state.trials[activeTrial]) {
            activeTrial=null;
            manualSelection=false;
          }
          draw(state);
          if (!lastView && requestedTrial) $("output").querySelector(".trend")?.scrollIntoView({block:"start"});
        }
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
