# Smart Power Station — Codex geliştirme şartnamesi
**Revizyon:** 1.1 — önerilen ortak protokol sözleşmesi  
**Kurum:** Eskişehir Osmangazi Üniversitesi, Mühendislik-Mimarlık Fakültesi  
**Hedef:** STM32F411CEU6 Black Pill ile çalışan güvenilir Python masaüstü Master uygulaması.

## 1. Codex'e görev
Bu belgeyi uygulama sözleşmesi olarak kullan. Sadece taslak, ekran görüntüsü veya örnek kod üretme: çalıştırılabilir kaynak kodu, bağımlılıkları, testleri ve kullanım dokümantasyonunu oluştur. Önce mevcut repoyu incele; kullanıcı dosyalarını silme, ilgisiz değişiklik yapma. Boş repo ise aşağıdaki yapıyı kur. Kararları ve varsayımları kaydet. Testleri gerçekten çalıştır, sonuçlarını ve çalıştırılamayan testleri raporla. Donanım erişimin yoksa gerçek donanım doğrulaması yaptığını iddia etme. Firmware bu görevin dışında; protokol değişikliği gerekiyorsa öneri sun, tek taraflı değiştirme.

## 2. Proje bağlamı ve kapsam
Üniversite gömülü sistemler dönem projesi: PC kontrollü Master–Slave veri toplama ve yük kontrol istasyonu. PC Master her işlemi başlatır, STM32 Slave yalnızca isteğe cevap verir. Native USB CDC kullanılır, USB-TTL gerekmez. STM32 firmware ayrı geliştirilecektir. Donanım tasarımında INA219 I2C akım/gerilim sensörü, SSD1306 OLED, ADC potansiyometre ve RC referans geri okuması, PWM ile dirençli yük, GPIO LED ve butonlar vardır. Bunlar mevcut tasarım kararlarıdır; fiziksel doğrulama ve örnek senaryodaki ADC ölçümü/röle yerine INA219/MOSFET kullanımı için öğretim üyesi teyidi beklenmektedir.

| İşlev | STM32 pini |
|---|---|
| USB CDC | PA11/PA12 |
| I2C1 | PB6/PB7 |
| ADC pot / referans | PA0/PA1 |
| PWM yük / referans | PA6/PA7 |
| Stop / mod | PB0/PB1 |
| Yeşil / kırmızı LED | PB12/PB13 |

Harici yük 5 V, 22 ohm, nominal tam yük yaklaşık 227 mA. Pot akım limiti 0–250 mA. Referans PWM 0–3.3 V nominal RC çıkışı; yük regülatörü değildir. GUI gerçek ölçümü tahmini değerle değiştirmemeli. Enerji J özelliği opsiyonel; güç W grafiği örnek senaryoda istenmektedir, varsayılan açık kalmalı, ancak ekip/hoca kararıyla kapatılabilir. Gerilim, akım, referans, limit, yük kontrolü ve güvenlik altyapısı korunmalı. Bu belge özgün şartnamenin yerine geçmez.

## 3. Teknoloji ve teslimat
Python 3.12, PyQt6, pyserial, matplotlib (QtAgg), pytest; pytest-qt geliştirme bağımlılığı. Windows 10/11 öncelikli, mümkünse Linux uyumlu. Tkinter/web/Electron'a geçme. İnternet, hesap, ücretli servis, telemetry analytics gerektirme. Paket sürümlerini test edilen sürümlere sabitle; lisansları README'de belirt (PyQt6 GPL/ticari lisans koşulları dahil). PyInstaller ile Windows paketi isteğe bağlı, kaynak çalıştırma zorunlu. Windows EXE ancak Windows ortamında üretilip test edildiyse doğrulanmış sayılır.

