# Kiểm tra khả thi gripper Fin Ray cho mẫu gà 1,5 kg

**Kết luận.** Ngón cong hiện tại có triển vọng khi cả bốn ngón ôm được sườn dưới và mẫu được định vị. Cụm theo thông số minh họa cũ chưa đạt tiêu chí để chốt CAD tổng thể. Trường hợp mẫu hẹp, TPU mềm và trọng tâm lệch cho lực giữ quy đổi thấp hơn mốc thiết kế. Cữ ngoài khe 5 mm cản khả năng ôm trong bài toán tiếp xúc. Bản thử đầu nên dùng ngón tự do.

Chỉnh cách đặt mẫu và tỷ số thanh liên kết giúp ứng viên tiến gần mục tiêu. Ở trường hợp bất lợi, căn trọng tâm dọc về trong 10 mm tính từ giữa hai hàng cho lực giữ quy đổi 29,0 N với hệ số ma sát giả định 0,10. Khi ma sát bằng 0, kết quả chỉ còn 24,7 N. Biên này nhỏ so với độ nhạy của mô hình. Cần đo trên gà ướt trước khi chốt cụm.

![Biểu đồ mô phỏng](Mo-phong-kiem-tra-Fin-Ray.png)

## Điều kiện và ngưỡng thiết kế

| Đại lượng | Giá trị |
|---|---:|
| Khối lượng mẫu và trọng lượng tĩnh | 1,50 kg và 14,72 N |
| Gia tốc nâng giả định | 1,0 m/s² |
| Tải nâng chưa nhân hệ số dự trữ | 16,22 N |
| Hệ số dự trữ đã chọn | 1,5 |
| Mốc tính toán | 24,32 N |
| Mốc thử trên bàn làm tròn | 25 N tổng lực đứng |
| Tiết diện mẫu giả định | Elip, rộng 120–170 mm và cao 85–115 mm |
| Khoảng cách hai trục xoay và hai hàng ngón | 160 mm theo ngang và 80 mm theo dọc |
| Cao độ trục hàm trên khay ở mốc đóng | 132 mm, khảo sát thêm 126 và 138 mm |
| TPU trong mô hình | E = 12, 18 hoặc 26 MPa, ν = 0,48 |

Tiết diện ngón lấy từ [STEP đã có](../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step), với bề rộng 32 mm theo CAD và chân ngón được ngàm. Góc âm là góc mở ra ngoài so với phương đứng. Góc dương là góc đóng vào. Hình mẫu và các kích thước là giả định cần đo lại ở cả hàng trước lẫn hàng sau.

