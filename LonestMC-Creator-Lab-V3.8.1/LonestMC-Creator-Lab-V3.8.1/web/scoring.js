// Editorial rubric. Never derives a score from YouTube API metrics or metadata.
export const criteria=[
 ['clarity','Dễ hiểu',20,'Tiêu đề ngắn, luật và mục tiêu rõ ràng.'],
 ['appeal','Độ hấp dẫn',20,'Có hook, biến cố và cao trào đáng xem.'],
 ['thumbnail','Tiềm năng thumbnail',20,'Hình ảnh chủ đạo rõ, chữ ngắn và dễ đọc.'],
 ['novelty','Độ mới lạ',15,'Khác những video / concept bạn từng làm.'],
 ['feasibility','Khả thi sản xuất',15,'Mod phù hợp, lượng công sức vừa sức, 30–35 phút.'],
 ['trend','Xu hướng chủ đề',10,'Đánh giá biên tập của bạn sau khi tự nghiên cứu.']
];
const words=s=>String(s||'').trim().split(/\s+/).filter(Boolean);
const clamp=n=>Math.max(1,Math.min(5,Math.round(n)));
const norm=s=>String(s||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').replace(/[^a-z0-9]+/g,' ').trim();
export function suggest(i,records=[]){
 const w=words(i.title).length, thumb=words(i.thumb).length, matches=records.some(r=>r.conceptId!==i.id&&norm(r.title)===norm(i.title));
 const verified=Array.isArray(i.verified)&&i.core?.length&&i.core.every(n=>i.verified.some(m=>m.name===n&&m.versionId));
 const core=(i.core||[]).length,extra=(i.extra||[]).length;
 return {
  clarity:clamp(2+(w>=4&&w<=15?1:0)+(words(i.goal).length>=3?1:0)+(w<=20?1:0)),
  appeal:clamp(2+(i.hook?1:0)+(i.obstacle?1:0)+(i.beats?.length===3?1:0)),
  thumbnail:clamp(2+(thumb>=2&&thumb<=4?2:thumb<=6&&thumb>0?1:0)+(i.composition?1:0)),
  novelty:matches?1:3,
  feasibility:clamp(2+(core>=1&&core<=3?1:0)+(extra<=2?1:0)+(verified?1:0)),
  trend:null
 };
}
export function cleanRatings(value){if(!value||typeof value!=='object')return null;let result={};for(const [k] of criteria){const v=value[k];result[k]=Number.isInteger(v)&&v>=1&&v<=5?v:null;}return result;}
export function score(value){let sum=0,weight=0;for(const [k,,w] of criteria){const v=value?.[k];if(Number.isInteger(v)&&v>=1&&v<=5){sum+=v*w/5;weight+=w}}return {total:weight?Math.round(sum/weight*100):null,coverage:weight}}
export function renderScore({i,ratings,esc}){
 const tips={clarity:'Rút gọn tiêu đề, chọn một mục tiêu rõ ràng.',appeal:'Thêm một biến cố có hậu quả rõ và một cảnh cao trào.',thumbnail:'Chọn một chủ thể lớn, tương phản rõ, chữ 2–4 từ.',novelty:'Đổi mục tiêu, cơ chế hoặc mod trung tâm; so với video của chính bạn.',feasibility:'Thử mod chung, giảm cày cuốc, ước lượng thời gian quay.',trend:'Nghiên cứu chủ đề rồi tự chấm nếu có cơ sở.'};
 const low=criteria.filter(([k])=>ratings[k]==null||ratings[k]<=3).map(([k,n])=>'<li><b>'+esc(n)+':</b> '+esc(tips[k])+'</li>').join('');
 const s=score(ratings), label=s.total===null?'Chưa đánh giá':s.total>=80?'Nên ưu tiên xem xét':s.total>=60?'Cần tinh chỉnh':'Nên phát triển thêm';
 return '<section class="panel concept-score"><div class="panelhead"><h2>Tiềm năng concept</h2><small>Điểm biên tập · không phải YouTube Analytics</small></div><div class="score-summary"><div><strong>'+ (s.total??'—') +'<span>/100</span></strong><p>'+esc(label)+'</p></div><span class="tag '+(s.coverage===100?'green':'')+'">Đã chấm '+s.coverage+'% trọng số</span></div><p class="notice">Gợi ý ban đầu dựa trên cấu trúc concept, số mod và file đã xác minh; không đánh giá chất lượng thật. Chỉnh từng mục từ 1 (yếu) đến 5 (tốt). Xu hướng chưa đánh giá mặc định, không tự lấy điểm từ số liệu YouTube.</p>'+criteria.map(([k,name,w,desc])=>{const value=ratings[k];return '<div class="score-metric"><div class="score-metric-head"><label for="score-'+k+'">'+esc(name)+' <small>· '+w+'%</small></label><b>'+ (value==null?'Chưa chấm':value*20+'/100') +'</b></div><div class="score-bar"><i style="width:'+((value||0)*20)+'%"></i></div><div class="score-inputs"><small>'+esc(desc)+'</small><select id="score-'+k+'" data-score="'+k+'" aria-label="'+esc(name)+'">'+[['','Chưa chấm'],['1','1 – Yếu'],['2','2 – Cần cải thiện'],['3','3 – Trung bình'],['4','4 – Tốt'],['5','5 – Rất tốt']].map(([v,t])=>'<option value="'+v+'" '+(String(value??'')===v?'selected':'')+'>'+t+'</option>').join('')+'</select></div></div>'}).join('')+(low?'<div class="score-tips"><h3>Gợi ý cải thiện</h3><ul>'+low+'</ul></div>':'')+'<div class="buttons"><button id="scoreReset" class="button-small">Đặt lại gợi ý</button><button id="scoreSave" class="button-small">Lưu điểm vào kho</button></div><p class="notice">Điểm = trung bình có trọng số các mục đã chấm, quy đổi /100. Đây là công cụ ưu tiên sản xuất độc lập của Lab, không dự đoán lượt xem, CTR hay retention.</p></section>';
}
