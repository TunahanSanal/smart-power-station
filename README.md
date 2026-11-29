# Smart Power Station

Eskişehir Osmangazi Üniversitesi Mühendislik-Mimarlık Fakültesi gömülü sistemler öğrenci projesi. PyQt6 masaüstü Master uygulaması, yerel simülatör ve STM32F411CEU6 USB CDC bağlantısı içerir. Fiziksel entegrasyonun durumu ve kabul kanıtları [test raporunda](docs/TEST_REPORT.md) yer alır.

![Windows üzerinde çalışan simülasyon](docs/screenshots/simulasyon-1280x720.png)

## Windows'ta başlatma

1. 64 bit Python **3.12** kurulu olmalı. Windows Python Launcher (`py -3.12`), PATH üzerindeki Python 3.12 ve uv ile önceden kurulmuş Python 3.12 desteklenir.
2. Proje klasörünü yazılabilir bir yerde açın ve **`baslat.bat`** dosyasını çift tıklayın. İlk açılış yerel `.venv` oluşturur ve sabit sürümleri kurar. Paket önbelleği yetersizse internet gerekir. Sonraki açılışlar mevcut ortamı kullanır ve çevrimdışı çalışır.
3. Pencere bağlantısız açılır. Varsayılan **SİMÜLASYON** modunda **Bağlan** düğmesine basın. **ARM → START** ile başlayın, istediğiniz değeri girip ilgili **Uygula** düğmesini kullanın. **STOP** düğmesi veya **F12** durdurma isteği gönderir.

Ortam bozulursa veya `requirements.txt` ya da `pyproject.toml` değişirse çalışan uygulamaları kapatıp proje klasöründe `.\baslat.bat --repair` çalıştırın. Bu işlem sabitlenmiş paketleri yeniden kurar. Kurulum veya başlangıç hatasında `logs/bootstrap.log`, `logs/launcher.log` ve `logs/application.log` dosyalarını kontrol edin. Başlatıcı ve uygulama logları yerel ve döngülüdür.

### Windows PowerShell ile kaynak kurulum

Komutları proje kökünde çalıştırın. PowerShell yürütme ilkesi `Activate.ps1` çalıştırmayı engelliyorsa aktivasyon satırını atlayın. Komutlar doğrudan sanal ortam yorumlayıcısını kullanır.

```powershell
py -3.12 -m venv .venv
# İsteğe bağlı aktivasyon
.\.venv\Scripts\Activate.ps1
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -m powerstation
```

Python 3.12 uv ile kuruluysa ilk komut yerine `$python312 = uv python find --offline 3.12` ve `& $python312 -m venv .venv` kullanın. Bu çalışma alanındaki sanal ortam bu yorumlayıcıyla oluşturuldu.

Linux için Python 3.12 ve Qt'nin gerektirdiği sistem kitaplıklarıyla aynı adımları `python3.12 -m venv .venv` ve `./.venv/bin/python` kullanarak uygulayın. Linux çalıştırması bu teslimde doğrulanmadı. Windows EXE bu teslimata dahil değil.