```text
README.md
baslat.bat              # Windows tek tikla baslatma (zorunlu)
pyproject.toml
requirements.txt
requirements-dev.txt
assets/                  # Kullanıcının vereceği logo
src/powerstation/
  __main__.py
  config.py
  models.py
  protocol.py
  transport.py
  serial_transport.py
  simulator.py
  controller.py
  logging_csv.py
  ui/                    # pencere, bileşenler, grafikler, tema
 tests/                  # birim ve entegrasyon testleri (repo kökünde)
docs/PROTOCOL.md
docs/TEST_REPORT.md
docs/HARDWARE_INTEGRATION.md
```
README: Windows PowerShell kurulum komutları, venv, pip, başlatma, test, logo yerleştirme, gerçek cihaz bağlama, sorun giderme. `python -m powerstation` çalışmalı (editable install sonrası). Gizli anahtar, mutlak yerel yol, hardcoded COM port kullanma.

### 3.1 Windows tek tıkla başlatma (zorunlu)
Repo kökünde `baslat.bat` oluştur. Kullanıcı Windows Explorer üzerinden çift tıklayarak GUI'yi açabilmeli; terminal, IDE, run dev, elle venv aktivasyonu veya komut girişi gerekmemeli.
- `cd /d "%~dp0"` ile çalışma dizinini sabitle; boşluk ve Türkçe karakter içeren yolları destekle, tüm yolları tırnakla.
- İlk açılışta Python 3.12 uyumlu yorumlayıcıyı kontrol et (`py -3.12` veya doğrulanmış alternatif). Python yoksa anlaşılır kurulum yönlendirmesi ver; sessizce sistem yazılımı indirme veya yönetici yetkisi isteme.
- `.venv` yoksa oluştur. Bağımlılıkları sabitlenmiş requirements.txt üzerinden kur, projeyi editable olarak yükle (`--no-deps` ile, bağımlılıklar önceden kurulduktan sonra). Başarısız kurulumda GUI başlatma; hata kodu, log ve görünür mesaj ver. Kurulum başarı işaretini yalnız tüm adımlar başarılıysa yaz.
- Sonraki açılışlarda mevcut ortamı kullan; her açılışta pip install, güncelleme veya ağ erişimi yapma. Bağımlılık dosyaları değişirse ya da ortam bozulursa açık bir onarım/kurulum yolu sağla; otomatik güncelleme yapma.
- `.venv\Scripts\python.exe -m powerstation` veya eşdeğer doğrulanmış başlatma yöntemi kullan. Başlatıcı GUI açıldıktan sonra gereksiz konsol penceresi bırakmamalı; bunun için pythonw veya uygun Windows launcher kullanılabilir, ancak başlangıç istisnaları mutlaka dosyaya kaydedilmeli ve kullanıcıya gösterilmeli. Hata halinde pencere hemen kapanmamalı.
- `logs/` altında başlatma ve uygulama hata logları oluştur; loglar sınırlı boyutta tutulmalı. Normal kapanışta worker ve seri port temiz kapatılmalı. Çift tıklama hiçbir koşulda otomatik ARM/START veya fiziksel yük etkinleştirme yapmamalı. Varsayılan açılış bağlantısız güvenli durum; kullanıcı simülasyonu seçebilmeli.
- README içinde ilk açılışın internet ve kurulu Python gerektirebileceğini, sonraki açılışların çevrimdışı çalışacağını, tek tık kullanımını ve ortam onarımını açıkla. Python kurulumu gerektirmeyen EXE isteğe bağlıdır; BAT zorunluluğunu kaldırmaz.
- Windows erişimi yoksa BAT dosyasını yine oluştur ve statik incele; gerçek Explorer çift tıklama testini NOT RUN olarak raporla, başarılı olduğunu iddia etme.

## 4. Görsel tasarım
Kurumsal, modern, ölçüm cihazı niteliğinde, abartısız ve yüksek okunabilirlik. Kullanıcı ESOGÜ Mühendislik-Mimarlık Fakültesi logosunu sağlayacak; gerçek dosyayı assets altından yükle, oranını ve renklerini koru, yeniden çizme, kırpma, filigran yapma. Logo yoksa nötr metin yer tutucu; uygulama çökmemeli. SVG/PNG desteği; dış ağdan logo çekme. Başlık: Smart Power Station; alt başlık: Eskişehir Osmangazi Üniversitesi • Mühendislik-Mimarlık Fakültesi. Kurumsal onay izlenimi yaratma; öğrenci projesi olduğunu belirt.

