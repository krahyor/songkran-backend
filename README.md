# songkran-backend

Django REST API สำหรับสั่งอาหารและของใช้ให้ตัวเองหรือเพื่อน เก็บรายการสินค้า ตะกร้า ข้อความ และออเดอร์ใน PostgreSQL 17 ใช้ Redis เป็นแคชแบนเนอร์ 60 วินาที

## รันในเครื่อง

ใช้ Python 3.14, uv และ Docker Compose หากเครื่องติดตั้ง Compose เป็นปลั๊กอิน ให้ใช้ `docker compose` แทน `docker-compose`

1. สำหรับ checkout ใหม่ คัดลอก `.env.example` เป็น `.env` กำหนด `POSTGRES_PASSWORD` ให้เป็นรหัสส่วนตัว และตั้ง `DJANGO_SECRET_KEY` เพื่อให้ session ใช้งานต่อได้เมื่อรีสตาร์ต Django ใช้รหัส PostgreSQL ค่าเดิมเมื่อเชื่อมต่อ volume ที่มีข้อมูลอยู่แล้ว
2. รันคำสั่งต่อไปนี้จากโฟลเดอร์โปรเจกต์

```bash
docker-compose up -d --wait
uv sync --locked
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8010
```

เปิด [Swagger UI](http://127.0.0.1:8010/api/v1/docs/) หรือ [health](http://127.0.0.1:8010/api/v1/health/) ตัว health ตรวจว่า Django ตอบได้ PostgreSQL และ Redis เปิดเฉพาะ loopback ที่พอร์ต 5432 และ 6379 ใช้ `docker-compose stop` เพื่อหยุดบริการและเก็บฐานข้อมูลไว้

สร้างผู้ดูแลด้วย `uv run python manage.py createsuperuser` แล้วเข้า [/admin/](http://127.0.0.1:8010/admin/) เพื่อเพิ่มสินค้า แบนเนอร์ คูปอง บัญชีผู้ใช้ หรืออัปเดตสถานะการจัดส่ง ฐานข้อมูลเริ่มต้นเป็นฐานใหม่ หากมีข้อมูลใน SQLite เดิม ข้อมูลนั้นยังอยู่ที่ไฟล์เดิม

## API สำหรับ frontend

เส้นทางในตารางอยู่ใต้ `/api/v1/` รายการแบบแบ่งหน้าอยู่ใน `results` ผู้ใช้เข้าสู่ระบบสำหรับทดสอบผ่าน [/accounts/login/](http://127.0.0.1:8010/accounts/login/) การเขียนข้อมูลผ่าน browser ใช้ session cookie และส่ง `X-CSRFToken`

| ฟังก์ชัน | วิธีเรียก |
|---|---|
| เมนูอาหารและสินค้า | `GET items/?kind=food` หรือ `kind=goods` และ `GET items/{id}/` สำหรับรายละเอียด |
| ค้นหา | `GET items/?q=ข้าวผัด` ค้นชื่อ หมวด และคำอธิบาย โดยให้ข้อความที่ตรงมาก่อน แล้วเรียงความคล้ายด้วย cosine distance ใน pgvector |
| หน้าแรก | `GET banners/` และ `GET coupons/` ส่งแบนเนอร์ที่เปิดใช้ และคูปองที่ยังใช้ได้ |
| เพื่อน | `POST friends/` ส่ง recipient เป็น user ID ผู้รับยืนยันผ่าน `POST friends/{id}/accept/` ดูรายการด้วย `GET friends/` |
| ข้อความ | `POST messages/` ส่ง friendship กับ text ดูข้อความของตัวเองผ่าน `GET messages/` ผู้รับกดอ่านด้วย `POST messages/{id}/read/` |
| ตะกร้า | `PUT cart/items/{id}/` ส่ง quantity เป็นจำนวนที่ต้องการทั้งหมด ตั้ง 0 เพื่อนำออก ดูตะกร้าด้วย `GET cart/` |
| ปุ่มลอย | `GET me/badges/` คืน cart_quantity และ unread_messages สำหรับผู้ใช้ที่เข้าสู่ระบบ |
| สั่งซื้อ | `POST orders/checkout/` ส่ง delivery_address ระบุ recipient เมื่อต้องการส่งให้เพื่อนที่ตอบรับแล้ว เพิ่ม gift_note และ coupon_code ได้ |
| ติดตาม | `GET orders/` และ `GET orders/{id}/` เปิดให้ผู้สั่งและผู้รับดูสถานะ |

Checkout คำนวณราคาจากฐานข้อมูล ใช้ส่วนลดจำนวนเงินบาทไม่เกินยอดสินค้า และเก็บรายการพร้อมราคา ณ เวลาสั่ง การสร้างออเดอร์กับการล้างตะกร้าทำใน transaction เดียว ผู้ส่งกรอกที่อยู่สำหรับออเดอร์นั้น

เวกเตอร์ค้นหาเวอร์ชันนี้สร้างจากคู่ตัวอักษร จึงช่วยจับคำสะกดใกล้เคียง การค้นหาตามความหมาย เช่น “ของฝากสำหรับคนรักสุขภาพ” ต้องเพิ่มโมเดล embedding และสร้างดัชนีข้อมูลชุดใหม่ การชำระเงินจริง ระบบไรเดอร์ และการแจ้งเตือนแบบเรียลไทม์เป็นส่วนต่อยอด

## ตรวจสอบ

```bash
uv run python manage.py check --database default
SONGKRAN_TEST_POSTGRES=1 uv run pytest -q
uv run ruff check .
```

ชุดทดสอบ PostgreSQL ใช้ฐานทดสอบแยกบนเซิร์ฟเวอร์พัฒนา ส่วน `uv run pytest -q` ใช้ SQLite ในหน่วยความจำ สำหรับระบบที่มีบริการภายนอก กำหนด `DJANGO_DATABASE_URL` และ `DJANGO_REDIS_URL` ให้ตรงกับบริการนั้น
