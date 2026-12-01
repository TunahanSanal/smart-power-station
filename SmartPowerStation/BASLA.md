# Smart Power Station — Aşama 4 + 5 (ADC/DMA ve PWM/RC)

Kaynak: Kullanıcının gönderdiği `SmartPowerStation(2).zip`. Aşama 0–3'te fiziksel olarak denenmiş USB CDC, LED, ESTOP, MODE ve durum makinesi korunarak genişletildi. Bu paket sadece STM32 projesidir; Python uygulamasında değişiklik yoktur. SPS v1 komutları ve 12 alanlı GET formatı aynıdır.

## 1. CubeIDE kurulumu

1. ZIP'i yeni bir klasöre çıkar. Mevcut çalışan GitHub sürümünü ve eski proje klasörünü koru.
2. Aynı isimli proje açık ise yeni workspace kullan: File > Switch Workspace > Other. File > Import > General > Existing Projects into Workspace; `SmartPowerStation` klasörünü seç, Finish.
3. `.ioc` ayarları ve üretilmiş C kaynakları güncellenmiştir. İlk açılışta **Generate Code yapma**; Project > Clean (gerekirse), ardından Build Project (Ctrl+B). Eski Debug objeleri bilerek ZIP'e konmamıştır. 0 errors beklenir; bu ortamda ARM GCC/CubeIDE yok, gerçek hedef derleme/link yapılmadı.
4. ST-Link üzerinden flash et. Kartı USB-C ile beslerken ST-Link besleme çıkışını paralel bağlama. Yalnız doğru SWDIO/SWCLK/GND ve modele uygun VTref bağlantısı. Çalışan önceki programlama yöntemini koru. Debug main() başında duruyorsa F8 (Resume).
5. PC uygulamasında mevcut USB CDC/COM portuna bağlan. HELLO yine `seq,OK,SPS,1` döndürür. ST-Link programlayıcıdır, veri USB-C'den gider.

## 2. Donanım — önce Aşama 4, sonra Aşama 5

Her bağlantı değişikliğinde USB ve ST-Link beslemesini kes. Harici 5 V, INA219, OLED, MOSFET ve yük bağlama. Aşama 2/3'ün LED ve buton/jumper bağlantılarını koru. PA6 GPIO low, TIM3_CH1 başlatılmıyor.

### Aşama 4 — RV1

- 10 kΩ lineer potun dış uçları 3V3 ve ortak GND, orta uç (wiper) PA0 (A0).
- Enerji kapalıyken dış uçların toplam direncini kontrol et. LED'lerde kullanılan seri dirençleri değiştirme.
- Aşama 5 henüz kurulmadıysa PA1'i geçici 10 kΩ üzerinden GND'ye bağlamak, boşta ADC girişini önler. Bu sırada PA7'ye hiçbir şey bağlama ve referans PWM'ini %0 bırak. Aşama 5'te geçici PA1 direncini sök.
- Potu çevirirken GUI'deki fiziksel limit, DISARMED durumunda bile güncellenmeli. Potun ölçüm zinciri, gerçek akım koruması değildir; yük hâlâ sanal.

| Nominal PA0 | ADC ham (yaklaşık) | Limit (yaklaşık) |
|---|---:|---:|
| 0 V | 0 | 0 mA |
| 0.825 V | 1024 | 62–63 mA |
| 1.650 V | 2048 | 125 mA |
| 2.475 V | 3071 | 187–188 mA |
| 3.300 V | 4095 | 250 mA |

Multimetre ile PA0-GND ölç. `adc_pot_raw` ve `adc_ref_raw` statik volatile değişkenleri CubeIDE Live Expressions/Expressions içinde gözlenebilir (debug durdurulursa zamanlama geçersiz olur). Gerçek VDDA 3.3 V nominalinden farklı olabilir; limit rasyometrik, ref_mV hesabı nominal 3300 mV. Ölçülen VDDA'yı kullanarak karşılaştır.

### Aşama 5 — R4/C1

```
PA7 (A7) ---- R4 10k ----+---- PA1 (A1)
                        |
                       C1 1uF (tercihen seramik, kutupsuz)
                        |
                       GND
```

PA1, direncin PWM çıkışı tarafına değil, kondansatörün üst ucuna bağlanır. C1'in diğer ucu GND. Geçici PA1-GND direnci varsa kaldır; kalırsa gerilim bölücü oluşturur. RC düğümüne harici besleme veya yük bağlama. Multimetre DC V modunda, siyah prob GND, kırmızı PA1. Önce besleme kapalıyken hatları kontrol et.

ARM -> START -> SET_REF Apply; SET_LOAD %0 bırak. Her noktadan sonra 100–200 ms bekle. Nominal RC tau=10 ms, fc=15.9 Hz. PWM 10 kHz; %50 ideal ripple yaklaşık 8.25 mVpp. Multimetre ortalamayı, ADC ise örneklenen gerçek düğümü okur; senkron örnekleme ve VDDA toleransı fark yaratabilir.

| PWM | CCR2 | Nominal PA1 |
|---:|---:|---:|
| 0% | 0 | 0 V |
| 25% | 2400 | 0.825 V |
| 50% | 4800 | 1.650 V |
| 75% | 7200 | 2.475 V |
| 100% | 9600 | 3.300 V |

