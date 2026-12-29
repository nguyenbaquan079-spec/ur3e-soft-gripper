# Bối cảnh dự án UR3e gắp gà

Tài liệu bàn giao bối cảnh để tiếp tục dự án trong các cuộc trò chuyện sau. Khi có số đo hoặc kết quả mới, cập nhật tại đây và ghi rõ nguồn dữ liệu, phiên bản CAD và điều kiện thử.

## Đề tài và mục tiêu

- **Người thực hiện** · Nguyễn Bá Quân, Trường Đại học Công nghệ (UET), ĐHQGHN.
- **Bài toán** · Dùng tay máy UR3e 6 bậc tự do có sẵn và gripper mềm tự thiết kế để nhận diện, tiếp cận và gắp gà nguyên con đã làm sạch hoặc vật mẫu mềm mô phỏng. Bề mặt ướt và thân biến dạng làm tăng nguy cơ trượt, xoay hoặc dập khi kẹp.
- **Kiến trúc theo đề cương** · Camera RGB-D → phân đoạn và ước lượng vị trí/hướng gắp 3D → biểu diễn trạng thái → chính sách học tăng cường (RL) → lệnh điều khiển/động học ngược (IK). Huấn luyện trên mô phỏng vật thể biến dạng rồi chuyển sang robot thật. Vị trí camera, trình mô phỏng và thuật toán RL còn mở. Tính tải CAD hiện giả định camera đặt cố định ngoài cổ tay.
- **Chỉ số đánh giá** · Tỷ lệ gắp thành công, thời gian một chu kỳ, độ biến dạng và tình trạng trượt/rơi ở nhiều kích thước và tư thế mẫu. So sánh mô phỏng với thử nghiệm thực tế.
- **Đề cương nguồn** · [Đề cương NCKH UR3e và gripper gắp gà](docs/De_cuong_NCKH_Robot_UR3e_Gripper_Gap_Ga.pdf).

## Lộ trình trong đề cương

| Bước | Tuần dự kiến | Đầu ra |
|---|---|---|
| 1. Cơ khí và động học | 1–3 | Thiết kế và nguyên mẫu gripper, URDF tích hợp, khảo sát động học và không gian làm việc |
| 2. Thị giác | 4–6 | Module phân đoạn RGB-D và trả vị trí 3D, hướng vùng gắp |
| 3. Mô phỏng và RL | 7–10 | Môi trường vật thể biến dạng, hàm thưởng, chính sách đã huấn luyện và kết quả mô phỏng |
| 4. Tích hợp | 11–13 | Lắp cơ khí, điều khiển kẹp và kết nối camera, chuyển từ mô phỏng sang UR3e |
| 5. Thử nghiệm | 14–16 | Số liệu thực nghiệm, video demo và báo cáo |

**Đang ở Bước 1, đã có CAD sơ bộ cập nhật cho motor Pololu #4845 và sơ đồ điện nguyên mẫu.** Đã kiểm tra điều khiển UR3e thật với cổ tay để trống. Các đầu ra còn lại của Bước 1 gồm chế tạo gripper, tích hợp URDF và khảo sát không gian làm việc. Các bước thị giác, mô phỏng và RL là kế hoạch theo đề cương.

## Thử điều khiển UR3e từ Ubuntu

- **Ngày 29/12/2026** · Laptop nối trực tiếp với tủ UR3e qua Ethernet. Thiết lập dùng Ubuntu 22.04, ROS 2 Humble, `ur_robot_driver` 2.17.0, PolyScope 5.23.0 và External Control URCap 1.0.5. Driver xác nhận hiệu chuẩn riêng của robot và nhận trạng thái khớp qua RTDE.
- **Thử quỹ đạo khớp** · Với cổ tay để trống, gửi mục tiêu `FollowJointTrajectory` thay đổi `wrist_3_joint` thêm 2° so với góc đo lúc gửi. Góc đích của năm khớp còn lại giữ theo tư thế hiện tại. ROS 2 báo `SUCCEEDED` và `error_code: 0`.
- **Thử điều khiển bằng RViz** · Kéo tay nắm tại đầu tay máy trong RViz, MoveIt Servo chuyển thao tác kéo thành lệnh vận tốc gửi qua `forward_position_controller`. Sau khi chỉnh tư thế trên PolyScope để tránh điểm kỳ dị, người vận hành xác nhận tay máy thật chuyển động theo thao tác kéo. Một lần kéo ghi được **15,2 mm** độ dịch chuyển của TCP tại lúc thả chuột. Log cũng ghi nhận Servo giảm tốc khi tiến gần điểm kỳ dị.
- **Thử lập và chạy quỹ đạo MoveIt** · Đặt tư thế đích trong bảng MotionPlanning của RViz, lập quỹ đạo rồi bấm **Execute**. MoveIt gửi quỹ đạo đến `scaled_joint_trajectory_controller` và ghi nhận `Execution completed: SUCCEEDED` trong hai lượt thử được lưu log. Người vận hành xác nhận mô hình RViz cập nhật theo chuyển động của UR3e thật khi thực thi.
- **Cấu hình thử** · Giới hạn mục tiêu tịnh tiến 80 mm, góc quay 10° trên mỗi lần kéo và vận tốc tịnh tiến lệnh 15 mm/s. Phép thử sử dụng tay máy trống tải, với tệp hiệu chuẩn trích trực tiếp từ robot. Nguồn ghi nhận gồm log ROS 2, ảnh Terminal và quan sát trên robot thật.
- **Cách chạy** · [Script khởi động](ros2/start_ur3e_rviz.sh) mở driver và RViz, chờ người vận hành chạy External Control trên PolyScope rồi kích hoạt bộ điều khiển. Chế độ mặc định `servo` điều khiển liên tục trong khi kéo tay nắm. Chế độ `moveit` dùng `scaled_joint_trajectory_controller` để đặt tư thế đích, xem quỹ đạo bằng **Plan** rồi thực thi bằng **Execute**. [Launch RViz](ros2/ur3e_rviz.launch.py) có các tham số `launch_servo` và `mock_hardware` để chạy phiên mô phỏng riêng.

## CAD gripper hiện tại

### Phương án Fin Ray đang đánh giá

- Phương án thử dùng hai hàm quay, bốn ngón TPU và một vít me, với một gá chỉnh góc cho hàng ngón phía thân hẹp. [STEP từng ngón](Gripper-UR3e/Fin-Ray-cong/Ngon-Fin-Ray-cong-110mm.step) · [Mô phỏng vòng đầu](Gripper-UR3e/Phan-tich-Fin-Ray/Kiem-tra-kha-thi-Fin-Ray.md)
- Với mẫu 1,5 kg có hai tiết diện ngang 110/150 hoặc 120/150 mm, lệch ngang 8 mm và dọc 20 mm, lưới mịn cho **27,9 và 31,7 N** theo mô hình không tính ma sát. Hai ngón hàng hẹp dùng gá vào 4 mm, cong mũi thêm 12 mm và gia cường sống lưng, góc đóng thử 27° so với 24° ở hàng rộng. Ca hẹp 90 và 100 mm giảm còn **19,0 và 23,9 N**. Cần thử kéo 25 N trên mẫu ướt trước khi chốt CAD cụm Fin Ray. [Báo cáo, dữ liệu và thông số cơ cấu đề xuất](Gripper-UR3e/Phan-tich-Fin-Ray/Thu-lai-mau-hep-va-lech.md)
- Đã dựng CAD cụm chế thử Fin Ray. Toàn cụm ước tính **785,5 g**, đã gồm 34 g dự phòng. TR8×2 có **37,82 mm** hành trình làm việc, giới hạn chạy khô **35,75 mm**. Mặt bích ISO 9409-1-50-4-M6 có gờ định tâm và chốt định hướng. Tình trạng hiện tại là CAD đã kiểm tra giao thoa phần cứng, cần cân và thử lực trên mẫu chế tạo. [STEP, STL, BOM và hướng dẫn chế thử](Gripper-UR3e/CAD-Fin-Ray-V1/HUONG-DAN.md)

