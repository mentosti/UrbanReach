<!--
BẢN THẢO TIẾNG VIỆT (C12) — bản dịch đầy đủ của docs/paper_draft.md.

Lưu ý sử dụng:
  • EIUSC 2026 yêu cầu bản thảo nộp bằng TIẾNG ANH (docs/paper_draft.md là bản nộp).
    Bản tiếng Việt này dùng cho phản biện nội bộ, báo cáo với trường, và phổ biến
    kết quả cho các bên liên quan trong nước.
  • Hình ảnh dùng chung với bản tiếng Anh (docs/figures/); số thứ tự tệp trùng số
    hình (Hình N -> figN_*.png): Hình 1 fig1_pipeline ·
    Hình 2 fig2_workflow · Hình 3 fig3_validation · Hình 4 fig4_hcmc_choropleth ·
    Hình 5 fig5_distribution · Hình 6 fig6_bd_education_zones ·
    Hình 7(a) fig7a_app_map_explorer.jpg + (b) fig7b_app_underserved_zones.jpg.
  • Tài liệu tham khảo giữ nguyên tiếng Anh theo chuẩn APA 7.
  • Các phương trình (1)–(3) viết bằng lời, cần dàn trang lại khi đưa vào mẫu Word.
-->

# URBANREACH: PHÂN TÍCH KHẢ NĂNG TIẾP CẬN ĐÔ THỊ DỰA TRÊN DỮ LIỆU TẠI THÀNH PHỐ HỒ CHÍ MINH VÀ BÌNH DƯƠNG

**Đỗ Đặng Thanh Huy 1\*, Nguyễn Ngọc Thanh 1, Đặng Thái Đoàn 1**

*1 Trường Đại học Quốc tế Miền Đông (Eastern International University), Bình Dương, Việt Nam;*
*huy.do@eiu.edu.vn, thanh.nguyenngoc@eiu.edu.vn, doan.dang@eiu.edu.vn*
(\*) Tác giả liên hệ

---

**Tóm tắt:** Quá trình đô thị hóa nhanh ở miền Nam Việt Nam đang làm gia tăng chênh lệch về mức độ thuận tiện mà người dân có thể tiếp cận các dịch vụ thiết yếu hằng ngày như y tế, trường học, chợ và giao thông công cộng. Nghiên cứu này giới thiệu UrbanReach, một khung phân tích mở và có thể tái lập để đo lường khả năng tiếp cận bằng đi bộ ở độ phân giải không gian cao, cùng một bảng thông tin tương tác biến kết quả thành công cụ quy hoạch. Phạm vi nghiên cứu gồm Thành phố Hồ Chí Minh (cũ), đóng vai trò địa bàn kiểm chứng, và Bình Dương (cũ), mục tiêu chính của nghiên cứu; hai đơn vị này đã được sáp nhập hành chính năm 2025. Không gian được chia thành các ô lục giác theo hệ thống H3 ở độ phân giải 9. Với mỗi ô, khung phân tích tính số dịch vụ trong bán kính hai ki-lô-mét, thời gian đi bộ đến dịch vụ gần nhất, và số dịch vụ tiếp cận được trong một ngưỡng thời gian đi bộ tùy chọn. Thời gian đi bộ được ước lượng từ khoảng cách đường chim bay và kiểm định với thời gian định tuyến thực tế, đạt hệ số tương quan khoảng 0,97 trên hai nghìn chuyến đi mẫu. Phân cụm theo mật độ sau đó xác định các vùng thiếu hụt dịch vụ liền dải và định lượng mức thiếu hụt theo từng nhóm dịch vụ. Kết quả cho thấy khả năng tiếp cận tập trung mạnh ở các lõi đô thị mật độ cao, trong khi các vùng nông thôn rộng lớn của Bình Dương là những "vùng trắng" dịch vụ trên diện rộng.

**Từ khóa:** khả năng tiếp cận đô thị; thành phố 15 phút; lưới lục giác H3; điểm tiện ích; phân cụm không gian; Bình Dương.

---

## GIỚI THIỆU

Khả năng tiếp cận các dịch vụ hằng ngày là một yếu tố nền tảng của chất lượng sống đô thị và là mối quan tâm ngày càng lớn tại các thành phố tăng trưởng nhanh ở Nam bán cầu. Việc một người dân có thể đi bộ tới phòng khám, trường học, chợ hay trạm xe buýt hay không ảnh hưởng trực tiếp đến sức khỏe, giáo dục và cơ hội kinh tế; và sự tiếp cận không đồng đều sẽ tái tạo bất bình đẳng không gian. Theo nghĩa của địa lý giao thông, khả năng tiếp cận là mức độ dễ dàng mà con người có thể với tới những cơ hội mà họ cần, và việc đo lường khái niệm này có một truyền thống nghiên cứu lâu dài (Geurs & van Wee, 2004). Các thước đo cơ hội tích lũy đơn giản đếm số cơ sở tiếp cận được trong một ngân sách khoảng cách hoặc thời gian; các thước đo trọng lực chiết khấu cơ hội theo khoảng cách; còn các phương pháp vùng phục vụ nổi, như phương pháp hai bước (2SFCA) và phiên bản mở rộng của nó, cân đối thêm giữa cung và cầu (Luo & Qi, 2009; Luo & Wang, 2003). Mỗi cách tiếp cận đánh đổi giữa nhu cầu dữ liệu và tính hiện thực: các phương pháp vùng phục vụ cần dữ liệu về công suất cơ sở và nhu cầu chi tiết vốn hiếm khi có ở các đô thị Việt Nam, trong khi các thước đo cơ hội tích lũy và cơ-sở-gần-nhất chỉ cần tọa độ cơ sở và một mô hình di chuyển, nên phù hợp với dữ liệu mở và chưa đầy đủ.

