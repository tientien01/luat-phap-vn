# Faithfulness judge calibration (plan A3, SPEC §11.4)

Answers left out of the draw (prompt not rebuilt): 30; by group {'A': 9, 'B': 8, 'C': 12, 'D': 1}; by reason {'N chunks hold': 30}.

Grade each answer: is every claim supported by its context? Replace `yes/no` after `human: faithful` with `yes` or `no`. The judge's verdicts are in `eval/data/judge-calibration-judge.jsonl`; read them only after grading. Then run `uv run python eval/judge.py --agreement`.

## 1. B1-test-20261208T012350Z / A010 (group A)

- as_of: 2026-12-02

### Question

Người đi xe mô tô không nhường đường cho xe ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ bị phạt bao nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (46/2016/NĐ-CP)
c) Không giữ khoảng cách an toàn để xảy ra va chạm với xe chạy liền trước hoặc không giữ khoảng cách theo quy định của biển báo hiệu “Cự ly tối thiểu giữa
hai xe”;
d) Chuyển hướng không nhường quyền đi trước cho: Người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
đ) Chuyển hướng không nhường đường cho: Các xe đi ngược chiều; người đi bộ, xe lăn của người khuyết tật đang qua đường tại nơi không có vạch kẻ đường cho người đi bộ;
e) Lùi xe mô tô ba bánh không quan sát hoặc không có tín hiệu báo trước;
g) Sử dụng đèn chiếu xa khi tránh xe đi ngược chiều;
h) Chở người ngồi trên xe sử dụng ô (dù);
i) Không tuân thủ các quy định về nhường đường tại nơi đường giao nhau, trừ các hành vi vi phạm quy định tại các Điểm d Khoản 2, Điểm b Khoản 3 Điều này.
2. Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Chuyển làn đường không đúng nơi được phép hoặc không có tín hiệu báo trước;
b) Điều khiển xe chạy dàn hàng ngang từ 3 (ba) xe trở lên;
c) Không sử dụng đèn chiếu sáng trong thời gian từ 19 giờ ngày hôm trước đến 05 giờ ngày hôm sau hoặc khi sương mù, thời tiết xấu hạn chế tầm nhìn;
d) Không nhường đường cho xe xin vượt khi có đủ điều kiện an toàn; không nhường đường cho xe đi trên đường ưu tiên, đường chính từ bất kỳ hướng nào tới tại nơi đường giao nhau;
đ) Tránh xe không đúng quy định; không nhường đường cho xe đi ngược chiều theo quy định tại nơi đường hẹp, đường dốc, nơi có chướng ngại vật;
e) Bấm còi trong thời gian từ 22 giờ ngày hôm trước đến 05 giờ ngày hôm sau, sử dụng đèn chiếu xa trong đô thị, khu đông dân cư, trừ các xe ưu tiên đang đi làm nhiệm vụ theo quy định;

[2] (168/2024/NĐ-CP)
b) Đi vào khu vực cấm, đường có biển báo hiệu có nội dung cấm đi vào đối với loại phương tiện đang điều khiển, trừ các hành vi vi phạm quy định tại điểm a, điểm b khoản 7 Điều này và các trường hợp xe ưu tiên đang đi làm nhiệm vụ khẩn cấp theo quy định;
c) Không giảm tốc độ (hoặc dừng lại) và nhường đường khi điều khiển xe đi từ đường không ưu tiên ra đường ưu tiên, từ đường nhánh ra đường chính;
d) Không giảm tốc độ và nhường đường cho xe đi đến từ bên phải tại nơi đường giao nhau không có báo hiệu đi theo vòng xuyến; không giảm tốc độ và nhường đường cho xe đi đến từ bên trái tại nơi đường giao nhau có báo hiệu đi theo vòng xuyến.
7. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Đi ngược chiều của đường một chiều, đi ngược chiều trên đường có biển “Cấm đi ngược chiều”, trừ hành vi vi phạm quy định tại điểm b khoản này và các trường hợp xe ưu tiên đang đi làm nhiệm vụ khẩn cấp theo quy định; điều khiển xe đi trên vỉa hè, trừ trường hợp điều khiển xe đi qua vỉa hè để vào nhà, cơ quan;
b) Điều khiển xe đi vào đường cao tốc, trừ xe phục vụ việc quản lý, bảo trì đường cao tốc;
c) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;
d) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
đ) Không nhường đường hoặc gây cản trở xe được quyền ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ.
8. Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe chạy quá tốc độ quy định trên 20 km/h;
b) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu hoặc vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở.
9. Phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:

[3] (168/2024/NĐ-CP)
l) Xe được quyền ưu tiên lắp đặt, sử dụng thiết bị phát tín hiệu ưu tiên không đúng quy định hoặc sử dụng thiết bị phát tín hiệu ưu tiên mà không có giấy phép của cơ quan có thẩm quyền cấp hoặc có giấy phép của cơ quan có thẩm quyền cấp nhưng không còn giá trị sử dụng theo quy định.
4. Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe chạy quá tốc độ quy định từ 10 km/h đến 20 km/h;
b) Dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định;
c) Vượt xe trong những trường hợp không được vượt, vượt xe tại đoạn đường có biển báo hiệu có nội dung cấm vượt đối với loại phương tiện đang điều khiển, trừ các hành vi vi phạm quy định tại điểm đ khoản 3 Điều này;
d) Quay đầu xe trong hầm đường bộ;
đ) Người đang điều khiển xe sử dụng ô (dù), thiết bị âm thanh (trừ thiết bị trợ thính), dùng tay cầm và sử dụng điện thoại hoặc các thiết bị điện tử khác.
5. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe có liên quan trực tiếp đến vụ tai nạn giao thông mà không dừng ngay phương tiện, không giữ nguyên hiện trường, không trợ giúp người bị nạn, trừ hành vi vi phạm quy định tại điểm c khoản 9 Điều này;
b) Chuyển hướng không nhường quyền đi trước cho: người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
c) Chuyển hướng không nhường đường cho: các xe đi ngược chiều; người đi bộ, xe thô sơ đang qua đường tại nơi không có vạch kẻ đường cho người đi bộ.
6. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn nhưng chưa vượt quá 50 miligam/100 mililít máu hoặc chưa vượt quá 0,25 miligam/1 lít khí thở;

[4] (100/2019/NĐ-CP)
b) Chuyển hướng không nhường quyền đi trước cho: Người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
c) Chuyển hướng không nhường đường cho: Các xe đi ngược chiều; người đi bộ, xe lăn của người khuyết tật đang qua đường tại nơi không có vạch kẻ đường cho người đi bộ;
d) Khi dừng xe, đỗ xe không có tín hiệu báo cho người điều khiển phương tiện khác biết;
đ) Khi đỗ xe chiếm một phần đường xe chạy không đặt ngay báo hiệu nguy hiểm theo quy định, trừ hành vi vi phạm quy định tại điểm c khoản 6 Điều này và trường hợp đỗ xe tại vị trí quy định được phép đỗ xe;
e) Không gắn biển báo hiệu ở phía trước xe kéo, phía sau xe được kéo; điều khiển xe kéo rơ moóc không có biển báo hiệu theo quy định;
g) Bấm còi trong đô thị và khu đông dân cư trong thời gian từ 22 giờ ngày hôm trước đến 05 giờ ngày hôm sau, trừ các xe ưu tiên đang đi làm nhiệm vụ theo quy định.
2. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Chuyển làn đường không đúng nơi cho phép hoặc không có tín hiệu báo trước, trừ các hành vi vi phạm quy định tại điểm g khoản 5 Điều này;
b) Điều khiển xe chạy tốc độ thấp hơn các xe khác đi cùng chiều mà không đi về bên phải phần đường xe chạy, trừ trường hợp các xe khác đi cùng chiều chạy quá tốc độ quy định;
c) Chở người trên buồng lái quá số lượng quy định;
d) Không tuân thủ các quy định về nhường đường tại nơi đường bộ giao nhau, trừ các hành vi vi phạm quy định tại điểm m, điểm n khoản 3 Điều này;
đ) Điều khiển xe có liên quan trực tiếp đến vụ tai nạn giao thông mà không dừng lại, không giữ nguyên hiện trường, không tham gia cấp cứu người bị nạn, trừ hành vi vi phạm quy định tại điểm b khoản 8 Điều này;

[5] (100/2019/NĐ-CP)
4. Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Chạy quá tốc độ quy định từ 10 km/h đến 20 km/h;
b) Chạy xe trong hầm đường bộ không sử dụng đèn chiếu sáng;
c) Đi ngược chiều của đường một chiều, đi ngược chiều trên đường có biển “Cấm đi ngược chiều”, trừ các hành vi vi phạm quy định tại điểm a khoản 8 Điều này và các trường hợp xe ưu tiên đang đi làm nhiệm vụ khẩn cấp theo quy định;
d) Không tuân thủ các quy định khi vào hoặc ra đường cao tốc; điều khiển xe chạy ở làn dừng xe khẩn cấp hoặc phần lề đường của đường cao tốc; chuyển làn đường không đúng nơi cho phép hoặc không có tín hiệu báo trước khi chạy trên đường cao tốc; không tuân thủ quy định về khoảng cách an toàn đối với xe chạy liền trước khi chạy trên đường cao tốc;
đ) Không tuân thủ các quy định về dừng xe, đỗ xe tại nơi đường bộ giao nhau cùng mức với đường sắt; dừng xe, đỗ xe trong phạm vi an toàn của đường sắt, trừ hành vi vi phạm quy định tại điểm b khoản 2, điểm b khoản 3 Điều 49 Nghị định này;
e) Không nhường đường hoặc gây cản trở xe được quyền ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ;
g) Quay đầu xe tại nơi đường bộ giao nhau cùng mức với đường sắt; quay đầu xe tại nơi đường hẹp, đường dốc, đoạn đường cong tầm nhìn bị che khuất, nơi có biển báo “Cấm quay đầu xe”.
5. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Lùi xe, quay đầu xe trong hầm đường bộ;
b) Không thực hiện biện pháp bảo đảm an toàn theo quy định khi phương tiện bị hư hỏng trên đoạn đường bộ giao nhau cùng mức với đường sắt;
c) Dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định;
d) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
đ) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông.

Người đi xe mô tô không nhường đường cho xe ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ bị phạt bao nhiêu tiền?
````

### Answer

````text
Người đi xe mô tô không nhường đường hoặc gây cản trở xe được quyền ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ bị phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng theo điểm đ khoản 7 Điều 6 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 2. B1-test-20261208T012350Z / D049 (group D)

- as_of: 2026-12-02

### Question

Đinh phản quang và tiêu phản quang được sử dụng để làm gì trên đường giao thông?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (35/2024/QH15)
c) Thứ tự lắp đặt đèn tín hiệu giao thông theo chiều ngang: đèn đỏ ở phía bên trái, đèn vàng ở giữa và đèn xanh ở phía bên phải theo chiều đi;
d) Hệ thống đèn tín hiệu giao thông sau khi lắp đặt xong phải được chủ đầu tư, cơ quan quản lý đường bộ tổ chức vận hành thử phù hợp với yêu cầu tổ chức giao thông trên đường bộ trước khi nghiệm thu, đưa vào khai thác.
3. Nguyên tắc lắp đặt biển báo hiệu đường bộ được quy định như sau:
a) Mặt biển quay về hướng đối diện chiều đi;
b) Được đặt về phía bên phải hoặc phía trên phần đường xe chạy. Trong một số trường hợp cụ thể có thể đặt bổ sung biển báo ở phía bên trái theo chiều đi để chỉ dẫn, báo hiệu cho người tham gia giao thông đường bộ;
c) Đặt ở vị trí để người tham gia giao thông đường bộ dễ quan sát và thực hiện;
d) Biển phụ được sử dụng kết hợp để thuyết minh bổ sung các loại biển báo cấm, biển báo nguy hiểm, biển hiệu lệnh và biển chỉ dẫn.
4. Nguyên tắc bố trí vạch kẻ đường được quy định như sau:
a) Vạch kẻ đường là hình thức báo hiệu đường bộ được kẻ trên mặt đường và trên các công trình đường bộ;
b) Vạch kẻ đường có thể bố trí độc lập và có thể kết hợp với các biển báo hiệu đường bộ hoặc đèn tín hiệu giao thông.
5. Nguyên tắc lắp, đặt cọc tiêu, tường bảo vệ, đinh phản quang, tiêu phản quang, cột Km, cọc H, rào chắn, mốc lộ giới được quy định như sau:
a) Cọc tiêu được lắp đặt ở các đoạn đường nguy hiểm và vị trí cần thiết để hướng dẫn cho người tham gia giao thông đường bộ biết phần đường an toàn và hướng đi của tuyến đường;
b) Đinh phản quang được lắp đặt trên mặt đường theo chiều dọc hoặc chiều ngang đường để dẫn hướng, phân làn đường;
c) Tiêu phản quang được lắp đặt tại các nơi mà tuyến đường có thể gây nhầm lẫn về hướng đường để dẫn hướng xe chạy vào ban đêm hoặc trong điều kiện sương mù, điều kiện hạn chế tầm nhìn;

[2] (35/2024/QH15)
1. Đường cứu nạn được xây dựng tại các đoạn đường đèo dốc, để xe mất kiểm soát khi xuống dốc có thể rời khỏi đường chính đi vào, giảm tốc độ và bảo đảm dừng lại;
2. Hầm cứu nạn gắn liền với hầm đường bộ, phục vụ việc thoát hiểm, cứu hộ, cứu nạn khi hầm chính xảy ra sự cố hoặc sử dụng trong công tác bảo trì hầm đường bộ. Không sử dụng hầm cứu nạn phục vụ mục đích lưu thông của các phương tiện giao thông;
3. Tường bảo vệ, rào chắn, hàng rào hộ lan được bố trí tại vị trí nguy hiểm, có tác dụng ngăn ngừa các phương tiện tham gia giao thông đường bộ lao ra khỏi phần đường xe chạy khi gặp sự cố không kiểm soát được phương tiện. Trường hợp không đồng thời bố trí cọc tiêu thì trên tường bảo vệ, hàng rào hộ lan phải được gắn tiêu phản quang hoặc sơn phản quang để cảnh báo cho người tham gia giao thông đường bộ về vị trí nguy hiểm và chỉ dẫn người tham gia giao thông đường bộ đi đúng theo hướng của phần đường xe chạy;
4. Công trình chống chói được bố trí trên dải phân cách giữa, có tác dụng giảm bớt tác động, giảm bớt ánh sáng đèn của phương tiện lưu thông ngược chiều tới mắt người điều khiển phương tiện tham gia giao thông đường bộ;
5. Gương cầu lồi được lắp đặt tại lưng đường cong bán kính nhỏ, các vị trí giao cắt có tầm nhìn hạn chế hoặc bị che khuất, giúp người điều khiển phương tiện tham gia giao thông đường bộ có thể quan sát được từ xa phương tiện lưu thông ngược chiều để điều chỉnh tốc độ cho phù hợp;
6. Hệ thống chiếu sáng được xây dựng để chiếu sáng bảo đảm an toàn cho người, phương tiện tham gia giao thông; thời gian thắp sáng trong hầm đường bộ theo quy trình vận hành, khai thác của công trình hầm;
7. Dải phân cách được lắp đặt để phân chia phần đường xe chạy thành hai chiều riêng biệt hoặc để phân chia phần đường dành cho xe cơ giới và xe thô sơ hoặc của nhiều loại xe khác nhau trên cùng một chiều đường;
8. Tường chống ồn được xây dựng tại các vị trí cần thiết để giảm tiếng ồn do phương tiện giao thông đường bộ gây ra;

[3] (36/2024/QH15)
a) Biển báo cấm để biểu thị các điều cấm;
b) Biển báo nguy hiểm để cảnh báo các tình huống nguy hiểm có thể xảy ra;
c) Biển hiệu lệnh để báo hiệu lệnh phải thi hành;
d) Biển chỉ dẫn để chỉ dẫn hướng đi hoặc các điều cần biết;
đ) Biển phụ để thuyết minh bổ sung cho biển báo cấm, biển báo nguy hiểm, biển hiệu lệnh và biển chỉ dẫn.
6. Vạch kẻ đường là vạch chỉ sự phân chia làn đường, vị trí hoặc hướng đi, vị trí dừng lại.
7. Cọc tiêu, tường bảo vệ để hướng dẫn cho người tham gia giao thông đường bộ biết phạm vi an toàn của nền đường và hướng đi của đường.
8. Rào chắn để ngăn không cho người, phương tiện qua lại.
9. Đinh phản quang, tiêu phản quang để thông tin, cảnh báo về phần đường, làn đường.
10. Cột Km, cọc H để báo hiệu cho người tham gia giao thông đường bộ về các thông tin của đường bộ.
11. Thiết bị âm thanh báo hiệu đường bộ để hỗ trợ cảnh báo nguy hiểm cho người tham gia giao thông đường bộ.
12. Khi ở một vị trí vừa có biển báo hiệu đặt cố định vừa có biển báo hiệu tạm thời mà hai biển có ý nghĩa khác nhau, người tham gia giao thông đường bộ phải chấp hành hiệu lệnh của biển báo hiệu tạm thời.
13. Bộ trưởng Bộ Giao thông vận tải ban hành quy chuẩn kỹ thuật quốc gia về báo hiệu đường bộ, trừ hiệu lệnh của người điều khiển giao thông.
14. Bộ trưởng Bộ Công an quy định chi tiết khoản 3 Điều này.
Điều 12. Chấp hành quy định về tốc độ và khoảng cách giữa các xe
1. Người lái xe, người điều khiển xe máy chuyên dùng phải chấp hành quy định về tốc độ, khoảng cách an toàn tối thiểu với xe phía trước cùng làn đường hoặc phần đường.
2. Người điều khiển phương tiện tham gia giao thông đường bộ phải bảo đảm tốc độ phù hợp điều kiện của cầu, đường, mật độ giao thông, địa hình, thời tiết và các yếu tố ảnh hưởng khác để bảo đảm an toàn.
3. Người điều khiển phương tiện tham gia giao thông đường bộ phải quan sát, giảm tốc độ hoặc dừng lại để bảo đảm an toàn trong các trường hợp sau đây:
a) Tại nơi có vạch kẻ đường hoặc báo hiệu khác dành cho người đi bộ hoặc tại nơi mà người đi bộ, xe lăn của người khuyết tật đang qua đường;

[4] (23/2008/QH12)
2. Uỷ ban nhân dân các cấp trong phạm vi nhiệm vụ, quyền hạn của mình có trách nhiệm tổ chức tuyên truyền, phổ biến, giáo dục pháp luật về giao thông đường bộ tại địa phương, có hình thức tuyên truyền, phổ biến phù hợp đến đồng bào các dân tộc thiểu số.
3. Cơ quan quản lý nhà nước về giáo dục và đào tạo có trách nhiệm đưa pháp luật về giao thông đường bộ vào chương trình giảng dạy trong nhà trường và các cơ sở giáo dục khác phù hợp với từng ngành học, cấp học.
4. Mặt trận Tổ quốc Việt Nam và các tổ chức thành viên của Mặt trận có trách nhiệm phối hợp với cơ quan hữu quan và chính quyền địa phương tuyên truyền, vận động nhân dân thực hiện pháp luật về giao thông đường bộ.
5. Cơ quan, tổ chức có trách nhiệm tổ chức tuyên truyền, phổ biến, giáo dục pháp luật về giao thông đường bộ cho cán bộ, chiến sĩ, công chức, viên chức, người lao động khác thuộc thẩm quyền quản lý. Thành viên trong gia đình có trách nhiệm tuyên truyền, giáo dục, nhắc nhở thành viên khác chấp hành pháp luật về giao thông đường bộ.
Điều 8. Các hành vi bị nghiêm cấm
1. Phá hoại đường, cầu, hầm, bến phà đường bộ, đèn tín hiệu, cọc tiêu, biển báo hiệu, gương cầu, dải phân cách, hệ thống thoát nước và các công trình, thiết bị khác thuộc kết cấu hạ tầng giao thông đường bộ.
2. Đào, khoan, xẻ đường trái phép; đặt, để chướng ngại vật trái phép trên đường; đặt, rải vật nhọn, đổ chất gây trơn trên đường; để trái phép vật liệu, phế thải, thải rác ra đường; mở đường, đấu nối trái phép vào đường chính; lấn, chiếm hoặc sử dụng trái phép đất của đường bộ, hành lang an toàn đường bộ; tự ý tháo mở nắp cống, tháo dỡ, di chuyển trái phép hoặc làm sai lệch công trình đường bộ.
3. Sử dụng lòng đường, lề đường, hè phố trái phép.
4. Đưa xe cơ giới, xe máy chuyên dùng không bảo đảm tiêu chuẩn an toàn kỹ thuật và bảo vệ môi trường tham gia giao thông đường bộ.
5. Thay đổi tổng thành, linh kiện, phụ kiện xe cơ giới để tạm thời đạt tiêu chuẩn kỹ thuật của xe khi đi kiểm định.

[5] (36/2024/QH15)
c) Biển báo hiệu đường bộ;
d) Vạch kẻ đường và các dấu hiệu khác trên mặt đường;
đ) Cọc tiêu, tường bảo vệ, rào chắn, đinh phản quang, tiêu phản quang, cột Km, cọc H;
e) Thiết bị âm thanh báo hiệu đường bộ.
3. Hiệu lệnh của người điều khiển giao thông được quy định như sau:
a) Tay bên phải giơ thẳng đứng để báo hiệu cho người tham gia giao thông đường bộ ở tất cả các hướng phải dừng lại;
b) Hai tay hoặc một tay dang ngang để báo hiệu cho người tham gia giao thông đường bộ ở phía trước và ở phía sau người điều khiển giao thông phải dừng lại; người tham gia giao thông đường bộ ở phía bên phải và bên trái người điều khiển giao thông được đi;
c) Tay bên phải giơ về phía trước để báo hiệu cho người tham gia giao thông đường bộ ở phía sau và bên phải người điều khiển giao thông phải dừng lại; người tham gia giao thông đường bộ ở phía trước người điều khiển giao thông được rẽ phải; người tham gia giao thông đường bộ ở phía bên trái người điểu khiển giao thông được đi tất cả các hướng; người đi bộ qua đường phải đi sau lưng người điều khiển giao thông.
4. Tín hiệu đèn giao thông có 03 màu, gồm: màu xanh, màu vàng, màu đỏ; có hiển thị thời gian hoặc không hiển thị thời gian. Người tham gia giao thông đường bộ phải chấp hành như sau:
a) Tín hiệu đèn màu xanh là được đi; trường hợp người đi bộ, xe lăn của người khuyết tật đang đi ở lòng đường, người điều khiển phương tiện tham gia giao thông đường bộ phải giảm tốc độ hoặc dừng lại nhường đường cho người đi bộ, xe lăn của người khuyết tật qua đường;
b) Tín hiệu đèn màu vàng phải dừng lại trước vạch dừng; trường hợp đang đi trên vạch dừng hoặc đã đi qua vạch dừng mà tín hiệu đèn màu vàng thì được đi tiếp; trường hợp tín hiệu đèn màu vàng nhấp nháy, người điều khiển phương tiện tham gia giao thông đường bộ được đi nhưng phải quan sát, giảm tốc độ hoặc dừng lại nhường đường cho người đi bộ, xe lăn của người khuyết tật qua đường hoặc các phương tiện khác;
c) Tín hiệu đèn màu đỏ là cấm đi.
5. Báo hiệu của biển báo hiệu đường bộ được quy định như sau:

Đinh phản quang và tiêu phản quang được sử dụng để làm gì trên đường giao thông?
````

### Answer

````text
Đinh phản quang và tiêu phản quang được sử dụng để thông tin, cảnh báo về phần đường, làn đường cho người tham gia giao thông đường bộ (khoản 9 Điều 11 Luật 36/2024/QH15).
````

human: faithful yes/no

## 3. B1-test-20261208T012350Z / B078 (group B)

- as_of: 2024-07-13

### Question

Ngày 13/7/2024 chạy xe máy lố tốc độ 7km/h thì bị phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 200.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường, trừ các hành vi vi phạm quy định tại điểm b, điểm d, điểm e khoản 2; điểm a, điểm c, điểm d, điểm h khoản 3; điểm a, điểm b, điểm c, điểm d khoản 4; điểm b, điểm d khoản 6; điểm a, điểm b, điểm c khoản 7; điểm a khoản 8; điểm b khoản 9; điểm a khoản 10 Điều này;
b) Không có tín hiệu trước khi vượt hoặc có tín hiệu vượt xe nhưng không sử dụng trong suốt quá trình vượt xe;
c) Lùi xe mô tô ba bánh không quan sát hai bên, phía sau xe hoặc không có tín hiệu lùi xe;
d) Chở người ngồi trên xe sử dụng ô (dù);
đ) Không tuân thủ các quy định về nhường đường tại nơi đường giao nhau, trừ các hành vi vi phạm quy định tại điểm c, điểm d khoản 6 Điều này;
e) Chuyển làn đường không đúng nơi cho phép hoặc không có tín hiệu báo trước hoặc chuyển làn đường không đúng quy định “mỗi lần chuyển làn đường chỉ được phép chuyển sang một làn đường liền kề”;
g) Không sử dụng đèn chiếu sáng trong thời gian từ 18 giờ ngày hôm trước đến 06 giờ ngày hôm sau hoặc khi có sương mù, khói, bụi, trời mưa, thời tiết xấu làm hạn chế tầm nhìn;
h) Tránh xe không đúng quy định; sử dụng đèn chiếu xa khi gặp người đi bộ qua đường hoặc khi đi trên đoạn đường qua khu dân cư có hệ thống chiếu sáng đang hoạt động hoặc khi gặp xe đi ngược chiều (trừ trường hợp dải phân cách có khả năng chống chói) hoặc khi chuyển hướng xe tại nơi đường giao nhau; không nhường đường cho xe đi ngược chiều theo quy định tại nơi đường hẹp, đường dốc, nơi có chướng ngại vật;

