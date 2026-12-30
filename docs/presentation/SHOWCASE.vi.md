<p align="center"><img src="images/banner-vi.png" alt="API ghi chú FastAPI trên vDB MariaDB"></p>

# Showcase: API ghi chú FastAPI trên vDB MariaDB

[English](SHOWCASE.md) · **Tiếng Việt** · [Về README](../../README.vi.md)

SQLAlchemy 2 async, TLS có kiểm tra và tự định tuyến tới read replica trong một API ghi chú nhỏ.

Tải về: [PowerPoint](vdb-mariadb-fastapi-example-vi.pptx) · [PDF](vdb-mariadb-fastapi-example-vi.pdf)

## Những lỗi hay gặp khi dùng replica

| Trước đây | Với dự án này |
| --- | --- |
| Mọi truy vấn đều vào primary, replica không làm gì | Đọc vào VDB_REPLICA_HOST, ghi vào primary, chỉ trong một lớp session |
| Người dùng lưu ghi chú xong lại không thấy đâu | Sau lần ghi đầu tiên trong session, các lệnh sau đều dùng primary |
| Sau failover pool vẫn giữ kết nối đã chết | Có pool_pre_ping, pool_recycle và timeout kết nối |

## Ví dụ này minh hoạ điều gì

<img src="images/features-vi.png" alt="TLS có kiểm tra; Định tuyến tới replica; Pool tự hồi phục; Tìm toàn văn tiếng Việt; Migration bằng Alembic; Test trên máy chủ thật">

## Hình ảnh thực tế

**Các route trong trang tài liệu của FastAPI, chạy trên máy**

<img src="../../docs/presentation/images/shot-docs.png" alt="Các route trong trang tài liệu của FastAPI, chạy trên máy">

## Một request chọn máy chủ thế nào

<img src="images/flow-vi.png" alt="Nhận request → Chọn engine → Truy vấn qua TLS → Đọc lại">

## Nên xem phần mã nào

| Thành phần | Nhiệm vụ |
| --- | --- |
| src/vdb_notes/db.py | Các engine, RoutingSession và vòng đời session |
| src/vdb_notes/api.py | Route: /health, /notes, /notes/{id} |
| src/vdb_notes/repository.py | Các truy vấn, gồm cả tìm toàn văn |
| src/vdb_notes/settings.py | Cấu hình VDB_* và ngữ cảnh TLS |
| migrations/ | Môi trường Alembic và migration đầu tiên |
| tests/integration | Test API với primary và replica |

## Chạy trên máy

1. Tạo chứng chỉ rồi bật primary và replica cục bộ
2. Đặt các biến VDB_* và chạy alembic upgrade head
3. Chạy uvicorn và mở http://127.0.0.1:8000/docs

```bash
pip install -e ".[dev]"
scripts/gen-certs.sh certs
export VDB_PASSWORD=<local> DB_ROOT_PASSWORD=<local-root>
scripts/start-mariadb.sh 11.4      # primary + replica

export VDB_HOST=127.0.0.1 VDB_REPLICA_HOST=127.0.0.1
export VDB_REPLICA_PORT=3307 VDB_USER=app
export VDB_DATABASE=appdb VDB_SSL_CA=$PWD/certs/ca.pem
alembic upgrade head
uvicorn vdb_notes.api:app --reload
```

## Các giới hạn cần biết

- **Replica có độ trễ.** Đọc danh sách ngay sau khi request khác vừa ghi có thể chưa thấy dòng mới. Hãy đọc từ primary
- **Chưa có đăng nhập.** Đây là ví dụ về database. Hãy thêm xác thực trước khi mở ra ngoài
- **Âm tiết ngắn.** Từ hai chữ cái cần innodb_ft_min_token_size=2. Trên vDB hãy nhờ hỗ trợ đặt giúp

## Xem trước bài giới thiệu

[<img src="images/deck-vi.png" alt="Xem trước bài giới thiệu">](vdb-mariadb-fastapi-example-vi.pdf)