Ý tưởng này gần đây được phổ biến rộng rãi dưới tên gọi "thành phố 15 phút", trong đó phần lớn nhu cầu hằng ngày nằm trong tầm một quãng đi bộ hoặc đạp xe ngắn từ nhà (Moreno et al., 2021); các nguyên lý và thách thức triển khai của khái niệm này đã được tổng quan hệ thống (Khavarian-Garmsir et al., 2023). Một dòng nghiên cứu định lượng đang phát triển nhanh đo khoảng cách giữa các thành phố thực và lý tưởng đó: đo mức lân cận theo nhiều ngưỡng thời gian cho hơn năm trăm đô thị Hoa Kỳ và New Zealand (T. M. Logan et al., 2022), so sánh khả năng tiếp cận đi bộ 15 phút giữa các thành phố châu Âu và chỉ ra bất bình đẳng lõi–ngoại vi có hệ thống (Vale & Lopes, 2023), định lượng hành vi thực tế bằng dữ liệu di chuyển của con người (Abbiasov et al., 2024), và đề xuất một khung dựa trên dữ liệu mở có tính đến phân bố dân cư thực (Bruno et al., 2024) — tiếp nối các nỗ lực lập bản đồ tiếp cận toàn cầu trước đó (Weiss et al., 2018). Tuy vậy, phần lớn các nghiên cứu này tập trung vào Bắc Mỹ, châu Âu hoặc Trung Quốc; đo lường điều tương tự ở độ phân giải đủ mịn để định hướng đầu tư, trong bối cảnh Đông Nam Á nơi dữ liệu mở chất lượng cao còn khan hiếm, vẫn là việc khó.

Miền Nam Việt Nam là một trường hợp điển hình. Thành phố Hồ Chí Minh là đô thị lớn nhất cả nước, trong khi tỉnh Bình Dương (cũ) liền kề đã đô thị hóa nhanh chóng quanh các khu công nghiệp thu hút lực lượng lao động nhập cư đông đảo. Việc cung cấp dịch vụ chưa theo kịp mô hình tăng trưởng dàn trải, dẫn dắt bởi công nghiệp này, và các huyện nông thôn vẫn được phục vụ rất mỏng. Tháng 7 năm 2025, một cuộc cải cách hành chính đã sáp nhập Bình Dương vào Thành phố Hồ Chí Minh và bãi bỏ cấp quận/huyện, thay nhiều phường/xã cũ bằng số đơn vị ít hơn nhưng lớn hơn. Cuộc cải cách này vừa là động lực của nghiên cứu, vì các nhà quy hoạch nay phải quản lý một lãnh thổ hợp nhất mở rộng, vừa là thách thức phương pháp, vì hồ sơ ranh giới và số liệu điều tra dân số mô tả khu vực này nằm vắt qua thời điểm cải cách.

Bằng chứng nghiên cứu trong nước còn mỏng và đơn lẻ. Các nghiên cứu về Thành phố Hồ Chí Minh đã ghi nhận gradient lõi–ngoại vi rõ rệt trong tiếp cận công viên, với các cộng đồng ngoại vi được phục vụ kém hơn hẳn khu trung tâm (Hoang et al., 2019), và cho thấy từ 1,1 đến 1,2 triệu dân sống ngoài phạm vi ba mươi phút lái xe tới bệnh viện hoặc mười lăm phút tới phòng khám (Le et al., 2022). Gần đây hơn, một nghiên cứu tại Huế đã khảo sát mức tiếp cận hạ tầng xã hội của cư dân các khu đô thị mới (Thieu, 2024), cho thấy mối quan tâm trong nước đang tăng. Những nghiên cứu này có giá trị nhưng mỗi công trình chỉ xét một loại dịch vụ hoặc một khu vực đơn lẻ, đều thực hiện trước cuộc sáp nhập 2025, và không được cung cấp dưới dạng công cụ mà nhà quy hoạch có thể truy vấn. Nghiên cứu khả năng tiếp cận ở Việt Nam hiếm khi tích hợp nhiều nhóm dịch vụ, phân mảnh không gian mịn, hay giao diện định tuyến, và hầu như chưa xử lý sự gián đoạn ranh giới do cải cách hành chính gây ra.

Bài báo này giới thiệu UrbanReach, một khung phân tích gọn nhẹ và có thể tái lập, đo lường khả năng tiếp cận bằng đi bộ tới các tiện ích đô thị thuộc bảy nhóm dịch vụ và công bố kết quả dưới dạng bảng thông tin tương tác. Thành phố Hồ Chí Minh đóng vai trò địa bàn kiểm chứng giàu dữ liệu; Bình Dương là mục tiêu thực tiễn. Nghiên cứu có bốn đóng góp. Thứ nhất, một quy trình xử lý tái lập được tính các chỉ số tiếp cận theo từng ô trên lưới lục giác H3 cho hai khu vực, từ hỗn hợp dữ liệu thương mại, dữ liệu mở và dữ liệu cộng đồng, đồng thời tái dựng địa lý hành chính trước sáp nhập để có thể gắn số liệu thống kê lịch sử vào các đơn vị hiện hành. Thứ hai, ước lượng thời gian đi bộ theo đường chim bay mà quy trình dựa vào được kiểm định với một giao diện định tuyến trên một mẫu phân tầng lớn. Thứ ba, một phương pháp dựa trên mật độ phát hiện các vùng thiếu hụt dịch vụ liền dải và định lượng mức thiếu hụt theo nhóm dịch vụ, đồng thời quy thuộc đúng các vùng trải trên nhiều quận/huyện. Thứ tư, toàn bộ kết quả được cung cấp dưới dạng một công cụ quy hoạch phản hồi nhanh, hoạt động được cả khi ngoại tuyến. Phần còn lại của bài báo mô tả khu vực nghiên cứu và phương pháp, trình bày độ phủ dữ liệu, kết quả kiểm định và các mô thức tiếp cận của hai khu vực, rồi thảo luận các hạn chế và hàm ý chính sách.

## PHƯƠNG PHÁP NGHIÊN CỨU

*Khu vực nghiên cứu và khung không gian*

Nghiên cứu bao phủ hai tỉnh/thành cũ mà cuộc cải cách 2025 đã sáp nhập thành một Thành phố Hồ Chí Minh mở rộng: Thành phố Hồ Chí Minh (cũ) và Bình Dương (cũ). Hai khu vực được xử lý như hai vùng nghiên cứu riêng biệt, để đô thị giàu dữ liệu kiểm chứng phương pháp trước khi áp dụng cho mục tiêu chính. Hình 1 trình bày tổng quan khung phân tích, từ nguồn dữ liệu qua quy trình xử lý đến bảng thông tin.