### Bản hàm trượt Pololu

- Hai hàm trượt đối xứng, **55 mm hành trình mỗi bên**, khe giữa hai mặt đệm **100–210 mm**. Một động cơ đặt gần tâm mặt bích, truyền đai tới vít me hai chiều ren trái/phải. Chừa thể tích cảm biến lực trên mỗi hàm.
- **Motor Pololu #4845** · DC giảm tốc 12 V, có encoder, Ø25 × 67 mm, 101 g và trục D Ø4 mm. CAD có gá nhôm với hai lỗ M3 cách nhau 17 mm và hai rãnh chỉnh căng đai. Puly motor lỗ Ø4 mm, puly vít me lỗ Ø6 mm. Hai puly 2GT 20 răng dùng đai 112-2GT-06 theo bố trí danh nghĩa, với bích puly Ø15 mm. [Bản vẽ Pololu](https://www.pololu.com/file/0J1634/25d-metal-gearmotor-dimension-diagram.pdf#page=2)
- Adapter nhôm **Ø63 × 8 mm**, giao diện **ISO 9409-1-50-4-M6**, bốn lỗ thông Ø6,6 trên vòng chia Ø50. Dầm ngang 290 × 43 × 5 mm có lỗ giảm khối lượng, hai ống dẫn hướng nhôm anod cứng Ø10 × 1,5 mm cách nhau 26 mm, bàn trượt POM.
- Hai ngón TPU cong có đệm silicone tháo rời rộng **48 mm**. Đoạn đệm nhô vào gần mẫu nhất chỉ cao **10 mm**. Đầu ngón thu ra ngoài ở đoạn cuối, nên phép tính giữ tải hiện chỉ xét ma sát. Cần kiểm tra khoảng hở với khay nếu chỉnh ngón để đỡ dưới thân.
- Gốc tọa độ CAD ở tâm mặt bích, X theo hướng trượt, Z từ mặt bích về phía ngón.
- **Đã kiểm tra** · Nhập lại hai file STEP, xác nhận solid hợp lệ, kiểm tra khe mở theo bước 5 mm và giao thoa giữa chi tiết ở 100, 155 và 210 mm. Hở danh nghĩa 0,5 mm giữa bích puly vít me và ống dẫn hướng, 3,9 mm giữa motor và bàn trượt trái ở khe mở 100 mm.
- **Cần chốt trước khi chế tạo** · Răng và dung sai puly, tải và lực căng đai, đường dây encoder, cảm biến lực, liên kết ngón và chặn hành trình. Cần kiểm tra độ bền, độ võng và khối lượng thật sau khi lắp.

| Tệp | Nội dung |
|---|---|
| [UR3e_Gripper_100mm.step](Gripper-UR3e/UR3e_Gripper_100mm.step) và [UR3e_Gripper_210mm.step](Gripper-UR3e/UR3e_Gripper_210mm.step) | Cụm STEP theo từng tư thế, gồm các solid riêng |
| [Pololu_4845_Motor_Bracket.step](Gripper-UR3e/Pololu_4845_Motor_Bracket.step) và [Motor_pulley_D4.step](Gripper-UR3e/Motor_pulley_D4.step) | Gá motor và puly Ø4 mm tách riêng |
| [dung_gripper.py](Gripper-UR3e/dung_gripper.py) | Nguồn CAD tham số bằng CadQuery |
| [Khoi-luong.csv](Gripper-UR3e/Khoi-luong.csv) | Khối lượng và tọa độ trọng tâm theo chi tiết |
| [Phoi-canh-UR3e.png](Gripper-UR3e/Phoi-canh-UR3e.png) | Hình hai trạng thái mở |
| [Phoi-canh-Gripper-lap-UR3e.png](Gripper-UR3e/Phoi-canh-Gripper-lap-UR3e.png) | Phối cảnh lắp gripper lên mô hình UR3e, khe mở 155 mm, dùng hình bao motor của bản trước |
| [Mo-phong-chuyen-dong-gripper-UR3e.mp4](Gripper-UR3e/Mo-phong-chuyen-dong-gripper-UR3e.mp4) | Video động học của một chu kỳ đóng mở từ 210 xuống 100 mm rồi mở lại |
| [Mo-phong-UR3e-gap-ga-1p5kg.mp4](Gripper-UR3e/Mo-phong-UR3e-gap-ga-1p5kg.mp4) | Video minh họa UR3e hạ cổ tay, kẹp mẫu gà danh nghĩa 1,5 kg ở khe khoảng 150 mm và nâng 115 mm |
| [HUONG-DAN.md](Gripper-UR3e/HUONG-DAN.md) | Hướng dẫn mở, dựng lại và các giới hạn của mô hình |
| [DIEN-GRIPPER.md](Gripper-UR3e/DIEN-GRIPPER.md) và [sơ đồ đấu nối](Gripper-UR3e/So-do-dau-noi-UR3e-Gripper.png) | Danh sách linh kiện, nguồn 12 V, cách ly I/O UR3e và bảng nối chân |

