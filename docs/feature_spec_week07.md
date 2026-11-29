# Đặc tả tính năng Buổi 7: Lọc danh sách lớp học phần qua API (`GET /sections`)

## 1. Mục tiêu & Yêu cầu nghiệp vụ
- **Bối cảnh:** Hiện tại giao diện React đang tải toàn bộ danh sách lớp từ `GET /sections` và thực hiện lọc mảng cục bộ trên trình duyệt. Cần chuyển logic lọc sang phía Backend để đảm bảo tính nhất quán dữ liệu và tuân thủ hợp đồng API (API Contract).
- **Định nghĩa nghiệp vụ:** Một lớp học phần được coi là "còn chỗ" khi thuộc tính `remaining > 0`.
- **Yêu cầu tương thích:** Bổ sung hai query parameter tùy chọn (`available_only` và `course_code`). Khi không truyền tham số, API bắt buộc giữ nguyên cấu trúc JSON, số lượng và thứ tự bản ghi như phiên bản Buổi 5–6.
- **Giới hạn phạm vi (Scope Boundaries):**
  - Không thay đổi endpoint `GET /sections` thành `/api/sections` trong FastAPI (prefix `/api` do Nginx reverse proxy đảm nhiệm).
  - Không sửa đổi các route `POST /enrollments`, `DELETE /enrollments`, logic transaction, khóa dòng (`SELECT ... FOR UPDATE`), schema CSDL hay reset dữ liệu demo.

---

## 2. Hợp đồng API (API Contract)

**Endpoint:** `GET /sections`

### Tham số truy vấn (Query Parameters)
| Tham số | Kiểu dữ liệu | Bắt buộc | Mặc định | Mô tả & Quy tắc xử lý |
| :--- | :--- | :--- | :--- | :--- |
| `available_only` | `boolean` | Không | `false` | Nếu `true`, chỉ trả về các lớp có `remaining > 0`. Nếu `false`, giữ nguyên cả các lớp có `remaining <= 0`. |
| `course_code` | `string` | Không | `None` | Lọc theo mã học phần. Không phân biệt chữ hoa/thường (`case-insensitive`) và tự động loại bỏ khoảng trắng thừa ở đầu/cuối (`trim`). |

### Bảng kịch bản Request & Expected Response
| Request HTTP | Trạng thái (Status) | Kết quả mong đợi (Response Body) |
| :--- | :--- | :--- |
| `GET /sections` | `200 OK` | Trả về toàn bộ danh sách lớp và giữ nguyên thứ tự gốc như trước khi sửa. |
| `GET /sections?available_only=true` | `200 OK` | Chỉ trả về các bản ghi có `remaining > 0` (có thể trả về `[]` nếu tất cả lớp đều đầy). |
| `GET /sections?course_code=INT2204` | `200 OK` | Chỉ trả về các lớp thuộc học phần `INT2204` (chấp nhận cả `int2204`, ` INT2204 `). |
| `GET /sections?course_code=INT2204&available_only=true` | `200 OK` | Trả về các lớp thỏa mãn đồng thời cả hai điều kiện; giữ nguyên tên các trường JSON. |
| `GET /sections?course_code=INT9999` | `200 OK` | Không có lớp phù hợp: trả về mảng rỗng `[]` và HTTP `200`, tuyệt đối không trả về `404 Not Found`. |

---

## 3. Tiêu chí nghiệm thu (Acceptance Criteria)
- **AC1 – Tương thích ngược (Không tham số):** Khi gọi `GET /sections` không kèm tham số, kết quả trả về và thứ tự hiển thị phải giống hệt phiên bản cũ.
- **AC2 – Lọc lớp còn chỗ (`available_only=true`):** Kết quả trả về không được chứa bất kỳ lớp nào có `remaining = 0` hoặc âm.
- **AC3 – Lọc mã học phần (`course_code`):** Khớp chính xác mã học phần sau khi chuẩn hóa (không phân biệt hoa/thường, loại bỏ khoảng trắng đầu/cuối).
- **AC4 – Xử lý tập kết quả rỗng:** Khi không có lớp nào thỏa mãn điều kiện lọc, API trả về HTTP `200` với nội dung `[]`, không báo lỗi `404` (như lỗi không tìm thấy sinh viên).
- **AC5 – Bảo toàn dữ liệu & luồng ghi:** Không thay đổi cấu trúc bảng, view, dữ liệu hiện có; không ảnh hưởng đến hoạt động của `POST /enrollments`, `DELETE /enrollments` hay mã lỗi tranh chấp `409 Conflict`.
- **AC6 – Tích hợp Frontend:** Khi người dùng tick/bỏ tick checkbox *"Chỉ hiện lớp còn chỗ"* trên React, trình duyệt phải gửi request HTTP mới kèm query parameter tới server thay vì chỉ lọc trên state cục bộ.

---

## 4. Ví dụ dữ liệu kiểm thử (Input → Expected Output)

Giả sử tập dữ liệu đầu vào (`rows`) đọc từ CSDL gồm 3 bản ghi theo thứ tự:
```json
[
  {"class_id": "WEB-01", "course_code": "INT2204", "remaining": 0},
  {"class_id": "WEB-02", "course_code": "INT2204", "remaining": 2},
  {"class_id": "DM-01",  "course_code": "INT2205", "remaining": 1}
]