Mỗi khu vực được phân mảnh bằng hệ thống chỉ mục lục giác phân cấp H3 của Uber (Uber Technologies, 2023) ở độ phân giải 9, cho các ô khoảng 0,12 ki-lô-mét vuông với khoảng cách giữa tâm hai ô kề nhau khoảng 0,37 ki-lô-mét. Lưới lục giác phủ kín mặt phẳng mà không có thiên lệch hướng như lưới ô vuông, giữ khoảng cách gần như không đổi giữa tâm các ô lân cận, và lồng nhau theo cấp bậc, cho phép gộp chính các ô đó thành cụm thô hơn khi cần; loại lưới này nay đã phổ biến trong lập bản đồ khả năng tiếp cận (Abbiasov et al., 2024). Thành phố Hồ Chí Minh (cũ) được phủ bởi 16.858 ô và Bình Dương (cũ) bởi 22.367 ô.

Việc xử lý cuộc cải cách 2025 là một yêu cầu phương pháp chứ không phải chi tiết phụ. Ranh giới hành chính hiện hành không còn chứa các quận/huyện và phường/xã cũ mà số liệu điều tra dân số lịch sử mô tả. Địa lý trước cải cách — ranh giới tỉnh cũ, cấp quận/huyện và các phường/xã cũ — được khôi phục từ lịch sử OpenStreetMap bằng các truy vấn "attic" gắn mốc thời gian trước ngày cải cách (OpenStreetMap contributors, 2025). Để gắn số liệu điều tra lịch sử vào các phường/xã hiện hành, một bảng tương ứng hình học cũ–mới được xây dựng từ các đa giác khôi phục được và dùng để phân bổ lại số liệu dân số.

*Nguồn dữ liệu*

Điểm tiện ích (POI) được tập hợp cho bảy nhóm dịch vụ — mua sắm, tài chính, y tế, giáo dục, hành chính, giao thông và giải trí — gồm hai mươi lăm loại cơ sở cụ thể. Với Thành phố Hồ Chí Minh (cũ), 15.381 điểm được lấy từ một bộ dữ liệu GIS thương mại. Với Bình Dương (cũ), 3.587 điểm được tập hợp bằng cách kết hợp trích xuất OpenStreetMap cắt theo đa giác tỉnh cũ khôi phục được (2.148 điểm) với một đợt thu thập có chủ đích từ Google Maps (1.439 điểm) chạy theo từng cặp phường/xã–nhóm dịch vụ; riêng dữ liệu mở là quá mỏng bên ngoài đô thị trung tâm. Mọi điểm đều có tọa độ đã kiểm tra và nhóm dịch vụ đã ánh xạ.

Thuộc tính nhân khẩu học lấy từ Tổng điều tra Dân số và Nhà ở Việt Nam 2019 (General Statistics Office of Vietnam, 2019), gắn vào các ô lục giác thông qua phường/xã, với tổng dân số được cập nhật theo số liệu chính thức năm 2025 công bố kèm nghị quyết sáp nhập. Vì số liệu chính thức 2025 chỉ tồn tại cho các phường/xã mới sau sáp nhập trong khi phân tích dùng các phường/xã cũ mịn hơn, tổng dân số được điều hòa qua thay đổi ranh giới bằng nội suy không gian có trọng số dân số: số liệu chính thức của mỗi phường/xã mới được phân bổ cho các phường/xã cũ hợp thành theo tỷ lệ dân số điều tra 2019 của chúng — cách tiếp cận "cầu nối" chuẩn để điều hòa số liệu thống kê qua các thay đổi địa giới điều tra dân số (J. R. Logan et al., 2014). Nhờ vậy, tổng theo quận/huyện và toàn thành khớp chính xác với số liệu chính thức 2025, và phép nội suy chỉ ảnh hưởng đến cách phân chia bên trong từng phường/xã sáp nhập; độ vững của các kết quả dựa trên dân số trước lựa chọn này được báo cáo cùng phần kết quả. Cơ cấu tuổi giữ phân bố của tổng điều tra 2019.

Để nắm bắt chất lượng dịch vụ theo cảm nhận, điểm đánh giá công khai của từng cơ sở được thu thập bằng một quy trình hai giai đoạn: thu thập bằng chứng ứng viên thô một lần, rồi đối sánh ngoại tuyến với bộ dữ liệu theo nguyên tắc nghiêm ngặt "đúng-hoặc-bỏ-trống", sao cho một cơ sở chỉ nhận điểm đánh giá khi phép đối sánh là không mơ hồ. Điểm đánh giá phục vụ chức năng gợi ý và không phải là yêu cầu của các chỉ số cốt lõi.

*Các chỉ số khả năng tiếp cận*

Với mỗi ô lục giác và mỗi nhóm dịch vụ, quy trình tính ba chỉ số cốt lõi nêu trong đề cương dự án: số cơ sở trong bán kính hai ki-lô-mét, thời gian đi bộ tới cơ sở gần nhất, và số cơ sở tiếp cận được trong một ngưỡng thời gian đi bộ tùy chọn. Đây là các thước đo cơ hội tích lũy và cơ-sở-gần-nhất, được chọn vì tính minh bạch và chỉ cần tọa độ cơ sở. Ngưỡng tiếp cận được đưa ra cho người dùng dưới dạng bộ lọc với các giá trị năm, mười, mười lăm và ba mươi phút, để cùng một dữ liệu phục vụ nhiều định nghĩa khác nhau về "gần". Hình 2 tóm tắt quy trình theo từng ô, từ khoảng cách đến các vùng thiếu hụt.

Thời gian đi bộ được ước lượng từ khoảng cách đường chim bay giữa tâm ô và cơ sở, dùng một hệ số đường vòng cố định và một tốc độ đi bộ không đổi, như Phương trình (1),

    t = 1,35 d / v ,                                    (1)

