# Sử dụng Cá Đuối v1

Xem [hướng dẫn cài](CAI-DAT.md). Bản cài mới có thư viện trống. Trước khi so sánh, cần tự tạo hoặc nạp hai bản của cùng tư liệu. Ghi chú về các mẫu A/B và bản dựng cũ chỉ mô tả dữ liệu của đợt thử trước.

## Thử trên nguồn do bạn chọn

1. Trong **Bắt xu hướng**, bấm **Tự làm một video**. App lấy danh sách mới, tìm tư liệu, tải và kiểm tra nguồn rồi dựng. Để thử nhanh một đoạn cụ thể, chọn **Ẩm thực → Gói hoành thánh → Tìm và dựng**, hoặc **Động vật → Quăng chài**. Với kênh Threads hoặc truyện tranh, chọn đúng tab trước khi tự dựng.
2. Có phim hoặc bài viết rồi thì vào **Dựng từ nguồn**. Chọn phim và clip, truyện, hoặc Threads. Có thể nạp SRT, nhiều ảnh, thư mục tranh hoặc CBZ. Cho một clip kể chuyện có chữ hoặc lời thoại, vào **Tùy chỉnh → Theo diễn biến**. Chọn **Duyệt lời trước** để xem theo mốc. Khi cảnh không đủ rõ, ứng dụng có thể giữ bản nháp.
3. Trong **Thư viện**, ô tìm kiếm nhận cả tiếng Việt không dấu. Có thể tìm theo tên video, tên gốc, nguồn hoặc mã dự án. Mỗi trang có tối đa 20 bản. **Phòng xem mẫu** mở trang riêng nếu còn tệp `~/Movies/Cá Đuối v1/Xem mẫu.html` trên máy. Trang này chỉ liệt kê các bản mẫu được chọn lúc bàn giao.
4. Bấm vào video, chọn **Xem cảnh gốc** dưới từng câu, **Đổi hình** hoặc sửa lời trực tiếp. Lưu nháp hoặc xuất sang một dự án mới. Nếu chỉ muốn thử một góc nhìn khác, chọn **Viết góc khác**.
5. Muốn tạo nhiều bản thì dùng **Dựng loạt**, chọn 2–5 video hoặc kịch bản. Các lượt chạy tuần tự khi ứng dụng mở. Nên xem một bản trước để chỉnh cách kể. Mỗi bản có tình trạng duyệt riêng.

## Hai cách lấy nội dung

| Việc cần làm | Cách hoạt động | Điều cần kiểm tra |
|---|---|---|
| Tìm đề tài | Tám nhóm gồm phim, anime, Threads, ẩm thực, động vật, biển sâu, truyện tranh và Việt Nam. Mỗi nguồn có thước đo riêng. | Có mục là danh mục tác phẩm, có mục là lượt đọc, lượt xem hoặc xu hướng. Chỉ số ở mỗi nguồn mang ý nghĩa khác nhau. |
| Tìm cảnh | Đọc trang gốc và tìm phim mở, video động vật, clip chế biến, ảnh hoặc tranh được phép dùng. Ưu tiên chủ đề chưa làm gần đây. Thử ứng viên khác khi không lấy được tư liệu. | Bật **Chỉ tìm video, bỏ qua ảnh kho** nếu chỉ muốn cảnh động. Có nguồn giới hạn tải hoặc thay đổi giấy phép. Không mặc định mọi phim trên mạng đều được phép sử dụng. |
| Dựng thẻ Threads | Dùng đường dẫn mở, tiêu đề được lập chỉ mục, Meta được cấp quyền, bản quay màn hình, ảnh, JSON hoặc TXT. Chọn **Ưu tiên nhiều tim** với bản có số tim. | Ảnh và video cần thấy rõ các thẻ. Chỉ có tiêu đề thì viết góc nhìn của kênh. Muốn tự chọn bài có trả lời thật qua Meta, cần token có quyền phù hợp và bật điều kiện phản hồi thật. |
| Kể theo cảnh | Lấy mẫu khung hình, loại bớt bảng chữ, nghe thoại, đọc chữ, gắn lời với mốc và chọn khung dọc. Một số tư liệu có ghi chú đã đối chiếu hoặc bản lời soạn sẵn. | Mô hình lấy mẫu hình và có thể bỏ sót hành động. Xem lại tên, giá, lời dẫn và kết luận. Với phim có tình tiết, kiểm tra cả mốc trước và sau. |