STOP: CCR2=0 hemen, PA7 aktif LOW, PA1 kondansatör üzerinden üstel olarak boşalır. 100 ms sonra yaklaşık sıfır beklenir. ESTOP, LOCAL moda geçiş, watchdog ve link değişiminde de referans kesilir. CLEAR otomatik tekrar başlatmaz. Yazılım watchdog'u 2 s, bağımsız donanım IWDG değildir.

## 3. Teknik değişiklikler

- `Core/Src/app.c`: ADC1 circular DMA başlatılır, 32 adet halfword tampon (16 PA0/PA1 çifti). Her yarım/tam DMA callback'inde tamamlanmış sekiz çift ortalanır. Atomik snapshot ile PA0 -> 0–250 mA, PA1 -> 0–3300 mV. 1 kHz TIM2 TRGO ile örnekleme. Yaklaşık 8 ms snapshot güncellemesi. DMA başlamadan TIM2 başlatılmaz.
- ADC tazeliği 100 ms. İlk örnek gelmeden ARM engellenir; veri kesilirse fault bit 8, valid=0 ve PWM kesilir. Taze veri geri gelirse CLEAR mümkün; HAL ADC/DMA hatası (overrun dahil) reboot gerektirir. Floating analog giriş veya kopuk potu otomatik teşhis etmez. GUI'nin eski bit 8 açıklamasında I2C de geçebilir; bu aşamada ADC hatasıdır.
- TIM3_CH2 PA7 AF2 10 kHz PWM1, 0..1000 permille -> CCR2 0..9600. Preload, güvenli kapatma için zero compare + UG update. EXTI acil stop ve ADC hata callback'i referansı hemen sıfırlar. PA6 GPIO push-pull LOW, CH1 başlatılmaz. Komutlar mevcut RUNNING/REMOTE interlock'undan geçer.
- `Core/Src/adc.c`, `.ioc`: kullanılmayan injected conversion ayarları kaldırıldı, EOC sequence ve ADC global IRQ eklendi. ADC clock /4, 12 bit, 144 cycle, regular ranks ve DMA yapılandırması aynen korundu. TIM2/TIM3 clock ve pin atamaları değişmedi.
- `Core/Src/stm32f4xx_it.c`, `Core/Inc/stm32f4xx_it.h`: ADC_IRQHandler HAL ADC handler'a yönlendirilir.
- USB, main.c, GPIO, TIM, DMA, I2C kaynakları ve HAL kütüphanesi orijinaldir. Python dosyaları değiştirilmedi.

## 4. Ölçüm kapsamı ve kalan işler

Bu firmware **karma telemetri** üretir: PA0 limit ve PA1 ref ölçümleri gerçek; 5 V bus, yük akımı, güç, enerji ve yük duty simülasyondur. GUI'nin USB CDC/Real etiketi yalnız bağlantıyı ifade eder. SPS v1 tek `valid` bitine sahiptir ve bu aşamada ADC snapshot tazeliği için kullanılır; sentetik akım/güç fiziksel ölçüm değildir. Bu nedenle gerçek güç ölçümü veya aşırı akım koruması olarak raporlanmamalıdır. Pot limiti gerçek yük kesmesini henüz sürmez. OLED, INA219, MOSFET ve gerçek güç güvenliği sonraki aşamadır. Python'da etiket iyileştirmesi ileride önerilir; bu iki aşamanın kontrolü için protokol değişikliği gerekmez.

## 5. Doğrulama ve regresyon

`validation/host_results.txt`: gerçek app.c + PC GCC + taklit HAL/CDC ile 61 istek/cevap assertion'ı (19 GET). Orijinal Python `decode_response` ve `decode_get` bunları kabul etti. Host testleri ayrıca CH1'in açılmaması, PA6 GPIO low, ADC/DMA başlangıç sırası, DMA yarım/tam tampon, sekiz örnek ortalaması, PWM karşılaştırma değerleri, ESTOP, MODE, link reseti, stale, watchdog ve ADC error davranışını assert eder. AddressSanitizer/UndefinedBehaviorSanitizer host testi geçti. Gerçek ST HAL/CMSIS başlıkları ile değişen C dosyaları GCC syntax kontrolünden geçti (host mimarisi nedeniyle HAL başlıklarında 64-bit/32-bit uyarıları olabilir).

Tekrar host testi (GCC, Linux):

```sh
gcc -std=c11 -Wall -Wextra -Werror -Ivalidation/host -ICore/Inc Core/Src/app.c validation/host/test.c -o host_test
./host_test
```

**Fiziksel kart testi, CubeIDE ARM derleme/link, CubeMX yeniden kod üretimi ve osiloskop/multimetre doğrulaması bu ortamda yapılmadı.** Önce Aşama 4 testlerini bitir, sonra RC'yi kur. Her aşamadan sonra LED/ESTOP/MODE regresyonlarını tekrarla. ADC hatasında D2 yanar veya ARM reddedilirse kabloyu/rank/DMA ayarını ve CubeIDE Console'u kontrol et. Gerçek donanım PASS ancak kart üzerinde ölçülerek verilebilir.