trong đó t là thời gian đi bộ ước lượng tính bằng giây, d là khoảng cách đường chim bay tính bằng mét, v là tốc độ đi bộ 1,389 mét mỗi giây (năm ki-lô-mét mỗi giờ), và 1,35 là hệ số đường vòng phóng đại khoảng cách đường chim bay để xấp xỉ quãng đường thực trên mạng lưới phố. Một cơ sở được tính là tiếp cận được trong một ngưỡng khi t không vượt quá ngưỡng đó và cơ sở nằm trong bán kính hai ki-lô-mét.

Bốn chỉ số tổng hợp tóm lược các chỉ số theo nhóm. Chỉ số tiếp cận có trọng số, trong công cụ gọi là điểm thành phố 15 phút, được tính như Phương trình (2),

    S = 100 nhân tổng theo c của ( w_c n_c ) ,          (2)

trong đó n_c là số cơ sở nhóm c trong bán kính hai ki-lô-mét đã chuẩn hóa min-max, và w_c là trọng số theo mức độ thiết yếu, có tổng bằng một, với trọng số lớn nhất dành cho y tế, giáo dục và giao thông. Chỉ số đa dạng là entropy Shannon của cơ cấu nhóm dịch vụ, như Phương trình (3),

    H = trừ tổng theo c của ( p_c ln p_c ) ,            (3)

trong đó p_c là tỷ trọng của nhóm c trong toàn bộ cơ sở lân cận; entropy càng cao nghĩa là khả năng tiếp cận càng cân bằng giữa các nhu cầu đời sống thay vì bị một nhóm chi phối. Hai tỷ số hiệu chỉnh theo nhu cầu — số cơ sở y tế trên một đơn vị tỷ trọng người cao tuổi, và số trường học trên một đơn vị tỷ trọng trẻ em — đánh dấu những nơi các nhóm dễ tổn thương được phục vụ kém nhất.

*Kiểm định ước lượng thời gian đi bộ*

Vì các chỉ số cốt lõi dựa trên ước lượng ở Phương trình (1), ước lượng này được kiểm định với thời gian đi bộ định tuyến từ một giao diện định tuyến thương mại (dịch vụ tuyến đường VietMap, chế độ người đi bộ). Một mẫu phân tầng gồm hai nghìn cặp ô–cơ sở được rút từ một quận trung tâm, với bốn trăm cặp trong mỗi dải khoảng cách đường chim bay từ không đến hai ki-lô-mét, và mỗi cặp được định tuyến rồi so sánh với ước lượng của nó. Hệ số đường vòng hàm ẩn của một cặp là tỷ số giữa quãng đường định tuyến và khoảng cách đường chim bay, khôi phục bằng thời gian định tuyến nhân tốc độ rồi chia khoảng cách đường chim bay; so sánh phân bố của nó với giá trị cố định 1,35 cho biết hằng số này khớp mạng lưới phố thực đến đâu.

*Phát hiện vùng thiếu hụt dịch vụ*

Các vùng thiếu hụt được xác định qua ba bước. Thứ nhất, các ô thuộc nhóm một phần năm kém nhất theo chỉ số đã chọn được đánh dấu; với chỉ số dạng số lượng hoặc điểm số, đó là ngũ phân vị thấp nhất, còn với chỉ số thời gian di chuyển là ngũ phân vị cao nhất. Thứ hai, các ô được đánh dấu được gộp thành các vùng liền dải bằng phân cụm không gian theo mật độ (Ester et al., 1996) trên tọa độ tâm ô theo khoảng cách vòng cung lớn, với bán kính lân cận 0,45 ki-lô-mét — đủ để nối các ô độ phân giải 9 kề nhau (tâm cách nhau khoảng 0,37 ki-lô-mét) mà không bắc cầu qua khoảng trống hai ô. Thứ ba, mỗi vùng được tóm tắt theo quy mô, diện tích, các quận/huyện mà nó trải qua, và với mỗi nhóm dịch vụ cốt lõi, một mức thiếu hụt thể hiện khả năng tiếp cận trung bình của vùng thấp hơn trung bình khu vực bao nhiêu. Vì một vùng lớn có thể vắt qua nhiều đơn vị hành chính, mỗi vùng được gắn nhãn bằng toàn bộ các quận/huyện nó chạm tới, xếp theo tỷ trọng, thay vì chỉ một tên chiếm đa số.

*Xây dựng bảng thông tin*

Kết quả được công bố dưới dạng ứng dụng web nhiều trang xây dựng bằng Streamlit và Folium. Các trang gồm: bản đồ choropleth tương tác với bộ lọc nhóm dịch vụ và ngưỡng thời gian, trang vùng thiếu hụt với bảng mức thiếu hụt dịch vụ, trang so sánh cấp phường/xã, bảng dữ liệu có xuất tệp, trang gợi ý theo điểm đánh giá, và một báo cáo tổng hợp sinh tự động. Một bộ chọn khu vực chuyển đổi giữa hai vùng nghiên cứu. Để đạt yêu cầu thời gian phản hồi, hình học các ô lục giác được tuần tự hóa và lưu đệm một lần, và một bộ ô nền bản đồ được đóng gói dùng ngoại tuyến; các thao tác thông dụng hiển thị dưới hai giây. Hình 7 cho thấy hai trang của ứng dụng như đã triển khai: trang bản đồ với bộ lọc ngưỡng thời gian đi bộ, và trang vùng thiếu hụt với bảng vùng liệt kê nhiều quận/huyện.

## KẾT QUẢ

*Độ phủ và chất lượng dữ liệu*

Bộ dữ liệu tập hợp được đáp ứng các chỉ tiêu độ phủ của đề cương. Trên cả hai khu vực có 18.968 cơ sở đã xác minh thuộc bảy nhóm dịch vụ, toàn bộ có tọa độ hợp lệ. Bộ dữ liệu hợp nhất vượt chỉ tiêu năm nghìn cơ sở khi xét hai khu vực cùng nhau — điều hợp lý vì cải cách 2025 đã hợp nhất chúng; chỉ tiêu ban đầu là một ước đoán, còn thực tế dữ liệu mở cộng thương mại của Bình Dương (cũ) là khoảng 3.600 cơ sở. Các chỉ số tiếp cận được tính cho toàn bộ ô lục giác của cả hai khu vực, đáp ứng yêu cầu có chỉ số cho hầu như mọi ô. Điểm đánh giá công khai được xác định cho 4.916 trong 9.954 cơ sở phi giao thông của Thành phố Hồ Chí Minh (cũ) và 1.502 trong 3.587 cơ sở của Bình Dương (cũ); phần chưa xác định được để trống có chủ đích thay vì đoán. Bảng 1 tóm tắt bộ dữ liệu.

