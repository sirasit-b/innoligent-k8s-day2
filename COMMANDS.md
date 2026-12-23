# คำสั่งและโค้ดจากสไลด์ · Kubernetes วันที่ 2

รวมทุกคำสั่งและโค้ดในสไลด์ เรียงตามลำดับที่สอน รันด้วย PowerShell จากโฟลเดอร์รากของ repo นี้ (ในสไลด์เรียกว่า `C:\lab`)

ก่อนเริ่ม Module 5 ต้องมี Image 3 ตัวนี้ในเครื่องก่อน ดูวิธี build ใน [README](README.md)


## Module 5 · Kubernetes พื้นฐาน

Cluster, Node, Pod, Deployment, Service บน kind

### ไฟล์ตั้งค่า Cluster ของแลบ

ไฟล์: [`kind-config.yaml`](kind-config.yaml)

```yaml
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: innolab
nodes:
  - role: control-plane
    extraPortMappings:
      - containerPort: 30080
        hostPort: 30080
  - role: worker
  - role: worker
```

1 Control Plane + 2 Worker และเปิดพอร์ต 30080 ให้เครื่องเราเรียกเข้าไปได้

### Demo 1 · สร้าง Cluster

```powershell
kind create cluster --config kind-config.yaml
```

**ผลลัพธ์ที่ควรเห็น**

- Ensuring node image (kindest/node:v1.37.0) ✓
- Starting control-plane ✓ · Joining worker nodes ✓
- Set kubectl context to "kind-innolab"

### Demo 2 · ดู Cluster และ Node

```powershell
kubectl cluster-info
kubectl get nodes
```

**ผลลัพธ์ที่ควรเห็น**

- Kubernetes control plane is running at https://127.0.0.1:xxxxx
- Node ทั้ง 3 ตัว VERSION v1.37.0
- ถ้าสั่งทันทีหลังสร้าง STATUS อาจยังเป็น NotReady

### Demo 3 · Node ใน kind คือ Container

```powershell
docker ps --filter name=innolab --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
```

**ผลลัพธ์ที่ควรเห็น**

- innolab-control-plane, innolab-worker, innolab-worker2
- Image kindest/node:v1.37.0

### Demo 4 · โหลด Image เข้า Cluster

```powershell
kind load docker-image sales-api:1.0.0 sales-api:2.0.0 --name innolab
docker exec innolab-worker crictl images | Select-String 'sales-api'
```

**ผลลัพธ์ที่ควรเห็น**

- loading... ครบทั้ง 3 Node
- docker.io/library/sales-api 1.0.0 และ 2.0.0 (61MB)

งานจริงไม่ต้องทำขั้นนี้ Cluster จะ pull Image จาก Registry ของบริษัทเอง

### Demo 5 · สร้าง Namespace

```powershell
kubectl apply -f k8s/00-namespace.yaml
kubectl get namespaces
```

**ผลลัพธ์ที่ควรเห็น**

- namespace/innolab created
- เห็น innolab อยู่คู่กับ default, kube-system และอื่น ๆ

### Deployment ของ Sales API

ไฟล์: [`k8s/01-deployment-v1.yaml`](k8s/01-deployment-v1.yaml)

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: sales-api
  namespace: innolab
spec:
  replicas: 3
  selector:
    matchLabels: {app: sales-api}
  template:
    metadata:
      labels: {app: sales-api}
    spec:
      containers:
        - name: sales-api
          image: sales-api:1.0.0
          ports: [{containerPort: 8000}]
```

### Service แบบ NodePort

ไฟล์: [`k8s/02-service.yaml`](k8s/02-service.yaml)

```yaml
apiVersion: v1
kind: Service
metadata:
  name: sales-api
  namespace: innolab
spec:
  type: NodePort
  selector: {app: sales-api}
  ports:
    - port: 80
      targetPort: 8000
      nodePort: 30080