Mức 26 MPa là thông số tham khảo của một loại TPU 95A in 3D. Mức 12 và 18 MPa dùng để thử độ nhạy. Hệ số ma sát 0,00–0,30 là dải khảo sát, với 0,10 dùng để sàng lọc trường hợp ướt. Các giá trị này chưa được đo trên TPU, đệm hoặc da gà mà dự án sẽ dùng. [TDS TPU 95A](https://www.utwente.nl/en/rpl/Data%20sheets/Ultimaker%203/TPU%2095A.pdf#page=2) · [Tổng quan về cơ cấu gắp thịt](https://www.sciencedirect.com/science/article/pii/S0924224421006749)

## Phương pháp và độ nhạy lưới

Mỗi ngón được chia lưới tam giác ở trạng thái ứng suất phẳng, dùng mô hình Neo-Hookean đẳng hướng và giải cân bằng tĩnh phi tuyến ở từng góc đóng. Bài toán tiếp xúc dùng vật cản elip. Phần tử phạt tạo phản lực pháp tuyến tại bề mặt ngón. Hệ số phạt cơ sở là 2,5 N/mm² trên chiều dài biên. Mức 0,5 N/mm² dùng để thử độ nhạy khi tiếp xúc dễ lún hơn. Hệ số này chưa được hiệu chuẩn theo độ lún của gà. [Phương pháp phần tử hữu hạn biến dạng lớn cho ứng suất phẳng](https://link.springer.com/article/10.1007/s40091-019-00234-w)

Mô hình tính phản lực không ma sát trước, sau đó tính độ nhạy theo biểu thức V = Rz + μRx, với Rx là phản lực ngang ra ngoài và Rz là phản lực đứng xuống trên ngón. Khi ghép toàn bộ, hai phía mỗi hàng được quy đổi về biên lực ngang nhỏ hơn để cân bằng ngang. Hai hàng chia tải theo vị trí trọng tâm dọc. Đây là phép sàng lọc khả năng giữ. Chuyển động tự do của mẫu, ma sát dính–trượt, mô thịt biến dạng theo thời gian và xoắn ngoài mặt phẳng chưa được giải. [Nghiên cứu Fin Ray dùng phép thử lực kéo tuột để kiểm tra mô hình](https://www.nature.com/articles/s44182-026-00092-1)

| Cỡ lưới | Số phần tử | Lực đứng danh nghĩa, 4 ngón, μ = 0 | Độ xoè 1 ngón E = 18 MPa dưới 15 N |
|---|---:|---:|---:|
| 1,85 mm | 1.784 | 48,9 N | 19,2 mm |
| 1,30 mm | 3.520 | 46,8 N | 20,6 mm |
| 0,90 mm | 7.092 | 45,1 N | 22,0 mm |

Đạo hàm năng lượng và tiếp tuyến vật liệu đã được kiểm tra bằng sai phân hữu hạn. Điều kiện dừng theo phần dư là 0,006 N trên mỗi bậc tự do. Từ lưới 1,30 xuống 0,90 mm, lực đứng danh nghĩa đổi khoảng 3,6% và độ xoè đổi 6,8% so với lưới 1,30 mm. Chênh lệch vài phần mười newton quanh ngưỡng 24,32 N chưa đủ để kết luận đạt.

## Lực giữ trong các trường hợp khảo sát

| Trường hợp | Lực đứng nhỏ nhất trong 0–3 mm, μ = 0 | Cùng trường hợp, μ = 0,10 |
|---|---:|---:|
| Hai hàng 150/150 mm, mẫu cân giữa, đóng 16°, lưới 0,90 mm | 45,1 N | 52,6 N |
| Hai hàng 135/160 mm, trọng tâm dọc lệch 20 mm về hàng hẹp, đóng 16° | 25,2 N | 29,5 N |
| Hai hàng 120/150 mm, trường hợp bất lợi, đóng 16° | 9,3 N | 11,0 N |
| Cùng trường hợp, đóng 21° | 16,3 N | 19,2 N |
| Cùng trường hợp, đóng 24° | 20,6 N | 24,2 N |
| Đóng 24° và căn lại trọng tâm dọc về trong 10 mm tính từ giữa hai hàng | 24,7 N | 29,0 N |

Trường hợp bất lợi dùng hai hàng cao 85 và 100 mm, TPU 12 MPa, hệ số phạt 0,5 N/mm², lệch ngang 5 mm và lệch trọng tâm dọc 20 mm về hàng hẹp, trừ dòng cuối. Vị trí trọng tâm dọc quyết định phân bố tải. Hai tâm hàng cách 80 mm nên lệch 20 mm làm hàng gần trọng tâm chịu 75% tải, tức 18,2 N ở tải thiết kế. Lệch 10 mm làm phần tải giảm còn 62,5%, tức 15,2 N.

Mất hoàn toàn một ngón đưa trọng tâm cân giữa tới ngay biên tam giác của ba điểm còn lại trong mô hình tựa hình chữ nhật. Lệch thêm về phía góc thiếu có thể làm mất điều kiện đỡ. Vì vậy, dự toán bốn ngón cần có tiếp xúc ở cả hai hàng. Trường hợp một ngón chạm nhẹ cần thử riêng.

Lực 45,1 N danh nghĩa ứng với vị trí mẫu được giữ trong mô hình lúc đóng. Khi dịch mẫu lên tương đối 15 mm, lực đứng không ma sát ở cùng góc giảm còn khoảng 23,5 N. Vị trí tiếp xúc theo chiều đứng có ảnh hưởng đáng kể. Lực danh nghĩa chưa phải tải nâng đã xác nhận.

## Độ xoè ngón và vị trí cữ

Khi đặt lực ngang 15 N ở đầu một ngón chưa ôm mẫu, ngón xoè **15,3–33,1 mm** trên lưới 0,90 mm tùy E. Mức E = 18 MPa cho 22,0 mm, tương đương độ cứng hiệu dụng gần 0,68 N/mm. Mục tiêu xoè tối đa 6 mm ở 15 N cần 2,5 N/mm. Đây là bài thử uốn ngược của một ngón tự do. Khi bốn ngón ôm mẫu, phản lực phân bố khác với phép thử đó.

Cữ khe 5 mm trong mô hình chặn vùng lưng cách gốc khoảng 59–76 mm. Nó làm ngón đổi vị trí tì và mất vùng ôm dưới ở mẫu danh nghĩa. Lực đứng quy đổi lúc đóng còn 2,6 N với μ = 0,10. Với cữ đặt xa hơn ở 18 hoặc 24 mm, có nghiệm cho lực đứng cao hơn, đồng thời lực vít khi đóng tăng lên khoảng 620–1.040 N với liên kết cũ. Giữ ngón tự do ở bản thử đầu. Việc thêm hỗ trợ lưng cần dựa trên đường đo khi ngón đang ôm mẫu.

## Khe tiếp cận và lực vít me

| Góc mở mỗi hàm | Khe ngang khi W = 170 mm, lệch 5 mm | Khe ngang khi lệch 8 mm | Hành trình về góc đóng 24° với liên kết cũ |
|---|---:|---:|---:|
| −11° | −4,8 mm | −7,8 mm | 22,1 mm |
| −15° | 2,7 mm | −0,3 mm | 27,0 mm |
| −17° | 5,4 mm | 2,4 mm | 30,1 mm |
| −19° | 7,9 mm | 4,9 mm | 34,2 mm |

Khe âm là chồng lấn theo mặt phẳng quét. Các giá trị lấy mức thấp nhất qua chiều cao 85, 100 và 115 mm. Chọn thử góc mở **−17°** và căn ngang trong **±5 mm**. Mở −19° với liên kết cũ đưa thanh kéo gần tư thế thẳng ngang. Cụm thực tế vẫn cần kiểm tra va chạm với khay, gá và các chi tiết truyền động trong cả hành trình.

Ở cơ cấu cũ, chốt tay đòn cách trục xoay 24 mm hướng vào giữa và 7 mm hướng xuống ở góc trung tính. Thanh kéo dài 60 mm. Dùng nguyên lý công ảo, lực vít bằng tổng mô-men phản lực của hai hàm chia cho độ dịch chuyển đai ốc theo góc hàm. Tại góc đóng 24°, độ dịch chuyển này là 16,8 mm/rad. Trường hợp bất lợi cần tới **493 N lực vít** trong khoảng kéo 0–3 mm. Dự toán cũ 200–230 N cần cập nhật.

Phương án liên kết để khảo sát có chốt cách trục xoay **22 mm hướng vào giữa và 12 mm hướng xuống**, với thanh kéo dài **65 mm**. Động học cho hành trình **32,5 mm** từ −17° tới +24°. Ở +24°, độ dịch chuyển tăng lên **28,2 mm/rad** và lực vít quy đổi giảm còn **295 N** trong bài toán bất lợi. Phép tính này dùng lại phản lực đã giải ở cùng góc hàm. Ma sát ở chốt, độ rơ và khả năng bố trí gối chặn cần kiểm tra riêng.

Mốc thử cơ cấu ứng viên là **300–350 N** lực dọc vít có điều khiển. Vít tiến 2 mm/vòng ở hiệu suất giả định 0,25–0,40 cần **0,24–0,45 N·m** cho dải lực ấy, trước phần dự trữ và tổn thất tại chốt. Mẫu rộng có thể đóng ở góc nhỏ hơn và cần dừng theo lực phù hợp. Motor chưa được chọn. Cần kiểm tra lực còn lại sau khi ngắt điện. [Điều kiện tự hãm và hiệu suất của vít me](https://toolbox.igus.com/motion-plastics-blog/lead-screws-for-vertical-machine-tool-axes/)

Đầu kẹp được dự trù 0,64–0,76 kg ở phương án trước, tương đương tổng tải 2,14–2,26 kg. Ví dụ đầu kẹp 0,76 kg cách mặt bích 65 mm và mẫu 1,5 kg cách mặt bích 155 mm, với trọng tâm cùng trục, cho trọng tâm tổng cách mặt bích khoảng 125 mm. Cần cân cụm và xác định cả ba tọa độ trọng tâm thật trước khi nhập thông số. [Đường tải chính thức của UR3e đời tầm với 500 mm](https://www.universal-robots.com/media/1807464/ur3e_e-series_datasheets_web.pdf#page=1)

## Điều kiện trước khi chốt CAD cụm

1. Đo chiều rộng và chiều cao tại hai hàng trên vài mẫu thật. Dùng khay định vị để đưa lệch ngang về ±5 mm và trọng tâm dọc về khoảng ±10 mm so với giữa hai hàng.
2. In một cặp TPU trước. Đo độ uốn và độ hồi phục ở các tải 5, 10 và 15 N. Kiểm tra đầu ngón đi đến sườn dưới và không cạ khay. Cặp ngón dùng để xác định hình và độ mềm, sau đó dùng bốn ngón để kiểm tra tải giữ.
3. Dùng gá bàn và khay hứng để thử bốn ngón trên mẫu gà ướt. Đo **tổng lực đứng tới 25 N**, ghi mức trượt trong 3 mm đầu, rồi giữ 30 giây để quan sát tụt lực. Lặp lại khi bề mặt ướt, mẫu lệch và một ngón chỉ tì nhẹ. Thử tình huống mất điện khi vẫn có khay hứng.
4. Chốt hình ngón, vị trí khớp và vít me sau khi có kết quả dư tải ở trường hợp bất lợi. Mô hình hiện tại đánh giá khả thi có điều kiện, chưa lượng hóa được tỷ lệ thành công trên mẫu thật.

## Dữ liệu và chạy lại

- [Bảng quy đổi bốn ngón](ket_qua_bon_ngon.csv)
- [Dữ liệu phần tử hữu hạn](ket_qua_toan_bo.csv)
- [Đường độ xoè ngón](do_xoe_ngon.csv)
- [Quét khe hở khi hạ](khe_ho_khi_ha.csv)

Cần Python 3.11 và các gói cadquery, triangle, numpy, scipy, matplotlib. Chạy các lệnh sau từ thư mục báo cáo.

    python -m pip install cadquery triangle numpy scipy matplotlib
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/check --size 1.85 --batch coarse
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/results --size 1.3 --batch baseline
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/results --size 0.9 --batch fine
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/extended --size 1.3 --batch extended --short --skip-toe
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/imbalanced --size 1.3 --batch imbalanced --short
    python -X utf8 mo_phong_fin_ray.py ../Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step runs/settle --size 0.9 --batch settle --settle --skip-toe
    python -X utf8 tong_hop.py runs runs/tong_hop

