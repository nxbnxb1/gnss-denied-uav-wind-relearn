# Dữ liệu gió đo thật

Dữ liệu thô không đưa vào repo. Script tải từ nguồn gốc, chỉ giữ một máy đo, lưu file gọn ở `data/wind/` (thư mục này bị bỏ qua trong git).

## Nguồn

| Bộ | Nguồn | Giấy phép | Gió | Dung lượng gốc | Tình trạng |
|---|---|---|---|---|---|
| MoTUS | D. Mauree, "MoTUS data for 2018", EPFL, Zenodo, doi:10.5281/zenodo.1033386. Cột đo trong khuôn viên EPFL (Lausanne), máy đo siêu âm Gill WindMaster, 20 Hz | CC BY 4.0 | đô thị, phần lớn nhẹ | 7,5 GB (62 ngày, mỗi ngày 13 máy đo) | có script `scripts/get_motus.py`; sau khi nén còn khoảng 7 MB mỗi ngày |
| ASIT | "ASIT TKE Experiment: Observations 2019-2020", tháp ngoài khơi Martha's Vineyard, Zenodo record 12802958, 20 Hz | CC BY 4.0 | biển, vừa và mạnh | 5,8 GB (một file tar) | chưa tải |
| WFIP2 | Wind Forecast Improvement Project 2, trạm met.z21, máy đo siêu âm 20 Hz ở 21 m, Wind Data Hub (a2e.energy.gov) | CC BY 4.0 | địa hình phức tạp, đủ các mức | khoảng 100 MB mỗi trạm-ngày | cần tài khoản Wind Data Hub; chưa tải |

## Định dạng file gọn

`data/wind/motus/<yyyy-mm-dd>.npz`:
- `ned_cms`: int16, n × 3, gió thổi về hướng bắc, đông, xuống, đơn vị cm/s;
- `sec`: int32, giây kể từ 00:00 của ngày;
- `bad`: số dòng hỏng bị bỏ; `anem`: số máy đo.

## Điểm còn mở

- Độ cao của máy đo số 7 và việc trục bắc của máy đo có trùng bắc thật không: phải đọc Mauree và cộng sự (BSA 2017) trước khi dùng trong bài báo. Hướng tuyệt đối không ảnh hưởng tới thí nghiệm, vì hướng bay vào được đặt ngẫu nhiên so với gió.
- ASIT: theo mô tả dữ liệu, thành phần ngang gió đã bị khử xu thế và mỗi file 20 phút chỉ có một hướng trung bình; cần kiểm lại khi tải.
- Chia ngày thành tập phát triển và tập kiểm tra trước khi chạy bất kỳ thí nghiệm nào.

## Danh sách đề xuất (2026-12-06, chờ duyệt)

Tiêu chí phù hợp: tải tự do không cần tài khoản; từ 10 Hz; đủ 3 thành phần; ghi liên tục nhiều ngày; độ cao máy đo gần độ cao bay (khoảng 20–50 m); giữ được hướng gió thật; giấy phép cho dùng lại.

| # | Bộ | Địa hình | Độ cao | Tần số | Thời gian | Dung lượng gốc | Đã kiểm |
|---|---|---|---|---|---|---|---|
| 1 | MoTUS, Zenodo 1033386 | đô thị (EPFL, Lausanne) | máy đo 7, chưa xác nhận | 20 Hz | 62 ngày, 10–12/2018 | 7,5 GB, file theo ngày | đã tải và chuyển 2 ngày |
| 2 | Hartheim DE-Har, Zenodo 18709856 (2025; các năm 2020–2024 có bản riêng) | trên tán rừng, đồng bằng sông Rhine (Đức) | 27 m theo metadata trong file (mô tả ghi 29 m); tán cây 18 m | 20 Hz | cả năm | 28,7 GB mỗi năm, file theo tháng khoảng 2,8 GB | đã mở một file 30 phút: U, V, W thô, lệch bắc 300° |
| 3 | PIANO EC_Centre, Zenodo 5795431 | mái nhà trung tâm Innsbruck (Áo), có gió foehn | 42,8 m | 10 Hz | 9/2017–1/2018, 5607 file 30 phút | 2,7 GB | đã mở một file: Ux, Uy, Uz theo trục máy đo; góc lắp nằm trong file FluxData |
| 4 | ASIT, Zenodo 12802958 | biển, tháp ngoài khơi (Mỹ) | khoảng 21 m | 20 Hz | 10/2019–2/2020 | 5,8 GB, một file | chưa mở; hướng gió có thể chỉ có một giá trị mỗi 20 phút |

Tất cả là CC BY 4.0.

Đã xét và loại:
- TEAMx Nafingalm (Zenodo 19609145), núi cao: máy đo chỉ ở 5 m.
- PIANO EC_East, EC_South, EC_West: máy đo ở khoảng 2,5 m.
- FINO1 2008 (Zenodo 15826899), ngoài khơi: một file 26,5 GB, và dữ liệu đã xoay theo hướng gió trung bình từng giờ nên mất hướng thật.
- Mahomet (Zenodo 20045165), ruộng ngô: chỉ 7,5 giờ.

Dự phòng: tháp khí tượng 325 m Bắc Kinh (Zenodo 19839483), 10 Hz, có tầng 15, 47, 80 m, một tháng; một file 14,2 GB, chưa mở.

Chưa biết: phân bố tốc độ gió của bộ 2, 3, 4. Phải thống kê trước khi chia lớp gió.
