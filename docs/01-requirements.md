# 01 — Gereksinim Analizi (Requirements Specification)

> **Durum:** Taslak v0.1 (Faz 1)  
> **Vizyon:** İlk etapta sınırlı kullanıcı grubuna açılacak, orta-uzun vadede **SaaS** ürününe dönüşecek akıllı çoklu yapay zeka orkestrasyon platformu.

---

## 1. Problem Tanımı

Kullanıcılar ve geliştiriciler farklı yapay zeka sağlayıcıları (OpenAI, Anthropic, Google Gemini, DeepSeek, yerel modeller vb.) arasında hangi görevin hangi modelde daha iyi, hızlı veya ekonomik çalışacağını bilmek zorunda kalıyor. Ayrıca karmaşık görevlerde tek bir modelin yanıtı yetersiz veya yanlı olabiliyor; bir sağlayıcı kesintiye uğradığında ise tüm servis duruyor.

**Çözüm:** Kullanıcının isteğini analiz edip en uygun model(ler)i otomatik seçen, gerektiğinde birden fazla modeli paralel çalıştırıp yanıtlarını sentezleyen ve kesinti anında yedek modele geçen **çekirdek (kernel) tabanlı** bir orkestrasyon motoru ve bunu sunan tekil API.

---

## 2. Fonksiyonel Gereksinimler (MVP — Sürüm 1.0)

### FR-1: Akıllı Model Seçimi (Smart Routing)
- Sistem, gelen isteğin türünü (kodlama, muhakeme, analiz, yaratıcı metin, genel soru vb.) ve karmaşıklığını analiz edebilmelidir.
- Kayıtlı modellerin yetenek, hız ve maliyet profillerine göre en uygun aday model(ler)i puanlayıp seçebilmelidir.
- Kullanıcı strateji belirtebilmelidir (`auto`, `quality`, `fast`, `economy`, `synthesize`).
- Karar mekanizması şeffaf olmalıdır: hangi modelin **neden** seçildiği metadata olarak dönebilmelidir.

### FR-2: Çoklu Model Sentezi (Multi-Model Synthesis)
- Karmaşık veya özellikle sentez istenen görevlerde birden fazla farklı sağlayıcıdaki model **paralel** olarak çalıştırılabilmelidir.
- Elde edilen yanıtlar bir **Sentezleyici (Synthesizer)** katmanından geçirilerek çelişkiler ayıklanmalı, en güçlü kısımlar tek bir rafine cevapta birleştirilmelidir.
- Sentez sürecinde hangi modellerin katkı sağladığı takip edilebilmelidir.

### FR-3: Hata Toleransı ve Otomatik Yedekleme (Fallback & Resilience)
- Bir sağlayıcı zaman aşımı (timeout), hız sınırı (429) veya sunucu hatası (5xx) verdiğinde sistem, kullanıcıya hata döndürmeden sıradaki en uygun alternatif sağlayıcıya geçebilmelidir.
- Art arda hata veren sağlayıcılar **Circuit Breaker** ile geçici olarak devre dışı bırakılmalı, belirli bir süre sonra tekrar sağlık kontrolüne alınmalıdır.

### FR-4: Çoklu Sağlayıcı Soyutlaması
- OpenAI, Anthropic, Google Gemini ve OpenAI-uyumlu servisler (Groq, DeepSeek, Ollama vb.) tek bir ortak arayüz (`BaseProvider`) üzerinden çalışmalıdır.
- Geliştirme ve test süreçleri için gerçek API anahtarı gerektirmeyen bir `MockProvider` bulunmalıdır.

### FR-5: Birleşik API Katmanı (Faz 5)
- Çekirdek tamamlandıktan sonra FastAPI üzerinden:
  - Özel orkestrasyon endpoint'i (`POST /v1/orchestrate`)
  - OpenAI uyumlu endpoint (`POST /v1/chat/completions`)
  - Model ve sağlık durum endpoint'leri (`GET /v1/models`, `GET /health`)
  sunulacaktır.

---

## 3. Fonksiyonel Olmayan Gereksinimler (SaaS Hazırlığı)

### NFR-1: Çekirdek Bağımsızlığı (Kernel-First)
- İş mantığı (yönlendirme, sentez, fallback) HTTP/API katmanından tamamen bağımsız olmalıdır. Çekirdek tek başına Python kütüphanesi veya CLI olarak test edilebilmelidir.

### NFR-2: SaaS'a Hazır Veri Modeli (Multi-Tenancy & Metering Hazırlığı)
- İlk sürümde tam faturalandırma/auth yapılmasa bile, her istekte `request_id`, opsiyonel `tenant_id` / `user_id` taşınabilmeli; her çağrı (sentez alt çağrıları dahil) **token kullanımı, tahmini maliyet ve gecikme (latency)** metriklerini hesaplamalıdır.

### NFR-3: Güvenilirlik ve Test Edilebilirlik
- Çekirdek modülleri yüksek birim test kapsamına sahip olmalıdır (`pytest`).
- Kod kalitesi linter/formatter (`ruff`) ve tip kontrolü (type hints) ile korunmalıdır.

### NFR-4: Genişletilebilirlik
- Yeni bir yapay zeka sağlayıcısı veya yeni bir sentez stratejisi eklemek, mevcut çekirdek kodunu bozmadan yalnızca yeni bir sınıf/kayıt eklenerek yapılabilmelidir.

---

## 4. Kapsam Dışı (MVP Sonrası — Faz 2+ / SaaS Genişlemesi)

Aşağıdaki özellikler **bilinçli olarak** ilk çekirdek sürümünün dışında bırakılmıştır, ancak mimari bunlara kapıyı açık tutacaktır:
- Kullanıcı kayıt/giriş (Auth), API anahtarı üretimi ve yönetimi
- Veritabanı entegrasyonu (PostgreSQL) ve kullanım geçmişi saklama
- Kota, hız sınırlama (Rate Limiting) ve ödeme/faturalandırma (Stripe vb.)
- Web arayüzü / Yönetim paneli (Dashboard)
- Akıllı önbellekleme (Semantic Caching — Redis)