[2] (100/2019/NĐ-CP)
g) Thực hiện hành vi quy định tại điểm e, điểm g, điểm h, điểm i khoản 8 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 22 tháng đến 24 tháng.
Điều 7. Xử phạt người điều khiển máy kéo, xe máy chuyên dùng (sau đây gọi chung là xe) vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường, trừ các hành vi vi phạm quy định tại điểm a, điểm b, điểm c, điểm d, điểm đ, điểm e khoản 2; điểm a, điểm b, điểm c, điểm đ, điểm h, điểm i khoản 3; điểm a, điểm b, điểm c, điểm d, điểm đ, điểm g khoản 4; điểm a, điểm c, điểm đ khoản 5; điểm a, điểm b khoản 6; điểm a khoản 7; điểm a, điểm b khoản 8 Điều này;
b) Chuyển hướng không nhường quyền đi trước cho: Người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
c) Chuyển hướng không nhường đường cho: Các xe đi ngược chiều; người đi bộ, xe lăn của người khuyết tật đang qua đường tại nơi không có vạch kẻ đường cho người đi bộ.
2. Phạt tiền từ 200.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Quay đầu xe ở phần đường dành cho người đi bộ qua đường, trên cầu, đầu cầu, ngầm, gầm cầu vượt, trừ trường hợp tổ chức giao thông tại những khu vực này có bố trí nơi quay đầu xe;
b) Lùi xe ở đường một chiều, đường có biển “Cấm đi ngược chiều”, khu vực cấm dừng, trên phần đường dành cho người đi bộ qua đường, nơi đường bộ giao nhau, nơi đường bộ giao nhau cùng mức với đường sắt, nơi tầm nhìn bị che khuất; lùi xe không quan sát hoặc không có tín hiệu báo trước;
c) Đỗ, để xe ở hè phố trái quy định của pháp luật;

[3] (168/2024/NĐ-CP)
b) Đá bóng, đá cầu, chơi cầu lông hoặc các hoạt động thể thao khác trái phép trên đường bộ; sử dụng bàn trượt, pa-tanh, các thiết bị tương tự trên phần đường xe chạy;
c) Điều khiển vật thể bay, tàu bay không người lái, phương tiện bay siêu nhẹ hoạt động trong phạm vi khổ giới hạn đường bộ gây cản trở hoặc nguy cơ mất an toàn cho người, phương tiện tham gia giao thông đường bộ, trừ tàu bay không người lái, phương tiện bay siêu nhẹ được cấp phép bay;
d) Người được chở trên xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy sử dụng ô (dù);
đ) Người được chở trên xe đạp, xe đạp máy bám, kéo, đẩy xe khác, vật khác, mang vác vật cồng kềnh;
e) Bán hàng rong hoặc bán hàng hóa nhỏ lẻ khác trên lòng đường, trên vỉa hè các tuyến phố có quy định cấm bán hàng; trừ các hành vi vi phạm quy định tại khoản 7, khoản 9 Điều này;
g) Phơi thóc, lúa, rơm, rạ, nông, lâm, hải sản trên đường bộ; đặt máy tuốt lúa trên đường bộ.
3. Phạt tiền từ 250.000 đồng đến 350.000 đồng đối với cá nhân, từ 500.000 đồng đến 700.000 đồng đối với tổ chức để vật che khuất biển báo hiệu đường bộ, đèn tín hiệu giao thông.
4. Phạt tiền từ 350.000 đồng đến 400.000 đồng đối với người được chở trên xe ô tô không thắt dây đai an toàn (tại vị trí có trang bị dây đai an toàn) khi xe đang chạy.
5. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người được chở trên xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
a) Bám, kéo, đẩy xe khác, vật khác, dẫn dắt vật nuôi, mang vác vật cồng kềnh, đứng trên yên, giá đèo hàng hoặc ngồi trên tay lái của xe;

[4] (168/2024/NĐ-CP)
b) Người điều khiển xe ô tô, xe chở người bốn bánh có gắn động cơ, xe chở hàng bốn bánh có gắn động cơ và các loại xe tương tự xe ô tô kinh doanh vận tải không mang theo chứng nhận bảo hiểm bắt buộc trách nhiệm dân sự của chủ xe cơ giới còn hiệu lực;
c) Người điều khiển xe ô tô, xe chở người bốn bánh có gắn động cơ, xe chở hàng bốn bánh có gắn động cơ và các loại xe tương tự xe ô tô không có chứng nhận bảo hiểm bắt buộc trách nhiệm dân sự của chủ xe cơ giới còn hiệu lực.
5. Phạt tiền từ 2.000.000 đồng đến 4.000.000 đồng đối với người điều khiển xe mô tô hai bánh có dung tích xi-lanh đến 125 cm3 hoặc có công suất động cơ điện đến 11 kW và các loại xe tương tự xe mô tô thực hiện một trong các hành vi vi phạm sau đây:
a) Không có giấy phép lái xe hoặc sử dụng giấy phép lái xe đã bị trừ hết điểm hoặc sử dụng giấy phép lái xe không do cơ quan có thẩm quyền cấp, giấy phép lái xe bị tẩy xóa, giấy phép lái xe không còn hiệu lực, giấy phép lái xe không phù hợp với loại xe đang điều khiển;
b) Có giấy phép lái xe quốc tế do các nước tham gia Công ước của Liên hợp quốc về Giao thông đường bộ năm 1968 cấp (trừ giấy phép lái xe quốc tế do Việt Nam cấp) nhưng không mang theo giấy phép lái xe quốc gia phù hợp với loại xe được phép điều khiển;
c) Sử dụng giấy phép lái xe không hợp lệ (giấy phép lái xe có số phôi ghi ở mặt sau không trùng với số phôi được cấp mới nhất trong hệ thống thông tin quản lý giấy phép lái xe).
6. Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với người từ đủ 16 tuổi đến dưới 18 tuổi điều khiển xe ô tô, xe chở người bốn bánh có gắn động cơ, xe chở hàng bốn bánh có gắn động cơ và các loại xe tương tự xe ô tô.
7. Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe mô tô hai bánh có dung tích xi-lanh trên 125 cm3 trở lên hoặc có công suất động cơ điện trên 11 kW, xe mô tô ba bánh thực hiện một trong các hành vi vi phạm sau đây:
a) Có giấy phép lái xe nhưng không phù hợp với loại xe đang điều khiển;

[5] (100/2019/NĐ-CP)
đ) Thực hiện hành vi quy định tại điểm a, điểm b khoản 8 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 05 tháng đến 07 tháng;
e) Thực hiện hành vi quy định tại điểm c khoản 6 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 10 tháng đến 12 tháng;
g) Thực hiện hành vi quy định tại điểm c khoản 8 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 16 tháng đến 18 tháng;
h) Thực hiện hành vi quy định tại khoản 10 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 22 tháng đến 24 tháng.
Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường, trừ các hành vi vi phạm quy định tại điểm c, điểm đ, điểm e, điểm h khoản 2; điểm d, điểm g, điểm i, điểm m khoản 3; điểm a, điểm b, điểm c, điểm d, điểm e khoản 4; khoản 5; điểm b khoản 6; điểm a, điểm b khoản 7; điểm d khoản 8 Điều này;
b) Không có báo hiệu xin vượt trước khi vượt;
c) Không giữ khoảng cách an toàn để xảy ra va chạm với xe chạy liền trước hoặc không giữ khoảng cách theo quy định của biển báo hiệu “Cự ly tối thiểu giữa hai xe”;
d) Chuyển hướng không nhường quyền đi trước cho: Người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
đ) Chuyển hướng không nhường đường cho: Các xe đi ngược chiều; người đi bộ, xe lăn của người khuyết tật đang qua đường tại nơi không có vạch kẻ đường cho người đi bộ;
e) Lùi xe mô tô ba bánh không quan sát hoặc không có tín hiệu báo trước;
g) Chở người ngồi trên xe sử dụng ô (dù);

Ngày 13/7/2024 chạy xe máy lố tốc độ 7km/h thì bị phạt nhiêu?
````

### Answer

````text
Ngày 13/7/2024, hành vi chạy xe máy vượt quá tốc độ quy định từ 5 km/h đến dưới 10 km/h bị phạt tiền từ 200.000 đồng đến 300.000 đồng theo điểm b khoản 11 Điều 6 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 4. E3-test-20261208T012721Z / C013 (group C)

- as_of: 2026-12-02

### Question

Từ năm 2020 tới giờ, đi bộ mà không nghe hiệu lệnh người điều khiển giao thông thì tiền phạt thay đổi sao?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm c]
Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 10. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm c]
Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông.
Hiệu lực: từ 01/01/2025 đến nay

[3] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm b]
Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 2 Điều này;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 10. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm b]
Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại điểm a khoản 2 Điều này;
Hiệu lực: từ 01/01/2025 đến nay

[5] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm a]
Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Không đi đúng phần đường quy định; vượt qua dải phân cách; đi qua đường không đúng nơi quy định hoặc không bảo đảm an toàn;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

Từ năm 2020 tới giờ, đi bộ mà không nghe hiệu lệnh người điều khiển giao thông thì tiền phạt thay đổi sao?
````

### Answer

````text
Từ năm 2020 đến hết ngày 31/12/2024, mức phạt đối với người đi bộ không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông là từ 60.000 đồng đến 100.000 đồng (điểm c khoản 1 Điều 9 Nghị định 100/2019/NĐ-CP).

Từ ngày 01/01/2025 đến nay, mức phạt tăng lên từ 150.000 đồng đến 250.000 đồng (điểm c khoản 1 Điều 10 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no

## 5. B1-test-20261208T012350Z / E018 (group E)

- as_of: 2026-12-02

### Question

Thủ tục đăng ký hộ kinh doanh gồm những bước nào và cần chuẩn bị những giấy tờ gì?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (35/2024/QH15)
3. Người có hàng hoá ký gửi phải lập tờ khai gửi hàng hoá, trong đó kê khai tên, số lượng, khối lượng hàng hoá; tên, địa chỉ, số định danh cá nhân của người gửi và người nhận hàng hóa.
4. Đơn vị kinh doanh vận tải có trách nhiệm kiểm tra hàng hoá ký gửi theo tờ khai gửi hàng hoá và xác nhận vào tờ khai gửi hàng hoá. Tờ khai gửi hàng hoá được lập thành 02 bản, mỗi bên giữ một bản.
5. Người nhận hàng hoá ký gửi phải xuất trình giấy tờ tuỳ thân khi nhận hàng.
6. Việc bồi thường thiệt hại hàng hóa ký gửi thực hiện theo quy định của pháp luật về dân sự và quy định khác của pháp luật có liên quan, trừ trường hợp quy định tại khoản 7 Điều này.
7. Đơn vị kinh doanh vận tải được miễn bồi thường thiệt hại hàng hoá ký gửi trong các trường hợp sau đây:
a) Do đặc tính tự nhiên hoặc khuyết tật vốn có của hàng hoá ký gửi hoặc hao hụt ở mức cho phép;
b) Do việc bắt giữ hoặc cưỡng chế của cơ quan nhà nước có thẩm quyền đối với hàng hoá ký gửi;
c) Do nguyên nhân bất khả kháng;
d) Do lỗi của người thuê vận tải, người áp tải hàng hoá của người thuê vận tải hoặc người nhận hàng hóa.
Điều 69. Hoạt động vận tải người bệnh bằng xe ô tô cứu thương
1. Dịch vụ vận tải người bệnh là việc tổ chức, cá nhân sử dụng xe ô tô cứu thương có thiết bị y tế chuyên dùng để vận tải người bệnh cấp cứu hoặc vận tải người bệnh.
2. Cơ sở khám bệnh, chữa bệnh, tổ chức, cá nhân cung cấp dịch vụ vận tải người bệnh và sử dụng xe ô tô cứu thương để vận tải người bệnh phải đáp ứng điều kiện theo quy định của pháp luật về khám bệnh, chữa bệnh và quy định khác của pháp luật có liên quan.
3. Xe ô tô cứu thương vận tải người bệnh phải có dấu hiệu nhận diện, niêm yết thông tin, lắp thiết bị giám sát hành trình, thiết bị ghi nhận hình ảnh người lái xe theo quy định của pháp luật về trật tự, an toàn giao thông đường bộ và quy định khác của pháp luật có liên quan.
Điều 70. Hoạt động vận tải đưa đón trẻ em mầm non, học sinh bằng xe ô tô

[2] (15/2012/QH13)
8. Giấy phép, chứng chỉ hành nghề là giấy tờ do cơ quan nhà nước, người có thẩm quyền cấp cho cá nhân, tổ chức theo quy định của pháp luật để cá nhân, tổ chức đó kinh doanh, hoạt động, hành nghề hoặc sử dụng công cụ, phương tiện. Giấy phép, chứng chỉ hành nghề không bao gồm giấy chứng nhận đăng ký kinh doanh, chứng chỉ gắn với nhân thân người được cấp không có mục đích cho phép hành nghề.
9. Chỗ ở là nhà ở, phương tiện hoặc nhà khác mà công dân sử dụng để cư trú. Chỗ ở thuộc quyền sở hữu của công dân hoặc được cơ quan, tổ chức, cá nhân cho thuê, cho mượn, cho ở nhờ theo quy định của pháp luật.
10. Tổ chức là cơ quan nhà nước, tổ chức chính trị, tổ chức chính trị ổ xã hội, tổ chức chính trị xã hội nghề nghiệp, tổ chức xã hội, tổ chức xã hội nghề nghiệp, tổ chức kinh tế, đơn vị vũ trang nhân dân và tổ chức khác được thành lập theo quy định của pháp luật.
11. Tình thế cấp thiết là tình thế của cá nhân, tổ chức vì muốn tránh một nguy cơ đang thực tế đe dọa lợi ích của Nhà nước, của tổ chức, quyền, lợi ích chính đáng của mình hoặc của người khác mà không còn cách nào khác là phải gây một thiệt hại nhỏ hơn thiệt hại cần ngăn ngừa.
12. Phòng vệ chính đáng là hành vi của cá nhân vì bảo vệ lợi ích của Nhà nước, của tổ chức, bảo vệ quyền, lợi ích chính đáng của mình hoặc của người khác mà chống trả lại một cách cần thiết người đang có hành vi xâm phạm quyền, lợi ích nói trên.
13. Sự kiện bất ngờ là sự kiện mà cá nhân, tổ chức không thể thấy trước hoặc không buộc phải thấy trước hậu quả của hành vi nguy hại cho xã hội do mình gây ra.
14. Sự kiện bất khả kháng là sự kiện xảy ra một cách khách quan không thể lường trước được và không thể khắc phục được mặc dù đã áp dụng mọi biện pháp cần thiết và khả năng cho phép.
15. Người không có năng lực trách nhiệm hành chính là người thực hiện hành vi vi phạm hành chính trong khi đang mắc bệnh tâm thần hoặc một bệnh khác làm mất khả năng nhận thức hoặc khả năng điều khiển hành vi của mình.

[3] (118/2025/QH15)
a) Sửa đổi, bổ sung khoản 2 như sau: “2. Hồ sơ đăng ký thường trú đối với người quy định tại khoản 2 Điều 20 của Luật này bao gồm:
a) Tờ khai thay đổi thông tin cư trú, trong đó ghi rõ ý kiến đồng ý cho đăng ký thường trú của chủ hộ, chủ sở hữu chỗ ở hợp pháp hoặc người được ủy quyền, trừ trường hợp đã có ý kiến đồng ý bằng văn bản. Trường hợp người dưới 6 tuổi đăng ký thường trú về ở với cha, mẹ, người giám hộ thì Tờ khai thay đổi thông tin về cư trú không cần có ý kiến đồng ý cho đăng ký thường trú của chủ hộ, chủ sở hữu chỗ ở hợp pháp hoặc người được ủy quyền;
b) Giấy tờ, tài liệu chứng minh quan hệ nhân thân với chủ hộ, thành viên hộ gia đình, trừ trường hợp đã có thông tin thể hiện quan hệ này trong Cơ sở dữ liệu quốc gia về dân cư, Cơ sở dữ liệu về cư trú;
c) Giấy tờ, tài liệu chứng minh các điều kiện khác quy định tại khoản 2 Điều 20 của Luật này.”;
b) Sửa đổi, bổ sung khoản 9 như sau: “9. Trường hợp người đăng ký thường trú quy định tại các khoản 1, 2, 3, 4, 5, 6 và 7 Điều này là người Việt Nam định cư ở nước ngoài còn quốc tịch Việt Nam thì trong hồ sơ đăng ký thường trú phải có hộ chiếu Việt Nam còn giá trị sử dụng; trường hợp không có hộ chiếu Việt Nam còn giá trị sử dụng thì phải có giấy tờ, tài liệu khác chứng minh có quốc tịch Việt Nam.”.
6. Sửa đổi, bổ sung điểm đ khoản 1 Điều 24 như sau: “đ) Đã được cơ quan có thẩm quyền cho thôi quốc tịch Việt Nam, tước quốc tịch Việt Nam, hủy bỏ quyết định cho nhập quốc tịch Việt Nam, huỷ bỏ quyết định cho trở lại quốc tịch Việt Nam;”.
7. Sửa đổi, bổ sung một số điểm, khoản của Điều 26 như sau:
a) Sửa đổi, bổ sung khoản 2 như sau: “2. Hồ sơ điều chỉnh thông tin về cư trú quy định tại điểm a khoản 1 Điều này bao gồm:
a) Tờ khai thay đổi thông tin cư trú;
b) Giấy tờ, tài liệu chứng minh việc điều chỉnh thông tin.”;

[4] (123/2021/NĐ-CP)
2. Bổ sung khoản 2a và khoản 2b vào sau khoản 2 Điều 2 như sau: “2a. Tổ chức quy định tại khoản 1 Điều này bao gồm:
a) Tổ chức kinh tế được thành lập theo quy định của pháp luật;
b) Tổ chức xã hội, tổ chức chính trị - xã hội, tổ chức xã hội - nghề nghiệp, tổ chức chính trị - xã hội nghề nghiệp;
c) Đơn vị sự nghiệp và các tổ chức khác theo quy định của pháp luật.
2b. Hộ kinh doanh phải đăng ký kinh doanh theo quy định của pháp luật và hộ gia đình thực hiện hành vi vi phạm hành chính quy định tại Nghị định này bị xử phạt vi phạm như đối với cá nhân.”.
3. Sửa đổi, bổ sung Điều 3 như sau: “Điều 3. Thời hiệu xử phạt vi phạm hành chính
Thời hiệu xử phạt vi phạm hành chính trong lĩnh vực hàng hải là 01 năm; riêng đối với hành vi vi phạm hành chính về xây dựng cảng biển, cảng cạn, công trình hàng hải, bảo vệ môi trường, quản lý giá, quản lý lao động ngoài nước thì thời hiệu xử phạt là 02 năm.”.

[5] (35/2024/QH15)
1. Đơn vị kinh doanh dịch vụ đại lý thu gom hàng, dịch vụ chuyển tải, dịch vụ kho bãi hàng hoá được thành lập theo quy định của pháp luật về doanh nghiệp, pháp luật về hợp tác xã.
2. Đơn vị kinh doanh dịch vụ đại lý thu gom hàng, dịch vụ chuyển tải, dịch vụ kho bãi hàng hoá phải bảo quản hàng hóa theo quy định của chủ hàng và phải có hợp đồng về việc thu gom hàng, chuyển tải hàng hoặc cho thuê kho bãi hàng hoá với chủ hàng.
3. Việc xếp hàng hóa lên xe ô tô phải tuân thủ quy định của Luật này và quy định khác của pháp luật có liên quan.
Điều 77. Dịch vụ xếp, dỡ hàng hóa trên phương tiện tham gia giao thông đường bộ
1. Đơn vị kinh doanh dịch vụ xếp, dỡ hàng hóa trên phương tiện tham gia giao thông đường bộ được thành lập theo quy định của pháp luật về doanh nghiệp, pháp luật về hợp tác xã.
2. Việc xếp hàng hoá trên phương tiện không được vượt quá khối lượng hàng hóa chuyên chở cho phép tham gia giao thông được ghi trong giấy chứng nhận kiểm định an toàn kỹ thuật và bảo vệ môi trường của phương tiện giao thông đường bộ và thực hiện quy định của pháp luật về trật tự, an toàn giao thông đường bộ.
3. Người xếp hàng hóa chịu trách nhiệm khi vi phạm các quy định về xếp hàng hóa trên xe ô tô.
4. Người xếp, dỡ hàng hoá chịu trách nhiệm bồi thường mất mát, hư hỏng hàng hoá theo quy định của pháp luật.
Điều 78. Dịch vụ cho thuê phương tiện giao thông cơ giới đường bộ
1. Dịch vụ cho thuê phương tiện giao thông cơ giới đường bộ bao gồm:
a) Dịch vụ cho thuê phương tiện để tự lái là việc tổ chức, cá nhân cho thuê xe ô tô chở người dưới 08 chỗ (không kể chỗ của người lái xe), xe gắn máy, xe mô tô hai bánh, xe mô tô ba bánh để người thuê xe tự điều khiển phương tiện;
b) Dịch vụ cho thuê phương tiện để kinh doanh vận tải, vận tải nội bộ là việc tổ chức, cá nhân cho thuê xe ô tô (không bao gồm thuê người lái xe) để bên thuê xe tổ chức hoạt động kinh doanh vận tải bằng xe ô tô hoặc vận tải nội bộ.
2. Đơn vị kinh doanh cho thuê phương tiện để tự lái phải đáp ứng các yêu cầu sau đây:

Thủ tục đăng ký hộ kinh doanh gồm những bước nào và cần chuẩn bị những giấy tờ gì?
````

### Answer

````text
Thủ tục đăng ký hộ kinh doanh gồm các bước và giấy tờ sau:

**Bước 1:** Chuẩn bị hồ sơ đăng ký hộ kinh doanh, gồm:
- Giấy đề nghị đăng ký hộ kinh doanh.
- Bản sao giấy tờ pháp lý của cá nhân (CMND/CCCD/hộ chiếu còn hiệu lực) của chủ hộ kinh doanh.
- Hợp đồng thuê/mượn địa điểm kinh doanh (nếu có).

**Bước 2:** Nộp hồ sơ tại cơ quan đăng ký kinh doanh cấp huyện nơi đặt địa điểm kinh doanh.

**Bước 3:** Nhận kết quả đăng ký hộ kinh doanh sau 3 ngày làm việc nếu hồ sơ hợp lệ.

(Căn cứ khoản 2a Điều 2 Nghị định 123/2021/NĐ-CP, khoản 1 Điều 79 Nghị định 01/2021/NĐ-CP)
````

human: faithful yes/no

## 6. E11-test-20261208T020430Z / A012 (group A)

- as_of: 2026-12-02

### Question

Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh khi không hướng dẫn các em ngồi đúng vị trí quy định trong xe là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 1 > Điểm a]
Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh thực hiện một trong các hành vi vi phạm sau đây:
Không hướng dẫn trẻ em mầm non, học sinh ngồi đúng vị trí quy định trong xe;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 1 > Điểm b]
Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh tiểu học, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh tiểu học không có dây đai an toàn phù hợp với lứa tuổi hoặc không có ghế ngồi phù hợp với lứa tuổi theo quy định;
Hiệu lực: từ 01/01/2026 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 2]
Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với hành vi điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh tiểu học, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh tiểu học không có hoặc không đủ người quản lý trên mỗi xe ô tô theo quy định tại khoản 3 Điều 46 của Luật Trật tự, an toàn giao thông đường bộ.
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 1 > Điểm c]
Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không lắp thiết bị ghi nhận hình ảnh người lái xe hoặc có lắp thiết bị ghi nhận hình ảnh người lái xe nhưng không có tác dụng trong quá trình xe tham gia giao thông theo quy định hoặc làm sai lệch dữ liệu của thiết bị ghi nhận hình ảnh người lái xe lắp trên xe ô tô.
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 3 > Điểm a]
Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không có thiết bị giám sát hành trình hoặc có lắp thiết bị giám sát hành trình nhưng không có tác dụng trong quá trình xe tham gia giao thông theo quy định hoặc làm sai lệch dữ liệu của thiết bị giám sát hành trình lắp trên xe ô tô;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 27. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh > Khoản 4]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi quy định tại khoản 2, khoản 3 Điều này bị trừ điểm giấy phép lái xe 02 điểm.
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm a khoản 1 Điều 27 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng
- điểm b khoản 1 Điều 27 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2026–nay): xe ô tô; phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng
- điểm c khoản 1 Điều 27 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng
- khoản 2 Điều 27 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng; trừ 2 điểm giấy phép lái xe
- điểm a khoản 3 Điều 27 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng; trừ 2 điểm giấy phép lái xe

Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh khi không hướng dẫn các em ngồi đúng vị trí quy định trong xe là bao nhiêu?
````

