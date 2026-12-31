# คู่มือติดตั้งแบบง่าย

[English](INSTALL.md) | [กลับไปหน้า README](README.md)

PolarBear Telemetry เป็น Dashboard ที่รันบน Mac รับข้อมูลจากเกมบน PS5 แล้วแสดงผลผ่าน Safari บน Mac หรือ iPad โดยไม่ต้องจ่ายค่าสมาชิกหรือใช้ API เพิ่มเติม

## 1. สิ่งที่ต้องมี

- Mac ที่ติดตั้ง Python 3.9 ขึ้นไป ([ดาวน์โหลด Python](https://www.python.org/downloads/macos/))
- PS5 ที่มีเกม F1 25 / 2026 Season Pack หรือ Gran Turismo 7
- Mac, PS5 และ iPad (ถ้ามี) เชื่อมต่อ **เครือข่ายบ้านเดียวกัน** โดย PS5 ใช้สาย LAN ได้

## 2. เปิดโปรแกรมบน Mac

1. ใน GitHub กด **Code → Download ZIP** แล้วแตกไฟล์
2. เปิดโฟลเดอร์ที่แตกไฟล์แล้ว ดับเบิลคลิก **Start.command**
3. อย่าปิดหน้าต่าง Terminal โปรแกรมจะเปิด Dashboard ให้อัตโนมัติ

ถ้าเปิด Start.command ไม่ได้ ให้เปิด Terminal พิมพ์ `cd ` (มีช่องว่างต่อท้าย) ลากโฟลเดอร์โปรแกรมลงใน Terminal แล้วกด Return จากนั้นพิมพ์:

```bash
python3 server.py
```

เปิด [http://127.0.0.1:8765](http://127.0.0.1:8765) บน Mac แล้วเข้า **Connect** เพื่อดู IP ปัจจุบันของ Mac ครั้งแรกโปรแกรมอยู่ใน Demo Mode และจะจำเกมที่เลือกล่าสุดหลังจากกด Apply connection

## 3. ตั้งค่า F1 25 / 2026 Season Pack

บน Dashboard กด **Connect → F1 25 / 26 → Apply connection**

บน PS5 เข้าเกมแล้วไปที่ **Game Options → Settings → Telemetry Settings** จากนั้นตั้งค่าดังนี้

| Setting | ค่าที่ต้องใส่ |
|---|---|
| UDP Telemetry | On |
| UDP Broadcast Mode | Off |
| UDP IP Address | **IP ของ Mac** ที่แสดงในหน้า Connect |
| UDP Port | 20777 |
| UDP Send Rate | 20 Hz |
| UDP Format | 2025 สำหรับรูปแบบปกติ หรือ 2026 สำหรับข้อมูล Season Pack |

เข้า Time Trial หรือ Practice แล้วเริ่มขับรถ

## 4. ตั้งค่า Gran Turismo 7

1. บน PS5 ไปที่ **Settings → Network → Connection Status → View Connection Status**
2. ดู IPv4 Address ของ PS5
3. บน Dashboard กด **Connect → Gran Turismo 7**
4. ใส่ **IP ของ PS5 ไม่ใช่ IP ของ Mac** แล้วกด **Apply connection**
5. เข้า GT7 Time Trial แล้วเริ่มขับรถ

GT7 ไม่ต้องตั้งค่า UDP ในเกม โปรแกรมส่ง Heartbeat ไปที่พอร์ต 33739 และรับข้อมูลที่พอร์ต 33740 ให้อัตโนมัติ

## 5. เปิดบน iPad

เปิด Safari บน iPad แล้วพิมพ์ URL ของ Mac ตามที่แสดงใน Terminal หรือหน้า Connect เช่น `http://192.168.1.10:8765` (เปลี่ยน IP ตัวอย่างเป็น IP จริงของ Mac)

ถ้าอยากเปิดเหมือนแอป ให้กด **Share → Add to Home Screen** อย่าปิด Server บน Mac และให้ iPad อยู่เครือข่ายเดียวกัน

## 6. จะรู้ได้อย่างไรว่าเชื่อมต่อสำเร็จ

| สถานะ | ความหมาย |
|---|---|
| Demo mode | ข้อมูลจำลอง |
| Waiting for game | ยังไม่ได้รับข้อมูลล่าสุดจากเกม |
| Live connected | ได้รับข้อมูลจากเกมแล้ว |
| ● REC | กำลังเก็บข้อมูลของรอบปัจจุบัน |

ลองขับให้ครบ 3 รอบก่อน จากนั้นเปิด **Analysis** เพื่อเปรียบเทียบกับรอบอื่นที่เร็วที่สุดและเข้าเกณฑ์ใน Session เดียวกัน ถ้าเล่น F1 สามารถเปิด **Energy & Aero** เพื่อดู ERS และ Active Aero ตามข้อมูลที่เกมรองรับได้ ซึ่งเมนูนี้จะไม่แสดงใน GT7

## 7. การแก้ปัญหาเบื้องต้น

- **Waiting for game:** ลองเข้า Timed Lap แล้วเริ่มขับ ตรวจว่าเลือกเกมถูกต้อง
- **F1 ไม่เชื่อมต่อ:** ตรวจ IP ของ Mac, UDP Port 20777 และ Format 2025/2026
- **GT7 ไม่เชื่อมต่อ:** ตรวจ IPv4 Address ของ PS5 และตรวจว่าไม่มีแอปรับ Telemetry อื่นบน Mac จับพอร์ตเดียวกัน
- **iPad เปิดไม่ได้:** ทดสอบหน้า Dashboard บน Mac ก่อน เช็ก IP ของ Mac และเครือข่าย Wi-Fi ไม่ควรเป็น Guest Network ที่แยกอุปกรณ์ออกจากกัน หาก macOS ขอสิทธิ์ Local Network ให้พิจารณาอนุญาต Python โดยไม่ต้องปิดระบบรักษาความปลอดภัย
- **GT7 ขึ้น Unknown track:** เป็นข้อจำกัดของข้อมูลจากเกม ไม่ใช่ความผิดพลาดในการเชื่อมต่อ
- **ไม่มีข้อมูลรอบ:** ขับให้จบรอบเต็ม ๆ รอบแรกที่เริ่มบันทึกกลางสนามอาจไม่ถูกบันทึก

## 8. วิธีอัปเดตโดยไม่เสียข้อมูล

หยุด Server ก่อนอัปเดต สำรองโฟลเดอร์ `sessions/` (บันทึกรอบ) และไฟล์ `settings.local.json` (การเชื่อมต่อเฉพาะเครื่อง) ไว้ แล้วเก็บสองรายการนี้ไว้ในโฟลเดอร์ใหม่ จากนั้นเปิด Start.command อีกครั้ง ข้อมูลเหล่านี้ถูกตั้งค่าไม่ให้ Git ติดตาม

โปรแกรมนี้ออกแบบสำหรับเครือข่ายบ้านที่ไว้ใจได้เท่านั้น Dashboard ไม่มีระบบยืนยันตัวตน อย่าเปิด Port Forwarding หรือเผยแพร่ Server สู่ Internet และโปรแกรมนี้ยังเป็นซอฟต์แวร์ทดลอง

## OBS Racing HUD

เพิ่ม **Browser Source** สองอันใน OBS บน Mac เครื่องเดียวกับ Server ที่ 30 FPS: หน้าปัดพวงมาลัย `http://127.0.0.1:8765/overlay/hud` (600 × 220) และกราฟคันเร่ง/เบรก `http://127.0.0.1:8765/overlay/pedals` (480 × 170) ย้ายตำแหน่งแยกกันได้ เปิด Server ค้างไว้ ไม่ต้องใส่ Custom CSS แนะนำเล่นผ่าน HDMI passthrough โดยตรงแทน OBS Preview เพื่อลดความหน่วง

สำหรับ Red Bull Racing 2026 ในสนามแห้ง หน้า Car Setup มีค่าตั้งต้นจาก Community ครบ 24 สนามตามปฏิทินและ Imola เลือก Race หรือ Time Trial (Qualifying อ้างอิง Time Trial) เปรียบเทียบและตั้งค่าในเกมเอง แล้วค่อยเลือกอาการรถ มีจำนวนตัวอย่างและลิงก์ที่มา ไม่ใช่เซ็ตอัพที่ยืนยันว่าเร็วที่สุด
