# Điện và điều khiển gripper Pololu #4845

[Sơ đồ đấu nối UR3e và gripper](So-do-dau-noi-UR3e-Gripper.png). Thiết kế nguyên mẫu sử dụng I/O số 24 V đa dụng trong tủ UR3e, giao tiếp quang với Arduino 5 V. Nguồn motor 12 V, driver, Arduino và các mạch giao tiếp đặt trong hộp ngoài cổ tay. Hai cảm biến lực và dây dẫn theo gripper.

## Linh kiện đã chọn

| SL | Linh kiện | Lý do chọn |
|---:|---|---|
| 1 | Pololu DRV8874 Carrier **#4035** | Cầu H hai chiều, đầu vào 12 V, dòng liên tục công bố 2,1 A, có chân giới hạn và đo dòng. [Tài liệu Pololu](https://www.pololu.com/product/4035) |
| 1 | **Arduino Nano Every ABX00028** | GPIO 5 V cho encoder, điều khiển PWM, đọc hai HX711. Cấp VIN từ 12 V theo giới hạn 7–21 V. [Pinout Arduino](https://docs.arduino.cc/resources/pinouts/ABX00028-full-pinout.pdf) |
| 2 | **FUTEK LLB130 FSH04856**, 25 lbf ≈ 111 N/cái | Cảm biến nén cầu điện trở, Ø9,5 × 3,3 mm. Một cảm biến mỗi hàm, có dải trên mức lực ép ước tính 30–61 N/hàm. FUTEK ghi FSH04856 là mã thay thế hiện hành cho FSH03879. [Mã thay thế FUTEK](https://www.futek.com/store/load-cells/load-button/subminiature-load-button-llb130/fsh03879) · [Thông số và dây cảm biến](https://media.futek.com/content/futek/files/pdf/productdrawings/llb130.pdf#page=3) |
| 2 | **SparkFun SEN-13879 HX711** | Một mạch đọc cầu riêng cho mỗi cảm biến, dùng kênh A. VCC và VDD nối 5 V. [Hướng dẫn SparkFun](https://learn.sparkfun.com/tutorials/load-cell-amplifier-hx711-breakout-hookup-guide/all?print=1) |
| 2 + 1 | **Vishay VO617A-3** ×2, **Panasonic AQY212EH** ×1 | Cách ly hai lệnh UR3e và tín hiệu phản hồi GRIP_OK. [VO617A](https://www.vishay.com/docs/83430/vo617a.pdf) · [AQY212EH](https://industry.panasonic.com/ap/en/products/control/relay/photomos/number/aqy212eh) |
| 2 | Công tắc hành trình **Omron D2F-01L** | Chọn tiếp điểm COM–NC làm mốc mở và giới hạn đóng. [Bản vẽ và chân công tắc Omron](https://omronfs.omron.com/en_US/ecb/products/pdf/en-d2f.pdf) |
| 1 | Nguồn DC có vỏ **12 V, 3 A** | Ví dụ Mean Well GST36A12-P1J, kèm cầu chì DC nhánh 2 A chậm cho bản thử giới hạn dòng. Chọn cầu chì và dây phù hợp điều kiện lắp thực tế. [Thông số bộ nguồn Mean Well](https://www.meanwell.com.tw/Upload/PDF/catalog_Industrial.pdf#page=61) |

## Nguồn và dây điều khiển cục bộ

- Từ nguồn 12 V, qua cầu chì DC, chia sang **VIN của DRV8874** và **VIN của Nano Every**. Nối âm nguồn vào **GND_G** chung của driver, Nano, hai HX711 và encoder. Đặt tụ khối 470 µF/35 V sát VIN–GND driver, đúng cực, và giữ dây cấp nguồn ngắn. Kiểm tra điện áp đỉnh tại VIN khi đảo chiều/phanh trên bàn thử.
- **DRV8874:** PMODE → GND_G để chọn PH/EN; Nano D5 → EN/IN1 (PWM), D6 → PH/IN2, D9 → SLEEP, D8 ← FAULT (kéo lên 5 V bằng 10 kΩ), A0 ← CS. Điện trở **5,1 kΩ** từ VREF xuống GND_G phối hợp điện trở có sẵn trên mạch đặt ngưỡng dòng khoảng **1,49 A danh nghĩa** khi SLEEP ở 5 V. Bộ điều khiển đọc CS để giám sát dòng. Đo ngưỡng thực và kiểm tra hành vi FAULT lúc giới hạn dòng trước khi chốt firmware. [Chân và chế độ giới hạn dòng của #4035](https://www.pololu.com/product/4035)
- **Pololu #4845:** OUT1 → đỏ motor, OUT2 → đen motor. Encoder xanh dương → 5 V, xanh lá → GND_G, vàng A → D2, trắng B → D3. Xác minh chiều thực của motor khi chạy nhích ở tốc độ thấp. [Màu dây Pololu #4845](https://www.pololu.com/product/4845)
- **HX711 trái:** DAT → D10, CLK ← D11. **HX711 phải:** DAT → A1, CLK ← A2, dùng A1/A2 như GPIO. Với mỗi FUTEK, đỏ E+ → RED, đen E− → BLK, xanh lá S+ → GRN, trắng S− → WHT. VCC và VDD → 5 V, GND → GND_G. Bố trí dây motor xa dây cầu đo. Xử lý dây shield theo bố trí gá và đầu đo khi kiểm tra nhiễu.
- **Hành trình:** A3 nhận công tắc mở, A4 nhận công tắc đóng. Mỗi chân kéo lên 5 V bằng 3,3 kΩ, COM → GND_G, NC → chân đọc. Mức cao xảy ra khi công tắc tác động hoặc mất đường dây. Dùng công tắc mở để lấy mốc encoder khi khởi động có kiểm soát.

## Tín hiệu UR3e qua cách ly quang

Chọn các chân standard I/O còn trống. Sơ đồ dùng **DO0, DO1, DI0** của tủ điều khiển và hai cọc nguồn I/O **24V_UR, 0V_UR** cùng tủ. Hai miền **0V_UR** và **GND_G** được tách qua phần tử quang. Dùng nguồn 12 V ngoài cho gripper. [Ví dụ đấu dây I/O đa dụng của Universal Robots](https://www.universal-robots.com/articles/ur/interface-communication/connecting-internal-inputs-and-outputs-io-on-the-robots-controller/)

| Tín hiệu | Đấu ở phía UR3e | Đấu ở phía Arduino |
|---|---|---|
| OPEN | DO0 → 4,3 kΩ/0,5 W → chân 1 U1, chân 2 → 0V_UR | U1 chân 4 → D4, kéo lên 5 V bằng 10 kΩ. Chân 3 → GND_G |
| CLOSE | DO1 → 4,3 kΩ/0,5 W → chân 1 U2, chân 2 → 0V_UR | U2 chân 4 → D7, kéo lên 5 V bằng 10 kΩ. Chân 3 → GND_G |
| GRIP_OK | 24V_UR → chân 3 U3, chân 4 U3 → DI0 | D12 → 560 Ω → chân 1 U3, chân 2 → GND_G. Kéo D12 xuống bằng 100 kΩ để giữ tắt khi reset |

U1/U2 là VO617A-3. Đặt 1N4148 song song ngược LED mỗi ngõ vào, cathode ở chân 1, anode ở chân 2. Arduino đọc D4/D7 mức thấp khi UR bật DO tương ứng. U3 là PhotoMOS AQY212EH thường hở, sẽ đưa 24 V phía UR sang DI0 khi Arduino báo kẹp đủ.

| DO0 OPEN | DO1 CLOSE | Hành vi firmware dự kiến |
|---:|---:|---|
| 0 | 0 | Dừng điều khiển motor, hạ GRIP_OK |
| 1 | 0 | Mở đến công tắc hành trình, hạ GRIP_OK |
| 0 | 1 | Khép chậm và kiểm soát lực. Giữ lệnh CLOSE trong khi nâng |
| 1 | 1 | Dừng, hạ GRIP_OK và ghi lỗi lệnh |

## Xác nhận kẹp và thử trên bàn

Hiệu chuẩn từng cảm biến theo lực nén thực sau khi lắp ngón. Đỡ vòng ngoài theo bản vẽ FUTEK, cho lực đi qua nút giữa. Đường dẫn hướng của ngón cần chịu tải dọc và mô-men, còn nút đo nhận lực nén theo phương đóng hàm. Cụm gá truyền lực và công tắc hành trình sẽ cần cập nhật vào CAD. Dải đo 111 N là giới hạn cảm biến. Ngưỡng lực kẹp phải lấy từ thử nghiệm giữ và biến dạng của mẫu.

Arduino chỉ bật GRIP_OK khi cả hai kênh lực ổn định trong dải đã hiệu chuẩn, độ mở encoder phù hợp, và trạng thái driver/cảm biến còn hợp lệ. Nếu lực tụt, vượt ngưỡng, dữ liệu bị mất hoặc chạm giới hạn đóng trước khi đủ lực, hạ GRIP_OK. PolyScope kiểm tra DI0 đã về thấp trước chu kỳ, ra lệnh CLOSE, chờ DI0 cao với timeout và tiếp tục kiểm tra DI0 trong pha nâng để xử lý mất xác nhận.

Đây là I/O xác nhận quá trình cho nguyên mẫu. Mạch dừng an toàn, xử lý mất điện và chống rơi cần được tích hợp theo đánh giá rủi ro của trạm. Thử nguồn, từng tín hiệu và chiều quay trên bàn trước khi nối vào chương trình chuyển động. Tài liệu này chưa kèm firmware hoặc kết quả thử điện phần cứng.