Koyu tema: örnek arka plan #101722, yüzey #192332, metin #E8EEF5, vurgu #38BDF8; kırmızı yalnız hata/stop, yeşil yalnız doğrulanmış çalışma. Logo kontrastı gerekiyorsa nötr açık yüzey kullan. 8 px aralık sistemi, tutarlı tipografi, sayısal değerlerde tabular görünüm, erişilebilir kontrast, klavye navigasyonu ve görünür focus. Türkçe varsayılan, teknik durum adları İngilizce kalabilir; UTF-8. 1280×720 hedef, 1024×600'de kaydırılabilir ve taşmayan düzen, yüksek DPI. Gereksiz animasyon, dekoratif grafik ve sahte ölçüm yok.

Ekran düzeni:
- Üst: logo, başlık, mod (SIMÜLASYON / GERÇEK), bağlantı durumu, COM seçimi, yenile, bağlan/ayır.
- Ölçüm kartları: gerilim V, ortalama akım mA, güç W (varsayılan açık), enerji J (opsiyonel, varsayılan kapalı), referans V, fiziksel limit mA. Geçersiz/eski veri `—` ve açıklama, sıfırmış gibi gösterme.
- Orta: zaman eksenli canlı grafik; akım ve gerilim ayrı ölçek/sekme; güç ayrı grafik. Birimler, legend, zaman penceresi (10/30/60 s), duraklatma yalnız görselleştirmeyi durdurur, polling sürer.
- Kontrol: yük PWM ve referans PWM ayrı slider + sayısal giriş (0–100%, 0.1% adım), açık Apply düğmesi; istenen ve cihazdan doğrulanan değer ayrı. ARM, START, STOP, CLEAR, isteğe bağlı RESET_E. STOP belirgin ve erişilebilir. Fiziksel pot limiti salt okunur; GUI'de gerçek cihaz limitini değiştirme.
- Alt: olay günlüğü, hata kodu ve açıklaması, son geçerli veri yaşı, CSV kayıt durumu, uygulama/protokol sürümü. Simülasyon arıza paneli yalnız simülasyonda görünür.
- Gerçek ve simülasyon verileri renk dışında açık metinle de ayrılır. Mod değişimi bağlantıyı kapatır, grafikleri temizler ve yeniden ARM gerektirir.

## 5. Ortak protokol v1 — firmware ile birlikte sabitlenecek sözleşme
Bu bölüm önceki tasarımın somutlaştırılmış önerisidir. Codex bunu uygulamalı; firmware geliştiricisi aynı sözleşmeyi onaylamadan fiziksel entegrasyon tamamlanmış sayılmaz.

ASCII, LF (`\n`) sonlandırma, CRLF kabul edilebilir. UTF-8 Türkçe metin wire formatında yok. Her satır LF dahil en fazla 128 byte. İstek `seq,COMMAND[,arg]\n`; cevap `seq,OK[,payload]\n` veya `seq,ERR,CODE\n`. Seq 1..65535 decimal, 0 kullanılmaz, bir bağlantıda tek outstanding istek, sıra taşınca 1. Arg integer decimal, nokta/virgül ondalık yok. Komutlar büyük harf. Boş alan, fazla alan, negatif değer, bilinmeyen komut reddedilir. STM32 kendiliğinden telemetri göndermez. USB CDC baud nominal 115200, 8N1; fiziksel UART hızı değildir. DTR/RTS davranışı donanımda test edilmeli.

| Komut | Arg | OK payload | Anlam |
|---|---|---|---|
| HELLO | yok | SPS,1 | Protokol tanıma; yeni oturum disarmed |
| GET | yok | aşağıdaki 12 alan | Atomik telemetri |
| ARM | yok | yok | Geçerli sensör, stop bırakılmış, remote, hata yok koşullarında hazırla |
| START | yok | yok | ARMED → RUNNING, başlangıç duty sıfır |
| SET_LOAD | 0..1000 | yok | RUNNING durumunda yük permille |
| SET_REF | 0..1000 | yok | RUNNING durumunda referans permille |
| STOP | yok | yok | Çıkışları sıfırla, hata latch'ini silme |
| CLEAR | yok | yok | Koşullar uygunsa latch temizle, DISARMED |
| RESET_E | yok | yok | Enerji sayacı sıfırla; yalnız DISARMED |