### Answer

````text
Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh khi không hướng dẫn các em ngồi đúng vị trí quy định trong xe là từ 1.000.000 đồng đến 2.000.000 đồng (điểm a khoản 1 Điều 27 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no

## 7. B1-test-20261208T012350Z / A062 (group A)

- as_of: 2026-12-02

### Question

Chạy xe đạp điện mà không đội mũ bảo hiểm thì bị phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (123/2021/NĐ-CP)
5. Sửa đổi điểm g khoản 4 Điều 7 như sau: “g) Quay đầu xe tại nơi đường bộ giao nhau cùng mức với đường sắt; quay đầu xe tại nơi đường hẹp, đường dốc, đoạn đường cong tầm nhìn bị che khuất, nơi có biển báo hiệu có nội dung cấm quay đầu đối với loại phương tiện đang điều khiển; điều khiển xe rẽ trái tại nơi có biển báo hiệu có nội dung cấm rẽ trái đối với loại phương tiện đang điều khiển; điều khiển xe rẽ phải tại nơi có biển báo hiệu có nội dung cấm rẽ phải đối với loại phương tiện đang điều khiển;”.
6. Bổ sung điểm đ, điểm e vào sau điểm d khoản 4 Điều 8 như sau: “đ) Người điều khiển xe đạp máy (kể cả xe đạp điện) không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
e) Chở người ngồi trên xe đạp máy (kể cả xe đạp điện) không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật.”.
7. Sửa đổi khoản 6 Điều 11 như sau: “6. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người được chở trên xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy, xe đạp máy (kể cả xe đạp điện) thực hiện một trong các hành vi vi phạm sau đây:
a) Bám, kéo, đẩy xe khác, vật khác, dẫn dắt súc vật, mang vác vật cồng kềnh, đứng trên yên, giá đèo hàng hoặc ngồi trên tay lái;
b) Không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ.”.

[2] (100/2019/NĐ-CP)
đ) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông.
3. Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe lạng lách, đánh võng; đuổi nhau trên đường;
b) Đi xe bằng một bánh đối với xe đạp, xe đạp máy; đi xe bằng hai bánh đối với xe xích lô;
c) Đi vào khu vực cấm; đường có biển báo hiệu nội dung cấm đi vào đối với loại phương tiện đang điều khiển; đi ngược chiều đường của đường một chiều, đường có biển “Cấm đi ngược chiều”;
d) Người điều khiển xe đạp máy (kể cả xe đạp điện) không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
đ) Chở người ngồi trên xe đạp máy (kể cả xe đạp điện) không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật;
e) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu hoặc vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở.
4. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe đi vào đường cao tốc, trừ phương tiện phục vụ việc quản lý, bảo trì đường cao tốc;
b) Gây tai nạn giao thông không dừng lại, không giữ nguyên hiện trường, bỏ trốn không đến trình báo với cơ quan có thẩm quyền, không tham gia cấp cứu người bị nạn;
c) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 80 miligam/100 mililít máu hoặc vượt quá 0,4 miligam/1 lít khí thở;
d) Không chấp hành yêu cầu kiểm tra về nồng độ cồn của người thi hành công vụ.

[3] (168/2024/NĐ-CP)
b) Không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ.
6. Phạt tiền từ 500.000 đồng đến 1.000.000 đồng đối với cá nhân, từ 1.000.000 đồng đến 2.000.000 đồng đối với tổ chức thực hiện một trong các hành vi vi phạm sau đây:
a) Khi có điều kiện mà cố ý không cứu giúp người bị tai nạn giao thông đường bộ;
b) Lợi dụng việc xảy ra tai nạn giao thông đường bộ để hành hung, đe dọa, xúi giục, gây sức ép, làm mất trật tự, cản trở việc xử lý tai nạn giao thông đường bộ;
c) Cản trở người, phương tiện tham gia giao thông trên đường bộ; ném gạch, đất, đá, cát hoặc vật thể khác vào người, phương tiện đang tham gia giao thông trên đường bộ;
d) Chiếm dụng dải phân cách giữa của đường đôi làm nơi: bày, bán hàng hóa; để vật liệu xây dựng; để xe, trông, giữ xe.
7. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với cá nhân, từ 4.000.000 đồng đến 6.000.000 đồng đối với tổ chức thực hiện hành vi sử dụng trái phép lòng đường, vỉa hè để: họp chợ; kinh doanh dịch vụ ăn uống; bày, bán hàng hóa; sửa chữa phương tiện, máy móc, thiết bị; rửa xe; đặt, treo biển hiệu, biển quảng cáo.
8. Phạt tiền từ 2.000.000 đồng đến 4.000.000 đồng đối với cá nhân, từ 4.000.000 đồng đến 8.000.000 đồng đối với tổ chức cố ý thay đổi, xóa dấu vết hiện trường vụ tai nạn giao thông, trừ các hành vi vi phạm quy định tại điểm g khoản 4, khoản 8 Điều 6; điểm b khoản 5, điểm c khoản 9 Điều 7; điểm d khoản 5, điểm c khoản 8 Điều 8; điểm a khoản 4 Điều 9 của Nghị định này.
9. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với cá nhân, từ 6.000.000 đồng đến 10.000.000 đồng đối với tổ chức thực hiện hành vi bày, bán máy móc, thiết bị, vật tư hoặc sản xuất, gia công hàng hóa trên lòng đường, vỉa hè.

[4] (46/2016/NĐ-CP)
đ) Không nhường đường cho xe đi trên đường ưu tiên, đường chính từ bất kỳ hướng nào tới tại nơi đường giao nhau;
e) Xe đạp, xe đạp máy, xe xích lô chở quá số người quy định, trừ trường hợp chở người bệnh đi cấp cứu;
g) Xếp hàng hóa vượt quá giới hạn quy định, không bảo đảm an toàn, gây trở ngại giao thông, che khuất tầm nhìn của người điều khiển;
h) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông.
3. Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Điều khiển xe đạp, xe đạp máy buông cả hai tay; chuyển hướng đột ngột trước đầu xe cơ giới đang chạy; dùng chân điều khiển xe đạp, xe đạp máy;
b) Không chấp hành hiệu lệnh, chỉ dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
c) Người điều khiển hoặc người ngồi trên xe bám, kéo, đẩy xe khác, vật khác, mang vác vật cồng kềnh; điều khiển xe kéo theo xe khác, vật khác.
4. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Điều khiển xe lạng lách, đánh võng; đuổi nhau trên đường;
b) Đi xe bằng một bánh đối với xe đạp, xe đạp máy; đi xe bằng hai bánh đối với xe xích lô;
c) Gây tai nạn giao thông không dừng lại, không giữ nguyên hiện trường, bỏ trốn không đến trình báo với cơ quan có thẩm quyền, không tham gia cấp cứu người bị nạn;
d) Người điều khiển, người ngồi trên xe đạp máy không đội “mũ bảo hiểm cho
người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
đ) Chở người ngồi trên xe đạp máy không đội “mũ bảo hiểm cho người đi mô
tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật;

[5] (46/2016/NĐ-CP)
i) Người điều khiển, người ngồi trên xe không đội “mũ bảo hiểm cho người đi
mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
k) Chở người ngồi trên xe không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật;
l) Chở theo 02 (hai) người trên xe, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 14 tuổi, áp giải người có hành vi vi phạm pháp luật;
m) Điều khiển xe chạy dưới tốc độ tối thiểu trên những đoạn đường bộ có quy định tốc độ tối thiểu cho phép;
n) Người ngồi phía sau vòng tay qua người ngồi trước để điều khiển xe, trừ trường hợp chở trẻ em ngồi phía trước;
o) Người đang điều khiển xe sử dụng ô (dù), điện thoại di động, thiết bị âm thanh, trừ thiết bị trợ thính.
4. Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Chuyển hướng không giảm tốc độ hoặc không có tín hiệu báo hướng rẽ (trừ trường hợp điều khiển xe đi theo hướng cong của đoạn đường bộ ở nơi đường không giao nhau cùng mức);
b) Chở theo từ 03 (ba) người trở lên trên xe;
c) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;
d) Dừng xe, đỗ xe trên cầu;
đ) Điều khiển xe thành đoàn gây cản trở giao thông, trừ trường hợp được cơ quan có thẩm quyền cấp phép;
e) Điều khiển xe có liên quan trực tiếp đến vụ tai nạn giao thông mà không dừng lại, không giữ nguyên hiện trường, không tham gia cấp cứu người bị nạn, trừ hành vi vi phạm quy định tại Điểm c Khoản 7 Điều này;
g) Điều khiển xe không đi bên phải theo chiều đi của mình; đi không đúng phần đường, làn đường quy định hoặc điều khiển xe đi trên hè phố, trừ trường hợp điều khiển xe đi qua hè phố để vào nhà;
h) Vượt bên phải trong các trường hợp không được phép;

Chạy xe đạp điện mà không đội mũ bảo hiểm thì bị phạt nhiêu?
````

### Answer

````text
Hành vi chạy xe đạp điện mà không đội mũ bảo hiểm cho người đi mô tô, xe máy hoặc đội mũ bảo hiểm không cài quai đúng quy cách sẽ bị phạt tiền từ 400.000 đồng đến 600.000 đồng.
Căn cứ: điểm b khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 8. E11-test-20261208T020430Z / A065 (group A)

- as_of: 2026-12-02

### Question

Mức phạt hiện nay đối với việc sử dụng giấy đăng ký xe mô tô bị tẩy xóa hoặc không đúng số khung, số máy là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 2 > Điểm b]
Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Sử dụng chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) bị tẩy xóa; sử dụng chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) không đúng số khung, số động cơ (số máy) của xe hoặc không do cơ quan có thẩm quyền cấp;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 8 > Điểm e]
Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với cá nhân, từ 8.000.000 đến 12.000.000 đồng đối với tổ chức là chủ xe mô tô, xe gắn máy và các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Đưa phương tiện có chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) nhưng không do cơ quan có thẩm quyền cấp hoặc bị tẩy xóa tham gia giao thông; đưa phương tiện có chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) nhưng không đúng với số khung, số động cơ (số máy) của xe tham gia giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 8 > Điểm a]
Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với cá nhân, từ 8.000.000 đến 12.000.000 đồng đối với tổ chức là chủ xe mô tô, xe gắn máy và các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Tẩy xóa, sửa chữa hoặc giả mạo hồ sơ đăng ký xe nhưng chưa đến mức truy cứu trách nhiệm hình sự;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 5 > Điểm b]
Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại điểm a, điểm b khoản 2 Điều này trong trường hợp không có chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) hoặc sử dụng chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) không do cơ quan có thẩm quyền cấp, không đúng số khung, số động cơ (số máy) của xe hoặc bị tẩy xóa mà không chứng minh được nguồn gốc xuất xứ của phương tiện (không có giấy tờ, chứng nhận nguồn gốc xe, chứng nhận quyền sở hữu hợp pháp) thì bị tịch thu phương tiện.
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 8 > Điểm c]
Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với cá nhân, từ 8.000.000 đến 12.000.000 đồng đối với tổ chức là chủ xe mô tô, xe gắn máy và các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Khai báo không đúng sự thật hoặc sử dụng các giấy tờ, tài liệu giả để được cấp lại biển số xe, chứng nhận đăng ký xe nhưng chưa đến mức bị truy cứu trách nhiệm hình sự;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 6 > Điểm b]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các biện pháp khắc phục hậu quả sau đây:
Thực hiện hành vi quy định tại điểm b khoản 2 Điều này buộc nộp lại chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) đã bị tẩy xóa.
Hiệu lực: từ 01/01/2025 đến nay

[7] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 18 > Điểm b]
Ngoài việc bị phạt tiền, cá nhân, tổ chức thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung như sau:
Thực hiện hành vi quy định tại điểm đ, điểm e khoản 8; điểm đ khoản 9; điểm a khoản 12 Điều này trong trường hợp không có chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) hoặc có chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe) nhưng không do cơ quan có thẩm quyền cấp, không đúng số khung, số động cơ (số máy) của xe hoặc bị tẩy xóa (kể cả rơ moóc và sơ mi rơ moóc) mà không chứng minh được nguồn gốc xuất xứ của phương tiện (không có giấy tờ, chứng nhận nguồn gốc xe, chứng nhận quyền sở hữu hợp pháp) thì bị tịch thu phương tiện;
Hiệu lực: từ 01/01/2025 đến nay

[8] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 8 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm a, điểm b, điểm c khoản 2 Điều này bị trừ điểm giấy phép lái xe 02 điểm;
Hiệu lực: từ 01/01/2025 đến nay

[9] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 19 > Điểm i]
Ngoài việc bị áp dụng hình thức xử phạt, cá nhân, tổ chức thực hiện hành vi vi phạm còn bị áp dụng các biện pháp khắc phục hậu quả sau đây:
Thực hiện hành vi quy định tại điểm e khoản 8, điểm đ khoản 9 Điều này buộc nộp lại chứng nhận đăng ký xe (hoặc bản sao chứng nhận đăng ký xe có chứng thực kèm theo bản gốc giấy biên nhận của tổ chức tín dụng, chi nhánh ngân hàng nước ngoài trong trường hợp tổ chức tín dụng, chi nhánh ngân hàng nước ngoài giữ bản gốc chứng nhận đăng ký xe), giấy chứng nhận, tem kiểm định an toàn kỹ thuật và bảo vệ môi trường của xe bị tẩy xóa;
Hiệu lực: từ 01/01/2025 đến nay

[10] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 32. Xử phạt, trừ điểm giấy phép lái xe đối với chủ phương tiện vi phạm quy định liên quan đến giao thông đường bộ > Khoản 21 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, cá nhân, tổ chức thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm đ, điểm g, điểm m khoản 7; điểm đ, điểm e khoản 8; điểm b, điểm c, điểm d, điểm đ khoản 9; điểm a, điểm b, điểm đ khoản 11; điểm a khoản 12; điểm c khoản 13; điểm đ, điểm h khoản 14 Điều này trong trường hợp chủ phương tiện là người trực tiếp điều khiển phương tiện còn bị trừ điểm giấy phép lái xe 02 điểm;
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm b khoản 2 Điều 14 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng; trừ 2 điểm giấy phép lái xe
- điểm a khoản 8 Điều 32 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): mọi đối tượng; phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng; tổ chức: phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng
- điểm c khoản 8 Điều 32 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): mọi đối tượng; phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng; tổ chức: phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng
- điểm e khoản 8 Điều 32 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): mọi đối tượng; phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng; tổ chức: phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng

Mức phạt hiện nay đối với việc sử dụng giấy đăng ký xe mô tô bị tẩy xóa hoặc không đúng số khung, số máy là bao nhiêu?
````

### Answer

````text
Mức phạt hiện nay đối với việc sử dụng giấy đăng ký xe mô tô bị tẩy xóa hoặc không đúng số khung, số máy là từ 2.000.000 đồng đến 3.000.000 đồng và bị trừ 2 điểm giấy phép lái xe theo điểm b khoản 2, điểm a khoản 8 Điều 14 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 9. B1-test-20261208T012350Z / A090 (group A)

- as_of: 2026-12-02

### Question

Đi bộ vô đường cao tốc thì bị phạt nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (46/2016/NĐ-CP)
e) Đi vào đường cấm, khu vực cấm; đi ngược chiều đường của đường một chiều, đường có biển “Cấm đi ngược chiều”.
5. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe đi vào đường cao tốc, trừ phương tiện phục vụ việc quản lý, bảo trì đường cao tốc.
6. Ngoài việc bị phạt tiền, người điều khiển phương tiện tái phạm hoặc vi phạm nhiều lần hành vi quy định tại Điểm a, Điểm b Khoản 4 Điều này còn bị áp dụng hình thức xử phạt bổ sung tịch thu phương tiện.
Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Cảnh cáo hoặc phạt tiền từ 50.000 đồng đến 60.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định, trừ hành vi vi phạm quy định tại Điểm b Khoản 2 Điều này;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường;
c) Không chấp hành hiệu lệnh của người điều khiển giao thông, người kiểm soát giao thông.
2. Phạt tiền từ 60.000 đồng đến 80.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Mang, vác vật cồng kềnh gây cản trở giao thông;
b) Vượt qua dải phân cách; đi qua đường không đúng nơi quy định hoặc không bảo đảm an toàn;
c) Đu, bám vào phương tiện giao thông đang chạy.
3. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người đi bộ đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người điều khiển, dẫn dắt súc vật, điều khiển xe súc vật kéo vi phạm quy tắc giao thông đường bộ
1. Cảnh cáo hoặc phạt tiền từ 50.000 đồng đến 60.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không nhường đường theo quy định, không báo hiệu bằng tay khi chuyển hướng;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường;
c) Không đủ dụng cụ đựng chất thải của súc vật hoặc không dọn sạch chất thải của súc vật thải ra đường, hè phố.
2. Phạt tiền từ 60.000 đồng đến 80.000 đồng đối với một trong các hành vi vi phạm sau đây:

[2] (168/2024/NĐ-CP)
4. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Gây tai nạn giao thông không dừng ngay phương tiện, không giữ nguyên hiện trường, không trợ giúp người bị nạn, không ở lại hiện trường hoặc không đến trình báo ngay với cơ quan công an, Ủy ban nhân dân nơi gần nhất;
b) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 80 miligam/100 mililít máu hoặc vượt quá 0,4 miligam/1 lít khí thở;
c) Không chấp hành yêu cầu kiểm tra về nồng độ cồn của người thi hành công vụ;
d) Người điều khiển xe đạp máy không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
đ) Chở người ngồi trên xe đạp máy không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật.
5. Phạt tiền từ 800.000 đồng đến 1.200.000 đồng đối với người điều khiển xe đi vào đường cao tốc, trừ phương tiện phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định; vượt qua dải phân cách; đi qua đường không đúng nơi quy định; đi qua đường không có tín hiệu bằng tay theo quy định;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại điểm a khoản 2 Điều này;
c) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông.
2. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc;

[3] (100/2019/NĐ-CP)
5. Ngoài việc bị phạt tiền, người điều khiển phương tiện tái phạm hoặc vi phạm nhiều lần hành vi quy định tại điểm a, điểm b khoản 3 Điều này còn bị áp dụng hình thức xử phạt bổ sung tịch thu phương tiện.
Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định; vượt qua dải phân cách; đi qua đường không đúng nơi quy định hoặc không bảo đảm an toàn;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 2 Điều này;
c) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
d) Mang, vác vật cồng kềnh gây cản trở giao thông;
đ) Đu, bám vào phương tiện giao thông đang chạy.
2. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người đi bộ đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người điều khiển, dẫn dắt súc vật, điều khiển xe súc vật kéo vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không nhường đường theo quy định, không báo hiệu bằng tay khi chuyển hướng;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 3 Điều này;
c) Không đủ dụng cụ đựng chất thải của súc vật hoặc không dọn sạch chất thải của súc vật thải ra đường, hè phố;
d) Điều khiển, dẫn dắt súc vật đi không đúng phần đường quy định, đi vào đường cấm, khu vực cấm, đi vào phần đường của xe cơ giới;
đ) Để súc vật đi trên đường bộ không bảo đảm an toàn cho người và phương tiện đang tham gia giao thông;
e) Đi dàn hàng ngang từ 02 xe trở lên;
g) Để súc vật kéo xe mà không có người điều khiển;
h) Điều khiển xe không có báo hiệu theo quy định.

[4] (168/2024/NĐ-CP)
e) Không tuân thủ các quy định khi vào hoặc ra đường cao tốc; điều khiển xe chạy ở làn dừng xe khẩn cấp hoặc phần lề đường của đường cao tốc; không tuân thủ quy định về khoảng cách an toàn đối với xe chạy liền trước khi chạy trên đường cao tốc;
g) Không nhường đường hoặc gây cản trở xe được quyền ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ;
h) Chuyển làn đường không đúng nơi cho phép hoặc không có tín hiệu báo trước khi chạy trên đường cao tốc hoặc chuyển làn đường không đúng quy định “mỗi lần chuyển làn đường chỉ được phép chuyển sang một làn đường liền kề”;
i) Không giảm tốc độ (hoặc dừng lại) và nhường đường khi điều khiển xe đi từ đường không ưu tiên ra đường ưu tiên, từ đường nhánh ra đường chính.
7. Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu hoặc vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở;
b) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
c) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;
d) Đi ngược chiều của đường một chiều, đi ngược chiều trên đường có biển “Cấm đi ngược chiều”, trừ các hành vi vi phạm quy định tại điểm đ khoản 9 Điều này và các trường hợp xe ưu tiên đang đi làm nhiệm vụ khẩn cấp theo quy định.
8. Phạt tiền từ 14.000.000 đồng đến 16.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:

[5] (100/2019/NĐ-CP)
2. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
b) Dắt súc vật chạy theo khi đang điều khiển hoặc ngồi trên phương tiện giao thông đường bộ;
c) Xếp hàng hóa trên xe vượt quá giới hạn quy định.
3. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển, dẫn dắt súc vật, điều khiển xe súc vật kéo đi vào đường cao tốc trái quy định.
Điều 11. Xử phạt các hành vi vi phạm khác về quy tắc giao thông đường bộ
1. Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với người được chở trên xe đạp, xe đạp máy sử dụng ô (dù).
2. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với cá nhân thực hiện một trong các hành vi vi phạm sau đây:
a) Tập trung đông người trái phép, nằm, ngồi trên đường bộ gây cản trở giao thông;
b) Đá bóng, đá cầu, chơi cầu lông hoặc các hoạt động thể thao khác trái phép trên đường bộ; sử dụng bàn trượt, pa-tanh, các thiết bị tương tự trên phần đường xe chạy;
c) Người được chở trên xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy sử dụng ô (dù);
d) Người được chở trên xe đạp, xe đạp máy bám, kéo, đẩy xe khác, vật khác, mang vác vật cồng kềnh.
3. Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người được chở trên xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy, xe đạp máy (kể cả xe đạp điện) không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ.
4. Phạt tiền từ 200.000 đồng đến 400.000 đồng đối với cá nhân, từ 400.000 đồng đến 800.000 đồng đối với tổ chức để vật che khuất biển báo, đèn tín hiệu giao thông.

Đi bộ vô đường cao tốc thì bị phạt nhiêu tiền?
````

### Answer

````text
Đi bộ vào đường cao tốc thì bị phạt tiền từ 400.000 đồng đến 600.000 đồng theo điểm a khoản 2 Điều 10 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 10. E11-test-20261208T020430Z / A052 (group A)

- as_of: 2026-12-02

### Question

Người điều khiển xe đạp hoặc xe đạp máy đi vào khu vực cấm hoặc đi ngược chiều trên đường một chiều bị phạt bao nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm c]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Đi vào khu vực cấm, đường có biển báo hiệu nội dung cấm đi vào đối với loại phương tiện đang điều khiển; đi ngược chiều đường của đường một chiều, đường có biển “Cấm đi ngược chiều”;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 4 > Điểm đ]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chở người ngồi trên xe đạp máy không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật.
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm o]
Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Xe đạp, xe đạp máy, xe xích lô chở quá số người quy định, trừ trường hợp chở người bệnh đi cấp cứu;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm p]
Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn nhưng chưa vượt quá 50 miligam/100 mililít máu hoặc chưa vượt quá 0,25 miligam/1 lít khí thở.
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm b]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Đi xe bằng một bánh đối với xe đạp, xe đạp máy; đi xe bằng hai bánh đối với xe xích lô;
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm o khoản 1 Điều 9 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe đạp, xe thô sơ; phạt tiền từ 100.000 đồng đến 200.000 đồng
- điểm p khoản 1 Điều 9 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe đạp, xe thô sơ; phạt tiền từ 100.000 đồng đến 200.000 đồng
- điểm b khoản 3 Điều 9 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe đạp, xe thô sơ; phạt tiền từ 300.000 đồng đến 400.000 đồng
- điểm c khoản 3 Điều 9 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe đạp, xe thô sơ; phạt tiền từ 300.000 đồng đến 400.000 đồng
- điểm đ khoản 4 Điều 9 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe đạp, xe thô sơ; phạt tiền từ 400.000 đồng đến 600.000 đồng

Người điều khiển xe đạp hoặc xe đạp máy đi vào khu vực cấm hoặc đi ngược chiều trên đường một chiều bị phạt bao nhiêu tiền?
````

### Answer

````text
Người điều khiển xe đạp hoặc xe đạp máy đi vào khu vực cấm hoặc đi ngược chiều trên đường một chiều bị phạt tiền từ 300.000 đồng đến 400.000 đồng theo điểm c khoản 3 Điều 9 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 11. E11-test-20261208T020430Z / A022 (group A)

- as_of: 2026-12-02

### Question

