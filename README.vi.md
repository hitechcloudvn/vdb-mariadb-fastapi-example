<p align="center"><img src="docs/presentation/images/banner-vi.png" alt="API ghi chú FastAPI trên vDB MariaDB: SQLAlchemy 2 async, TLS có kiểm tra và tự định tuyến tới read replica trong một API ghi chú nhỏ"></p>

# API ghi chú FastAPI trên vDB MariaDB

[English](README.md) · **Tiếng Việt**

Ví dụ cho lập trình viên Python chạy FastAPI trên HiTechCloud vDB MariaDB. Mã dùng SQLAlchemy 2 async với `aiomysql` và Alembic, gửi lệnh đọc tới replica, lệnh ghi tới primary, và tìm kiếm văn bản tiếng Việt. Bạn có thể chép `db.py` và `settings.py` sang dự án của mình, hoặc chạy cả API trên máy. Cần Python 3.11 trở lên và Docker.

> Dự án độc lập của HiTechCloud. Không phải sản phẩm chính thức của, và không được MariaDB Foundation hay MariaDB plc bảo trợ. MariaDB là nhãn hiệu của MariaDB plc / MariaDB Foundation.

**Showcase**: [tính năng, luồng xử lý, thành phần](docs/presentation/SHOWCASE.vi.md) · **Bài giới thiệu**: [PowerPoint](docs/presentation/vdb-mariadb-fastapi-example-vi.pptx), [PDF](docs/presentation/vdb-mariadb-fastapi-example-vi.pdf)

<p align="center"><img src="docs/presentation/images/features-vi.png" alt="Ví dụ này minh hoạ điều gì: TLS có kiểm tra; Định tuyến tới replica; Pool tự hồi phục; Tìm toàn văn tiếng Việt; Migration bằng Alembic; Test trên máy chủ thật"></p>

<p align="center">
<img src="docs/presentation/images/shot-docs.png" width="98%" alt="Các route trong trang tài liệu của FastAPI, chạy trên máy">
</p>

## Cách hoạt động

<p align="center"><img src="docs/presentation/images/flow-vi.png" alt="Nhận request → Chọn engine → Truy vấn qua TLS → Đọc lại"></p>

## Chi tiết phần database

* **TLS có kiểm tra**: `ssl.SSLContext` chỉ tin CA của vDB và kiểm tra tên máy chủ.
* **Định tuyến tới read replica**: `RoutingSession` gửi lệnh đọc tới `VDB_REPLICA_HOST`, lệnh ghi tới
  primary; sau lần ghi đầu tiên trong session, mọi lệnh sau đều dùng primary (đọc được dữ liệu mình vừa
  ghi). Endpoint đọc-sửa-ghi chủ động chọn primary.
* **Giữ pool khoẻ**: `pool_pre_ping`, `pool_recycle` và timeout kết nối để pool tự hồi phục sau failover.
* **Tìm kiếm toàn văn tiếng Việt** với `utf8mb4_uca1400_vietnamese_ai_ci`, `GET /health`, kiểm tra dữ
  liệu bằng Pydantic v2.

## Chạy nhanh

Cần Python 3.11+, Docker và OpenSSL cho cơ sở dữ liệu cục bộ.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
scripts/gen-certs.sh certs                    # CA dùng một lần, hiệu lực 2 ngày
export VDB_PASSWORD=<local-password> DB_ROOT_PASSWORD=<local-root-password>
scripts/start-mariadb.sh 11.4                 # primary :3306 + replica :3307 (10.11 / 11.4 / 11.8)
export VDB_HOST=127.0.0.1 VDB_REPLICA_HOST=127.0.0.1 VDB_REPLICA_PORT=3307 \
       VDB_USER=app VDB_DATABASE=appdb VDB_SSL_CA=$PWD/certs/ca.pem
