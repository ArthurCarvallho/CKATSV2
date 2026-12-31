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
      scoreLabel.textContent = 'Pontuação de exemplo';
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

        if (data.ia_indisponivel) {
          const chaveAusente = data.processados.some(
            item => item.ia_modo === 'demonstração sem chave de IA'
          );
          const avisoIA = chaveAusente
            ? 'A chave de IA não está configurada; a avaliação foi simulada.'
            : 'A chamada de IA falhou; a avaliação foi simulada.';
          uploadStatusText.textContent = `Triagem concluída para ${data.total} perfil(is). ${avisoIA}`;
          showToast(avisoIA, 'error');
        } else {
          showToast(`Triagem concluída! ${data.total} candidato(s) processado(s).`, 'success');
        }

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

  // ------------------------------------------------------------------------
  // Inicialização geral
  // ------------------------------------------------------------------------
  renderPodium(jobSelect ? jobSelect.value : '');

  // Mensagem inicial de boas-vindas do sistema
  setTimeout(() => {
    showToast('Demonstração de triagem pronta.', 'info', 2800);
  }, 400);
});
