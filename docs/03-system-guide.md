# 03 — Sistem Hakimiyet ve Anlatım Rehberi

Bu rehber, **AI Orchestration Kernel** projesinde bugüne kadar kurduğumuz tüm mimariyi, her parçanın ne işe yaradığını ve bu ürünü teknik veya teknik olmayan insanlara nasıl net bir şekilde anlatabileceğini tek yerde özetler.

---

## 1. Ürünü 30 Saniyede Nasıl Anlatırsın? (Asansör Konuşması)

> *"Bugün kod yazmak için Claude, hızlı işler için Gemini, matematik/muhakeme için DeepSeek, genel işler için GPT daha iyi. Kullanıcılar hangi iş için hangi yapay zekayı seçeceğini bilmek zorunda kalıyor ve tek bir modele bağlı kalıyor. Bizim kurduğumuz sistem, tek bir arayüz ve tek bir API arkasında çalışan akıllı bir **Yapay Zeka Orkestrasyon Çekirdeği**. Kullanıcı sadece sorusunu soruyor; sistem görevin türünü ve zorluğunu analiz edip en verimli modeli otomatik seçiyor, zor sorularda birden fazla yapay zekayı paralel çalıştırıp cevaplarını sentezliyor ve bir sağlayıcı çökerse kullanıcı hissetmeden yedeğe geçiyor."*

**ChatGPT / Claude'dan farkı ne?**  
Tek bir şirketin modeline kilitli değil; tüm sağlayıcıların en güçlü yanlarını tek çatı altında birleştirir.

**OpenRouter'dan farkı ne?**  
OpenRouter'da hangi modeli kullanacağını yine geliştirici/kullanıcı seçer. Bizim çekirdeğimizde **karar motoru, çoklu sentez (Mixture-of-Agents), üretici+denetleyici (Critic-Refiner) doğrulama ve maliyet/hız optimizasyonu** sistemin kalbindedir.

---

## 2. Bir İstek Geldiğinde Arka Planda Adım Adım Ne Olur?

```mermaid
flowchart LR
    U["Kullanıcı / API İsteği"] --> G["1. Güvenlik & SaaS Kapısı\n(Auth, Rate Limit, Bütçe)"]
    G --> C["2. Önbellek (TTL Cache)\nAynı soruysa 0 ms / $0"]
    C --> A["3. Görev Analizörü\n(Kod, Matematik, Mimari, Hızlı Soru)"]
    A --> R["4. Akıllı Karar Motoru\n(Yetenek + Hız + Maliyet + Sağlık)"]
    R --> O["5. Orkestrasyon\n(Tekli / Çoklu Sentez / Critic)"]
    O --> F["6. Otomatik Yedekleme\n(Circuit Breaker + Fallback)"]
    F --> M["7. Maliyet & Geçmiş Kaydı\n(SQLite Metering)"]
```

---

## 3. Sistemdeki Tüm Özellikler ve Dosya Haritası

### A. Çekirdek Katmanı (`src/kernel/`) — API'den Bağımsız Beyin
1. **Ortak Veri Kontratları (`src/kernel/types.py`):**
   - Tüm sistemin konuştuğu ortak dil (`KernelRequest`, `KernelResponse`, `RoutingDecision`, `UsageMetrics`).
   - Her istekte girdi üst sınırları (`max_tokens <= 8192`, mesaj uzunluk limiti) uygulanır.
2. **Sağlayıcı Katmanı (`src/kernel/providers/`):**
   - `BaseProvider` ortak sözleşmesi sayesinde **OpenAI, Anthropic (Claude), Google Gemini, DeepSeek, Groq, OpenRouter ve yerel Ollama** tek bir standart arayüzle çalışır.
   - Gerçek anahtar yokken test için `MockProvider` devreye girer.
3. **Model Kayıt Defteri & Sigorta (`src/kernel/registry/` + `models.json`):**
   - **`models.json`:** Tüm modellerin yetenek skorları, hızları ve 1000 token başı maliyetleri kod dışında tutulur. Yeni model çıktığında Python kodu değiştirmeden güncellenir.
   - **`CircuitBreaker` (Sigorta):** Bir sağlayıcı art arda hata verirse sigorta atar (`OPEN`), trafik anında sağlıklı diğer sağlayıcılara kayar; bekleme süresi dolunca (`HALF_OPEN`) tekrar test edilir.
4. **Görev Analizörü & Karar Motoru (`src/kernel/router/`):**
   - **`TaskAnalyzer`:** Soruyu 0 ms'de analiz edip 7 kategoriden birine (`coding`, `math`, `reasoning`, `analysis`, `creative`, `fast_qa`, `general`) ayırır ve 0–1 arası karmaşıklık skoru üretir.
   - **`SmartRouter`:** Modelleri yetenek, hız ve maliyet verimliliğine göre puanlar; seçimin nedenini şeffaf bir raporla (`RoutingDecision`) döndürür.
5. **Orkestrasyon & Sentez (`src/kernel/orchestrator/`):**
   - **Tekli Akıllı Yönlendirme + Fallback:** En yüksek puanlı modeli çağırır; 429/timeout/5xx alırsa kullanıcıya hata vermeden sıradaki modele geçer.
   - **Çoklu Paralel Sentez (`synthesize`):** Farklı sağlayıcılardaki 2 modeli aynı anda (`asyncio.gather`) çalıştırır, çelişkileri ayıklayıp en güçlü kısımları tek rafine cevapta birleştirir. Biri çökerse hayatta kalanla devam eder.
   - **Üretici + Denetleyici (`critic`):** 1. model taslağı üretir, farklı sağlayıcıdaki 2. model bunu eleştirip hataları düzelterek nihai yanıtı üretir.
   - **Önbellek (`TTLResponseCache`):** Aynı kiracının tekrar eden soruları bellekten 0 ms ve `$0.00` maliyetle döner (kiracılar arası izolasyonludur).

### B. SaaS & Güvenlik Katmanı (`src/saas/` & `src/api/`)
1. **API Anahtarı & Kimlik Doğrulama:** `ak_live_...` anahtarları 256-bit rastgele üretilir; SQLite'ta yalnızca **SHA-256 hash** saklanır.
2. **Hız Sınırlama (Sliding-Window Rate Limiter):** Her kiracı için dakikada istek limiti (`HTTP 429`) ve yönetici uç noktaları için IP bazlı brute-force koruması.
3. **Gerçek Maliyet & Aylık Bütçe Kotası:** Her çağrının gerçek USD maliyeti `models.json` fiyatından hesaplanır; aylık bütçesini aşan kiracıya `HTTP 402 Payment Required` döner.
4. **OpenAI SDK Uyumluluğu & Streaming (SSE):** `/v1/chat/completions` uç noktası mevcut OpenAI SDK'larıyla doğrudan çalışır ve `stream: true` destekler.
5. **Üretim Güvenliği (v0.4.2):** Stored XSS koruması, SQLite thread kilidi + WAL, HTTP güvenlik başlıkları (`X-Frame-Options`, `nosniff`, `Referrer-Policy`), `X-Request-ID` doğrulaması, yapılandırılmış JSON loglama, üretimde gizli `/docs` ve 49 otomatik birim/güvenlik testi + GitHub Actions CI.
