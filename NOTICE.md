# Bản quyền và nguồn

Phần mã, tài liệu và ví dụ gốc do duca52861-dotcom công bố theo [MIT](LICENSE). Xem [danh mục bên thứ ba](THIRD-PARTY.md), [giấy phép kèm mã](engine/licenses/) và [SIL OFL của Be Vietnam Pro](engine/fonts/OFL.txt).

Các đoạn thử giọng được tổng hợp từ giọng cài sẵn của VieNeu với lời tự soạn. Silero VAD giữ giấy phép MIT của nhóm Silero. Bộ LoRA trong `engine/coach` và `learning` là các hiệu chỉnh thử nghiệm trên Qwen 3.5 của nhóm Qwen, tạo vào tháng 12/2026. Các tệp này chỉ lưu phần hiệu chỉnh. Tham chiếu [Qwen 4B](https://huggingface.co/mlx-community/Qwen3.5-4B-4bit) và [Qwen 2B](https://huggingface.co/mlx-community/Qwen3.5-2B-4bit) cùng điều khoản Apache 2.0. Thuật toán, dữ liệu gán nhãn do nhóm chuẩn bị và kết quả có thể xem trong [báo cáo](learning/BAO-CAO.md).

## Tài nguyên tải riêng

- Hệ thống dùng [Hebrus](https://github.com/hebrus-labs/hebrus/tree/7600fe183325b0c56fbdd8cc31120789724293ba). Bản điều khoản MIT của dự án nằm trong [licenses](licenses/Hebrus-MIT.txt).
- Qwen, VieNeu, MOSS, Whisper và SigLIP có nguồn và phiên bản riêng trong [danh mục tải](setup/sources.json). Đọc điều khoản của từng dự án ở phiên bản tương ứng trước khi dùng hoặc phân phối. Kho này không phân phối lại các trọng số nền đó.
- [Apache License 2.0](licenses/Apache-2.0.txt) đi kèm để tham chiếu với các thành phần và bộ điều chỉnh liên quan tới Qwen. Giữ lại các thông báo của tác giả gốc khi phân phối.
- FFmpeg, whisper.cpp, Python, MLX và các phụ thuộc cài riêng theo điều khoản tương ứng. Nhãn MIT của kho chỉ áp dụng cho phần mã và tài liệu gốc của dự án.
- Quyền sử dụng phần mềm không cấp quyền đối với video, ảnh, nhạc, nhãn hiệu, bài đăng hay giọng của người khác. Trước khi đăng, kiểm tra điều khoản tại nguồn, nghĩa vụ ghi công và giới hạn thương mại.