alembic upgrade head
uvicorn vdb_notes.api:app --reload            # http://127.0.0.1:8000/docs
pytest                                        # unit + integration
```

## Kết nối tới vDB MariaDB

Lấy host, cổng, người dùng và chứng chỉ CA trong [cổng khách hàng](https://my.hitechcloud.vn) rồi điền
vào `.env` (xem [`.env.example`](.env.example)):

```dotenv
VDB_HOST=<your-vdb-host>
VDB_USER=<user>
VDB_PASSWORD=<password>
VDB_DATABASE=notes
VDB_SSL_CA=/path/to/vdb-ca.pem
VDB_REPLICA_HOST=<your-vdb-replica-host>   # tuỳ chọn
```

## API

| Route | |
|---|---|
| `GET /health` | `{"status":"ok","version","tls","replica"}` hoặc `503 {"status":"error"}` |
| `GET /notes?q=` | liệt kê hoặc tìm kiếm toàn văn (replica) |
| `POST /notes` | `{"title","body"}` → `201` (primary) |
| `PATCH /notes/{id}` | `{"done": true}` (primary, `SELECT … FOR UPDATE`) |

## Cơ chế định tuyến

[`src/vdb_notes/db.py`](src/vdb_notes/db.py) theo mẫu "custom vertical partitioning" trong tài liệu
SQLAlchemy: `AsyncSession(sync_session_class=RoutingSession)`, trong đó `RoutingSession.get_bind()` trả
engine primary khi session đang flush, câu lệnh là `INSERT`/`UPDATE`/`DELETE`, đã có lệnh ghi trước đó,
hoặc có `session.info["use_primary"]`; ngược lại trả engine replica. Không đặt `VDB_REPLICA_HOST` thì cả
hai trỏ về một engine.

Replica sao chép bất đồng bộ: danh sách đọc ngay sau khi một request **khác** ghi có thể chưa thấy dòng
mới. Lệnh đọc nào cần dữ liệu mới nhất thì đưa về primary.

## Tìm kiếm tiếng Việt: collation làm gì

`utf8mb4_uca1400_vietnamese_ai_ci` bỏ qua dấu thanh và hoa thường nhưng coi `ă â đ ê ô ơ ư` là chữ cái
riêng: `ha nôi` tìm ra `Hà Nội`, `NGUYÊN THI HĂNG` tìm ra `Nguyễn Thị Hằng`, `pho` **không** tìm ra `phở`.
Muốn tìm hoàn toàn không dấu, dùng `utf8mb4_uca1400_ai_ci` cho cột đó. Âm tiết hai chữ cần
`innodb_ft_min_token_size=2` (trên vDB MariaDB, liên hệ bộ phận hỗ trợ để đặt). Integration test khẳng
định đúng các quy tắc này.

## Liên quan

* [vdb-mariadb-snippets](https://github.com/hitechcloudvn/vdb-mariadb-snippets): mã kết nối bằng tám ngôn ngữ
* [vdb-mariadb-vector-rag-vi](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi): RAG tiếng Việt trên MariaDB Vector
* Công cụ AI chính thức của MariaDB (MCP và plugin cho agent): [mariadb/ai-plugins](https://github.com/mariadb/ai-plugins)

## CI

[![CI](https://github.com/hitechcloudvn/vdb-mariadb-fastapi-example/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/vdb-mariadb-fastapi-example/actions/workflows/ci.yml)

CI chạy ruff, `mypy --strict` và unit test, sau đó migration Alembic và integration test trên **primary
chỉ nhận TLS + read replica GTID với MariaDB 10.11, 11.4 và 11.8** (các bản LTS vDB MariaDB cung cấp).

## Giấy phép

[Apache-2.0](LICENSE) © 2026 HiTechCloud

## Tài liệu dự án

[Giấy phép](LICENSE) · [Chính sách bảo mật](SECURITY.md) · [Đóng góp](CONTRIBUTING.md) · [Quy tắc ứng xử](CODE_OF_CONDUCT.md) · [Hỗ trợ](SUPPORT.md) · [Nhật ký thay đổi](CHANGELOG.md)
