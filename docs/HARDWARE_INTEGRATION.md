# STM32F411CEU6 Black Pill entegrasyonu

## Bağlantı ve ölçüm

| İşlev | Pin |
|---|---|
| Native USB CDC | PA11 / PA12 |
| I²C1, INA219 ve SSD1306 | PB6 / PB7 |
| ADC pot ve RC referans | PA0 / PA1 |
| PWM yük ve PWM referans | PA6 / PA7 |
| Fiziksel stop ve mod | PB0 / PB1 |
| Yeşil ve kırmızı LED | PB12 / PB13 |

Tasarımın nominal yükü 5 V ve 22 Ω, tam yük akımı yaklaşık 227 mA'dır. RC referans geri okuması 0-3.3 V nominal referans PWM'den gelir. Pot limiti MCU'da 0-250 mA'dır ve gerçek modda GUI üzerinden yazılamaz. Referans kanalı, yük beslemesini kontrol eden bir regülatör olarak kullanılmaz.

## Firmware ekibiyle doğrulanacaklar

- SPS v1 satır, GET alan türleri, işaretli akım ve güç, ölçüm geçerliliği, seq, HELLO ve duplicate cache sözleşmesini aynı test vektörleriyle onaylayın. HELLO tekrarında cached ACK ile yeni oturumun ayrımını ve önceki latch bitlerinin nasıl korunduğunu doğrulayın.
- USB CDC ayırma/yeniden bağlama, sürücü tamponları, DTR/RTS, kart reseti ve BOOT → DISARMED geçişini kontrol edin. Native USB veri kablosu kullanın.
- Uygulanmış iki PWM duty'nin, ADC referans ölçümünün ve INA219 VIN− bus ölçümünün GET'e atomik girdiğini teyit edin. 0 değeri fiziksel bir ölçüm değeridir. Güç/enerji hesapları firmware'den tamamen çıkarılacaksa protokol sürümü veya geçerlilik semantiği ortaklaşa değiştirilmeli.
- Watchdog hedefi 2 s, sensör stale hedefi 200 ms ve aşırı ortalama akım için iki ardışık geçerli örnek hedefini ölçün. Stop, watchdog ve mode/stop kilitleri MCU'da kalmalıdır. Yerel modun GUI'de görünür bir telemetri alanı SPS v1 kapsamında bulunmaz.
- INA219/MOSFET tercihi ve öğretim üyesi teyidi ayrı ekip işidir. Firmware tarafında bir simülasyon modu varsa PWM çıkış kilidini kart üzerinde doğrulayın. Python simülasyonu fiziksel seri port açmaz.

## Saha test sırası

1. Yük beslemesi ayrıyken fiziksel stop düzeneğini ve kaynağın güvenli kapatma yolunu doğrulayın. Firmware sürümünü, kartı, seri portu ve test koşullarını kayda alın.
2. Windows'ta portu seçin ve HELLO/GET/STOP akışını izleyin. START olmadan PWM çıkmadığını, HELLO sonrası iki duty'nin sıfır olduğunu, farklı sürümde kontrol kilidini ve port kopmasında otomatik yeniden başlamadığını teyit edin.
3. Yük beslemesi ayrıyken osiloskopla sıfır duty, ARM/START geçişi, ayrı yük/referans kanalları ve STOP ölçümlerini yapın. GET veya SET beklerken STOP, kayıp ACK, USB kopması ve watchdog için ayrı ölçüm alın. Fiziksel butonun etkisini PC STOP gecikmesinden ayrı kaydedin.
4. Akımı sınırlandırılmış kaynak ve uygun yükle 0/25/50/75/100% duty testlerini yapın. DMM/ölçüm cihazı ile bus, RC referans ve ortalama akımı kıyaslayın. Pot limitini, overcurrent latch'i, CLEAR koşullarını ve fiziksel stop bırakılmadan restart engelini inceleyin. Ortalama akım koruması tepe akımı sınırlaması sağlamaz.
5. Sensör stale/I²C, RX taşması, fiziksel mod reddi ve yeniden bağlanma testlerini yineleyin. ACCEPT kayıtlarına fiziksel ölçüm ve gözlenen gecikmeleri ekleyin.

## Simülasyon sınırları

Yerel sim cihazı ideal 5 V / 22 Ω dirençli yük kullanır. PWM duty ile ortalama akım `(5/22) × D` A, güç `5 × Iavg`, referans hedefi `3.3 × Dref` V'tur. RC modeli 10 ms zaman sabitiyle üstel yaklaşır. Enerji gerçek monotonic süre üzerinden trapez integrali ile hesaplanır. Akım koruması 50 ms simülatör örnekleri üzerinden çalışır. Watchdog ve sensör stale olayları enjekte edilen saat ile belirlenen anlarda işlenir. Gürültü varsayılan kapalıdır. Donanımda INA219 shunt kaybı, PWM aliasing, bileşen toleransı ve termal davranış ölçülmelidir.
