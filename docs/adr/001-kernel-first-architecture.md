# ADR-001: Çekirdek Odaklı (Kernel-First) ve Sağlayıcıdan Bağımsız Mimari

- **Tarih:** 2026-12-03
- **Durum:** Kabul Edildi

## Bağlam

Proje, ilk aşamada küçük bir kullanıcı grubuna hizmet edecek, sonrasında bir SaaS ürününe dönüşecek çoklu yapay zeka orkestrasyon sistemidir. Sistemin temel değeri yalnızca API isteklerini iletmek değil; görevi analiz etmek, en doğru modeli seçmek, gerektiğinde birden fazla modeli sentezlemek ve kesintilere karşı yedekli çalışmaktır.

## Karar

1. **Kernel-First Tasarım:** Tüm iş mantığı (`src/kernel/`) web çatısından (FastAPI) tamamen ayrıştırılacaktır. API katmanı (`src/api/`) yalnızca HTTP isteklerini doğrulayıp çekirdeğe ileten ince bir adaptör olacaktır.
2. **Standart Sağlayıcı Sözleşmesi:** Tüm yapay zeka sağlayıcıları ortak bir asenkron arayüzü (`BaseProvider`) uygulayacaktır. Yeni bir sağlayıcı eklemek çekirdeğin yönlendirme veya sentez kodunu değiştirmeyi gerektirmeyecektir.
3. **Telemetri ve İzlenebilirlik İlk Günden Dahil:** İleride SaaS faturalandırma ve analitik altyapısına sorunsuz geçiş için her orkestrasyon yanıtı standart olarak token, maliyet, gecikme ve yönlendirme karar metriklerini taşıyacaktır.
4. **Teknoloji Seçimi:** Python 3.13 + FastAPI + Pydantic v2 + `httpx` (asenkron HTTP) + `pytest` + `ruff`.

## Sonuçlar

- **Artıları:** Çekirdek modülleri API sunucusu ayağa kalkmadan hızlıca test edilebilir; ileride CLI, kuyruk işçisi (worker) veya gRPC gibi farklı arayüzlerle aynı çekirdek kullanılabilir.
- **Dikkat Edilmesi Gerekenler:** Çekirdek ve API arasındaki veri modelleri (`types.py` vs `schemas.py`) net sınırlarla ayrılmalıdır; çekirdek içine FastAPI bağımlılığı sızdırılmamalıdır.