## Tải trọng và trọng tâm

| Trường hợp | Giá trị | Căn cứ |
|---|---:|---|
| Giới hạn tải danh định của UR3e | 3,00 kg | Tổng cụm trên cổ tay và vật gắp, có điều kiện về độ lệch trọng tâm |
| Mục tiêu khối lượng gripper | ≤ 0,80 kg | Ràng buộc thiết kế |
| Khối lượng gripper theo CAD | 0,78076 kg | Bản Pololu #4845 gồm 70 g dự phòng dây và chi tiết lắp, còn khoảng 19 g đến mục tiêu |
| Trường hợp dùng để dựng CAD | 1,80 kg mẫu → 2,58076 kg tổng | Khối lượng mẫu do người dùng chọn cho bản sơ bộ |
| Trường hợp đang đánh giá | 1,50 kg mẫu → 2,28076 kg tổng | Khối lượng sau làm sạch là giả định của phép ước tính kích thước |

Với mẫu 1,80 kg và trọng tâm mẫu giả định ở X = 40 mm, Y = 0 mm, Z = 140 mm, trọng tâm chung theo CSV cách tâm mặt bích khoảng **112 mm**. Mục tiêu thiết kế tạm dùng **≤ 120 mm**. Biểu đồ UR3e giữ tải danh định 3 kg đến khoảng 133 mm rồi giảm. Cần cân và xác nhận trọng tâm thực của kẹp rỗng, kẹp mang vật và các phụ kiện trên cổ tay. [Tài liệu tải và trọng tâm UR3e](https://www.universal-robots.com/manuals/EN/HTML/SW5_25_1/Content/prod-usr-man/complianceUR3e/H_g5_sections/mechanical_interface_g5/maximum_payload_en_3e.htm) · [Đường cong tải](https://www.universal-robots.com/manuals/EN/PDF/SW5_25_1/user-manual-UR3e-PDF_online/710-943-00_UR3e_User_Manual_en_Global.pdf#page=94)

Nguồn motor 12 V, driver cầu H và bộ điều khiển gripper đặt ngoài tay máy. UR3e gửi lệnh đóng/mở và chờ báo kẹp đủ trước khi nâng. Bộ điều khiển gripper quản lý encoder, cảm biến lực và giới hạn dòng.

Thiết kế điện chọn DRV8874 Pololu #4035, Arduino Nano Every, hai FUTEK LLB130 mã FSH04856 và hai SparkFun HX711. Cách ly quang ba tín hiệu DO0 OPEN, DO1 CLOSE và DI0 GRIP_OK. Gá truyền lực, cảm biến thực và công tắc hành trình cần đưa vào CAD trước khi lắp và cân lại.

## Ước tính cho mẫu 1,5 kg

**Bề ngang khi tiếp cận.** Tạm lấy **150 mm danh nghĩa**, dải kiểm tra **120–170 mm**, với gà đã làm sạch nằm trên khay và cánh gập. Đây là giả định kỹ thuật, chưa có số đo trực tiếp cho gà Việt Nam trong tư thế đó. Nếu mẫu rộng 170 mm và căn giữa, khe mở 210 mm còn khoảng **20 mm mỗi bên**. Bề ngang cần đo là khoảng cách lớn nhất hai đầu ngón phải đi qua, tính cả phần cánh/đùi nếu chúng nằm trên đường hạ ngón.

**Bề ngang tại điểm kẹp.** Dùng **90 mm** làm trường hợp kiểm tra khe đóng. Ngón hiện chỉ đóng đến 100 mm, nên có thể hết hành trình trước khi ép được một thân rộng 90 mm. Nguồn tham chiếu trên gà Sanhuang khối lượng trung bình 1,78 kg cho bề ngang bụng trung bình 87,2 mm, dải 60,2–117,4 mm. Số liệu đó đo qua bụng của giống trong nghiên cứu. [Nghiên cứu đo 3D thân gà, Hình 6 và Bảng 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC11652860/)

**Khả năng giữ bằng ma sát.** Với hai hàm kẹp ngang, mẫu 1,50 kg, gia tốc nâng giả định 1 m/s² và hệ số dự phòng 1,5, lực giữ dọc yêu cầu là khoảng **24,3 N**. Theo mô hình đối xứng, lực ép mỗi hàm là `1,5 × m × (g + a) / (2 × μ)`. Với μ = 0,20 / 0,30 / 0,40, lực ép tương ứng khoảng **61 / 41 / 30 N mỗi hàm**. Các hệ số ma sát là giả định để phân tích độ nhạy. Chưa đo lực ép thực, tải tại thời điểm trượt hoặc mức biến dạng chấp nhận được của mẫu ướt. [Cách tính tải khi kẹp bằng ma sát](https://assets.robotiq.com/website-assets/support_documents/document/2F-85_2F-140_UR_PDF_20210623.pdf#page=124)

**Video chu kỳ gắp.** Quỹ đạo minh họa dùng động học ngược với hướng cổ tay cố định khi hạ và nâng. Vật mẫu hình gà di chuyển cùng gripper sau pha khép hàm theo quy tắc dựng hình. Khối lượng 1,5 kg là nhãn danh nghĩa của tình huống minh họa. Lực kẹp, biến dạng, ma sát và khả năng rơi cần được kiểm chứng bằng mô phỏng vật lý hoặc thực nghiệm.

## Việc cần làm tiếp trong Bước 1

1. Đo mẫu 1,5 kg trên khay ở tư thế sẽ gắp. Ghi bề ngang lớn nhất theo đường tiếp cận, bề ngang tại cao độ kẹp, chiều cao vùng kẹp so với đáy khay và khe hở cho đầu ngón. Ảnh từ trên và từ cạnh kèm thước sẽ giúp chốt biên dạng.
2. Dùng mốc 150 mm để kiểm tra đường tiếp cận và 90 mm để rà khe đóng. Dựa vào số đo mẫu để chốt có cần giảm khe đóng và chỉnh cong ngón xuống thấp hơn để đỡ thân. Theo dõi lại khối lượng khi đổi thiết kế.
3. Thử trên đồ gá có khay đỡ. Ghi lực ép, lực kéo dọc lúc bắt đầu trượt, độ biến dạng và tư thế mẫu. Mốc sàng lọc sơ bộ là chịu **tổng lực kéo xuống khoảng 25 N** mà chưa trượt trong điều kiện giả định trên. Dùng kết quả đo để chọn lực kẹp và bộ truyền.
4. Chốt linh kiện và liên kết cơ khí, cân cụm hoàn chỉnh, đo trọng tâm, kiểm tra lắp mặt bích và cấu hình tải trên UR3e. Sau đó tiếp tục URDF và kiểm tra không gian làm việc. [Bản vẽ và hướng dẫn lắp mặt bích UR3e](https://www.universal-robots.com/manuals/EN/PDF/SW5_25_1/user-manual-UR3e-PDF_online/710-943-00_UR3e_User_Manual_en_Global.pdf#page=95)