Người điều khiển xe ô tô chở hành khách chở người trên mui xe hoặc trong khoang chở hành lý thì bị phạt bao nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 6 > Điểm b]
Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Chở người trên mui xe, trong khoang chở hành lý của xe;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 2]
Phạt tiền từ 400.000 đồng đến 600.000 đồng trên mỗi người vượt quá quy định được phép chở của phương tiện nhưng tổng mức phạt tiền tối đa không vượt quá 75.000.000 đồng đối với người điều khiển xe ô tô chở hành khách, ô tô chở người (trừ xe buýt) thực hiện hành vi vi phạm chở quá số người quy định được phép chở của phương tiện, trừ các hành vi vi phạm quy định tại khoản 4 Điều này.
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 8a]
Phạt tiền từ 12.000.000 đồng đến 14.000.000 đồng đối với người điều khiển xe ô tô không kinh doanh vận tải hành khách nhưng chở người có thu tiền hoặc ký hợp đồng, nhận đặt chỗ để chở người trên xe.
Hiệu lực: từ 15/08/2026 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 2 > Điểm c]
Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Chở người trên mui xe;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 3 > Điểm e]
Phạt tiền từ 600.000 đồng đến 800.000 đồng đối với một trong các hành vi vi phạm sau đây:
Chở hành lý, hàng hóa vượt quá kích thước bao ngoài của xe;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 10 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm c, điểm d, điểm e khoản 3; điểm a, điểm b, điểm c, điểm d, điểm đ, điểm e, điểm g, điểm h, điểm i, điểm k, điểm m khoản 5; khoản 6; khoản 7 Điều này bị trừ điểm giấy phép lái xe 02 điểm;
Hiệu lực: từ 01/01/2025 đến nay

[7] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 10 > Điểm b]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại khoản 2, khoản 4 (trường hợp vượt trên 50% đến 100% số người quy định được phép chở của phương tiện) Điều này bị trừ điểm giấy phép lái xe 04 điểm;
Hiệu lực: từ 01/01/2025 đến nay

[8] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 10 > Điểm c]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi vi phạm quy định tại khoản 8, khoản 8a Điều này bị trừ điểm giấy phép lái xe 06 điểm;
Hiệu lực: từ 15/08/2026 đến nay

[9] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 13 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm b, điểm c, điểm đ khoản 2; điểm a khoản 3; khoản 4; khoản 5; điểm c, điểm d, điểm đ khoản 6 Điều này bị trừ điểm giấy phép lái xe (khi điều khiển xe ô tô) 02 điểm;
Hiệu lực: từ 01/01/2025 đến nay

[10] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 10 > Điểm d]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại khoản 2, khoản 4 (trường hợp vượt trên 100% số người quy định được phép chở của phương tiện) Điều này bị trừ điểm giấy phép lái xe 10 điểm.
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- khoản 2 Điều 20 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm e khoản 3 Điều 20 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 600.000 đồng đến 800.000 đồng; trừ 2 điểm giấy phép lái xe
- điểm b khoản 6 Điều 20 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng; trừ 2 điểm giấy phép lái xe
- khoản 8a Điều 20 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): xe ô tô; phạt tiền từ 12.000.000 đồng đến 14.000.000 đồng; trừ 6 điểm giấy phép lái xe
- điểm c khoản 2 Điều 21 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe ô tô; phạt tiền từ 800.000 đồng đến 1.000.000 đồng; trừ 2 điểm giấy phép lái xe

Người điều khiển xe ô tô chở hành khách chở người trên mui xe hoặc trong khoang chở hành lý thì bị phạt bao nhiêu tiền?
````

### Answer

````text
Người điều khiển xe ô tô chở hành khách chở người trên mui xe hoặc trong khoang chở hành lý bị phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng và bị trừ 2 điểm giấy phép lái xe theo điểm b khoản 6 và điểm a khoản 10 Điều 20 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 12. B1-test-20261208T012350Z / D028 (group D)

- as_of: 2026-12-02

### Question

Khi chủ xe hoặc người lái xe cản trở việc di chuyển xe vi phạm khỏi vị trí dừng, đỗ và vẫn tiếp tục cản trở sau khi Cảnh sát giao thông áp dụng biện pháp tại khoản 1 Điều 73 Luật Trật tự, an toàn giao thông đường bộ, Cảnh sát giao thông có được cưỡng chế thi hành không?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (36/2024/QH15)
Điều 69. Di chuyển phương tiện vi phạm dừng, đỗ trên đường bộ gây cản trở, ùn tắc giao thông hoặc nguy cơ dẫn đến tai nạn giao thông đường bộ
1. Khi phát hiện phương tiện giao thông đường bộ vi phạm quy định dừng, đỗ trên đường bộ gây cản trở, ùn tắc giao thông hoặc nguy cơ dẫn đến tai nạn giao thông đường bộ nhưng người điều khiển phương tiện tham gia giao thông đường bộ, chủ phương tiện giao thông đường bộ không có mặt tại nơi xảy ra vi phạm hoặc có mặt nhưng không chấp hành yêu cầu của Cảnh sát giao thông thì Cảnh sát giao thông thực hiện việc di chuyển phương tiện vi phạm ra khỏi vị trí dừng, đỗ trên. Trường hợp không đủ điều kiện thực hiện thì Cảnh sát giao thông được thuê tổ chức, cá nhân thực hiện việc di chuyển phương tiện đó.
2. Khi người điều khiển phương tiện tham gia giao thông đường bộ hoặc chủ phương tiện giao thông đường bộ có hành vi cản trở, chống đối việc di chuyển phương tiện vi phạm ra khỏi vị trí dừng, đỗ thì Cảnh sát giao thông thực hiện các biện pháp quy định tại khoản 1 Điều 73 của Luật này, nếu người đó vẫn tiếp tục cản trở, chống đối thì Cảnh sát giao thông được cưỡng chế thi hành.
3. Người điều khiển phương tiện tham gia giao thông đường bộ hoặc chủ phương tiện giao thông đường bộ vi phạm phải trả chi phí cho việc di chuyển hoặc thuê di chuyển phương tiện đó.
4. Trong quá trình thực hiện việc di chuyển phương tiện theo quy định tại khoản 1 Điều này, Cảnh sát giao thông, tổ chức, cá nhân được thuê thực hiện việc di chuyển phương tiện phải có trách nhiệm bảo đảm an toàn cho phương tiện được di chuyển.
Điều 70. Trang bị, sử dụng phương tiện, thiết bị, vũ khí, công cụ hỗ trợ khi tuần tra, kiểm soát

[2] (15/2012/QH13)
5. Trong trường hợp khẩn cấp, cần khắc phục ngay hậu quả để kịp thời bảo vệ môi trường, bảo đảm giao thông thì cơ quan nơi người có thẩm quyền xử phạt đang thụ lý hồ sơ vụ vi phạm hành chính tổ chức thi hành biện pháp khắc phục hậu quả. Cá nhân, tổ chức vi phạm hành chính phải hoàn trả kinh phí cho cơ quan đã thực hiện biện pháp khắc phục hậu quả, nếu không hoàn trả thì bị cưỡng chế thực hiện.
Điều 86. Cưỡng chế thi hành quyết định xử phạt vi phạm hành chính
1. Cưỡng chế thi hành quyết định xử phạt được áp dụng trong trường hợp cá nhân, tổ chức bị xử phạt vi phạm hành chính không tự nguyện chấp hành quyết định xử phạt theo quy định tại Điều 73 của Luật này.
2. Các biện pháp cưỡng chế bao gồm:
a) Khấu trừ một phần lương hoặc một phần thu nhập, khấu trừ tiền từ tài khoản của cá nhân, tổ chức vi phạm;
b) Kê biên tài sản có giá trị tương ứng với số tiền phạt để bán đấu giá;
c) Thu tiền, tài sản khác của đối tượng bị cưỡng chế thi hành quyết định xử phạt vi phạm hành chính do cá nhân, tổ chức khác đang giữ trong trường hợp cá nhân, tổ chức sau khi vi phạm cố tình tẩu tán tài sản.
d) Buộc thực hiện biện pháp khắc phục hậu quả quy định tại khoản 1 Điều 28 của Luật này.
3. Chính phủ quy định cụ thể về cưỡng chế thi hành quyết định xử phạt vi phạm hành chính.
Điều 87. Thẩm quyền quyết định cưỡng chế
1. Những người sau đây có thẩm quyền ra quyết định cưỡng chế:
a) Chủ tịch Ủy ban nhân dân các cấp;

[3] (36/2024/QH15)
Điều 73. Ngăn chặn hành vi không chấp hành yêu cầu kiểm tra, kiểm soát, cản trở, chống người thi hành công vụ
1. Khi người tham gia giao thông đường bộ không chấp hành yêu cầu kiểm tra, kiểm soát, có hành vi cản trở, chống người thi hành công vụ thì người thi hành công vụ thực hiện các biện pháp sau đây:
a) Giải thích cho người vi phạm biết rõ về hành vi không chấp hành yêu cầu kiểm tra, kiểm soát, có hành vi cản trở, chống người thi hành công vụ; quyền và trách nhiệm của người vi phạm; thuyết phục, yêu cầu chấm dứt ngay hành vi vi phạm, chấp hành yêu cầu kiểm tra, kiểm soát;
b) Áp dụng các biện pháp ngăn chặn theo quy định của pháp luật trong trường hợp người vi phạm cản trở, không chấp hành yêu cầu kiểm tra, kiểm soát của người thi hành công vụ;
c) Trường hợp người vi phạm có hành vi chống người thi hành công vụ thì tùy theo tình huống, tính chất, mức độ nguy hiểm của hành vi, người thi hành công vụ được sử dụng vũ lực, công cụ hỗ trợ hoặc vũ khí theo quy định của pháp luật để ngăn chặn hành vi vi phạm và phòng vệ chính đáng.
2. Trường hợp người điều khiển phương tiện tham gia giao thông đường bộ không chấp hành tín hiệu, hiệu lệnh dừng phương tiện và bỏ chạy thì người thi hành công vụ được thực hiện quyền truy đuổi để ngăn chặn và xử lý hành vi vi phạm.
Điều 74. Chỉ huy, điều khiển giao thông đường bộ
1. Chỉ huy giao thông đường bộ là tổng hợp các hoạt động thu thập, phân tích, đánh giá các yếu tố có liên quan để đưa ra các giải pháp điều hành hoạt động giao thông đường bộ trật tự, an toàn, thông suốt, được thực hiện thông qua người có thẩm quyền chỉ huy giao thông; trung tâm chỉ huy giao thông; thiết bị thông minh hỗ trợ chỉ huy, điều khiển giao thông đường bộ.
2. Điều khiển giao thông đường bộ là hoạt động trực tiếp hướng dẫn giao thông đường bộ bảo đảm trật tự, an toàn, thông suốt, được thực hiện thông qua người điều khiển giao thông; thông báo, thực hiện phương án phân luồng giao thông tạm thời; quản lý vận hành, khai thác hệ thống đèn tín hiệu giao thông, các báo hiệu đường bộ khác, thiết bị thông minh hỗ trợ chỉ huy, điều khiển giao thông đường bộ.

[4] (67/2020/QH14)
42. Bổ sung khoản 3 vào sau khoản 2 Điều 81 như sau: “3. Tang vật, phương tiện vi phạm hành chính đã có quyết định tịch thu được xử lý theo quy định của pháp luật về quản lý, sử dụng tài sản công.”.
43. Sửa đổi, bổ sung khoản 1 Điều 86 như sau: “1. Cưỡng chế thi hành quyết định xử phạt được áp dụng trong các trường hợp sau đây:
a) Cá nhân, tổ chức bị xử phạt vi phạm hành chính không tự nguyện chấp hành quyết định xử phạt theo quy định tại Điều 73 của Luật này;
b) Cá nhân, tổ chức vi phạm hành chính không tự nguyện hoàn trả kinh phí cho cơ quan đã thực hiện biện pháp khắc phục hậu quả theo quy định tại khoản 5 Điều 85 của Luật này.”.

[5] (88/2025/QH15)
15. Sửa đổi, bổ sung khoản 1 Điều 71 như sau: “1. Trường hợp cá nhân, tổ chức bị xử phạt vi phạm hành chính không có điều kiện chấp hành quyết định xử phạt tại nơi cơ quan của người ra quyết định xử phạt đóng trụ sở, thì quyết định được chuyển đến cơ quan cùng cấp nơi cá nhân cư trú, tổ chức đóng trụ sở để tổ chức thi hành; nếu nơi cá nhân cư trú, tổ chức đóng trụ sở không có cơ quan cùng cấp thì quyết định xử phạt được chuyển đến Ủy ban nhân dân cấp xã để tổ chức thi hành.”.
16. Sửa đổi, bổ sung Điều 87 như sau: “Điều 87. Thẩm quyền quyết định cưỡng chế
1. Những người sau đây có thẩm quyền ra quyết định cưỡng chế:
a) Người có thẩm quyền xử phạt vi phạm hành chính là cấp trưởng hoặc người đứng đầu cơ quan, đơn vị được quy định tại các điểm a, b, c, đ, e, h, i, k, l, m và n khoản 1 Điều 37a của Luật này và Kiểm toán trưởng Kiểm toán nhà nước có thẩm quyền cưỡng chế đối với quyết định xử phạt vi phạm hành chính của mình hoặc của cấp dưới ban hành.
Thẩm quyền cưỡng chế đối với quyết định xử phạt vi phạm hành chính của Trưởng đoàn kiểm toán được thực hiện theo quy định của Ủy ban Thường vụ Quốc hội;
b) Người có thẩm quyền thuộc cơ quan tiếp nhận quyết định xử phạt để tổ chức thi hành ra quyết định cưỡng chế hoặc báo cáo cấp trên của mình ra quyết định cưỡng chế thi hành quyết định xử phạt vi phạm hành chính.
2. Người có thẩm quyền cưỡng chế quy định tại khoản 1 Điều này có thể giao quyền cho cấp phó. Việc giao quyền được thể hiện bằng quyết định, trong đó xác định rõ phạm vi, nội dung, thời hạn giao quyền. Cấp phó được giao quyền phải chịu trách nhiệm trước cấp trưởng và trước pháp luật về việc thực hiện quyền được giao. Người được giao quyền không được giao quyền cho người khác.”.

Khi chủ xe hoặc người lái xe cản trở việc di chuyển xe vi phạm khỏi vị trí dừng, đỗ và vẫn tiếp tục cản trở sau khi Cảnh sát giao thông áp dụng biện pháp tại khoản 1 Điều 73 Luật Trật tự, an toàn giao thông đường bộ, Cảnh sát giao thông có được cưỡng chế thi hành không?
````

### Answer

````text
Có. Trường hợp chủ xe hoặc người lái xe cản trở việc di chuyển xe vi phạm khỏi vị trí dừng, đỗ và vẫn tiếp tục cản trở sau khi Cảnh sát giao thông đã áp dụng biện pháp tại khoản 1 Điều 73 Luật Trật tự, an toàn giao thông đường bộ, Cảnh sát giao thông được cưỡng chế thi hành theo khoản 2 Điều 69 Luật 36/2024/QH15.
````

human: faithful yes/no

## 13. B1-test-20261208T012350Z / A087 (group A)

- as_of: 2026-12-02

### Question

Người lái xe ô tô chở hành khách vi phạm khi vận chuyển hàng hóa nguy hiểm hoặc có mùi hôi thối ảnh hưởng đến sức khỏe hành khách thì bị phạt tiền bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
Điều 26. Xử phạt người điều khiển xe ô tô thực hiện hành vi vi phạm quy định về vận chuyển chất gây ô nhiễm môi trường, hàng nguy hiểm
1. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Vận chuyển hàng nguy hiểm mà dừng xe, đỗ xe ở nơi đông người, khu dân cư, công trình quan trọng; không có báo hiệu hàng nguy hiểm theo quy định, trừ các hành vi vi phạm quy định tại khoản 2 Điều này;
b) Vận chuyển các chất gây ô nhiễm môi trường không theo đúng quy định về bảo vệ môi trường, trừ các hành vi vi phạm quy định tại khoản 2 Điều này.
2. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với hành vi vận chuyển hàng nguy hiểm không có giấy phép hoặc có nhưng không thực hiện đúng quy định trong giấy phép, trừ các hành vi vi phạm quy định tại điểm a khoản 6 Điều 23 Nghị định này.
3. Ngoài việc bị phạt tiền, người điều khiển phương tiện thực hiện hành vi vi phạm quy định tại khoản 1, khoản 2 Điều này còn bị áp dụng hình thức xử phạt bổ sung tước quyền sử dụng Giấy phép lái xe từ 01 tháng đến 03 tháng.
4. Ngoài việc bị áp dụng hình thức xử phạt, người thực hiện hành vi vi phạm quy định tại khoản 1, khoản 2 Điều này nếu gây ô nhiễm môi trường còn bị áp dụng các biện pháp khắc phục hậu quả: Buộc phải thực hiện các biện pháp khắc phục tình trạng ô nhiễm môi trường do vi phạm hành chính gây ra.
Điều 27. Xử phạt người điều khiển xe vệ sinh môi trường, xe ô tô chở phế thải, vật liệu rời và xe chở hàng khác thực hiện hành vi vi phạm quy định về hoạt động vận tải trong đô thị
1. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với hành vi điều khiển xe không chạy đúng tuyến, phạm vi, thời gian quy định.
2. Ngoài việc bị phạt tiền, người điều khiển phương tiện thực hiện hành vi vi phạm quy định tại khoản 1 Điều này còn bị áp dụng hình thức xử phạt bổ sung tước quyền sử dụng Giấy phép lái xe từ 01 tháng đến 03 tháng.
Điều 28. Xử phạt các hành vi vi phạm quy định về vận tải đường bộ, dịch vụ hỗ trợ vận tải đường bộ

[2] (168/2024/NĐ-CP)
2. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với cá nhân, từ 2.000.000 đồng đến 4.000.000 đồng đối với tổ chức kinh doanh vận tải, dịch vụ hỗ trợ vận tải thực hiện một trong các hành vi vi phạm sau đây:
a) Không đánh số thứ tự ghế ngồi, giường nằm trên xe ô tô chở hành khách theo quy định;
b) Sử dụng xe ô tô kinh doanh vận tải hành khách theo tuyến cố định, xe ô tô kinh doanh vận tải hành khách bằng xe buýt không có chỗ ưu tiên cho người khuyết tật, người cao tuổi và phụ nữ mang thai theo quy định;
c) Sử dụng xe ô tô kinh doanh vận tải hành khách không có hướng dẫn cho hành khách về an toàn giao thông, thoát hiểm khi xảy ra sự cố trên xe theo quy định;
d) Không bố trí người áp tải trên xe vận chuyển hàng hóa nguy hiểm đối với những trường hợp quy định phải có người áp tải;
đ) Không cấp lệnh vận chuyển, giấy vận tải cho lái xe hoặc cấp lệnh vận chuyển, giấy vận tải nhưng không đúng theo quy định (đối với loại xe quy định phải cấp lệnh vận chuyển, giấy vận tải);
e) Sử dụng xe vận chuyển hàng hóa nguy hiểm mà không làm sạch hoặc không bóc (xóa) biểu trưng nguy hiểm trên phương tiện khi không tiếp tục vận chuyển loại hàng hóa đó.
3. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với cá nhân, từ 4.000.000 đồng đến 6.000.000 đồng đối với tổ chức thực hiện hành vi vi phạm xếp hàng hóa lên mỗi xe ô tô (kể cả rơ moóc và sơ mi rơ moóc) vượt quá trọng tải (khối lượng hàng chuyên chở) cho phép tham gia giao thông được ghi trong giấy chứng nhận kiểm định an toàn kỹ thuật và bảo vệ môi trường của xe trên 50% đến 100%.
4. Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với cá nhân, từ 6.000.000 đồng đến 8.000.000 đồng đối với tổ chức kinh doanh vận tải, dịch vụ hỗ trợ vận tải thực hiện một trong các hành vi vi phạm sau đây:
a) Không cấp thẻ nhận dạng lái xe cho lái xe theo quy định;

[3] (100/2019/NĐ-CP)
p) Điều khiển xe ô tô kinh doanh vận tải hành khách không lắp camera theo quy định (đối với loại xe có quy định phải lắp camera) hoặc có lắp camera nhưng không ghi, không lưu trữ được hành ảnh trên xe (kể cả người lái xe) trong quá trình xe tham gia giao thông theo quy định;
q) Điều khiển xe vận chuyển khách du lịch, xe vận chuyển hành khách theo hợp đồng sử dụng hợp đồng điện tử không có thiết bị để truy cập được nội dung của hợp đồng điện tử và danh sách hành khách hoặc có nhưng không cung cấp cho lực lượng chức năng khi có yêu cầu, chở người không có tên trong danh sách hành khách hoặc vận chuyển không đúng đối tượng theo quy định (đối với xe kinh doanh vận tải hành khách theo hợp đồng vận chuyển học sinh, sinh viên, cán bộ công nhân viên đi học, đi làm việc).
6. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Vận chuyển hàng nguy hiểm, hàng độc hại, dễ cháy, dễ nổ hoặc động vật, hàng hóa khác có ảnh hưởng đến sức khỏe của hành khách trên xe chở hành khách;
b) Chở người trên mui xe, nóc xe, trong khoang chở hành lý của xe;
c) Hành hung hành khách;
d) Điều khiển xe ô tô quá thời gian quy định tại khoản 1 Điều 65 của Luật giao thông đường bộ;
đ) Điều khiển xe tham gia kinh doanh vận tải hành khách có gắn thiết bị giám sát hành trình của xe nhưng thiết bị không hoạt động theo quy định hoặc sử dụng biện pháp kỹ thuật, trang thiết bị ngoại vi, các biện pháp khác làm sai lệch dữ liệu của thiết bị giám sát hành trình của xe ô tô;
e) Điều khiển xe chở hành khách liên vận quốc tế không có hoặc không gắn ký hiệu phân biệt quốc gia, phù hiệu liên vận theo quy định hoặc có nhưng đã hết giá trị sử dụng hoặc sử dụng phù hiệu không do cơ quan có thẩm quyền cấp.
7. Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Đón, trả hành khách trên đường cao tốc;
b) Điều khiển xe chở hành khách không có hoặc không gắn phù hiệu (biển hiệu) theo quy định hoặc có nhưng đã hết giá trị sử dụng hoặc sử dụng phù hiệu (biển hiệu) không do cơ quan có thẩm quyền cấp.

[4] (100/2019/NĐ-CP)
2. Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Mang hóa chất độc hại, chất dễ cháy, nổ, hàng nguy hiểm hoặc hàng cấm lưu thông trên xe khách;
b) Đu, bám vào thành xe; đứng, ngồi, nằm trên mui xe, nóc xe, trong khoang chở hành lý; tự ý mở cửa xe hoặc có hành vi khác không bảo đảm an toàn khi xe đang chạy.
3. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với hành vi đe dọa, xâm phạm sức khỏe của người khác đi trên xe, lái xe, nhân viên phục vụ trên xe.
4. Ngoài việc bị phạt tiền, người thực hiện hành vi vi phạm quy định tại điểm a khoản 2 Điều này còn bị áp dụng hình thức xử phạt bổ sung tịch thu hóa chất độc hại, chất dễ cháy, nổ, hàng nguy hiểm, hàng cấm lưu thông mang theo trên xe chở khách.
Điều 33. Xử phạt người điều khiển xe bánh xích; xe quá tải trọng, quá khổ giới hạn của cầu, đường (kể cả xe ô tô chở hành khách)
1. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với hành vi không thực hiện đúng quy định trong Giấy phép lưu hành, trừ các hành vi vi phạm quy định tại điểm a, điểm b khoản 3; điểm b, điểm c khoản 4 Điều này.
2. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với hành vi điều khiển xe mà tổng trọng lượng (khối lượng toàn bộ) của xe vượt quá tải trọng cho phép của cầu, đường trên 10% đến 20%, trừ trường hợp có Giấy phép lưu hành còn giá trị sử dụng.
3. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Chở hàng vượt khổ giới hạn của cầu, đường ghi trong Giấy phép lưu hành;
b) Điều khiển xe bánh xích tham gia giao thông không có Giấy phép lưu hành hoặc có Giấy phép lưu hành nhưng không còn giá trị sử dụng theo quy định hoặc lưu thông trực tiếp trên đường mà không thực hiện biện pháp bảo vệ đường theo quy định;
c) Điều khiển xe vượt quá khổ giới hạn của cầu, đường hoặc chở hàng vượt khổ giới hạn của cầu, đường tham gia giao thông, trừ trường hợp có Giấy phép lưu hành còn giá trị sử dụng;