GET payload sırası sabit (12 alan):
`tick_ms,bus_mV,avg_mA,downstream_mW,energy_mJ,ref_mV,limit_mA,load_permille,ref_permille,state,fault_bits,valid`

| Alan | Tür / anlam |
|---|---|
| tick_ms | uint32 cihaz uptime, wrap destekle |
| bus_mV | uint32 INA219 VIN− bus gerilimi |
| avg_mA | int32 ortalama akım, negatif değer gizlenmez |
| downstream_mW | int32 yaklaşık downstream giriş gücü |
| energy_mJ | int64 birikimli enerji, cihazın hesabı |
| ref_mV | uint32 ölçülen RC referansı |
| limit_mA | 0..250 fiziksel pot limiti |
| load_permille / ref_permille | 0..1000 cihaz uygulanan duty |
| state | BOOT, DISARMED, ARMED, RUNNING, FAULT, ESTOP |
| fault_bits | uint32 decimal bitmask |
| valid | 0 veya 1; ölçüm geçerliliği |

Örnekler (satırların sonuna LF eklenir):
```text
1,HELLO
1,OK,SPS,1
2,ARM
2,OK
3,START
3,OK
4,SET_LOAD,500
4,OK
5,GET
5,OK,12345,4989,113,564,5680,1650,250,500,500,RUNNING,0,1
6,SET_LOAD,1001
6,ERR,RANGE
7,STOP
7,OK
```
Güç/enerji UI'da kapalı olsa da v1 GET alanları korunur. Firmware hesaplamayı tamamen kaldırırsa protokol sürümü/alan geçerliliği ayrıca anlaşılmalıdır; 0 değerini mevcut olmayan ölçüm diye sessizce kullanma. v1 `valid` tüm ölçüm snapshot'ına uygulanır. Mod bilgisi v1 telemetride ayrı alan değildir; GUI mod butonunun fiziksel konumunu bildiğini iddia etmez. ARM/START reddi ile cihaz otoritesi korunur. Mod telemetrisi gerekiyorsa ortak revizyon yapılır.

Önerilen ERR kodları: BAD_FORMAT, UNKNOWN_CMD, RANGE, BAD_STATE, FAULT_ACTIVE, ESTOP_ACTIVE, SENSOR_INVALID, LOCAL_MODE, UNSUPPORTED, BUSY, SEQ_CONFLICT. Bilinmeyen hata kodunu da göster, çökmemeli. Cevap eşleşmeyen seq ile geldiyse logla ve beklenen cevabı değiştirme. Aynı seq ve aynı payload ile tekrar edilen istekte firmware önceki cevabı döndürmeli (yan etkiler tekrarlanmaz); aynı seq farklı payload SEQ_CONFLICT. Firmware duplicate cache davranışı entegrasyon testinde doğrulanmalı. HELLO yeni oturum başlatır; HELLO retry aynı isteğin tekrarını temsil eder. STOP her durumda güvenli ve idempotent olmalı.

## 6. Haberleşme ve eşzamanlılık
Transport soyutlaması: open/close/write/read veya eşdeğer açık sözleşme; SerialTransport ve SimulatorTransport aynı parser/controller yolunu kullanmalı. QThread veya worker thread seri I/O sahibi; GUI thread bloklanmaz. Qt signal ile immutable snapshot aktar. Port listesi `serial.tools.list_ports`; kullanıcı seçimi, otomatik ilk porta bağlanma yok. Port açılışında eski buffer temizle, HELLO doğrula, GET ile durumu doğrula. Sürüm uyuşmazlığında kontrol kapalı. Reconnect otomatik ARM/START veya eski komut replay yapmaz.

