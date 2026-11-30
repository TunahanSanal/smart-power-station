# Smart Power Station

**STM32 USB CDC ve donanımsız simülasyon için Windows kontrol paneli**

Smart Power Station, Eskişehir Osmangazi Üniversitesi Mühendislik-Mimarlık Fakültesi Elektrik-Elektronik Mühendisliği gömülü sistemler projesidir. PyQt6 masaüstü uygulaması ve STM32F411CE için STM32CubeIDE firmware projesi aynı depoda yer alır.

## Ekran görüntüleri

### Simülasyon

![Smart Power Station simülasyon modunda çalışırken akım göstergesi, canlı grafik ve cihaz kontrolleri](sample_sim.png)

Yük ve referans PWM değerlerini kart bağlamadan deneyebilir, ölçümlerin grafikteki değişimini izleyebilirsiniz.

### USB CDC

![Smart Power Station USB CDC modunda, bağlantı kurulmadan önceki kontrol paneli](sample_real.png)

Bu ekran, COM portu seçilmeden önceki durumu gösterir. Bu depodaki firmware kartla USB CDC üzerinden haberleşir ve telemetriyi sanal modelden üretir. Fiziksel sensör ölçümü ve yük sürüşü bu firmware sürümünün kapsamı dışındadır.

## Özellikler

- Bus gerilimi, ortalama akım, güç, RC referansı ve fiziksel limitin tek ekranda takibi.
- Zaman penceresi seçilebilen canlı grafikler ve pencere yüksekliğine uyum sağlayan ESOGÜ arayüzü.
- Bağımsız yük ve referans PWM ayarları, ARM, START, STOP ve CLEAR komutları.
- Yerel simülasyonda fiziksel stop, yerel mod, sensör kesintisi ve aşırı akım senaryoları.
- Olay günlüğü ve Windows bölgesel ayarlarının liste ayırıcısını kullanan UTF-8 CSV dışa aktarımı.

## Windows'ta hızlı başlangıç

1. **Python 3.12** kurun ve depo kökünden [`baslat.bat`](baslat.bat) dosyasını açın. İlk çalıştırmada yerel Python ortamı hazırlanır ve bağımlılıklar kurulur.
2. **Simülasyon** modunda **Bağlan** düğmesine basın. **ARM** ve **START** ile oturumu başlatın.
3. Yük ve referans değerlerini girin. İlgili **Uygula** düğmelerini kullanın.
4. Oturumu **STOP** veya **F12** ile durdurun.

## STM32 ile USB CDC

[STM32CubeIDE projesini](SmartPowerStation/) içe aktarın ve [firmware başlangıç belgesindeki](SmartPowerStation/BASLA.md) derleme ve yükleme adımlarını izleyin. Kartı USB veri kablosuyla bağladıktan sonra uygulamada **USB CDC** modunu seçin, port listesini yenileyin ve kartın COM portuna bağlanın.

## Depo yapısı ve belgeler

| Yol | İçerik |
| --- | --- |
| [`src/powerstation/`](src/powerstation/) | Masaüstü uygulaması, SPS v1 haberleşmesi ve yerel simülatör |
| [`SmartPowerStation/`](SmartPowerStation/) | STM32 firmware, CubeMX ayarları ve host doğrulama dosyaları |
| [`tests/`](tests/) | Protokol, simülatör ve masaüstü uygulaması için otomatik testler |
| [`docs/`](docs/) | [SPS v1 protokolü](docs/PROTOCOL.md), [donanım entegrasyonu](docs/HARDWARE_INTEGRATION.md), [tema](docs/THEME.md) ve [test raporu](docs/TEST_REPORT.md) |

## Testleri çalıştırma

İlk başlatma yerel Python ortamını hazırladıktan sonra depo kökünde çalıştırın.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q
```
