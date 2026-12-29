# Lặp mô phỏng Fin Ray cho mẫu 1,5 kg hẹp và lệch

## Tải và cách so sánh

- Mục tiêu lực giữ đứng là **24,32 N** theo (1,5,mathrm{kg}	imes(9,81+1),mathrm{m/s^2}	imes1,5). Các bảng dùng giá trị nhỏ nhất trong hành trình mẫu dịch xuống 0–3 mm. So sánh chính dùng (mu=0) để xem phần lực đứng do ngón ôm xuống dưới thân. Các dòng (mu=0,10) chỉ phân tích độ nhạy với ma sát.
- Hai hàng cách nhau **80 mm** theo chiều dọc, trục hai hàm cách **160 mm** theo chiều ngang. Nếu trọng tâm lệch 20 mm về hàng hẹp, hàng ấy cần đỡ 75% tải đứng. Lệch 10 mm tương ứng 62,5%. Hai tiết diện có thể lệch ngang 5 hoặc 8 mm cùng phía hoặc ngược phía. Đảo chiều đồng thời đối xứng qua mặt phẳng giữa kẹp.
- Dùng mặt cắt thật của STEP ngón 110 mm, rộng 32 mm, với đàn hồi phi tuyến và tiếp xúc pháp tuyến một phía. Các tiết diện vật gắp là ellipse giả định. Trường hợp chính dùng TPU tương đương 12 MPa và hệ số tiếp xúc phạt 0,50 N/mm². Hệ số này điều chỉnh độ lún của mô hình và cần dữ liệu nén mẫu ướt để hiệu chỉnh. Các kích thước 90–170 mm là điểm thử hình học, cần đo lại theo đúng hai vị trí chạm trên con gà.
- Dịch gá 4 hoặc 8 mm theo phương ngang **trong hệ tọa độ của hàm**. Tăng độ cong bằng cách dịch dần mũi vào trong ở 50 mm cuối ngón, giữ vị trí chân ngón. Trong phương án gia cường, hệ số 1,8 hoặc 2,4 nhân độ cứng tương đương một dải sống lưng dài 17–88 mm tính từ chân ngón và giảm dần ở hai đầu. Đây là giả định để so sánh, kích thước và vật liệu của miếng tăng cứng cần được xác định bằng thử uốn.
- Mỗi hàng quy đổi lực đứng từ cặp tiếp xúc sau khi giới hạn lực ngang theo ngón yếu hơn. Lực giữ quy đổi của cụm là mức thấp hơn khi chia sức đỡ từng hàng cho tỷ lệ tải hàng đó phải chịu. Ghi thêm lực đứng từng ngón để phát hiện một ngón đổi dấu ngay cả khi tổng của hàng vẫn dương. Cách quy đổi này cho phép so sánh các thiết kế, còn độ xoắn 3D, nhả lực theo thời gian và sự dịch chuyển tự do của mẫu đều cần kiểm chứng.

## Tái lập

Trong thư mục này có hai chương trình chạy mô phỏng và tổng hợp. Chúng dùng chung mô hình phi tuyến đã kiểm tra đạo hàm trong vòng trước. Cần Python 3.11, CadQuery, Triangle, NumPy, SciPy và Matplotlib.

```powershell
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/screen.csv --batch screen
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/height.csv --batch height
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/curve.csv --batch curve
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/reinforce.csv --batch reinforce --pull-step .75
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/snap.csv --batch confirm --width 110 --inset 4 --offset -8 --size .9 --pull-step .25
py -3.11 -X utf8 so_sanh_co_cau.py tong_hop du_lieu/screen.csv du_lieu/height.csv du_lieu/curve.csv du_lieu/reinforce.csv --geometry 28 20 76 --step ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step
```

Giữ kết quả theo từng cỡ lưới khi so sánh. Bảng sàng lọc chính dùng lưới 1,30 mm và kiểm tra lại lưới 0,90 mm ở các ca quan trọng. Lưới 1,85 mm dùng cho thăm dò ở mẫu 90 và 100 mm. Các định vị khác nhau của mẫu là ca mô phỏng, chưa có số đo vật lý để thống kê xác suất gắp thành công.

## Thử xác nhận trên bàn

1. Đặt gà đã làm sạch đúng tư thế dự định. Đo chiều ngang, chiều cao của cả hai hàng cách nhau 80 mm, cùng chiều ngang lớn nhất trên đường hạ ngón. Cân và ước lượng vị trí trọng tâm dọc thân. Ghi rõ chiều đặt đầu hẹp.
2. Dùng đồ gá với chiều cao trục hàm chỉnh được để kiểm tra trường hợp căn giữa, lệch ngang 5–8 mm và lệch dọc 10–20 mm. Đánh dấu mẫu và đầu ngón để quan sát ngón có trượt lên trên tiết diện hay bật ra ngoài. Đo riêng từng hàng xem có chạm và tạo lực đỡ.
3. Kéo xuống tới **25 N tổng tải đứng**, tính cả trọng lượng mẫu, và giữ 30 giây. Với mẫu 1,50 kg, lực kéo bổ sung tĩnh để đạt 25 N khoảng 10,3 N. Ghi chuyển vị, lực dọc vít, góc đóng và biến dạng của mẫu. Tiêu chí sàng lọc là trượt tối đa 3 mm và giữ được tiếp xúc của cả bốn ngón suốt phép thử. Dùng khay hứng ngay bên dưới.
4. Kiểm tra khả năng giữ khi ngắt điện trên đồ gá có khay, cân gripper hoàn chỉnh và xác định trọng tâm của cả gripper lẫn mẫu trước khi chạy nâng bằng UR3e. Giữ tổng khối lượng gripper mục tiêu ≤0,80 kg. Với mẫu 1,50 kg, tổng tải tương ứng ≤2,30 kg và cần đối chiếu đường cong tải theo vị trí trọng tâm. [Hướng dẫn tải của UR3e](https://www.universal-robots.com/manuals/EN/HTML/SW5_25_1/Content/prod-usr-man/complianceUR3e/H_g5_sections/mechanical_interface_g5/maximum_payload_en_3e.htm)

Phương pháp thay đổi độ cứng theo vùng lấy ý tưởng từ nghiên cứu về độ cứng định hướng của ngón Fin Ray. Hình học và lực trong báo cáo này xuất phát từ mô hình của dự án. [Hartisch và Haninger](https://arxiv.org/abs/2307.15589)