```

### Demo 6 · ขึ้นแอปด้วย Deployment + Service

```powershell
kubectl apply -f k8s/01-deployment-v1.yaml -f k8s/02-service.yaml
kubectl get deployment,replicaset,pods -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- deployment.apps/sales-api 3/3
- replicaset sales-api-xxxx DESIRED 3 CURRENT 3 READY 3
- pod 3 ตัว สถานะ Running

### Demo 7 · Pod กระจายไปหลาย Node

```powershell
kubectl get pods -n innolab -o wide
```

**ผลลัพธ์ที่ควรเห็น**

- แต่ละ Pod มี IP ของตัวเอง (10.244.x.x)
- คอลัมน์ NODE แสดงว่าอยู่ worker หรือ worker2

### Demo 8 · ดูและค้นด้วย Label

```powershell
kubectl get pods -n innolab --show-labels
kubectl get pods -n innolab -l app=sales-api
```

**ผลลัพธ์ที่ควรเห็น**

- LABELS: app=sales-api,pod-template-hash=xxxx
- ค้นด้วย -l app=sales-api ได้ Pod ครบ 3 ตัว

### Demo 9 · Service และปลายทางของมัน

```powershell
kubectl get service -n innolab
kubectl get endpointslices -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- sales-api NodePort 80:30080/TCP
- ENDPOINTS = IP ของ Pod ทั้ง 3 ตัว พอร์ต 8000

### Demo 10 · เรียกผ่าน Service

```powershell
1..6 | ForEach-Object { Invoke-RestMethod http://localhost:30080/ -DisableKeepAlive } | Format-Table
```

**ผลลัพธ์ที่ควรเห็น**

- version 1.0.0 ทุกบรรทัด
- คอลัมน์ host เปลี่ยนไปมาระหว่าง Pod = Service กระจายงาน

`-DisableKeepAlive` ให้เปิดการเชื่อมต่อใหม่ทุกครั้ง จึงเห็นการกระจายไปหลาย Pod

### Demo 11 · ลบ Pod แล้วดูอะไรเกิดขึ้น

```powershell
kubectl get pods -n innolab
$pod = (kubectl get pods -n innolab -o name)[0]; kubectl delete $pod -n innolab
kubectl get pods -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- pod "sales-api-xxxx" deleted
- ยังมี Pod 3 ตัว โดยมีตัวใหม่ AGE ไม่กี่วินาที

### Demo 12 · ขยายเป็น 5 ตัว

```powershell
kubectl scale deployment sales-api --replicas=5 -n innolab
kubectl get pods -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- deployment.apps/sales-api scaled
- Pod 5 ตัว Running (2 ตัวใหม่ AGE น้อยกว่า)

### Demo 13 · อัปเดตเป็น 2.0.0

```powershell
kubectl set image deployment/sales-api sales-api=sales-api:2.0.0 -n innolab
kubectl rollout status deployment/sales-api -n innolab
1..3 | ForEach-Object { Invoke-RestMethod http://localhost:30080/ -DisableKeepAlive } | Format-Table
```

**ผลลัพธ์ที่ควรเห็น**

- deployment "sales-api" successfully rolled out
- version 2.0.0 ทุกบรรทัด

### Demo 14 · ReplicaSet เก่ายังอยู่

```powershell
kubectl get replicaset -n innolab
kubectl rollout history deployment/sales-api -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- ReplicaSet เก่า DESIRED 0 · ตัวใหม่ DESIRED 5
- REVISION 1 และ 2

ReplicaSet เก่าเก็บไว้เป็นทางถอยกลับ จึงย้อนเวอร์ชันได้เร็ว

### Demo 15 · ถอยกลับเวอร์ชันเดิม

```powershell
kubectl rollout undo deployment/sales-api -n innolab
kubectl rollout status deployment/sales-api -n innolab
1..3 | ForEach-Object { Invoke-RestMethod http://localhost:30080/ -DisableKeepAlive } | Format-Table
```

**ผลลัพธ์ที่ควรเห็น**

- deployment.apps/sales-api rolled back
- version กลับเป็น 1.0.0

คำเตือนเรื่อง last-applied-configuration หมายถึงไฟล์ YAML ยังเป็นเวอร์ชันเก่า งานจริงควรแก้ไฟล์แล้ว apply

### สรุปคำสั่ง Module 5

| คำสั่ง | ใช้ทำอะไร |
|---|---|
| kubectl apply -f ไฟล์ | สร้างหรืออัปเดตตามไฟล์ YAML |
| kubectl get pods -n NS (-o wide) | ดู Pod |
| kubectl delete pod NAME -n NS | ลบ Pod |
| kubectl scale deploy NAME --replicas=N | เปลี่ยนจำนวน |
| kubectl set image deploy/NAME c=IMAGE | เปลี่ยนเวอร์ชัน |
| kubectl rollout status / history / undo | ติดตาม ดูประวัติ ถอยกลับ |

### Lab 5 (25 นาที)

1. สร้าง Cluster innolab แล้วโหลด Image sales-api 1.0.0 และ 2.0.0
2. apply Namespace, Deployment และ Service
3. เรียก http://localhost:30080/ 6 ครั้ง สังเกตค่า host
4. ลบ Pod 1 ตัว แล้วดูว่ามีตัวใหม่มาแทน
5. scale เป็น 4 ตัว แล้วอัปเดตเป็น 2.0.0
6. rollout undo กลับเป็น 1.0.0


## Module 6 · ค่าตั้ง ความลับ และการดูแลสุขภาพแอป

ConfigMap, Secret, Probe, Resource และวิธีหาสาเหตุเมื่อ Pod มีปัญหา

### ConfigMap ของแอป

ไฟล์: [`k8s/11-configmap.yaml`](k8s/11-configmap.yaml)

```yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: app-config
  namespace: innolab
data:
  DB_HOST: mysql
  DB_NAME: salesdb
  DB_USER: sales
  PAYMENT_URL: http://payment-gw:8080
  PAYMENT_TIMEOUT: "3"
```

### Demo 1 · สร้าง ConfigMap

```powershell
kubectl apply -f k8s/11-configmap.yaml
kubectl get configmap app-config -n innolab -o yaml | Select-String -Pattern '^\s+(DB_|PAYMENT_)'
```

**ผลลัพธ์ที่ควรเห็น**

- configmap/app-config created
- DB_HOST: mysql · DB_NAME: salesdb · PAYMENT_URL: http://payment-gw:8080

### Demo 2 · สร้าง Secret

```powershell
kubectl create secret generic app-secret -n innolab `
  --from-literal=DB_PASSWORD=salespass-lab `
  --from-literal=DB_ROOT_PASSWORD=rootpass-lab `
  --from-literal=PAYMENT_API_KEY=demo-key-123
kubectl describe secret app-secret -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- secret/app-secret created · TYPE Opaque · DATA 3
- describe แสดงแค่จำนวน bytes ไม่แสดงค่าจริง

### Demo 3 · Secret ไม่ได้เข้ารหัส

```powershell
kubectl get secret app-secret -n innolab -o jsonpath='{.data.DB_PASSWORD}'
$b64 = kubectl get secret app-secret -n innolab -o jsonpath='{.data.DB_PASSWORD}'
[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($b64))
```

**ผลลัพธ์ที่ควรเห็น**

- c2FsZXNwYXNzLWxhYg==
- แปลงกลับได้ทันที: salespass-lab

### Demo 4 · ขึ้น MySQL พร้อมพื้นที่เก็บข้อมูล

```powershell
kubectl create configmap mysql-init --from-file=db/init.sql -n innolab
kubectl apply -f k8s/10-mysql.yaml
kubectl wait --for=condition=Ready pod -l app=mysql -n innolab --timeout=240s
kubectl get pods,pvc -n innolab -l app=mysql
```

**ผลลัพธ์ที่ควรเห็น**

- persistentvolumeclaim/mysql-data created
- pod/mysql-xxxx condition met · 1/1 Running

### ใส่ค่าตั้ง ความลับ Probe และ Resource

ไฟล์: [`k8s/20-deployment-full.yaml`](k8s/20-deployment-full.yaml) (สไลด์แสดงบางส่วน ไฟล์จริงเป็นฉบับเต็ม)

```yaml
image: sales-api:2.0.0
envFrom:
  - configMapRef: {name: app-config}
  - secretRef: {name: app-secret}
readinessProbe:
  httpGet: {path: /ready, port: 8000}
  periodSeconds: 5
livenessProbe:
  httpGet: {path: /health, port: 8000}
  initialDelaySeconds: 5
resources:
  requests: {cpu: 100m, memory: 128Mi}
  limits: {cpu: 500m, memory: 256Mi}
```

### Demo 5 · อัปเดตเป็นชุดเต็ม

```powershell
kubectl apply -f k8s/20-deployment-full.yaml
kubectl rollout status deployment/sales-api -n innolab --timeout=180s
kubectl get pods -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- deployment "sales-api" successfully rolled out
- sales-api 3 ตัว + mysql 1 ตัว Running ทั้งหมด

### Demo 6 · ค่าเข้าไปอยู่ใน Pod แล้ว

```powershell
kubectl exec deploy/sales-api -n innolab -- env | Select-String 'DB_|PAYMENT'
```

**ผลลัพธ์ที่ควรเห็น**

- DB_HOST=mysql, PAYMENT_URL=http://payment-gw:8080 (จาก ConfigMap)
- DB_PASSWORD, PAYMENT_API_KEY (จาก Secret)

ใครที่ exec เข้า Pod ได้ก็เห็นรหัสผ่าน จึงต้องคุมสิทธิ์ exec ด้วย

### Demo 7 · แอปคุยกับ MySQL ได้

```powershell
Invoke-RestMethod http://localhost:30080/sales | Format-Table id,product,qty,price
$body = @{product='Servo Motor'; qty=3; price=4500} | ConvertTo-Json
Invoke-RestMethod http://localhost:30080/sales -Method Post -ContentType 'application/json' -Body $body
Invoke-RestMethod http://localhost:30080/ready
```

**ผลลัพธ์ที่ควรเห็น**

- ยอดขายตัวอย่าง 3 รายการ
- บันทึกใหม่ได้ id 4 Servo Motor
- status = ready

### Demo 8 · ตรวจ Probe และ Resource

```powershell
kubectl describe pod -n innolab -l app=sales-api | Select-String -Pattern 'Limits:|Requests:|cpu:|memory:|Liveness:|Readiness:'
```

**ผลลัพธ์ที่ควรเห็น**

- Limits cpu 500m memory 256Mi · Requests cpu 100m memory 128Mi
- Liveness http-get :8000/health · Readiness http-get :8000/ready

### ปัญหาที่ 1 · พิมพ์ชื่อ Image ผิด

```powershell
kubectl set image deployment/sales-api sales-api=sales-api:9.9.9 -n innolab
kubectl get pods -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- Pod ใหม่ STATUS = ImagePullBackOff
- Pod เก่า 3 ตัวยัง Running อยู่ ระบบจึงไม่ล่ม

### ปัญหาที่ 1 · ดูสาเหตุด้วย describe

```powershell
kubectl describe pod <ชื่อ pod ที่มีปัญหา> -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- Events: Failed to pull image "sales-api:9.9.9"
- pull access denied, repository does not exist

### ปัญหาที่ 1 · แก้ด้วย rollout undo

```powershell
kubectl rollout undo deployment/sales-api -n innolab
kubectl rollout status deployment/sales-api -n innolab --timeout=120s
kubectl get pods -n innolab -l app=sales-api
```

**ผลลัพธ์ที่ควรเห็น**

- successfully rolled out
- Pod ที่มีปัญหาหายไป เหลือ 3 ตัว Running

### ปัญหาที่ 2 · แอปพังทันทีที่เริ่ม

```powershell
kubectl run crash-demo -n innolab --image=sales-api:1.0.0 --restart=Always -- `
  python -c "import sys; print('ERROR: DB_HOST is not set'); sys.exit(1)"
kubectl get pod crash-demo -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- STATUS Error / CrashLoopBackOff
- RESTARTS เพิ่มขึ้นเรื่อย ๆ

จำลองแอปที่ขาดค่าตั้งแล้วปิดตัวเอง (exit code 1)

### ปัญหาที่ 2 · อ่าน logs หาสาเหตุ

```powershell
kubectl logs crash-demo -n innolab
kubectl describe pod crash-demo -n innolab | Select-String 'State:|Reason:|Exit Code:|Restart Count:'
kubectl delete pod crash-demo -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- ERROR: DB_HOST is not set
- Reason: Error · Exit Code: 1 · Restart Count เพิ่มขึ้น

### ปัญหาที่ 3 · Running แต่ไม่ READY

```powershell
kubectl apply -f k8s/30-bad-ready.yaml
kubectl get pods -n innolab -l app=sales-api-bad
```

**ผลลัพธ์ที่ควรเห็น**

- READY 0/1 · STATUS Running
- ไฟล์นี้ตั้ง DB_PASSWORD ผิดโดยตั้งใจ

### ปัญหาที่ 3 · Readiness probe ไม่ผ่าน

```powershell
kubectl describe pod -n innolab -l app=sales-api-bad
kubectl logs deploy/sales-api-bad -n innolab --tail 4
kubectl delete -f k8s/30-bad-ready.yaml
```

**ผลลัพธ์ที่ควรเห็น**

- Warning Unhealthy: Readiness probe failed: HTTP probe failed with statuscode: 503
- logs: "GET /ready HTTP/1.1" 503 Service Unavailable

### สรุปอาการและที่ต้องดู

| อาการ (STATUS) | แปลว่า | ดูที่ |
|---|---|---|
| Pending | ยังหาที่วางไม่ได้ (ทรัพยากรไม่พอ) | describe → Events |
| ImagePullBackOff | ดึง Image ไม่ได้ (ชื่อ/tag/สิทธิ์ Registry) | describe → Events |
| CrashLoopBackOff | แอปเริ่มแล้วพังซ้ำ ๆ | logs (และ logs --previous) |
| Running แต่ 0/1 | Readiness ไม่ผ่าน ยังไม่รับงาน | describe + logs ของแอป |
| OOMKilled | ใช้ Memory เกิน limit | describe → Last State |

### Lab 6 (30 นาที)

1. สร้าง ConfigMap และ Secret ของแอป แล้วลอง decode รหัสผ่านดู
2. ขึ้น MySQL แล้ว apply Deployment ชุดเต็ม
3. เรียก /sales และ /ready ผ่าน localhost:30080
4. ทำให้พังทีละแบบ: Image ผิด, แอป crash, รหัสผ่าน DB ผิด
5. หาสาเหตุด้วย describe / logs แล้วแก้กลับ


## Module 7 · เชื่อมกับระบบภายนอก

เรียก Payment Gateway นอก Cluster และเปิดให้ผู้ใช้เข้ามาด้วย Gateway API

### Demo 1 · เปิด Payment Gateway นอก Cluster

```powershell
docker run -d --name payment-gw --network kind -e API_KEY=demo-key-123 mock-payment:1.0.0
docker ps --filter name=payment-gw --format 'table {{.Names}}\t{{.Image}}\t{{.Status}}'
```

**ผลลัพธ์ที่ควรเห็น**

- payment-gw  mock-payment:1.0.0  Up

### Demo 2 · DNS: แปลงชื่อเป็นที่อยู่

```powershell
kubectl exec deploy/sales-api -n innolab -- python -c "import socket; print('payment-gw ->', socket.gethostbyname('payment-gw'))"
kubectl exec deploy/sales-api -n innolab -- python -c "import socket; print('mysql ->', socket.gethostbyname('mysql'))"
```

**ผลลัพธ์ที่ควรเห็น**

- payment-gw -> 172.18.0.x (อยู่นอก Cluster)
- mysql -> 10.96.x.x (Service ใน Cluster)

### Demo 3 · ชำระเงินสำเร็จ

```powershell
Invoke-RestMethod http://localhost:30080/sales/1/pay -Method Post | ConvertTo-Json
```

**ผลลัพธ์ที่ควรเห็น**

- sale_id 1 · amount 3000.0
- status approved · transaction_id TX-xxxxxxxx

### ปัญหาที่ 1 · สะกดชื่อปลายทางผิด

```powershell
kubectl patch configmap app-config -n innolab -p '{\"data\":{\"PAYMENT_URL\":\"http://paymnt-gw:8080\"}}'
kubectl rollout restart deployment/sales-api -n innolab
Invoke-RestMethod http://localhost:30080/sales/2/pay -Method Post
```

> ในสไลด์ไม่มี `\` หน้าเครื่องหมาย `"` แต่ Windows PowerShell 5.1 ต้องใส่ ถ้าใช้ PowerShell 7.3 ขึ้นไปให้เอา `\` ออก

**ผลลัพธ์ที่ควรเห็น**

- (502) Bad Gateway
- cannot reach payment: [Errno -3] Temporary failure in name resolution

ConfigMap เปลี่ยนแล้วต้อง restart Pod แอปถึงจะอ่านค่าใหม่ (ค่าแบบ env อ่านตอนเริ่มเท่านั้น)

### ปัญหาที่ 1 · แก้ชื่อให้ถูก

```powershell
kubectl patch configmap app-config -n innolab -p '{\"data\":{\"PAYMENT_URL\":\"http://payment-gw:8080\"}}'
kubectl rollout restart deployment/sales-api -n innolab
Invoke-RestMethod http://localhost:30080/sales/2/pay -Method Post
```

> ในสไลด์ไม่มี `\` หน้าเครื่องหมาย `"` แต่ Windows PowerShell 5.1 ต้องใส่ ถ้าใช้ PowerShell 7.3 ขึ้นไปให้เอา `\` ออก

**ผลลัพธ์ที่ควรเห็น**

- status approved · amount 12900.0

### ปัญหาที่ 2 · API Key หายจาก Secret

```powershell
kubectl patch secret app-secret -n innolab --type=json -p '[{\"op\":\"remove\",\"path\":\"/data/PAYMENT_API_KEY\"}]'
kubectl rollout restart deployment/sales-api -n innolab
Invoke-RestMethod http://localhost:30080/sales/3/pay -Method Post
```

> ในสไลด์ไม่มี `\` หน้าเครื่องหมาย `"` แต่ Windows PowerShell 5.1 ต้องใส่ ถ้าใช้ PowerShell 7.3 ขึ้นไปให้เอา `\` ออก

**ผลลัพธ์ที่ควรเห็น**

- (502) Bad Gateway
- payment error 401: invalid api key

### ปัญหาที่ 2 · ตรวจว่าค่าโหลดเข้า Pod ไหม

```powershell
kubectl exec deploy/sales-api -n innolab -- env | Select-String PAYMENT
kubectl get secret app-secret -n innolab -o jsonpath='{.data}'
```

**ผลลัพธ์ที่ควรเห็น**

- มีแค่ PAYMENT_TIMEOUT และ PAYMENT_URL ไม่มี PAYMENT_API_KEY
- Secret เหลือแค่ DB_PASSWORD และ DB_ROOT_PASSWORD

### ปัญหาที่ 2 · ใส่ Secret กลับ

```powershell
kubectl create secret generic app-secret -n innolab --from-literal=DB_PASSWORD=salespass-lab --from-literal=DB_ROOT_PASSWORD=rootpass-lab --from-literal=PAYMENT_API_KEY=demo-key-123 --dry-run=client -o yaml | kubectl apply -f -
kubectl rollout restart deployment/sales-api -n innolab
Invoke-RestMethod http://localhost:30080/sales/3/pay -Method Post
```

**ผลลัพธ์ที่ควรเห็น**

- secret/app-secret configured
- status approved · amount 1200.0

`--dry-run=client -o yaml | kubectl apply -f -` = สร้าง YAML แล้ว apply ทับของเดิม ใช้แก้ Secret ที่มีอยู่แล้วได้

### ปัญหาที่ 3 · ปลายทางตอบช้า

```powershell
docker rm -f payment-gw   # ลบตัวเดิมก่อน ไม่อย่างนั้นชื่อจะซ้ำ
docker run -d --name payment-gw --network kind -e API_KEY=demo-key-123 -e DELAY_SECONDS=5 mock-payment:1.0.0
Measure-Command { Invoke-RestMethod http://localhost:30080/sales/4/pay -Method Post }
```

**ผลลัพธ์ที่ควรเห็น**

- {"detail":"payment timeout after 3.0s"} (HTTP 504)
- ใช้เวลารวมประมาณ 5 วินาที

Payment ใช้เวลา 5 วินาที แต่แอปตั้ง PAYMENT_TIMEOUT = 3 จึงยกเลิกและตอบ error ชัดเจน ดีกว่ารอไปเรื่อย ๆ

### ปัญหาที่ 3 · ปลายทางกลับมาปกติ

```powershell
docker rm -f payment-gw   # ลบตัวเดิมก่อน ไม่อย่างนั้นชื่อจะซ้ำ
docker run -d --name payment-gw --network kind -e API_KEY=demo-key-123 mock-payment:1.0.0
Invoke-RestMethod http://localhost:30080/sales/4/pay -Method Post
```

**ผลลัพธ์ที่ควรเห็น**

- sale_id 4 · amount 13500.0 · status approved

### Checklist เรียกระบบภายนอกจาก Kubernetes

| เช็ก | ถามว่า | คำสั่งช่วย |
|---|---|---|
| DNS | แปลงชื่อปลายทางได้ไหม | nslookup / python socket ใน Pod |
| Port | ประตูปลายทางเปิดไหม (443, 8080) | curl / Test-NetConnection |
| Firewall / Proxy | องค์กรอนุญาตให้ออกไหม | ถามทีม Network |
| Source IP | ปลายทาง whitelist IP ขาออกของเราหรือยัง | ดู NAT / Egress IP ของ Cluster |
| Config + Secret | URL และ Key ถูกและโหลดเข้า Pod แล้ว | kubectl exec ... env |
| Timeout | ตั้งเวลารอและ retry อย่างมีขอบเขต | ค่า PAYMENT_TIMEOUT |

### Demo 4 · ติดตั้ง Envoy Gateway

```powershell
helm install eg oci://docker.io/envoyproxy/gateway-helm --version v1.10.1 -n envoy-gateway-system --create-namespace
kubectl wait --timeout=5m -n envoy-gateway-system deployment/envoy-gateway --for=condition=Available
```

**ผลลัพธ์ที่ควรเห็น**

- STATUS: deployed · REVISION 1
- deployment.apps/envoy-gateway condition met

### GatewayClass, Gateway, HTTPRoute

ไฟล์: [`k8s/40-gateway.yaml`](k8s/40-gateway.yaml) (สไลด์แสดงบางส่วน ไฟล์จริงเป็นฉบับเต็ม)

```yaml
kind: GatewayClass
metadata: {name: eg}
spec: {controllerName: gateway.envoyproxy.io/gatewayclass-controller}
---
kind: Gateway
metadata: {name: web-gateway, namespace: innolab}
spec:
  gatewayClassName: eg
  listeners: [{name: http, protocol: HTTP, port: 80}]
---
kind: HTTPRoute
metadata: {name: sales-route, namespace: innolab}
spec:
  parentRefs: [{name: web-gateway}]
  hostnames: [sales.innolab.local]
  rules: [{backendRefs: [{name: sales-api, port: 80}]}]
```

### Demo 5 · สร้าง Gateway และ Route

```powershell
kubectl apply -f k8s/40-gateway.yaml
kubectl get gatewayclass,gateway,httproute -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- gatewayclass eg ACCEPTED True
- httproute sales-route HOSTNAMES ["sales.innolab.local"]

บน kind ไม่มี Load Balancer ของ Cloud จึงไม่มี ADDRESS ให้ Gateway เราจะใช้ port-forward แทน

### Demo 6 · Service ของ Gateway

```powershell
kubectl get service -n envoy-gateway-system
```

**ผลลัพธ์ที่ควรเห็น**

- envoy-innolab-web-gateway-xxxx  LoadBalancer  EXTERNAL-IP <pending>

บน Cloud (AKS/EKS/GKE) ช่อง EXTERNAL-IP จะได้ IP จริงให้ผู้ใช้เข้าได้ทันที

### Demo 7 · เรียกผ่าน Gateway

```powershell
kubectl port-forward -n envoy-gateway-system svc/<ชื่อ service ของ gateway> 8888:80
Invoke-RestMethod http://localhost:8888/ -Headers @{Host='sales.innolab.local'}
Invoke-RestMethod http://localhost:8888/sales -Headers @{Host='sales.innolab.local'} | Format-Table id,product,paid
```

> หาชื่อ service ได้จาก Demo 6 คำสั่ง port-forward จะค้างอยู่ ให้เปิด PowerShell อีกหน้าต่างเพื่อรันบรรทัดถัดไป

**ผลลัพธ์ที่ควรเห็น**

- app sales-api · version 2.0.0
- รายการขายที่ชำระแล้ว paid = 1

### Lab 7 (30 นาที)

1. รัน payment-gw นอก Cluster แล้วชำระเงินรายการที่ 1
2. แก้ PAYMENT_URL ให้ผิด → ดู error → แก้กลับ
3. ลบ PAYMENT_API_KEY ออกจาก Secret → ดู error → ใส่กลับ
4. รัน payment-gw แบบ DELAY_SECONDS=5 → ดู timeout → แก้กลับ
5. ติดตั้ง Envoy Gateway แล้วเรียกผ่าน Host sales.innolab.local


## Module 8 · Workshop ขึ้นระบบทั้งชุด

ประกอบทุกชิ้นใน namespace innolab และเทียบ On-prem กับ Cloud

### ระบบที่เราขึ้นทั้งหมดวันนี้

```powershell
kubectl get all -n innolab
```

**ผลลัพธ์ที่ควรเห็น**

- pod: mysql 1 + sales-api 3 Running
- service: mysql (ClusterIP) และ sales-api (NodePort 30080)
- ReplicaSet เก่าหลายตัว = ประวัติการอัปเดต

### ไฟล์ YAML ต้นแบบที่ได้กลับไป

```powershell
Get-ChildItem k8s -Name
```

**ผลลัพธ์ที่ควรเห็น**

- 00-namespace · 01-deployment-v1 · 02-service · 10-mysql
- 11-configmap · 20-deployment-full · 30-bad-ready · 40-gateway

### Workshop (40 นาที) · ตอนที่ 1: ฐานระบบ

ทำเป็นคู่ คนหนึ่งพิมพ์ อีกคนตรวจตาม Checklist

1. ลบ namespace innolab ทิ้ง (`kubectl delete namespace innolab`)
2. apply Namespace → ConfigMap → สร้าง Secret ด้วยคำสั่ง
3. สร้าง configmap mysql-init แล้ว apply MySQL รอจน Ready

### Workshop (40 นาที) · ตอนที่ 2: แอปและทางเข้า

1. apply Deployment ชุดเต็ม และ Service
2. เปิด payment-gw แล้วทดสอบบันทึกยอดขายและชำระเงิน
3. apply Gateway แล้วเรียกผ่าน Host sales.innolab.local

### ตัวอย่าง CronJob สรุปยอดทุกเที่ยงคืน

ไฟล์: [`examples/cronjob.yaml`](examples/cronjob.yaml)

```yaml
apiVersion: batch/v1
kind: CronJob
metadata: {name: daily-report, namespace: innolab}
spec:
  schedule: "0 0 * * *"        # ทุกวัน 00:00
  jobTemplate:
    spec:
      template:
        spec:
          restartPolicy: OnFailure
          containers:
            - name: report
              image: curlimages/curl:8.11.1
              args: ["http://sales-api/reports/daily"]
```

## ล้างของหลังเรียน

ส่วนนี้ไม่มีในสไลด์ ใช้เมื่อต้องการลบทุกอย่างของแลบ

```powershell
docker rm -f payment-gw
kind delete cluster --name innolab
```
