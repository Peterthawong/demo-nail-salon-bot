# รันบนเครื่องที่เก็บไฟล์ฐานข้อมูลของบอท (ตาม docstring ของ set_service_duration.py)
# บริการที่ไม่ได้ตั้ง จะใช้ DEFAULT_SERVICE_MINUTES (ค่าเริ่มต้น 60 นาที)
python set_service_duration.py --shop default --service "เจลมือ + เพนต์ลาย 2 นิ้ว" --minutes 75
python set_service_duration.py --shop default --service "ต่อเล็บเจล (PVC) ทั้งมือ" --minutes 120
python set_service_duration.py --shop default --service "ล้างเจลเก่า" --minutes 30
python set_service_duration.py --shop default --service "สปามือ" --minutes 45
python set_service_duration.py --shop default --service "แพ็กเกจ เจลมือ + เจลเท้า" --minutes 120
python set_service_duration.py --list
