# Tài liệu tham khảo

File PDF không đưa vào repo (bản quyền nhà xuất bản). Ở đây chỉ ghi mã nguồn dùng trong `config/uav.toml` và trạng thái.

## Nguồn của cấu hình

| Mã | Tài liệu | Trạng thái trong repo này |
|---|---|---|
| CB | H. Chen, H. Bai, "Model-Based Invariant Filters for Quadcopter Wind Estimation", IEEE Trans. Aerospace and Electronic Systems 62 (2026) 528–537, doi:10.1109/TAES.2025.3623086 | Chưa đọc lại |
| ICM | TDK InvenSense ICM-20689 datasheet, DS-000114 rev 2.2 | Chưa đọc lại |
| IST | iSentek IST8310 datasheet v1.5 | Chưa đọc lại |
| MS | TE MS5611-01BA03 datasheet 06/2017 | Chưa đọc lại |
| UBX | u-blox NEO-M8 data sheet, UBX-15031086 | Chưa đọc lại |
| TM | T-Motor MN505-S KV320, bảng thử (store.tmotor.com) | Chưa đọc lại |
| MIL | MIL-F-8785C, mô hình Dryden độ cao thấp | Chưa đọc lại |
| PX4 | PX4-Autopilot EKF2 (hợp nhất lực cản), tài liệu tham số | Chưa đọc lại |

"Chưa đọc lại" nghĩa là giá trị được chép từ ghi chép của dự án trước và chưa được đối chiếu với nguồn gốc trong repo này.

## Dữ liệu gió

| Bộ | Nguồn |
|---|---|
| MoTUS (EPFL), 20 Hz | doi:10.5281/zenodo.1033386, CC BY 4.0 |
| WFIP2, tháp met.z21, 20 Hz | https://a2e.energy.gov |

## Tài liệu khoa học

Danh sách và điều rút ra: [docs/LITERATURE.md](../docs/LITERATURE.md).

## Phương pháp so sánh cần đọc toàn văn trước khi cài

- Mohamed & Schwarz, J. Geodesy 73 (1999), doi:10.1007/s001900050236 (Kalman thích nghi theo innovation).
- Särkkä & Nummenmaa, IEEE TAC 54 (2009), doi:10.1109/TAC.2008.2008348 (Kalman thích nghi biến phân).
