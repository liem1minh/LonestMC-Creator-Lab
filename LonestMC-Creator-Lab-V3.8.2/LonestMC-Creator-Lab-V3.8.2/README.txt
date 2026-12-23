LONESTMC CREATOR LAB V3.8.2 — CURSEFORGE POLICY GUARD
========================================
CÀI ĐẶT WINDOWS
1. Sao lưu JSON trong bản cũ, tắt CMD của bản cũ, giải nén toàn bộ ZIP.
2. Cần Python 3.10+ (https://www.python.org/downloads/), chọn Add Python to PATH.
3. Chạy START.bat, giữ CMD mở. Truy cập http://127.0.0.1:8765.
   Cùng trình duyệt + địa chỉ cũ thì dữ liệu đã lưu vẫn dùng chung.
   Nếu chưa thấy dữ liệu, nhập bản sao lưu JSON.

TRENDING RADAR — YOUTUBE DATA API V3
1. Mở https://console.cloud.google.com/ và chọn/tạo project riêng.
2. Bật YouTube Data API v3:
   https://console.cloud.google.com/apis/library/youtube.googleapis.com
3. Credentials > Create credentials > API key:
   https://console.cloud.google.com/apis/credentials
   Nên hạn chế API key chỉ cho YouTube Data API v3.
4. Vào Trending Radar, dán key YouTube, nhập từ khóa (VD Minecraft zombie),
   chọn 7 ngày, lượt xem hoặc mới nhất, trên 20 phút hoặc mọi thời lượng.
5. Bấm Tìm video; app lấy kết quả và thống kê công khai từ YouTube Data API.
   VN + relevanceLanguage=vi chỉ ưu tiên kết quả khu vực/ngôn ngữ, không
   phải dữ liệu địa lý lượt xem. Lượt xem là tổng công khai, không phải
   tốc độ tăng. Không thể coi danh sách là toàn bộ xu hướng Minecraft VN.
6. Bấm Lấy cảm hứng, chỉnh chủ đề/góc khai thác để tránh sao chép,
   chọn từ khóa tìm mod (tiếng Anh), bấm Chuyển sang tạo concept.
7. Chọn AI, phiên bản, model; bấm Tạo ý tưởng bằng AI.
   Google có quota cho YouTube Data API, tránh bấm tìm liên tục.
   https://developers.google.com/youtube/data/determine_quota_cost

GOOGLE TRENDS
- Trending Radar > Google Trends > Tải xu hướng VN hiện tại:
  lấy RSS Trending Now công khai, là Google Search chung (không riêng game).
- Để nghiên cứu Minecraft riêng: nhập các từ khóa phân cách bằng dấu phẩy,
  mở Explore; kiểm tra Việt Nam, YouTube Search, khoảng thời gian.
  Tải CSV biểu đồ Mức độ quan tâm theo thời gian hoặc Cụm từ tìm kiếm liên quan.
  Nhập CSV vào Lab, chọn cụm từ hoặc cột muốn phát triển concept.
- Chỉ số 0–100 là mức quan tâm tương đối của nguồn, không phải lượt tìm.
- API Google Trends chính thức hiện yêu cầu quyền alpha:
  https://developers.google.com/search/apis/trends
  V3 không tích hợp endpoint alpha chưa được cấp quyền; thay vào đó dùng RSS
  chính thức và CSV từ Google Trends. Không mô phỏng dữ liệu trending.
  https://trends.google.com/trending?geo=VN
  https://trends.google.com/trends/explore?geo=VN&gprop=youtube

TẠO CONCEPT
- Tạo tổ hợp mới: 32 concept nền kết hợp 8 luật và 6 biến cố (tối đa 1.536
  tổ hợp lý thuyết, trước khi lọc phiên bản/chủ đề). Offline, không cần AI.
- Chọn concept mẫu gốc: giữ nguyên generator cũ.
- AI: Ollama (qwen3.5:2b hoặc qwen2.5:1.5b) hoặc Gemini.
  Bật Ollama, bấm lấy danh sách model. Gemini: dán key Google AI Studio,
  chọn model văn bản có quota. Tùy chọn tự chuyển model chỉ thử danh sách đã cấu hình.
- Modrinth tra cứu file đúng loader và phiên bản; liên kết CurseForge vẫn có.
  Tương thích từng file không bảo đảm mod chạy chung. Offline chỉ gợi ý.
- Concept 30–35 phút, không dùng định dạng 100 ngày.
- Tìm kiếm mod mới bằng Vừa cập nhật hoặc Mới đăng.
- AI dùng chủ đề bạn chọn, yêu cầu, danh sách mod và tiêu đề gần đây đã lưu
  để hạn chế trùng lặp; không bảo đảm khác hoàn toàn.
- Lưu ý tưởng, ghi chú, tiến độ và xuất/nhập bản sao lưu như V2.1.
- Đã gỡ nhà cung cấp OpenAI API khỏi UI và máy chủ; ý tưởng cũ vẫn đọc được.

QUYỀN RIÊNG TƯ / GIỚI HẠN
Key Gemini và YouTube chỉ giữ trong bộ nhớ phiên, không lưu vào bản sao lưu.
Chỉ server local gọi API. Nếu chọn Gemini, chủ đề đã chọn, yêu cầu, các tiêu đề
đã lưu gần đây và mô tả mod sẽ gửi tới Gemini. Ollama xử lý AI trên máy;
Modrinth, YouTube và Google Trends vẫn cần mạng. Dữ liệu tìm kiếm thô trong
Radar chỉ tồn tại trong phiên, không lưu kho lâu dài.
Không có API nào tự bảo đảm video sẽ thành công hoặc dự đoán lượt xem.

SỬA LỖI OLLAMA V3.1
- Dùng JSON Schema để giới hạn cấu trúc đầu ra Ollama.
- Mã mod đơn giản M1–M8; chỉ nhận đúng mã/tên duy nhất trong danh sách đã
  kiểm tra Modrinth. Loại mod bổ trợ không xác minh được, có thông báo.
- Rút gọn prompt cho Qwen nhỏ; tự thử lại một lần nếu đầu ra sai cấu trúc.
- Mỗi lượt Ollama chờ tối đa 360 giây. Không tự chuyển sang AI khác.
- Nếu Ollama cũ báo HTTP 400 với JSON Schema, cập nhật Ollama lên bản mới.

BỘ LỌC YOUTUBE V3.2
- Mặc định: lọc video có ngôn ngữ audio vi hoặc metadata vi hoặc tiêu đề
  có dấu hiệu tiếng Việt. Nếu audio khai báo không phải tiếng Việt, loại.
- Chế độ kênh VN: chỉ lấy kênh có snippet.country=VN do kênh tự khai báo.
  Kênh Việt chưa điền quốc gia sẽ bị bỏ sót.
- Chế độ tất cả: không lọc ngôn ngữ/quốc gia kênh, vẫn dùng regionCode VN.
- Ưu tiên từ khóa tiếng Việt và sắp xếp Liên quan. Tìm kiếm tối đa 2 trang
  (100 video ứng viên) khi đang lọc và ít kết quả. Không dùng kết quả ngoại
  để lấp đầy nếu không tìm đủ tiếng Việt.
- Không có thông tin vị trí khán giả từ API công khai; lượt xem là toàn bộ.

V3.3 — GAMEPLAY MOD DISCOVERY
- Tạo AI sử dụng bộ tìm mod gameplay riêng, lọc danh mục adventure, mobs,
  worldgen, equipment, magic, technology và các danh mục nội dung khác.
  Loại các mod tiện ích, tối ưu hóa, thư viện, minimap được nhận diện.
- Ưu tiên từ khóa Modrinth bạn nhập, rồi chủ đề Radar/prompt, rồi bộ lọc chủ
  đề. Nếu không có tín hiệu nhận diện, chọn ngẫu nhiên một chủ đề gameplay.
  Mỗi lần dò tối đa 3 truy vấn; đối chiếu file đúng loader/phiên bản.
- Cân bằng: phối hợp kết quả phù hợp và ít lượt tải. Khám phá mod ít quen
  thuộc: ưu tiên mod có tối đa 250.000 lượt tải dựa trên dữ liệu Modrinth.
  Đây là ngưỡng khám phá, không phải đánh giá chất lượng hoặc độ hiếm.
- Khám phá mod gameplay: xem danh sách trước khi tạo AI, không cần API AI.
  Tìm mod thường: vẫn dùng công cụ tìm rộng để tìm mod tiện ích khi cần.
- Hiện mô tả gốc (thường tiếng Anh), lượt tải và file đã kiểm tra. AI phải
  chọn mod chính phù hợp mục tiêu, mod bổ trợ không bắt buộc. Không tự
  lấp danh sách bằng thư viện/tiện ích nếu không tìm được mod nội dung.
- Bộ lọc dựa trên mô tả và danh mục, có thể bỏ sót hoặc hiểu sai mod.
  Kiểm tra trang mod và chơi thử trước khi quay.
- Có nút Dùng làm mod trung tâm trong danh sách gameplay; kiểm tra lại file
  tương thích và bắt buộc AI dùng mod đã chọn làm mod chính.
- Trong chế độ mod ít quen thuộc, nếu có mod dưới ngưỡng 250.000 lượt tải
  đã xác minh thì AI chỉ chọn từ nhóm đó (trừ mod trung tâm do bạn chọn).


V3.4 — TỰ ĐỔI MODEL AI
- Khi chọn Gemini, bật tùy chọn tự đổi model (mặc định bật).
- Model chính được thử trước. Sau đó thử tối đa 3 model Gemini dự phòng
  do bạn liệt kê, bỏ qua tên trùng. Mặc định: gemini-3.5-flash-lite,
  gemini-3.1-flash-lite. Chọn tên đang có trong danh sách model của key.
- Lỗi HTTP 503, 429, 404, kết nối hoặc cấu trúc AI không hợp lệ đều chuyển
  sang ứng viên kế tiếp. Sau khi hết Gemini, thử model Ollama đã cài:
  model đã chọn ở Ollama, rồi qwen3.5:2b, qwen2.5:1.5b.
- Không tự tải model, không gửi Gemini key sang Ollama, không chuyển
  Ollama sang dịch vụ cloud. Cùng một bộ mod xác minh và chủ đề được dùng
  lại cho toàn bộ quá trình; chỉ lưu concept vượt qua kiểm tra cấu trúc.
- Các model Gemini có thể tính phí nếu project có billing; Lab không kiểm
  tra hạn mức/biểu giá của tài khoản. Chỉ dùng model bạn chấp thuận.
- Nếu tất cả thất bại, xem lỗi từng model, hoặc tạo ý tưởng offline.
- Có thể chờ nhiều phút nếu dịch vụ bị timeout hoặc Ollama xử lý chậm.
- Khi thành công, tên model thực tế và lịch sử chuyển model hiện trên
  concept. Tắt tùy chọn để chỉ dùng model đã chọn.


V3.5 — DANH SÁCH GEMINI FREE TIER TỰ ĐỘNG
- Chọn Gemini và giữ chế độ tự chọn Free Tier. Xác nhận project đang Free
  Tier, chưa bật billing. Không cần chọn model hay tạo danh sách dự phòng.
- Lab lấy danh sách model API và bảng giá công khai của Google mỗi lần tạo.
  Chỉ xét model văn bản có tên trùng chính xác và bảng giá Standard ghi
  miễn phí cho cả input và output. Nếu trang thay đổi hoặc không đọc được,
  không đoán model miễn phí: chuyển sang Ollama.
- Ưu tiên model ổn định, Flash/Lite và phiên bản mới; thử lần lượt cho đến
  khi tạo concept hợp lệ, rồi dừng. Không gửi lời nhắc test riêng tốn quota.
- Nút Kiểm tra model Free Tier liệt kê ứng viên, không tạo nội dung.
- API danh sách model không xác minh billing, quota còn lại hay khả năng
  truy cập thực tế của project. Kiểm tra tại https://aistudio.google.com/projects
  và https://aistudio.google.com/rate-limit . Không bật billing nếu muốn
  tránh phát sinh phí. Không xác nhận Free Tier thì app bỏ qua Gemini.
- Tắt tự chọn nếu muốn dùng một model thủ công. Cấu hình dự phòng cố định
  của V3.4 không còn được sử dụng trong chế độ tự động V3.5.
- Không chuyển sang OpenAI. Ollama và bộ tìm mod được giữ nguyên.

V3.6 — PHÂN TÍCH ĐỐI THỦ VÀ TIỀM NĂNG CONCEPT
- Phân tích đối thủ: dùng chung YouTube Data API key với Trending Radar.
  Nhập URL kênh dạng youtube.com/@handle hoặc /channel/UC..., @handle
  hoặc ID kênh. Link video, /c/ không được hỗ trợ.
- Thêm và tải 15, 30 hoặc 50 video mới nhất. Lọc 7, 30, 90 ngày hoặc toàn
  bộ mẫu đã tải; lọc video từ 20 phút (không xác định chính xác Shorts).
  Sắp xếp theo lượt xem tích lũy hoặc ngày đăng.
- Hiển thị số liệu công khai của kênh và video; click thumbnail/tiêu đề
  mở YouTube. Số bị ẩn không thay bằng 0. Không có CTR/retention đối thủ.
- Tải nhiều kênh để so sánh dữ liệu gốc. Cập nhật cùng kênh để xem hai
  thời điểm lượt xem gốc trong phiên. Không tính tốc độ tăng hoặc điểm
  hiệu suất dựa trên số liệu YouTube vì giới hạn chính sách API.
- Watchlist chỉ chứa link / tên gợi nhớ do bạn nhập, lưu cùng backup.
  Thống kê và kết quả API chỉ giữ trong phiên; reload trình duyệt sẽ mất.
  Không lưu key API. Xóa khỏi Lab không xóa dữ liệu trên YouTube.
- Chấm điểm concept: sáu tiêu chí biên tập, điểm 1–5, trọng số 20/20/20/
  15/15/10. Tự gợi ý sơ bộ dựa trên cấu trúc nội dung, mod đã xác minh,
  tiêu đề trùng trong kho và chữ thumbnail; không dùng AI hoặc tính điểm
  từ lượt xem YouTube. Mục Xu hướng để trống đến khi bạn tự đánh giá.
  Tính trung bình có trọng số các mục đã chấm, hiển thị % trọng số đã chấm.
- Chỉnh từng tiêu chí, lưu điểm vào kho; mở lại từ nút Chấm điểm trong
  kho. Điểm chỉ để quyết định ưu tiên sản xuất, không dự đoán lượt xem.
- Giữ nguyên backup schema 1, phiên bản 1.20.1/1.21.1, AI và fallback V3.5.
  Dùng cùng địa chỉ http://127.0.0.1:8765 để đọc lại kho trên trình duyệt.

V3.7 — TỰ KHÁM PHÁ CONCEPT CÓ LƯỢT XEM CAO
- Phân tích đối thủ mở mặc định ở tab Tự khám phá concept. Không cần
  link kênh, không lấy số sub để xếp hạng. Tab Theo dõi kênh thủ công
  giữ nguyên chức năng V3.6.
- Dùng YouTube API key chung với Trending Radar. Chọn 7/30/90 ngày
  và thời lượng (mặc định 30 ngày, từ 20 phút). Lượt xem tối thiểu
  mặc định không giới hạn để không loại kênh nhỏ.
- Bấm Tự tìm concept nổi bật. Lab tìm bằng 5 cụm từ khóa Minecraft rộng
  (chỉnh được, tối đa 6), 1 hoặc 2 trang mỗi cụm từ, loại video trùng,
  kiểm tra metadata tiếng Việt và sắp xếp theo lượt xem công khai.
- Hiện tối đa 60 kết quả trong mẫu; không phải toàn bộ YouTube VN hoặc
  lượt xem từ người Việt. Chỉ lọc theo dấu hiệu tiếng Việt (có thể bỏ
  sót hoặc nhầm), ngày đăng, thời lượng, lượt xem tối thiểu.
- Mỗi lần quét tốn tối đa 12 lệnh search.list (tùy số từ khóa và
  độ sâu); cần quota YouTube Data API, không tự chạy liên tục.
- Bấm Lấy cảm hứng để mở bộ tạo concept với góc khai thác mới.
  Không dùng lượt xem để tính điểm concept hoặc dự đoán hiệu suất.
  Kết quả API chỉ giữ trong phiên; danh sách kênh tự nhập vẫn lưu.

V3.8 — AUTO MODPACK BUILDER
- Tạo ý tưởng → Xây modpack, hoặc Kho ý tưởng → Xây modpack.
  Bạn cũng có thể mở Modpack Builder ở thanh điều hướng, bấm Dùng
  concept đang chọn hoặc nhập danh sách mod riêng (mỗi dòng một mod).
- Chọn đúng 1.20.1 Forge / 1.21.1 NeoForge; Lab lấy file JAR release
  tương thích mới nhất từ Modrinth, kiểm tra id, loader, phiên bản,
  URL CDN, SHA1 và SHA512 trong metadata. Không tải/chạy JAR trực tiếp.
- Tìm phụ thuộc required đệ quy; giữ version ID nếu thư viện yêu cầu
  bản cụ thể. Mod tùy chọn và embedded không tự thêm. Nếu có ràng
  buộc version xung đột, file ngoài Modrinth, hoặc mod khai báo
  incompatible, Lab cảnh báo và chặn xuất mrpack. Không tự thay mod
  bằng dự án tên gần giống. Sửa danh sách hoặc nhập slug@versionId
  để khóa phiên bản phù hợp; không có trình giải mọi xung đột.
- Tùy chọn FPS: kiểm tra Embeddium (Forge) hoặc Sodium (NeoForge),
  FerriteCore và Entity Culling, chỉ thêm nếu có file phù hợp.
  Bỏ chọn nếu dùng renderer/shader khác, thử chạy pack riêng.
- Xuất TXT, JSON gồm danh sách đã kiểm tra và cảnh báo. CurseForge
  dùng link tìm kiếm, chưa xác minh file CurseForge (không cần key).
- Khi đủ metadata, nhập đúng phiên bản loader trong launcher
  (Forge 47.x.x hoặc NeoForge 21.1.x) rồi Xuất .mrpack; import file
  vào launcher hỗ trợ mrpack, ví dụ Modrinth App. File chứa manifest
  để launcher tải JAR; không đóng gói JAR, shader hay config.
- Nhánh loader được kiểm tra, chưa xác minh bản build có tồn tại hay
  tương thích tối thiểu. File đúng phiên bản không đảm bảo các mod
  chạy chung; thử mở world trong instance mới trước khi quay.
- Kết quả xây pack chỉ tồn tại trong phiên; xuất file để giữ lâu dài.
  Giữ nguyên kho ý tưởng, dữ liệu backup và tính năng V3.7.

V3.8.2 — CURSEFORGE POLICY GUARD
- Tự động ưu tiên CurseForge nếu có key và đã xác nhận được Overwolf
  cấp quyền cho dự án, đồng ý điều khoản. Chỉ dùng key của chính bạn
  trên máy cá nhân; không công khai trong repo, website hay backup.
  Không dùng VPN/proxy nhằm che giấu vị trí/danh tính. Server chỉ
  kết nối HTTPS trực tiếp tới API CurseForge, không theo redirect.
- Key dùng cho một lượt tra cứu, không lưu vào file hay localStorage.
  Kết quả hiển thị trực tiếp tối đa 2 phút; rời mục hoặc xóa kết quả
  sẽ bỏ dữ liệu hiển thị. Server không cache kết quả CurseForge, chỉ
  xử lý trong phạm vi yêu cầu. Không chuyển dữ liệu API CurseForge
  sang AI, kho ý tưởng, backup hay Modrinth.
- Xuất ZIP manifest, TXT và JSON từ kết quả CurseForge đã bị khóa
  ở giao diện và server. Chờ Overwolf xác nhận bằng văn bản về quyền
  tạo manifest từ ID qua API trước khi bật lại. Dùng CurseForge App
  để cài mod; menu Share Profile > Export as .zip để xuất pack.
  Không tự tải, lưu hoặc phân phối JAR từ CurseForge API.
- Kiểm tra cờ hạn chế phân phối nếu API cung cấp. Không vượt qua
  quyền tác giả. Nếu API từ chối hoặc lỗi quota/kết nối, dừng lượt
  tra cứu; không tự retry. Tối đa 160 yêu cầu/lượt (giới hạn nội bộ,
  không phải quota chính thức), một lượt đồng thời, nghỉ 10 giây.
- Thiếu key: tự động dùng Modrinth. Thiếu mod từ CurseForge: kiểm tra
  độc lập Modrinth bằng đầu vào của bạn; chỉ xuất .mrpack khi đủ bộ.
  Nếu cả hai thiếu mod thì hiển thị cảnh báo, không xuất pack thiếu.
  TXT/JSON/.mrpack từ Modrinth vẫn hoạt động như V3.8.
- Không xác nhận tuân thủ pháp lý tuyệt đối. Cần đọc điều khoản và
  phản hồi của Overwolf trước khi dùng API, đặc biệt về xử lý tạm
  trong RAM để hiển thị trực tiếp và quyền xuất manifest.
- Thay bản cũ bằng V3.8.2 khi sử dụng CurseForge. Không chia sẻ key,
  không tiếp tục dùng bản V3.8.1 để xuất dữ liệu CurseForge. Dữ liệu
  đã xuất từ V3.8.1 không được tự xóa bởi bản nâng cấp.
  Xem CURSEFORGE-COMPLIANCE.md để biết phạm vi và câu hỏi cho Overwolf.
