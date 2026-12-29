# Lặp mô phỏng Fin Ray cho mẫu 1,5 kg hẹp và lệch

## Tải và cách so sánh

- Mục tiêu lực giữ đứng là **24,32 N** theo (1,5,mathrm{kg}	imes(9,81+1),mathrm{m/s^2}	imes1,5). Các bảng dùng giá trị nhỏ nhất trong hành trình mẫu dịch xuống 0–3 mm. So sánh chính dùng (mu=0) để xem phần lực đứng do ngón ôm xuống dưới thân. Các dòng (mu=0,10) chỉ phân tích độ nhạy với ma sát.
- Hai hàng cách nhau **80 mm** theo chiều dọc, trục hai hàm cách **160 mm** theo chiều ngang. Nếu trọng tâm lệch 20 mm về hàng hẹp, hàng ấy cần đỡ 75% tải đứng. Lệch 10 mm tương ứng 62,5%. Hai tiết diện có thể lệch ngang 5 hoặc 8 mm cùng phía hoặc ngược phía. Đảo chiều đồng thời đối xứng qua mặt phẳng giữa kẹp.
- Dùng mặt cắt thật của STEP ngón 110 mm, rộng 32 mm, với đàn hồi phi tuyến và tiếp xúc pháp tuyến một phía. Các tiết diện vật gắp là ellipse giả định. Trường hợp chính dùng TPU tương đương 12 MPa và hệ số tiếp xúc phạt 0,50 N/mm². Hệ số này điều chỉnh độ lún của mô hình và cần dữ liệu nén mẫu ướt để hiệu chỉnh. Các kích thước 90–170 mm là điểm thử hình học, cần đo lại theo đúng hai vị trí chạm trên con gà.
- Dịch gá 4 hoặc 8 mm theo phương ngang **trong hệ tọa độ của hàm**. Tăng độ cong bằng cách dịch dần mũi vào trong ở 50 mm cuối ngón, giữ vị trí chân ngón. Trong phương án gia cường, hệ số 1,8 hoặc 2,4 nhân độ cứng tương đương một dải sống lưng dài 17–88 mm tính từ chân ngón và giảm dần ở hai đầu. Đây là giả định để so sánh, kích thước và vật liệu của miếng tăng cứng cần được xác định bằng thử uốn.
- Mỗi hàng quy đổi lực đứng từ cặp tiếp xúc sau khi giới hạn lực ngang theo ngón yếu hơn. Lực giữ quy đổi của cụm là mức thấp hơn khi chia sức đỡ từng hàng cho tỷ lệ tải hàng đó phải chịu. Ghi thêm lực đứng từng ngón để phát hiện một ngón đổi dấu ngay cả khi tổng của hàng vẫn dương. Cách quy đổi này cho phép so sánh các thiết kế, còn độ xoắn 3D, nhả lực theo thời gian và sự dịch chuyển tự do của mẫu đều cần kiểm chứng.

## Điều gì cải thiện lực giữ

Bảng sàng lọc cùng điều kiện cho hai mẫu 110 × 80 / 150 × 100 mm và 120 × 85 / 150 × 100 mm. Mẫu lệch ngang 8 mm ở cả hai hàng và trọng tâm lệch dọc 20 mm về hàng hẹp. Trục hàm cao 132 mm so với mặt đặt mẫu, \(\mu=0\). Số trong bảng là lực giữ đứng nhỏ nhất khi mẫu dịch 0–3 mm.

| Cấu hình, lưới 1,30 mm | 110/150 mm | 120/150 mm |
|---|---:|---:|
| Cả hai hàng nguyên bản, đóng 24° | 15,2 N | 18,7 N |
| Chỉ dịch hai gá hàng hẹp vào 4 mm, đóng 24° | 17,0 N | 20,6 N |
| Chỉ dịch hai gá hàng hẹp vào 8 mm, đóng 24° | 18,5 N | 22,3 N |
| Dịch gá 4 mm, tăng độ cong mũi 12 mm, đóng 24° | 24,1 N | 27,6 N |
| Cùng cấu hình cong 12 mm, đóng hàng hẹp thêm 3° | 0,0 N | 3,4 N |
| Dịch gá 4 mm, cong 6 mm, sống lưng ×1,8, góc hàng hẹp 27° | 26,7 N | 30,9 N |
| **Dịch gá 4 mm, cong 12 mm, sống lưng ×1,8, góc hàng hẹp 27°** | **30,4 N** | **34,3 N** |
| Tăng sống lưng lên ×2,4 với hình học trên | 31,1 N | 35,1 N |