**Bảng 1.** Bộ dữ liệu điểm tiện ích theo khu vực.

| Khu vực | Số cơ sở | Nhóm / loại | Số ô lục giác | Cơ sở có điểm đánh giá |
|---|---|---|---|---|
| TP. Hồ Chí Minh (cũ) | 15.381 | 7 / 25 | 16.858 | 4.916 / 9.954 phi giao thông |
| Bình Dương (cũ) | 3.587 | 7 / 25 | 22.367 | 1.502 / 3.587 |

*(Nguồn: nhóm tác giả tổng hợp.)*

*Kiểm định thời gian đi bộ*

Trên mẫu hai nghìn cặp, ước lượng theo đường chim bay bám rất sát thời gian đi bộ định tuyến, như Hình 3 cho thấy. Hệ số tương quan Pearson giữa thời gian ước lượng và thời gian định tuyến là 0,970; sai số tuyệt đối trung vị là 72 giây; sai số phần trăm tuyệt đối trung vị là 9,4 phần trăm; 89,1 phần trăm số cặp nằm trong phạm vi hai mươi lăm phần trăm của thời gian định tuyến và 98,6 phần trăm trong phạm vi năm mươi phần trăm. Hệ số đường vòng hàm ẩn trung vị là 1,28 với khoảng tứ phân vị 1,19 đến 1,38, gần với hằng số mô hình 1,35. Ước lượng hơi cao hơn thời gian thực (sai số trung vị cộng 40 giây) — một thiên lệch thận trọng đối với việc phát hiện vùng thiếu hụt, vì nó nghiêng về phía đánh dấu một nơi là kém tiếp cận hơn thay vì tốt hơn thực tế. Hệ số đường vòng hàm ẩn giảm dần theo khoảng cách, từ 1,37 với các chuyến ngắn nhất xuống 1,23 với các chuyến dài nhất, cho thấy các chuyến ngắn chịu thiệt tương đối nhiều hơn từ đường vòng của mạng lưới phố. Bảng 2 trình bày kiểm định theo dải khoảng cách. Phạm vi kiểm định là một quận trung tâm; các khu vực ngoại vi với mạng lưới phố thưa hơn dự kiến có hệ số đường vòng cao hơn phần nào — điều này được ghi nhận là một hạn chế.

**Bảng 2.** Kiểm định thời gian đi bộ theo dải khoảng cách đường chim bay (2.000 cặp).

| Dải khoảng cách | Số cặp | Sai số trung vị | Sai số phần trăm tuyệt đối trung vị | Hệ số đường vòng hàm ẩn trung vị |
|---|---|---|---|---|
| 0 đến 400 m | 398 | âm 4 giây | 14,4 phần trăm | 1,37 |
| 400 đến 800 m | 402 | cộng 17 giây | 8,6 phần trăm | 1,31 |
| 800 đến 1200 m | 400 | cộng 47 giây | 7,6 phần trăm | 1,28 |
| 1200 đến 1600 m | 400 | cộng 90 giây | 8,4 phần trăm | 1,26 |
| 1600 đến 2000 m | 400 | cộng 150 giây | 10,1 phần trăm | 1,23 |

*(Nguồn: nhóm tác giả tính toán bằng dịch vụ tuyến đường VietMap.)*

*Khả năng tiếp cận tại Thành phố Hồ Chí Minh*

Khả năng tiếp cận ở Thành phố Hồ Chí Minh (cũ) tập trung rất mạnh. Chỉ số tiếp cận có trọng số lệch phải rõ rệt: ô trung vị chỉ đạt 1,5 trên 100, khoảng tứ phân vị 0,1 đến 4,5, trong khi các ô được phục vụ tốt nhất đạt tới 88. Hình 4 thể hiện chỉ số này trên bản đồ: một lõi trung tâm nhỏ, sáng, được phục vụ tốt, bao quanh bởi vùng ngoại vi rộng lớn, tối, tiếp cận thấp; Hình 5 cho thấy phân bố tương ứng dồn khối lượng về gần không với một đuôi cao mỏng. Đây là dấu hiệu thống kê và không gian của khả năng tiếp cận tập trung trong một lõi mật độ cao — và nó tái lập, bằng phương pháp và dữ liệu độc lập, gradient lõi–ngoại vi mà nghiên cứu trước đó đã ghi nhận cho công viên ở chính thành phố này (Hoang et al., 2019). Hai mươi ba phần trăm số ô rơi vào ngũ phân vị kém nhất. Y tế là dịch vụ khan hiếm nhất: 79 phần trăm số ô không có cơ sở y tế nào trong bán kính hai ki-lô-mét, nhất quán với ước tính trước đó rằng hơn một triệu dân sống ngoài tầm với hợp lý của bệnh viện và phòng khám (Le et al., 2022). Sự trùng khớp với hai nghiên cứu đơn dịch vụ riêng biệt là bằng chứng bên ngoài rằng khung phân tích đo được chênh lệch thực chứ không phải nhiễu phương pháp.

Việc ghép lớp nhân khẩu học làm lộ ra một mô thức công bằng. Khoảng 2,21 triệu dân — xấp xỉ một phần năm dân số — sống ở các phường/xã thuộc ngũ phân vị tiếp cận kém nhất; tỷ lệ này giống hệt nhau (20,5 phần trăm) dù tính bằng tổng 2025 đã điều hòa hay bằng số liệu gốc của tổng điều tra 2019, nên kết quả không phụ thuộc vào phép nội suy. Các phường/xã kém nhất này nghiêng về phía trẻ, không phải già: tỷ trọng trẻ em dưới mười tuổi trung bình ở đó là 14,5 phần trăm so với 12,2 phần trăm toàn khu vực, trong khi tỷ trọng người cao tuổi thấp hơn một chút — phản ánh các gia đình trẻ ở các phường/xã ngoại vi và nông thôn. Do vậy, đầu tư hướng tới trẻ em — trường học và y tế cơ sở — mang trọng số công bằng đặc biệt ở những khu vực này.