GET hedefi 10 Hz, monotonic zaman; tek outstanding, yığılma yok. Cevap timeout 300 ms, aynı seq ile en fazla bir retry; ardından bağlantı/komut durumu belirsiz olarak işaretlenir. Normal kontrol komutları GET'ten öncelikli, STOP en yüksek öncelik; STOP tıklanınca bekleyen normal komutları sil, mevcut isteğin en geç ilk timeout'unda retry yapmadan STOP gönder (tek outstanding kuralını koru). Cevap kaybında STOP başarısını varsayma; best-effort STOP ve firmware watchdog'a güven, kullanıcıya fiziksel stop kullanmasını bildir. Disconnect/pencere kapanışı için sınırlı süreli best-effort STOP, sonra portu kapat; GUI sonsuza kadar beklemez. STOP gecikmesinin gerçek donanımda ölçülmesi gerekir. PC tarafı acil stop garantisi değildir.

Parçalı ve birleşik satırları işle; buffer sınırı örneğin 4096 byte, tek satır 128 byte; taşmada satır sonuna kadar discard, log ve güvenli bağlantı durumu. ASCII decode strict; sayı alanları ve field count doğrula. Malformed cevap GUI'yi güncellemez. Cihaz uptime wrap ve reboot ayrımı; reboot şüphesinde yeniden handshake ve disarm, asla otomatik devam etme. Grafik ve olay logları bounded (ör. 6000 örnek, 2000 olay). CSV yazma GUI'yi bloklamamalı. Port unplug, erişim reddi, başka programın portu kullanması, timeout ve kapanış yarışları test edilmeli.

## 7. Güvenlik ve durum makinesi
STM32 tek kontrol otoritesidir; GUI sadece istek gönderir. BOOT/DISARMED/ARMED/RUNNING/FAULT/ESTOP durumları cihazdan okunur. UI ayrıca DISCONNECTED, CONNECTING, ONLINE, DEGRADED bağlantı durumlarını ayrı tutar. ARM yalnız DISARMED ve geçerli taze veri, hata yok; START yalnız ARMED; SET komutları yalnız RUNNING. STOP bağlantı varken her durumda erişilebilir; CLEAR yalnız FAULT/ESTOP ve cihazın koşulları sağlaması halinde, CLEAR sonrası otomatik ARM yok. Komut OK olsa bile GET ile durumu doğrula; pending göstergesi kullan. Cihazdan doğrulanmamış slider değerini applied olarak gösterme.

Fault bits: 1 fiziksel stop, 2 watchdog/timeout, 4 aşırı ortalama akım, 8 sensör stale/I2C, 16 RX overflow. Birden fazla bit aynı anda gösterilir, bilinmeyen bitler korunur. STM32 tasarım hedefi geçerli paket yoksa 2 s watchdog, sensör stale 200 ms, iki ardışık geçerli aşırı akım örneğinde trip. Bunlar firmware hedefleri, GUI garantisi değil. Ortalama akım koruması tepe akımı koruması değildir. Fiziksel kaynak akım sınırlaması ve gerçek stop testi gerekir. GUI son geçerli GET üzerinden 500 ms geçince stale uyarısı, 1 s geçince kontrolü kilitle ve best-effort STOP; STOP düğmesi kilitlenmez. Bağlantı kesilince son değerleri gri/tarihli göster veya `—`, RUNNING durumunu güncelmiş gibi gösterme. GUI veya simülatör gerçek donanım güvenlik kilitlerini bypass etmez.

## 8. Donanımsız simülasyon
Ayrı simulator transport, gerçek seri port açmaz. Deterministik seed ve enjekte edilebilir monotonic clock ile test edilebilir. Aynı wire formatı, parser, FSM, seq cache, hata kodları ve watchdog. Başlangıç DISARMED, duty=0, limit=250 mA. Nominal V=5 V, R=22 ohm, Iavg=(5/22)*D A, P=5*Iavg W, ref hedef=3.3*Dref V; RC tau=10 ms, zaman adımı ile üstel yaklaşım. Enerji gerçek dt ile trapezoid integral; STOP sonrası sıfır yük, enerji korunur. İdeal model olduğu açıkça yazılır; gerçek INA219 shunt kaybı, PWM aliasing, tolerans ve termal davranış doğrulanmış değildir. Gürültü varsayılan kapalı veya seed'li, testler deterministik. Pot limitini simülasyonda ayarlama; 0 limit yükü engeller. Simülasyon modunda fiziksel stop, bırakma, local/remote, sensör stale, aşırı akım, bağlantı kopması, timeout, malformed response, gecikme ve duplicate response enjekte edilebilir. Hatalar latch'li; CLEAR koşullu, otomatik restart yok. Simülasyon arızası gerçek moda taşınmaz. Firmware zamanlaması ile farklılıklar dokümante edilir.

## 9. Kayıt ve grafikler
CSV kullanıcı seçtiği yerel dosyaya, UTF-8, decimal nokta, standart csv modülü. Başlık: host_time_iso8601,session_id,source,tick_ms,bus_mV,avg_mA,downstream_mW,energy_mJ,ref_mV,limit_mA,load_permille,ref_permille,state,fault_bits,valid. Source SIM veya REAL. Geçersiz ölçümleri geçerliymiş gibi yazma; valid=0 ve ölçüm hücreleri boş, olay logu ayrı. Kayıt başlat/durdur, yazma hatası uyarısı, flush ve kapanış. Grafik geçersiz veride boşluk bırakır; cihaz reboot/mod değişiminde ayrı oturum. Grafik 10 Hz veriyi alır, çizim 5–10 Hz sınırlı; her örnekte figure yeniden oluşturma. Birim dönüşümleri yalnız sunum katmanında: mV/1000=V, mW/1000=W, mJ/1000=J. CSV ham birimleri korur.

## 10. Konfigürasyon
Yerel JSON/QSettings: tema, pencere boyutu, grafik süresi, logo yolu, show_power=true, show_energy=false. Güç kapatıldığında kart ve grafik gizlenir; protokol değişmez. Enerji kapatıldığında kart ve RESET_E gizlenir. Bozuk ayarda güvenli varsayılanlar. Son port hatırlanabilir ama otomatik bağlanma/ARM/START yok. Duty ve fault clear durumu oturumlar arasında restore edilmez. Gerçek mod açıkça seçilmeden fiziksel porta yazma.

## 11. Otomatik test ve kabul kriterleri
Testleri yalnız yazma, çalıştır. pytest ve Qt offscreen testleri; gerçek donanım olmadan fake serial/loopback ile parçalı paket ve hata testleri. Aşağıdaki maddeleri TEST_REPORT.md içinde PASS/FAIL/NOT RUN ve kanıt ile kaydet.

| ID | Test | Beklenen |
|---|---|---|
| T01 | Temiz ortam kurulum ve başlatma | GUI açılır, logo yoksa çökmez |
| T02 | HELLO ve sürüm uyuşmazlığı | Yalnız uyumlu cihaz kontrol edilebilir |
| T03 | Parçalı/çoklu CRLF/LF paket | Doğru ayrıştırma |
| T04 | Oversize, non-ASCII, eksik/fazla alan | Reddedilir, UI güvenli |
| T05 | Yanlış seq, duplicate, wrap | Yanlış cevap kabul edilmez |
| T06 | Timeout/retry | Aynı seq, en fazla bir retry |
| T07 | ARM/START/SET/STOP | FSM doğru, STOP sonrası duty=0 |
| T08 | Yetkisiz durumlarda SET | Reddedilir |
| T09 | 0/25/50/75/100% yük | İdeal akım 0/56.82/113.64/170.45/227.27 mA, güç 0/0.284/0.568/0.852/1.136 W (yuvarlama toleransı) |
| T10 | 50% yük 10 s | İdeal yaklaşık 5.68 J, kontrollü clock |
| T11 | Referans sweep | 0/0.825/1.65/2.475/3.3 V nominal, settle sonrası |
| T12 | Pot limit 100 mA, yük %100 | İki geçerli aşırı örnek sonrası FAULT |
| T13 | Fiziksel stop simülasyonu | ESTOP latch, CLEAR bırakılmadan reddedilir |
| T14 | Watchdog ve stale | Simülatör çıkışları sıfır, GUI stale |
| T15 | Port kopması/yeniden bağlantı | Otomatik restart yok |
| T16 | STOP önceliği ve kayıp ACK | Kuyruk temizlenir, belirsizlik görünür |
| T17 | CSV ve disk hatası | Doğru birim/başlık, hata UI'yi çökertmez |
| T18 | Özellik bayrakları | W/J gizlenebilir, parser değişmez |
| T19 | Mod değişimi | Ayrı oturum, simülasyon gerçek port açmaz |
| T20 | 30 dk simülasyon | Bounded buffer, GUI responsive, exception yok |
| T21 | 1024×600 ve 1280×720 | Kontroller erişilebilir, metin taşmaz |
| T22 | Kapanış/worker cleanup | Thread ve port temiz kapanır |
| T23 | Bilinmeyen fault bit/ERR | Görünür, çökme yok |
| T24 | Cihaz reboot/tick wrap | Güvenli yeniden senkronizasyon |
| T25 | Gerçek USB CDC | Fiziksel kart ile HELLO/GET; donanım yoksa NOT RUN |
| T26 | Gerçek PWM/stop/timeout | Osiloskop veya ölçümle doğrula; donanım yoksa NOT RUN |
| T27 | Gerçek sensör/kalibrasyon | DMM ile karşılaştır; donanım yoksa NOT RUN |
| T28 | Windows baslat.bat temiz ortam | Çift tıklama ile ortam hazırlanır ve GUI açılır |
| T29 | Tekrar açılış çevrimdışı | Kurulum tekrarlanmaz, GUI açılır |
| T30 | Boşluk/Türkçe karakter içeren klasör | Başlatıcı doğru dizinde çalışır |
| T31 | Python eksik / kurulum başarısız | Açık hata ve log, yanlış başarı bildirimi yok |
| T32 | BAT ile güvenli açılış ve kapanış | Otomatik ARM/START yok; port ve worker temiz kapanır |