Ở lưới 0,90 mm, phương án **×1,8** còn **27,9 N và 31,7 N** tương ứng, giảm khoảng 8% so với sàng lọc. Gia cường ×2,4 cho 28,4 N và 32,3 N ở cùng lưới. Mức tăng khoảng 0,5–0,6 N là nhỏ, nên ưu tiên thử mẫu ×1,8 để giảm độ cứng và lực ép cần thiết. Nếu đưa trọng tâm về lệch dọc 10 mm, phương án ×1,8 cho **33,5 N và 38,1 N** ở lưới 0,90 mm. Vì vậy việc định vị dọc thân trên khay có tác dụng lớn hơn tăng thêm độ cứng từ ×1,8 lên ×2,4.

| Hàng hẹp/hàng rộng, lưới 0,90 mm | Gá gốc, lệch ngang 8 mm và dọc 20 mm | Gá cải tiến, cùng mức lệch | Gá cải tiến, lệch ngang 5 mm và dọc 10 mm |
|---|---:|---:|---:|
| 90/150 mm | — | 19,0 N | — |
| 100/150 mm | — | 23,9 N | — |
| 110/150 mm | 14,4 N | **27,9 N** | **35,6 N** |
| 120/150 mm | 17,8 N | **31,7 N** | **40,5 N** |

Ở mẫu 100/150 mm, giữ lệch ngang 8 mm và giảm lệch dọc xuống 10 mm cho 28,7 N. Với mẫu 90/150 mm, cùng chỉnh định vị dọc chỉ đạt 22,8 N. Hai mẫu 90 và 100 mm từng cho kết quả cao hơn ở lưới 1,85 mm, nên dùng lưới 0,90 mm khi đặt phạm vi chế thử. **Ưu tiên mẫu có hai tiết diện khoảng 110–120 và 150 mm**, căn ngang trong 5 mm và dọc trong 10 mm. Nếu phần thân thường xuyên chỉ còn 90–100 mm ở vị trí kẹp, cần dịch cả hàng ngón dọc thân để tiếp cận tiết diện dày hơn hoặc thiết kế cách đưa mũi xuống đỡ phía dưới, rồi kiểm tra theo hình học đo thực tế.

Ở mẫu 110 mm và đóng 27°, phương án **cong thêm 12 mm và chưa gia cường** cho một ngón phía xa đổi lực đứng từ **+9,34 N ở 1,50 mm** xuống **−2,90 N ở 1,75 mm** trên lưới 0,90 mm. Độ xòe ở mũi so với ngón chưa chịu lực nhảy từ **36,1 lên 63,7 mm**. Ca đóng 24° cùng hình học còn gần 7,9 N ở 3 mm. Trong ca gia cường ×1,8 đóng 27°, ngón phía xa vẫn còn khoảng 9,7 N ở 3 mm. Độ lệch của điểm đổi trạng thái giữa các bước lấy mẫu cho thấy cần thử ngón in; mô hình hiện chưa có tự tiếp xúc giữa gân và hai dải ngón.

Với hàng 120 mm, mẫu mềm hơn trong mô hình (hệ số tiếp xúc giảm từ 0,50 xuống 0,25 N/mm²) cho 32,1 N ở lưới 1,30 mm. Thay cao độ trục 132 mm bằng 129 hoặc 135 mm lần lượt cho 35,4 hoặc 32,4 N. Cao độ thấp hơn giảm khe khay từ khoảng 11 xuống 8 mm trong ca này. Chọn 132 mm làm vị trí thử đầu tiên, với các mức 129 và 135 mm để kiểm tra độ nhạy.

## Cơ cấu đề xuất cho vòng chế thử

