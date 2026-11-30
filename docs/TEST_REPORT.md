# Test raporu - Smart Power Station 1.0.0

Ortam Windows 11 Home Single Language x64, CPython 3.12.13, PyQt6/Qt 6.9.1, pyserial 3.5, Matplotlib 3.10.3, pytest 8.4.1 ve pytest-qt 4.4.0. Fonksiyonel testler Qt offscreen'de yürütüldü. İki hedef pencere boyutu ve ekran görüntüleri ayrıca Qt'nin yerel Windows platformunda doğrulandı. Tarihler İstanbul yerel saatindedir.

## Kabul matrisi

| ID | Sonuç | Kanıt |
|---|---|---|
| T01 | PASS | Temiz sanal ortam, pinned pip ve editable kurulum ile GUI açıldı. Eksik SVG yolu durumunda ESOGÜ yer tutucusu ve başlangıç kontrol kilidi doğrulandı. |
| T02 | PASS | SPS v1 ile HELLO/GET. Sahte v2 ile DEGRADED ve ARM reddi. |
| T03 | PASS | Birleştirilmiş ve bölünmüş CRLF/LF satırlar, fake serial parçaları ile gerçek transport sınıfında işlendi. |
| T04 | PASS | Uzun, non-ASCII ve eksik/fazla alanlı cevaplar reddedildi. Telemetri güncellenmeden kontrol kilitlendi. Sınır ve fuzz çalıştı. |
| T05 | PASS | Yanlış seq yok sayıldı, duplicate cevap loglandı. 65535 → 1 ve duplicate istek/çakışma doğrulandı. |
| T06 | PASS | Enjekte edilmiş saatte 300 ms × 2 ve tam byte eşitliği ile tek retry sınırı doğrulandı. |
| T07 | PASS | ARM/START, ACK sonrası GET teyidi, farklı PWM kanalları ve STOP sonrası sıfır duty. |
| T08 | PASS | DISARMED/ARMED durumlarında SET reddi, yerel mod, sıfır pot limiti. |
| T09 | PASS | 0/25/50/75/100% için ortalama akım 0/57/114/170/227 mA ve güç 0/284/568/852/1136 mW. Tam sayı tel çözünürlüğü dikkate alındı. |
| T10 | PASS | Enjekte edilmiş saate göre %50 ve 10 s için 5682 mJ. STOP enerji sayacını korudu, RESET_E DISARMED durumunda çalıştı. |
| T11 | PASS | 0/825/1650/2475/3300 mV. Her duty sonrası 100 ms simülasyon süresi. |
| T12 | PASS | 100 mA limit ve %100 yükte ikinci 50 ms geçerli örnek sonrası FAULT bit 4 ve duty sıfır. |
| T13 | PASS | ESTOP latch, STOP ile latch korunması ve fiziksel stop bırakılmadan CLEAR reddi. |
| T14 | PASS | Saat enjeksiyonuyla 2 s watchdog ve 200 ms stale. GUI'de geçersiz veri çizgi boşluğu, STALE, 1 s STOP, operatör STOP erişimi. |
| T15 | PASS | Simülatör kopması, fake serial kopması ve erişim reddi. Yeniden bağlanmada HELLO/GET dışında otomatik kontrol isteği görülmedi. |
| T16 | PASS | Gecikmiş SET sırasında STOP, normal kuyruk silinmesi ve SET retry'sinin atlanması. STOP ACK kaybında belirsiz durum görünür. |
| T17 | PASS | UTF-8 CSV şeması, ham birimler, signed değer, valid=0 boş alanlar, flush/kapanış ve disk hatası bildirimi. |
| T18 | PASS | W/J bayraklarının dört kombinasyonu, grafik/kart/RESET_E görünürlüğü ve 12 alanlı GET. |
| T19 | PASS | Mod değişiminde STOP/close, grafik temizliği, yeni oturum, manuel COM seçimi ve SIM'de hiç seri fabrika çağrısı olmaması. |
| T20 | PASS | Son kaynakla izole Qt koşusu 1.800,014 s sürdü. 18.000 güncelleme, 85 ms en uzun GUI timer aralığı, 116 ms en uzun haberleşme güncelleme aralığı, 0 bağlantı/durum kaybı ve üç adet 6.000 örneklik grafik tamponu ölçüldü. |
| T21 | PASS | 1024×600 ve 1280×720, yatay taşma yok. Dikey kaydırma, temel düğmelere erişim ve klavye focus doğrulandı. Yerel Windows ekran görüntüleri kaydedildi. |
| T22 | PASS | Gecikmeli işlemde pencere kapatma, worker/CSV kapanışı, fake seri port sahipliği ve kuyruktaki canvas çiziminin nesneyle temizlenmesi. |
| T23 | PASS | Bilinmeyen fault maskesi ve ERR kodu UI'da görünür, negatif akım korunur. |
| T24 | PASS | uint32 wrap aynı oturumda, reboot şüphesi yeni HELLO/oturum ile ve otomatik START olmadan işlendi. |
| T25 | NOT RUN | STM32 kart/COM erişimi yok. Native USB CDC üzerinde fiziksel HELLO/GET ve DTR/RTS ölçümü bekliyor. |
| T26 | NOT RUN | PWM, fiziksel stop, timeout ve STOP gecikmesi kart ve ölçüm cihazı gerektiriyor. |
| T27 | NOT RUN | INA219/ADC kalibrasyonu ve DMM çapraz ölçümü bekliyor. |
| T28 | NOT RUN | Bilgisayar Kullanımı becerisi, UI üzerinden terminal komutu çalıştıran BAT eylemlerine izin vermediği için Explorer çift tıklaması yapılmadı. Aynı BAT, Windows cmd.exe ile temiz ortam hazırladı ve gerçek pythonw penceresini açtı. |
| T29 | PASS | Paket dizini erişimi kapalı tekrar açılışta pip kurulumu başlamadı ve ortam parmak izi değişmedi. |
| T30 | PASS | Boşluk ve Türkçe karakter içeren temiz çalışma dizininde BAT, venv, pip, editable kurulum ve pythonw çalıştı. |
| T31 | PASS | Python eksikliği ve dizin erişimi kapalıyken başarısız pip kurulumu. Görünür hata, log, başarısız çıkış kodu ve başarı işaretinin yokluğu doğrulandı. |
| T32 | PASS | Windows BAT ile açılan gerçek pythonw bağlantısız ve kontroller kapalı başladı. Kullanıcı tarafından başlatılan simülasyon DISARMED ve sıfır duty ile çalıştı. Normal pencere kapanışında STOP GET ile teyit edildi ve işçiler sonlandı. |