*Khả năng tiếp cận tại Bình Dương*

Bình Dương (cũ) kém tiếp cận hơn hẳn đô thị trung tâm ở cùng các ngưỡng — chính là chênh lệch mà dự án đặt mục tiêu ghi nhận. Ô trung vị đạt 0,8 trên 100 so với 1,5 của Thành phố Hồ Chí Minh (cũ) (Hình 5), và ba mươi phần trăm số ô rơi vào ngũ phân vị kém nhất so với hai mươi ba phần trăm. Tương phản rõ nhất là ở giáo dục. Theo chỉ số giáo dục, riêng vùng thiếu hụt lớn nhất đã chứa 10.867 ô và phủ khoảng 1.304 ki-lô-mét vuông, vắt qua sáu quận/huyện (cũ) khắp phía bắc nông thôn của tỉnh cũ; nó tạo thành một "vùng trắng trường học" liền dải duy nhất chiếm khoảng một nửa diện tích đất của khu vực, như Hình 6 thể hiện rõ. Đây là kết quả tiêu điểm cho việc mở rộng sự quan tâm quy hoạch — và chính công cụ này — sang khu vực mục tiêu, và là điều mà không nghiên cứu đơn-thành-phố nào trước đây có thể phát hiện.

*Khả năng tiếp cận theo ngưỡng thời gian đi bộ*

Bộ lọc ngưỡng thời gian biến câu hỏi "thành phố 15 phút" — tổng quát hơn là "thành phố x phút" (T. M. Logan et al., 2022) — thành một đại lượng đo được, và câu trả lời khá nghiêm khắc. Ở Thành phố Hồ Chí Minh (cũ), ô trung bình tiếp cận được 2,3 cơ sở thuộc mọi nhóm trong năm phút đi bộ, 8,9 trong mười phút, 20,0 trong mười lăm phút và 79,1 trong ba mươi phút; ở Bình Dương (cũ) các con số tương ứng là 0,4; 1,6; 3,5 và 13,4 — xấp xỉ một phần sáu giá trị của đô thị trung tâm ở mọi ngưỡng. Độ phủ kể cùng câu chuyện một cách gắt hơn: ở ngưỡng mười lăm phút, 41 phần trăm số ô của đô thị trung tâm và 61 phần trăm số ô của Bình Dương không tiếp cận được cơ sở nào; và ngay cả ở ba mươi phút, khoảng một phần tư số ô đô thị trung tâm và một phần ba số ô Bình Dương vẫn không với tới gì. Theo thước đo trực tiếp này, "thành phố 15 phút" chỉ mô tả đúng các lõi mật độ cao của cả hai khu vực, và khoảng cách giữa hai khu vực là gấp khoảng sáu lần, chứ không phải gấp đôi như chỉ số tổng hợp gợi ý.

*Vùng thiếu hụt dịch vụ và mức thiếu hụt*

Phương pháp phân cụm biến các ô kém nhất thành một số ít vùng có thể hành động. Với Thành phố Hồ Chí Minh (cũ), chỉ số tiếp cận cho hai mươi ba vùng thiếu hụt liền dải trải trên khoảng 456 ki-lô-mét vuông và chạm tám quận/huyện; với Bình Dương (cũ) là hai mươi vùng trải trên khoảng 801 ki-lô-mét vuông. Nhiều vùng vắt qua ranh giới hành chính: việc gắn nhãn mỗi vùng bằng toàn bộ các quận/huyện nó chạm tới, thay vì một tên chiếm đa số, giúp các vùng lớn đa-quận/huyện không bị quy thuộc sai và ước lượng sai quy mô — một hiệu chỉnh có ý nghĩa trực tiếp với vùng trắng trường học của Bình Dương, nơi cách gắn nhãn một-tên sẽ gán nhầm cho một quận/huyện duy nhất. Với mỗi vùng, công cụ báo cáo mức thiếu hụt theo từng nhóm, để nhà quy hoạch đọc được ngay vùng nào thiếu dịch vụ gì nhất. Bảng 3 đối chiếu hai khu vực.

**Bảng 3.** Khả năng tiếp cận và vùng thiếu hụt theo khu vực (chỉ số tiếp cận có trọng số).

| Chỉ tiêu | TP. Hồ Chí Minh (cũ) | Bình Dương (cũ) |
|---|---|---|
| Chỉ số trung vị (0 đến 100) | 1,5 | 0,8 |
| Tỷ lệ ô thuộc ngũ phân vị kém nhất | 23 phần trăm | 30 phần trăm |
| Số vùng thiếu hụt | 23 | 20 |
| Tổng diện tích thiếu hụt | khoảng 456 km2 | khoảng 801 km2 |
| Dân số ở các phường/xã kém nhất | khoảng 2,21 triệu (khoảng 20 phần trăm) | khoảng 0,46 triệu (khoảng 14 phần trăm) |

*(Nguồn: nhóm tác giả tính toán.)*

*Chất lượng điểm tiện ích và gợi ý*

Ngoài số lượng, công cụ còn thể hiện chất lượng dịch vụ. Đối sánh một danh mục cơ sở thu thập ngoài Google với các trang thông tin trực tiếp trên Google tự nó là một bài toán đối sánh thực thể: tọa độ danh mục đến từ phương pháp định vị khác với ghim của trang thông tin, địa chỉ có trước cải cách hành chính, và các cửa hàng chuỗi thường dùng chung một trang doanh nghiệp duy nhất. Quy trình hai giai đoạn "đúng-hoặc-bỏ-trống" xử lý vấn đề này một cách thận trọng, và kết quả đầu ra ủng hộ thiết kế đó: các cơ sở đối sánh được nằm cách tọa độ danh mục trung vị 26 mét, khoảng 90 phần trăm phép đối sánh đạt độ tin cậy cao, và quy tắc toàn cục một-trang-một-cơ-sở đã xử lý 1.049 trường hợp mà nhiều cửa hàng cùng thương hiệu lẽ ra đã bị gán chung vào một trang thông tin dùng chung. Các cơ sở không thể đối sánh không mơ hồ — gồm cả cơ sở đã đóng cửa hoặc không có trên nền tảng — được để trống thay vì đoán.