Mẫu TXT và JSON ở [samples](samples/). Chế độ Threads vẽ lại thẻ từ dữ liệu đọc được. Hãy kiểm tra từng trích dẫn gốc. Đường lấy phản hồi qua Meta đã kiểm thử bằng dữ liệu mô phỏng, chưa có token phù hợp để xác nhận trực tiếp với tài khoản này. Kết quả tiêu đề công khai đã chạy thật. Bản lưu sau khi dịch vụ hạn chế truy vấn có nhãn riêng và được giới hạn thời gian.

## Dạy máy và so sánh

- **Thiết lập → Học nhịp từ mẫu** đo khoảng đổi hình, màu dải phụ đề và bố cục. Chọn nhịp bắt cá hoặc tô cơm đã đo, hoặc đưa thêm mẫu. Không cần huấn luyện lại trước khi làm video.
- **Dạy cách kể** giữ chỉ dẫn ngắn cho từng kênh, từng nhóm nội dung. Có thể thêm ngoại lệ, chỉnh, bỏ hoặc tắt cho một lượt. Góc kể của lượt hiện tại được ưu tiên. Chỉ dẫn và phiếu không tự thay đổi trọng số.
- **Qwen 4B đã học** dự đoán một trong ba lựa chọn từ mô tả cảnh. Có thể tắt và dựng cặp đối chiếu. Bản học viết lời 4B chưa đạt và bị tắt. Qwen 4B nguyên bản vẫn đọc hình và có thể viết lời. Xem [báo cáo](learning/BAO-CAO.md) để biết giới hạn của từng phép thử.
- Bật hoặc tắt **Cho phép lời biên tập khớp với tác phẩm hoặc diễn biến** khi muốn so với cách viết tự do. Nếu sử dụng lời soạn sẵn, chi tiết bản dựng có nhãn. Xem `ai-original.json` hoặc thư mục `decisions` để đọc đầu ra chưa sửa khi có.
- **So lời AI và bản lưu** xuất hiện khi dự án có đề xuất AI đủ câu và bản lưu đã đổi lời, cảnh, thứ tự hoặc tiêu đề. Chọn **Đến câu** để sửa ngay dưới đúng mốc. Chữ đang gõ dở vẫn được giữ ngoài bảng đối chiếu. Nếu AI dừng giữa chừng, ứng dụng có thể giữ những câu hoàn chỉnh để bạn duyệt. Khi cả hai lượt viết đều lỗi mà ứng dụng dùng được lời có sẵn của đúng bản nguồn, xem `editorial-script.json` và hai lượt trả lời trong `decisions`.
- **So sánh** của một bản đã xuất có thể tạo biến thể trên máy về kiểu chữ, cách cân khung trước và sau học, hoặc giữ hai tay trong hình ở video phù hợp. Kết quả chấm tách từng loại thử và cho biết có bao nhiêu nguồn khác nhau.

## Dùng CapCut

Để thử bản thứ hai từ video đã xuất, vào **So sánh → Soạn yêu cầu CapCut**. App tự tách lớp, xác minh tệp rồi mở một bản nháp trong Codex có gắn plugin CapCut. Trước khi bấm, có thể bật **Để Qwen chọn chỗ cắt cận** để dùng 35B trên SSD. Nếu đã có mốc Qwen, có thể bỏ chọn để chỉ so riêng chữ. Nếu không có chỗ nhấn an toàn, thử lại với lựa chọn này tắt. Thẻ Threads đã chứa chữ nên có yêu cầu riêng.

