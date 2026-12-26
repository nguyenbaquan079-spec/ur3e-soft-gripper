# Gripper mềm hai hàm cho UR3e

Bản CAD sơ bộ cho mẫu gà 1,80 kg. Cụm dùng hai hàm trượt đối xứng, vít me ren trái/phải, động cơ đặt gần tâm mặt bích và truyền động đai. Mỗi hàm có một ngón TPU, đệm silicone và thể tích dành cho cảm biến lực.

## Mở và chỉnh sửa

- `UR3e_Gripper_100mm.step` và `UR3e_Gripper_210mm.step` chứa các solid riêng theo tên chi tiết. Mở một trong hai file STEP bằng SolidWorks hoặc Siemens NX, với đơn vị mm.
- `dung_gripper.py` là nguồn tham số. Thay đổi kích thước tại đây rồi chạy lại để xuất STEP và bảng khối lượng. Các file STEP lưu hình học ở từng tư thế. Mã Python lưu tham số dựng hình.
- `Khoi-luong.csv` ghi khối lượng và tọa độ trọng tâm theo mặt bích. Động cơ, cảm biến và chi tiết lắp chưa chọn mã hàng được tính bằng khối lượng giả định. Tải cho camera đặt cố định nằm ngoài ngân sách trên cổ tay.
- `Phoi-canh-UR3e.png` minh họa hai tư thế từ hình học CAD.
- [Phối cảnh lắp lên UR3e](Phoi-canh-Gripper-lap-UR3e.png) thể hiện toàn bộ robot và mặt bích ở khe mở 155 mm. Hình dùng mesh gốc và thông số khớp từ [Universal Robots ROS 2 Description](https://github.com/UniversalRobots/Universal_Robots_ROS2_Description/tree/22f055da2).
- [Video chuyển động](Mo-phong-chuyen-dong-gripper-UR3e.mp4) minh họa hai hàm đóng từ 210 xuống 100 mm rồi mở lại. Đây là mô phỏng động học của bộ kẹp.
- [Video chu kỳ gắp và nâng mẫu gà](Mo-phong-UR3e-gap-ga-1p5kg.mp4) dùng động học ngược UR3e để hạ và nâng thẳng đứng, khép hàm khoảng 150 mm và nâng mẫu 115 mm. Mẫu minh họa được gắn theo chuyển động kẹp ở pha nâng.

```powershell
py -3.11 -m pip install cadquery==2.8.0
py -3.11 .\dung_gripper.py
py -3.11 .\ve_phoi_canh.py
```

Để xuất lại video MP4, cài `imageio-ffmpeg` và chạy `py -3.11 .\ve_chuyen_dong.py`.

Để dựng lại phối cảnh lắp, cài `pycollada`. Tải bảy file DAE từ `meshes/ur3e/visual/` cùng hai file `default_kinematics.yaml` và `visual_parameters.yaml` từ `config/ur3e/` trong nguồn UR nói trên vào cùng một thư mục. Sau đó chạy `py -3.11 .\ve_lap_ur3e.py <thư_mục_tệp_UR3e>`.

Để xuất lại video chu kỳ gắp, dùng cùng thư mục tài nguyên UR3e và chạy `py -3.11 .\ve_chu_trinh_gap_ga.py <thư_mục_tệp_UR3e>` sau khi cài `pycollada` và `imageio-ffmpeg`.

## Mốc hình học

| Hạng mục | Bố trí trong CAD |
|---|---|
| Hệ tọa độ | Gốc tại tâm mặt bích, X theo hướng trượt, Z từ mặt bích ra phía ngón |
| Adapter | Nhôm Ø63 × 8 mm, 4 lỗ thông Ø6,6 trên đường tròn Ø50 mm, mặt bích ISO 9409-1-50-4-M6 |
| Dầm | Nhôm 290 × 43 × 5 mm, có bốn lỗ giảm khối lượng |
| Dẫn hướng | Hai ống nhôm anod cứng Ø10 × 1,5 mm, cách nhau 26 mm theo Y, với bạc trượt và bàn trượt POM |
| Hành trình | 55 mm mỗi hàm, tương ứng khe 100–210 mm giữa hai đệm |
| Ngón | Rộng 48 mm, đầu ngón cách mặt bích khoảng 130 mm |

Ước tính bộ kẹp **0,768 kg**, gồm 70 g dự phòng cho dây và chi tiết lắp. Với mẫu 1,80 kg, tổng tải là **2,568 kg**. Giả sử trọng tâm mẫu nằm ở X = 40 mm, Y = 0 mm, Z = 140 mm, trọng tâm chung cách tâm mặt bích khoảng **112 mm**. Con số này sẽ thay đổi theo cách đặt và độ võng của mẫu khi kẹp.

## Phạm vi của bản sơ bộ

Mô hình dùng để kiểm tra bố trí và hành trình. Vít me, puly, động cơ và cảm biến đang ở mức hình học bao. Cụm định vị, gá cảm biến, liên kết ngón, chặn hành trình, dung sai lắp và chi tiết che truyền động cần được chốt theo phần cứng thực tế. Bề mặt tiếp xúc cần được kiểm tra trên mẫu và khay thật để xác định ngón có thể ôm thân mà vẫn đủ khoảng hở.

Trước khi chế tạo và gắn lên robot, cần kiểm tra lại chiều dài vít theo bản vẽ mặt bích, độ bền và độ võng của cụm, đồng thời thử tải và đo lực giữ trên đồ gá có đỡ vật. Cân lại cụm hoàn chỉnh và xác nhận trọng tâm với mẫu thật trước khi khai báo payload. [Hướng dẫn mặt bích UR3e](https://www.universal-robots.com/manuals/EN/PDF/SW5_25_1/user-manual-UR3e-PDF_online/710-943-00_UR3e_User_Manual_en_Global.pdf#page=95) · [Đường cong tải theo độ lệch trọng tâm](https://www.universal-robots.com/manuals/EN/PDF/SW5_25_1/user-manual-UR3e-PDF_online/710-943-00_UR3e_User_Manual_en_Global.pdf#page=94)
