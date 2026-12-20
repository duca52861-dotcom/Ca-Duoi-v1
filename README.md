# Cá Đuối v1

Ứng dụng macOS thử nghiệm để dựng video ngắn có lời bình tiếng Việt. Có thể bắt đầu từ chủ đề, clip, ảnh, phụ đề, truyện tranh hoặc hội thoại dạng thẻ. Phần dựng chạy trên máy. Tìm nguồn trực tuyến và chuyển dự án qua dịch vụ khác cần kết nối mạng.

**Tạm dừng ngày 20/12/2026.** Đây là mã nguồn đang phát triển sau bản cài 1.0.0. Khả năng tự viết kịch bản còn hạn chế. Bộ tinh chỉnh viết lời đã tắt. Cần người xem lại nội dung và quyền dùng hình, nhạc trước khi đăng.

[Hướng dẫn cài](CAI-DAT.md) · [Cách dùng](SU-DUNG.md) · [Kết quả thực nghiệm](learning/BAO-CAO.md) · [Thành phần bên thứ ba](THIRD-PARTY.md)

## Kiểm thử trước khi tải model

Trên Mac Apple Silicon đã có [Homebrew](https://brew.sh/), chạy tại thư mục gốc.

```sh
brew install python@3.12 ffmpeg node
python3.12 setup/install.py base --runtime "$PWD/.runtime"
SHORTS_RUNTIME="$PWD/.runtime" ./test-env -m unittest discover -s tests
node tests/handoff/flow.js
```

Bộ thử Python gồm 215 bài. Các bài kiểm tra xử lý nguồn, ràng buộc kịch bản, chuyển dự án, so sánh, bộ nhớ và tính nhất quán của kết quả đã lưu. Không cần đăng nhập mạng xã hội hoặc cho phép đăng bài.

## Tạo bản dùng trên Mac

1. Làm theo [hướng dẫn môi trường và model](CAI-DAT.md). Bốn nhóm mặc định chiếm khoảng 4,23 GB, chưa tính thư viện Python. Qwen 35B là tùy chọn.
2. Chạy `./support/build-app`. Dòng cuối in đường dẫn ứng dụng trong thư mục `build/`. Đây là bản ký cục bộ, chưa được Apple công chứng.
3. Chạy `./ca-duoi <<< '{"action":"setup"}'` bằng zsh để xem thành phần đã có. Có thể mở ứng dụng vừa biên dịch mà chưa cài vào Applications.
4. Thử [hội thoại tự soạn](samples/hoi-thoai.json) trong chế độ Threads. Dùng `planOnly` để xem kế hoạch trước khi dựng. Xem [các lệnh và vị trí dữ liệu](SU-DUNG.md).

## Phần có thể dùng lại

| Thư mục | Nội dung |
|---|---|
| [engine](engine/) | Chọn nguồn, phân tích cảnh, so lời, dựng, ghi nhận quyết định và đóng gói dự án |
| [mac](mac/) và [ui](ui/) | Giao diện macOS, thư viện và so sánh A/B |
| [learning](learning/) | Dữ liệu mô tả, bộ hiệu chỉnh, mã huấn luyện và các lần thử chưa đạt |
| [setup](setup/) | Danh mục tải có SHA-256, phiên bản Python và mã công cụ hỗ trợ |
| [samples](samples/) | Ví dụ văn bản, hội thoại và phụ đề |

Bộ chọn khung dùng Qwen 3.5 4B với LoRA `field4plus`. Trong [134 tình huống của sáu nguồn](engine/coach/transfer.json), số lựa chọn khớp nhãn là 60 trước điều chỉnh, 76 ở lượt đầu và 80 ở lượt sau. Luôn chọn cảnh rộng cũng đạt 71. Chưa có bằng chứng người xem thích bản dựng hơn hay video sẽ tạo thu nhập.

Giao diện so sánh nhận bản dựng khác do người dùng cung cấp. Plugin, tài khoản, credit CapCut, bài đăng, video cá nhân, thư viện làm việc và trọng số nền đều nằm ngoài kho. Dữ liệu A/B cũ sẽ không xuất hiện trên máy mới.

Mã gốc theo [MIT](LICENSE). Đọc [ghi chú về quyền](NOTICE.md) và [giấy phép từng thành phần](THIRD-PARTY.md). Dự án cùng bộ công cụ là [Cá Mập V4](https://github.com/duca52861-dotcom/Ca-Map-V4).