Ek olarak parser fuzz/boundary, negatif akım, uint32 tick wrap, büyük enerji sayacı, yanlış port, stale snapshot, hızlı slider ve STOP yarış testleri. GUI testleri yalnız ekran görüntüsüne dayanmasın; kontrol enable/disable, sinyal, thread ve transport davranışını assert et. Gerçek cihaz testlerinde güç yükü bağlanmadan HELLO/GET/STOP ile başla. Firmware simülasyon modunda fiziksel PWM çıkışları kilitli olmalı; bunu GUI tek başına garanti edemez.

## 12. Çalışma sırası ve teslim raporu
1. Repo incele, kısa uygulama planı ve protokol kararlarını kaydet.
2. Model/parser/transport ve deterministik simülatörü yaz, birim testleri çalıştır.
3. Controller/FSM ve hata yönetimi, worker thread, CSV geliştir.
4. Kurumsal GUI, logo, grafikler ve responsive düzeni uygula.
5. Entegrasyon ve GUI testleri, hata enjeksiyonu, uzun çalışma testi.
6. README, PROTOCOL, HARDWARE_INTEGRATION, TEST_REPORT hazırla. Mümkünse gerçek çalışan GUI ekran görüntüleri ekle, mockup'ı çalışan uygulama diye sunma.
7. Son raporda dosya ağacı, çalıştırma komutları, test sayıları, başarısız/çalıştırılmamış testler, bilinen sınırlamalar, firmware ekibine gerekli kararlar ve donanım entegrasyon adımları ver.

Bitti tanımı: uygulama temiz kurulumla simülasyonda çalışıyor, protokol ve güvenlik testleri geçiyor, gerçek seri transport uygulanmış, UI okunabilir ve logo doğru kullanılıyor, dokümanlar güncel. Fiziksel donanım doğrulanmadan 'tam güvenli', 'hatasız', 'üretime hazır' veya 'gerçek cihazda test edildi' iddiası yok. Test başarısızsa gizleme, düzelt veya açıkça raporla. Protokol v1 önerisi firmware ekibiyle onaylanmadan nihai entegrasyon tamamlanmış değildir.


Rev 1.1 teslimat şartı: `baslat.bat` ve T28–T32 test sonuçları teslim edilmeden tek tıkla başlatma gereksinimi tamamlanmış sayılmaz. Protokol v1 ve önceki teknik gereksinimler değişmemiştir.
