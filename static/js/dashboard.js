/**
 * ==========================================================================
 * CK ATS V2 - DASHBOARD INTELIGENTE CONTROLLER
 * JavaScript Puro, Modular e Reativo com Suporte a Fetch API & DOM Manipulation
 * ==========================================================================
 */

document.addEventListener('DOMContentLoaded', () => {
  'use strict';

  // ------------------------------------------------------------------------
  // 1. ESTADO DA APLICAÇÃO (State Management)
  // ------------------------------------------------------------------------
  const AppState = {
    metrics: {
      totalReceived: 5000,
      sanitizedWaste: 500,
      heuristicExtraction: 2300,
      aiProcessed: 2200,
      hoursSavedMonth: 120
    }
  };
  const podiumByJob = JSON.parse(
    document.getElementById('podium-data')?.textContent || '{}'
  );
  let activeCandidate = null;

  // ------------------------------------------------------------------------
  // 2. SISTEMA DE TOAST NOTIFICATIONS
  // ------------------------------------------------------------------------
  const toastContainer = document.getElementById('toast-container') || createToastContainer();

  function createToastContainer() {
    const el = document.createElement('div');
    el.id = 'toast-container';
    el.className = 'toast-container';
    document.body.appendChild(el);
    return el;
  }

  function showToast(message, type = 'info', duration = 3500) {
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    
    let icon = '🔔';
    if (type === 'success') icon = '✅';
    if (type === 'error' || type === 'danger') icon = '⚠️';
    if (type === 'process') icon = '⚙️';

    toast.innerHTML = `<span>${icon}</span> <span>${message}</span>`;
    toastContainer.appendChild(toast);

    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(100%)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  // ------------------------------------------------------------------------
  // 3. GERENCIADOR DE MODAIS (Acessibilidade & Abertura/Fechamento)
  // ------------------------------------------------------------------------
  function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';

    // Foco no primeiro input se existir
    const firstInput = modal.querySelector('input, textarea, select');
    if (firstInput) {
      setTimeout(() => firstInput.focus(), 100);
    }
  }

  function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (!modal) return;
    modal.classList.remove('active');
    document.body.style.overflow = '';
  }

  // Configurar listeners dos modais
  document.querySelectorAll('[data-open-modal]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const modalId = btn.getAttribute('data-open-modal');
      openModal(modalId);
    });
  });

  document.querySelectorAll('[data-close-modal]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const modal = btn.closest('.modal-overlay');
      if (modal) closeModal(modal.id);
    });
  });

  // Fechar ao clicar no overlay escuro
  document.querySelectorAll('.modal-overlay').forEach(modal => {
    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        closeModal(modal.id);
      }
    });
  });

  // Fechar com tecla ESC
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal-overlay.active').forEach(modal => {
        closeModal(modal.id);
      });
    }
  });

  // ------------------------------------------------------------------------
  // 4. RENDERIZAÇÃO DO PÓDIO DE TALENTOS (DOM Manipulation)
  // ------------------------------------------------------------------------
  const podiumGrid = document.getElementById('podium-grid');
  const jobSelect = document.getElementById('job-select');

  function renderPodium(jobKey) {
    if (!podiumGrid) return;

    podiumGrid.replaceChildren();
    const candidates = podiumByJob[String(jobKey)] || [];
    if (!jobKey || candidates.length === 0) {
      const emptyState = document.createElement('p');
      emptyState.className = 'podium-empty-state';
      emptyState.setAttribute('role', 'status');
      emptyState.textContent = jobKey
        ? 'Ainda não há candidatos aplicados a esta vaga.'
        : 'Cadastre uma vaga para visualizar o pódio.';
      podiumGrid.appendChild(emptyState);
      return;
    }

    candidates.forEach((candidate, index) => {
      const rank = index + 1;
      const card = document.createElement('div');
      card.className = `candidate-card rank-${rank}`;

      const header = document.createElement('div');
      header.className = 'candidate-header';
      const avatarWrapper = document.createElement('div');
      avatarWrapper.className = 'candidate-avatar-wrapper';
      const avatar = document.createElement('div');
      avatar.className = 'candidate-avatar';
      avatar.textContent = String(candidate.name || '?').trim().slice(0, 2).toUpperCase();
      const rankBadge = document.createElement('div');
      rankBadge.className = 'rank-badge';
      rankBadge.textContent = String(rank);
      avatarWrapper.append(avatar, rankBadge);

      const info = document.createElement('div');
      info.className = 'candidate-info';
      const name = document.createElement('h3');
      name.className = 'candidate-name';
      name.textContent = candidate.name;
      const title = document.createElement('p');
      title.className = 'candidate-title';
      title.textContent = candidate.title;
      const location = document.createElement('p');
      location.className = 'candidate-location';
      location.textContent = `📍 ${candidate.location}`;
      info.append(name, title, location);
      header.append(avatarWrapper, info);

      const scoreBox = document.createElement('div');
      scoreBox.className = 'match-score-box';
      const score = document.createElement('div');
      score.className = 'match-percentage';
      score.textContent = Number.isFinite(candidate.score)
        ? `${candidate.score.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`
        : 'Score indisponível';
      const scoreLabel = document.createElement('span');
      scoreLabel.className = 'match-formula-tag';
      scoreLabel.textContent = 'Score registrado';
      const status = document.createElement('span');
      status.className = 'status-pill';
      status.textContent = `● ${candidate.status}`;
      scoreBox.append(score, scoreLabel, status);

      const actions = document.createElement('div');
      actions.className = 'candidate-card-actions';
      const detailsButton = document.createElement('button');
      detailsButton.type = 'button';
      detailsButton.className = 'btn-dossie';
      detailsButton.textContent = '📄 Ver Dossiê';
      detailsButton.addEventListener('click', () => openCandidateDossie(candidate));
      actions.appendChild(detailsButton);

      card.append(header, scoreBox, actions);
      podiumGrid.appendChild(card);
    });
  }

  // Listener para troca de vaga no dropdown
  if (jobSelect) {
    jobSelect.addEventListener('change', (e) => {
      const selectedJob = e.target.value;
      renderPodium(selectedJob);
      showToast('Pódio da vaga atualizado.', 'info');
    });
  }

  // ------------------------------------------------------------------------
  // 5. DOSSIÊ DETALHADO DO CANDIDATO
  // ------------------------------------------------------------------------
  function openCandidateDossie(candidate) {
    const modal = document.getElementById('modal-dossie');
    if (!modal) return;

    document.getElementById('dossie-name').textContent = candidate.name;
    document.getElementById('dossie-title').textContent = candidate.title;
    document.getElementById('dossie-location').textContent = `📍 ${candidate.location}`;
    document.getElementById('dossie-match').textContent = Number.isFinite(candidate.score)
      ? `${candidate.score.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`
      : 'Score indisponível';
    document.getElementById('dossie-summary').textContent =
      candidate.summary || 'Resumo não informado.';

    openModal('modal-dossie');
  }

  // ------------------------------------------------------------------------
  // 6. DRAG & DROP CV UPLOAD & SIMULAÇÃO DA CAMADA 0 (Sanitizer Engine)
  // ------------------------------------------------------------------------
  const dropzone = document.getElementById('cv-dropzone');
  const fileInput = document.getElementById('cv-file-input');
  const uploadForm = document.getElementById('form-upload-cv');
  const sanitizerFeedback = document.getElementById('sanitizer-feedback');
  const uploadProgressBar = document.getElementById('upload-progress-fill');
  const uploadStatusText = document.getElementById('upload-status-text');

  if (dropzone && fileInput) {
    // Clique na dropzone dispara o file input
    dropzone.addEventListener('click', () => fileInput.click());

    // Eventos de arrastar
    ['dragenter', 'dragover'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.add('dragover');
      });
    });

    ['dragleave', 'drop'].forEach(eventName => {
      dropzone.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
        dropzone.classList.remove('dragover');
      });
    });

    // Drop de arquivos
    dropzone.addEventListener('drop', (e) => {
      const dt = e.dataTransfer;
      const files = dt.files;
      handleFilesSelected(files);
    });

    fileInput.addEventListener('change', (e) => {
      handleFilesSelected(e.target.files);
    });
  }

  async function handleFilesSelected(files) {
    if (!files || files.length === 0) return;
    
    const count = files.length;
    showToast(`Recebido(s) ${count} arquivo(s). Iniciando Pipeline de 4 Camadas...`, 'process');

    if (sanitizerFeedback) {
      sanitizerFeedback.style.display = 'block';
    }

    // Progresso visual da Camada 0 -> Camada 1 -> Camada 2 -> Camada 3
    let progress = 15;
    if (uploadProgressBar) uploadProgressBar.style.width = `${progress}%`;
    if (uploadStatusText) uploadStatusText.textContent = '⚙️ Camada 0: Sanitização, OCR e bloqueio de spams...';

    const stageTimer = setInterval(() => {
      if (progress < 85) {
        progress += 15;
        if (uploadProgressBar) uploadProgressBar.style.width = `${progress}%`;
        if (progress === 30 && uploadStatusText) uploadStatusText.textContent = '🔍 Camada 1: Extração Heurística fria via Regex...';
        if (progress === 60 && uploadStatusText) uploadStatusText.textContent = '🧠 Camada 2: Avaliação de Proficiência por IA...';
        if (progress === 75 && uploadStatusText) uploadStatusText.textContent = '📐 Camada 3: Execução Matemática do Score O(1)...';
      }
    }, 600);

    // Preparar FormData
    const formData = new FormData();
    for (let i = 0; i < files.length; i++) {
      formData.append('curriculos', files[i]);
    }

    const modalVagaSelect = document.getElementById('modal-upload-vaga-select');
    const podiumSelect = document.getElementById('vaga-select-podium');
    const idVaga = (modalVagaSelect && modalVagaSelect.value) || (podiumSelect && podiumSelect.value) || 1;
    formData.append('id_vaga', idVaga);

    try {
      const response = await fetch('/api/upload-cv', {
        method: 'POST',
        body: formData
      });

      clearInterval(stageTimer);

      const data = await response.json();

      if (response.ok && data.sucesso) {
        if (uploadProgressBar) uploadProgressBar.style.width = '100%';
        if (uploadStatusText) uploadStatusText.textContent = `✅ Sucesso! ${data.total} candidato(s) triado(s) com precisão.`;

        // Atualizar telemetria local
        AppState.metrics.totalReceived += data.total;
        AppState.metrics.heuristicExtraction += data.total;
        AppState.metrics.aiProcessed += data.total;
        updateTelemetryDOM();

        showToast(`Triagem concluída! ${data.total} candidato(s) processado(s).`, 'success');

        setTimeout(() => {
          closeModal('modal-upload');
          if (uploadProgressBar) uploadProgressBar.style.width = '0%';
          if (sanitizerFeedback) sanitizerFeedback.style.display = 'none';

          window.location.reload();
        }, 1200);

      } else {
        if (uploadProgressBar) uploadProgressBar.style.width = '100%';
        if (uploadStatusText) uploadStatusText.textContent = `⚠️ Erro: ${data.mensagem || 'Falha no processamento'}`;
        showToast(data.mensagem || 'Erro ao processar currículos.', 'error');
      }
    } catch (err) {
      clearInterval(stageTimer);
      if (uploadStatusText) uploadStatusText.textContent = '❌ Erro de conexão com o servidor.';
      showToast('Falha na comunicação com o servidor de triagem.', 'error');
    }
  }

  function updateTelemetryDOM() {
    const elTotal = document.getElementById('metric-total-received');
    const elWaste = document.getElementById('metric-sanitized-waste');
    const elExtract = document.getElementById('metric-heuristic-extract');
    const elAI = document.getElementById('metric-ai-matches');

    if (elTotal) elTotal.textContent = AppState.metrics.totalReceived.toLocaleString('pt-BR');
    if (elWaste) elWaste.textContent = AppState.metrics.sanitizedWaste.toLocaleString('pt-BR');
    if (elExtract) elExtract.textContent = AppState.metrics.heuristicExtraction.toLocaleString('pt-BR');
    if (elAI) elAI.textContent = AppState.metrics.aiProcessed.toLocaleString('pt-BR');
  }

  // ------------------------------------------------------------------------
  // 7. FORMULÁRIO DE CADASTRO DE VAGAS (Assíncrono / Fetch Ready)
  // ------------------------------------------------------------------------
  const formNovaVaga = document.getElementById('form-nova-vaga');
  if (formNovaVaga) {
    formNovaVaga.addEventListener('submit', (e) => {
      e.preventDefault();

      const titulo = document.getElementById('vaga-titulo').value;
      const departamento = document.getElementById('vaga-departamento').value;
      const habilidades = document.getElementById('vaga-habilidades').value;

      if (!titulo) {
        showToast('Por favor, preencha o título da vaga.', 'error');
        return;
      }

      // Preparado para Fetch API backend Flask
      const payload = {
        titulo: titulo,
        departamento: departamento,
        habilidades: habilidades
      };

      // Simulação de resposta rápida
      showToast(`Vaga "${titulo}" cadastrada com sucesso no sistema!`, 'success');
      formNovaVaga.reset();
      closeModal('modal-nova-vaga');
    });
  }

  // ------------------------------------------------------------------------
  // 8. GRÁFICO DE ROI E ECONOMIA DE HORAS (Chart.js / Canvas Responsivo)
  // ------------------------------------------------------------------------
  function initROIChart() {
    const canvas = document.getElementById('roiChart');
    if (!canvas) return;

    // Se a biblioteca Chart.js global estiver carregada
    if (typeof Chart !== 'undefined') {
      const ctx = canvas.getContext('2d');

      const gradientAutomated = ctx.createLinearGradient(0, 0, 0, 260);
      gradientAutomated.addColorStop(0, 'rgba(2, 132, 199, 0.45)');
      gradientAutomated.addColorStop(1, 'rgba(2, 132, 199, 0.02)');

      const gradientManual = ctx.createLinearGradient(0, 0, 0, 260);
      gradientManual.addColorStop(0, 'rgba(148, 163, 184, 0.35)');
      gradientManual.addColorStop(1, 'rgba(148, 163, 184, 0.02)');

      new Chart(ctx, {
        type: 'line',
        data: {
          labels: ['Wk 1', 'Wk 2', 'Wk 3', 'Wk 4', 'Wk 5', 'Wk 6', 'Wk 7', 'Wk 8'],
          datasets: [
            {
              label: 'Time Saved by Automation',
              data: [3.5, 6.0, 7.8, 9.5, 11.2, 13.0, 14.2, 15.5],
              borderColor: '#0284C7',
              backgroundColor: gradientAutomated,
              fill: true,
              tension: 0.35,
              borderWidth: 2.5,
              pointBackgroundColor: '#0284C7',
              pointRadius: 3,
              pointHoverRadius: 6
            },
            {
              label: 'Manual Screening Time',
              data: [10.5, 7.2, 5.8, 4.4, 3.8, 3.2, 2.5, 1.8],
              borderColor: '#94A3B8',
              backgroundColor: gradientManual,
              fill: true,
              tension: 0.35,
              borderWidth: 2,
              pointBackgroundColor: '#94A3B8',
              pointRadius: 2,
              pointHoverRadius: 5
            }
          ]
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: {
            legend: {
              position: 'top',
              align: 'center',
              labels: {
                boxWidth: 12,
                boxHeight: 12,
                usePointStyle: false,
                font: {
                  family: "'Plus Jakarta Sans', sans-serif",
                  size: 11,
                  weight: '600'
                },
                color: '#475569'
              }
            },
            tooltip: {
              backgroundColor: '#0F172A',
              titleFont: { family: "'Plus Jakarta Sans', sans-serif", size: 12, weight: '700' },
              bodyFont: { family: "'Plus Jakarta Sans', sans-serif", size: 12 },
              padding: 10,
              cornerRadius: 8,
              callbacks: {
                label: (item) => ` ${item.dataset.label}: ${item.formattedValue} hrs/sem`
              }
            }
          },
          scales: {
            x: {
              grid: { display: false },
              ticks: { color: '#64748B', font: { size: 11, weight: '500' } }
            },
            y: {
              min: 0,
              max: 16,
              ticks: {
                stepSize: 4,
                color: '#64748B',
                font: { size: 11 }
              },
              grid: {
                color: '#EEF2F6',
                drawBorder: false
              }
            }
          }
        }
      });
    } else {
      // Fallback nativo em Canvas se o CDN estiver offline
      drawFallbackChart(canvas);
    }
  }

  function drawFallbackChart(canvas) {
    const ctx = canvas.getContext('2d');
    const w = canvas.width = canvas.parentElement.clientWidth;
    const h = canvas.height = 200;

    ctx.clearRect(0, 0, w, h);
    ctx.strokeStyle = '#0284C7';
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(30, h - 30);
    ctx.bezierCurveTo(w / 3, h - 50, (w * 2) / 3, 50, w - 20, 20);
    ctx.stroke();

    ctx.fillStyle = '#64748B';
    ctx.font = '11px sans-serif';
    ctx.fillText('Gráfico de Economia Operacional Ativo (Chart.js)', 30, 20);
  }

  // ------------------------------------------------------------------------
  // 10. BUSCA GLOBAL EM TEMPO REAL
  // ------------------------------------------------------------------------
  const globalSearch = document.getElementById('global-search');
  if (globalSearch) {
    globalSearch.addEventListener('input', (e) => {
      const term = e.target.value.toLowerCase().trim();
      if (!term) return;

      // Filtra visualmente nos cards de pódio
      const cards = document.querySelectorAll('.candidate-card');
      cards.forEach(card => {
        const text = card.textContent.toLowerCase();
        if (text.includes(term)) {
          card.style.display = 'flex';
          card.style.opacity = '1';
        } else {
          card.style.opacity = '0.3';
        }
      });
    });
  }

  // ------------------------------------------------------------------------
  // 11. INICIALIZAÇÃO GERAL
  // ------------------------------------------------------------------------
  renderPodium(jobSelect ? jobSelect.value : '');
  initROIChart();
  updateTelemetryDOM();

  // Mensagem inicial de boas-vindas do sistema
  setTimeout(() => {
    showToast('Cockpit CK ATS V2 pronto. Telemetria e Pódio sincronizados.', 'info', 2800);
  }, 400);
});
