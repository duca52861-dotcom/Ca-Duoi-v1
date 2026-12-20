# Kết quả đóng gói cùng mã nguồn

Bộ chọn khung hình được đóng gói là [Qwen 3.5 4B, field4plus](../engine/coach/result.json). Trong [80 mẫu giữ riêng](field4plus/evaluation.json), số lựa chọn khớp nhãn tăng từ 20 lên 70. Trên [134 mô tả của sáu nguồn khác](field4plus/transfer.json), bản gốc khớp 60, bản 4B đầu tiên khớp 76 và bản sau khớp 80. Luôn giữ cảnh rộng cũng khớp 71. Ở riêng nhóm mì kéo tay, bản sau chỉ khớp 4/16.

Các số này đo lựa chọn khung hình theo nhãn biên tập. Chưa có kết quả chấm độc lập về độ hấp dẫn của video hay chất lượng kịch bản. Bộ tinh chỉnh viết lời vẫn tắt. Xem [dữ liệu và cách chia tập](field4plus/fit.json), [mã kiểm trước khi đóng gói](publish_field4.py) và [kết quả rút gọn](../engine/coach/transfer.json).

Phần dưới ghi lại các mốc trước đó trên máy phát triển. Các khuyến nghị về 2B và đường dẫn đến video riêng chỉ áp dụng cho những mốc đó.

---

## Cá Đuối v1 · Thử huấn luyện trên Mac

Bản ghi ngày 20/12/2026. Mục đích là xem một mô hình nhỏ có thể chọn cách lấy khung cho video dọc sát với nhãn biên tập hơn hay không, và một mô hình khác có thể viết bình luận tiếng Việt tốt hơn sau khi học ví dụ hay không.

## Kết luận ở phiên bản cũ

**Bản thử ban đầu dùng Qwen 2B, phiên bản field-2.** Khi dùng chế độ tự cân, bộ này xem mô tả do AI thị giác tạo và gợi ý giữ toàn cảnh, tiến gần chi tiết hoặc bỏ cảnh. Bộ dựng còn kiểm tra vùng an toàn và chủ thể. Một nhãn bỏ cảnh đơn lẻ không đủ để loại cảnh có hành động. Có thể tắt trong Thiết lập.

**Đã tắt bộ tinh chỉnh viết lời 4B.** Sai số giảm trên năm ví dụ để riêng nhưng kết quả đọc thực tế còn thêm tình tiết, lặp ý và có lượt dở dang. Lời kể mặc định do mô hình có sẵn viết dựa vào dữ kiện, hình ảnh hoặc bản chép lời. Một số ấn bản có lời biên tập soạn sẵn, được đánh dấu khi dùng.

## Học quyết định lấy khung

