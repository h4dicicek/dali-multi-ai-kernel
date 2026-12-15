# 03 — Sistem Hakimiyet ve Anlatım Rehberi

Bu rehber, **Dali Multi-AI Kernel (`v1.1.0+`)** projesinde kurduğumuz tüm mimariyi, her parçanın ne işe yaradığını ve bu ürünü teknik veya teknik olmayan insanlara nasıl net bir şekilde anlatabileceğini tek yerde özetler.

---

## 1. Ürünü 30 Saniyede Nasıl Anlatırsın? (Asansör Konuşması)

> *"Bugün kod yazmak için Claude, hızlı işler için Gemini/Groq, matematik/muhakeme için DeepSeek, genel ve görsel işler için GPT/Gemini farklı alanlarda öne çıkıyor. Kullanıcılar hangi iş için hangi yapay zekayı seçeceğini bilmek zorunda kalıyor ve tek bir modele kilitleniyor. **Dali Multi-AI Kernel**, tek bir arayüz ve OpenAI uyumlu tek bir API arkasında çalışan açık kaynak bir **Çoklu Yapay Zeka Orkestrasyon Çekirdeği**. Kullanıcı sadece sorusunu soruyor veya görsel/belgesini yüklüyor; sistem görevin türünü, zorluğunu ve dosya içeriğini analiz edip en doğru modeli otomatik seçiyor, karmaşık görevlerde birden fazla yapay zekayı paralel sentezliyor veya denetliyor (Critic-Refiner) ve bir sağlayıcı hata verirse kullanıcı hissetmeden yedeğe geçiyor."*

**ChatGPT / Claude'dan farkı ne?**  
Tek bir şirketin modeline kilitli değil; bulut ve yerel (Ollama) tüm sağlayıcıların en güçlü yanlarını tek çalışma alanında birleştirir.

**OpenRouter'dan farkı ne?**  
OpenRouter'da hangi modeli kullanacağını yine geliştirici/kullanıcı seçer. Dali'de **sıfır seçimli karar motoru, çoklu paralel sentez, üretici+denetleyici (Critic-Refiner) doğrulama, görsel/PDF farkında yönlendirme ve devre kesici (Circuit Breaker)** çekirdeğin kalbindedir.

---

## 2. Bir İstek Geldiğinde Arka Planda Adım Adım Ne Olur?

```mermaid
flowchart LR
    U["Kullanıcı / API İsteği\n(Metin + Görsel / PDF / Kod)"] --> G["1. Güvenlik & SaaS Kapısı\n(25MB DoS Sınırı, Auth, Rate Limit, Bütçe)"]
    G --> C["2. Önbellek (TTL Cache)\nAynı soru+ek ise 0 ms / $0"]
    C --> A["3. Görev Analizörü\n(TR/EN 7 Kategori + Karmaşıklık)"]
    A --> R["4. SmartRouter\n(Yetenek + Hız + Maliyet + Vision/PDF + Sağlık)"]
    R --> O["5. Orkestrasyon & Gerçek Streaming\n(Tekli / Çoklu Sentez / Critic)"]
    O --> F["6. Otomatik Yedekleme\n(Circuit Breaker + Fallback)"]
    F --> M["7. Kalıcı Kayıt & Telemetri\n(SQLite Sohbet, Ekler & USD Maliyet)"]
```

---

## 3. Sistemdeki Tüm Özellikler ve Dosya Haritası

### A. Çekirdek Katmanı (`src/kernel/`) — Framework Bağımsız Beyin
1. **Veri Kontratları (`src/kernel/types.py`):**
   - `KernelRequest`, `KernelResponse`, `RoutingDecision`, `UsageMetrics`, `Attachment` (görsel/belge/PDF).
   - İstek başına en fazla 4 dosya, mesaj uzunluk ve `max_tokens <= 8192` üst sınırları.