[5] (168/2024/NĐ-CP)
h) Vận chuyển khách liên vận quốc tế theo tuyến cố định không có hoặc không mang theo lệnh vận chuyển, không có danh sách hành khách theo quy định hoặc chở người không có tên trong danh sách hành khách, trừ hành vi vi phạm quy định tại điểm b khoản 1 Điều 37 của Nghị định này;
i) Chở hành lý, hàng hóa vượt quá trọng tải theo thiết kế của xe;
k) Không sử dụng thẻ nhận dạng lái xe để đăng nhập thông tin theo quy định hoặc sử dụng thẻ nhận dạng lái xe của lái xe khác để đăng nhập thông tin khi điều khiển xe ô tô chở khách;
l) Điều khiển xe ô tô chở người từ 08 chỗ trở lên (không kể chỗ của người lái xe) kinh doanh vận tải hành khách không lắp thiết bị ghi nhận hình ảnh người lái xe hoặc có lắp thiết bị ghi nhận hình ảnh người lái xe nhưng không có tác dụng trong quá trình xe tham gia giao thông theo quy định hoặc làm sai lệch dữ liệu của thiết bị ghi nhận hình ảnh người lái xe lắp trên xe ô tô;
m) Điều khiển xe vận tải hành khách theo hợp đồng sử dụng hợp đồng điện tử không có thiết bị để truy cập được nội dung của hợp đồng điện tử và danh sách hành khách hoặc có nhưng không cung cấp cho lực lượng chức năng khi có yêu cầu, chở người không có tên trong danh sách hành khách hoặc vận chuyển không đúng đối tượng theo quy định (đối với xe kinh doanh vận tải hành khách theo hợp đồng vận chuyển trẻ em mầm non, học sinh, sinh viên, cán bộ, công chức, viên chức, công nhân).
6. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Vận chuyển hàng hóa nguy hiểm, hàng độc hại, dễ cháy, dễ nổ, động vật, hàng có mùi hôi thối hoặc hàng hóa khác ảnh hưởng đến sức khỏe của hành khách trên xe;
b) Chở người trên mui xe, trong khoang chở hành lý của xe;
c) Đe dọa, xúc phạm, tranh giành, lôi kéo hành khách; đe doạ, cưỡng ép hành khách sử dụng dịch vụ ngoài ý muốn; chuyển tải, xuống khách hoặc các hành vi khác nhằm trốn tránh phát hiện xe chở quá tải, quá số người theo quy định của pháp luật;

Người lái xe ô tô chở hành khách vi phạm khi vận chuyển hàng hóa nguy hiểm hoặc có mùi hôi thối ảnh hưởng đến sức khỏe hành khách thì bị phạt tiền bao nhiêu?
````

### Answer

````text
Người lái xe ô tô chở hành khách vận chuyển hàng hóa nguy hiểm hoặc có mùi hôi thối ảnh hưởng đến sức khỏe hành khách bị phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng theo điểm a khoản 6 Điều 37 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 14. E3-test-20261208T012721Z / A068 (group A)

- as_of: 2026-12-02

### Question

Chạy xe máy leo lên vỉa hè không phải để vô nhà thì bị phạt nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm đ]
Phạt tiền từ 600.000 đồng đến 800.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Đỗ, để xe ở vỉa hè trái phép.
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 12. Xử phạt, trừ điểm giấy phép lái xe các hành vi vi phạm khác về quy tắc giao thông đường bộ; sử dụng lòng đường, vỉa hè vào mục đích khác > Khoản 12]
Phạt tiền từ 10.000.000 đồng đến 15.000.000 đồng đối với cá nhân, từ 20.000.000 đồng đến 30.000.000 đồng đối với tổ chức thực hiện hành vi sử dụng tạm thời lòng đường, vỉa hè vào mục đích khác (theo quy định phải có giấy phép) mà không có giấy phép hoặc có giấy phép nhưng đã hết giá trị sử dụng hoặc thực hiện không đúng nội dung ghi trong giấy phép.
Hiệu lực: từ 01/01/2025 đến nay

[3] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 34. Phân loại phương tiện giao thông đường bộ > Khoản 1]
Xe cơ giới bao gồm:
a) Xe ô tô gồm: xe có từ bốn bánh trở lên chạy bằng động cơ, được thiết kế, sản xuất để hoạt động trên đường bộ, không chạy trên đường ray, dùng để chở người, hàng hóa, kéo rơ moóc, kéo sơ mi rơ moóc hoặc được kết cấu để thực hiện chức năng, công dụng đặc biệt, có thể được nối với đường dây dẫn điện; xe ba bánh có khối lượng bản thân lớn hơn 400 kg; xe ô tô không bao gồm xe chở người bốn bánh có gắn động cơ và xe chở hàng bốn bánh có gắn động cơ;
b) Rơ moóc là xe không có động cơ để di chuyển, được thiết kế, sản xuất để hoạt động trên đường bộ, được kéo bởi xe ô tô; phần chủ yếu của khối lượng toàn bộ rơ moóc không đặt lên xe kéo;
c) Sơ mi rơ moóc là xe không có động cơ để di chuyển, được thiết kế, sản xuất để hoạt động trên đường bộ; được kéo bởi xe ô tô đầu kéo và có một phần đáng kể khối lượng toàn bộ đặt lên xe ô tô đầu kéo;
d) Xe chở người bốn bánh có gắn động cơ là xe có từ bốn bánh trở lên, chạy bằng động cơ, được thiết kế, sản xuất để hoạt động trên đường bộ, có kết cấu để chở người, vận tốc thiết kế không lớn hơn 30 km/h, số người cho phép chở tối đa 15 người (không kể người lái xe);
đ) Xe chở hàng bốn bánh có gắn động cơ là xe có từ bốn bánh trở lên, chạy bằng động cơ, được thiết kế, sản xuất để hoạt động trên đường bộ, có kết cấu để chở hàng, có phần động cơ và thùng hàng lắp trên cùng một khung xe, có tối đa hai hàng ghế và chở tối đa 05 người (không kể người lái xe), vận tốc thiết kế không lớn hơn 60 km/h và khối lượng bản thân không lớn hơn 550 kg; trường hợp xe sử dụng động cơ điện thì có công suất động cơ không lớn hơn 15 kW;
e) Xe mô tô gồm: xe có hai hoặc ba bánh chạy bằng động cơ, được thiết kế, sản xuất để hoạt động trên đường bộ, trừ xe gắn máy; đối với xe ba bánh thì khối lượng bản thân không lớn hơn 400 kg;
g) Xe gắn máy là xe có hai hoặc ba bánh chạy bằng động cơ, được thiết kế, sản xuất để hoạt động trên đường bộ, có vận tốc thiết kế không lớn hơn 50 km/h; nếu động cơ dẫn động là động cơ nhiệt thì dung tích làm việc hoặc dung tích tương đương không lớn hơn 50 cm3; nếu động cơ dẫn động là động cơ điện thì công suất của động cơ không lớn hơn 04 kW; xe gắn máy không bao gồm xe đạp máy;
h) Xe tương tự các loại xe quy định tại khoản này.
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 6 > Điểm e]
Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không tuân thủ các quy định khi vào hoặc ra đường cao tốc; điều khiển xe chạy ở làn dừng xe khẩn cấp hoặc phần lề đường của đường cao tốc; không tuân thủ quy định về khoảng cách an toàn đối với xe chạy liền trước khi chạy trên đường cao tốc;
Hiệu lực: từ 01/01/2025 đến nay

[5] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 14. Vượt xe và nhường đường cho xe xin vượt]
1. Vượt xe là tình huống giao thông trên đường mà mỗi chiều đường xe chạy chỉ có một làn đường dành cho xe cơ giới, xe đi phía sau di chuyển sang bên trái để di chuyển lên trước xe phía trước. Trên đường có từ hai làn đường dành cho xe cơ giới cùng chiều trở lên được phân biệt bằng vạch kẻ đường, xe đi phía sau di chuyển lên trước xe phía trước thì áp dụng quy tắc sử dụng làn đường quy định tại Điều 13 của Luật này.
2. Khi vượt các xe phải vượt bên trái; trường hợp khi xe phía trước có tín hiệu rẽ trái hoặc đang rẽ trái hoặc khi xe chuyên dùng đang làm việc trên đường mà không thể vượt bên trái thì được vượt về bên phải.
3. Xe xin vượt chỉ được vượt khi không có chướng ngại vật phía trước, không có xe chạy ngược chiều trong đoạn đường định vượt, xe chạy trước không có tín hiệu vượt xe khác, đã có tín hiệu rẽ phải và tránh về bên phải.
4. Khi có xe xin vượt, người điều khiển phương tiện tham gia giao thông đường bộ phía trước phải quan sát phần đường phía trước, nếu đủ điều kiện an toàn thì phải giảm tốc độ, có tín hiệu rẽ phải để báo hiệu cho người điều khiển phương tiện tham gia giao thông đường bộ phía sau biết được vượt và đi sát về bên phải của phần đường xe chạy cho đến khi xe sau đã vượt qua, không được cản trở đối với xe xin vượt. Trường hợp có chướng ngại vật hoặc không đủ điều kiện an toàn thì người điều khiển phương tiện tham gia giao thông đường bộ phía trước có tín hiệu rẽ trái để báo hiệu cho người điều khiển phương tiện tham gia giao thông đường bộ phía sau biết là chưa được vượt.
5. Xe xin vượt phải có báo hiệu nhấp nháy bằng đèn chiếu sáng phía trước hoặc còi, trừ loại xe thô sơ không có đèn chiếu sáng và còi, khi vượt xe phải có tín hiệu báo hướng chuyển, tín hiệu báo hướng chuyển được sử dụng, bảo đảm khoảng cách an toàn với xe phía trước và phía sau trong suốt quá trình vượt xe; trong đô thị và khu đông dân cư trong thời gian từ 22 giờ ngày hôm trước đến 05 giờ ngày hôm sau chỉ được báo hiệu xin vượt bằng đèn.
6. Không được vượt xe trong trường hợp sau đây:
a) Khi không bảo đảm các điều kiện quy định tại khoản 3 Điều này;
b) Trên cầu hẹp có một làn đường;
c) Đường cong có tầm nhìn bị hạn chế;
d) Trên đường hai chiều tại khu vực đỉnh dốc có tầm nhìn bị hạn chế;
đ) Nơi đường giao nhau, đường bộ giao nhau cùng mức với đường sắt;
e) Khi điều kiện thời tiết hoặc đường không bảo đảm an toàn cho việc vượt;
g) Khi gặp xe ưu tiên;
h) Ở phần đường dành cho người đi bộ qua đường;
i) Khi có người đi bộ, xe lăn của người khuyết tật qua đường;
k) Trong hầm đường bộ.
Hiệu lực: từ 01/01/2025 đến nay

Chạy xe máy leo lên vỉa hè không phải để vô nhà thì bị phạt nhiêu tiền?
````

### Answer

````text
Chạy xe máy leo lên vỉa hè không phải để vào nhà là hành vi sử dụng vỉa hè vào mục đích khác mà không được phép. Theo quy định, cá nhân vi phạm sẽ bị phạt tiền từ 10.000.000 đồng đến 15.000.000 đồng (nếu không có giấy phép hoặc thực hiện không đúng nội dung giấy phép). Căn cứ: khoản 12 Điều 12 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 15. B1-test-20261208T012350Z / B068 (group B)

- as_of: 2020-09-24

### Question

Ngày 24/09/2020, mức phạt đối với người điều khiển xe mô tô hoặc xe gắn máy dừng hoặc đỗ xe trong hầm đường bộ không đúng nơi quy định là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
b) Chạy xe trong hầm đường bộ không sử dụng đèn chiếu sáng gần;
c) Không tuân thủ các quy định về dừng xe, đỗ xe tại nơi đường bộ giao nhau cùng mức với đường sắt; dừng xe, đỗ xe trong phạm vi bảo vệ công trình đường sắt, phạm vi an toàn của đường sắt;
d) Quay đầu xe tại nơi đường bộ giao nhau cùng mức với đường sắt; quay đầu xe tại nơi đường hẹp, đường dốc, đoạn đường cong tầm nhìn bị che khuất, nơi có biển báo hiệu có nội dung cấm quay đầu đối với loại phương tiện đang điều khiển; điều khiển xe rẽ trái tại nơi có biển báo hiệu có nội dung cấm rẽ trái đối với loại phương tiện đang điều khiển; điều khiển xe rẽ phải tại nơi có biển báo hiệu có nội dung cấm rẽ phải đối với loại phương tiện đang điều khiển;
đ) Quay đầu xe ở phần đường dành cho người đi bộ qua đường, trên cầu, đầu cầu, ngầm, gầm cầu vượt, trừ khi có hiệu lệnh của người điều khiển giao thông hoặc chỉ dẫn của biển báo hiệu tạm thời hoặc tổ chức giao thông tại những khu vực này có bố trí nơi quay đầu xe;
e) Lùi xe ở đường một chiều, đường có biển “Cấm đi ngược chiều”, khu vực cấm dừng, trên phần đường dành cho người đi bộ qua đường, nơi đường bộ giao nhau, đường bộ giao nhau cùng mức với đường sắt, nơi tầm nhìn bị che khuất; lùi xe không quan sát hai bên và phía sau xe hoặc không có tín hiệu lùi xe.
5. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Lùi xe, quay đầu xe trong hầm đường bộ;
b) Không thực hiện biện pháp bảo đảm an toàn theo quy định khi phương tiện bị hư hỏng trên đoạn đường bộ giao nhau cùng mức với đường sắt;
c) Dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định; không có báo hiệu bằng đèn khẩn cấp, không đặt biển cảnh báo “Chú ý xe đỗ” (hoặc đèn cảnh báo) về phía sau xe khoảng cách đảm bảo an toàn khi dừng xe, đỗ xe trong hầm đường bộ trong trường hợp gặp sự cố kỹ thuật hoặc bất khả kháng khác buộc phải dừng xe, đỗ xe;

[2] (46/2016/NĐ-CP)
đ) Không tuân thủ các quy định về dừng xe, đỗ xe tại nơi đường bộ giao nhau cùng mức với đường sắt; dừng xe, đỗ xe trong phạm vi an toàn của đường sắt, trừ hành vi vi phạm quy định tại Điểm b Khoản 2, Điểm b Khoản 3 Điều 48 Nghị định này;
e) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
g) Không chấp hành hiệu lệnh đèn tín hiệu giao thông;
h) Không nhường đường hoặc gây cản trở xe được quyền ưu tiên đang phát tín hiệu ưu tiên đi làm nhiệm vụ;
i) Quay đầu xe tại nơi đường bộ giao nhau cùng mức với đường sắt.
5. Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Chạy xe trong hầm đường bộ không sử dụng đèn chiếu sáng; lùi xe, quay đầu xe trong hầm đường bộ;
b) Không thực hiện biện pháp bảo đảm an toàn theo quy định khi phương tiện bị hư hỏng trên đoạn đường bộ giao nhau cùng mức với đường sắt;
c) Dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định.
6. Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 50 miligam đến 80 miligam/100 mililít máu hoặc vượt quá 0,25 miligam đến 0,4 miligam/1 lít khí thở;
b) Gây tai nạn giao thông không dừng lại, không giữ nguyên hiện trường, bỏ trốn không đến trình báo với cơ quan có thẩm quyền, không tham gia cấp cứu người bị nạn;
c) Chạy quá tốc độ quy định trên 20 km/h;
d) Không tuân thủ các quy định về dừng xe, đỗ xe trên đường cao tốc; khi dừng xe, đỗ xe trên đường cao tốc không đặt ngay biển báo hiệu nguy hiểm theo quy định.
7. Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 80 miligam/100 mililít máu hoặc vượt quá 0,4 miligam/1 lít khí thở;

[3] (46/2016/NĐ-CP)
4. Phạt tiền từ 800.000 đồng đến 1.200.000 đồng, đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Chạy trong hầm đường bộ không sử dụng đèn chiếu sáng gần; lùi xe, quay đầu xe trong hầm đường bộ; vượt xe trong hầm đường bộ không đúng nơi quy định;
b) Đi vào đường cấm, khu vực cấm; đi ngược chiều của đường một chiều, đi ngược chiều trên đường có biển “Cấm đi ngược chiều”, trừ các hành vi vi phạm quy định tại Điểm a Khoản 8 Điều này và các xe ưu tiên đang đi làm nhiệm vụ khẩn cấp theo quy định;
c) Điều khiển xe không đi bên phải theo chiều đi của mình; đi không đúng phần đường hoặc làn đường quy định; điều khiển xe đi qua dải phân cách cứng ở giữa hai phần đường xe chạy; điều khiển xe đi trên hè phố, trừ trường hợp điều khiển xe đi qua hè phố để vào nhà;
d) Điều khiển xe chạy dưới tốc độ tối thiểu trên những đoạn đường bộ có quy định tốc độ tối thiểu cho phép;
đ) Dừng xe, đỗ xe, quay đầu xe trái quy định gây ùn tắc giao thông;
e) Xe không được quyền ưu tiên lắp đặt, sử dụng thiết bị phát tín hiệu của xe được quyền ưu tiên;
g) Không thực hiện biện pháp bảo đảm an toàn theo quy định khi xe ô tô bị hư hỏng ngay tại nơi đường bộ giao nhau cùng mức với đường sắt;
h) Không tuân thủ các quy định khi vào hoặc ra đường cao tốc; điều khiển xe chạy ở làn dừng xe khẩn cấp hoặc phần lề đường của đường cao tốc; chuyển làn đường không đúng nơi cho phép hoặc không có tín hiệu báo trước khi chạy trên đường cao tốc; quay đầu xe, lùi xe trên đường cao tốc; không tuân thủ quy định về khoảng cách an toàn đối với xe chạy liền trước khi chạy trên đường cao tốc;
i) Dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định.
5. Phạt tiền từ 1.200.000 đồng đến 2.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;
b) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông.

[4] (100/2019/NĐ-CP)
4. Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy dừng xe, đỗ xe trong phạm vi an toàn đường ngang, cầu chung; không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường khi đi qua đường ngang, cầu chung.
5. Phạt tiền từ 600.000 đồng đến 1.000.000 đồng đối với người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vượt rào chắn đường ngang, cầu chung khi chắn đang dịch chuyển; vượt đường ngang, cầu chung khi đèn đỏ đã bật sáng; không chấp hành hiệu lệnh, chỉ dẫn của nhân viên gác đường ngang, cầu chung khi đi qua đường ngang, cầu chung.
6. Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe ô tô, các loại xe tương tự xe ô tô, máy kéo, xe máy chuyên dùng dừng xe, đỗ xe quay đầu xe trong phạm vi an toàn đường ngang, cầu chung; không chấp hành hiệu lệnh, chỉ dẫn của biển báo hiệu, vạch kẻ đường khi đi qua đường ngang, cầu chung.
7. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển máy kéo, xe máy chuyên dùng vượt rào chắn đường ngang, cầu chung khi chắn đang dịch chuyển; vượt đường ngang, cầu chung khi đèn đỏ đã bật sáng; không chấp hành hiệu lệnh, chỉ dẫn của nhân viên gác đường ngang, cầu chung khi đi qua đường ngang, cầu chung.
8. Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với người điều khiển xe ô tô, các loại xe tương tự xe ô tô vượt rào chắn đường ngang, cầu chung khi chắn đang dịch chuyển; vượt đường ngang, cầu chung khi đèn đỏ đã bật sáng; không chấp hành hiệu lệnh, chỉ dẫn của nhân viên gác đường ngang, cầu chung khi đi qua đường ngang, cầu chung.
9. Phạt tiền từ 5.000.000 đồng đến 7.000.000 đồng đối với người điều khiển phương tiện giao thông đường bộ vi phạm một trong các hành vi sau đây:
a) Điều khiển phương tiện giao thông cơ giới đường bộ làm hỏng cần chắn, giàn chắn, các thiết bị khác tại đường ngang, cầu chung;

[5] (168/2024/NĐ-CP)
d) Không chấp hành yêu cầu kiểm tra về chất ma túy hoặc chất kích thích khác mà pháp luật cấm sử dụng của người thi hành công vụ;
đ) Lùi xe trên đường cao tốc; đi ngược chiều trên đường cao tốc; quay đầu xe trên đường cao tốc;
e) Vi phạm quy định tại điểm b khoản 8 Điều này mà gây tai nạn giao thông.
Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Không đi bên phải theo chiều đi của mình, đi không đúng phần đường quy định;
b) Dừng xe đột ngột; chuyển hướng không báo hiệu trước;
c) Không chấp hành hiệu lệnh hoặc chỉ dẫn của biển báo hiệu, vạch kẻ đường, trừ các hành vi vi phạm quy định tại điểm đ khoản 2, điểm c khoản 3 Điều này;
d) Vượt bên phải trong các trường hợp không được phép;
đ) Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường;
e) Chạy trong hầm đường bộ không bật đèn hoặc không có vật phát sáng báo hiệu; dừng xe, đỗ xe trong hầm đường bộ không đúng nơi quy định; quay đầu xe trong hầm đường bộ;
g) Điều khiển xe đạp, xe đạp máy đi dàn hàng ngang từ 03 xe trở lên, xe thô sơ khác đi dàn hàng ngang từ 02 xe trở lên;
h) Người điều khiển xe đạp, xe đạp máy sử dụng ô (dù), dùng tay cầm và sử dụng điện thoại hoặc các thiết bị điện tử khác; chở người ngồi trên xe đạp, xe đạp máy sử dụng ô (dù);
i) Điều khiển xe thô sơ trong thời gian từ 18 giờ ngày hôm trước đến 06 giờ ngày hôm sau không sử dụng đèn hoặc không có báo hiệu ở phía trước và phía sau xe;
k) Để xe ở lòng đường, vỉa hè trái phép; đỗ xe ở lòng đường gây cản trở giao thông, đỗ xe trên cầu gây cản trở giao thông;
l) Không tuân thủ các quy định về dừng xe, đỗ xe tại nơi đường bộ giao nhau cùng mức với đường sắt;

Ngày 24/09/2020, mức phạt đối với người điều khiển xe mô tô hoặc xe gắn máy dừng hoặc đỗ xe trong hầm đường bộ không đúng nơi quy định là bao nhiêu?
````

### Answer

````text
Ngày 24/09/2020, mức phạt đối với người điều khiển xe mô tô hoặc xe gắn máy dừng hoặc đỗ xe trong hầm đường bộ không đúng nơi quy định là từ 800.000 đồng đến 1.000.000 đồng (điểm c khoản 5 Điều 6 Nghị định 100/2019/NĐ-CP).
````

human: faithful yes/no

## 16. E11-test-20261208T020430Z / A096 (group A)

- as_of: 2026-12-02

### Question

Mức phạt hiện nay đối với việc sử dụng còi không đúng quy chuẩn kỹ thuật khi điều khiển xe mô tô, xe gắn máy là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 2 > Điểm đ]
Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Sử dụng còi không đúng quy chuẩn kỹ thuật cho từng loại xe.
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm i]
Phạt tiền từ 200.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Sử dụng còi trong thời gian từ 22 giờ ngày hôm trước đến 05 giờ ngày hôm sau trong khu đông dân cư, khu vực cơ sở khám bệnh, chữa bệnh, trừ các xe ưu tiên đang đi làm nhiệm vụ theo quy định;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 9 > Điểm k]
Phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Sử dụng còi, rú ga (nẹt pô) liên tục trong khu đông dân cư, khu vực cơ sở khám bệnh, chữa bệnh, trừ các xe ưu tiên đang đi làm nhiệm vụ theo quy định.
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 1 > Điểm a]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không có còi; đèn soi biển số; đèn báo hãm; gương chiếu hậu bên trái người điều khiển hoặc có nhưng không có tác dụng;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 1 > Điểm d]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không có hệ thống hãm hoặc có nhưng không có tác dụng, không bảo đảm tiêu chuẩn kỹ thuật;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 14. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 6 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các biện pháp khắc phục hậu quả sau đây:
Thực hiện hành vi quy định tại khoản 1; điểm d, điểm đ khoản 2 Điều này buộc thay thế thiết bị đủ tiêu chuẩn an toàn kỹ thuật hoặc khôi phục tính năng kỹ thuật của thiết bị theo quy định;
Hiệu lực: từ 15/08/2026 đến nay

[7] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 12 > Điểm b]
Ngoài việc bị áp dụng hình thức xử phạt chính, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại điểm a, điểm b, điểm h, điểm i, điểm k khoản 9 Điều này bị tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng;
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm i khoản 1 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 200.000 đồng đến 400.000 đồng
- điểm k khoản 9 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng; tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng
- điểm a khoản 1 Điều 14 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm d khoản 1 Điều 14 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm đ khoản 2 Điều 14 Nghị định 168/2024/NĐ-CP (hiệu lực 15/08/2026–nay): xe mô tô, xe gắn máy; phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng

Mức phạt hiện nay đối với việc sử dụng còi không đúng quy chuẩn kỹ thuật khi điều khiển xe mô tô, xe gắn máy là bao nhiêu?
````

### Answer

````text
Mức phạt hiện nay đối với việc sử dụng còi không đúng quy chuẩn kỹ thuật khi điều khiển xe mô tô, xe gắn máy là từ 2.000.000 đồng đến 3.000.000 đồng, đồng thời buộc thay thế thiết bị đủ tiêu chuẩn an toàn kỹ thuật hoặc khôi phục tính năng kỹ thuật của thiết bị theo quy định (điểm đ khoản 2 và điểm a khoản 6 Điều 14 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no

## 17. E11-test-20261208T020430Z / A091 (group A)

- as_of: 2026-12-02

### Question

Chạy xe máy quá tốc độ hơn 20km/h thì bị phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 8 > Điểm a]
Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe chạy quá tốc độ quy định trên 20 km/h;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 4 > Điểm a]
Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe chạy quá tốc độ quy định từ 10 km/h đến 20 km/h;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 10 > Điểm a]
Phạt tiền từ 10.000.000 đồng đến 14.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không quan sát, giảm tốc độ hoặc dừng lại để bảo đảm an toàn theo quy định mà gây tai nạn giao thông; điều khiển xe chạy quá tốc độ quy định gây tai nạn giao thông; đi vào đường cao tốc, dừng xe, đỗ xe, quay đầu xe, lùi xe, vượt xe, chuyển hướng, chuyển làn đường không đúng quy định gây tai nạn giao thông; không đi đúng phần đường, làn đường, không giữ khoảng cách an toàn giữa hai xe theo quy định gây tai nạn giao thông hoặc đi vào đường có biển báo hiệu có nội dung cấm đi vào đối với loại phương tiện đang điều khiển, đi ngược chiều của đường một chiều, đi ngược chiều trên đường có biển “Cấm đi ngược chiều” gây tai nạn giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 9 > Điểm b]
Phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe thành nhóm từ 02 xe trở lên chạy quá tốc độ quy định;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm b]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe chạy quá tốc độ quy định từ 05 km/h đến dưới 10 km/h;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 13 > Điểm b]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm đ khoản 4; điểm a khoản 6; điểm c, điểm d, điểm đ khoản 7; điểm a khoản 8 Điều này bị trừ điểm giấy phép lái xe 04 điểm;
Hiệu lực: từ 01/01/2025 đến nay

