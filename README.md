# Programmable Electronic Load / Electronic Load Monitoring Unit


STM32F411 Black Pill ve Python tabanlı masaüstü uygulamasıyla geliştirilen elektronik yük kontrol ve izleme sistemi. Proje, Eskişehir Osmangazi Üniversitesi Elektrik-Elektronik Mühendisliği Bölümü Gömülü Sistemler dersi kapsamında hazırlanmıştır.

Sistem, dirençli yükün PWM görev oranını kontrol eder. STM32, INA219 üzerinden gerilim ve akımı, ADC üzerinden potansiyometreyi ve filtrelenmiş referans gerilimini okur. Python uygulaması USB CDC üzerinden telemetriyi alır, grafikleri günceller ve komut gönderir.

## Ekran görüntüleri

### USB CDC ile çalışma

![USB CDC bağlantısında güç grafiği ve yük kontrolü](3_guc.png)

### Donanımsız simülasyon

![Simülasyon modunda akım grafiği ve kontrol paneli](sample_sim.png)

### Laboratuvar düzeneği

![STM32, INA219, OLED ve yük bileşenlerinin bulunduğu breadboard](demo_devre_1.jpeg)

## Özellikler

- Bus gerilimi, ortalama akım, güç, RC referansı ve fiziksel akım limitini izleme
- Yük ve referans PWM kanallarını ayrı ayrı ayarlama
- ARM, START, STOP ve CLEAR ile çalışma durumunu yönetme
- Canlı grafikler, olay günlüğü ve CSV kaydı
- Fiziksel stop, aşırı akım, sensör geçersizliği ve iletişim watchdog kontrolleri
- Kart gerektirmeyen yerel simülasyon ve arıza senaryoları

## Windows’ta hızlı başlangıç

Gereksinim olarak **64 bit Python 3.12** kurulu olmalıdır. İlk kurulumda bağımlılıkları indirmek için internet bağlantısı gerekebilir.

1. Depo kökünde [baslat.bat](baslat.bat) dosyasını açın. Başlatıcı `.venv` ortamını ve Python bağımlılıklarını hazırlar.
2. Donanım olmadan denemek için **Simülasyon** modunu seçip **Bağlan** düğmesine basın.
3. **ARM**, ardından **START** düğmesine basın. Yük veya referans yüzdesini ayarlayıp ilgili **Uygula** düğmesini kullanın.
4. Oturumu **STOP** veya **F12** ile durdurun. Telemetriyi kaydetmek için **CSV kaydet** düğmesini kullanın.

Başlatıcı ortamın onarılmasını isterse depo kökünde şu komutu çalıştırın.

```powershell
.\baslat.bat --repair
```

Başlatma günlükleri `logs/` klasörüne yazılır.

## STM32 ile bağlantı

1. [SmartPowerStation](SmartPowerStation/) klasörünü STM32CubeIDE’ye mevcut proje olarak içe aktarın. CubeMX yapılandırması `SmartPowerStation.ioc` dosyasındadır.
2. STM32F411CEU6 hedefi için projeyi derleyin ve uygun ST-Link bağlantısıyla karta yükleyin.
3. Fiziksel düzeneğin bağlantılarını ve akım sınırlı beslemesini doğrulayın. USB veri kablosunu Black Pill kartına bağlayın.
4. Masaüstü uygulamasında **USB CDC** modunu seçin, **Yenile** ile portları tarayın ve kartın COM portuna bağlanın.
5. Geçerli telemetri geldikten sonra **ARM** ve **START** ile oturumu başlatın. Yük ve referans ayarlarını uygulamadan önce fiziksel limit ve stop durumunu kontrol edin.

Fiziksel yükle çalışırken uygun akım sınırlı kaynak, MOSFET gate pull-down direnci ve erişilebilir fiziksel stop kullanın. Yazılımın STOP komutu fiziksel stop düzeneğinin yerini tutmaz. PWM yükündeki ortalama akım kontrolü tepe akımını sınırlamaz.

### Donanım özeti

| İşlev | STM32 pini |
| --- | --- |
| USB CDC | PA11 / PA12 |
| INA219 ve SSD1306 OLED, I²C1 | PB6 / PB7 |
| Potansiyometre ve RC referans geri okuması | PA0 / PA1 |
| Yük ve referans PWM | PA6 / PA7 |
| Fiziksel stop ve mod düğmeleri | PB0 / PB1 |
| Durum LED’leri | PB12 / PB13 |

## Sistem mimarisi

PC uygulaması SPS v1 üzerinden istek gönderir. STM32 istekleri işler ve telemetriyi yanıt olarak döndürür. ADC ölçümleri DMA ile alınır, INA219 ve OLED I²C üzerinden kullanılır. TIM3 yük ve referans PWM çıkışlarını üretir.

| Bileşen | Görev |
| --- | --- |
| STM32F411 firmware | Ölçüm, PWM, durum makinesi ve fiziksel koruma kontrolleri |
| INA219 | Bus gerilimi ve şönt akımı ölçümü |
| AO3400A ve 22 Ω / 5 W yük | PWM ile anahtarlanan dirençli yük |
| RC filtre | Referans PWM sinyalinin analog gerilime dönüştürülmesi |
| Python / PyQt6 | USB CDC oturumu, kontrol paneli, grafikler ve CSV |
| Yerel simülatör | Donanım olmadan arayüz ve senaryo denemeleri |

USB CDC oturumunda hedef sorgulama hızı 10 Hz’dir. Simülasyon değerleri ideal modele dayanır. Fiziksel ölçümlerde besleme düşümü, bileşen toleransı ve anahtarlama etkileri görülebilir.

## Depo yapısı

```text
Embedded_Systems/
├── SmartPowerStation/       STM32CubeIDE projesi ve firmware
│   ├── Core/                Uygulama ve çevre birimleri
│   ├── USB_DEVICE/          USB CDC bileşenleri
│   └── validation/          Host doğrulama dosyaları
├── src/powerstation/        Python uygulaması
│   └── ui/                  PyQt6 arayüzü
├── tests/                   Python testleri
├── tools/                   Windows başlatıcısı
├── assets/                  Arayüz görselleri ve yazı tipleri
├── baslat.bat               Windows başlatma dosyası
├── pyproject.toml           Python paket yapılandırması
└── README.md
```

## Geliştirme ve test

Başlatıcı ilk kurulumu tamamladıktan sonra PowerShell’de depo kökünden çalıştırın.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q
```

Python uygulaması kurulu ortamdan `python -m powerstation` ile de açılabilir. Testler protokolü, simülatörü, bağlantı davranışını, arayüzü ve başlatıcıyı kapsar. Firmware doğrulama kayıtları [validation](SmartPowerStation/validation/) klasöründedir.

## Proje raporu

[Term Project Report v3](151220222120_tunahan_sanal_TERM_PROJECT_REPORT_v3.pdf) içinde devre şeması, CubeMX yapılandırması, firmware mimarisi, protokol tabloları, GUI görüntüleri ve entegrasyon sonuçları bulunur.

## Proje ekibi

Eskişehir Osmangazi Üniversitesi, Elektrik-Elektronik Mühendisliği

- Tunahan Şanal
- İbrahim Barkın Gündüz
- Metin Mert Ceylan

