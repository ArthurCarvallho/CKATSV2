/**
 * ==========================================================================
 * CK ATS V2 - CONTROLADOR DE TEMA & PREFERÊNCIAS GLOBAIS
 * Gerenciamento de Tema Claro/Escuro (Persistência em localStorage) e Idioma
 * ==========================================================================
 */

(function () {
  const THEME_KEY = "ck_ats_theme";
  const root = document.documentElement;

  // 1. Inicialização do Tema Imediata (Prevenção de FOUC)
  const savedTheme = localStorage.getItem(THEME_KEY);
  if (savedTheme) {
    root.setAttribute("data-theme", savedTheme);
  } else if (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
    root.setAttribute("data-theme", "dark");
  } else {
    root.setAttribute("data-theme", "light");
  }

  // 2. Event Listeners após o carregamento do DOM
  document.addEventListener("DOMContentLoaded", () => {
    const themeBtn = document.getElementById("theme-toggle-btn");
    const currentTheme = root.getAttribute("data-theme") || "light";
    
    if (themeBtn) {
      themeBtn.innerHTML = currentTheme === "dark" ? "☀️" : "🌙";
      themeBtn.setAttribute("title", currentTheme === "dark" ? "Alternar para Modo Claro" : "Alternar para Modo Escuro");

      themeBtn.addEventListener("click", () => {
        const activeTheme = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
        root.setAttribute("data-theme", activeTheme);
        localStorage.setItem(THEME_KEY, activeTheme);
        document.dispatchEvent(new CustomEvent("ck-ats:theme-changed"));

        themeBtn.innerHTML = activeTheme === "dark" ? "☀️" : "🌙";
        themeBtn.setAttribute("title", activeTheme === "dark" ? "Alternar para Modo Claro" : "Alternar para Modo Escuro");
        
        window.showToast?.(`Tema alterado para ${activeTheme === 'dark' ? 'Modo Escuro' : 'Modo Claro'}`);
      });
    }

    // Gerenciador de Modais Globais
    document.querySelectorAll("[data-open-modal]").forEach(btn => {
      btn.addEventListener("click", () => {
        const modalId = btn.getAttribute("data-open-modal");
        const modal = document.getElementById(modalId);
        if (modal) modal.classList.add("open");
      });
    });

    document.querySelectorAll("[data-close-modal]").forEach(btn => {
      btn.addEventListener("click", () => {
        const modal = btn.closest(".modal-overlay");
        if (modal) modal.classList.remove("open");
      });
    });

    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape") {
        document.querySelectorAll(".modal-overlay.open").forEach(modal => modal.classList.remove("open"));
      }
    });
  });

  // Função Global de Toast
  window.showToast = function (message, type = "info") {
    let container = document.getElementById("toast-container");
    if (!container) {
      container = document.createElement("div");
      container.id = "toast-container";
      container.className = "toast-container";
      document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>ℹ️</span> <span>${message}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = "0";
      setTimeout(() => toast.remove(), 300);
    }, 3500);
  };
})();
