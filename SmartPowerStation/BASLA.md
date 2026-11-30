# Smart Power Station - Faz 1 / USB CDC + STM32 sanal ölçümleri

Bu proje yüklediğiniz SmartPowerStation.zip üzerinden hazırlanmıştır. Python uygulamasının src/powerstation/protocol.py, simulator.py, models.py ve serial_transport.py kaynakları referans alınmıştır. Python dosyaları değiştirilmedi. Bu bir fiziksel sensör firmware'i değildir. Arayüzde USB CDC / Real seçeneği bağlantının gerçek olduğunu gösterir; 5 V, akım, güç, enerji ve referans değerleri sentetiktir. Fiziksel ölçüm gibi raporlamayın.

## Kurulum (Windows / STM32CubeIDE)
1. Mevcut projenizin yedeğini alın. ZIP'i yeni klasöre çıkarın. Aynı adlı eski proje workspace içinde açıksa kapatın veya yeni workspace seçin. Eski dosyaları silmeyin.
2. File > Import > General > Existing Projects into Workspace > Select root directory: çıkarılan SmartPowerStation klasörü > Finish.
3. Project > Build Project (Ctrl+B). İlk aşamada .ioc yeniden üretmeniz gerekmiyor. Console 0 errors göstermeli. Bu ortamda ARM GCC bulunmadığından hedef derleme/link ve fiziksel karta yükleme yapılmadı.
4. Kart USB-C'den beslenirken ST-Link SWDIO, SWCLK, GND bağlı olmalı. ST-Link'in besleme çıkışını paralel bağlamayın; varsa VTref modeline uygun bağlanır. 25 MHz fiziksel kristali teyit edin.
5. Debug as STM32 C/C++ Application veya Run as STM32 C/C++ Application. Debug modunda main() başında durursa Resume (F8). ST-Link flash içindir; USB-C uygulama haberleşmesi içindir.
6. Windows Aygıt Yöneticisi > Bağlantı Noktaları altında USB Serial Device (COMx) beklenir. Mevcut Python uygulamanızı baslat.bat ile açın; USB CDC seçin, doğru COM portu seçin, bağlanın. Başka terminal uygulamasına ihtiyaç yoktur. Host DTR/RTS kapalı açar; firmware DTR şart koşmaz. Baud ayarı CDC line coding 115200 8N1 ile uyumludur.

## Uygulama testi
- HELLO: `1,OK,SPS,1` (seq değişebilir). GET: DISARMED, 5000 mV, 0 mA, 0 mW, limit 250 mA, valid=1 (sanal model geçerli).
- ARM -> ARMED; START -> RUNNING. Load %50 -> 114 mA, 568 mW. Ref %100 -> yaklaşık 50-100 ms içinde 3300 mV. 50% sabit yükte 10 saniye yaklaşık 5682 mJ = 5.682 J.
- STOP -> DISARMED, load ve ref duty sıfır; referans sanal RC zaman sabiti 10 ms ile söner. RESET_E yalnızca DISARMED.
- Watchdog: Kart beslemesi devam ederken geçerli komut gelmezse 2 s sonra FAULT bit 2. Normal GUI disconnect STOP gönderirse watchdog değil DISARMED beklenir. USB reset/yeniden yapılandırma da disarm eder. CLEAR ardından yeniden ARM/START gerekir.
- Board LED yaklaşık 500 ms'de bir toggle. Dahili LED kart revizyonuna bağlıdır.
- Fiziksel stop ve mod girişleri pull-up ile hazırlanmıştır; butonlar henüz yok. Fiziksel yük bağlamayın. Sanal limit 250 mA sabit, gerçek ADC okunmaz. Simülasyon enjeksiyon paneli Python simülatörüne özgüdür, USB CDC modunda çalışması beklenmez.

## Değişiklikler
- Core/Inc/app.h, Core/Src/app.c: SPS v1, 1024 bayt RX ring, 128 bayt frame, duplicate cache, nonblocking CDC TX, state machine, virtual plant, energy, watchdog, stop/mode, TIM2 callback.
- Core/Src/main.c: SPS_Init ve SPS_Poll, USER CODE blokları.
- USB_DEVICE/App/usbd_cdc_if.c: RX hook, TX completion, class init/deinit hook, line coding ve NULL guard.
- SmartPowerStation.ioc, Core/Src/gpio.c, Core/Src/stm32f4xx_it.c, Core/Inc/stm32f4xx_it.h: PB0 EXTI0 NVIC eksikliği giderildi.
- TIM3 kanalları başlatılmaz, PA6/PA7 çalışma anında GPIO low olarak zorlanır. ADC DMA başlatılmaz, I2C sensör transferi yapılmaz. CubeMX ayarları sonraki faza hazır bırakıldı. Orijinal ADC'de gereksiz injected conversion ayarları ve EOC_SINGLE_CONV var; gerçek ölçüm fazından önce temizlenmeli. DMA Continuous Requests zaten ENABLE.
- Watchdog yazılımsal, bağımsız IWDG değil. Gerçek aşırı akım/stale sensör güvenliği henüz yok. Sabit 250 mA limit ve 22 ohm ideal modelde 227 mA azami akım nedeniyle normal komutlarla aşırı akım oluşmaz. Gerçek sensör kalibrasyonu ve PWM sürüşü ayrı fazdır.
- Protokol farkı: yeni HELLO aynı seq ile farklı komutun cache'ine rastlarsa güvenli oturum başlangıcı için kabul edilir. Geçersiz ASCII/NUL veya taşmış paketler atılır; tüm hata köşe durumları eşdeğerlik testinden geçirilmedi.

## Doğrulama
validation/host_results.txt: gerçek app.c, PC GCC ve taklit HAL/CDC ile 20 istek; Python'un özgün decode_response/decode_get fonksiyonlarıyla yanıt kontrolü. ARM derlemesi, USB enumeration, fiziksel timer/EXTI, Windows COM ve gerçek GUI entegrasyonu yapılmadı. Host testi yeniden çalıştırma (GCC):

```sh
gcc -std=c11 -Ivalidation/host -ICore/Inc Core/Src/app.c validation/host/test.c -o host_test
./host_test
```
