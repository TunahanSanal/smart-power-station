# Smart Power Station

**STM32 USB CDC ve yerel simülasyon için masaüstü kontrol paneli**

Smart Power Station, Eskişehir Osmangazi Üniversitesi Mühendislik-Mimarlık Fakültesi Elektrik-Elektronik Mühendisliği gömülü sistemler projesidir. Python ve PyQt6 ile geliştirilen masaüstü uygulaması ile STM32F411CE tabanlı kart için STM32CubeIDE projesi aynı depoda yer alır.

![Smart Power Station masaüstü uygulaması, USB CDC oturumu ve canlı akım grafiği](sample.jpeg)

*Örnek ekran, USB CDC üzerinden bir oturumu gösterir. Bu firmware fazında kart telemetri değerlerini sanal modelden üretir. Ekrandaki değerler fiziksel sensör ölçümü olarak yorumlanmamalıdır.*

## Neler yapabilirsiniz?

- Gerilim, ortalama akım, güç ve referans değerlerini takip edebilir, canlı grafikleri inceleyebilirsiniz.
- Yük ve referans görev oranlarını ayrı ayrı ayarlayabilir, ARM, START, STOP ve CLEAR komutlarını kullanabilirsiniz.
- Ham telemetriyi CSV olarak kaydedebilir, bağlantı ve cihaz olaylarını günlükten izleyebilirsiniz.
- Donanımsız simülasyonda çalışabilir veya kartla SPS v1 üzerinden USB CDC oturumu kurabilirsiniz.

## Windows’ta hızlı başlangıç

Python **3.12** kurulu bir Windows bilgisayarda [`baslat.bat`](baslat.bat) dosyasını açın. İlk çalıştırma yerel Python ortamını hazırlar ve bağımlılıkları kurar. Önceden indirilmemiş paketler için internet gerekir.

1. **Simülasyon** modunu seçin ve **Bağlan** düğmesine basın.
2. **ARM** ve ardından **START** düğmesine basın.
3. Bir yük veya referans değeri girin ve ilgili **Uygula** düğmesine basın.
4. Oturumu durdurmak için **STOP** düğmesini veya **F12** tuşunu kullanın.

## STM32 firmware

1. `SmartPowerStation/` klasörünü STM32CubeIDE’ye mevcut proje olarak içe aktarın.
2. Projeyi derleyin ve [firmware başlangıç belgesindeki](SmartPowerStation/BASLA.md) kart yükleme adımlarını izleyin.
3. STM32’yi USB veri kablosuyla bağlayın. Masaüstü uygulamasında **USB CDC** modunu seçin, COM port listesini yenileyin ve kartın portuna bağlanın.

Bu firmware fazında USB CDC taşıması kart üzerinde çalışır ve telemetriyi sanal model oluşturur. Fiziksel sensörler ve yük sürüşü sonraki donanım fazına aittir. Bu fazı denerken fiziksel yük bağlamayın.

## Depo yapısı

| Yol | İçerik |
| --- | --- |
| [`src/powerstation/`](src/powerstation) | Masaüstü uygulaması, SPS v1 ve yerel simülatör |
| [`SmartPowerStation/`](SmartPowerStation) | STM32CubeIDE projesi, CubeMX `.ioc`, firmware ve host doğrulama dosyaları |
| [`tests/`](tests) | Python otomatik testleri |
| [`docs/`](docs) | Protokol, entegrasyon ve test belgeleri |

## Teknik belgeler

- [SPS v1 protokolü](docs/PROTOCOL.md)
- [Firmware kurulumu ve doğrulama adımları](SmartPowerStation/BASLA.md)
- [Donanım entegrasyon notları](docs/HARDWARE_INTEGRATION.md)
- [Masaüstü test raporu](docs/TEST_REPORT.md)

### Masaüstü testlerini çalıştırma

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q
```
