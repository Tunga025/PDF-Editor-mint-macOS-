# PDF Editor Mint สำหรับ macOS

โปรแกรมอ่านและแก้ไข PDF ภาษาไทยและอังกฤษ ทำงานในเครื่องทั้งหมด ไม่ส่งไฟล์ขึ้นอินเทอร์เน็ต

ใช้ได้กับ Mac ชิป Intel และชิป M ที่ใช้ macOS 12 (Monterey) ขึ้นไป

## ดาวน์โหลด

**[ดาวน์โหลด 1.3.0 Demo (.dmg, 96 MB)](https://github.com/Tunga025/PDF-Editor-mint-macOS-/raw/download/pdf-editor-mint-macos-1.3.0-demo.dmg)**

**คู่มือใช้งานสำหรับ Mac** (1.3.0 Demo): [เปิดไฟล์ PDF](https://github.com/Tunga025/PDF-Editor-mint-macOS-/raw/download/PDF-Editor-Mint-Manual-1.3.0-Mac-TH.pdf)

ใช้ Windows อยู่ ให้ไปที่ [PDF Editor Mint สำหรับ Windows](https://github.com/Tunga025/PDF-Editor-mint)

## วิธีติดตั้ง

1. เปิดไฟล์ .dmg แล้วลากไอคอน PDF Editor Mint ไปวางใน Applications
2. เปิด PDF Editor Mint ครั้งแรก macOS จะเตือนว่าตรวจสอบโปรแกรมไม่ได้ ให้กด **เสร็จสิ้น (Done)** อย่ากดย้ายไปถังขยะ
3. ไปที่ **การตั้งค่าระบบ (System Settings) > ความเป็นส่วนตัวและความปลอดภัย (Privacy & Security)** เลื่อนลงไปกด **เปิดต่อไป (Open Anyway)**
4. ใส่รหัสผ่านของเครื่อง ทำครั้งเดียว ครั้งต่อไปเปิดได้ตามปกติ

บน macOS 12 ถึง 14 ให้คลิกขวาที่โปรแกรมแล้วเลือก **เปิด (Open)** แทนข้อ 2 ถึง 4 ได้

macOS เตือนเพราะโปรแกรมยังไม่ได้ลงทะเบียนกับ Apple

## สำหรับผู้พัฒนา

| ที่อยู่ | หน้าที่ |
|---|---|
| `program/` | โค้ดของโปรแกรม ใช้ร่วมกับรุ่น Windows เชื่อมมาจาก [PDF-Editor-mint](https://github.com/Tunga025/PDF-Editor-mint) แก้ปัญหาที่เดียวได้ทั้งสองระบบ |
| `packaging/` | สร้าง ลงลายเซ็น และทดสอบตัวติดตั้งของ macOS |
| `.github/workflows/build.yml` | สร้างและทดสอบบนเครื่อง Mac ทั้ง Intel และชิป M ทุกครั้งที่ push |

```
git clone --recurse-submodules https://github.com/Tunga025/PDF-Editor-mint-macOS-.git
pip install pyinstaller==6.22.3 delocate==0.13.0 dmgbuild==2.0.0      # ใช้ Python จาก python.org
python packaging/build.py PDFThai-mac.dmg
```

อัปเดตเป็นโค้ดล่าสุดของโปรแกรม: `git submodule update --remote program`

ถ้าข้อความ commit มีคำว่า `[publish]` และการทดสอบผ่านทั้งหมด ตัวติดตั้งจะขึ้น branch `download` ให้เอง

## สัญญาอนุญาต

โปรแกรมใช้ PyMuPDF ซึ่งเป็น AGPL 3.0 ดูรายละเอียดใน [LICENSES.txt](https://github.com/Tunga025/PDF-Editor-mint/blob/main/LICENSES.txt)