[MLX LM](https://github.com/ml-explore/mlx-lm) cung cấp các lớp nạp và tinh chỉnh. Mô hình nền là [Qwen3.5 2B 4-bit](https://huggingface.co/mlx-community/Qwen3.5-2B-4bit). Đóng băng mô hình gốc, huấn luyện các ma trận LoRA hạng 8 ở ba phép chiếu MLP của lớp ngôn ngữ cuối. Đầu vào là một mô tả ngắn của cảnh. Ba nhãn C, W và X lần lượt là lấy cận, giữ rộng và loại cảnh không có nội dung. Đây là bài phân loại ba nhãn. Nhãn tham chiếu do Codex gán trong quá trình thực hiện dự án, chưa có phiếu của chủ kênh hoặc dữ liệu người xem.

Trọng số gốc giữ nguyên. Lưu kết quả trung gian của phần mô hình đóng băng lên SSD, tính lại phần đang học và so đầu ra với lượt chạy đầy đủ. Phần đo bộ nhớ MLX không đại diện cho tổng RAM của macOS.

| Thử nghiệm | Kết quả | Quyết định |
|---|---|---|
| Lượt thử ban đầu | 12/36 trên bộ mô phỏng | Loại |
| Lượt 1, dữ liệu cân bằng | Từ 12 lên 32/36 trên bộ mô phỏng. Từ 9 lên 15/25 trên 25 cảnh Sintel lúc đánh giá lần đầu | Giữ để so với lượt sau |
| Lượt 2, kết hợp cảnh thật | 212 mô tả huấn luyện, 61 mẫu kiểm định. Chọn vòng 63 trong 65 vòng, 47,13 giây và đỉnh MLX 1.342 MiB cho lượt fit đã ghi | Đưa bản đã kiểm tra vào app |

Lượt hai dùng cảnh từ Spring, Morevna, sushi, bạch tuộc và mực thủy tinh kết hợp tình huống mô phỏng. Bộ kiểm định có Sintel, Koi và Caminandes. Vì Sintel đã được dùng để chọn phiên bản ở lượt này, 17/25 cảnh Sintel ở lần đo sau chỉ phản ánh kiểm định. Kết quả trên bộ mô phỏng giảm từ 32 xuống 31/36.

### Bốn nguồn để riêng, 80 cảnh

Đánh giá trên bốn nguồn ngoài tập huấn luyện và kiểm định sau khi đóng băng ứng viên. So nhãn dự đoán với lựa chọn từ bảng hình chưa kèm dự đoán. Số bên dưới là số lần trùng nhãn biên tập.

| Nguồn | Số cảnh | Mô hình gốc | Lượt 1 | Lượt 2 |
|---|---:|---:|---:|---:|
| Glass Half | 24 | 0 | 23 | 23 |
| Big Buck Bunny | 24 | 8 | 15 | 15 |
| Tears of Steel | 24 | 4 | 19 | 19 |
| Dâu tây | 8 | 8 | 7 | 8 |
| **Tổng** | **80** | **20** | **64** | **65** |

Dự đoán toàn bộ là cảnh rộng cũng được 56/80. Mô hình chưa học thiên về lấy cận. Bản hai hơn bản một đúng một cảnh. Bốn nguồn ít và các cảnh trong cùng phim có liên quan với nhau. Chưa đủ cơ sở để nói cải thiện này có ý nghĩa thống kê hay cho biết người xem thích bên nào. Thang đo này không đo lượt xem, thời gian xem, khả năng kể chuyện hay doanh thu. Bộ 80 cảnh đã được dùng để quyết định phát hành, cần đổi sang nguồn mới khi đánh giá một thế hệ sau.

### Dữ liệu đối chiếu

- [Báo cáo lượt đầu](experiment/result.json), [lượt chưa đạt](initial-failed/result.json) và [Sintel lần đầu](experiment/first-sintel.json).
- [Chia tập và chọn vòng](field/fit.json), [đường học](field/curve.json), [ma trận và dự đoán từng mẫu](field/evaluation.json), [nhãn và mô tả](data/observed/).
- [Trọng số 2B cũ](field/candidate.safetensors), [thông tin bản 4B hiện tại](../engine/coach/result.json), [cách tính](field_train.py) và [kiểm tra trước khi đưa vào app](publish_field.py). Mã SHA-256 của bộ hiệu chỉnh là `cad76cc4a53d1dd7a665dc56e8b2f61c54d12718f9881df35dd4fff6af01e1b1`.

## Học cách bình luận tiếng Việt

Thử QLoRA cho mô hình 4B trên 40 tình huống thảo luận tự soạn và 5 tình huống kiểm định. Có lượt phải bỏ vì áp lực bộ nhớ. Lượt hoàn chỉnh dùng 1.646.592 tham số học, đỉnh MLX 4.448 MiB và 188,92 giây. Sai số kiểm định từ 3,20962 còn 2,63343 ở vòng tốt nhất. Đọc thêm câu trả lời cho các tình huống để riêng cho thấy mô hình vẫn có thể bịa lý do, trả lời chung chung hoặc lặp từ. Không đưa trọng số này vào ứng dụng. Bộ ví dụ có thể dùng làm mẫu định dạng khi hỏi mô hình lớn. Đây là hai kỹ thuật khác nhau.

Đọc [thông số](prose/talk/result.json), [những câu chưa học ở bản gốc](prose/talk/unseen-base.json) và [những câu tương ứng sau huấn luyện](prose/talk/unseen-tuned.json). Kết quả nguyên bản của mỗi lượt AI trong dự án nằm ở decisions hoặc ai-original.json nếu loại đầu vào có bước đó. story.json ghi lời sau khi kiểm tra, áp dụng biên tập hoặc chỉnh tay.

## Học nhịp từ ba mẫu đã xác nhận

Đo biến đổi giữa hình và màu nền ở 17 thời điểm bằng thao tác xử lý ảnh tham khảo [editwithme](https://github.com/tanwithme/editwithme). App lưu thông số dưới dạng JSON. Việc đo nhịp không cập nhật trọng số.

| Mẫu | Thời lượng | Mốc hình đổi rõ | Trung vị | Nhận diện |
|---|---:|---:|---:|---|
| Thẻ Threads | 94,67 giây | 0 lần đổi đột ngột | Không đủ mốc | 17/17 có thẻ |
| Bắt cá | 166,80 giây | 52 | 2,47 giây | 15/17 nền vàng |
| Tô cơm | 146,78 giây | 166 | 0,68 giây | 13/17 nền trắng |

Chuyển động máy, chữ và chuyển động tay đều có thể tạo mốc giả. Nhịp gợi ý của mẫu tô cơm được giới hạn ở 1,85 giây để có thời gian đọc. Bộ dựng ưu tiên đọc đủ câu và bảo toàn bố cục. Ba mẫu không cho biết người làm video gốc sử dụng phần mềm, AI hay cách thu thập bài nào.

## So sánh thực tế

Trong **So sánh A/B**, thử chấm tổng thể, ba giây đầu, nhịp, khung, chữ và kết. Xem hai bên cùng thời điểm, chuyển nguồn âm thanh khi muốn. Chốt mới thấy tên. Không lấy điểm kỹ thuật làm phiếu.

Hai bản do plugin CapCut chính thức xuất từ nguồn bạch tuộc công khai của NOAA có 8 mốc cắt chính, 17 lớp chữ, cùng một lời bình đã biên tập, cùng giọng và nhạc. Bản sau thêm ba đoạn cận do Qwen 35B chọn. Đo lại 15 thời điểm trong và ngoài ba đoạn cho kết quả đúng tỉ lệ 1,18 và 1,00. Cả hai bản 826 khung, 27,53 giây, tiếng khớp bản local tại 5/5 điểm. Các phép so này đo phần hậu kỳ khi giữ cốt truyện. Phần viết lời và chọn mạch truyện vẫn do cùng một bên thực hiện.

Các cặp dùng chung video bạch tuộc có liên quan với nhau. Thử tiếp với nhiều chủ đề và không đổi đồng thời những biến muốn đo riêng. Chỉ lựa chọn kiểu chữ local được áp dụng cho video cùng nhóm nếu chủ kênh chủ động đánh dấu. Phiếu chấm không tự thay đổi trọng số.

## Tái lập trên máy đã thiết lập

Chạy trên bản sao mã nguồn để không ghi đè báo cáo đang bàn giao. Các lệnh dưới dùng mô hình có sẵn, chạy tuần tự và cần đủ bộ nhớ. Có thể chỉ chạy lệnh test nếu chỉ muốn kiểm tra ứng viên. Dừng các lượt dựng khác trước khi dùng tài nguyên để học.

```sh
./test-env learning/run-field fit
./test-env learning/run-field test
./test-env learning/run-review
```

Không cần huấn luyện lại để tạo video. Muốn cải thiện tiếp, nên thu nhãn từ các cảnh thuộc kênh mới, tách theo cả video gốc và để riêng bộ đánh giá mới trước khi chỉnh mô hình.

## Lần đo bổ sung trên sáu nguồn mới

Hai bộ hiệu chỉnh đã được đóng băng. Codex gán nhãn trên bảng hình đánh số trước khi đọc dự đoán. So sánh SHA-256 của tệp nguồn để tránh dùng lại video trong các tập cũ. Đây là bài chọn khung từ mô tả. Những cảnh cùng nguồn có liên hệ với nhau. Kết quả trên hai mẫu dọc của người dùng cũng không đo trực tiếp sự khác biệt nhìn thấy trên video vốn đã có khung dọc.

| Nguồn | Số mốc | Gốc | Lượt 1 | Lượt 2 đang bật |
|---|---:|---:|---:|---:|
| Tô cơm | 29 | 17 | 14 | 17 |
| Bắt cá | 29 | 9 | 26 | 23 |
| Mì kéo tay | 16 | 8 | 8 | 5 |
| Bánh trứng | 20 | 8 | 12 | 12 |
| Cá mập | 18 | 10 | 10 | 10 |
| Elephants Dream | 22 | 8 | 18 | 19 |
| **Tổng** | **134** | **60** | **88** | **86** |

Lượt 2 khớp 64,2% so với 44,8% của bản gốc. Luôn chọn góc rộng cũng được 71/134. Trên riêng hai mẫu người dùng, cả hai bộ đã học đạt 40/58, bản gốc đạt 26/58. Với riêng tô cơm, bản đang dùng bằng bản gốc. Với mì kéo tay, bản đang dùng thấp hơn bản gốc. **Chưa thể nói học thêm luôn tốt hơn.** Thử nghiệm giữ nguyên bản đang dùng để tránh chọn lại theo chính bộ kiểm tra bổ sung. Chuyển sang một phiên bản mới cần một tập khác và ý kiến người xem.

Xem [kết quả chi tiết](field/transfer.json), [bản rút gọn của lần thử 4B](../engine/coach/transfer.json) và [mã chạy](transfer.py). Tệp tổng hợp chỉ ghi nhãn, dự đoán và số đo. Không gửi kèm hình, lời thoại và mô tả cảnh của hai video riêng. Có thể dùng `./test-env learning/run-transfer input.json report-moi.json` với một tập mới. Mỗi phần tử của mảng đầu vào có `label` viết thường không dấu, `source` là SHA-256, `portrait` là giá trị logic, `target` là chuỗi C/W/X và `descriptions` là mảng mô tả có cùng độ dài. Tệp đầu ra cần là tên mới.

Một thử nghiệm phụ dùng đặc trưng hình SigLIP 2 và hồi quy ridge để chọn cận hoặc rộng. Bỏ qua lớp X, chỉ đạt 44/76 và 77/131. Không đưa bộ này vào sản phẩm. Ứng dụng vẫn dùng SigLIP 2 cho nhiệm vụ khác là đối chiếu lời kể với hình khi phù hợp.

## Từ phép đo tới hình thật

### Thao tác tay

Với clip bếp, cảnh có hai tay hoặc lời nhắc về việc gói, kéo, nặn, app có thể dùng Apple Vision lấy vị trí vai, cổ tay và bàn tay trên nhiều hình trong một cảnh. Gợi ý được áp dụng ở chế độ tự cân. Khi bằng chứng yếu, giữ khung cũ. Không lưu mẫu nhận diện người. Đối chiếu qua **So khung có thao tác tay** trong mục So sánh của bản phù hợp.

| Nguồn | Khung lấy mẫu | Thấy đủ hai tay theo bộ dò | Trong vùng trước chỉnh | Trong vùng sau chỉnh |
|---|---:|---:|---:|---:|
| Bánh trứng đường phố | 115 | 105 | 69 | 105 |
| Mì kéo tay | 51 | 47 | 46 | 47 |
| **Tổng** | **166** | **152** | **115** | **152** |

Đây là số khung hình trong đó các điểm tay do cùng một bộ dò tìm thấy nằm trong vùng cắt. Độ phủ điểm không đo độ đẹp, không phát hiện hết các bàn tay bị bỏ sót và không thay thế một phiếu chấm độc lập. Xem [bộ giữ khung](../engine/hand_guard.py) và [bộ dò](../engine/src/Center.swift).

### Thử với hai Short người dùng đã chọn

Hai lần thử bên dưới dùng nguồn do người dùng cung cấp, chỉ để đối chiếu riêng trên máy. Whisper Turbo nghe âm thanh, Apple Vision đọc chữ, Qwen xem các hình mẫu. Có dùng lời biên tập gắn với sự kiện sau khi phát hiện lời viết tự do còn suy diễn. Các bản này không nằm trong phòng xem mẫu và các gói phát hành.

| Mẫu | Khung đã xem | Có chữ máy đọc | Có tiếng gần mốc | Bản thử | Đỉnh bộ nhớ một tiến trình | Swap tăng trong lượt đo |
|---|---:|---:|---:|---|---:|---:|
| Tô cơm | 29 | 27 | 22 | 26,50 giây, 7 cảnh | 4.111,5 MiB | 0 MiB |
| Bắt cá | 29 | 29 | 28 | 19,63 giây, 6 cảnh | 4.118,6 MiB | 0 MiB |

Mốc chữ hoặc thoại chỉ cho biết có văn bản để kiểm tra. Máy có thể nhận sai nội dung. Việc một video đã xuất thành công không chứng minh có quyền đăng lại. Ba mẫu gốc cũng không chứng minh người làm dùng Muse, CapCut hoặc chương trình thu thập bài viết nào.

### Khi RAM còn ít

Trong một lần viết về hoành thánh, Hebrus từ chối cấp bộ nhớ cho lượt 35B trước token đầu. Thử giảm tham số prefill xuống 256 vẫn cho kích thước thực 2.048 trên đúng bản chạy này. Không áp dụng thay đổi đó. Giữ nguyên cơ chế bảo vệ của Hebrus. App chờ tối đa 7 giây và chỉ thử lại một lần khi có đúng dấu hiệu từ chối đầu phiên, chưa có nội dung sinh ra, áp lực bình thường, dung lượng khả dụng hồi phục và swap không tăng nhiều. Nếu bộ giám sát dừng tiến trình đang sinh, không chạy lại yêu cầu đó theo cơ chế này.

Bản 4B đầu tiên đã tự gọi dụng cụ lấy nhân là đũa. Bộ kiểm tra chặn xuất bản đó. Sau khi đưa mốc đối chiếu cho mô hình gọn, bản 4B đã mô tả được hai tay, nhưng câu kết còn lặp. Bản hoành thánh trong phòng xem dùng năm câu biên tập khớp phiên bản, giữ nguyên câu trả lời 4B trong tệp riêng. Hai đoạn diệc và quăng chài trong phòng xem dùng lời do Qwen viết từ quan sát theo mốc. Kiểm tra xác suất hoặc đối chiếu bằng quy tắc vẫn có thể lọt lỗi.

### Kiểm tra trên bản cài khi đổi mô hình

Đã thử lại trong thư viện kiểm tra riêng, giữ nguyên video và phiếu chấm của người dùng. Khi tải mới đoạn gói hoành thánh CC0, lượt dùng 4B ghi nhận 4.515,6 MiB ở thời điểm cao nhất của tiến trình được theo dõi. Video ra dài 14,57 giây. Lượt chỉ định 2B dùng cùng nguồn cho 14,37 giây và 3.100 MiB. Hai lượt đều chạy tuần tự, không thấy swap tăng và dùng năm câu biên tập đã đối chiếu. Thời lượng khác nhẹ do khâu tổng hợp giọng. Đây là số đo của từng lần chạy, không phải mức RAM tối đa bảo đảm cho máy.

Khi thử nút tự làm trên danh mục có sẵn 27 dự án, một lượt gặp áp lực bộ nhớ và 2B viết dở đối tượng JSON. Sau khi sửa, một lượt dùng 35B trên SSD đã chọn Big Buck Bunny và xuất 11 cảnh trong 33,83 giây video. Để kiểm tra riêng nhánh ít RAM, cho bản cài chạy 2B trên 23 mốc đã quan sát của đúng nguồn này. Cả hai đề xuất đều chưa dùng được. Ứng dụng xác nhận mã tệp và các mốc đã xem, dùng lời biên tập được phép và xuất video 33,27 giây. Tệp lời biên tập lưu riêng. Hai câu trả lời của AI vẫn nằm trong nhật ký dự án.

Với nguồn khác, khi chỉ đọc được một phần câu trả lời, ứng dụng có thể giữ các câu hoàn chỉnh ở đúng mốc đã xem trong bản nháp cần duyệt. Không tự xuất từ phần lời dở dang. Khi có đề xuất hoàn chỉnh đã thay đổi, vào **So lời AI và bản lưu** để đối chiếu từng câu, cảnh, thứ tự và tiêu đề. Quá trình thử không đăng lên mạng xã hội.

## Thử nghiệm CapCut và phát song song

Có 8 cặp chưa chấm lúc bàn giao. Ba cặp trực tiếp giữa bản dựng trên Mac và bản có thêm CapCut dùng hai bộ tư liệu, gồm hai cặp bạch tuộc và một cặp diệc. Năm cặp còn lại thử một thay đổi về chữ, cắt cận, giữ tay hoặc khung hình sau tinh chỉnh. Có trường hợp dùng cùng nguồn và có trường hợp dùng cùng một video ở hai cặp. Không tính các cặp này thành tám đánh giá độc lập.

- Với diệc, Qwen không tìm được điểm cắt cận đạt yêu cầu. Giữ 7 đoạn hình, tiêu đề và 14 đoạn phụ đề. Lượt xuất CapCut đầu có vấn đề ở dấu tiếng Việt. Đã thay cả 15 lớp chữ bằng Montserrat ExtraBold trong danh mục của CapCut, đọc lại dữ liệu, xuất lại và xem trực tiếp. Bản so có độ dài chênh một khung hình ở đuôi, khoảng 33,3 mili giây. Tại 5/5 điểm âm thanh thử, tương quan cho độ lệch 0 mili giây.
- Với bạch tuộc, có thêm một cặp chỉ so hai bản trên CapCut để xem riêng tác dụng của ba lần nhấn hình. Tệp đã dùng cho cặp đều là MP4 do dịch vụ xuất. Bốn lần xuất dịch vụ cho ba tệp được chọn. Chỉ gửi hai đoạn hình công khai đã dựng sạch có tiếng và dữ liệu cần thiết để làm chữ, không gửi clip của người dùng.
- Đã chạy trình phát AVFoundation trên hai cặp thật, kiểm tra tạm dừng, tua liên tiếp, nhảy từng khung, chuyển âm thanh, phát lại và đóng. Lượt đo trước khi đóng gói ghi chênh lệch khi phát dưới 0,5 mili giây ở hai lần thử. Kết quả tùy máy. Thử chấm và bỏ phiếu trên bản sao. Kiểm tra tệp phiếu gốc không bị sửa.
- Đã lưu và đọc lại dự án qua plugin. Khi mở liên kết web trong trình duyệt tích hợp, cả hai lần đều báo liên kết không hợp lệ. Bản MP4 đã tải về vẫn mở được trên máy. Dự án Jianying sinh tại máy là phương án thử, chưa xác nhận mở được trong phiên bản CapCut Desktop hiện có.

### Chuyển yêu cầu và nhận nhiều bản từ cùng nguồn

Nút **Soạn yêu cầu CapCut** kiểm tra tệp gốc và tệp hình trong gói, sau đó tạo lệnh có tên trả về riêng. Đã kiểm tra tạo liên kết, giải mã lại, xác nhận ứng dụng Codex đã đăng ký trên máy và đối chiếu hai gói diệc, bạch tuộc. Đã thử giao diện qua bản mô phỏng cầu nối với dữ liệu thật. Vì màn hình Mac đang khóa trong lần thử mới nhất, chưa xác nhận được cửa sổ soạn lệnh hiện ra khi bấm trực tiếp. Bốn lượt xuất thực tế ở trên đã dùng plugin trong phiên Codex kết nối sẵn.

Kiểm tra nhận lại hai tệp bạch tuộc ở thư mục tạm. Ứng dụng phân thành hai cặp thuộc hai phạm vi, nhận đúng một bộ tư liệu và đo độ lệch tiếng 0 mili giây tại năm điểm của mỗi cặp. Nhận lại cùng tệp không sinh thêm cặp. Phiếu thử chỉ dùng ở bản sao. Với tệp người dùng đưa vào sau này, tên phản ánh yêu cầu được gửi và chưa chứng minh từng thay đổi đã xảy ra. Kiểm tra trực tiếp trước khi chấm.

Khi đánh giá, nên chọn cặp **Chữ** trước, rồi thử **Chữ và hình** và cặp **Chỉ đổi chỗ cắt cận**. Có thể chọn ngang nhau. Hãy ghi lý do tại mốc đang dừng. Muốn áp dụng góp ý cho các video sau, chọn **Dạy cách kể** và duyệt ghi chú. Không suy ra kết quả quảng cáo, thời gian xem hoặc bên thắng từ số lượt xuất.