2. **Sağlayıcılar & Gerçek Token Streaming (`src/kernel/providers/`, `src/kernel/factory.py`):**
   - Saf asenkron `httpx` (ortak `AsyncClient` bağlantı havuzu ile) üzerinde **OpenAI, Anthropic (Claude), Google Gemini, DeepSeek, Groq, OpenRouter ve yerel Ollama** + anahtarsız test için `MockProvider`.
   - `generate_stream()` ile tüm sağlayıcılardan gerçek zamanlı SSE token akışı ve multimodal payload desteği.
3. **Model Kayıt Defteri & Sigorta (`src/kernel/registry/` + `models.json`):**
   - **`models.json`:** Yetenek skorları, hız, fiyat, `supports_vision` ve `supports_pdf` profilleri kod dışında tutulur.
   - **`CircuitBreaker`:** Yalnızca geçici sunucu hatalarında (`429`, `5xx`, timeout) devreye girer; `4xx` istemci hataları sigortayı gereksiz yere attırmaz.
4. **Görev Analizörü & Karar Motoru (`src/kernel/router/`):**
   - **`TaskAnalyzer`:** Türkçe ve İngilizce sinyallerle 0 ms'de kategori ve karmaşıklık skoru çıkarır.
   - **`SmartRouter`:** Görsel/PDF eklerinde multimodal destekli modelleri önceliklendirir, `AUTO` modda otomatik vites değiştirir (`single` / `synthesize` / `critic`), istenirse doğrudan model sabitlemeyi (`preferred_model`) destekler.
5. **Orkestrasyon & Sentez (`src/kernel/orchestrator/`, `src/kernel/cache.py`):**
   - **`ResponseSynthesizer`:** Paralel sentez ve Critic-Refiner aşamalarında proje sistem talimatlarını, son sohbet geçmişini ve ekli dosyaları korur; `<candidate_response>` / `<draft_response>` XML sınırlarıyla dolaylı prompt injection'a karşı koruma sağlar.
   - **`TTLResponseCache`:** Kiracı (`tenant_id`), seçili model ve ek dosya özeti (`SHA-256`) bazında izole önbellek.

### B. Çalışma Alanı Arayüzü, SaaS & Güvenlik (`src/api/` & `src/saas/`)
1. **Çift Temalı (Koyu / Açık) Çalışma Alanı (`src/api/static/index.html`):**
   - **Projeler:** Oluşturma, düzenleme (`PATCH /v1/projects/{id}`), `.json` dışa/içe aktarma, `.md` indirme ve paylaşma.
   - **Sohbetler:** Gerçek zamanlı SSE akışı, **Durdur** (`AbortController`), **Yeniden Üret**, sohbet arama (`?q=`), çift tıkla yeniden adlandırma, proje bazlı veya genel **Tümünü Sil**, klavye kısayolları (`Ctrl+K`, `Ctrl+/`, `Esc`).
   - **Multimodal & Sağ Canlı Önizleme Paneli:** Tıkla, sürükle-bırak veya `Ctrl+V` ile görsel/PDF/kod yükleme; sağ panelde `sandbox="allow-scripts"` izole HTML/SVG canlı önizleme, kaynak indirme ve Yönlendirme Karar (X-Ray) raporu; zengin Markdown (tablo, numaralı liste, alıntı, güvenli link, kod renklendirme, SRI korumalı KaTeX matematik) ve **TR / EN** dil desteği.
2. **Üretim Güvenliği & Kalite:**
   - SHA-256 hash'li `ak_live_...` anahtarlar, bellek-sınırlı kayan pencere hız sınırlayıcı (`HTTP 429`), aylık USD bütçe kotası (`HTTP 402`), hem `Content-Length` hem `chunked` akışta 25 MB gövde sınırı (`HTTP 413`), MIME beyaz listesi, HTTP güvenlik başlıkları, non-root Docker (`HEALTHCHECK` dahil) ve **75+ otomatik test + GitHub Actions CI**.
