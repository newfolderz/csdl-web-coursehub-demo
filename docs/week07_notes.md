# CourseHub Week 07 - Release Candidate

## Trace HTTP → access log → SQL → UI

Luồng kiểm chứng: bật **Chỉ hiện lớp còn chỗ** → React gửi request → Uvicorn ghi access log → PostgreSQL trả các lớp thỏa `remaining > 0` → React cập nhật bảng. Các file bằng chứng:

- [App.jsx](../frontend/src/App.jsx): checkbox cập nhật `onlyAvailable`; effect tạo `/sections?available_only=true`, gọi API song song và lưu response vào `sections`. `rows` chỉ lọc từ khóa tìm kiếm; không lọc lại `remaining`.
- [compose.yaml](../compose.yaml), [Dockerfile frontend](../frontend/Dockerfile), [nginx.conf](../frontend/nginx.conf): frontend Docker dùng base URL `/api`; Nginx chuyển `/api/sections` thành request upstream `/sections`.
- [main.py](../backend/app/main.py): `GET /sections` thêm `s.remaining > 0` vào SQL khi `available_only=true`, giữ `ORDER BY s.class_id`, `LIMIT`/`OFFSET`, rồi trả các trường của view.
- [database.py](../backend/app/database.py): SQLAlchemy engine không bật `echo`; hiện không có SQL statement trong log ứng dụng.
- [04_views.sql](../database/04_views.sql): `remaining` được tính từ sức chứa trừ số enrollment.
- [SectionTable.jsx](../frontend/src/components/SectionTable.jsx) và [EnrollmentList.jsx](../frontend/src/components/EnrollmentList.jsx): bảng lớp nhận `rows`; danh sách lớp đã đăng ký nhận response enrollments riêng.
- [test_sections_filters.py](../backend/tests/test_sections_filters.py): test route với kết nối DB giả, gồm mã hoa/thường, mã không tồn tại và kết hợp bộ lọc.

### Tái hiện

1. Cấu hình PostgreSQL theo `backend/.env.docker` (không đưa thông tin kết nối vào log/tài liệu), rồi chạy:

   ```powershell
   docker compose up -d --build
   docker compose ps
   Invoke-RestMethod http://localhost:8000/health
   ```

   Compose dùng PostgreSQL được cấu hình bên ngoài, không khởi tạo service PostgreSQL riêng.

2. Mở `http://localhost:8080`, nhấn **F12 → Network**, bật **Preserve log**, lọc theo `sections`, rồi bật checkbox **Chỉ hiện lớp còn chỗ**. Trên browser phải có request:

   ```text
   GET /api/sections?available_only=true
   ```

   Xác nhận status `200`, response là mảng có các trường `class_id`, `course_code`, `capacity`, `enrolled`, `remaining`, và mọi phần tử có `remaining > 0`. Nếu không có lớp phù hợp, response hợp lệ là `[]`. Bỏ tick phải tạo request mới không có `available_only=true`.

3. Sau khi tạo request, lấy access log backend:

   ```powershell
   docker compose logs --since=5m backend | Select-String 'GET /sections'
   ```

   Dòng dự kiến có dạng:

   ```text
   INFO: <client> - "GET /sections?available_only=true HTTP/1.1" 200 OK
   ```

   Nginx bỏ prefix `/api` khi forward nên access log Uvicorn ghi `/sections`. Đây là HTTP access log; hiện ứng dụng **không** ghi SQL hay bind parameters vào log, nên không coi dòng này là bằng chứng SQL runtime.

4. Trong SQL client đang kết nối tới cùng database, chạy truy vấn chỉ đọc tương đương route (mặc định `skip=0`, `limit=10`):

   ```sql
   SELECT s.class_id, s.course_code, s.capacity, s.enrolled, s.remaining
   FROM v_section_summary AS s
   JOIN courses AS c ON c.code = s.course_code
   WHERE s.remaining > 0
   ORDER BY s.class_id
   LIMIT 10 OFFSET 0;
   ```

   So sánh `class_id` và `remaining` với response Network. SQL thực thi được dựng tại `list_sections`; view tính `remaining` theo capacity và enrollments. Vì SQL logging chưa bật, đối chiếu truy vấn này với route source và kết quả database thay vì khẳng định nó xuất hiện trong container log.

5. Xác nhận UI: bảng **Danh sách lớp học phần** chỉ hiện response đã lọc, còn tìm kiếm từ khóa vẫn lọc `rows` phía React. Danh sách **Lớp đã đăng ký** tải từ endpoint enrollments riêng; nếu một lớp đã đăng ký bị đầy, nó có thể vắng ở bảng đang lọc nhưng vẫn hiện trong danh sách đăng ký.

6. Chạy test unit không cần database:

   ```powershell
   py -m pytest backend/tests/test_sections_filters.py -q
   ```

   Test xác nhận logic và SQL được dựng tại route với DB mock; nó không thay thế bước Network/SQL trên PostgreSQL thật.

## Spec / Implementation
- Branch / PR / reviewer / commit:
- Feature, AC1..AC6 (PASS/FAIL):
- Diff quan trọng và cách tự kiểm chứng:

## Testing
- pytest backend/tests -q:
- npm test / npm run build:
- Compose / smoke script:
- Regression 201/204/404/409 và SQL:

## AI / Security
- 1 đề xuất AI đã sử dụng và test xác minh:
- 1 đề xuất AI đã từ chối và vì sao:
- Demo có auth? read-only? dữ liệu có phải giả không?

## Release / Demo
- URL local:
- Public URL (nếu có):
- Known issues / giới hạn / lệnh dựng lại:
