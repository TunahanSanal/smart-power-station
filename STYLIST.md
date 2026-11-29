# SMART POWER STATION — STYLE-ONLY DESIGN CONTRACT

**Rev 1.0 | Codex uygulama talimatı | Windows / PyQt6**

## 1. Görev ve değişmez sınır

Mevcut çalışan Smart Power Station uygulamasını premium, kurumsal, endüstriyel bir laboratuvar kontrol paneli görünümüne yükselt. Bu bir yeniden geliştirme, refactoring veya özellik ekleme işi değildir. Mevcut SPS v1 protokolü, simülasyon ve gerçek cihaz davranışı, güvenlik mekanizmaları, başlatıcı ve bütün testler korunacaktır. Görsel değişiklik uğruna hiçbir işlevsel değişiklik yapma.

### İzin verilen dosyalar

Önce repoyu salt okunur incele. Mevcut QSS, tema tokenları, salt görsel stil modülleri ve tema varlıklarını tespit et; değişiklikten önce kesin dosya yollarını listele. Yalnız bu allowlist içindeki mevcut görsel dosyaları düzenle. Bir Python dosyası ancak bütünüyle salt stil tanımları içeriyorsa ve hiçbir işlevsel davranış barındırmıyorsa izinlidir. Yeni tema varlığı ancak mevcut tema yükleyicisi değişmeden kullanılabiliyorsa eklenebilir. Logo dosyasını değiştirme. Mevcut tema altyapısı bir hedefi desteklemiyorsa hedefi atla ve raporla; uygulama koduna müdahale etme.

### Kesinlikle yasak

- GUI widget ağacı, layout kodu, objectName, sinyal/slot, event handler, callback, thread, timer, polling, transport, protokol, parser, FSM, simulator, CSV, config davranışı, güvenlik, firmware ve başlatıcı değişiklikleri.
- Testleri, test beklentilerini, timeout sürelerini, bağımlılıkları, paketleme ve kurulum dosyalarını değiştirmek; yeni bağımlılık eklemek.
- Butonların sırası, metni, erişilebilir adı, enabled/disabled koşulları, klavye kısayolları, focus sırası, grafik veri akışı, birimler ve sayısal formatları değiştirmek.
- Yeni ekran, navigasyon, animasyon, modal, kontrol, overlay, sahte veri, web arayüzü veya alternatif framework eklemek.
- Mevcut kullanıcı değişikliklerini silmek, git reset --hard / clean / checkout ile üzerine yazmak.

## 2. Görsel hedef

Referans mevcut ekran: üstte ESOGÜ logosu ve başlık, sağda bağlantı; beş ölçüm kartı; solda canlı grafik ve olay günlüğü; sağda cihaz kontrolü ve simülasyon paneli. Bu düzeni ve tüm kontrolleri koru. Premium görünümün kaynağı tipografik hiyerarşi, tutarlı yüzeyler, hassas kenarlıklar, okunaklı ölçümler ve dengeli boşluklar olsun. Oyun/RGB estetiği, yoğun glow, gradient, cam efekti ve dekoratif gölgeler yok. Kurumsal logo orijinal oranında ve renklerinde kalmalı.

## 3. Tasarım tokenları

| Token | Önerilen değer | Kullanım |
|---|---|---|
| canvas | #0D131D | Ana zemin |
| surface | #141E2B | Kart/panel |
| surface-raised | #1A2737 | Input ve hover yüzeyi |
| border | #304156 | İnce ayırıcı |
| text | #F1F5FA | Ana metin |
| muted | #A8B9CC | İkincil metin |
| accent | #56C8EE | Seçili kontrol, grafik |
| success | #52D6A2 | RUNNING |
| warning | #F4C36A | Uyarı |
| danger | #B42336 | STOP zemini |
| danger-text | #FFFFFF | STOP metni |
| focus | #8BDAF7 | Klavye focus |

Bunlar başlangıç paletidir; mevcut tema sistemi içinde kontrastı ölçerek ince ayar yap. Normal metinde WCAG AA 4.5:1, büyük metinde 3:1, anlamlı kontrol sınırlarında 3:1 hedefle. Durum yalnız renkle anlatılmasın; mevcut metinleri koru. Disabled kontrol görünümü belirgin ama okunabilir olsun.

## 4. Tipografi ve ölçüm kartları

Windows'ta mevcut Segoe UI / Segoe UI Variable kullanılabiliyorsa kullan; yeni font indirme veya paketleme yok. Başlık 24–28 px, panel başlığı 15–17 px, gövde 13–14 px, ikincil metin 12–13 px, ölçüm değeri 26–30 px hedefle; bunlar mantıksal boyutlardır ve küçük ekranda taşma yaratmamalıdır. Mevcut sayısal font ayrımını koru; ölçümlerde sabit genişlikli rakam görünümü tercih et. Birimler değerden daha küçük, okunaklı ve tutarlı olsun. Kartlarda 10–12 px köşe, 1 px sınır, mümkünse 12–16 px iç boşluk. Beş kartın görsel ağırlığı eşit; enerji kartı gizliyse yeniden açma. Ölçüm geçersizken mevcut boş değer ve uyarı davranışını aynen koru.

## 5. Kontroller ve güvenlik görselliği

QSS ile mümkün olduğu ölçüde normal, hover, pressed, focus, disabled, checked ve unchecked durumlarını ayrı tanımla. Hover veya focus sırasında boyut değişmesin. STOP aktifken belirgin kırmızı, beyaz metin ve güçlü kontrast; disabled durumunda farklı görünüm. ARM, START ve CLEAR için mevcut etkinlik koşullarını değiştirme; START ile STOP görsel olarak karışmasın. Slider track, dolu bölüm ve handle net ayrışsın; spinbox okları ve combobox okları görünür olsun. Checkbox işaretli durumda açık bir tik, işaretsiz durumda boş çerçeve göster; yalnız mavi dolguya güvenme. Mevcut ekran görüntüsündeki mavi karelerin işaretli/işaretsiz ayrımı özellikle iyileştirilmeli. QSS pseudo-state kullan; checkbox davranışına dokunma. Scrollbar ince ama kolay kullanılabilir, focus halkası kesilmemeli. Kontrollerin tıklama alanlarını küçültme.

## 6. Grafik ve olay günlüğü

Matplotlib grafik renkleri ancak mevcut salt görsel tema ayarlarından yönetilebiliyorsa değiştir. QSS'nin Matplotlib çizim alanını otomatik boyamayacağını varsay. Grafik zeminini kartla uyumlu, grid çizgilerini sakin, veri çizgisini belirgin, eksen ve legend metinlerini okunaklı yap. Mevcut eksen ölçekleme, örnekleme, çizim frekansı, tampon, boş veri ve duraklatma davranışına dokunma. Grafik kenarındaki açık renk çerçeveyi ancak mevcut tema ile mümkünse uyumlu hale getir. Olay günlüğünde mevcut metinleri ve renk semantiğini koru; okunaklı satırlar ve düşük görsel gürültü hedefle. Simülasyon paneli gerçek cihaz kontrolünden görsel olarak ayrışmalı fakat yeni etiket veya widget eklenmemeli.

## 7. Yerleşim ve DPI

Mevcut layout ve pencere boyutu davranışı değişmez. QSS padding/margin değerlerini dikkatle ayarla; Qt box modelinin minimum boyutları etkileyebileceğini unutma. 1024×600, 1280×720 ve mevcut büyük ekran görünümünü kontrol et. Windows %100 ve %125 ölçek, mümkünse %150. Yatay taşma, kesilen metin, örtüşen kontrol, kaybolan focus veya erişilemeyen STOP kabul edilmez. Dikey kaydırma mevcut davranışıyla korunur. Küçük ekranda görsel hedef ile işlev çatışırsa işlev önceliklidir. Global QWidget seçicileriyle Matplotlib, dialog veya özel widget stillerini istemeden bozma; mevcut objectName ve sınıf seçicilerini kullan.

## 8. Uygulama sırası ve koruma

1. Git durumunu ve mevcut kullanıcı değişikliklerini kaydet. Değişiklik öncesi tüm tracked dosyaların ve ilgili untracked kaynakların SHA-256 listesini al; cache, log, venv ve test çıktıları hariç tut. Başlangıç testlerini çalıştır ve sonucu kaydet. Mevcut ekranın bağlantısız ve simülasyon RUNNING görüntülerini al.
2. Kesin tema allowlist'ini belirle. Tema dışı dosyaya ihtiyaç varsa o hedefi atla; kullanıcı onayı olmadan kapsam genişletme.
3. Küçük stil değişiklikleri yap, her aşamada gerçek Windows Qt penceresinde incele. Mevcut baslat.bat ile açılışı koru.
4. Önce/sonra ekran görüntülerini aynı pencere boyutu, DPI ve simülasyon değerleriyle karşılaştır. Çalışan uygulamayı yalnız mockup ile değerlendirme.
5. Mevcut test paketini değişiklik yapmadan yeniden çalıştır. Önceden başarılı testlerde regresyon varsa yalnız kendi tema değişikliklerini geri al veya düzelt.
6. Git diff ve SHA-256 karşılaştırmasıyla allowlist dışındaki kaynakların değişmediğini doğrula. Yeni varlıklar varsa listele. Test raporu ve ekran görüntülerini kaynak ağacı dışında ayrı teslim et; mevcut test raporunu değiştirme.

## 9. Kabul kriterleri

| ID | Zorunlu kontrol |
|---|---|
| S01 | Yalnız allowlist dosyaları değişti; diğer kaynak hash'leri aynı. |
| S02 | Mevcut otomatik testler aynı beklentilerle başarılı; skip ve önceden var olan hatalar ayrı raporlanır. |
| S03 | baslat.bat ile gerçek pencere açılır; bağlantısız güvenli başlangıç korunur. |
| S04 | SIM bağlantı, ARM, START, yük %50: 5 V, yaklaşık 114 mA, 0.568 W; referans %100: 3.300 V. |
| S05 | STOP, fiziksel stop, aşırı akım, sensör kesintisi, timeout, kopma, bozuk/yinelenen paket ve yerel mod davranışı değişmez. |
| S06 | Checkbox checked/unchecked, focus, disabled, hover, pressed durumları ayırt edilebilir. |
| S07 | STOP aktifken belirgin ve erişilebilir; klavye navigasyonu korunur. |
| S08 | 1024×600 ve 1280×720, farklı DPI değerlerinde taşma/kesilme yok. |
| S09 | Grafik sekmeleri, duraklatma, CSV ve olay günlüğü çalışır; veri ve birimler değişmez. |
| S10 | Logo değişmedi; ölçüm kartları ve tüm mevcut kontroller korunuyor. |
| S11 | Mevcut uzun süreli çalışma testi yeniden çalıştırılır; ölçülen performans ve önceki sonuç karşılaştırılır. |
| S12 | Gerçek STM32 erişimi yoksa fiziksel test NOT RUN olarak kalır. |

## 10. Teslimat

Sadece plan veya görsel konsept sunma: izin verilen tema dosyalarını gerçekten düzenle. Sonunda değişen dosya listesi, önce/sonra ekran görüntüleri, test komutları ve gerçek sonuçları, hash/diff doğrulaması, atlanan görsel hedefler ve nedenleri, yalnız kendi değişikliklerini geri alma talimatını ver. Çalıştırılmayan testi PASS yazma. Görsel iyileştirme uğruna işlevsel kod değişikliği gerektiğinde dur ve bunu ayrı öneri olarak bildir. Başarı ölçütü: aynı çalışan uygulama, daha iyi görsel kalite, sıfır yeni işlevsel regresyon.