**Đọc lệnh trước khi gửi.** [Liên kết mở bản nháp của Codex](https://learn.chatgpt.com/docs/reference/commands#deep-links) không tự gửi lệnh. Lệnh yêu cầu chỉ tải video có tiếng và dữ liệu dựng cần thiết lên CapCut, dừng khi cần chi tiền hoặc dùng credit. Kiểm tra quyền đối với tư liệu. Nếu không mở được Codex, bấm **Chép lệnh cho Codex** rồi dán vào một phiên có plugin. Có thể bấm **Tạo gói tách lớp** để làm thủ công. Gói có MP4, tiếng riêng, SRT, mốc cắt và dự án Jianying thử nghiệm. Tắt tiếng lớp hình khi dùng âm thanh riêng.

Mỗi lệnh có tên MP4 riêng cho bản trả về. Sau khi lưu xong trong thư mục `CapCut`, đợi ít nhất hai giây rồi mở **So sánh A/B**. Ứng dụng nhận từng bản một, ghép với video gốc và bỏ qua tệp trùng. Phạm vi thử là mục tiêu đã ghi trong tên xuất, có kiểm tra gói và mốc tiếng. Nếu nhập thủ công, vẫn có thể dùng `CapCut/ban-doi-chieu.mp4` hoặc **Chọn bản xuất từ CapCut**. Giữ chung lời đọc và nhạc để nghe luân phiên. Với dự án mới, nguồn gốc tệp nhập do người xuất xác nhận. Các thông số kiểm tra chỉ giúp đánh giá độ đồng bộ. Tên hai bên được xáo và giấu trên giao diện đến khi chốt. Nếu muốn chấm mù, đừng mở tệp kỹ thuật của cặp trước.

## Tệp trên Mac

| Nơi lưu | Chức năng |
|---|---|
| `~/Applications/Cá Đuối v1.app` | Giao diện, bộ dựng, font, tệp hiệu chỉnh 4B và sổ tay |
| `~/Movies/Cá Đuối v1/<mã dự án>/` | Mỗi lượt làm có thư mục mới. Bản trước được giữ nguyên. |
| `~/Library/Application Support/CaDuoi/Nguon/` | Tư liệu đã tải. Không xóa nếu còn muốn xem cảnh hoặc dựng lại. |
| `~/Library/Application Support/CaDuoi/Models.noindex/` | Qwen 9B, Whisper Turbo và mDeBERTa tùy chọn |
| `~/Library/Application Support/SubVox/Runtime/` | Python, MLX, mô hình hình ảnh, giọng đọc, SigLIP 2 và Whisper dùng chung |
| `~/Library/Caches/CaMap-V4/machine.lock` | Phối hợp lượt tính nặng với Cá Mập V4. Không tự xóa tệp khóa. |

Bản xuất có `video.mp4`, `cover.jpg`, `subtitles.srt`, `loi-ke.txt`, `caption.txt`, `nguon.txt`. Tệp `check.json` ghi kết quả kiểm tra kỹ thuật, `resources.json` ghi bộ nhớ, `story.json` ghi lời cuối. Phụ đề đã nằm trên hình. Các thư mục `analysis` và `decisions` có thể chứa hình, nội dung và lời thoại riêng tư. Khi gửi video cho người khác, chọn đúng MP4 và phần ghi công, đừng gửi cả thư mục dự án.

Khi AI xem, viết, đọc và dựng, tiến trình xử lý bị chặn truy cập mạng. Việc tìm chủ đề và tải tư liệu dùng mạng. Nếu bật CapCut, phần dữ liệu cần thiết sẽ được chuyển cho dịch vụ trong bước kết nối riêng. Dữ liệu nguồn và các bản dựng có thể chiếm thêm hàng GB trên SSD. Bộ điều phối dùng lại mô hình lớn trên SSD và chạy lần lượt, vẫn cần RAM cho bộ đệm. Khi Hebrus từ chối cấp bộ nhớ đầu phiên, app chỉ thử lại sau khi bộ nhớ hồi phục. Nếu không đủ, app dùng mô hình gọn hơn hoặc giữ nháp. Không thay đổi thiết lập swap của macOS.

## Giao thức dòng lệnh

Các ví dụ dưới đây độc lập. Một số lệnh tải nguồn hoặc bắt đầu dựng. Thử `setup` hoặc `planOnly` trước. Với video kể chuyện, thời lượng mục tiêu từ 60 đến 165 giây, mặc định 75 giây. Kiểm tra lại độ dài thực tế sau khi xuất.

Mỗi lượt nhận một đối tượng JSON từ stdin. Mỗi dòng stdout là một sự kiện. Lưu mã trong sự kiện `job`. Kết thúc bằng `result` hoặc `error`. Trạng thái `review` cần kiểm tra lời, `planned` là bản nháp và `done` là bản có video. Lệnh quét và đọc chi tiết có thể trả về nhiều dữ liệu. Không đưa token thật vào lịch sử lệnh.

```sh
./ca-duoi <<< '{"action":"scan","kind":"mixed"}'
./ca-duoi <<< '{"action":"auto","kind":"wild","options":{"seconds":75,"motionOnly":true}}'
./ca-duoi <<< '{"action":"query","keyword":"Quăng chài","options":{"seconds":75,"guides":false}}'
./ca-duoi <<< '{"action":"local","mode":"threads","files":["samples/hoi-thoai.json"],"options":{"order":"likes","count":3,"planOnly":true}}'
./ca-duoi <<< '{"action":"local","mode":"story","files":["~/Movies/canh.mp4"],"options":{"storyMode":"sequence","planOnly":true}}'
./ca-duoi <<< '{"action":"local","mode":"comic","files":["~/Movies/tranh.cbz"],"options":{"planOnly":true}}'
./ca-duoi <<< '{"action":"study","files":["~/Downloads/demo.mp4"],"name":"Thẻ tham khảo"}'
./ca-duoi <<< '{"action":"lessons","channel":"Chuyện nhỏ"}'
./ca-duoi <<< '{"action":"library","catalog":true}'
./ca-duoi <<< '{"action":"comparisons"}'
```

Thay `MA_DU_AN` bằng mã thật. Lệnh `compare` không kèm `returnName` dùng tên thủ công mặc định. Với bản do Codex trả về, truyền `returnName` từ dòng tương ứng trong danh sách `pending` của `comparisons`. `retry` viết lại dựa trên tư liệu đã lưu. `revise` không kèm `edits` dùng lời hiện có. Khi có lỗi cần duyệt thì phải sửa nội dung trước khi xuất. Các bước liên quan đến CapCut cần một video đã xuất và một bản CapCut khác biệt.

```sh
./ca-duoi <<< '{"action":"detail","job":"MA_DU_AN"}'
./ca-duoi <<< '{"action":"retry","job":"MA_DU_AN","options":{"focus":"Giữ đáp án đến câu cuối","planOnly":true}}'
./ca-duoi <<< '{"action":"revise","job":"MA_DU_AN","options":{"planOnly":false}}'
./ca-duoi <<< '{"action":"pack","job":"MA_DU_AN"}'
./ca-duoi <<< '{"action":"direction","job":"MA_DU_AN"}'
./ca-duoi <<< '{"action":"compare","job":"MA_DU_AN","returned":true}'
```

## Trước khi đăng

Xem hết bản dựng, đối chiếu tên riêng, số liệu và bản quyền từng nguồn, giữ ghi công cần thiết. Đừng dùng lại nguyên clip mẫu của người khác để kiếm tiền. Nên bổ sung góc nhìn cụ thể của kênh cho từng tác phẩm. [YouTube giải thích điều kiện kiếm tiền](https://support.google.com/youtube/answer/1311392?hl=vi), gồm yêu cầu về nội dung nguyên bản và trường hợp lặp khuôn, tái sử dụng. Xuất đúng định dạng không đảm bảo được bật kiếm tiền.