Các ô lục giác sau đó được gộp vào các ô cha H3 thô hơn để tạo cụm cấp khu dân cư, cấp quận/huyện và cấp vùng đô thị; trong mỗi cụm, cơ sở có điểm đánh giá cao nhất theo từng nhóm được xác định từ các điểm đã thu thập. Điều này biến bản đồ tiếp cận thô thành một danh bạ thực dụng: nhà quy hoạch hoặc người dân thấy được không chỉ một nhóm dịch vụ có mặt hay không, mà cả cơ sở cụ thể nào gần đó được đánh giá tốt nhất.

## KẾT LUẬN

Nghiên cứu đã xây dựng UrbanReach — một khung phân tích mở, có thể tái lập, kèm bảng thông tin — đo lường khả năng tiếp cận bằng đi bộ tới các tiện ích đô thị ở độ phân giải cao cho Thành phố Hồ Chí Minh (cũ) và Bình Dương (cũ). Khung này tính các chỉ số theo ô và theo nhóm dịch vụ trên lưới H3 độ phân giải 9 từ hỗn hợp dữ liệu thương mại, mở và cộng đồng; tái dựng địa lý trước 2025 để số liệu lịch sử gắn được vào các đơn vị hiện hành; kiểm định ước lượng thời gian đi bộ theo đường chim bay với thời gian định tuyến, đạt tương quan 0,97 và sai số trung vị dưới mười phần trăm; phát hiện các vùng thiếu hụt liền dải và định lượng mức thiếu hụt của chúng, với quy thuộc đúng cho các vùng đa-quận/huyện; và công bố toàn bộ kết quả như một công cụ quy hoạch phản hồi nhanh, dùng được ngoại tuyến. Các phát hiện cho thấy khả năng tiếp cận đi bộ tập trung gắt trong các lõi mật độ cao — tái lập độc lập mô thức lõi–ngoại vi và thiếu hụt y tế mà các nghiên cứu đơn dịch vụ trước đó đã báo cáo cho Thành phố Hồ Chí Minh; rằng khoảng một phần năm dân số đô thị trung tâm sống ở các phường/xã kém nhất; rằng các khu vực này nghiêng về các gia đình trẻ; và rằng các dải nông thôn rộng lớn của Bình Dương (cũ) là những vùng trắng dịch vụ trên diện rộng, gay gắt nhất ở giáo dục. Đây là những kết quả có thể hành động trực tiếp: trang vùng thiếu hụt và các bảng mức thiếu hụt theo nhóm chỉ cho nhà quy hoạch những khu vực ưu tiên cụ thể và những dịch vụ cụ thể mà nơi đó thiếu nhất.

Một số hạn chế cần được lưu ý khi diễn giải kết luận. Thời gian đi bộ là ước lượng; dù được kiểm định chặt, phạm vi kiểm định là một quận trung tâm, và mạng lưới phố ngoại vi có thể lệch nhiều hơn. Danh mục điểm tiện ích của Bình Dương (cũ) kết hợp dữ liệu mở và cộng đồng nên có thể thiếu cơ sở so với một sổ bộ chính thức. Cơ cấu tuổi theo phường/xã chỉ có cho Thành phố Hồ Chí Minh (cũ), nên lớp nhân khẩu học của Bình Dương (cũ) giới hạn ở tổng dân số. Các ô nằm trên sông hoặc hồ chứa có thể bị đánh dấu thiếu hụt dù không có dân cư, và danh mục cơ sở là một ảnh chụp tĩnh. Thước đo tiếp cận thuộc dạng cơ hội tích lũy và không tính đến công suất cơ sở — một mở rộng theo hướng vùng phục vụ nổi có thể bổ sung điều này ở nơi có dữ liệu công suất.

Hướng nghiên cứu tiếp theo đi ra từ chính các hạn chế đó. Bản thân kết quả kiểm định gợi ý một cải tiến: hệ số đường vòng hàm ẩn giảm có hệ thống theo độ dài chuyến đi, nên một mô hình đường vòng phụ thuộc khoảng cách sẽ khớp các chuyến ngắn tốt hơn hằng số hiện tại. Một chỉ số tiếp cận bằng xe máy — quan trọng với địa lý dàn trải của Bình Dương (cũ) — sẽ bổ khuyết cho các thước đo đi bộ. Các thống kê tự tương quan không gian chính thức sẽ củng cố mô tả về tính phân cụm. Tích hợp dữ liệu lịch trình giao thông công cộng sẽ đưa nhóm giao thông từ mật độ trạm dừng tiến tới tầm với dịch vụ thực, và cơ cấu tuổi theo phường/xã cho Bình Dương (cũ) sẽ cho phép áp dụng cùng phân tích công bằng như với đô thị trung tâm. Cuối cùng, quy trình này chạy nguyên trạng trên các tỉnh lân cận, nên mở rộng sang Bà Rịa – Vũng Tàu là bước tiếp theo tự nhiên. Cùng nhau, các hướng này sẽ mài sắc một công cụ vốn đã cho các nhà quy hoạch Việt Nam một góc nhìn thực dụng, dựa trên bằng chứng, về việc ai với tới được gì — và đầu tư ở đâu sẽ giúp ích nhiều nhất.

## HÌNH ẢNH

**Hình 1.** Tổng quan hệ thống: nguồn dữ liệu, quy trình xử lý và bảng thông tin. *(Chèn docs/figures/fig1_pipeline.png.)*

**Hình 2.** Quy trình theo từng ô lục giác, từ khoảng cách đường chim bay qua ước lượng thời gian đi bộ và chỉ số tổng hợp đến các vùng thiếu hụt theo phân cụm mật độ. *(Chèn docs/figures/fig2_workflow.png.)*

**Hình 3.** Kiểm định ước lượng thời gian đi bộ theo đường chim bay với thời gian định tuyến cho 2.000 cặp ô–cơ sở; đường đứt nét là đường bằng nhau. *(Chèn docs/figures/fig3_validation.png.)*

**Hình 4.** Chỉ số tiếp cận có trọng số theo ô, TP. Hồ Chí Minh (cũ); khả năng tiếp cận tập trung trong một lõi trung tâm nhỏ. *(Chèn docs/figures/fig4_hcmc_choropleth.png.)*

