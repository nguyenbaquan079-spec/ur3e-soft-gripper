# CAD sơ bộ gripper Fin Ray lắp UR3e

**Khối lượng thiết kế 785,5 g**, gồm 751,5 g chi tiết, cụm mua sẵn và bu lông đã tính, cộng 34 g dự phòng cho dây, hai công tắc hành trình, vòng hãm và che đai trên dụng cụ. Còn khoảng **14,5 g** tới giới hạn 0,8 kg. Nguồn 12 V và mạch điều khiển đặt ngoài cổ tay. Cân lại sau khi lắp mẫu.

## Mở file

| File | Nội dung |
|---|---|
| [Fin-Ray-UR3e-Mo.step](Fin-Ray-UR3e-Mo.step) | Cụm mở −22°, bốn ngón ở biên dạng chế tạo. STEP nhiều chi tiết, có tên và màu. |
| [Fin-Ray-UR3e-Dong.step](Fin-Ray-UR3e-Dong.step) | Cụm đóng khô tới +21°, còn khoảng 6,57 mm giữa hai mũi hàng hẹp. |
| [Fin-Ray-UR3e-Het-hanh-trinh-co-cau.step](Fin-Ray-UR3e-Het-hanh-trinh-co-cau.step) | Bộ truyền ở +24°. Tư thế này chỉ thể hiện phần cứng vì khi có mẫu, TPU cần biến dạng theo tiếp xúc. |
| [Ngón hàng hẹp](Chi-tiet/Ngon-Hang-hep.stl) và [ngón hàng rộng](Chi-tiet/Ngon-Hang-rong.stl) | In **hai chiếc mỗi loại**. Đã bố trí mặt phẳng đặt bàn in. Hai bên đối xứng khi xoay ngón qua bề rộng. |
| [Gá hàng hẹp](Chi-tiet/Ga-Hang-hep.stl) và [gá hàng rộng](Chi-tiet/Ga-Hang-rong.stl) | In mỗi loại hai chiếc bằng PA-CF. Có STEP và STL riêng. |
| [BOM và khối lượng](Khoi-luong-BOM.csv) · [Hành trình](Hanh-trinh-vit-me.csv) · [Kết quả kiểm tra](Kiem-tra-CAD.json) | Khối lượng từng chi tiết, hành trình lấy mẫu mỗi 0,5° và số liệu kiểm tra hình học. |
| [Hình lắp trên UR3e](CAD-Fin-Ray-lap-UR3e.png) | Dựng từ solid của cụm và lưới hiển thị các khớp cổ tay UR3e. Mô hình cổ tay chỉ dùng để minh họa. |

Thư mục **Chi-tiet** có STEP của các chi tiết gia công chính. Mở cụm STEP bằng SolidWorks, Fusion hoặc FreeCAD. Khi nhập, giữ đơn vị **mm** và chọn nhập dạng cụm lắp/nhiều solid. Trục Z đo từ mặt bích robot về phía ngón. Hai trục hàm cách **160 mm**, cách mặt bích **120 mm** theo Z. Tâm hai hàng ngón cách nhau **80 mm**.

## Mặt bích và phần in

