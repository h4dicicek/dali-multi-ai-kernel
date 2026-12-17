    const ICONS = {
      inbox: `<svg class="ico" viewBox="0 0 24 24"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11L2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></svg>`,
      folder: `<svg class="ico" viewBox="0 0 24 24"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/></svg>`,
      chat: `<svg class="ico" viewBox="0 0 24 24"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg>`,
      x: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M18 6L6 18M6 6l12 12"/></svg>`,
      sparkles: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M12 3l1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3z"/></svg>`,
      sliders: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6"/></svg>`,
      copy: `<svg class="ico ico-sm" viewBox="0 0 24 24"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`,
      check: `<svg class="ico ico-sm" viewBox="0 0 24 24"><polyline points="20 6 9 17 4 12"/></svg>`,
      chevron: `<svg class="ico ico-sm" viewBox="0 0 24 24"><polyline points="6 9 12 15 18 9"/></svg>`,
      code: `<svg class="ico" viewBox="0 0 24 24"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>`,
      layers: `<svg class="ico" viewBox="0 0 24 24"><polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/></svg>`,
      zap: `<svg class="ico" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`,
      cpu: `<svg class="ico" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>`,
      file: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>`,
      eye: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/></svg>`,
      panel: `<svg class="ico ico-sm" viewBox="0 0 24 24"><rect x="3" y="3" width="18" height="18" rx="2"/><line x1="15" y1="3" x2="15" y2="21"/></svg>`,
      dots: `<svg class="ico ico-sm" viewBox="0 0 24 24"><circle cx="12" cy="5" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.5" fill="currentColor" stroke="none"/><circle cx="12" cy="19" r="1.5" fill="currentColor" stroke="none"/></svg>`,
      share: `<svg class="ico ico-sm" viewBox="0 0 24 24"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/></svg>`,
      download: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>`,
      trash: `<svg class="ico ico-sm" viewBox="0 0 24 24"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/></svg>`,
      refresh: `<svg class="ico ico-sm" viewBox="0 0 24 24"><polyline points="23 4 23 10 17 10"/><path d="M20.49 15a9 9 0 1 1-2.12-9.36L23 10"/></svg>`,
      edit: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>`,
      sun: `<svg class="ico ico-sm" viewBox="0 0 24 24"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>`,
      moon: `<svg class="ico ico-sm" viewBox="0 0 24 24"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`,
      pin: `<svg class="ico ico-sm" viewBox="0 0 24 24"><line x1="12" y1="17" x2="12" y2="22"/><path d="M5 17h14v-1.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V6h1a2 2 0 0 0 0-4H8a2 2 0 0 0 0 4h1v4.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24Z"/></svg>`,
    };

    const I18N = {
      tr: {
        newChat: "Yeni Sohbet",
        projects: "Projeler",
        allChats: "Tüm Sohbetler",
        conversations: "Geçmiş Sohbetler",
        usageMenu: "Kullanım & Maliyet",
        adminMenu: "Yönetici Anahtarları",
        keyMenu: "API Anahtarı",
        placeholder: "Ne sormak istersin? Sistem en uygun yapay zekayı otomatik seçer...",
        autoActive: "Tam Otomatik Seçim aktif",
        manualMode: "Manuel mod:",
        send: "Gönder",
        stop: "Durdur",
        stoppedMsg: "Yanıt durduruldu",
        sending: "Yanıtlanıyor...",
        advModeLabel: "Yönlendirme Modu (Gelişmiş)",
        optAuto: "Otomatik (Önerilen)",
        optQuality: "En Yüksek Kalite",
        optFast: "En Hızlı",
        optEconomy: "En Ekonomik",
        optSynth: "Çoklu Sentez",
        optCritic: "Denetimli (Critic)",
        welcomeTitle: "Sadece sorunu sor, gerisini çekirdeğe bırak.",
        welcomeDesc: "Hangi yapay zekayı seçeceğini düşünmene gerek yok. Sistem sorunun zorluğuna göre en doğru modeli seçer, gerekirse birden fazla yapay zekayı sentezler.",
        createProjectTitle: "Yeni Proje Oluştur",
        projName: "Proje Adı",
        projDesc: "Kısa Açıklama (opsiyonel)",
        projSys: "Proje Talimatı / Sistem Prompt'u (opsiyonel)",
        save: "Oluştur",
        statReqs: "Toplam İstek",
        statTokens: "Toplam Token",
        statCost: "Maliyet (USD)",
        statLat: "Ort. Süre",
        colTime: "Zaman",
        colCat: "Kategori",
        colModels: "Modeller",
        colCost: "Maliyet",
        colLat: "Süre",
        load: "Listele",
        keyName: "Ad",
        createKey: "Yeni Anahtar Oluştur",
        bearerHint: "SaaS kimlik doğrulaması açıksa Bearer anahtarını gir:",
        done: "Tamam",
        noConvs: "Henüz sohbet yok.",
        details: "Detaylar",
        copy: "Kopyala",
        copied: "Kopyalandı",
        thinking: "En uygun yapay zeka seçiliyor...",
        providersActive: "sağlayıcı aktif",
        modeSingle: "Tekli Optimal",
        modeSynth: "Çoklu Sentez",
        modeCritic: "Denetimli",
        attach: "Ekle",
        sidePanel: "Önizleme",
        sidePanelTitle: "Önizleme & Çalışma Paneli",
        tabPreview: "Önizleme",
        tabCode: "Kaynak",
        tabDetails: "Karar & Detay",
        download: "İndir",
        preview: "Önizle",
        openPanel: "Panelde Aç",
        dropHint: "Görsel veya belgeyi buraya bırak",
        spEmpty: "Bir kod bloğunda 'Önizle'ye, bir yanıtın altında 'Panelde Aç'a veya eklediğin bir dosyaya tıklayarak burada görüntüleyebilirsin.",
        maxFilesErr: "En fazla 4 dosya ekleyebilirsin.",
        fileTooLargeErr: "Dosya boyutu sınırı aşıldı (görsel/PDF max 5 MB, metin max 1 MB).",
        unsupportedFileErr: "Desteklenmeyen dosya türü:",
        attachDefaultPrompt: "Eklenen dosyaları incele ve analiz et.",
        clearAll: "Tümünü Sil",
        confirmClearAll: "Tüm geçmiş sohbetleri kalıcı olarak silmek istediğine emin misin?",
        confirmClearProjectChats: "Bu projedeki tüm sohbetleri kalıcı olarak silmek istediğine emin misin?",
        clearedChats: "sohbet silindi",
        projShare: "Paylaş / Özet Kopyala",
        projEdit: "Projeyi Düzenle",
        editProjectTitle: "Projeyi Düzenle",
        saveChanges: "Kaydet",
        toastUpdated: "Proje güncellendi",
        authRequiredToast: "API anahtarı gerekli (401)",
        projExportJson: "Dışa Aktar (.json)",
        projDownloadMd: "İndir (.md)",
        projDelete: "Projeyi Sil",
        confirmDeleteProject: "Bu projeyi silmek istediğine emin misin?",
        toastCopiedShare: "Proje özeti panoya kopyalandı",
        toastExported: "Proje indirildi",
        toastImported: "Proje içe aktarıldı",
        toastImportErr: "Geçersiz proje JSON dosyası",
        searchChats: "Sohbetlerde ara... (Ctrl+/)",
        renamePrompt: "Yeni sohbet başlığı:",
        renameBtnTitle: "Yeniden Adlandır",
        deleteBtnTitle: "Sil",
        routingSummaryTitle: "Yönlendirme Özeti",
        modelScoresTitle: "Model Puanları",
        candidatesTitle: "Aday & Taslak Yanıtları Karşılaştır",
        roleProducer: "Taslak Üretici",
        roleCritic: "Denetleyici",
        roleCandidate: "Aday Model",
        sysModalTitle: "Sistem, Sağlayıcı & Model Durumu",
        discoverOllama: "Ollama Modellerini Tara",
        sysColCaps: "Özellikler",
        sysColSpeed: "Hız / Canlı EMA",
        ollamaDiscovered: "yerel model bulundu",
        pinBtnTitle: "Sabitle / Kaldır",
        exportChat: ".md",
        editMsg: "Düzenle",
        editMsgPrompt: "Mesajı düzenle ve yeniden gönder:",
        chatExported: "Sohbet indirildi (.md)",
        regenerate: "Yeniden Üret",
        regenerating: "Yeniden üretiliyor...",
      },
      en: {
        newChat: "New Chat",
        projects: "Projects",
        allChats: "All Chats",
        conversations: "Recent Chats",
        usageMenu: "Usage & Cost",
        adminMenu: "Admin Keys",
        keyMenu: "API Key",
        placeholder: "Ask anything — the kernel automatically picks the optimal AI...",
        autoActive: "Full Auto-Routing active",
        manualMode: "Manual mode:",
        send: "Send",
        stop: "Stop",
        stoppedMsg: "Response stopped",
        sending: "Thinking...",
        advModeLabel: "Routing Mode (Advanced)",
        optAuto: "Auto (Recommended)",
        optQuality: "Highest Quality",
        optFast: "Fastest",
        optEconomy: "Lowest Cost",
        optSynth: "Multi-AI Synthesis",
        optCritic: "Critic-Refiner",
        welcomeTitle: "Just ask. Let the kernel choose the best AI.",
        welcomeDesc: "No model picker clutter. The kernel analyzes task complexity, routes to the optimal model, or synthesizes multiple providers automatically.",
        createProjectTitle: "Create New Project",
        projName: "Project Name",
        projDesc: "Short Description (optional)",
        projSys: "Project Instructions / System Prompt (optional)",
        save: "Create",
        statReqs: "Total Requests",
        statTokens: "Total Tokens",
        statCost: "Cost (USD)",
        statLat: "Avg Latency",
        colTime: "Time",
        colCat: "Category",
        colModels: "Models",
        colCost: "Cost",
        colLat: "Latency",
        load: "Load",
        keyName: "Name",
        createKey: "Create API Key",
        bearerHint: "If SaaS auth is enabled, enter your Bearer API key:",
        done: "Done",
        noConvs: "No conversations yet.",
        details: "Details",
        copy: "Copy",
        copied: "Copied",
        thinking: "Selecting optimal AI...",
        providersActive: "providers active",
        modeSingle: "Single Optimal",
        modeSynth: "Multi-AI Synthesis",
        modeCritic: "Critic-Refiner",
        attach: "Attach",
        sidePanel: "Preview",
        sidePanelTitle: "Preview & Workspace Panel",
        tabPreview: "Preview",
        tabCode: "Source",
        tabDetails: "Decision & Details",
        download: "Download",
        preview: "Preview",
        openPanel: "Open Panel",
        dropHint: "Drop images or documents here",
        spEmpty: "Click 'Preview' on any code block, 'Open Panel' on a reply, or click an attached file to inspect it here.",
        maxFilesErr: "You can attach up to 4 files per message.",
        fileTooLargeErr: "File size limit exceeded (images/PDF max 5 MB, text max 1 MB).",
        unsupportedFileErr: "Unsupported file type:",
        attachDefaultPrompt: "Please inspect and analyze the attached file(s).",
        clearAll: "Clear All",
        confirmClearAll: "Are you sure you want to permanently delete all conversations?",
        confirmClearProjectChats: "Are you sure you want to permanently delete all conversations in this project?",
        clearedChats: "conversations deleted",
        projShare: "Share / Copy Summary",
        projEdit: "Edit Project",
        editProjectTitle: "Edit Project",
        saveChanges: "Save",
        toastUpdated: "Project updated",
        authRequiredToast: "API key required (401)",
        projExportJson: "Export (.json)",
        projDownloadMd: "Download (.md)",
        projDelete: "Delete Project",
        confirmDeleteProject: "Are you sure you want to delete this project?",
        toastCopiedShare: "Project summary copied to clipboard",
        toastExported: "Project downloaded",
        toastImported: "Project imported",
        toastImportErr: "Invalid project JSON file",
        searchChats: "Search chats... (Ctrl+/)",
        renamePrompt: "New chat title:",
        renameBtnTitle: "Rename",
        deleteBtnTitle: "Delete",
        routingSummaryTitle: "Routing Summary",
        modelScoresTitle: "Model Scores",
        candidatesTitle: "Compare Candidate & Draft Outputs",
        roleProducer: "Producer Draft",
        roleCritic: "Critic-Refiner",
        roleCandidate: "Candidate Model",
        sysModalTitle: "System, Provider & Model Status",
        discoverOllama: "Scan Ollama Models",
        sysColCaps: "Capabilities",
        sysColSpeed: "Speed / Live EMA",
        ollamaDiscovered: "local models found",
        pinBtnTitle: "Pin / Unpin",
        exportChat: ".md",
        editMsg: "Edit",
        editMsgPrompt: "Edit message and resubmit:",
        chatExported: "Conversation downloaded (.md)",
        regenerate: "Regenerate",
        regenerating: "Regenerating...",
      },
    };

    let lang = localStorage.getItem("ai_kernel_lang") || "tr";
    let theme = localStorage.getItem("ai_kernel_theme") || "dark";

    function applyTheme(nextTheme) {
      theme = nextTheme === "light" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", theme);
      localStorage.setItem("ai_kernel_theme", theme);
      const btn = document.getElementById("themeToggleBtn");
      if (btn) {
        btn.innerHTML = theme === "dark" ? ICONS.sun : ICONS.moon;
        btn.title = theme === "dark"
          ? (lang === "tr" ? "Açık temaya geç" : "Switch to light theme")
          : (lang === "tr" ? "Koyu temaya geç" : "Switch to dark theme");
      }
    }
    let projects = [];
    let conversations = [];
    let activeProjectId = null;
    let editingProjectId = null;
    let activeConversationId = null;
    let activeMessages = [];
    let pendingAttachments = [];
    let sidePanelOpen = false;
    let sidePanelTab = "preview";
    let sidePanelState = null;
    let activeAbortController = null;

    function t(k) { return (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k; }

    function escapeHtml(str) {
      return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
    }

    function renderKatexExpr(expr, displayMode) {
      if (window.katex) {
        try {
          return window.katex.renderToString(expr.trim(), {
            displayMode,
            throwOnError: false,
            strict: false,
          });
        } catch (_e) { /* fall through */ }
      }
      return escapeHtml(expr.trim());
    }

    function highlightCode(rawCode, lang) {
      const escaped = escapeHtml(rawCode);
      const l = (lang || "").toLowerCase();
      if (l === "text" || l === "txt" || l === "plain") return escaped;
      const tokenRe = /(\/\/[^\n]*|\/\*[\s\S]*?\*\/|#[^\n]*|&quot;(?:\\.|[^&]|&(?!quot;))*?&quot;|&#39;(?:\\.|[^&]|&(?!#39;))*?&#39;|`[^`]*`|\b(?:def|class|return|async|await|import|from|as|if|elif|else|for|while|try|except|finally|with|yield|lambda|pass|raise|const|let|var|function|export|default|new|this|typeof|interface|type|SELECT|FROM|WHERE|JOIN|INSERT|INTO|VALUES|UPDATE|DELETE|CREATE|TABLE|ORDER|BY|GROUP|LIMIT|AND|OR|NOT|NULL|True|False|None|true|false|null|undefined)\b|\b\d+(?:\.\d+)?\b)/g;
      return escaped.replace(tokenRe, (m) => {
        if (m.startsWith("//") || m.startsWith("/*") || m.startsWith("#")) {
          return `<span class="tok-cmt">${m}</span>`;
        }
        if (m.startsWith("&quot;") || m.startsWith("&#39;") || m.startsWith("`")) {
          return `<span class="tok-str">${m}</span>`;
        }
        if (/^\d/.test(m)) {
          return `<span class="tok-num">${m}</span>`;
        }
        return `<span class="tok-kw">${m}</span>`;
      });
    }

    function renderMarkdown(text) {
      const tokens = [];
      const stash = (html) => {
        const i = tokens.length;
        tokens.push(html);
        return `@@TOK_${i}@@`;
      };

      let raw = String(text || "");

      // 1. Stash fenced code blocks with built-in XSS-safe syntax highlighting
      raw = raw.replace(/```(\w*)\n([\s\S]*?)```/g, (_, langTag, code) => {
        const cleanLang = (langTag || "text").toLowerCase();
        return stash(
          `<div class="code-wrap" data-lang="${escapeHtml(cleanLang)}"><span class="code-lang">${escapeHtml(cleanLang)}</span><div class="code-actions"><button type="button" class="code-preview-btn">${escapeHtml(t("preview"))}</button><button type="button" class="code-copy-btn">${escapeHtml(t("copy"))}</button></div><pre><code>${highlightCode(code, cleanLang)}</code></pre></div>`
        );
      });

      // 2. Stash display math ($$...$$ and \[...\])
      raw = raw.replace(/\$\$([\s\S]+?)\$\$/g, (_, expr) =>
        stash(`<div class="math-display">${renderKatexExpr(expr, true)}</div>`)
      );
      raw = raw.replace(/\\\[([\s\S]+?)\\\]/g, (_, expr) =>
        stash(`<div class="math-display">${renderKatexExpr(expr, true)}</div>`)
      );

      // 3. Stash inline math ($...$ and \(...\))
      raw = raw.replace(/\$([^\n$]+?)\$/g, (_, expr) =>
        stash(renderKatexExpr(expr, false))
      );
      raw = raw.replace(/\\\((.+?)\\\)/g, (_, expr) =>
        stash(renderKatexExpr(expr, false))
      );

      // 4. Escape remaining HTML safely
      let safe = escapeHtml(raw);

      // 5. Inline code & safe Markdown links (http/https only)
      safe = safe.replace(/`([^`]+)`/g, (_, c) => stash(`<code>${c}</code>`));
      safe = safe.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) =>
        stash(`<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`)
      );

      // 6. Markdown tables
      safe = safe.replace(
        /(?:^\|.+\|\n\|[\s:|-]+\|\n(?:\|.+\|(?:\n|$))+)/gm,
        (tableBlock) => {
          const rows = tableBlock.trim().split("\n").map((r) =>
            r.trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim())
          );
          if (rows.length < 2) return tableBlock;
          const headHtml = rows[0].map((h) => `<th>${h}</th>`).join("");
          const bodyHtml = rows.slice(2).map((r) =>
            `<tr>${r.map((c) => `<td>${c}</td>`).join("")}</tr>`
          ).join("");
          return stash(`<div class="md-table-wrap"><table class="md-table"><thead><tr>${headHtml}</tr></thead><tbody>${bodyHtml}</tbody></table></div>`);
        }
      );

      // 7. Blockquotes (&gt; ...)
      safe = safe.replace(/(?:^&gt;\s?.+(?:\n|$))+/gm, (bq) => {
        const inner = bq.trim().replace(/^&gt;\s?/gm, "").replace(/\n/g, "<br />");
        return stash(`<blockquote>${inner}</blockquote>`);
      });

      // 8. Headings, bold, italic
      safe = safe.replace(/^###\s+(.+)$/gm, "<h3>$1</h3>");
      safe = safe.replace(/^##\s+(.+)$/gm, "<h2>$1</h2>");
      safe = safe.replace(/^#\s+(.+)$/gm, "<h1>$1</h1>");
      safe = safe.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      safe = safe.replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, "$1<em>$2</em>");

      // 9. Ordered lists (1. ...) and unordered lists (- / *)
      safe = safe.replace(/(?:^\s*\d+\.\s+.+(?:\n|$))+/gm, (olBlock) => {
        const items = olBlock.trim().split("\n").map((l) =>
          `<li>${l.replace(/^\s*\d+\.\s+/, "")}</li>`
        ).join("");
        return stash(`<ol>${items}</ol>`);
      });
      safe = safe.replace(/(?:^\s*[-*]\s+.+(?:\n|$))+/gm, (ulBlock) => {
        const items = ulBlock.trim().split("\n").map((l) =>
          `<li>${l.replace(/^\s*[-*]\s+/, "")}</li>`
        ).join("");
        return stash(`<ul>${items}</ul>`);
      });

      safe = safe
        .split(/\n{2,}/)
        .map((p) => {
          const trimmed = p.trim();
          if (
            trimmed.startsWith("<h") ||
            trimmed.startsWith("<ul>") ||
            trimmed.startsWith("<ol>") ||
            trimmed.startsWith("@@TOK_")
          ) {
            return trimmed;
          }
          return `<p>${trimmed.replace(/\n/g, "<br />")}</p>`;
        })
        .join("");

      tokens.forEach((html, i) => {
        safe = safe.replace(`@@TOK_${i}@@`, html);
      });
      return safe;
    }

    function authHeaders() {
      const h = { "Content-Type": "application/json" };
      const k = document.getElementById("apiKeyInput").value.trim() || sessionStorage.getItem("ai_kernel_bearer") || "";
      if (k) h["Authorization"] = `Bearer ${k}`;
      return h;
    }

    function checkAuthPrompt(res) {
      if (res && res.status === 401) {
        showToast(t("authRequiredToast"));
        openModal("keyModal");
        return true;
      }
      return false;
    }

    function adminHeaders() {
      return { "Content-Type": "application/json", "X-Admin-Key": document.getElementById("adminKeyInput").value.trim() };
    }

    function modeLabel(mode) {
      if (mode === "synthesize") return t("modeSynth");
      if (mode === "critic") return t("modeCritic");
      return t("modeSingle");
    }

    function applyTranslations() {
      document.documentElement.lang = lang;
      document.querySelectorAll("[data-i18n]").forEach((el) => {
        const k = el.getAttribute("data-i18n");
        if (I18N[lang][k]) el.textContent = I18N[lang][k];
      });
      document.querySelectorAll("[data-i18n-placeholder]").forEach((el) => {
        const k = el.getAttribute("data-i18n-placeholder");
        if (I18N[lang][k]) el.placeholder = I18N[lang][k];
      });
      document.querySelectorAll(".lang-btn").forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
      const titleMap = {
        importProjectBtn: lang === "tr" ? "Proje İçe Aktar (.json)" : "Import Project (.json)",
        openNewProjectBtn: lang === "tr" ? "Yeni Proje" : "New Project",
        gearBtn: lang === "tr" ? "Gelişmiş ayarlar" : "Advanced settings",
        sidePanelToggleBtn: lang === "tr" ? "Önizleme Paneli" : "Preview Panel",
        clearAllChatsBtn: lang === "tr" ? "Tüm sohbetleri sil" : "Clear all chats",
        attachBtn: lang === "tr" ? "Dosya veya görsel ekle" : "Attach image or file",
        spCloseBtn: lang === "tr" ? "Kapat" : "Close",
      };
      Object.entries(titleMap).forEach(([id, txt]) => {
        const el = document.getElementById(id);
        if (el) el.title = txt;
      });
      updateModeHint();
      renderProjects();
      renderConversations();
      renderAttachBar();
      renderSidePanel();
      if (!activeAbortController) {
        if (activeMessages.length > 0) renderMessages({ preserveScroll: true });
        else renderWelcome();
      }
      loadHealth();
    }

    const IMAGE_MIMES = new Set(["image/png", "image/jpeg", "image/webp", "image/gif"]);
    const TEXT_EXTS = new Set([
      "txt", "md", "py", "js", "ts", "tsx", "jsx", "json", "csv",
      "html", "htm", "css", "sql", "yaml", "yml", "xml", "log", "sh", "ps1", "svg"
    ]);

    function formatFileSize(bytes) {
      if (bytes < 1024) return `${bytes} B`;
      if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
      return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
    }

    function readFileAsDataUrl(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ""));
        reader.onerror = () => reject(new Error("File read failed"));
        reader.readAsDataURL(file);
      });
    }

    function readFileAsText(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(String(reader.result || ""));
        reader.onerror = () => reject(new Error("File read failed"));
        reader.readAsText(file);
      });
    }

    async function addFiles(fileList) {
      const errBanner = document.getElementById("errorBanner");
      errBanner.textContent = "";
      for (const file of Array.from(fileList || [])) {
        if (pendingAttachments.length >= 4) {
          errBanner.textContent = t("maxFilesErr");
          break;
        }
        const ext = (file.name.split(".").pop() || "").toLowerCase();
        const mime = (file.type || "").toLowerCase();

        if (IMAGE_MIMES.has(mime)) {
          if (file.size > 5 * 1024 * 1024) { errBanner.textContent = t("fileTooLargeErr"); continue; }
          const dataUrl = await readFileAsDataUrl(file);
          const b64 = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;
          pendingAttachments.push({
            name: file.name,
            mime_type: mime,
            kind: "image",
            data_base64: b64,
            text_content: null,
            _size: file.size,
            _dataUrl: dataUrl,
          });
        } else if (mime === "application/pdf" || ext === "pdf") {
          if (file.size > 5 * 1024 * 1024) { errBanner.textContent = t("fileTooLargeErr"); continue; }
          const dataUrl = await readFileAsDataUrl(file);
          const b64 = dataUrl.includes(",") ? dataUrl.split(",")[1] : dataUrl;
          pendingAttachments.push({
            name: file.name,
            mime_type: "application/pdf",
            kind: "document",
            data_base64: b64,
            text_content: null,
            _size: file.size,
            _dataUrl: dataUrl,
          });
        } else if (mime.startsWith("text/") || TEXT_EXTS.has(ext) || mime === "application/json") {
          if (file.size > 1 * 1024 * 1024) { errBanner.textContent = t("fileTooLargeErr"); continue; }
          const rawText = await readFileAsText(file);
          pendingAttachments.push({
            name: file.name,
            mime_type: mime || "text/plain",
            kind: "document",
            data_base64: null,
            text_content: rawText.slice(0, 100000),
            _size: file.size,
            _dataUrl: null,
          });
        } else {
          errBanner.textContent = `${t("unsupportedFileErr")} ${file.name}`;
        }
      }
      renderAttachBar();
    }

    function renderAttachBar() {
      const bar = document.getElementById("attachBar");
      if (!bar) return;
      bar.innerHTML = "";
      bar.classList.toggle("has-items", pendingAttachments.length > 0);
      pendingAttachments.forEach((att, idx) => {
        const chip = document.createElement("div");
        chip.className = "attach-chip";
        if (att.kind === "image" && att._dataUrl) {
          const img = document.createElement("img");
          img.className = "attach-thumb";
          img.src = att._dataUrl;
          img.alt = att.name;
          img.style.cursor = "pointer";
          img.addEventListener("click", () => openSidePanel({ type: "image", title: att.name, lang: att.mime_type, dataUrl: att._dataUrl, content: "" }));
          chip.appendChild(img);
        } else {
          const box = document.createElement("div");
          box.className = "attach-icon-box";
          box.innerHTML = ICONS.file;
          box.style.cursor = "pointer";
          box.addEventListener("click", () => openSidePanel({ type: "document", title: att.name, lang: att.mime_type, content: att.text_content || `[PDF: ${att.name}]` }));
          chip.appendChild(box);
        }
        const meta = document.createElement("div");
        meta.className = "attach-meta";
        meta.style.cursor = "pointer";
        meta.innerHTML = `<span class="attach-name">${escapeHtml(att.name)}</span><span class="attach-size">${escapeHtml(formatFileSize(att._size || 0))}</span>`;
        meta.addEventListener("click", () => {
          if (att.kind === "image" && att._dataUrl) {
            openSidePanel({ type: "image", title: att.name, lang: att.mime_type, dataUrl: att._dataUrl, content: "" });
          } else {
            openSidePanel({ type: "document", title: att.name, lang: att.mime_type, content: att.text_content || `[PDF: ${att.name}]` });
          }
        });
        chip.appendChild(meta);

        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "attach-remove";
        rm.innerHTML = ICONS.x;
        rm.addEventListener("click", () => {
          pendingAttachments.splice(idx, 1);
          renderAttachBar();
        });
        chip.appendChild(rm);
        bar.appendChild(chip);
      });
    }

    function toggleSidePanel(forceState = null) {
      sidePanelOpen = forceState !== null ? forceState : !sidePanelOpen;
      document.getElementById("sidePanel").classList.toggle("open", sidePanelOpen);
      document.getElementById("sidePanelToggleBtn").classList.toggle("active", sidePanelOpen);
      if (sidePanelOpen) renderSidePanel();
    }

    function openSidePanel(item, tab = "preview") {
      sidePanelState = item;
      sidePanelTab = tab;
      document.querySelectorAll(".sp-tab").forEach((b) => b.classList.toggle("active", b.dataset.sptab === sidePanelTab));
      toggleSidePanel(true);
    }

    function renderSidePanel() {
      const body = document.getElementById("spBody");
      const titleEl = document.getElementById("spTitle");
      const badgeEl = document.getElementById("spBadge");
      if (!body) return;

      if (!sidePanelState) {
        titleEl.textContent = t("sidePanelTitle");
        badgeEl.style.display = "none";
        body.innerHTML = `<div class="sp-empty">${ICONS.panel}<div>${escapeHtml(t("spEmpty"))}</div></div>`;
        return;
      }

      titleEl.textContent = sidePanelState.title || t("sidePanelTitle");
      if (sidePanelState.lang) {
        badgeEl.textContent = sidePanelState.lang;
        badgeEl.style.display = "inline-block";
      } else {
        badgeEl.style.display = "none";
      }

      if (sidePanelTab === "code") {
        const src = sidePanelState.content || (sidePanelState.dataUrl ? `[Binary Image: ${sidePanelState.title}]` : "");
        body.innerHTML = `<pre class="sp-code">${escapeHtml(src)}</pre>`;
        return;
      }

      if (sidePanelTab === "details") {
        const d = sidePanelState.decision;
        const m = sidePanelState.msg;
        if (!d && !m) {
          body.innerHTML = `<div class="sp-details"><div class="sp-detail-card"><h4>${escapeHtml(sidePanelState.title || "Item")}</h4><div>Type: <strong>${escapeHtml(sidePanelState.type || "preview")}</strong>${sidePanelState.lang ? ` · ${escapeHtml(sidePanelState.lang)}` : ""}</div></div></div>`;
          return;
        }
        const cat = d ? d.task_category : (m && m.task_category) || "-";
        const mode = d ? d.execution_mode : (m && m.execution_mode) || "single";
        const models = d ? d.selected_models.join(", ") : (m && m.models) || "-";
        const reason = d ? d.reason : `${modeLabel(mode)} (${models})`;
        const lat = m && m.latency_ms ? `${Math.round(m.latency_ms)} ms` : "-";
        const cost = m && m.cost_usd !== undefined ? `$${Number(m.cost_usd).toFixed(5)}` : "-";
        let scoresHtml = "";
        if (d && d.scores) {
          scoresHtml = Object.entries(d.scores)
            .map(([mid, sc]) => {
              const pct = Math.min(100, Math.max(0, Math.round(Number(sc) * 100)));
              const star = d.selected_models.includes(mid) ? " •" : "";
              return `<div class="score-row"><div class="score-head"><span>${escapeHtml(mid)}${star}</span><span>${escapeHtml(sc)}</span></div><div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div></div>`;
            })
            .join("");
        }
        let candsHtml = "";
        const cands = (m && Array.isArray(m.candidates) && m.candidates.length) ? m.candidates : [];
        if (cands.length) {
          const roleMap = {
            producer_draft: t("roleProducer"),
            critic_refined: t("roleCritic"),
            candidate: t("roleCandidate"),
          };
          const itemsHtml = cands
            .map((c) => {
              const rLabel = roleMap[c.role_label] || c.role_label || t("roleCandidate");
              const cLat = c.latency_ms ? ` · ${Math.round(c.latency_ms)} ms` : "";
              return `<details class="sp-cand-item"><summary><span><strong>${escapeHtml(rLabel)}</strong> · <code>${escapeHtml(c.model)}</code></span><span style="color:var(--muted);">${escapeHtml(cLat.replace(/^ · /, ""))}</span></summary><div class="sp-cand-body">${escapeHtml(c.content || "")}</div></details>`;
            })
            .join("");
          candsHtml = `<div class="sp-detail-card"><h4>${escapeHtml(t("candidatesTitle"))}</h4>${itemsHtml}</div>`;
        }
        body.innerHTML = `
          <div class="sp-details">
            <div class="sp-detail-card">
              <h4>${escapeHtml(t("routingSummaryTitle"))}</h4>
              <div><strong>${escapeHtml(modeLabel(mode))}</strong> · ${escapeHtml(cat)}</div>
              <div style="margin-top:6px;">${escapeHtml(t("colModels"))}: <code>${escapeHtml(models)}</code></div>
              <div style="margin-top:6px;">${escapeHtml(t("colLat"))}: <strong>${escapeHtml(lat)}</strong> · ${escapeHtml(t("colCost"))}: <strong>${escapeHtml(cost)}</strong></div>
              <div style="margin-top:8px;color:var(--muted);">${escapeHtml(reason)}</div>
            </div>
            ${scoresHtml ? `<div class="sp-detail-card"><h4>${escapeHtml(t("modelScoresTitle"))}</h4>${scoresHtml}</div>` : ""}
            ${candsHtml}
          </div>
        `;
        return;
      }

      // Preview tab
      const st = sidePanelState;
      if (st.type === "image" && st.dataUrl) {
        body.innerHTML = "";
        const wrap = document.createElement("div");
        wrap.className = "sp-img-wrap";
        const img = document.createElement("img");
        img.src = st.dataUrl;
        img.alt = st.title || "Preview";
        wrap.appendChild(img);
        body.appendChild(wrap);
      } else if (st.type === "html" || st.type === "svg" || st.type === "mermaid") {
        body.innerHTML = "";
        const iframe = document.createElement("iframe");
        iframe.className = "preview-frame";
        iframe.setAttribute("sandbox", "allow-scripts");
        iframe.src = "/static/preview.html";
        iframe.addEventListener("load", () => {
          if (iframe.contentWindow) {
            iframe.contentWindow.postMessage(
              { type: "dali-preview", mode: st.type, content: st.content || "", theme },
              "*"
            );
          }
        }, { once: true });
        body.appendChild(iframe);
      } else if (st.type === "markdown") {
        body.innerHTML = `<div class="sp-doc bubble">${renderMarkdown(st.content || "")}</div>`;
      } else {
        body.innerHTML = `<pre class="sp-code">${escapeHtml(st.content || "")}</pre>`;
      }
    }

    function updateModeHint() {
      const strat = document.getElementById("strategySelect").value;
      const el = document.getElementById("modeHint");
      el.innerHTML = strat === "auto"
        ? `${ICONS.sparkles}<span>${escapeHtml(t("autoActive"))}</span>`
        : `${ICONS.sliders}<span>${escapeHtml(t("manualMode"))} ${escapeHtml(strat)}</span>`;
    }

    async function loadHealth() {
      try {
        const res = await fetch("/health");
        const data = await res.json();
        const names = Object.keys(data.providers || {});
        document.getElementById("providersStatusText").textContent = `${names.length} ${t("providersActive")}`;
        document.getElementById("providersStatus").title = names.join(", ");
      } catch (e) { console.error(e); }
    }

    async function loadSystemModal() {
      try {
        const [hRes, mRes] = await Promise.all([
          fetch("/health"),
          fetch("/v1/models"),
        ]);
        if (hRes.ok) {
          const h = await hRes.json();
          const grid = document.getElementById("sysProvidersGrid");
          const entries = Object.entries(h.providers || {});
          grid.innerHTML = entries
            .map(([pName, state]) => `<span class="cb-pill"><span class="cb-dot ${escapeHtml(state)}"></span><strong>${escapeHtml(pName)}</strong><span style="color:var(--muted);">${escapeHtml(state)}</span></span>`)
            .join("") + `<span class="cb-pill"><span style="color:var(--muted);">Cache:</span><strong>${Number(h.cache_entries || 0)}</strong></span>`;
        }
        if (mRes.ok) {
          const mData = await mRes.json();
          const tbody = document.getElementById("sysModelsBody");
          tbody.innerHTML = (mData.data || [])
            .map((m) => {
              const badges = [
                m.supports_vision ? `<span class="cap-badge">Vision</span>` : "",
                m.supports_pdf ? `<span class="cap-badge">PDF</span>` : "",
              ].filter(Boolean).join("") || `<span style="color:var(--muted);">Text</span>`;
              const ema = m.avg_latency_ms ? ` · ${Math.round(m.avg_latency_ms)} ms` : "";
              const ctxK = `${Math.round(Number(m.context_window || 0) / 1000)}k`;
              return `<tr><td><code>${escapeHtml(m.id)}</code></td><td>${badges}</td><td style="white-space:nowrap;">${Number(m.speed_score).toFixed(2)}${escapeHtml(ema)}</td><td>${escapeHtml(ctxK)}</td></tr>`;
            })
            .join("");
        }
      } catch (e) { console.error(e); }
    }

    async function loadProjects() {
      try {
        const res = await fetch("/v1/projects", { headers: authHeaders() });
        if (checkAuthPrompt(res) || !res.ok) return;
        projects = await res.json();
        renderProjects();
      } catch (e) { console.error(e); }
    }

    function renderProjects() {
      const list = document.getElementById("projectsList");
      list.innerHTML = "";

      const allItem = document.createElement("div");
      allItem.className = `nav-item ${activeProjectId === null ? "active" : ""}`;
      allItem.innerHTML = `<span class="nav-item-label">${ICONS.inbox}<span class="nav-item-text">${escapeHtml(t("allChats"))}</span></span>`;
      allItem.addEventListener("click", () => {
        activeProjectId = null;
        updateProjectChip();
        renderProjects();
        loadConversations();
      });
      list.appendChild(allItem);

      for (const p of projects) {
        const item = document.createElement("div");
        item.className = `nav-item ${activeProjectId === p.project_id ? "active" : ""}`;
        const label = document.createElement("span");
        label.className = "nav-item-label";
        label.innerHTML = `${ICONS.folder}<span class="nav-item-text">${escapeHtml(p.name)}</span>`;
        label.addEventListener("click", () => {
          activeProjectId = p.project_id;
          updateProjectChip();
          renderProjects();
          loadConversations();
        });
        const moreBtn = document.createElement("button");
        moreBtn.type = "button";
        moreBtn.className = "nav-more";
        moreBtn.title = "Seçenekler";
        moreBtn.innerHTML = ICONS.dots;
        moreBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          openProjectMenu(p, moreBtn);
        });
        item.appendChild(label);
        item.appendChild(moreBtn);
        list.appendChild(item);
      }
    }

    let toastTimer = null;
    function showToast(msg) {
      const el = document.getElementById("toastBar");
      if (!el) return;
      el.textContent = msg;
      el.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => el.classList.remove("show"), 2400);
    }

    function closeProjectMenu() {
      const menu = document.getElementById("projectMenu");
      if (menu) menu.classList.remove("open");
    }

    async function fetchProjectExport(projectId) {
      const res = await fetch(`/v1/projects/${projectId}/export`, { headers: authHeaders() });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      return await res.json();
    }

    function triggerDownload(filename, content, mime = "application/json;charset=utf-8") {
      const blob = new Blob([content], { type: mime });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    }

    function projectToMarkdown(exp) {
      const lines = [`# ${exp.name}`, ""];
      if (exp.description) lines.push(exp.description, "");
      if (exp.system_prompt) lines.push("## System Instructions", "", exp.system_prompt, "");
      lines.push("## Conversations", "");
      if (!exp.conversations || !exp.conversations.length) {
        lines.push("_No conversations yet._");
      } else {
        for (const c of exp.conversations) {
          lines.push(`### ${c.title}`, "");
          for (const m of c.messages || []) {
            lines.push(`**${m.role === "user" ? "User" : "Assistant"}:**`, "", m.content, "");
          }
          lines.push("---", "");
        }
      }
      return lines.join("\n");
    }

    function openCreateProjectModal() {
      editingProjectId = null;
      document.getElementById("projectModalTitle").textContent = t("createProjectTitle");
      document.getElementById("saveProjectBtn").textContent = t("save");
      document.getElementById("projNameInput").value = "";
      document.getElementById("projDescInput").value = "";
      document.getElementById("projSysInput").value = "";
      document.getElementById("projectModalErr").textContent = "";
      openModal("projectModal");
    }

    function openEditProjectModal(project) {
      editingProjectId = project.project_id;
      document.getElementById("projectModalTitle").textContent = t("editProjectTitle");
      document.getElementById("saveProjectBtn").textContent = t("saveChanges");
      document.getElementById("projNameInput").value = project.name || "";
      document.getElementById("projDescInput").value = project.description || "";
      document.getElementById("projSysInput").value = project.system_prompt || "";
      document.getElementById("projectModalErr").textContent = "";
      openModal("projectModal");
    }

    function openProjectMenu(project, anchorBtn) {
      const menu = document.getElementById("projectMenu");
      const rect = anchorBtn.getBoundingClientRect();
      menu.innerHTML = "";

      const safeSlug = (project.name || "project").toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "project";

      const items = [
        {
          icon: ICONS.edit,
          label: t("projEdit"),
          action: () => openEditProjectModal(project),
        },
        {
          icon: ICONS.share,
          label: t("projShare"),
          action: async () => {
            try {
              const exp = await fetchProjectExport(project.project_id);
              const md = projectToMarkdown(exp);
              if (navigator.share) {
                await navigator.share({ title: exp.name, text: md }).catch(() => navigator.clipboard.writeText(md));
              } else {
                await navigator.clipboard.writeText(md);
              }
              showToast(t("toastCopiedShare"));
            } catch (e) { console.error(e); }
          },
        },
        {
          icon: ICONS.download,
          label: t("projExportJson"),
          action: async () => {
            try {
              const exp = await fetchProjectExport(project.project_id);
              triggerDownload(`${safeSlug}.dali.json`, JSON.stringify(exp, null, 2), "application/json;charset=utf-8");
              showToast(t("toastExported"));
            } catch (e) { console.error(e); }
          },
        },
        {
          icon: ICONS.file,
          label: t("projDownloadMd"),
          action: async () => {
            try {
              const exp = await fetchProjectExport(project.project_id);
              triggerDownload(`${safeSlug}.md`, projectToMarkdown(exp), "text/markdown;charset=utf-8");
              showToast(t("toastExported"));
            } catch (e) { console.error(e); }
          },
        },
        { sep: true },
        {
          icon: ICONS.trash,
          label: t("projDelete"),
          danger: true,
          action: async () => {
            if (!window.confirm(t("confirmDeleteProject"))) return;
            await fetch(`/v1/projects/${project.project_id}`, { method: "DELETE", headers: authHeaders() });
            if (activeProjectId === project.project_id) activeProjectId = null;
            updateProjectChip();
            await loadProjects();
            await loadConversations();
          },
        },
      ];

      items.forEach((entry) => {
        if (entry.sep) {
          const sep = document.createElement("div");
          sep.className = "ctx-sep";
          menu.appendChild(sep);
          return;
        }
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `ctx-item${entry.danger ? " danger" : ""}`;
        btn.innerHTML = `${entry.icon}<span>${escapeHtml(entry.label)}</span>`;
        btn.addEventListener("click", () => {
          closeProjectMenu();
          entry.action();
        });
        menu.appendChild(btn);
      });

      menu.style.left = `${Math.min(window.innerWidth - 210, Math.max(10, rect.left - 140))}px`;
      menu.style.top = `${Math.min(window.innerHeight - 190, rect.bottom + 6)}px`;
      menu.classList.add("open");
    }

    function updateProjectChip() {
      const chip = document.getElementById("activeProjectChip");
      const proj = projects.find((p) => p.project_id === activeProjectId);
      if (proj) {
        chip.innerHTML = `${ICONS.folder}<span>${escapeHtml(proj.name)}</span>`;
        chip.style.display = "inline-flex";
      } else {
        chip.style.display = "none";
      }
    }

    async function loadConversations() {
      try {
        const params = new URLSearchParams();
        if (activeProjectId) params.set("project_id", activeProjectId);
        const searchEl = document.getElementById("convSearchInput");
        if (searchEl && searchEl.value.trim()) params.set("q", searchEl.value.trim());
        const qs = params.toString() ? `?${params.toString()}` : "";
        const res = await fetch(`/v1/conversations${qs}`, { headers: authHeaders() });
        if (!res.ok) return;
        conversations = await res.json();
        renderConversations();
      } catch (e) { console.error(e); }
    }

    async function renameConversation(conv) {
      const next = window.prompt(t("renamePrompt"), conv.title);
      if (!next || !next.trim() || next.trim() === conv.title) return;
      const res = await fetch(`/v1/conversations/${conv.conversation_id}`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ title: next.trim() }),
      });
      if (res.ok) {
        const updated = await res.json();
        if (activeConversationId === updated.conversation_id) {
          document.getElementById("activeTitle").textContent = updated.title;
        }
        await loadConversations();
      }
    }

    async function togglePinConversation(conv) {
      const res = await fetch(`/v1/conversations/${conv.conversation_id}`, {
        method: "PATCH",
        headers: authHeaders(),
        body: JSON.stringify({ is_pinned: !conv.is_pinned }),
      });
      if (res.ok) await loadConversations();
    }

    function renderConversations() {
      const list = document.getElementById("conversationsList");
      list.innerHTML = "";
      if (!conversations.length) {
        list.innerHTML = `<div class="empty-nav">${escapeHtml(t("noConvs"))}</div>`;
        return;
      }
      for (const c of conversations) {
        const item = document.createElement("div");
        item.className = `nav-item ${activeConversationId === c.conversation_id ? "active" : ""}`;
        const label = document.createElement("span");
        label.className = "nav-item-label";
        label.innerHTML = `${c.is_pinned ? ICONS.pin : ICONS.chat}<span class="nav-item-text">${escapeHtml(c.title)}</span>`;
        label.addEventListener("click", () => openConversation(c.conversation_id));
        label.addEventListener("dblclick", (e) => {
          e.stopPropagation();
          renameConversation(c);
        });

        const acts = document.createElement("div");
        acts.className = "nav-item-actions";
        const pinBtn = document.createElement("button");
        pinBtn.className = `nav-del nav-pin${c.is_pinned ? " pinned" : ""}`;
        pinBtn.title = t("pinBtnTitle");
        pinBtn.innerHTML = ICONS.pin;
        pinBtn.addEventListener("click", (e) => {
          e.stopPropagation();
          togglePinConversation(c);
        });
        const ren = document.createElement("button");
        ren.className = "nav-del";
        ren.title = t("renameBtnTitle");
        ren.innerHTML = ICONS.edit;
        ren.addEventListener("click", (e) => {
          e.stopPropagation();
          renameConversation(c);
        });
        const del = document.createElement("button");
        del.className = "nav-del";
        del.title = t("deleteBtnTitle");
        del.innerHTML = ICONS.x;
        del.addEventListener("click", async (e) => {
          e.stopPropagation();
          await fetch(`/v1/conversations/${c.conversation_id}`, { method: "DELETE", headers: authHeaders() });
          if (activeConversationId === c.conversation_id) startNewChat();
          await loadConversations();
        });
        acts.appendChild(pinBtn);
        acts.appendChild(ren);
        acts.appendChild(del);

        item.appendChild(label);
        item.appendChild(acts);
        list.appendChild(item);
      }
    }

    async function openConversation(convId) {
      try {
        const res = await fetch(`/v1/conversations/${convId}`, { headers: authHeaders() });
        if (!res.ok) return;
        const data = await res.json();
        activeConversationId = data.conversation.conversation_id;
        activeMessages = data.messages || [];
        document.getElementById("activeTitle").textContent = data.conversation.title;
        renderConversations();
        renderMessages();
        document.getElementById("sidebar").classList.remove("open");
      } catch (e) { console.error(e); }
    }

    function startNewChat() {
      activeConversationId = null;
      activeMessages = [];
      document.getElementById("activeTitle").textContent = t("newChat");
      const expBtn = document.getElementById("exportChatBtn");
      if (expBtn) expBtn.style.display = "none";
      renderConversations();
      renderWelcome();
      document.getElementById("sidebar").classList.remove("open");
    }

    function exportCurrentChatMarkdown() {
      if (!activeMessages.length) return;
      const title = document.getElementById("activeTitle").textContent || "chat";
      const slug = title.toLowerCase().replace(/[^a-z0-9_-]+/g, "-").replace(/^-+|-+$/g, "") || "chat";
      const lines = [`# ${title}`, ""];
      activeMessages.forEach((m) => {
        lines.push(`### ${m.role === "user" ? "User" : "Assistant"}`, "", m.content || "", "");
      });
      triggerDownload(`${slug}.md`, lines.join("\n"), "text/markdown;charset=utf-8");
      showToast(t("chatExported"));
    }

    async function editLastUserMessage(currentText) {
      if (!activeConversationId) return;
      const edited = window.prompt(t("editMsgPrompt"), currentText);
      if (!edited || !edited.trim()) return;
      const res = await fetch(`/v1/conversations/${activeConversationId}/last-turn`, {
        method: "DELETE",
        headers: authHeaders(),
      });
      if (!res.ok) return;
      if (activeMessages.length && activeMessages[activeMessages.length - 1].role === "assistant") {
        activeMessages.pop();
      }
      if (activeMessages.length && activeMessages[activeMessages.length - 1].role === "user") {
        activeMessages.pop();
      }
      renderMessages();
      document.getElementById("promptInput").value = edited.trim();
      await sendMessage();
    }

    function renderWelcome() {
      const col = document.getElementById("chatCol");
      col.innerHTML = `
        <div class="welcome">
          <div class="welcome-logo">
            <svg width="36" height="36" viewBox="0 0 100 100" fill="none" stroke="currentColor" stroke-width="5" stroke-linecap="round" stroke-linejoin="miter" style="display:block;">
              <g transform="rotate(90 50 50)">
                <circle cx="25" cy="50" r="12.5"/>
                <circle cx="75" cy="50" r="12.5"/>
                <line x1="35.5" y1="43.2" x2="64.5" y2="56.8"/>
                <line x1="35.5" y1="56.8" x2="64.5" y2="43.2"/>
                <path d="M 33.84 41.16 L 61 14 L 50 3 L 39 14 L 66.16 41.16"/>
                <path d="M 33.84 58.84 L 61 86 L 50 97 L 39 86 L 66.16 58.84"/>
              </g>
            </svg>
          </div>
          <h1>${escapeHtml(t("welcomeTitle"))}</h1>
          <p>${escapeHtml(t("welcomeDesc"))}</p>
        </div>
      `;
    }

    function buildMessageElement(msg, decision = null) {
      const wrap = document.createElement("div");
      wrap.className = `msg ${msg.role === "user" ? "user" : "ai"}`;

      const bubble = document.createElement("div");
      bubble.className = "bubble";

      const msgAttachments = (msg._attachments && msg._attachments.length)
        ? msg._attachments
        : (msg.attachments && msg.attachments.length ? msg.attachments : []);
      if (msg.role === "user" && msgAttachments.length) {
        const attRow = document.createElement("div");
        attRow.className = "msg-attachments";
        msgAttachments.forEach((att) => {
          const dataUrl = att._dataUrl || (att.kind === "image" && att.data_base64 && IMAGE_MIMES.has((att.mime_type || "").toLowerCase()) ? `data:${att.mime_type};base64,${att.data_base64}` : null);
          if (att.kind === "image" && dataUrl) {
            const img = document.createElement("img");
            img.className = "msg-att-img";
            img.src = dataUrl;
            img.alt = att.name;
            img.addEventListener("click", () => openSidePanel({ type: "image", title: att.name, lang: att.mime_type, dataUrl, content: "" }));
            attRow.appendChild(img);
          } else {
            const doc = document.createElement("button");
            doc.type = "button";
            doc.className = "msg-att-doc";
            doc.innerHTML = `${ICONS.file}<span>${escapeHtml(att.name)}</span>`;
            doc.addEventListener("click", () => openSidePanel({ type: "document", title: att.name, lang: att.mime_type, content: att.text_content || `[PDF: ${att.name}]` }));
            attRow.appendChild(doc);
          }
        });
        bubble.appendChild(attRow);
      }

      const contentHost = document.createElement("div");
      const rawUserText = msgAttachments.length
        ? String(msg.content || "").replace(/\n\n\[Attachments:[^\]]+\]$/, "")
        : msg.content;
      contentHost.innerHTML = msg.role === "user" ? escapeHtml(rawUserText) : renderMarkdown(msg.content);
      bubble.appendChild(contentHost);

      bubble.querySelectorAll(".code-copy-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const codeEl = btn.closest(".code-wrap").querySelector("code");
          if (codeEl) navigator.clipboard.writeText(codeEl.textContent || "");
          btn.textContent = t("copied");
          setTimeout(() => { btn.textContent = t("copy"); }, 1400);
        });
      });
      bubble.querySelectorAll(".code-preview-btn").forEach((btn) => {
        btn.addEventListener("click", () => {
          const wrapEl = btn.closest(".code-wrap");
          const codeEl = wrapEl.querySelector("code");
          const codeText = codeEl ? codeEl.textContent || "" : "";
          const codeLang = (wrapEl.dataset.lang || "text").toLowerCase();
          const trimmed = codeText.trim().toLowerCase();
          const pType = (codeLang === "html" || codeLang === "htm" || trimmed.startsWith("<!doctype html") || trimmed.startsWith("<html"))
            ? "html"
            : (codeLang === "svg" || trimmed.startsWith("<svg"))
              ? "svg"
              : (codeLang === "mermaid")
                ? "mermaid"
                : (codeLang === "markdown" || codeLang === "md")
                  ? "markdown"
                  : "code";
          openSidePanel({
            type: pType,
            title: `${codeLang.toUpperCase()} Preview`,
            lang: codeLang,
            content: codeText,
            decision,
            msg,
          }, pType === "code" ? "code" : "preview");
        });
      });
      wrap.appendChild(bubble);

      if (msg.role === "user") {
        const uMeta = document.createElement("div");
        uMeta.className = "user-meta";
        const uCopy = document.createElement("button");
        uCopy.className = "meta-btn";
        uCopy.innerHTML = `${ICONS.copy}<span>${escapeHtml(t("copy"))}</span>`;
        uCopy.addEventListener("click", () => {
          navigator.clipboard.writeText(rawUserText);
          uCopy.innerHTML = `${ICONS.check}<span>${escapeHtml(t("copied"))}</span>`;
          setTimeout(() => { uCopy.innerHTML = `${ICONS.copy}<span>${escapeHtml(t("copy"))}</span>`; }, 1400);
        });
        uMeta.appendChild(uCopy);

        const lastUserMsg = [...activeMessages].reverse().find((m) => m.role === "user");
        if (activeConversationId && lastUserMsg === msg) {
          const uEdit = document.createElement("button");
          uEdit.className = "meta-btn";
          uEdit.innerHTML = `${ICONS.edit}<span>${escapeHtml(t("editMsg"))}</span>`;
          uEdit.addEventListener("click", () => editLastUserMessage(rawUserText));
          uMeta.appendChild(uEdit);
        }
        wrap.appendChild(uMeta);
      }

      if (msg.role === "assistant") {
        const meta = document.createElement("div");
        meta.className = "ai-meta";
        const modelsText = msg.models || (decision ? decision.selected_models.join(", ") : "");
        const mode = msg.execution_mode || (decision ? decision.execution_mode : "single");
        const latency = msg.latency_ms ? `${Math.round(msg.latency_ms)} ms` : "";
        const costText = msg.cost_usd && Number(msg.cost_usd) > 0 ? `$${Number(msg.cost_usd).toFixed(4)}` : "";

        const summary = document.createElement("span");
        summary.className = "meta-summary";
        summary.innerHTML = `${ICONS.sparkles}<span>${escapeHtml(modeLabel(mode))}${modelsText ? " · " + escapeHtml(modelsText) : ""}${latency ? " · " + escapeHtml(latency) : ""}${costText ? " · " + escapeHtml(costText) : ""}</span>`;
        meta.appendChild(summary);

        const copyBtn = document.createElement("button");
        copyBtn.className = "meta-btn";
        copyBtn.innerHTML = `${ICONS.copy}<span>${escapeHtml(t("copy"))}</span>`;
        copyBtn.addEventListener("click", () => {
          navigator.clipboard.writeText(msg.content);
          copyBtn.innerHTML = `${ICONS.check}<span>${escapeHtml(t("copied"))}</span>`;
          setTimeout(() => { copyBtn.innerHTML = `${ICONS.copy}<span>${escapeHtml(t("copy"))}</span>`; }, 1400);
        });
        meta.appendChild(copyBtn);

        const panelBtn = document.createElement("button");
        panelBtn.className = "meta-btn";
        panelBtn.innerHTML = `${ICONS.panel}<span>${escapeHtml(t("openPanel"))}</span>`;
        panelBtn.addEventListener("click", () => {
          openSidePanel({
            type: "markdown",
            title: document.getElementById("activeTitle").textContent || t("sidePanelTitle"),
            lang: "markdown",
            content: msg.content,
            decision,
            msg,
          }, "preview");
        });
        meta.appendChild(panelBtn);

        if (activeConversationId && activeMessages.length && activeMessages[activeMessages.length - 1] === msg) {
          const regenBtn = document.createElement("button");
          regenBtn.className = "meta-btn";
          regenBtn.innerHTML = `${ICONS.refresh}<span>${escapeHtml(t("regenerate"))}</span>`;
          regenBtn.addEventListener("click", () => regenerateLastReply(regenBtn));
          meta.appendChild(regenBtn);
        }

        if (decision || msg.task_category) {
          const detBtn = document.createElement("button");
          detBtn.className = "meta-btn";
          detBtn.innerHTML = `<span>${escapeHtml(t("details"))}</span>${ICONS.chevron}`;
          const drawer = document.createElement("div");
          drawer.className = "xray-drawer";

          const cat = decision ? decision.task_category : msg.task_category;
          const reason = decision ? decision.reason : `${modeLabel(mode)} (${modelsText})`;
          let scoresHtml = "";
          if (decision && decision.scores) {
            scoresHtml = Object.entries(decision.scores)
              .map(([mid, sc]) => {
                const pct = Math.min(100, Math.max(0, Math.round(Number(sc) * 100)));
                const star = decision.selected_models.includes(mid) ? " •" : "";
                return `<div class="score-row"><div class="score-head"><span>${escapeHtml(mid)}${star}</span><span>${escapeHtml(sc)}</span></div><div class="bar-bg"><div class="bar-fill" style="width:${pct}%"></div></div></div>`;
              })
              .join("");
          }
          drawer.innerHTML = `<div><strong>${escapeHtml(cat)}</strong> · ${escapeHtml(reason)}</div>${scoresHtml}`;
          detBtn.addEventListener("click", () => drawer.classList.toggle("open"));
          meta.appendChild(detBtn);
          wrap.appendChild(meta);
          wrap.appendChild(drawer);
        } else {
          wrap.appendChild(meta);
        }
      }
      return wrap;
    }

    async function regenerateLastReply(btn) {
      if (!activeConversationId) return;
      const errBanner = document.getElementById("errorBanner");
      errBanner.textContent = "";
      if (btn) {
        btn.disabled = true;
        btn.innerHTML = `${ICONS.refresh}<span>${escapeHtml(t("regenerating"))}</span>`;
      }
      try {
        const strat = document.getElementById("strategySelect").value;
        const res = await fetch(`/v1/conversations/${activeConversationId}/regenerate`, {
          method: "POST",
          headers: authHeaders(),
          body: JSON.stringify({ strategy: strat }),
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(`HTTP ${res.status}: ${err.detail || "Failed"}`);
        }
        const payload = await res.json();
        if (activeMessages.length && activeMessages[activeMessages.length - 1].role === "assistant") {
          activeMessages.pop();
        }
        activeMessages.push({ ...payload.assistant_message, _decision: payload.decision });
        renderMessages();
        loadConversations();
        loadHealth();
      } catch (e) {
        errBanner.textContent = e.message || String(e);
        renderMessages();
      }
    }

    function renderMessages(opts = {}) {
      const scroller = document.getElementById("chatScroll");
      const prevScrollTop = scroller ? scroller.scrollTop : 0;
      const col = document.getElementById("chatCol");
      col.innerHTML = "";
      const expBtn = document.getElementById("exportChatBtn");
      if (expBtn) expBtn.style.display = activeMessages.length ? "inline-flex" : "none";
      if (!activeMessages.length) { renderWelcome(); return; }
      for (const m of activeMessages) {
        col.appendChild(buildMessageElement(m, m._decision || null));
      }
      if (scroller) {
        scroller.scrollTop = opts.preserveScroll ? prevScrollTop : scroller.scrollHeight;
      }
    }

    async function sendMessage() {
      const input = document.getElementById("promptInput");
      let content = input.value.trim();
      const errBanner = document.getElementById("errorBanner");
      const sendBtn = document.getElementById("sendBtn");
      errBanner.textContent = "";
      if (!content && pendingAttachments.length === 0) return;
      if (!content && pendingAttachments.length > 0) content = t("attachDefaultPrompt");

      const currentAttachments = pendingAttachments.slice();
      const apiAttachments = currentAttachments.map((a) => ({
        name: a.name,
        mime_type: a.mime_type,
        kind: a.kind,
        data_base64: a.data_base64,
        text_content: a.text_content,
      }));
      pendingAttachments = [];
      renderAttachBar();

      input.value = "";
      input.style.height = "auto";
      sendBtn.disabled = true;
      sendBtn.style.display = "none";
      const stopBtn = document.getElementById("stopBtn");
      if (stopBtn) stopBtn.classList.add("active");
      activeAbortController = new AbortController();

      let liveWrap = null;
      let streamedText = "";
      try {
        if (!activeConversationId) {
          const cRes = await fetch("/v1/conversations", {
            method: "POST",
            headers: authHeaders(),
            body: JSON.stringify({ title: t("newChat"), project_id: activeProjectId }),
            signal: activeAbortController.signal,
          });
          if (!cRes.ok) {
            const err = await cRes.json().catch(() => ({}));
            throw new Error(`HTTP ${cRes.status}: ${err.detail || "Failed"}`);
          }
          const conv = await cRes.json();
          activeConversationId = conv.conversation_id;
        }

        activeMessages.push({ role: "user", content, _attachments: currentAttachments });
        renderMessages();

        // Append a live streaming placeholder bubble
        const col = document.getElementById("chatCol");
        liveWrap = document.createElement("div");
        liveWrap.className = "msg ai";
        const liveBubble = document.createElement("div");
        liveBubble.className = "bubble";
        liveBubble.innerHTML = `<div class="live-status"><span class="pulse-dot"></span><span>${escapeHtml(t("thinking"))}</span></div>`;
        liveWrap.appendChild(liveBubble);
        col.appendChild(liveWrap);
        const scroller = document.getElementById("chatScroll");
        scroller.scrollTop = scroller.scrollHeight;

        const strat = document.getElementById("strategySelect").value;
        const res = await fetch(`/v1/conversations/${activeConversationId}/messages/stream`, {
          method: "POST",
          headers: authHeaders(),
          body: JSON.stringify({ content, attachments: apiAttachments, strategy: strat }),
          signal: activeAbortController.signal,
        });
        if (!res.ok) {
          const err = await res.json().catch(() => ({}));
          throw new Error(`HTTP ${res.status}: ${err.detail || "Failed"}`);
        }

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";
        let currentEvent = "";
        let finalPayload = null;

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() || "";

          for (const rawLine of lines) {
            const line = rawLine.trimEnd();
            if (line.startsWith("event: ")) {
              currentEvent = line.slice(7).trim();
            } else if (line.startsWith("data: ")) {
              const payload = JSON.parse(line.slice(6));
              if (currentEvent === "status") {
                const models = (payload.selected_models || []).join(", ");
                const label = `${modeLabel(payload.execution_mode)} · ${payload.task_category} · ${models}`;
                liveBubble.innerHTML = `<div class="live-status"><span class="pulse-dot"></span><span>${escapeHtml(label)}</span></div>`;
              } else if (currentEvent === "chunk") {
                streamedText += payload.delta || "";
                liveBubble.innerHTML = renderMarkdown(streamedText);
                scroller.scrollTop = scroller.scrollHeight;
              } else if (currentEvent === "error") {
                throw new Error(payload.detail || "Upstream error");
              } else if (currentEvent === "done") {
                finalPayload = payload;
              }
            }
          }
        }

        if (finalPayload) {
          activeMessages.pop();
          activeMessages.push({ ...finalPayload.user_message, _attachments: currentAttachments });
          const assistantEntry = {
            ...finalPayload.assistant_message,
            candidates: finalPayload.candidates || finalPayload.assistant_message.candidates || [],
            _decision: finalPayload.decision,
          };
          activeMessages.push(assistantEntry);
          document.getElementById("activeTitle").textContent = finalPayload.conversation.title;
          renderMessages();
          loadConversations();
          loadHealth();
          if (sidePanelOpen) {
            openSidePanel({
              type: "markdown",
              title: finalPayload.conversation.title,
              lang: "markdown",
              content: assistantEntry.content,
              decision: finalPayload.decision,
              msg: assistantEntry,
            }, sidePanelTab);
          }
        }
      } catch (e) {
        if (e && e.name === "AbortError") {
          if (streamedText) {
            activeMessages.push({ role: "assistant", content: streamedText });
            renderMessages();
          } else if (liveWrap) {
            liveWrap.remove();
          }
          showToast(t("stoppedMsg"));
        } else {
          if (liveWrap) liveWrap.remove();
          activeMessages.pop();
          renderMessages();
          errBanner.textContent = e.message || String(e);
        }
      } finally {
        activeAbortController = null;
        if (stopBtn) stopBtn.classList.remove("active");
        sendBtn.style.display = "";
        sendBtn.disabled = false;
        sendBtn.querySelector("span").textContent = t("send");
      }
    }

    async function loadUsageModal() {
      try {
        const [uRes, hRes] = await Promise.all([
          fetch("/v1/usage", { headers: authHeaders() }),
          fetch("/v1/usage/history?limit=30", { headers: authHeaders() }),
        ]);
        if (uRes.ok) {
          const u = await uRes.json();
          document.getElementById("statReqs").textContent = u.total_requests;
          document.getElementById("statTokens").textContent = u.total_input_tokens + u.total_output_tokens;
          document.getElementById("statCost").textContent = `$${Number(u.total_cost_usd).toFixed(4)}`;
          document.getElementById("statLat").textContent = `${u.avg_latency_ms} ms`;
        }
        if (hRes.ok) {
          const rows = await hRes.json();
          const tbody = document.getElementById("usageHistoryBody");
          tbody.innerHTML = rows.length
            ? rows.map((r) => `<tr><td style="white-space:nowrap;">${escapeHtml((r.created_at || "").replace("T", " ").slice(0, 19))}</td><td>${escapeHtml(r.task_category)}</td><td>${escapeHtml(r.models)}</td><td style="white-space:nowrap;">$${Number(r.estimated_cost_usd).toFixed(5)}</td><td style="white-space:nowrap;">${Number(r.latency_ms)} ms</td></tr>`).join("")
            : `<tr><td colspan="5" style="color:var(--muted);">—</td></tr>`;
        }
      } catch (e) { console.error(e); }
    }

    async function loadAdminKeys() {
      const errEl = document.getElementById("adminErr");
      const tbody = document.getElementById("keysBody");
      errEl.textContent = "";
      try {
        const res = await fetch("/v1/admin/keys", { headers: adminHeaders() });
        const data = await res.json();
        if (!res.ok) { errEl.textContent = `HTTP ${res.status}: ${data.detail || "Unauthorized"}`; return; }
        tbody.innerHTML = data.map((k) => `
          <tr>
            <td><code>${escapeHtml(k.key_id)}</code></td>
            <td>${escapeHtml(k.tenant_id)}</td>
            <td>${escapeHtml(k.name)}</td>
            <td>${Number(k.rate_limit_per_minute)}/dk</td>
            <td>${escapeHtml(k.is_active ? "active" : "revoked")}</td>
            <td>${k.is_active ? `<button class="btn-danger rev-btn" data-id="${escapeHtml(k.key_id)}">Revoke</button>` : "—"}</td>
          </tr>
        `).join("");
        tbody.querySelectorAll(".rev-btn").forEach((b) => {
          b.addEventListener("click", async () => {
            await fetch(`/v1/admin/keys/${b.dataset.id}`, { method: "DELETE", headers: adminHeaders() });
            loadAdminKeys();
          });
        });
      } catch (e) { errEl.textContent = String(e); }
    }

    async function createAdminKey() {
      const errEl = document.getElementById("adminErr");
      const alertBox = document.getElementById("newKeyAlert");
      errEl.textContent = "";
      alertBox.style.display = "none";
      const tenantId = document.getElementById("newTenantId").value.trim();
      if (!tenantId) { errEl.textContent = "Tenant ID required"; return; }
      const body = {
        tenant_id: tenantId,
        name: document.getElementById("newKeyName").value.trim() || "default",
        rate_limit_per_minute: parseInt(document.getElementById("newRateLimit").value, 10) || 60,
      };
      const bVal = document.getElementById("newBudget").value.trim();
      if (bVal) body.monthly_budget_usd = parseFloat(bVal);
      const res = await fetch("/v1/admin/keys", { method: "POST", headers: adminHeaders(), body: JSON.stringify(body) });
      const data = await res.json();
      if (!res.ok) { errEl.textContent = `HTTP ${res.status}: ${data.detail || "Error"}`; return; }
      alertBox.innerHTML = `<strong>API Key:</strong> <code>${escapeHtml(data.api_key)}</code>`;
      alertBox.style.display = "block";
      loadAdminKeys();
    }

    function openModal(id) { document.getElementById(id).classList.add("open"); }
    function closeModal(id) { document.getElementById(id).classList.remove("open"); }
    document.querySelectorAll("[data-close]").forEach((btn) => {
      btn.addEventListener("click", () => closeModal(btn.dataset.close));
    });
    document.querySelectorAll(".modal-backdrop").forEach((bg) => {
      bg.addEventListener("click", (e) => { if (e.target === bg) bg.classList.remove("open"); });
    });

    document.getElementById("newChatBtn").addEventListener("click", startNewChat);
    document.getElementById("menuToggleBtn").addEventListener("click", () => {
      document.getElementById("sidebar").classList.toggle("open");
    });
    document.getElementById("gearBtn").addEventListener("click", () => {
      document.getElementById("advPopover").classList.toggle("open");
    });
    document.getElementById("strategySelect").addEventListener("change", () => {
      updateModeHint();
      document.getElementById("advPopover").classList.remove("open");
    });
    document.getElementById("sendBtn").addEventListener("click", sendMessage);
    document.getElementById("stopBtn").addEventListener("click", () => {
      if (activeAbortController) activeAbortController.abort();
    });
    document.getElementById("attachBtn").addEventListener("click", () => {
      document.getElementById("fileInput").click();
    });
    document.getElementById("fileInput").addEventListener("change", (e) => {
      if (e.target.files && e.target.files.length) addFiles(e.target.files);
      e.target.value = "";
    });
    document.getElementById("sidePanelToggleBtn").addEventListener("click", () => toggleSidePanel());
    document.getElementById("spCloseBtn").addEventListener("click", () => toggleSidePanel(false));
    document.querySelectorAll(".sp-tab").forEach((tabBtn) => {
      tabBtn.addEventListener("click", () => {
        sidePanelTab = tabBtn.dataset.sptab;
        document.querySelectorAll(".sp-tab").forEach((b) => b.classList.toggle("active", b === tabBtn));
        renderSidePanel();
      });
    });
    document.getElementById("spCopyBtn").addEventListener("click", () => {
      if (!sidePanelState || !sidePanelState.content) return;
      navigator.clipboard.writeText(sidePanelState.content);
      const spSpan = document.querySelector("#spCopyBtn span");
      if (spSpan) {
        spSpan.textContent = t("copied");
        setTimeout(() => { spSpan.textContent = t("copy"); }, 1400);
      }
    });
    document.getElementById("spDownloadBtn").addEventListener("click", () => {
      if (!sidePanelState) return;
      const extMap = { html: "html", svg: "svg", python: "py", py: "py", javascript: "js", js: "js", typescript: "ts", ts: "ts", json: "json", css: "css", markdown: "md", md: "md" };
      const ext = extMap[(sidePanelState.lang || "").toLowerCase()] || "txt";
      const safeName = (sidePanelState.title || "dali-output").replace(/[^a-zA-Z0-9._-]+/g, "_");
      const filename = safeName.includes(".") ? safeName : `${safeName}.${ext}`;
      const a = document.createElement("a");
      if (sidePanelState.type === "image" && sidePanelState.dataUrl) {
        a.href = sidePanelState.dataUrl;
      } else {
        const blob = new Blob([sidePanelState.content || ""], { type: "text/plain;charset=utf-8" });
        a.href = URL.createObjectURL(blob);
      }
      a.download = filename;
      a.click();
    });

    // Drag & drop files anywhere on workspace
    const workspaceEl = document.querySelector(".workspace");
    const dropOverlayEl = document.getElementById("dropOverlay");
    let dragCounter = 0;
    workspaceEl.addEventListener("dragenter", (e) => {
      e.preventDefault();
      dragCounter += 1;
      dropOverlayEl.classList.add("active");
    });
    workspaceEl.addEventListener("dragleave", (e) => {
      e.preventDefault();
      dragCounter = Math.max(0, dragCounter - 1);
      if (dragCounter === 0) dropOverlayEl.classList.remove("active");
    });
    workspaceEl.addEventListener("dragover", (e) => { e.preventDefault(); });
    workspaceEl.addEventListener("drop", (e) => {
      e.preventDefault();
      dragCounter = 0;
      dropOverlayEl.classList.remove("active");
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        addFiles(e.dataTransfer.files);
      }
    });

    const promptEl = document.getElementById("promptInput");
    promptEl.addEventListener("paste", (e) => {
      const items = e.clipboardData && e.clipboardData.items;
      if (!items) return;
      const files = [];
      for (const item of items) {
        if (item.kind === "file") {
          const f = item.getAsFile();
          if (f) files.push(f);
        }
      }
      if (files.length) addFiles(files);
    });
    promptEl.addEventListener("input", () => {
      promptEl.style.height = "auto";
      promptEl.style.height = Math.min(promptEl.scrollHeight, 160) + "px";
    });
    promptEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMessage(); }
    });
    document.getElementById("openNewProjectBtn").addEventListener("click", openCreateProjectModal);
    document.getElementById("importProjectBtn").addEventListener("click", () => {
      document.getElementById("importProjectInput").click();
    });
    document.getElementById("importProjectInput").addEventListener("change", async (e) => {
      const file = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!file) return;
      try {
        const parsed = JSON.parse(await readFileAsText(file));
        const res = await fetch("/v1/projects/import", {
          method: "POST",
          headers: authHeaders(),
          body: JSON.stringify({
            name: parsed.name || file.name.replace(/\.json$/i, ""),
            description: parsed.description || "",
            system_prompt: parsed.system_prompt || "",
            conversations: Array.isArray(parsed.conversations)
              ? parsed.conversations.map((c) => ({
                  title: c.title || "Imported Chat",
                  messages: Array.isArray(c.messages)
                    ? c.messages
                        .filter((m) => m && (m.role === "user" || m.role === "assistant") && m.content)
                        .map((m) => ({
                          role: m.role,
                          content: String(m.content),
                          models: String(m.models || ""),
                          task_category: String(m.task_category || ""),
                          execution_mode: String(m.execution_mode || ""),
                        }))
                    : [],
                }))
              : [],
          }),
        });
        if (!res.ok) throw new Error("Import failed");
        const proj = await res.json();
        activeProjectId = proj.project_id;
        await loadProjects();
        updateProjectChip();
        await loadConversations();
        showToast(t("toastImported"));
      } catch (_err) {
        showToast(t("toastImportErr"));
      }
    });
    document.getElementById("clearAllChatsBtn").addEventListener("click", async () => {
      const confirmMsg = activeProjectId ? t("confirmClearProjectChats") : t("confirmClearAll");
      if (!window.confirm(confirmMsg)) return;
      const qs = activeProjectId ? `?project_id=${encodeURIComponent(activeProjectId)}` : "";
      const res = await fetch(`/v1/conversations${qs}`, { method: "DELETE", headers: authHeaders() });
      if (res.ok) {
        const data = await res.json();
        startNewChat();
        await loadConversations();
        showToast(`${data.deleted_count} ${t("clearedChats")}`);
      }
    });
    document.addEventListener("click", (e) => {
      const menu = document.getElementById("projectMenu");
      if (menu && menu.classList.contains("open") && !menu.contains(e.target)) {
        closeProjectMenu();
      }
      const sb = document.getElementById("sidebar");
      const toggleBtn = document.getElementById("menuToggleBtn");
      if (sb && sb.classList.contains("open") && !sb.contains(e.target) && (!toggleBtn || !toggleBtn.contains(e.target))) {
        sb.classList.remove("open");
      }
    });

    let searchTimer = null;
    const convSearchEl = document.getElementById("convSearchInput");
    if (convSearchEl) {
      convSearchEl.addEventListener("input", () => {
        clearTimeout(searchTimer);
        searchTimer = setTimeout(() => loadConversations(), 200);
      });
    }

    // Global keyboard shortcuts: Ctrl+K (new chat), Ctrl+/ (search), Esc (close overlays)
    document.addEventListener("keydown", (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        startNewChat();
        document.getElementById("promptInput").focus();
      } else if ((e.ctrlKey || e.metaKey) && e.key === "/") {
        e.preventDefault();
        if (convSearchEl) convSearchEl.focus();
      } else if (e.key === "Escape") {
        closeProjectMenu();
        document.getElementById("sidebar").classList.remove("open");
        document.querySelectorAll(".modal-backdrop.open").forEach((m) => m.classList.remove("open"));
        document.getElementById("advPopover").classList.remove("open");
        if (sidePanelOpen) toggleSidePanel(false);
      }
    });
    document.getElementById("saveProjectBtn").addEventListener("click", async () => {
      const name = document.getElementById("projNameInput").value.trim();
      const err = document.getElementById("projectModalErr");
      err.textContent = "";
      if (!name) { err.textContent = "Project name is required"; return; }
      const isEdit = Boolean(editingProjectId);
      const url = isEdit ? `/v1/projects/${editingProjectId}` : "/v1/projects";
      const method = isEdit ? "PATCH" : "POST";
      const res = await fetch(url, {
        method,
        headers: authHeaders(),
        body: JSON.stringify({
          name,
          description: document.getElementById("projDescInput").value.trim(),
          system_prompt: document.getElementById("projSysInput").value.trim(),
        }),
      });
      if (checkAuthPrompt(res)) return;
      if (!res.ok) { const d = await res.json().catch(() => ({})); err.textContent = d.detail || "Error"; return; }
      const proj = await res.json();
      editingProjectId = null;
      document.getElementById("projNameInput").value = "";
      document.getElementById("projDescInput").value = "";
      document.getElementById("projSysInput").value = "";
      closeModal("projectModal");
      await loadProjects();
      if (isEdit) {
        updateProjectChip();
        showToast(t("toastUpdated"));
      } else {
        activeProjectId = proj.project_id;
        updateProjectChip();
        await loadConversations();
        startNewChat();
      }
    });
    document.getElementById("openUsageBtn").addEventListener("click", () => { openModal("usageModal"); loadUsageModal(); });
    document.getElementById("providersStatus").addEventListener("click", () => { openModal("systemModal"); loadSystemModal(); });
    document.getElementById("exportChatBtn").addEventListener("click", exportCurrentChatMarkdown);
    document.getElementById("discoverOllamaBtn").addEventListener("click", async () => {
      const res = await fetch("/v1/system/discover-ollama", { method: "POST", headers: authHeaders() });
      if (checkAuthPrompt(res) || !res.ok) return;
      const data = await res.json();
      await loadSystemModal();
      await loadHealth();
      showToast(`${(data.discovered || []).length} ${t("ollamaDiscovered")}`);
    });
    document.getElementById("openAdminBtn").addEventListener("click", () => openModal("adminModal"));
    document.getElementById("openKeyBtn").addEventListener("click", () => openModal("keyModal"));
    document.getElementById("loadKeysBtn").addEventListener("click", loadAdminKeys);
    document.getElementById("createKeyBtn").addEventListener("click", createAdminKey);
    document.getElementById("themeToggleBtn").addEventListener("click", () => {
      applyTheme(theme === "dark" ? "light" : "dark");
      if (sidePanelOpen) renderSidePanel();
    });
    document.querySelectorAll(".lang-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        lang = btn.dataset.lang;
        localStorage.setItem("ai_kernel_lang", lang);
        applyTranslations();
        applyTheme(theme);
        loadHealth();
      });
    });

    const apiKeyEl = document.getElementById("apiKeyInput");
    const savedBearer = sessionStorage.getItem("ai_kernel_bearer");
    if (savedBearer) apiKeyEl.value = savedBearer;
    apiKeyEl.addEventListener("change", () => {
      const val = apiKeyEl.value.trim();
      if (val) sessionStorage.setItem("ai_kernel_bearer", val);
      else sessionStorage.removeItem("ai_kernel_bearer");
    });
    document.getElementById("saveBearerBtn").addEventListener("click", () => {
      const val = apiKeyEl.value.trim();
      if (val) sessionStorage.setItem("ai_kernel_bearer", val);
      else sessionStorage.removeItem("ai_kernel_bearer");
      loadProjects();
      loadConversations();
    });

    applyTheme(theme);
    applyTranslations();
    loadHealth();
    loadProjects();
    loadConversations();
