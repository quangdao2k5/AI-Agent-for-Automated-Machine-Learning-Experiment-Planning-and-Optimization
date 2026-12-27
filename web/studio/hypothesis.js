"use strict";
// Render immutable, pre-measurement proposals separately from their measured outcomes.
const sequential = s => s.strategy==="hypothesis-v1";
const planAt = (s,index) => s.decisions.find(d=>d.stage==="hypothesis" && d.after===index);
const magnitude = v => v!==0 && Math.abs(v)<.000005 ? "dưới 0,00001" : num(Math.abs(v),5);
const changeScore = v => (v>0?"+":v<0?"−":"")+magnitude(v);
const hypothesisStatus = {met:"Chỉ số tăng như dự báo",missed:"Chỉ số giảm, trái dự báo",tied:"Chỉ số không đổi"};
function featureCount(value,n) {
  if (value===1) return n;
  if (value==="sqrt") return Math.max(1,Math.floor(Math.sqrt(n)));
  if (value==="log2") return Math.max(1,Math.floor(Math.log2(n)));
  return null;
}
function editLabel(d,n) {
  const fmt = x => {
    if (x===null) return d.parameter==="class_weight"?"đều":"không giới hạn";
    if (d.parameter==="max_features" && n) {
      const count=featureCount(x,n);
      if (count!==null) return count===n?"cả "+n:count+" trên "+n;
    }
    const labels = {sqrt:"căn bậc hai",balanced:"cân bằng",uniform:"đều",distance:"theo khoảng cách"};
    return esc(labels[x]??(typeof x==="number"?limitText(x):x));
  };
  return esc(paramLabels[d.parameter]||d.parameter)+" · "+fmt(d.old)+" → "+fmt(d.new);
}
function evidenceNote(s,d) {
  const previous=planAt(s,d.after-1), p=previous?.outcome;
  if(!p) return "Sau tám lượt đầu, "+reference(s,leading(s.trials.slice(0,d.after),s.goal))+
    " đứng đầu theo tiêu chí đã chọn.";
  const base=turnOf(s,byId(s,previous.parent));
  const metrics=[...new Set([s.goal.metric,p.signal,"recall","precision"])];
  return "Lượt "+d.after+" thử "+esc(families[previous.family])+". "+editLabel(previous,s.features)+
    ". So với lượt "+base+" ở cùng ngưỡng "+num(p.fixed_cutoff,2)+", "+
    metrics.map(k=>measuredChange(p,k)).join(" · ")+".";
}
// Describe the observed choice, without inferring the model's intent from the eventual score.
function nextChoice(s,d) {
  const previous=planAt(s,d.after-1), parent=byId(s,d.parent);
  const base="lượt "+turnOf(s,parent);
  if (!previous) return "GPT chọn "+reference(s,parent)+" làm mốc cho thay đổi đầu tiên.";
  if (s.trials[d.after-1].id===d.parent)
    return "GPT giữ cấu hình vừa đo ở "+base+" làm mốc và "+
      (previous.parameter===d.parameter?"thử tiếp cùng tham số.":"chuyển sang chỉnh "+esc(paramLabels[d.parameter]||d.parameter)+".");
  if (previous.parent===d.parent) {
    const numeric=[d.old,d.new,previous.new].every(v=>typeof v==="number");
    const reverse=numeric && (d.new-d.old)*(previous.new-d.old)<0;
    const action=previous.parameter!==d.parameter?"thử một tham số khác":
      reverse?"thử cùng tham số theo chiều ngược lại":"thử một giá trị khác của cùng tham số";
    return "GPT quay lại cấu hình gốc ở "+base+" để "+action+".";
  }
  return (previous.family!==d.family?"GPT đổi họ mô hình, chọn ":"GPT đổi mốc so sánh sang ")+reference(s,parent)+".";
}
// This statement is available before training. Never infer intent from the outcome.
function predictionText(s,d) {
  const parent=byId(s,d.parent);
  const count=d.parameter==="max_features" && s.features ? featureCount(d.new,s.features) : null;
  const actions={
    max_depth:d.new===null?"việc bỏ giới hạn độ sâu":"việc giới hạn độ sâu tối đa ở mức "+esc(d.new),
    min_samples_leaf:"việc yêu cầu mỗi lá có ít nhất "+esc(d.new)+" mẫu",
    n_estimators:"việc dùng "+esc(d.new)+" cây",
    class_weight:d.new==="balanced"?"việc tăng trọng số cho lớp ít mẫu":"việc đặt trọng số hai lớp bằng nhau"
  };
  const change=count===null?(actions[d.parameter]||"thay đổi này"):"việc xét "+(count===s.features?"cả ":"")+count+
    " đặc trưng ở mỗi nút của cây";
  const forecast="GPT dự báo "+change+" sẽ giúp "+names[d.signal]+" vượt mức "+
    num(parent.values[d.signal],5)+" của lượt "+turnOf(s,parent)+".";
  // The recorded move and signal define the test. Keep the verbatim rationale
  // and its direction checks together in the source panel.
  if (s.evaluation==="full_cv") return forecast+" Studio so sánh hai cấu hình ở cùng ngưỡng "+num(parent.cutoff,2)+".";
  const warning=d.warnings?.mechanism;
  if (warning && warning!=="unverified_number")
    return forecast+' <span class="caution">'+esc(warning)+'</span>';
  if (warning || count!==null) return forecast;
  return esc(d.plan.mechanism);
}
function measuredChange(o,metric) {
  const delta=o.after[metric]-o.before[metric];
  return names[metric]+(delta===0?" không đổi":(delta>0?" tăng ":" giảm ")+magnitude(delta));
}
function addedErrors(d) {
  const e=d.error_check;
  return e ? ["FP","FN"].filter(k=>e.after[k]>e.before[k]) : [];
}
// Compare only already measured variants of the very same parent and parameter.
// This is a UI comparison, not a claim about which records GPT considered.
function earlierEdits(s,d) {
  const prior=s.decisions.filter(p=>p.after<d.after && p.outcome && p.parent===d.parent &&
    p.parameter===d.parameter && p.outcome.fixed_cutoff===byId(s,d.parent)?.cutoff);
  if (!prior.length) return "";
  return '<div class="editHistory"><b>Các lần thử trước từ cùng mốc</b>'+
    prior.map(p=>'<div>Lượt '+(p.after+1)+' · '+editLabel(p,s.features)+
      '. '+measuredChange(p.outcome,s.goal.metric)+'.</div>').join("")+'</div>';
}
function errorComparison(s,d) {
  const e=d.error_check;
  if (!e) return "";
  const labels={FP:"Báo nhầm",FN:"Bỏ sót"};
  const rows=["FP","FN"].map(k=>{
    const diff=e.after[k]-e.before[k];
    const direction=diff===0?"không đổi":(diff>0?"tăng ":"giảm ")+num(Math.abs(diff),2);
    return '<div><span>'+labels[k]+' ('+k+')</span><b>'+num(e.before[k],2)+' → '+num(e.after[k],2)+
      '</b><span class="'+(diff>0?"caution":"")+'">'+direction+'</span></div>';
  });
  const more=addedErrors(d);
  const tradeoff=d.outcome.primary_delta>0 && more.length ?
    '<div class="caution">'+names[s.goal.metric]+' tăng nhưng số ca '+
      more.map(k=>k==="FP"?"báo nhầm":"bỏ sót").join(" và ")+' cũng tăng.</div>' : "";
  return '<div class="errorCheck">Số ca trung bình qua '+e.repeats+' lần chia CV, cùng ngưỡng '+
    num(d.outcome.fixed_cutoff,2)+'<div class="errorCounts">'+rows.join("")+'</div>'+tradeoff+'</div>';
}
function hypothesisView(s,d) {
  const o=d.outcome, primary=s.goal.metric, t=s.trials[d.after];
  const why='<div class="why"><div><b>Phản hồi trước lượt '+(d.after+1)+'</b>'+evidenceNote(s,d)+
    '</div><div><b>Quyết định sau phản hồi</b>'+nextChoice(s,d)+earlierEdits(s,d)+
    '</div><div><b>Dự báo của GPT trước khi đo</b>'+predictionText(s,d)+'</div></div>';
  const heading='<div class="editLine"><b>'+editLabel(d,s.features)+'</b><span>Dự báo '+names[d.signal]+' tăng</span></div>';
  if (!o || !t) return heading+why+'<p class="follow">'+(s.status==="running"?"Chờ kết quả kiểm định chéo.":"Chưa đo xong, không chấm dự báo.")+'</p>';
  const wins=o.paired.filter(x=>x>0).length;
  const comparison='<div class="paired '+(o.status==="met"?"gain":"")+'"><div><b>'+hypothesisStatus[o.status]+
    '</b> · Giữ ngưỡng '+num(o.fixed_cutoff,2)+' của lượt '+turnOf(s,byId(s,d.parent))+
    '</div><strong>'+names[o.signal]+' '+num(o.before[o.signal],5)+' → '+num(o.after[o.signal],5)+
    ' ('+changeScore(o.delta)+')</strong><div>Tăng ở '+wins+'/'+o.paired.length+' lần chia CV. '+
    [...new Set([primary,'precision','recall'])].filter(k=>k!==o.signal).map(k=>measuredChange(o,k)).join(" · ")+
    '</div>'+errorComparison(s,d)+'</div>';
  const next=planAt(s,d.after+1);
  const last=leading(s.trials.slice(0,d.after),s.goal);
  const side=s.goal.secondary;
  let result=o.feasible?(o.new_leader?"Đứng đầu từ lượt này.":"Giữ cấu hình dẫn đầu trước đó."):
    (o.new_leader?"Tạm xếp đầu theo chỉ số phụ, chưa có cấu hình đạt yêu cầu.":"Chưa đủ điều kiện phụ.");
  if (side && o.feasible && last && eligibleFor(last,s.goal) && t.values[primary]===last.values[primary]) {
    const cmp=t.values[side]-last.values[side];
    result=names[primary]+" bằng lượt "+turnOf(s,last)+". "+(cmp===0?"Hai chỉ số cùng bằng nhau, giữ lượt trước.":
      names[side]+(cmp>0?" cao hơn nên lượt này dẫn đầu.":" thấp hơn nên giữ lượt trước."));
  }
  const cutoffEffect=t.values[primary]-o.after[primary];
  const tuned=t.cutoff!==o.fixed_cutoff?" (đổi ngưỡng làm điểm "+(cutoffEffect===0?"không đổi":(cutoffEffect>0?"tăng ":"giảm ")+magnitude(cutoffEffect))+")":"";
  const follow=next?' Lượt '+(d.after+2)+' thử '+esc(families[next.family])+' · '+editLabel(next,s.features)+'.':
    s.status==="running"?" Đang cập nhật.":" "+esc(s.stop||"");
  return heading+why+comparison+'<p class="follow"><b>Xếp hạng sau khi chọn ngưỡng '+num(t.cutoff,2)+'</b> '+
    names[primary]+' '+num(t.values[primary],5)+tuned+(side?' · '+sideScore(t,s.goal):'')+'. '+result+follow+'</p>';
}
function evidenceDetails(s,d) {
  const parent=byId(s,d.parent);
  const o=d.outcome;
  const checks=[...new Set([d.warnings?.update,d.warnings?.mechanism])].filter(w=>w && w!=="unverified_number");
  return '<details id="evidence'+d.after+'"><summary>Đối chiếu với lượt '+turnOf(s,parent)+' và xem các lựa chọn GPT nhận được</summary>'+
    (o?'<p>'+names[o.signal]+' thay đổi theo từng lần chia CV · '+o.paired.map(changeScore).join(" · ")+'</p>'+
    '<p>Cùng ngưỡng '+num(o.fixed_cutoff,2)+'</p><p>Gốc · '+metricsLine(o.before)+'</p><p>Mới · '+metricsLine(o.after)+'</p>':'')+
    '<p>GPT chọn '+esc(d.plan.move)+' trong '+Object.keys(d.context.menu).length+' thay đổi hợp lệ. Các số đo trong yêu cầu lấy từ kiểm định chéo.</p>'+
    '<pre>'+esc(JSON.stringify(d.context,null,2))+'</pre>'+
    '<p><b>Đề xuất gốc của GPT trước khi đo</b></p>'+
    '<p>Thay đổi đã chọn so với lượt '+turnOf(s,parent)+' · '+editLabel(d,s.features)+
    '. Phần dưới là nguyên văn đề xuất trước khi đo. Hai dòng Gốc và Mới ở trên là kết quả CV.</p>'+
    checks.map(w=>'<p class="caution">'+esc(w)+'</p>').join("")+
    '<pre>'+esc(JSON.stringify(d.plan,null,2))+'</pre></details>';
}
function compareLinks(s,measured) {
  if (s.evaluation!=="full_cv") return "";
  const g=s.goal, start=leading(s.trials.slice(0,8),g);
  const button=(t,caption)=>'<button type="button" data-jump="'+(turnOf(s,t)-1)+'">'+
    caption+' · Lượt '+turnOf(s,t)+'</button>';
  const links=[];
  if (eligibleFor(start,g)) links.push(button(start,"Tốt nhất sau 8 lượt"));
  const excluded=s.trials.filter(t=>!eligibleFor(t,g)).sort((a,b)=>b.values[g.metric]-a.values[g.metric])[0];
  const miss=measured.find(d=>d.outcome.status==="missed" && planAt(s,d.after+1)?.outcome);
  if (excluded) links.push(button(excluded,"Dưới mức "+names[g.secondary]));
  else if (miss) links.push(button(s.trials[miss.after],"Dự báo sai"));
  const winner=byId(s,s.winner);
  if (winner && winner!==start && winner!==excluded) links.push(button(winner,"Được chọn"));
  return links.length?'<div class="compareLinks">So sánh nhanh '+links.join("")+'</div>':"";
}
function hypothesisSummary(s) {
  const measured=s.decisions.filter(d=>d.outcome);
  if(!measured.length) return "";
  const gains=measured.filter(d=>d.outcome.status==="met").length;
  const improvements=measured.filter(d=>d.outcome.new_leader && d.outcome.feasible);
  const links=rows=>rows.map(d=>'<button type="button" data-jump="'+d.after+'">Lượt '+(d.after+1)+'</button>').join("");
  const change=improvements.length?links(improvements):"Chưa có";
  const tradeoffs=measured.filter(d=>d.outcome.primary_delta>0 && addedErrors(d).length);
  const review=tradeoffs.length?'<div class="tradeoffs">'+names[s.goal.metric]+
    ' tăng ở ngưỡng gốc nhưng báo nhầm hoặc bỏ sót tăng '+links(tradeoffs)+'</div>':"";
  return '<div class="hypSummary"><div><b>'+gains+'/'+measured.length+' dự báo tăng đúng</b> khi giữ nguyên ngưỡng của lượt gốc.'+
    '<br>Đồ thị dùng ngưỡng tốt nhất của từng cấu hình.</div><div>Lượt mới dẫn đầu'+(s.goal.secondary?' và đủ điều kiện':'')+' '+change+'</div>'+review+compareLinks(s,measured)+'</div>';
}