- Adapter nhôm 6061 theo **ISO 9409‑1‑50‑4‑M6**, bốn lỗ Ø6,6 trên vòng chia Ø50, gờ định tâm Ø31,44 nhô 2 mm và chốt định hướng Ø6 ở bán kính 25 mm. Adapter dày 6 mm tại vòng bu lông. Bốn vít **M6×12 ISO 4762 cấp 8.8** nhô danh nghĩa **6 mm** vào mặt bích, thấp hơn giới hạn 8 mm. Tài liệu UR ghi lực siết 8 N·m. Lắp adapter lên robot trước khi bắt phần khung để còn đưa khóa lục giác thẳng vào đầu vít. Chọn dung sai chốt và đo thử gờ định tâm trên mặt bích thật. [Bản vẽ và lực siết của Universal Robots](https://www.universal-robots.com/articles/ur/application-installation/end-effector-mounting-on-tool-output-flange/)
- Ngón TPU 95A dài tự do **110 mm**, rộng **32 mm**. Hàng hẹp đi vào thêm **4 mm mỗi bên**, xoay thêm **3°** và cong mũi thêm **12 mm** trên đoạn cuối 50 mm. Thành lưng hàng hẹp tăng **0,8 mm ở vùng giữa rồi vuốt về hai đầu**. Đây là kích thước in thử. Hệ số cứng ×1,8 trong mô phỏng cần kiểm chứng bằng phép uốn mẫu in. Hàng hẹp ở phía **Y âm**, đối diện động cơ.
- Gá PA-CF kẹp chân ngón bằng **hai vít M3 xuyên và đai ốc hãm**. Kiểm tra co ngót mối lắp và doa lỗ theo kích thước thực. Lắp chốt ngang giữa mỗi gá và trục hàm theo dấu định vị góc. Giữ hai chốt góc hàng hẹp đúng +3° so với hàng rộng. Má khung, con trượt, tay đòn và thanh truyền dùng nhôm, với bạc kim loại và chốt giữ cơ khí. Trục hàm 7075 hình ống **Ø10/Ø6 × 118 mm** và thanh dẫn bằng thép **Ø6/Ø4 × 81 mm** đã được tính theo tiết diện rỗng, nên cân lại nếu đổi sang trục đặc.

## Bộ truyền và giới hạn hành trình

| Thông số | Giá trị CAD |
|---|---:|
| Chốt tay đòn ở vị trí 0°, tính từ tâm trục hàm | Vào 28 mm, xuống 20 mm |
| Chiều dài thanh truyền theo tâm chốt Ø5 | 76 mm |
| Bước tiến vít me | TR8×2, **2 mm/vòng** |
| Đai răng | 150-2GT-6, 75 răng, rộng 6 mm |
| Puly và khoảng cách tâm | 20T lỗ Ø4 / 40T lỗ Ø8, 44,54 mm, giảm 2:1 |
| Hành trình từ −22° đến +24° | **37,82 mm**, tương đương 18,91 vòng vít |
| Hành trình chạy khô từ −22° đến +21° | **35,75 mm** |
| Khoảng điều chỉnh giữa hai chặn cơ khí | **42,80 mm** |
| Đoạn ren làm việc trong bố trí | 57 mm, gồm đai ốc 11 mm và biên hai đầu |

- Chọn vỏ bao động cơ **Pololu #4845, 12 V, 101 g**, hai lỗ M3 cách 17 mm, trục D Ø4, dùng lại mã đã khảo sát. Hai vít M3×8 âm đầu xuyên qua tấm gá 4 mm và ăn 4 mm vào motor, trong giới hạn 6 mm của hãng. Chỉnh căng bằng hai rãnh theo hướng dọc đai. Khóa puly trên phần mặt D và chừa chỗ chỉnh độ căng khi làm tấm che. Mô hình puly và đai dùng hình bao, mua cặp biên dạng 2GT tương thích. [Thông số Pololu #4845](https://www.pololu.com/product/4845) · [Đai 150-2GT-06](https://www.york-ind.com/buy-online/timing-belts/2mm-gt2-pitch-metric/?page=2)
- Vít có cổ trơn Ø8 và vai chịu lực phía puly. **Ổ chặn F8-16M 8×16×5**, ổ hướng kính **688 8×16×5** và vòng đỡ dọc chiều mở được bố trí riêng. Lắp ổ từ đầu tự do của vít. Cụm gối có vòng giữ phía dưới và vai tựa theo ổ thực. Hình bao vít và đai ốc dùng để kiểm tra lắp đặt. Đặt gia công cổ trơn, rãnh vòng hãm và vai vít cùng chuẩn, giữ đầu vít dưới tự do. Chốt Ø5 ở con trượt dùng hai đoạn có hãm dọc trục để tránh đi xuyên qua vít me. [Thông số ổ chặn F8-16M](https://www.ezo-brg.co.jp/english/product/spec.php?eid=02422&unit=mm)
- Lấy tải dọc vít sàng lọc **400 N** từ phân tích vòng trước. Với hiệu suất vít giả định 25–40%, mô-men tính từ 0,32 đến 0,51 N·m tại vít. Qua puly 2:1 và hiệu suất đai giả định 90%, yêu cầu khoảng **0,18–0,28 N·m tại motor**. Giới hạn mô-men liên tục của hộp số #4845 hãng công bố khoảng 0,39 N·m. Xác định giới hạn dòng, thời gian đóng và khả năng giữ sau khi ngắt điện bằng thử nghiệm thực. Hai vị trí làm việc dùng công tắc hành trình hoặc encoder, với chặn cơ đặt sau mốc làm việc. Thử đóng bằng tay trước khi chạy động cơ. [Giới hạn hộp số Pololu](https://www.pololu.com/product/4845)
- Khi chạy thử **không có mẫu**, lắp hai đệm chặn khoảng **4,57 mm** theo file [đệm chặn](Chi-tiet/Dem-chan-dong-thu-khong-tai.step) hoặc chỉnh vòng chặn để dừng ở +21°. Khi thử có mẫu, dùng giới hạn lực đã hiệu chuẩn, với +24° là giới hạn hành trình. Hai mũi hàng hẹp chồng hình học khoảng 276 mm³ nếu ép tới +24° mà vẫn giữ hình dạng TPU chưa biến dạng.

## Kiểm tra trước khi gắn robot

1. Hai STEP cụm đầy đủ đã được nhập lại, mỗi file có **98 solid hợp lệ**. STL ngón và gá đã kiểm tra cạnh kín. Phần cứng đã kiểm tra không chồng khối tại 13 góc lấy mẫu. Kiểm tra lại khi lắp do dung sai, sai lệch trục và dây thật chưa có trong CAD.
2. Cân gripper gồm adapter, gá, chốt, che đai và phần dây mà cổ tay mang. Tổng dự kiến với mẫu 1,5 kg là **2,285 kg**. Với trọng tâm vật gắp giả định (8, 20, 200) mm, độ lệch trọng tâm tổng từ mặt bích khoảng **164 mm**. Dùng khối lượng và trọng tâm đo thực tế để đối chiếu đường cong tải UR3e và nhập vào PolyScope. [Tài liệu tải và trọng tâm UR3e](https://www.universal-robots.com/manuals/EN/HTML/SW5_25_1/Content/prod-usr-man/complianceUR3e/H_g5_sections/mechanical_interface_g5/maximum_payload_en_3e.htm)
3. Kiểm tra mũi ngón không vướng thành khay. Trên đồ gá, giữ **25 N tổng tải đứng trong 30 giây**, độ trượt tối đa 3 mm, và xác nhận cả hai hàng đang đỡ mẫu. Sau đó mới chuyển sang nâng thấp trên robot với khay hứng. [Kết quả mô phỏng và cách chọn mẫu](https://github.com/nguyenbaquan079-spec/ur3e-soft-gripper/blob/1a1db03e11a06f9921bc05faf354ac65d171c405/Gripper-UR3e/Phan-tich-Fin-Ray/Thu-lai-mau-hep-va-lech.md)

Bản này dùng để chế mẫu. Độ cứng của ngón in, tuổi thọ của các chốt, độ tự hãm và khả năng giữ mẫu thật cần xác nhận bằng thử nghiệm.