[7] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 13 > Điểm d]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm b khoản 8, khoản 10 Điều này bị trừ điểm giấy phép lái xe 10 điểm.
Hiệu lực: từ 01/01/2025 đến nay

[8] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 12 > Điểm b]
Ngoài việc bị áp dụng hình thức xử phạt chính, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại điểm a, điểm b, điểm h, điểm i, điểm k khoản 9 Điều này bị tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng;
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm b khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm a khoản 4 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 800.000 đồng đến 1.000.000 đồng
- điểm a khoản 8 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng; trừ 4 điểm giấy phép lái xe
- điểm b khoản 9 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 8.000.000 đồng đến 10.000.000 đồng; tước quyền sử dụng giấy phép lái xe từ 10 tháng đến 12 tháng
- điểm a khoản 10 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 10.000.000 đồng đến 14.000.000 đồng; trừ 10 điểm giấy phép lái xe

Chạy xe máy quá tốc độ hơn 20km/h thì bị phạt nhiêu?
````

### Answer

````text
Chạy xe máy quá tốc độ quy định trên 20 km/h bị phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng và bị trừ 4 điểm giấy phép lái xe theo điểm a khoản 8 và điểm b khoản 13 Điều 7 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 18. E3-test-20261208T012721Z / D011 (group D)

- as_of: 2026-12-02

### Question

Khi cảnh sát giao thông huy động người và phương tiện dân sự làm nhiệm vụ tại hiện trường, trách nhiệm hoàn trả và đền bù được thực hiện như thế nào?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 68. Huy động người, phương tiện, thiết bị dân sự trong trường hợp cấp bách]
1. Khi thực hiện nhiệm vụ tuần tra, kiểm soát, chỉ huy, điều khiển giao thông đường bộ, giải quyết tai nạn giao thông đường bộ, trong trường hợp cấp bách để bảo vệ an ninh quốc gia, bảo đảm trật tự, an toàn xã hội hoặc để ngăn chặn hậu quả thiệt hại cho xã hội đang xảy ra hoặc có nguy cơ xảy ra, người chỉ huy trực tiếp của Cảnh sát giao thông tại hiện trường được huy động người, phương tiện, thiết bị dân sự và người đang sử dụng, điều khiển phương tiện, thiết bị đó.
2. Người chỉ huy trực tiếp của Cảnh sát giao thông tại hiện trường huy động người, phương tiện, thiết bị dân sự có trách nhiệm hoàn trả ngay sau khi trường hợp cấp bách chấm dứt. Trường hợp người, phương tiện, thiết bị dân sự được huy động làm nhiệm vụ bị thiệt hại thì được hưởng chế độ, chính sách, đền bù; đơn vị có người huy động có trách nhiệm giải quyết việc đền bù theo quy định của pháp luật.
3. Cơ quan, tổ chức, cá nhân được huy động có trách nhiệm chấp hành quyết định, yêu cầu của Cảnh sát giao thông theo quy định tại khoản 1 Điều này. Trong trường hợp cấp bách theo quy định tại khoản 1 Điều này, người chỉ huy trực tiếp của Cảnh sát giao thông tại hiện trường đề nghị tổ chức, cá nhân nước ngoài hỗ trợ, giúp đỡ để thực hiện nhiệm vụ theo quy định của pháp luật Việt Nam và điều ước quốc tế mà nước Cộng hòa xã hội chủ nghĩa Việt Nam là thành viên.
Hiệu lực: từ 01/01/2025 đến nay

[2] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 82. Cứu nạn, cứu hộ khi xảy ra vụ tai nạn giao thông đường bộ]
1. Cơ quan Công an chủ trì, phối hợp với các cơ quan, tổ chức, cá nhân có liên quan tổ chức lực lượng và công cụ, phương tiện nhanh chóng có mặt tại hiện trường để cứu nạn, cứu hộ. Căn cứ vào tính chất, mức độ, hậu quả vụ tai nạn giao thông đường bộ, cơ quan Công an có trách nhiệm báo cáo cơ quan có thẩm quyền để huy động lực lượng, phương tiện giải quyết vụ tai nạn giao thông đường bộ trong trường hợp cần thiết.
2. Cơ sở khám bệnh, chữa bệnh phải bố trí, phân công người, phương tiện sẵn sàng và nhanh chóng có mặt tại hiện trường để sơ cứu, vận chuyển, cấp cứu nạn nhân sau khi tiếp nhận tin báo vụ tai nạn giao thông đường bộ; hỗ trợ, cứu chữa nạn nhân bị tai nạn giao thông đường bộ trong mọi trường hợp.
3. Doanh nghiệp bảo hiểm có trách nhiệm phối hợp với cơ quan Công an bố trí phương tiện cứu hộ phương tiện bị tai nạn giao thông đường bộ trong trường hợp cần thiết.
4. Ủy ban nhân dân cấp xã nơi xảy ra vụ tai nạn giao thông đường bộ có người chết mà không rõ tung tích, không có thân nhân hoặc thân nhân không có khả năng chôn cất có trách nhiệm tổ chức chôn cất sau khi cơ quan nhà nước có thẩm quyền điều tra, giải quyết vụ tai nạn giao thông đường bộ đồng ý cho chôn cất.
5. Trường hợp tai nạn giao thông đường bộ liên quan đến phương tiện giao thông đường bộ chở hàng hóa nguy hiểm, cơ quan Công an chủ trì giải quyết vụ việc phải thông báo ngay cho đơn vị chức năng về giải quyết hóa chất độc hại, vật liệu cháy, nổ; phong tỏa hiện trường nơi xảy ra tai nạn giao thông đường bộ; tổ chức phân luồng giao thông, cấm người, phương tiện đi vào khu vực tai nạn.
Hiệu lực: từ 01/01/2025 đến nay

[3] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 80. Trách nhiệm của người điều khiển phương tiện tham gia giao thông đường bộ gây ra tai nạn giao thông đường bộ, người liên quan và người có mặt tại hiện trường vụ tai nạn giao thông đường bộ]
1. Người điều khiển phương tiện tham gia giao thông đường bộ gây ra tai nạn giao thông đường bộ, người liên quan đến vụ tai nạn giao thông đường bộ có trách nhiệm sau đây:
a) Dừng ngay phương tiện, cảnh báo nguy hiểm, giữ nguyên hiện trường, trợ giúp người bị nạn và báo tin cho cơ quan Công an, cơ sở khám bệnh, chữa bệnh hoặc Ủy ban nhân dân nơi gần nhất;
b) Ở lại hiện trường vụ tai nạn giao thông đường bộ cho đến khi người của cơ quan Công an đến, trừ trường hợp phải đi cấp cứu, đưa người bị nạn đi cấp cứu hoặc xét thấy bị đe dọa đến tính mạng, sức khỏe nhưng phải đến trình báo ngay cơ quan Công an, Ủy ban nhân dân nơi gần nhất;
c) Cung cấp thông tin xác định danh tính về bản thân, người liên quan đến vụ tai nạn giao thông đường bộ và thông tin liên quan của vụ tai nạn giao thông đường bộ cho cơ quan có thẩm quyền.
2. Người có mặt tại nơi xảy ra vụ tai nạn giao thông đường bộ có trách nhiệm sau đây:
a) Giúp đỡ, cứu chữa kịp thời người bị nạn;
b) Báo tin ngay cho cơ quan Công an, cơ sở khám bệnh, chữa bệnh hoặc Ủy ban nhân dân nơi gần nhất;
c) Tham gia bảo vệ hiện trường;
d) Tham gia bảo vệ tài sản của người bị nạn;
đ) Cung cấp thông tin liên quan về vụ tai nạn theo yêu cầu của cơ quan có thẩm quyền.
3. Người được quy định tại khoản 1 và khoản 2 Điều này chỉ được sử dụng phương tiện liên quan đến vụ tai nạn giao thông đường bộ để đưa nạn nhân đi cấp cứu trong trường hợp không có phương tiện nào khác nhưng phải xác định vị trí phương tiện, vị trí nạn nhân tại hiện trường, không được làm thay đổi, mất dấu vết liên quan đến vụ tai nạn giao thông đường bộ. Trường hợp có người chết phải giữ nguyên hiện trường và che đậy thi thể.
4. Người điều khiển phương tiện tham gia giao thông đường bộ khác khi đi qua nơi xảy ra vụ tai nạn giao thông đường bộ có trách nhiệm chở người bị thương đi cấp cứu. Xe ưu tiên, xe chở người được hưởng quyền ưu đãi, miễn trừ ngoại giao không bắt buộc thực hiện quy định tại khoản này.
Hiệu lực: từ 01/01/2025 đến nay

[4] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 83. Điều tra, giải quyết tai nạn giao thông đường bộ]
1. Nguyên tắc điều tra, giải quyết tai nạn giao thông đường bộ được quy định như sau:
a) Tất cả các vụ tai nạn giao thông đường bộ xảy ra phải được điều tra, giải quyết nhanh chóng, kịp thời, chính xác, khách quan, đúng quy định của pháp luật;
b) Người gây tai nạn giao thông đường bộ thì tùy theo tính chất, mức độ vi phạm có thể bị xử lý vi phạm hành chính hoặc bị truy cứu trách nhiệm hình sự, nếu gây thiệt hại thì phải bồi thường theo quy định của pháp luật;
c) Các tổ chức, cá nhân liên quan đến vụ tai nạn giao thông đường bộ có trách nhiệm phối hợp giải quyết;
d) Không được lợi dụng, lạm dụng công tác điều tra, giải quyết tai nạn giao thông đường bộ để xâm phạm lợi ích của Nhà nước, quyền, lợi ích hợp pháp của tổ chức, cá nhân;
đ) Đối với vụ tai nạn giao thông đường bộ liên quan đến người và phương tiện của cơ quan đại diện ngoại giao, cơ quan lãnh sự, cơ quan đại diện của tổ chức quốc tế tại Việt Nam thì thực hiện theo quy định của Luật này, pháp luật về quyền ưu đãi, miễn trừ ngoại giao và điều ước quốc tế có liên quan mà nước Cộng hòa xã hội chủ nghĩa Việt Nam là thành viên.
2. Đối với tai nạn giao thông đường bộ có dấu hiệu tội phạm, việc điều tra, giải quyết thực hiện theo quy định của pháp luật về hình sự và pháp luật về tố tụng hình sự. Đối với tai nạn giao thông đường bộ chưa xác định có dấu hiệu tội phạm, nội dung điều tra, giải quyết tai nạn giao thông đường bộ bao gồm:
a) Kiểm tra nồng độ cồn, chất ma túy, các chất kích thích khác mà pháp luật cấm sử dụng đối với người điều khiển phương tiện tham gia giao thông đường bộ liên quan đến tai nạn giao thông đường bộ;
b) Khám nghiệm hiện trường, phương tiện, tử thi, công trình đường bộ liên quan trực tiếp đến vụ tai nạn giao thông đường bộ; thu thập thông tin, dữ liệu; xác định hậu quả thiệt hại về người và tài sản do tai nạn giao thông đường bộ gây ra;
c) Tạm giữ phương tiện, đồ vật, tài liệu, giấy phép, chứng chỉ hành nghề của người điều khiển, phương tiện tham gia giao thông đường bộ;
d) Ghi lời khai của những người điều khiển phương tiện tham gia giao thông đường bộ, người bị nạn, người làm chứng và những người có liên quan khác trong vụ tai nạn giao thông đường bộ;
đ) Xem xét dấu vết trên thân thể người bị nạn; kiểm tra, xác minh điều kiện của phương tiện, người điều khiển phương tiện khi tham gia giao thông đường bộ; kiểm tra hành khách, hàng hóa vận chuyển và các loại giấy tờ khác có liên quan;
e) Truy tìm phương tiện, người điều khiển phương tiện tham gia giao thông đường bộ gây tai nạn;
g) Giám định chuyên môn; dựng lại hiện trường;
h) Các hoạt động khác theo quy định của pháp luật.
3. Kết luận vụ tai nạn giao thông đường bộ phải xác định diễn biến, hậu quả thiệt hại, nguyên nhân, lỗi và điều kiện liên quan trực tiếp đến vụ tai nạn giao thông đường bộ; đề xuất xử lý vụ tai nạn giao thông đường bộ; kiến nghị cơ quan, tổ chức, cá nhân khắc phục khi phát hiện sơ hở, thiếu sót nhằm bảo đảm trật tự, an toàn giao thông đường bộ.
4. Bộ trưởng Bộ Công an quy định quy trình điều tra, giải quyết tai nạn giao thông đường bộ của Cảnh sát giao thông.
Hiệu lực: từ 01/01/2025 đến nay

[5] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 79. Kiến nghị về trật tự, an toàn giao thông đường bộ đối với công trình đường bộ]
1. Khi tiếp nhận thông tin về nguy cơ hư hỏng kết cấu hạ tầng giao thông đường bộ theo quy định tại khoản 1 Điều 76 của Luật này hoặc trực tiếp phát hiện nguy cơ mất an toàn đối với công trình đường bộ, các bất hợp lý về tổ chức giao thông, cơ quan Cảnh sát giao thông có trách nhiệm sau đây:
a) Xử lý, khắc phục trong phạm vi quản lý hoặc kiến nghị cơ quan quản lý đường bộ, người quản lý, sử dụng đường bộ xử lý, khắc phục kịp thời;
b) Trường hợp cần thiết, thực hiện các biện pháp chỉ huy, điều khiển giao thông đường bộ quy định tại Điều 74 của Luật này hoặc tạm thời đình chỉ hoạt động giao thông tuyến đường nếu thấy không bảo đảm trật tự, an toàn giao thông đường bộ.
2. Cơ quan quản lý đường bộ, người quản lý, sử dụng đường bộ, trong phạm vi nhiệm vụ, quyền hạn của mình, có trách nhiệm sau đây:
a) Tiếp nhận, kiểm tra và khắc phục các yếu tố có nguy cơ mất an toàn đối với giao thông đường bộ, thông báo kết quả khắc phục cho cơ quan Cảnh sát giao thông, tổ chức, cá nhân đã kiến nghị;
b) Chịu trách nhiệm nếu để xảy ra hậu quả do không xử lý, khắc phục các yếu tố gây mất an toàn giao thông đường bộ theo quy định tại điểm a khoản này.
Hiệu lực: từ 01/01/2025 đến nay

Khi cảnh sát giao thông huy động người và phương tiện dân sự làm nhiệm vụ tại hiện trường, trách nhiệm hoàn trả và đền bù được thực hiện như thế nào?
````

### Answer

````text
Khi cảnh sát giao thông huy động người và phương tiện dân sự làm nhiệm vụ tại hiện trường, người chỉ huy trực tiếp của Cảnh sát giao thông tại hiện trường có trách nhiệm hoàn trả ngay sau khi trường hợp cấp bách chấm dứt. Nếu người, phương tiện, thiết bị dân sự được huy động bị thiệt hại thì được hưởng chế độ, chính sách, đền bù; đơn vị có người huy động có trách nhiệm giải quyết việc đền bù theo quy định của pháp luật (khoản 2 Điều 68 Luật 36/2024/QH15).
````

human: faithful yes/no

## 19. E3-test-20261208T012721Z / C007 (group C)

- as_of: 2026-12-02

### Question

Tiền phạt người đi xe mô tô chạy chậm mà không đi bên phải phần đường xe chạy, gây cản trở giao thông, thay đổi thế nào từ 01/01/2022 đến nay?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm d]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe chạy tốc độ thấp mà không đi bên phải phần đường xe chạy gây cản trở giao thông;
Hiệu lực: từ 01/01/2022 đến hết 31/12/2024

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm c]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe chạy tốc độ thấp mà không đi bên phải phần đường xe chạy gây cản trở giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm d]
Phạt tiền từ 600.000 đồng đến 800.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không đi bên phải theo chiều đi của mình; đi không đúng phần đường, làn đường quy định (làn cùng chiều hoặc làn ngược chiều); điều khiển xe đi qua dải phân cách cố định ở giữa hai phần đường xe chạy;
Hiệu lực: từ 01/01/2025 đến nay

[4] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm g]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không đi bên phải theo chiều đi của mình; đi không đúng phần đường, làn đường quy định (làn cùng chiều hoặc làn ngược chiều); điều khiển xe đi qua dải phân cách cố định ở giữa hai phần đường xe chạy; điều khiển xe đi trên hè phố, trừ trường hợp điều khiển xe đi qua hè phố để vào nhà;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 6 > Điểm d]
Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không giảm tốc độ và nhường đường cho xe đi đến từ bên phải tại nơi đường giao nhau không có báo hiệu đi theo vòng xuyến; không giảm tốc độ và nhường đường cho xe đi đến từ bên trái tại nơi đường giao nhau có báo hiệu đi theo vòng xuyến.
Hiệu lực: từ 01/01/2025 đến nay

Tiền phạt người đi xe mô tô chạy chậm mà không đi bên phải phần đường xe chạy, gây cản trở giao thông, thay đổi thế nào từ 01/01/2022 đến nay?
````

### Answer

````text
Từ 01/01/2022 đến hết 31/12/2024, mức phạt là từ 300.000 đồng đến 400.000 đồng (điểm d khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP).

Từ 01/01/2025 đến nay, mức phạt là từ 400.000 đồng đến 600.000 đồng (điểm c khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no

## 20. E11-test-20261208T020430Z / B029 (group B)

- as_of: 2018-01-17

### Question

Hồi 17/1/2018 chạy xe máy gắn biển số không khớp giấy đăng ký thì phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 17. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 3 > Điểm c]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không gắn biển số (đối với loại xe có quy định phải gắn biển số); gắn biển số không đúng với biển số đăng ký ghi trong Giấy đăng ký xe; biển số không do cơ quan có thẩm quyền cấp.
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[2] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 36. Xử phạt người điều khiển phương tiện đăng ký hoạt động trong > Khoản 1 > Điểm b]
Phạt tiền từ 500.000 đồng đến 1.000.000 đồng đối với người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Điều khiển xe không có phù hiệu kiểm soát theo quy định hoặc có nhưng đã hết giá trị sử dụng hoặc sử dụng phù hiệu không do cơ quan có thẩm quyền cấp.
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[3] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 36. Xử phạt người điều khiển phương tiện đăng ký hoạt động trong > Khoản 1 > Điểm a]
Phạt tiền từ 500.000 đồng đến 1.000.000 đồng đối với người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Không có tờ khai phương tiện vận tải đường bộ tạm nhập, tái xuất theo quy định;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[4] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 17. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 3 > Điểm a]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không có Giấy đăng ký xe theo quy định;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[5] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 17. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 1 > Điểm b]
Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe gắn biển số không đúng quy định; biển số không rõ chữ, số; biển số bị bẻ cong, bị che lấp, bị hỏng;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[6] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 17. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 5 > Điểm b]
Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại Điểm b, Điểm c Khoản 3 Điều này bị tịch thu Giấy đăng ký xe, biển số không đúng quy định;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[7] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 36. Xử phạt người điều khiển phương tiện đăng ký hoạt động trong > Khoản 3 > Điểm a]
Ngoài việc bị phạt tiền, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại Điểm b Khoản 1, Điểm b Khoản 2 Điều này trường hợp sử dụng phù hiệu đã hết giá trị sử dụng, phù hiệu không do cơ quan có thẩm quyền cấp còn bị tịch thu phù hiệu;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[8] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 36. Xử phạt người điều khiển phương tiện đăng ký hoạt động trong > Khoản 3 > Điểm b]
Ngoài việc bị phạt tiền, người điều khiển phương tiện thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Tái phạm hoặc vi phạm nhiều lần hành vi quy định tại Khoản 1, Khoản 2 Điều này bị tịch thu phương tiện.
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[9] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 36. Xử phạt người điều khiển phương tiện đăng ký hoạt động trong > Khoản 4]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển phương tiện thực hiện hành vi vi phạm quy định tại Khoản 1, Khoản 2 Điều này còn bị áp dụng biện pháp khắc phục hậu quả, buộc đưa phương tiện quay trở lại Khu kinh tế thương mại đặc biệt, Khu kinh tế cử khẩu quốc tế.
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm b khoản 1 Điều 17 Nghị định 46/2016/NĐ-CP (hiệu lực 01/08/2016–01/01/2020): xe mô tô, xe gắn máy; phạt tiền từ 80.000 đồng đến 100.000 đồng
- điểm a khoản 3 Điều 17 Nghị định 46/2016/NĐ-CP (hiệu lực 01/08/2016–01/01/2020): xe mô tô, xe gắn máy; phạt tiền từ 300.000 đồng đến 400.000 đồng
- điểm c khoản 3 Điều 17 Nghị định 46/2016/NĐ-CP (hiệu lực 01/08/2016–01/01/2020): xe mô tô, xe gắn máy; phạt tiền từ 300.000 đồng đến 400.000 đồng
- điểm a khoản 1 Điều 36 Nghị định 46/2016/NĐ-CP (hiệu lực 01/08/2016–01/01/2020): mọi đối tượng; phạt tiền từ 500.000 đồng đến 1.000.000 đồng
- điểm b khoản 1 Điều 36 Nghị định 46/2016/NĐ-CP (hiệu lực 01/08/2016–01/01/2020): mọi đối tượng; phạt tiền từ 500.000 đồng đến 1.000.000 đồng

Hồi 17/1/2018 chạy xe máy gắn biển số không khớp giấy đăng ký thì phạt nhiêu?
````

### Answer

````text
Hành vi điều khiển xe máy gắn biển số không đúng với biển số đăng ký ghi trong Giấy đăng ký xe bị phạt tiền từ 300.000 đồng đến 400.000 đồng theo điểm c khoản 3 Điều 17 Nghị định 46/2016/NĐ-CP.
````

human: faithful yes/no

## 21. E11-test-20261208T020430Z / B063 (group B)

- as_of: 2020-08-10

### Question

Ngày 10/08/2020, mức phạt đối với người điều khiển xe mô tô khi chở người từ đủ 6 tuổi trở lên không đội mũ bảo hiểm hoặc đội mũ không cài quai đúng quy cách là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm k]
Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chở người ngồi trên xe không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

[2] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm i]
Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi điều khiển xe tham gia giao thông trên đường bộ;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

[3] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm b]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chở theo từ 03 người trở lên trên xe;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[4] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 4 > Điểm h]
Phạt tiền từ 600.000 đồng đến 1.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Người đang điều khiển xe sử dụng ô (dù), điện thoại di động, thiết bị âm thanh, trừ thiết bị trợ thính.
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

[5] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm l]
Phạt tiền từ 200.000 đồng đến 300.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chở theo 02 người trên xe, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 14 tuổi, áp giải người có hành vi vi phạm pháp luật;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

[6] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 10 > Điểm c]
Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại điểm a khoản 6; điểm a, điểm b khoản 7; điểm a, điểm b, điểm c, điểm d khoản 8 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 02 tháng đến 04 tháng; tái phạm hoặc vi phạm nhiều lần hành vi quy định tại điểm a, điểm b, điểm c, điểm d khoản 8 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 03 tháng đến 05 tháng, tịch thu phương tiện. Thực hiện hành vi quy định tại một trong các điểm, khoản sau của Điều này mà gây tai nạn giao thông thì bị tước quyền sử dụng Giấy phép lái xe từ 02 tháng đến 04 tháng: Điểm a, điểm g, điểm h, điểm k, điểm l, điểm m, điểm n, điểm q khoản 1; điểm b, điểm d, điểm e, điểm g, điểm l, điểm m khoản 2; điểm b, điểm c, điểm k, điểm m khoản 3; điểm đ, điểm e, điểm g, điểm h khoản 4 Điều này;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

