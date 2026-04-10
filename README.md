# Sarakham Lead From

เว็บไซต์บันทึกข้อมูลลูกค้าด้วย Flask + Tailwind CSS โทน pastel พื้นหลังลายทะเล รองรับมือถือ และมีหลังบ้านสำหรับดูข้อมูลลูกค้า

## ฟีเจอร์
- หน้า landing page สไตล์พอร์ตโฟลิโอ
- ฟอร์มเก็บข้อมูลลูกค้า
- SQLite database
- Admin login / dashboard / customer detail / logout
- ค้นหาและกรองข้อมูลลูกค้า
- จุดวาง Facebook Pixel และ Google Analytics
- Responsive สำหรับมือถือและคอมพิวเตอร์

## วิธีรันบนเครื่อง
1. ติดตั้ง Python 3.10+
2. เปิดโฟลเดอร์โปรเจกต์ใน Visual Studio Code
3. สร้าง virtual environment

```bash
python -m venv .venv
```

4. เปิดใช้งาน environment

Windows:
```bash
.venv\Scripts\activate
```

macOS / Linux:
```bash
source .venv/bin/activate
```

5. ติดตั้งแพ็กเกจ

```bash
pip install -r requirements.txt
```

6. รันเว็บ

```bash
python app.py
```

7. เปิดเบราว์เซอร์ที่ `http://127.0.0.1:5000`

## ข้อมูลล็อกอินหลังบ้าน
- Username: `Homefour4`
- Password: `lovetaocn188IP`

## โครงสร้างไฟล์
- `app.py` = ตัวหลักของ Flask
- `templates/` = HTML ทุกหน้า
- `static/style.css` = สไตล์เพิ่มเติม
- `database/` = SQLite database

## การใส่ Facebook Pixel
ตั้งค่า environment variable:

```bash
FACEBOOK_PIXEL_ID=1234567890
```

หรือกำหนดใน `.env`

## การใส่ Google Analytics
ตั้งค่า environment variable:

```bash
GA_MEASUREMENT_ID=G-XXXXXXXXXX
```

## วิธี deploy
### Render / Railway / VPS
- อัปโหลดโค้ดขึ้น repo
- ตั้งค่า environment variables:
  - `SECRET_KEY`
  - `ADMIN_USERNAME`
  - `ADMIN_PASSWORD`
  - `FACEBOOK_PIXEL_ID`
  - `GA_MEASUREMENT_ID`
- ใช้คำสั่งรัน:
```bash
gunicorn app:app
```

### หมายเหตุ
- SQLite เหมาะกับการเริ่มต้นและงานขนาดเล็ก
- ถ้าโตขึ้นมาก แนะนำเปลี่ยนเป็น PostgreSQL
