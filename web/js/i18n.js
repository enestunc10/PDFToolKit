/**
 * Internationalization Manager (TR / EN)
 */

const I18N = {
  currentLang: 'tr',
  dict: {},

  async init(lang = 'tr') {
    this.currentLang = lang;
    try {
      this.dict = await API.getTranslations(lang) || {};
      this.applyTranslations();
    } catch (e) {
      console.warn("Could not fetch translations from backend:", e);
      this.dict = {};
    }
  },

  async setLanguage(lang) {
    if (this.currentLang === lang) return;
    const prevLang = this.currentLang;
    this.currentLang = lang;
    try {
      this.dict = await API.getTranslations(lang) || {};
    } catch (e) {
      console.warn("Could not fetch translations for language:", lang, e);
      this.currentLang = prevLang;
      return;
    }
    this.applyTranslations();
    
    // Update active lang button UI
    document.querySelectorAll('.lang-btn').forEach(btn => {
      btn.classList.toggle('active', btn.dataset.lang === lang);
    });

    // Notify App to update active header title & description
    if (window.App && typeof window.App.switchView === 'function') {
      window.App.switchView(window.App.currentView);
    }
  },

  t(key, fallback = '') {
    if (!this.dict) return fallback || key;
    return this.dict[key] || fallback || key;
  },

  applyTranslations() {
    if (!this.dict) return;
    document.querySelectorAll('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      if (this.dict[key]) {
        if (el.tagName === 'INPUT' && el.type === 'text') {
          el.placeholder = this.dict[key];
        } else {
          el.textContent = this.dict[key];
        }
      }
    });
  }
};
