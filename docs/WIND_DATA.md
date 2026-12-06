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
