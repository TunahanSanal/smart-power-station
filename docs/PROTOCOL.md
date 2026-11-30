# SPS v1 haberleşme protokolü

Bu uygulama `PYTHON_AGENT_SPECIFICATION_Rev1_1.md` Bölüm 5 sözleşmesini uygular. Firmware ekibinin onayı ve USB CDC entegrasyon testi bekleniyor.

## Çerçeve ve oturum

ASCII, LF (`\n`), cevapta ve simülatör isteklerinde CRLF kabul edilir. LF dahil üst sınır 128 byte. PC `seq,COMMAND[,arg]\n` gönderir. Cihazın cevabı `seq,OK[,payload]\n` veya `seq,ERR,CODE\n` biçimindedir. STM32 kendiliğinden veri göndermez. `seq` 1-65535 aralığında ilerler ve sonra 1'e döner. Başarılı veya reddedilmiş her yeni mantıksal istek sıra numarasını tüketir. Retry aynı paketi ve aynı sıra numarasını kullanır. Eşleşmeyen sıra veya yinelenen cevap olay günlüğüne yazılır. Çerçeveleyici taşan satırı bir sonraki LF'ye kadar atar. Eksik/fazla alan, geçersiz ASCII, sayı, durum veya aralıklar reddedilir.

Native USB CDC seri ayarları nominal 115200, 8N1, akış kontrolü kapalıdır. PC açılışta DTR/RTS'yi False ister ve input/output tamponlarını sıfırlar. Sürücü ve firmware'in fiziksel davranışı ölçülmelidir.

| İstek | Argüman | Başarılı cevap ve davranış |
|---|---|---|
| HELLO | - | `seq,OK,SPS,1`. Yeni oturumda çıkışlar sıfır ve kontrol disarmed. Simülatör mevcut fault latch bitlerini korur. |
| GET | - | Aşağıdaki 12 alanı atomik döndürür. |
| ARM | - | `seq,OK`. Geçerli sensör, remote, bırakılmış stop ve temiz hata durumu gerekir. |
| START | - | `seq,OK`. ARMED → RUNNING, iki duty sıfır. |
| SET_LOAD | 0-1000 | `seq,OK`. RUNNING yük duty, permille. |
| SET_REF | 0-1000 | `seq,OK`. RUNNING referans duty, permille. |
| STOP | - | `seq,OK`. Çıkışlar sıfır, latch korunur, idempotent. |
| CLEAR | - | `seq,OK`. Koşullar sağlanırsa FAULT/ESTOP latch temizlenir ve DISARMED olur. |
| RESET_E | - | `seq,OK`. Yalnız DISARMED durumunda enerji sayacı sıfırlanır. |

`GET` payload sırası

| Alan | Tür, birim ve aralık |
|---|---|
| tick_ms | uint32, cihaz uptime ve wrap |
| bus_mV | uint32, INA219 VIN− bus mV |
| avg_mA | int32, işaretli ortalama mA |
| downstream_mW | int32, işaretli yaklaşık giriş gücü mW |
| energy_mJ | int64, cihazın birikimli enerji hesabı mJ |
| ref_mV | uint32, RC referans geri okuması mV |
| limit_mA | 0-250, fiziksel pot limiti mA |
| load_permille | 0-1000, uygulanmış yük duty |
| ref_permille | 0-1000, uygulanmış referans duty |
| state | BOOT, DISARMED, ARMED, RUNNING, FAULT veya ESTOP |
| fault_bits | uint32 ondalık maske |
| valid | 0 veya 1, ölçüm snapshot'ı geçerliliği |

```text
5,GET
5,OK,12345,4989,113,564,5680,1650,250,500,500,RUNNING,0,1
6,SET_LOAD,1001
6,ERR,RANGE
```

Hata kodları BAD_FORMAT, UNKNOWN_CMD, RANGE, BAD_STATE, FAULT_ACTIVE, ESTOP_ACTIVE, SENSOR_INVALID, LOCAL_MODE, UNSUPPORTED, BUSY ve SEQ_CONFLICT. Uygulama tanımadığı büyük harfli kodları da görünür kılar. Fault maskesi 1 fiziksel stop, 2 watchdog, 4 ortalama akım aşımı, 8 sensör stale/I²C, 16 RX overflow bitlerini tanır. Bilinmeyen bitler maskede ve arayüzde korunur.

## Master davranışı

- Oturum boyunca tek komut bekler. GET hedefi 10 Hz, normal komutlar GET önünde, STOP her ikisinin önündedir. 300 ms sonra aynı seq ile en çok bir retry yapılır. STOP beklerken süresi dolan önceki işlem tekrar edilmez.
- ACK geldiğinde duruma bağlı komutlar GET ile teyit edilir. STOP ACK kaybında sonuç belirsiz görünür, kontrol kilitlenir ve fiziksel stop talimatı çıkar. Benzer şekilde timeout ve malformed cevaplar kontrolü DEGRADED durumuna alır. Yazılım çıkış güvenliği garantisi sağlamaz.
- 500 ms boyunca geçerli GET yoksa stale uyarısı, 1 s'de ölçüme bağlı kontrol kilidi ve best-effort STOP uygulanır. Fiziksel stop ve watchdog firmware sorumluluğundadır. Bağlantı kaybı ve kapanışta STOP mümkün olduğunca denenir, port kapatılır.
- Uptime geri gittiğinde modüler farkın host monotonic süreyle tutarlılığı değerlendirilir. Olağan wrap oturumu korur. Reboot şüphesi HELLO, yeni oturum kimliği, grafik temizliği ve yeniden ARM gerektirir.
- GUI, fiziksel mod anahtarının konumunu tahmin etmez. LOCAL_MODE yanıtını gösterir. Güç ve enerji görünürlük bayrakları GET alanlarını ve CSV şemasını korur.

Simülatör, en son geçerli isteğin tam tel verisini ve yanıtını saklar. Aynı sıradaki eş istek cached yanıtı alır, farklı istek SEQ_CONFLICT alır. Tek outstanding akışında yalnız son istek retry olabilir. Hat üzerindeki duplicate cache süresi, bağlantı yenilemesinde HELLO davranışı ve firmware uygulaması fiziksel entegrasyonda karşılaştırılacaktır.