[7] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 10 > Điểm b]
Ngoài việc bị phạt tiền, người điều khiển xe thực hiện hành vi vi phạm còn bị áp dụng các hình thức xử phạt bổ sung sau đây:
Thực hiện hành vi quy định tại điểm b, điểm e, điểm i khoản 3; điểm đ, điểm e, điểm g, điểm h khoản 4; khoản 5 Điều này bị tước quyền sử dụng Giấy phép lái xe từ 01 tháng đến 03 tháng;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2021

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm i khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP (hiệu lực 01/01/2020–01/01/2022): xe mô tô, xe gắn máy; phạt tiền từ 200.000 đồng đến 300.000 đồng
- điểm k khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP (hiệu lực 01/01/2020–01/01/2022): xe mô tô, xe gắn máy; phạt tiền từ 200.000 đồng đến 300.000 đồng
- điểm l khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP (hiệu lực 01/01/2020–01/01/2022): xe mô tô, xe gắn máy; phạt tiền từ 200.000 đồng đến 300.000 đồng
- điểm b khoản 3 Điều 6 Nghị định 100/2019/NĐ-CP (hiệu lực 01/01/2020–01/01/2022): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng; tước quyền sử dụng giấy phép lái xe từ 1 tháng đến 3 tháng
- điểm h khoản 4 Điều 6 Nghị định 100/2019/NĐ-CP (hiệu lực 01/01/2020–01/01/2022): xe mô tô, xe gắn máy; phạt tiền từ 600.000 đồng đến 1.000.000 đồng; tước quyền sử dụng giấy phép lái xe từ 1 tháng đến 3 tháng

Ngày 10/08/2020, mức phạt đối với người điều khiển xe mô tô khi chở người từ đủ 6 tuổi trở lên không đội mũ bảo hiểm hoặc đội mũ không cài quai đúng quy cách là bao nhiêu?
````

### Answer

````text
Ngày 10/08/2020, mức phạt đối với người điều khiển xe mô tô khi chở người từ đủ 6 tuổi trở lên không đội mũ bảo hiểm hoặc đội mũ không cài quai đúng quy cách là từ 200.000 đồng đến 300.000 đồng (trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật) theo điểm k khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP.
````

human: faithful yes/no

## 22. B1-test-20261208T012350Z / D035 (group D)

- as_of: 2026-12-02

### Question

Lực lượng Cảnh sát giao thông có nhiệm vụ gì trong việc hướng dẫn kỹ năng lái xe gắn máy an toàn cho học sinh tại trường học?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (36/2024/QH15)
7. Thành viên trong gia đình có trách nhiệm tuyên truyền, nhắc nhở thành viên khác chấp hành pháp luật về trật tự, an toàn giao thông đường bộ, sử dụng dây đai an toàn, ghế dành cho trẻ em hoặc có người lớn ngồi cùng trẻ em phía sau khi chở trẻ em dưới 06 tuổi bằng xe gắn máy, xe mô tô.
Điều 6. Giáo dục kiến thức pháp luật về trật tự, an toàn giao thông đường bộ
1. Giáo dục kiến thức pháp luật về trật tự, an toàn giao thông đường bộ cho trẻ em của cơ sở giáo dục mầm non (sau đây gọi là trẻ em mầm non), học sinh của cơ sở giáo dục phổ thông, cơ sở giáo dục nghề nghiệp.
2. Lực lượng Cảnh sát giao thông có trách nhiệm chủ trì, phối hợp với cơ quan quản lý trường trung học phổ thông, cơ sở giáo dục nghề nghiệp tổ chức hướng dẫn kỹ năng lái xe gắn máy an toàn cho học sinh tại cơ sở giáo dục đó.
3. Bộ Giáo dục và Đào tạo, Bộ Lao động, Thương binh và Xã hội, trong phạm vi nhiệm vụ, quyền hạn của mình, chủ trì, phối hợp với Bộ Công an và Bộ, cơ quan ngang Bộ có liên quan xây dựng, tích hợp, lồng ghép kiến thức pháp luật về trật tự, an toàn giao thông đường bộ vào chương trình giảng dạy trong cơ sở giáo dục mầm non, cơ sở giáo dục phổ thông, cơ sở giáo dục nghề nghiệp phù hợp với từng cấp học, ngành học.
Điều 7. Cơ sở dữ liệu về trật tự, an toàn giao thông đường bộ
1. Cơ sở dữ liệu về trật tự, an toàn giao thông đường bộ bao gồm:
a) Cơ sở dữ liệu về đăng ký, quản lý xe cơ giới, xe máy chuyên dùng;
b) Cơ sở dữ liệu về đăng kiểm xe cơ giới, xe máy chuyên dùng;
c) Cơ sở dữ liệu về đào tạo, sát hạch, cấp giấy phép lái xe, chứng chỉ bồi dưỡng kiến thức pháp luật về giao thông đường bộ;
d) Cơ sở dữ liệu về người điều khiển xe cơ giới, xe máy chuyên dùng;
đ) Cơ sở dữ liệu về bảo hiểm của chủ xe cơ giới, xe máy chuyên dùng;
e) Cơ sở dữ liệu về xử lý vi phạm hành chính về trật tự, an toàn giao thông đường bộ;
g) Cơ sở dữ liệu về tai nạn giao thông đường bộ;

[2] (23/2008/QH12)
2. Uỷ ban nhân dân các cấp trong phạm vi nhiệm vụ, quyền hạn của mình có trách nhiệm tổ chức tuyên truyền, phổ biến, giáo dục pháp luật về giao thông đường bộ tại địa phương, có hình thức tuyên truyền, phổ biến phù hợp đến đồng bào các dân tộc thiểu số.
3. Cơ quan quản lý nhà nước về giáo dục và đào tạo có trách nhiệm đưa pháp luật về giao thông đường bộ vào chương trình giảng dạy trong nhà trường và các cơ sở giáo dục khác phù hợp với từng ngành học, cấp học.
4. Mặt trận Tổ quốc Việt Nam và các tổ chức thành viên của Mặt trận có trách nhiệm phối hợp với cơ quan hữu quan và chính quyền địa phương tuyên truyền, vận động nhân dân thực hiện pháp luật về giao thông đường bộ.
5. Cơ quan, tổ chức có trách nhiệm tổ chức tuyên truyền, phổ biến, giáo dục pháp luật về giao thông đường bộ cho cán bộ, chiến sĩ, công chức, viên chức, người lao động khác thuộc thẩm quyền quản lý. Thành viên trong gia đình có trách nhiệm tuyên truyền, giáo dục, nhắc nhở thành viên khác chấp hành pháp luật về giao thông đường bộ.
Điều 8. Các hành vi bị nghiêm cấm
1. Phá hoại đường, cầu, hầm, bến phà đường bộ, đèn tín hiệu, cọc tiêu, biển báo hiệu, gương cầu, dải phân cách, hệ thống thoát nước và các công trình, thiết bị khác thuộc kết cấu hạ tầng giao thông đường bộ.
2. Đào, khoan, xẻ đường trái phép; đặt, để chướng ngại vật trái phép trên đường; đặt, rải vật nhọn, đổ chất gây trơn trên đường; để trái phép vật liệu, phế thải, thải rác ra đường; mở đường, đấu nối trái phép vào đường chính; lấn, chiếm hoặc sử dụng trái phép đất của đường bộ, hành lang an toàn đường bộ; tự ý tháo mở nắp cống, tháo dỡ, di chuyển trái phép hoặc làm sai lệch công trình đường bộ.
3. Sử dụng lòng đường, lề đường, hè phố trái phép.
4. Đưa xe cơ giới, xe máy chuyên dùng không bảo đảm tiêu chuẩn an toàn kỹ thuật và bảo vệ môi trường tham gia giao thông đường bộ.
5. Thay đổi tổng thành, linh kiện, phụ kiện xe cơ giới để tạm thời đạt tiêu chuẩn kỹ thuật của xe khi đi kiểm định.

[3] (36/2024/QH15)
3. Khi đưa đón trẻ em mầm non, học sinh tiểu học phải bố trí tối thiểu 01 người quản lý trên mỗi xe ô tô để hướng dẫn, giám sát, duy trì trật tự và bảo đảm an toàn cho trẻ em mầm non, học sinh tiểu học trong suốt chuyến đi. Trường hợp xe từ 29 chỗ trở lên (không kể chỗ của người lái xe) mà chở từ 27 trẻ em mầm non và học sinh tiểu học trở lên phải bố trí tối thiểu 02 người quản lý trên mỗi xe ô tô. Người quản lý, người lái xe có trách nhiệm kiểm tra trẻ em mầm non, học sinh tiểu học khi xuống xe; không được để trẻ em mầm non, học sinh tiểu học trên xe khi người quản lý và người lái xe đã rời xe.
4. Người lái xe ô tô đưa đón trẻ em mầm non, học sinh phải có tối thiểu 02 năm kinh nghiệm lái xe vận tải hành khách.
5. Cơ sở giáo dục phải xây dựng quy trình bảo đảm an toàn khi đưa đón trẻ em mầm non, học sinh; hướng dẫn cho lái xe và người quản lý trẻ em mầm non, học sinh nắm vững và thực hiện đúng quy trình; chịu trách nhiệm bảo đảm trật tự, an toàn giao thông đường bộ khi tổ chức đưa đón trẻ em mầm non, học sinh của cơ sở giáo dục đó.
6. Xe đưa đón trẻ em mầm non, học sinh được ưu tiên trong tổ chức phân luồng, điều tiết giao thông, bố trí nơi dừng xe, đỗ xe tại khu vực trường học và tại các điểm trên lộ trình đưa đón trẻ em mầm non, học sinh.
Điều 47. Bảo đảm trật tự, an toàn giao thông đường bộ trong vận chuyển hành khách, hàng hóa bằng xe mô tô, xe gắn máy, xe thô sơ
1. Việc sử dụng xe mô tô, xe gắn máy, xe thô sơ để vận chuyển hành khách, hàng hóa phải thực hiện các quy định sau đây:
a) Kiểm tra điều kiện bảo đảm an toàn của xe trước khi tham gia giao thông đường bộ;
b) Khi vận chuyển hàng hóa, người lái xe phải mang đủ giấy tờ theo quy định của pháp luật;
c) Kiểm tra việc sắp xếp hàng hóa bảo đảm an toàn; không chở quá số người, chở hành lý, hàng hóa vượt quá khối lượng cho phép hoặc vượt quá khổ giới hạn của xe;

[4] (36/2024/QH15)
b) Lực lượng, đơn vị khác trong Công an nhân dân được huy động tham gia phối hợp với Cảnh sát giao thông thực hiện tuần tra, kiểm soát trong trường hợp cần thiết trên cơ sở nhiệm vụ, quyền hạn của lực lượng được huy động theo quy định của pháp luật, quyết định của cấp có thẩm quyền và phù hợp với thực tế nhiệm vụ.
4. Nhiệm vụ của Cảnh sát giao thông khi thực hiện tuần tra, kiểm soát bao gồm:
a) Quan sát, nắm tình hình người, phương tiện tham gia giao thông đường bộ; tình hình trật tự, an toàn giao thông đường bộ; an ninh, trật tự trên tuyến giao thông đường bộ;
b) Thực hiện quy định tại điểm b và điểm c khoản 1 Điều này;
c) Hướng dẫn, tuyên truyền, vận động người tham gia giao thông đường bộ chấp hành pháp luật về trật tự, an toàn giao thông đường bộ;
d) Giúp đỡ, hỗ trợ người, phương tiện tham gia giao thông đường bộ khi cần thiết;
đ) Chỉ huy, điều khiển giao thông đường bộ;
e) Điều tra, giải quyết tai nạn giao thông đường bộ theo quy định của pháp luật;
g) Đấu tranh phòng, chống tội phạm hoạt động trên tuyến giao thông đường bộ, bảo đảm an ninh, trật tự theo quy định của pháp luật; tham gia phòng, chống khủng bố, biểu tình gây rối, dịch bệnh, thiên tai, hỏa hoạn; tham gia cứu nạn, cứu hộ;
h) Phát hiện những bất cập về đường bộ, tổ chức giao thông đường bộ, nguyên nhân dẫn đến mất trật tự, an toàn giao thông đường bộ, thông báo cho cơ quan chức năng hoặc báo cáo cấp có thẩm quyền kiến nghị với cơ quan chức năng có biện pháp khắc phục;
i) Phối hợp với cơ quan quản lý đường bộ phát hiện, ngăn chặn hành vi vi phạm quy định của pháp luật về bảo vệ công trình đường bộ và hành lang an toàn đường bộ;
k) Nhiệm vụ khác theo quy định của Luật Công an nhân dân và quy định khác của pháp luật có liên quan.
5. Quyền hạn của Cảnh sát giao thông khi thực hiện tuần tra, kiểm soát bao gồm:

[5] (23/2008/QH12)
Điều 87. Tuần tra, kiểm soát của cảnh sát giao thông đường bộ
1. Cảnh sát giao thông đường bộ thực hiện việc tuần tra, kiểm soát để kiểm soát người và phương tiện tham gia giao thông đường bộ; xử lý vi phạm pháp luật về giao thông đường bộ đối với người và phương tiện tham gia giao thông đường bộ và chịu trách nhiệm trước pháp luật về quyết định của mình; phối hợp với cơ quan quản lý đường bộ phát hiện, ngăn chặn hành vi vi phạm quy định bảo vệ công trình đường bộ và hành lang an toàn đường bộ.
2. Bộ trưởng Bộ Công an quy định cụ thể nhiệm vụ, quyền hạn, hình thức, nội dung tuần tra, kiểm soát của cảnh sát giao thông đường bộ.
3. Chính phủ quy định việc huy động các lực lượng cảnh sát khác và công an xã phối hợp với cảnh sát giao thông đường bộ tham gia tuần tra, kiểm soát trật tự, an toàn giao thông đường bộ trong trường hợp cần thiết. CHƯƠNG VIII ĐIỀU KHOẢN THI HÀNH
Điều 88. Hiệu lực thi hành
1. Luật này có hiệu lực thi hành từ ngày 01 tháng 7 năm 2009.
2. Luật này thay thế Luật giao thông đường bộ ngày 29 tháng 6 năm 2001.
Điều 89. Quy định chi tiết và hướng dẫn thi hành Chính phủ và cơ quan có thẩm quyền quy định chi tiết và hướng dẫn thi hành các điều, khoản được giao trong Luật; hướng dẫn những nội dung cần thiết khác của Luật này để đáp ứng yêu cầu quản lý nhà nước. ___________________________________________________________________________ Luật này đã được Quốc hội nước Cộng hòa xã hội chủ nghĩa Việt Nam khóa XII, kỳ họp thứ 4 thông qua ngày 13 tháng 11 năm 2008.

Lực lượng Cảnh sát giao thông có nhiệm vụ gì trong việc hướng dẫn kỹ năng lái xe gắn máy an toàn cho học sinh tại trường học?
````

### Answer

````text
Lực lượng Cảnh sát giao thông có trách nhiệm chủ trì, phối hợp với cơ quan quản lý trường trung học phổ thông, cơ sở giáo dục nghề nghiệp tổ chức hướng dẫn kỹ năng lái xe gắn máy an toàn cho học sinh tại cơ sở giáo dục đó (khoản 2 Điều 6 Luật 36/2024/QH15).
````

human: faithful yes/no

## 23. B1-test-20261208T012350Z / A095 (group A)

- as_of: 2026-12-02

### Question

Đi bộ mà đu bám theo xe đang chạy thì bị phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
5. Ngoài việc bị phạt tiền, người điều khiển phương tiện tái phạm hoặc vi phạm nhiều lần hành vi quy định tại điểm a, điểm b khoản 3 Điều này còn bị áp dụng hình thức xử phạt bổ sung tịch thu phương tiện.
Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định; vượt qua dải phân cách; đi qua đường không đúng nơi quy định hoặc không bảo đảm an toàn;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 2 Điều này;
c) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
d) Mang, vác vật cồng kềnh gây cản trở giao thông;
đ) Đu, bám vào phương tiện giao thông đang chạy.
2. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người đi bộ đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người điều khiển, dẫn dắt súc vật, điều khiển xe súc vật kéo vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 60.000 đồng đến 100.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không nhường đường theo quy định, không báo hiệu bằng tay khi chuyển hướng;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 3 Điều này;
c) Không đủ dụng cụ đựng chất thải của súc vật hoặc không dọn sạch chất thải của súc vật thải ra đường, hè phố;
d) Điều khiển, dẫn dắt súc vật đi không đúng phần đường quy định, đi vào đường cấm, khu vực cấm, đi vào phần đường của xe cơ giới;
đ) Để súc vật đi trên đường bộ không bảo đảm an toàn cho người và phương tiện đang tham gia giao thông;
e) Đi dàn hàng ngang từ 02 xe trở lên;
g) Để súc vật kéo xe mà không có người điều khiển;
h) Điều khiển xe không có báo hiệu theo quy định.

[2] (46/2016/NĐ-CP)
e) Đi vào đường cấm, khu vực cấm; đi ngược chiều đường của đường một chiều, đường có biển “Cấm đi ngược chiều”.
5. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe đi vào đường cao tốc, trừ phương tiện phục vụ việc quản lý, bảo trì đường cao tốc.
6. Ngoài việc bị phạt tiền, người điều khiển phương tiện tái phạm hoặc vi phạm nhiều lần hành vi quy định tại Điểm a, Điểm b Khoản 4 Điều này còn bị áp dụng hình thức xử phạt bổ sung tịch thu phương tiện.
Điều 9. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Cảnh cáo hoặc phạt tiền từ 50.000 đồng đến 60.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định, trừ hành vi vi phạm quy định tại Điểm b Khoản 2 Điều này;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường;
c) Không chấp hành hiệu lệnh của người điều khiển giao thông, người kiểm soát giao thông.
2. Phạt tiền từ 60.000 đồng đến 80.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Mang, vác vật cồng kềnh gây cản trở giao thông;
b) Vượt qua dải phân cách; đi qua đường không đúng nơi quy định hoặc không bảo đảm an toàn;
c) Đu, bám vào phương tiện giao thông đang chạy.
3. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người đi bộ đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người điều khiển, dẫn dắt súc vật, điều khiển xe súc vật kéo vi phạm quy tắc giao thông đường bộ
1. Cảnh cáo hoặc phạt tiền từ 50.000 đồng đến 60.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không nhường đường theo quy định, không báo hiệu bằng tay khi chuyển hướng;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường;
c) Không đủ dụng cụ đựng chất thải của súc vật hoặc không dọn sạch chất thải của súc vật thải ra đường, hè phố.
2. Phạt tiền từ 60.000 đồng đến 80.000 đồng đối với một trong các hành vi vi phạm sau đây:

[3] (168/2024/NĐ-CP)
4. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
a) Gây tai nạn giao thông không dừng ngay phương tiện, không giữ nguyên hiện trường, không trợ giúp người bị nạn, không ở lại hiện trường hoặc không đến trình báo ngay với cơ quan công an, Ủy ban nhân dân nơi gần nhất;
b) Điều khiển xe trên đường mà trong máu hoặc hơi thở có nồng độ cồn vượt quá 80 miligam/100 mililít máu hoặc vượt quá 0,4 miligam/1 lít khí thở;
c) Không chấp hành yêu cầu kiểm tra về nồng độ cồn của người thi hành công vụ;
d) Người điều khiển xe đạp máy không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách khi tham gia giao thông trên đường bộ;
đ) Chở người ngồi trên xe đạp máy không đội “mũ bảo hiểm cho người đi mô tô, xe máy” hoặc đội “mũ bảo hiểm cho người đi mô tô, xe máy” không cài quai đúng quy cách, trừ trường hợp chở người bệnh đi cấp cứu, trẻ em dưới 06 tuổi, áp giải người có hành vi vi phạm pháp luật.
5. Phạt tiền từ 800.000 đồng đến 1.200.000 đồng đối với người điều khiển xe đi vào đường cao tốc, trừ phương tiện phục vụ việc quản lý, bảo trì đường cao tốc.
Điều 10. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Không đi đúng phần đường quy định; vượt qua dải phân cách; đi qua đường không đúng nơi quy định; đi qua đường không có tín hiệu bằng tay theo quy định;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại điểm a khoản 2 Điều này;
c) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông.
2. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
a) Đi vào đường cao tốc, trừ người phục vụ việc quản lý, bảo trì đường cao tốc;

[4] (168/2024/NĐ-CP)
b) Đá bóng, đá cầu, chơi cầu lông hoặc các hoạt động thể thao khác trái phép trên đường bộ; sử dụng bàn trượt, pa-tanh, các thiết bị tương tự trên phần đường xe chạy;
c) Điều khiển vật thể bay, tàu bay không người lái, phương tiện bay siêu nhẹ hoạt động trong phạm vi khổ giới hạn đường bộ gây cản trở hoặc nguy cơ mất an toàn cho người, phương tiện tham gia giao thông đường bộ, trừ tàu bay không người lái, phương tiện bay siêu nhẹ được cấp phép bay;
d) Người được chở trên xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy sử dụng ô (dù);
đ) Người được chở trên xe đạp, xe đạp máy bám, kéo, đẩy xe khác, vật khác, mang vác vật cồng kềnh;
e) Bán hàng rong hoặc bán hàng hóa nhỏ lẻ khác trên lòng đường, trên vỉa hè các tuyến phố có quy định cấm bán hàng; trừ các hành vi vi phạm quy định tại khoản 7, khoản 9 Điều này;
g) Phơi thóc, lúa, rơm, rạ, nông, lâm, hải sản trên đường bộ; đặt máy tuốt lúa trên đường bộ.
3. Phạt tiền từ 250.000 đồng đến 350.000 đồng đối với cá nhân, từ 500.000 đồng đến 700.000 đồng đối với tổ chức để vật che khuất biển báo hiệu đường bộ, đèn tín hiệu giao thông.
4. Phạt tiền từ 350.000 đồng đến 400.000 đồng đối với người được chở trên xe ô tô không thắt dây đai an toàn (tại vị trí có trang bị dây đai an toàn) khi xe đang chạy.
5. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người được chở trên xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
a) Bám, kéo, đẩy xe khác, vật khác, dẫn dắt vật nuôi, mang vác vật cồng kềnh, đứng trên yên, giá đèo hàng hoặc ngồi trên tay lái của xe;

[5] (168/2024/NĐ-CP)
b) Mang, vác vật cồng kềnh gây cản trở giao thông;
c) Đu, bám vào phương tiện giao thông đang chạy.
Điều 11. Xử phạt người điều khiển, dẫn dắt vật nuôi, điều khiển xe vật nuôi kéo vi phạm quy tắc giao thông đường bộ
1. Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không nhường đường theo quy định, không báo hiệu bằng tay khi chuyển hướng;
b) Không chấp hành hiệu lệnh hoặc chỉ dẫn của đèn tín hiệu, biển báo hiệu, vạch kẻ đường, trừ hành vi vi phạm quy định tại khoản 3 Điều này;
c) Không đủ dụng cụ đựng chất thải của vật nuôi hoặc không dọn sạch chất thải của vật nuôi thải ra đường, vỉa hè;
d) Để vật nuôi đi trên đường bộ không bảo đảm an toàn cho người, phương tiện đang tham gia giao thông;
đ) Đi dàn hàng ngang từ 02 xe trở lên;
e) Để vật nuôi kéo xe mà không có người điều khiển;
g) Điều khiển xe không có báo hiệu theo quy định.
2. Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với một trong các hành vi vi phạm sau đây:
a) Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
b) Dẫn dắt vật nuôi chạy theo khi đang điều khiển hoặc ngồi trên phương tiện giao thông đường bộ;
c) Điều khiển, dẫn dắt vật nuôi đi không đúng phần đường quy định, đi vào đường cấm, khu vực cấm, đi vào phần đường của xe cơ giới.
3. Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển, dẫn dắt vật nuôi, điều khiển xe vật nuôi kéo đi vào đường cao tốc.
Điều 12. Xử phạt, trừ điểm giấy phép lái xe các hành vi vi phạm khác về quy tắc giao thông đường bộ; sử dụng lòng đường, vỉa hè vào mục đích khác
1. Phạt tiền từ 100.000 đồng đến 200.000 đồng đối với người được chở trên xe đạp, xe đạp máy sử dụng ô (dù).
2. Phạt tiền từ 200.000 đồng đến 250.000 đồng đối với cá nhân thực hiện một trong các hành vi vi phạm sau đây:
a) Tập trung đông người trái phép, nằm, ngồi trên đường bộ gây cản trở giao thông;

Đi bộ mà đu bám theo xe đang chạy thì bị phạt nhiêu?
````

### Answer

````text
Đi bộ mà đu, bám vào phương tiện giao thông đang chạy sẽ bị phạt tiền từ 150.000 đồng đến 250.000 đồng theo điểm c khoản 1 Điều 10 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 24. E11-test-20261208T020430Z / A020 (group A)

- as_of: 2026-12-02

### Question

Người điều khiển xe mô tô đỗ xe trên phần đường dành cho người đi bộ qua đường bị phạt bao nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm e]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên điểm đón, trả khách, nơi đường bộ giao nhau, trên phần đường dành cho người đi bộ qua đường; dừng xe nơi có biển “Cấm dừng xe và đỗ xe”; đỗ xe tại nơi có biển “Cấm đỗ xe” hoặc biển “Cấm dừng xe và đỗ xe”; không tuân thủ các quy định về dừng xe, đỗ xe tại nơi đường bộ giao nhau cùng mức với đường sắt; dừng xe, đỗ xe trong phạm vi hành lang an toàn giao thông đường sắt;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm a]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm c]
Phạt tiền từ 600.000 đồng đến 800.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên cầu;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 5 > Điểm b]
Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chuyển hướng không nhường quyền đi trước cho: người đi bộ, xe lăn của người khuyết tật qua đường tại nơi có vạch kẻ đường dành cho người đi bộ; xe thô sơ đang đi trên phần đường dành cho xe thô sơ;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm d]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe ở lòng đường gây cản trở giao thông; tụ tập từ 03 xe trở lên ở lòng đường, trong hầm đường bộ; đỗ, để xe ở lòng đường, vỉa hè trái phép;
Hiệu lực: từ 01/01/2025 đến nay

