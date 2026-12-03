# AI Combining Tool (AI Orchestration Kernel)

Kullanıcının hangi yapay zeka modelini seçeceğini bilmesine gerek kalmadan, görevi analiz edip en verimli model(ler)i seçen, gerektiğinde birden fazla sağlayıcıyı paralel çalıştırıp yanıtlarını sentezleyen ve hata durumunda otomatik yedek modele geçen çoklu yapay zeka orkestrasyon çekirdeği ve API'si.

## Temel Yetenekler (MVP Hedefleri)

- **Akıllı Model Seçimi (Smart Routing):** Görev türüne, karmaşıklığa ve stratejiye göre en uygun modelin seçilmesi.
- **Çoklu Model Sentezi (Multi-Model Synthesis):** Farklı sağlayıcılardan paralel yanıt alıp tek bir rafine cevapta birleştirme.
- **Hata Toleransı (Fallback & Circuit Breaker):** Kesinti veya limit aşımı durumunda sıradaki sağlıklı sağlayıcıya kesintisiz geçiş.

## Dokümantasyon

- [01 — Gereksinim Analizi](docs/01-requirements.md)
- [ADR-001 — Çekirdek Odaklı Mimari](docs/adr/001-kernel-first-architecture.md)
