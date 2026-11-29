# Uygulama planı ve kararlar

1. Rev 1.1 ile ortak veri modellerini, satır ayrıştırıcıyı ve iki transportu kur.
2. Bağlantı iş parçacığında protokol işlemlerini, cihaz onayını ve STOP sırasını yönet. CSV yazımını ayrı iş parçacığında tut.
3. Kurumsal Qt arayüzünü, zaman grafiklerini ve simülasyon arıza panelini bağla.
4. Otomatik kabul testlerini, Windows başlatıcı testlerini ve uzun süreli simülasyonu çalıştır. Donanım doğrulamasını ayrıca raporla.

Wire formatı Bölüm 5 ile aynıdır. Sağlık kontrolü ve bekleyen komutların doğrulanması PC davranışıdır. Simülatör, özel bir wire komutu eklemeden, yalnız kendi transportunda arıza enjekte eder. Cihaz uptime'ı host monotonic süreyle karşılaştırılarak beklenmeyen geriye dönüş yeniden eşitleme sayılır. Bu ölçüm, wrap ile aynı bölgede tesadüf eden ve aynı tick ilerlemesini üreten bir reboot'u tek başına ayırt edemez.

Windows başlatıcısı Python Install Manager'ın otomatik yorumlayıcı kurulumunu yalnız başlatıcı işlemi için devre dışı bırakır. Geliştirme ortamı için Python 3.12.13 uv üzerinden sağlandı. [Python Windows belgeleri](https://docs.python.org/3/using/windows.html#envvar-PYTHON_MANAGER_AUTOMATIC_INSTALL)