[6] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 7. Xử phạt, trừ điểm giấy phép lái của người điều khiển xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 13 > Điểm a]
Ngoài việc bị áp dụng hình thức xử phạt, người điều khiển xe thực hiện hành vi vi phạm còn bị trừ điểm giấy phép lái xe như sau:
Thực hiện hành vi quy định tại điểm b khoản 3; khoản 5; điểm b, điểm c, điểm d khoản 6; điểm a khoản 7 Điều này bị trừ điểm giấy phép lái xe 02 điểm;
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm a khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm d khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm e khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm c khoản 3 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 600.000 đồng đến 800.000 đồng
- điểm b khoản 5 Điều 7 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): xe mô tô, xe gắn máy; phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng; trừ 2 điểm giấy phép lái xe

Người điều khiển xe mô tô đỗ xe trên phần đường dành cho người đi bộ qua đường bị phạt bao nhiêu tiền?
````

### Answer

````text
Người điều khiển xe mô tô đỗ xe trên phần đường dành cho người đi bộ qua đường bị phạt tiền từ 400.000 đồng đến 600.000 đồng theo điểm e khoản 2 Điều 7 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 25. E3-test-20261208T012721Z / B066 (group B)

- as_of: 2024-01-25

### Question

Ngày 25/01/2024, nếu tôi dừng hoặc đỗ xe mô tô trên phần đường xe chạy ở đoạn đường ngoài đô thị có lề đường thì mức phạt sẽ như thế nào?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 6. Xử phạt người điều khiển xe mô tô, xe gắn máy (kể cả xe máy điện), các loại xe tương tự xe mô tô và các loại xe tương tự xe gắn máy vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm a]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường;
Hiệu lực: từ 01/01/2022 đến hết 31/12/2024

[2] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 7. Xử phạt người điều khiển máy kéo, xe máy chuyên dùng (sau đây gọi chung là xe) vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm d]
Phạt tiền từ 300.000 đồng đến 400.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường rộng; dừng xe, đỗ xe không sát mép đường phía bên phải theo chiều đi ở nơi đường có lề đường hẹp hoặc không có lề đường; dừng xe, đỗ xe ngược với chiều lưu thông của làn đường; dừng xe, đỗ xe trên dải phân cách cố định ở giữa hai phần đường xe chạy; dừng xe, đỗ xe không đúng vị trí quy định ở những đoạn đường đã có bố trí nơi dừng xe, đỗ xe; đỗ xe trên dốc không chèn bánh; dừng xe nơi có biển “Cấm dừng xe và đỗ xe”; đỗ xe nơi có biển “Cấm đỗ xe” hoặc biển “Cấm dừng xe và đỗ xe”, trừ hành vi vi phạm quy định tại điểm a khoản 6 Điều này;
Hiệu lực: từ 01/01/2022 đến hết 31/12/2024

[3] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 8. Xử phạt người điều khiển xe đạp, xe đạp máy (kể cả xe đạp điện), người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 1 > Điểm đ]
Phạt tiền từ 80.000 đồng đến 100.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[4] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 5. Xử phạt người điều khiển xe ô tô và các loại xe tương tự xe ô tô vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm g]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Dừng xe, đỗ xe trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường rộng; dừng xe, đỗ xe không sát mép đường phía bên phải theo chiều đi ở nơi đường có lề đường hẹp hoặc không có lề đường; dừng xe, đỗ xe ngược với chiều lưu thông của làn đường; dừng xe, đỗ xe trên dải phân cách cố định ở giữa hai phần đường xe chạy; đỗ xe trên dốc không chèn bánh; mở cửa xe, để cửa xe mở không bảo đảm an toàn;
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

[5] (100/2019/NĐ-CP)
[Nghị định 100/2019/NĐ-CP > Điều 12. Xử phạt các hành vi vi phạm quy định về sử dụng, khai thác trong phạm vi đất dành cho đường bộ > Khoản 6 > Điểm i]
Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với cá nhân, từ 8.000.000 đồng đến 12.000.000 đồng đối với tổ chức thực hiện một trong các hành vi vi phạm sau đây:
Chiếm dụng phần đường xe chạy hoặc lề đường của đường ngoài đô thị từ 20 m2 trở lên làm nơi trông, giữ xe.
Hiệu lực: từ 01/01/2020 đến hết 31/12/2024

Ngày 25/01/2024, nếu tôi dừng hoặc đỗ xe mô tô trên phần đường xe chạy ở đoạn đường ngoài đô thị có lề đường thì mức phạt sẽ như thế nào?
````

### Answer

````text
Ngày 25/01/2024, nếu bạn dừng hoặc đỗ xe mô tô trên phần đường xe chạy ở đoạn đường ngoài đô thị nơi có lề đường thì sẽ bị phạt tiền từ 300.000 đồng đến 400.000 đồng theo điểm a khoản 2 Điều 6 Nghị định 100/2019/NĐ-CP.
````

human: faithful yes/no

## 26. E3-test-20261208T012721Z / A093 (group A)

- as_of: 2026-12-02

### Question

Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải không có dây đai an toàn tại các vị trí ghế ngồi, giường nằm theo quy định là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 20. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô chở hành khách, ô tô chở người và các loại xe tương tự xe ô tô chở hành khách vi phạm quy định về bảo đảm trật tự, an toàn giao thông > Khoản 3 > Điểm h]
Phạt tiền từ 600.000 đồng đến 800.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe ô tô kinh doanh vận tải không có dây đai an toàn tại các vị trí ghế ngồi, giường nằm theo quy định (trừ xe buýt nội tỉnh);
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 26. Xử phạt các hành vi vi phạm quy định về trật tự, an toàn giao thông đường bộ trong vận tải đường bộ, dịch vụ hỗ trợ vận tải đường bộ > Khoản 4 > Điểm đ]
Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với cá nhân, từ 6.000.000 đồng đến 8.000.000 đồng đối với tổ chức kinh doanh vận tải, dịch vụ hỗ trợ vận tải thực hiện một trong các hành vi vi phạm sau đây:
Sử dụng xe ô tô kinh doanh vận tải hành khách không có dây đai an toàn tại các vị trí ghế ngồi, giường nằm theo quy định (trừ xe buýt nội tỉnh);
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 12. Xử phạt, trừ điểm giấy phép lái xe các hành vi vi phạm khác về quy tắc giao thông đường bộ; sử dụng lòng đường, vỉa hè vào mục đích khác > Khoản 4]
Phạt tiền từ 350.000 đồng đến 400.000 đồng đối với người được chở trên xe ô tô không thắt dây đai an toàn (tại vị trí có trang bị dây đai an toàn) khi xe đang chạy.
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 6. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô, xe chở người bốn bánh có gắn động cơ, xe chở hàng bốn bánh có gắn động cơ và các loại xe tương tự xe ô tô vi phạm quy tắc giao thông đường bộ > Khoản 3 > Điểm l]
Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Chở người trên xe ô tô không thắt dây đai an toàn (tại vị trí có trang bị dây đai an toàn) khi xe đang chạy;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 26. Xử phạt các hành vi vi phạm quy định về trật tự, an toàn giao thông đường bộ trong vận tải đường bộ, dịch vụ hỗ trợ vận tải đường bộ > Khoản 4 > Điểm e]
Phạt tiền từ 3.000.000 đồng đến 4.000.000 đồng đối với cá nhân, từ 6.000.000 đồng đến 8.000.000 đồng đối với tổ chức kinh doanh vận tải, dịch vụ hỗ trợ vận tải thực hiện một trong các hành vi vi phạm sau đây:
Sử dụng xe ô tô kinh doanh vận tải chở trẻ em mầm non, học sinh tiểu học, xe ô tô kinh doanh vận tải kết hợp với hoạt động đưa đón trẻ em mầm non, học sinh tiểu học không có dây đai an toàn phù hợp với lứa tuổi hoặc không có ghế ngồi phù hợp với lứa tuổi theo quy định;
Hiệu lực: từ 01/01/2026 đến nay

Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải không có dây đai an toàn tại các vị trí ghế ngồi, giường nằm theo quy định là bao nhiêu?
````

### Answer

````text
Mức phạt hiện nay đối với người điều khiển xe ô tô kinh doanh vận tải không có dây đai an toàn tại các vị trí ghế ngồi, giường nằm theo quy định (trừ xe buýt nội tỉnh) là từ 600.000 đồng đến 800.000 đồng (điểm h khoản 3 Điều 20 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no

## 27. E3-test-20261208T012721Z / A055 (group A)

- as_of: 2026-12-02

### Question

Chạy xe máy mà không nghe hiệu lệnh của người điều khiển giao thông thì phạt nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 7 > Điểm b]
Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh, hướng dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 7 > Điểm c]
Phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh của đèn tín hiệu giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 6 > Điểm e]
Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không tuân thủ các quy định khi vào hoặc ra đường cao tốc; điều khiển xe chạy ở làn dừng xe khẩn cấp hoặc phần lề đường của đường cao tốc; không tuân thủ quy định về khoảng cách an toàn đối với xe chạy liền trước khi chạy trên đường cao tốc;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 9. Xử phạt người điều khiển xe đạp, xe đạp máy, người điều khiển xe thô sơ khác vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm b]
Phạt tiền từ 150.000 đồng đến 250.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành hiệu lệnh, chỉ dẫn của người điều khiển giao thông hoặc người kiểm soát giao thông;
Hiệu lực: từ 01/01/2025 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 8. Xử phạt người điều khiển xe máy chuyên dùng vi phạm quy tắc giao thông đường bộ > Khoản 9 > Điểm d]
Phạt tiền từ 18.000.000 đồng đến 20.000.000 đồng đối với người điều khiển xe thực hiện một trong các hành vi vi phạm sau đây:
Không chấp hành yêu cầu kiểm tra về chất ma túy hoặc chất kích thích khác mà pháp luật cấm sử dụng của người thi hành công vụ;
Hiệu lực: từ 01/01/2025 đến nay

Chạy xe máy mà không nghe hiệu lệnh của người điều khiển giao thông thì phạt nhiêu tiền?
````

### Answer

````text
Chạy xe máy mà không nghe hiệu lệnh của người điều khiển giao thông thì bị phạt tiền từ 6.000.000 đồng đến 8.000.000 đồng theo điểm b khoản 7 Điều 8 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 28. E11-test-20261208T020430Z / A095 (group A)

- as_of: 2026-12-02

### Question

Đi bộ mà đu bám theo xe đang chạy thì bị phạt nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 10. Xử phạt người đi bộ vi phạm quy tắc giao thông đường bộ > Khoản 2 > Điểm c]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người đi bộ thực hiện một trong các hành vi vi phạm sau đây:
Đu, bám vào phương tiện giao thông đang chạy.
Hiệu lực: từ 01/01/2025 đến nay

[2] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 30. Người đi bộ; trẻ em, phụ nữ mang thai, người già yếu, người khuyết tật, người mất năng lực hành vi dân sự tham gia giao thông đường bộ]
1. Người đi bộ phải tuân thủ các quy định sau đây:
a) Phải đi trên vỉa hè, lề đường, đường dành riêng cho người đi bộ; trường hợp đường không có vỉa hè, lề đường, đường dành riêng cho người đi bộ thì người đi bộ phải đi sát mép đường bên phải theo chiều đi của mình;
b) Chỉ được qua đường ở những nơi có đèn tín hiệu, có vạch kẻ đường hoặc có cầu vượt, hầm dành cho người đi bộ và phải tuân thủ tín hiệu chỉ dẫn, báo hiệu đường bộ. Trường hợp không có đèn tín hiệu, vạch kẻ đường, cầu vượt, hầm dành cho người đi bộ thì phải quan sát các xe đang đi tới, chỉ qua đường khi bảo đảm an toàn, khi qua đường phải có tín hiệu bằng tay;
c) Không được vượt qua dải phân cách, đu, bám vào phương tiện giao thông đường bộ đang di chuyển; khi mang, vác vật cồng kềnh phải bảo đảm an toàn và không gây trở ngại cho người và phương tiện tham gia giao thông đường bộ.
2. Trẻ em, phụ nữ mang thai, người già yếu, người khuyết tật, người mất năng lực hành vi dân sự tham gia giao thông đường bộ được quy định như sau:
a) Trẻ em dưới 07 tuổi khi đi qua đường phải có người lớn dẫn dắt;
b) Người khuyết tật sử dụng xe lăn có động cơ hoặc không có động cơ phải đi trên vỉa hè, lề đường và nơi có vạch kẻ đường dành cho người đi bộ và xe thô sơ;
c) Người khiếm thị khi đi trên đường bộ phải có người dẫn dắt hoặc có công cụ để báo hiệu cho người khác nhận biết là người khiếm thị;
d) Người mất năng lực hành vi dân sự khi đi trên đường bộ phải có người dẫn dắt;
đ) Mọi người có trách nhiệm giúp đỡ trẻ em dưới 07 tuổi, phụ nữ mang thai, người già yếu, người khuyết tật, người mất năng lực hành vi dân sự khi đi qua đường.
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 12. Xử phạt, trừ điểm giấy phép lái xe các hành vi vi phạm khác về quy tắc giao thông đường bộ; sử dụng lòng đường, vỉa hè vào mục đích khác > Khoản 2 > Điểm đ]
Phạt tiền từ 200.000 đồng đến 250.000 đồng đối với cá nhân thực hiện một trong các hành vi vi phạm sau đây:
Người được chở trên xe đạp, xe đạp máy bám, kéo, đẩy xe khác, vật khác, mang vác vật cồng kềnh;
Hiệu lực: từ 01/01/2025 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 12. Xử phạt, trừ điểm giấy phép lái xe các hành vi vi phạm khác về quy tắc giao thông đường bộ; sử dụng lòng đường, vỉa hè vào mục đích khác > Khoản 5 > Điểm a]
Phạt tiền từ 400.000 đồng đến 600.000 đồng đối với người được chở trên xe mô tô, xe gắn máy, các loại xe tương tự xe mô tô, các loại xe tương tự xe gắn máy thực hiện một trong các hành vi vi phạm sau đây:
Bám, kéo, đẩy xe khác, vật khác, dẫn dắt vật nuôi, mang vác vật cồng kềnh, đứng trên yên, giá đèo hàng hoặc ngồi trên tay lái của xe;
Hiệu lực: từ 01/01/2025 đến nay

[5] (36/2024/QH15)
[Luật 36/2024/QH15 > Điều 33. Người lái xe, người được chở, hàng hóa xếp trên xe mô tô, xe gắn máy]
1. Người lái xe mô tô hai bánh, xe gắn máy chỉ được chở một người, trừ những trường hợp sau thì được chở tối đa hai người:
a) Chở người bệnh đi cấp cứu;
b) Áp giải người có hành vi vi phạm pháp luật;
c) Trẻ em dưới 12 tuổi;
d) Người già yếu hoặc người khuyết tật.
2. Người lái xe, người được chở trên xe mô tô hai bánh, xe mô tô ba bánh, xe gắn máy phải đội mũ bảo hiểm theo đúng quy chuẩn kỹ thuật quốc gia và cài quai đúng quy cách.
3. Người lái xe mô tô hai bánh, xe mô tô ba bánh, xe gắn máy không được thực hiện các hành vi sau đây:
a) Đi xe dàn hàng ngang;
b) Đi xe vào phần đường dành cho người đi bộ và phương tiện khác;
c) Sử dụng ô, thiết bị âm thanh, trừ thiết bị trợ thính;
d) Buông cả hai tay; đi xe bằng một bánh đối với xe mô tô, xe gắn máy hai bánh; đi xe bằng hai bánh đối với xe mô tô, xe gắn máy ba bánh;
đ) Sử dụng xe để kéo, đẩy xe khác, vật khác, dẫn dắt vật nuôi, mang, vác và chở vật cồng kềnh; chở người đứng trên xe, giá đèo hàng hoặc ngồi trên tay lái; xếp hàng hóa trên xe quá giới hạn quy định;
e) Ngồi về một bên điều khiển xe; đứng, nằm trên xe điều khiển xe; thay người lái xe khi xe đang chạy; quay người về phía sau để điều khiển xe hoặc bịt mắt điều khiển xe; sử dụng chân chống hoặc vật khác quệt xuống đường khi xe đang chạy;
g) Hành vi khác gây mất trật tự, an toàn giao thông đường bộ.
4. Người được chở trên xe mô tô hai bánh, xe mô tô ba bánh, xe gắn máy khi tham gia giao thông đường bộ không được thực hiện các hành vi sau đây:
a) Mang, vác vật cồng kềnh;
b) Sử dụng ô;
c) Bám, kéo hoặc đẩy các phương tiện khác;
d) Đứng trên yên, giá đèo hàng hoặc ngồi trên tay lái;
đ) Hành vi khác gây mất trật tự, an toàn giao thông đường bộ.
5. Xe mô tô, xe gắn máy không được xếp hàng hóa vượt quá chiều rộng giá đèo hàng về mỗi bên 0,3 mét, vượt quá về phía sau giá đèo hàng 0,5 mét theo thiết kế của nhà sản xuất; chiều cao xếp hàng hóa tính từ mặt đường xe chạy không vượt quá 02 mét.
Hiệu lực: từ 01/01/2025 đến nay

Bản ghi mức phạt trích từ văn bản (dùng để đối chiếu con số):
- điểm c khoản 2 Điều 10 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): người đi bộ; phạt tiền từ 400.000 đồng đến 600.000 đồng
- điểm đ khoản 2 Điều 12 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): mọi đối tượng; phạt tiền từ 200.000 đồng đến 250.000 đồng
- điểm a khoản 5 Điều 12 Nghị định 168/2024/NĐ-CP (hiệu lực 01/01/2025–nay): mọi đối tượng; phạt tiền từ 400.000 đồng đến 600.000 đồng

Đi bộ mà đu bám theo xe đang chạy thì bị phạt nhiêu?
````

### Answer

````text
Đi bộ mà đu bám theo xe đang chạy bị phạt tiền từ 400.000 đồng đến 600.000 đồng theo điểm c khoản 2 Điều 10 Nghị định 168/2024/NĐ-CP.
````

human: faithful yes/no

## 29. E3-test-20261208T012721Z / B017 (group B)

- as_of: 2019-06-29

### Question

Ngày 29/6/2019 chạy ô tô không có biển số thì phạt nhiêu tiền?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 16. Xử phạt người điều khiển xe ô tô (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 3 > Điểm c]
Phạt tiền từ 800.000 đồng đến 1.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không gắn đủ biển số hoặc gắn biển số không đúng vị trí; biển số không rõ chữ, số; biển số bị bẻ cong, bị che lấp, bị hỏng;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[2] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 18. Xử phạt người điều khiển xe thô sơ vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 1]
Cảnh cáo hoặc phạt tiền từ 50.000 đồng đến 60.000 đồng đối với hành vi điều khiển xe không có đăng ký, không gắn biển số (đối với loại xe có quy định phải đăng ký và gắn biển số).
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[3] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 16. Xử phạt người điều khiển xe ô tô (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 4 > Điểm b]
Phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe không gắn biển số (đối với loại xe có quy định phải gắn biển số);
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[4] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 29. Xử phạt hành vi sản xuất, lắp ráp trái phép phương tiện giao thông cơ giới đường bộ; sản xuất, bán biển số phương tiện giao thông cơ giới đường bộ trái phép > Khoản 1]
Phạt tiền từ 1.000.000 đồng đến 2.000.000 đồng đối với cá nhân, từ 2.000.000 đồng đến 4.000.000 đồng đối với tổ chức thực hiện hành vi bán biển số phương tiện giao thông cơ giới đường bộ không phải là biển số do cơ quan nhà nước có thẩm quyền sản xuất hoặc không được cơ quan nhà nước có thẩm quyền cho phép.
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

[5] (46/2016/NĐ-CP)
[Nghị định 46/2016/NĐ-CP > Điều 16. Xử phạt người điều khiển xe ô tô (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vi phạm quy định về điều kiện của phương tiện khi tham gia giao thông > Khoản 5 > Điểm d]
Phạt tiền từ 4.000.000 đồng đến 6.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe gắn biển số không đúng với Giấy đăng ký xe hoặc biển số không do cơ quan có thẩm quyền cấp;
Hiệu lực: từ 01/08/2016 đến hết 31/12/2019

Ngày 29/6/2019 chạy ô tô không có biển số thì phạt nhiêu tiền?
````

### Answer

````text
Ngày 29/6/2019, hành vi điều khiển ô tô không gắn biển số bị phạt tiền từ 2.000.000 đồng đến 3.000.000 đồng theo điểm b khoản 4 Điều 16 Nghị định 46/2016/NĐ-CP.
````

human: faithful yes/no

## 30. E3-test-20261208T012721Z / A088 (group A)

- as_of: 2026-12-02

### Question

Mức phạt hiện nay đối với người điều khiển xe ô tô tải hoặc máy kéo chở công-ten-nơ mà không sử dụng hoặc sử dụng không đúng cơ cấu khóa hãm công-ten-nơ khiến công-ten-nơ bị xê dịch trong quá trình vận chuyển là bao nhiêu?

### Context (prompt the model saw)

````text
Hôm nay là ngày 02/12/2026.

[1] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 10 > Điểm b]
Phạt tiền từ 18.000.000 đồng đến 22.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Chở công-ten-nơ trên xe (kể cả sơ mi rơ moóc) mà không sử dụng cơ cấu khóa hãm công-ten-nơ với xe hoặc có sử dụng cơ cấu khóa hãm nhưng công-ten-nơ vẫn bị xê dịch trong quá trình vận chuyển.
Hiệu lực: từ 01/01/2025 đến nay

[2] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 8 > Điểm c]
Phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng đối với một trong các hành vi sau đây:
Chở công-ten-nơ trên xe (kể cả sơ mi rơ moóc) không bảo đảm quy chuẩn, tiêu chuẩn kỹ thuật của công-ten-nơ theo quy định;
Hiệu lực: từ 01/01/2025 đến nay

[3] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 8 > Điểm d]
Phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng đối với một trong các hành vi sau đây:
Chở thiết bị có hình dạng thùng hoặc có hình dạng như công-ten-nơ (không phải công-ten-nơ) vượt quá chiều dài toàn bộ được ghi trong chứng nhận kiểm định an toàn kỹ thuật và bảo vệ môi trường của rơ moóc, sơ mi rơ moóc; chở loại hàng không đúng với thông tin ghi trong chứng nhận kiểm định an toàn kỹ thuật và bảo vệ môi trường của rơ moóc, sơ mi rơ moóc;
Hiệu lực: từ 15/08/2026 đến nay

[4] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 8 > Điểm đ]
Phạt tiền từ 8.000.000 đồng đến 12.000.000 đồng đối với một trong các hành vi sau đây:
Vận chuyển hàng trên xe không chằng buộc hoặc có chằng buộc nhưng không bảo đảm an toàn, trừ hành vi vi phạm quy định tại khoản 10 Điều này; vận chuyển hàng rời, vật liệu xây dựng trên xe mà xe không có thành thùng.
Hiệu lực: từ 15/08/2026 đến nay

[5] (168/2024/NĐ-CP)
[Nghị định 168/2024/NĐ-CP > Điều 21. Xử phạt, trừ điểm giấy phép lái xe của người điều khiển xe ô tô tải, máy kéo (bao gồm cả rơ moóc hoặc sơ mi rơ moóc được kéo theo) và các loại xe tương tự xe ô tô vận chuyển hàng hóa vi phạm quy định về bảo đảm trật tự, an toàn giao thông đường bộ với xe ô tô vận chuyển hàng hóa > Khoản 5 > Điểm c]
Phạt tiền từ 3.000.000 đồng đến 5.000.000 đồng đối với một trong các hành vi vi phạm sau đây:
Điều khiển xe ô tô tham gia kinh doanh vận tải hàng hóa không lắp thiết bị giám sát hành trình hoặc có lắp thiết bị giám sát hành trình nhưng không có tác dụng trong quá trình xe tham gia giao thông theo quy định hoặc làm sai lệch dữ liệu của thiết bị giám sát hành trình lắp trên xe ô tô;
Hiệu lực: từ 01/01/2025 đến nay

Mức phạt hiện nay đối với người điều khiển xe ô tô tải hoặc máy kéo chở công-ten-nơ mà không sử dụng hoặc sử dụng không đúng cơ cấu khóa hãm công-ten-nơ khiến công-ten-nơ bị xê dịch trong quá trình vận chuyển là bao nhiêu?
````

### Answer

````text
Mức phạt hiện nay đối với người điều khiển xe ô tô tải hoặc máy kéo chở công-ten-nơ mà không sử dụng hoặc sử dụng không đúng cơ cấu khóa hãm công-ten-nơ khiến công-ten-nơ bị xê dịch trong quá trình vận chuyển là từ 18.000.000 đồng đến 22.000.000 đồng (điểm b khoản 10 Điều 21 Nghị định 168/2024/NĐ-CP).
````

human: faithful yes/no