### Testleri çalıştırma

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m pytest -q
```

Windows başlatıcı testleri için `$env:SPS_WINDOWS_LAUNCH = '1'` ile `tests/test_windows_launcher.py` dosyasını çalıştırın. Bu test yeni ve geçici bir ortam kurar. 30 dakikalık canlı döngü için `$env:SPS_SOAK = '1'` ile `tests/test_soak.py` dosyasını `-q -s` seçenekleriyle çalıştırın. Testlerden sonra ilgili ortam değişkenlerini kaldırın. Yerel Qt Windows platformunda ekran görüntülerini yeniden almak için `QT_QPA_PLATFORM=windows`, `SPS_CAPTURE_DIR` ve `tests/test_ui_csv.py -k capture` kullanılır.

## İzleme ve ayarlar

- Grafik sekmeleri gerilim, ortalama akım ve gücü ayrı ölçeklerde gösterir. **Duraklat** yalnızca çizimi durdurur. Polling, hata yönetimi ve CSV devam eder.
- **CSV kaydet** bir yerel dosya seçtirir. Var olan dosyaya yazmayı onaylarsanız kayıt baştan açılır. Ham mV, mA, mW, mJ ve permille değerleri korunur. Geçersiz ölçüm hücreleri boş bırakılır. Oturum kimliği ve `SIM`/`REAL` sütunu, aynı dosyadaki kaynakları ayırır.
- Proje kökündeki `ayarlar.json` normal kapanışta yazılır ve başlatma sırasında okunur. `theme` için `dark`/`light`, `graph_seconds` için 10/30/60 kullanılabilir. `width` ve `height` pencere boyutunu saklar. `show_power` varsayılan `true`, `show_energy` varsayılan `false` değerindedir. Güç kapandığında kart ve grafik, enerji kapandığında kart ve RESET_E düğmesi gizlenir.
- Fakülte logosu `assets/logo.png` dosyasından yüklenir. Farklı bir PNG veya SVG kullanmak için `logo_path` değerini ayarlayın. Göreli yollar `ayarlar.json` konumuna göre çözülür. Dosya yoksa ESOGÜ metni görünür. Kaynak logo, oranları ve renkleri korunarak kullanılır.
- Bağlantı ve PWM ayarları oturumlar arasında taşınmaz. **SİMÜLASYON** paneli ideal 5 V / 22 Ω modeli üzerinde pot limiti, fiziksel stop, yerel mod, sensör kesintisi, aşırı akım, kopma, timeout, bozuk cevap, gecikme ve yinelenen paket denemelerini sağlar.

## Fiziksel cihaz

Native USB veri kablosuyla bağlanın ve ilk doğrulamayı yük beslemesi ayrılmışken yapın. **GERÇEK · USB CDC → Yenile → port seç → Bağlan** yoluyla ilerleyin. Bağlandığında uygulama SPS v1 HELLO ve GET sonucunu kontrol eder. ARM ve START ayrı kullanıcı eylemleridir. Test sırası ve firmware ekibiyle teyit edilecek ayrıntılar [donanım entegrasyonu](docs/HARDWARE_INTEGRATION.md) belgesindedir.

| Durum | Kontrol |
|---|---|
| Port görünmüyor | Veri kablosunu ve Aygıt Yöneticisi'ni kontrol edin, ardından Yenile'ye basın. |
| Erişim reddedildi veya port meşgul | Portu kullanan diğer seri terminali kapatın ve seçimi kontrol edin. |
| SPS v1 doğrulanamadı | Firmware'in `seq,OK,SPS,1` yanıtı ve 115200 8N1 CDC ayarını kontrol edin. |
| STOP sonucu belirsiz ya da bağlantı koptu | Yük bağlıysa fiziksel stopu kullanın. Olay günlüğünü ve cihaz durumunu yeniden değerlendirin. |
| İlk kurulumda Windows yol uzunluğu hatası | Projeyi daha kısa, yazılabilir bir dizine alın ve yeni konumda başlatıcıyı çalıştırın. |

## Kaynak yapısı

```text
baslat.bat, tools/windows_launcher.py     Windows başlangıcı
requirements*.txt, pyproject.toml         Sabit bağımlılıklar ve paketleme
assets/                                  Fakülte logosu
src/powerstation/
  __main__.py, config.py                  Giriş noktası, yerel ayarlar
  models.py, protocol.py                 Değişmez modeller, SPS v1 wire formatı
  transport.py, serial_transport.py      I/O sözleşmesi, USB CDC
  simulator.py                           İdeal cihaz, arıza enjeksiyonu
  controller.py, logging_csv.py          Oturum işçisi, CSV işçisi
  ui/                                    Qt arayüzü, QtAgg çizimleri, tema
tests/                                   Protokol, sim, seri, UI, CSV ve Windows testleri
docs/                                    Protokol, donanım, kanıtlar ve ekran görüntüleri
```

## Bağımlılık lisansları

| Bağımlılık | Lisans |
|---|---|
| PyQt6 | GPL-3.0-only veya Riverbank ticari lisansı. Dağıtım, seçilen PyQt6 lisansının koşullarına uymalıdır. |
| PyQt6-Qt6, PyQt6-sip | Qt wheel LGPL v3 koşulları ve bileşen bildirimleri. SIP çalışma zamanı BSD-2-Clause. |
| pyserial, contourpy, cycler, NumPy | BSD ailesi. Dağıtılan paketlerin bildirimleri geçerlidir. |
| matplotlib | Matplotlib lisansı, PSF temelli. |
| fonttools, kiwisolver, pyparsing, six, setuptools | MIT ailesi. |
| Pillow, packaging, python-dateutil | Sırasıyla MIT-CMU, Apache-2.0 veya BSD, Apache-2.0 veya BSD-3-Clause. |
| pytest, pytest-qt, iniconfig, pluggy | MIT. |
| colorama, Pygments, typing-extensions | BSD-3-Clause, BSD-2-Clause ve PSF-2.0, sırasıyla. |

Lisans ayrıntılarında kurulu wheel'lerin `.dist-info` bildirimleri esas alınır. Fakülte logosu, projeyi tanıtmak için verilen kurumsal varlıktır.