## Çalıştırma ve kapsam

29 Kasım 2026 son otomatik koşularında Qt offscreen ve Windows BAT testleri **69 PASS, 2 koşullu SKIP** verdi. Atlanan vakalar ekran görüntüsü ve uzun çalışma testiydi. Yerel Windows Qt koşusunda ekran görüntüsü ve iki yerleşim testi **3 PASS** verdi. Temiz kurulum, çevrimdışı tekrar, manifest değişikliği için onarım uyarısı ve açık `--repair` akışı bu koşuda doğrulandı. `pip check` bağımlılık hatası bildirmedi.

```powershell
$env:QT_QPA_PLATFORM = 'offscreen'
$env:SPS_WINDOWS_LAUNCH = '1'
.\.venv\Scripts\python.exe -m pytest -q

$env:QT_QPA_PLATFORM = 'windows'
$env:SPS_CAPTURE_DIR = (Resolve-Path docs/screenshots).Path
.\.venv\Scripts\python.exe -m pytest -q tests/test_ui_csv.py -k 'capture or layout_scroll'

$env:QT_QPA_PLATFORM = 'offscreen'
$env:SPS_SOAK = '1'
.\.venv\Scripts\python.exe -m pytest -q -s tests/test_soak.py
```

Test kapsamı ayrıca negatif int32 akım ve 64 bit enerji uç değerlerini, dinamik simülatör arızalarını, engellenen seri açılışı, hızlı slider değişikliklerini, görselleştirme duraklatılırken polling'i ve zaman aşımı sırasında kapanış yarışlarını içerir.

T20'nin ilk koşusu 1.800,0 s, 18.000 güncelleme ve 94 ms en uzun GUI aralığıyla PASS verdi. İki ara tekrar 1 s GUI kabul sınırını aşan 2,515 s ve 2,578 s tepe aralıklarıyla FAIL verdi. Son sürümde rutin durum çizimi 8 Hz GUI zamanlayıcısında birleştirildi ve grafiğin yalnız görünür aralığı tarandı. Durum ve kontrol değişiklikleri hemen işlenir. Son koşu tek başına, tek uzun Qt bekleme döngüsüyle çalıştırıldı. GUI ve haberleşme aralıkları ayrı ölçüldü. Ara koşulardaki gecikmenin nedeni doğrudan ölçülmedi.

İlk denemelerde düzeltilen sorunlar Qt yerleşim yeniden girişi, Qt locale enum seçimi, simülatörde kesin sensör stale zaman eşiği, editable kurulumdan sonra fresh interpreter doğrulaması ve kapanışa sarkan Matplotlib çizimiydi. Derin Windows kurulum yolunda PyQt wheel MAX_PATH sınırına ulaştı. Türkçe yol testi, Windows ayarları değiştirilmeden kısaltılmış bir test kökünde tekrarlandı. Daha kısa yazılabilir yol seçeneği README'de yer alır. Paketlenen PNG kaynak logo ile SHA-256 düzeyinde aynıydı ve SVG görüntüleme oranı ayrı bir çalıştırmada doğrulandı.

Yerel Qt koşularında Windows COM `0x8001010D` tanısı yazıldı. Test süreçleri kod 0 ile tamamlandı ve üç kabul vaka sonucu PASS olarak kaydedildi. Microsoft bu kodu eşzamanlı girdi işlenirken çıkış çağrısının reddi olarak tanımlar. [Windows COM hata kodları](https://learn.microsoft.com/en-us/windows/win32/com/com-error-codes-3)

## Ekran görüntüleri

[1280×720 simülasyon](screenshots/simulasyon-1280x720.png) · [1024×600 simülasyon](screenshots/simulasyon-1024x600.png). Qt boyutları mantıksal pikseldir. Windows %125 ölçek nedeniyle PNG dosyaları sırasıyla 1600×900 ve 1280×750 fiziksel piksel içerir.




