import {ideas} from './data.js';
// Provider boundary: a future server-side AI provider can implement the same
// generate(filters, seen) contract, returning a validated concept and version.
export function candidates({version='all',category='all'}={}){
 return ideas.filter(i=>(version==='all'||i.version==='both'||i.version===version)&&(category==='all'||category===i.category));
}
export function generate(filters,seen=[],random=Math.random){
 const pool=candidates(filters);
 if(!pool.length)return null;
 const unseen=pool.filter(i=>!seen.includes(i.id));
 const list=unseen.length?unseen:pool;
 const concept=list[Math.floor(random()*list.length)];
 const version=filters.version!=='all'?filters.version:concept.version==='both'?(random()<.5?'20':'21'):concept.version;
 const remaining=unseen.length?seen:seen.filter(id=>!pool.some(i=>i.id===id));
 return {concept,version,seen:[...remaining,concept.id],hardcore:!!filters.hardcore};
}
export const localProvider={generate};

// Mix story constraints with a suitable base concept, rather than returning only fixed titles.
const rules=[
 ['Không được dùng teleport','Không dùng lệnh dịch chuyển hoặc waypoint teleport trong thử thách.'],
 ['Chỉ một chuyến tiếp tế mỗi chặng','Mỗi chặng chỉ được trở về căn cứ tiếp tế đúng một lần.'],
 ['Chỉ dùng tài nguyên tự kiếm','Không lấy tài nguyên hay trang bị có sẵn ngoài thử thách.'],
 ['Mỗi chặng phải mở khóa một phần thưởng','Đặt ba mốc, mỗi mốc hoàn thành mới được mở khóa một phần thưởng đã chuẩn bị.'],
 ['Không đổi bộ trang bị giữa chặng','Chốt trang bị ở đầu từng chặng và chỉ nâng cấp sau khi kết thúc chặng.'],
 ['Chỉ mang một ba lô','Giới hạn đồ mang theo mỗi chuyến đi trong một ba lô hoặc phần kho đồ tương đương.'],
 ['Mỗi thất bại phải đánh đổi','Sau thất bại, bỏ một món đồ không thiết yếu rồi tiếp tục.'],
 ['Không mua vật phẩm hoàn thành mục tiêu','Tự thu thập hoặc chế tạo các vật phẩm mục tiêu thay vì mua từ NPC.']
];
const twists=[
 'Một lần thử thất bại: giữ cảnh sai lầm và thay đổi chiến thuật trước khi tiếp tục.',
 'Thêm một thử thách phụ liên quan trực tiếp tới mục tiêu, sau đó mới mở khóa chặng cuối.',
 'Chia mục tiêu thành ba mốc rõ ràng; ở mốc giữa, thử phương án nhanh rồi sửa khi không đạt.',
 'Ở chặng cuối, giới hạn số lần tiếp tế và cho thấy sự chuẩn bị ban đầu có hiệu quả hay không.',
 'Đặt một thử thách kiểm chứng thành quả ở giữa video và nâng độ khó trong lần kiểm chứng cuối.',
 'Trình bày hai lựa chọn có đánh đổi; chọn một phương án và cho thấy kết quả thực tế.'
];
export function dynamicGenerate(filters,seen=[],random=Math.random){
 const b=generate(filters,seen,random);if(!b)return null;
 const [rule,detail]=rules[Math.floor(random()*rules.length)];
 const twist=twists[Math.floor(random()*twists.length)];
 const base=b.concept;
 const c={...base,id:'ai-'+crypto.randomUUID(),title:base.title+' – '+rule,goal:base.goal+' Luật thử thách: '+detail,obstacle:twist,hook:'Cho thấy thành quả hoặc thử thách cuối, sau đó giải thích luật: '+rule+'.',composition:base.composition+' Làm nổi bật một hình ảnh thể hiện luật thử thách.',origin:'Tổ hợp offline',baseId:base.id};
 return {...b,concept:c};
}