**Hình 5.** Phân bố chỉ số tiếp cận có trọng số của hai khu vực; cả hai đều lệch phải mạnh, với Bình Dương (cũ) thấp hơn. *(Chèn docs/figures/fig5_distribution.png.)*

**Hình 6.** Các vùng thiếu hụt giáo dục ở Bình Dương (cũ); vùng liền dải lớn nhất (màu đỏ) vắt qua sáu quận/huyện và khoảng một nửa diện tích đất của khu vực. *(Chèn docs/figures/fig6_bd_education_zones.png.)*

**Hình 7.** Bảng thông tin đã triển khai: (a) trang bản đồ với bộ lọc ngưỡng thời gian đi bộ đặt ở mười lăm phút; (b) trang vùng thiếu hụt cho giáo dục ở Bình Dương (cũ), với bảng vùng liệt kê mọi quận/huyện mà từng vùng chạm tới. *(Chèn docs/figures/fig7a_app_map_explorer.jpg và fig7b_app_underserved_zones.jpg thành hai khung (a) và (b).)*

## TÀI LIỆU THAM KHẢO

Abbiasov, T., Heine, C., Sabouri, S., Salazar-Miranda, A., Santi, P., Glaeser, E. L., & Ratti, C. (2024). The 15-minute city quantified using human mobility data. *Nature Human Behaviour, 8*(3), 445-455. https://doi.org/10.1038/s41562-023-01770-y

Bruno, M., Monteiro Melo, H. P., Campanelli, B., & Loreto, V. (2024). A universal framework for inclusive 15-minute cities. *Nature Cities, 1*(10), 633-641. https://doi.org/10.1038/s44284-024-00119-4

Ester, M., Kriegel, H.-P., Sander, J., & Xu, X. (1996). A density-based algorithm for discovering clusters in large spatial databases with noise. In *Proceedings of the Second International Conference on Knowledge Discovery and Data Mining (KDD-96)* (pp. 226-231). AAAI Press.

General Statistics Office of Vietnam. (2019). *Completed results of the 2019 Viet Nam population and housing census.* Statistical Publishing House.

Geurs, K. T., & van Wee, B. (2004). Accessibility evaluation of land-use and transport strategies: Review and research directions. *Journal of Transport Geography, 12*(2), 127-140. https://doi.org/10.1016/j.jtrangeo.2003.10.005

Hoang, A., Apparicio, P., & Pham, T.-T.-H. (2019). The provision and accessibility to parks in Ho Chi Minh City: Disparities along the urban core-periphery axis. *Urban Science, 3*(1), 37. https://doi.org/10.3390/urbansci3010037

Khavarian-Garmsir, A. R., Sharifi, A., & Sadeghi, A. (2023). The 15-minute city: Urban planning and design efforts toward creating sustainable neighborhoods. *Cities, 132*, 104101. https://doi.org/10.1016/j.cities.2022.104101

Le, K. H., La, T. X. P., & Tykkyläinen, M. (2022). Service quality and accessibility of healthcare facilities: Digital healthcare potential in Ho Chi Minh City. *BMC Health Services Research, 22*, 1374. https://doi.org/10.1186/s12913-022-08758-w

Logan, J. R., Xu, Z., & Stults, B. J. (2014). Interpolating U.S. decennial census tract data from as early as 1970 to 2010: A longitudinal tract database. *The Professional Geographer, 66*(3), 412-420. https://doi.org/10.1080/00330124.2014.905156

Logan, T. M., Hobbs, M., Conrow, L. C., Reid, N. L., Young, R. A., & Anderson, M. J. (2022). The x-minute city: Measuring the 10, 15, 20-minute city and an evaluation of its use for sustainable urban design. *Cities, 131*, 103924. https://doi.org/10.1016/j.cities.2022.103924

Luo, W., & Qi, Y. (2009). An enhanced two-step floating catchment area (E2SFCA) method for measuring spatial accessibility to primary care physicians. *Health & Place, 15*(4), 1100-1107. https://doi.org/10.1016/j.healthplace.2009.06.002

Luo, W., & Wang, F. (2003). Measures of spatial accessibility to health care in a GIS environment: Synthesis and a case study in the Chicago region. *Environment and Planning B: Planning and Design, 30*(6), 865-884. https://doi.org/10.1068/b29120

Moreno, C., Allam, Z., Chabaud, D., Gall, C., & Pratlong, F. (2021). Introducing the "15-minute city": Sustainability, resilience and place identity in future post-pandemic cities. *Smart Cities, 4*(1), 93-111. https://doi.org/10.3390/smartcities4010006

OpenStreetMap contributors. (2025). *OpenStreetMap* [Data set]. https://www.openstreetmap.org

Thieu, D. T. M. (2024). An accessibility of new urban area's residents to social infrastructure in Hue City. Case study: An Cuu and My Thuong new urban area. In V. T. Ha, H. N. Nguyen, & H.-J. Linke (Eds.), *Proceedings of the 8th International Conference on Sustainable Urban Development (ICSUD 2022)* (pp. 203-218). Springer. https://doi.org/10.1007/978-981-99-8003-1_12

Uber Technologies. (2023). *H3: Hexagonal hierarchical geospatial indexing system* (Version 4) [Computer software]. https://h3geo.org

Vale, D., & Lopes, A. S. (2023). Accessibility inequality across Europe: A comparison of 15-minute pedestrian accessibility in cities with 100,000 or more inhabitants. *npj Urban Sustainability, 3*, 55. https://doi.org/10.1038/s42949-023-00133-w

Weiss, D. J., Nelson, A., Gibson, H. S., Temperley, W., Peedell, S., Lieber, A., Hancher, M., Poyart, E., Belchior, S., Fullman, N., Mappin, B., Dalrymple, U., Rozier, J., Lucas, T. C. D., Howes, R. E., Tusting, L. S., Kang, S. Y., Cameron, E., Bisanzio, D., ... Gething, P. W. (2018). A global map of travel time to cities to assess inequalities in accessibility in 2015. *Nature, 553*(7688), 333-336. https://doi.org/10.1038/nature25181