1. **Hai hàm quay đối xứng, mỗi hàm hai ngón, cùng một vít me.** Giữ tâm trục ngang 160 mm và khoảng cách hai hàng 80 mm. Dùng cùng vị trí trục và các đế ngón thay được. Hai ngón của hàng hẹp dùng gá đưa chân ngón vào 4 mm mỗi bên và định vị góc **+3°** so với hàm. Hàng rộng dùng gá thẳng. Khi hàm đóng 24°, hàng hẹp đến 27°. Gá định vị bằng vai hoặc chốt để góc không xoay khi chịu tải.
2. **Chỉ tăng cong và độ cứng ở hàng hẹp của cấu hình 110–120/150 mm.** Tăng độ cong mũi thêm 12 mm theo đoạn cuối 50 mm, bo tròn vùng chạm và dùng dải sống ngoài tăng cứng dần từ chân về giữa ngón. Bắt đầu với hệ số cứng đích ×1,8 trong mô hình. Có thể thử một gân ngoài bằng TPU cùng vật liệu với hai chiều dày in khác nhau rồi đo chuyển vị; hệ số ×1,8 cần được kiểm tra bằng phép uốn, chưa quy thẳng thành một chiều dày in.
3. **Mở hàm khoảng −22°** để hàng hẹp ở −19° do gá +3°. Với lệch ngang 8 mm, khe hở nhỏ nhất tính trên đường hạ ở hàng hẹp 120 mm là khoảng 18 mm, tại hàng rộng nguyên bản 170 mm là khoảng 8,7 mm. Mẫu rộng 170 mm đặt vào phía gá hẹp gây chồng hình học khoảng 6,9 mm. Khay cần đặt đúng chiều của mẫu và giữ phần cánh ngoài đường hạ. Số khe hở chưa tính thành khay, bu lông hay cả cụm 3D.
4. **Dời chốt tay đòn vào 28 mm và xuống 20 mm** tính từ trục hàm ở góc 0°, dùng mỗi thanh truyền dài **76 mm tâm–tâm**. Với −22° đến +24°, vít cần khoảng **37,8 mm hành trình hữu ích**. Độ lợi hành trình ở +24° là 39,0 mm/rad, từ 28,2 mm/rad của bộ 22/12/65. Ở ca 120/150 mm và lưới 0,90 mm, lực dọc vít giảm từ khoảng **321 N xuống 232 N**. Lưới 1,30 mm với TPU tương đương 18 MPa cho đến **372 N** nếu vẫn ép tới đúng góc đó. Dùng 400 N để kiểm tra sơ bộ khả năng chịu tải của bộ truyền, tách khỏi ngưỡng dừng kẹp. Với vít me bước tiến 2 mm/vòng và hiệu suất giả định 25–40%, 400 N ứng với 0,32–0,51 N·m tại vít trước dự phòng. Con trượt cần dẫn hướng chống xoay và chịu lực ngang, vít cần ổ đỡ lực dọc. Ở vị trí đóng, tâm con trượt tới gần mốc mặt trên giả định của khung. Cần bố trí khoảng trống cho đai ốc, ổ đỡ và mặt bích khi dựng cụm. Khả năng tự giữ cần kiểm tra với vít và đai ốc thực. [Igus về tải và tự hãm vít me](https://toolbox.igus.com/motion-plastics-blog/lead-screws-for-vertical-machine-tool-axes/)
5. **Giữ giới hạn lực và xác nhận theo hai hàng.** Dùng góc làm giới hạn hành trình, dừng đóng theo lực đã hiệu chuẩn trên đồ gá. Một ngón có thể bật dù ba ngón còn lại tiếp tục đẩy, nên đo hoặc quan sát cả hai hàng khi thiết lập ngưỡng báo gắp đủ. Hai cặp ngón và miếng tăng cứng bước đầu có thể chế tạo làm mẫu thử gá riêng trước khi dựng cụm 3D.

## Tái lập

Trong thư mục này có hai chương trình chạy mô phỏng và tổng hợp. Chúng dùng chung mô hình phi tuyến đã kiểm tra đạo hàm trong vòng trước. Cần Python 3.11, CadQuery, Triangle, NumPy, SciPy và Matplotlib.

- [Biểu đồ so sánh](Lap-lai-mau-hep/So-sanh-mau-hep-va-lech.png) và [dữ liệu bước trượt 0,25 mm](Lap-lai-mau-hep/nhay_nguong_ngon_110mm.csv).
- Kết quả quy đổi bốn ngón theo lưới [0,90 mm](Lap-lai-mau-hep/so_sanh_luoi_0p90.csv), [1,30 mm](Lap-lai-mau-hep/so_sanh_luoi_1p30.csv) và [1,85 mm](Lap-lai-mau-hep/so_sanh_luoi_1p85.csv). Dữ liệu tiếp xúc từng ngón ở cùng thư mục. Ba bộ có 2.419 trạng thái tiếp xúc, với sai số cân bằng trên bậc tự do nhỏ hơn 0,006 N cho từng trạng thái.
- [Khe hở đường hạ](Lap-lai-mau-hep/khe_ho_tiep_can.csv) và [quét thông số thanh truyền](Lap-lai-mau-hep/quet_thong_so_thanh_truyen.csv).

```powershell
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/screen.csv --batch screen
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/height.csv --batch height
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/curve.csv --batch curve
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/reinforce.csv --batch reinforce --pull-step .75
py -3.11 -X utf8 lap_lai_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step du_lieu/snap.csv --batch confirm --width 110 --inset 4 --offset -8 --size .9 --pull-step .25
py -3.11 -X utf8 so_sanh_co_cau.py tong_hop du_lieu/screen.csv du_lieu/height.csv du_lieu/curve.csv du_lieu/reinforce.csv --geometry 28 20 76 --step ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step
```

Giữ kết quả theo từng cỡ lưới khi so sánh. Dùng thêm các nhóm `fine`, `confirm`, `centering`, `extreme`, `extreme-reinforced` và `sensitivity` để tái lập các ca bổ sung. Bảng sàng lọc chính dùng lưới 1,30 mm. Các ca quan trọng gồm cả mẫu 90 và 100 mm đã được kiểm tra lại ở lưới 0,90 mm. Các định vị khác nhau của mẫu là ca mô phỏng, chưa có số đo vật lý để thống kê xác suất gắp thành công.

## Thử xác nhận trên bàn

1. Đặt gà đã làm sạch đúng tư thế dự định. Đo chiều ngang, chiều cao của cả hai hàng cách nhau 80 mm, cùng chiều ngang lớn nhất trên đường hạ ngón. Cân và ước lượng vị trí trọng tâm dọc thân. Ghi rõ chiều đặt đầu hẹp.
2. Dùng đồ gá với chiều cao trục hàm chỉnh được để kiểm tra trường hợp căn giữa, lệch ngang 5–8 mm và lệch dọc 10–20 mm. Đánh dấu mẫu và đầu ngón để quan sát ngón có trượt lên trên tiết diện hay bật ra ngoài. Đo riêng từng hàng xem có chạm và tạo lực đỡ.
3. Kéo xuống tới **25 N tổng tải đứng**, tính cả trọng lượng mẫu, và giữ 30 giây. Với mẫu 1,50 kg, lực kéo bổ sung tĩnh để đạt 25 N khoảng 10,3 N. Ghi chuyển vị, lực dọc vít, góc đóng và biến dạng của mẫu. Tiêu chí sàng lọc là trượt tối đa 3 mm và giữ được tiếp xúc của cả bốn ngón suốt phép thử. Dùng khay hứng ngay bên dưới.
4. Kiểm tra khả năng giữ khi ngắt điện trên đồ gá có khay, cân gripper hoàn chỉnh và xác định trọng tâm của cả gripper lẫn mẫu trước khi chạy nâng bằng UR3e. Giữ tổng khối lượng gripper mục tiêu ≤0,80 kg. Với mẫu 1,50 kg, tổng tải tương ứng ≤2,30 kg và cần đối chiếu đường cong tải theo vị trí trọng tâm. [Hướng dẫn tải của UR3e](https://www.universal-robots.com/manuals/EN/HTML/SW5_25_1/Content/prod-usr-man/complianceUR3e/H_g5_sections/mechanical_interface_g5/maximum_payload_en_3e.htm)

Phương pháp thay đổi độ cứng theo vùng lấy ý tưởng từ nghiên cứu về độ cứng định hướng của ngón Fin Ray. Hình học và lực trong báo cáo này xuất phát từ mô hình của dự án. [Hartisch và Haninger](https://arxiv.org/abs/2307.15589)
