# INNOLIGENT · Kubernetes วันที่ 2

โค้ดแลบและคำสั่งทั้งหมดจากสไลด์ Kubernetes วันที่ 2 (INNOLIGENT In-house Training)

| โฟลเดอร์ / ไฟล์ | คืออะไร | ใช้ใน |
|---|---|---|
| `kind-config.yaml` | Cluster สำหรับแลบ: 1 Control Plane + 2 Worker เปิดพอร์ต 30080 | Module 5 |
| `k8s/00` ถึง `02` | Namespace, Deployment เวอร์ชันแรก, Service แบบ NodePort | Module 5 |
| `k8s/10` ถึง `20` | MySQL + PVC, ConfigMap, Deployment ชุดเต็ม (Probe, Requests/Limits) | Module 6 |
| `k8s/30-bad-ready.yaml` | ตั้งรหัสผ่านผิดโดยตั้งใจ ไว้ฝึกหาสาเหตุ | Module 6 |
| `k8s/40-gateway.yaml` | GatewayClass, Gateway, HTTPRoute | Module 7 |
| `examples/cronjob.yaml` | ตัวอย่าง CronJob สรุปยอดทุกเที่ยงคืน | Module 8 |
| `sales-api-py/`, `mock-payment/`, `db/init.sql` | แอปตัวอย่างจากวันที่ 1 ใช้ build Image | ทุก Module |
| `COMMANDS.md` | ทุกคำสั่งในสไลด์ เรียงตามลำดับ พร้อมผลลัพธ์ที่ควรเห็น | ทุก Module |

## ต้องมีอะไรบ้าง

- Docker Desktop (เปิดไว้), kind, kubectl, Helm (ใช้ใน Module 7)
- Git, VS Code

## เริ่มต้น (Windows PowerShell)

```powershell
git clone https://github.com/sirasit-b/innoligent-k8s-day2.git
cd innoligent-k8s-day2

# Image ที่แลบใช้ ถ้า build ไว้ตั้งแต่วันที่ 1 แล้วข้ามได้
docker build -t sales-api:1.0.0 sales-api-py
docker build -t sales-api:2.0.0 -f sales-api-py/Dockerfile.v2 sales-api-py
docker build -t mock-payment:1.0.0 mock-payment

# สร้าง Cluster แล้วโหลด Image เข้าไป
kind create cluster --config kind-config.yaml
kind load docker-image sales-api:1.0.0 sales-api:2.0.0 --name innolab
kubectl config current-context
```

บรรทัดสุดท้ายต้องได้ `kind-innolab` ถ้าได้ชื่ออื่น แปลว่า kubectl กำลังชี้ไปที่ Cluster อื่น อย่าเพิ่งรันคำสั่งต่อ

จากนั้นทำตาม [COMMANDS.md](COMMANDS.md) เริ่มที่ Module 5

> รหัสผ่านและ API Key ใน repo นี้เป็นค่าสำหรับแลบเท่านั้น งานจริงห้าม commit รหัสผ่านขึ้น Git

โค้ดวันที่ 1: [innoligent-docker-day1](https://github.com/sirasit-b/innoligent-docker-day1)
