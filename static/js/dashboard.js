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
    activeJobId: 'vaga-1',
    jobs: {
      'vaga-1': {
        id: '#0798D3',
        title: 'Sr. Full Stack Developer',
        department: 'Engenharia de Software',
        candidatesCount: 142,
        podium: [
          {
            id: 101,
            name: 'Lucas Cavalcanti',
            title: 'Senior Python & React Engineer',
            location: 'São Paulo, SP (Remoto)',
            match: 98,
            status: 'Excelente',
            statusClass: 'status-excelente',
            avatar: 'LC',
            avatarBg: '#0284C7',
            skills: ['Python 3.12', 'FastAPI', 'React', 'Docker', 'PostgreSQL', 'AWS'],
            matchedSkills: ['Python 3.12', 'FastAPI', 'React', 'Docker'],
            experienceYears: '7 anos',
            hardScore: 99,
            softScore: 94,
            expScore: 98,
            camadaZeroOk: true,
            summary: 'Especialista em microsserviços escaláveis, liderança técnica de squads e pipelines CI/CD de alto volume.'
          },
          {
            id: 102,
            name: 'Mariana Duarte',
            title: 'Full Stack Web Developer',
            location: 'Belo Horizonte, MG (Híbrido)',
            match: 94,
            status: 'Excelente',
            statusClass: 'status-excelente',
            avatar: 'MD',
            avatarBg: '#059669',
            skills: ['Python', 'Django', 'TypeScript', 'Node.js', 'MySQL', 'GCP'],
            matchedSkills: ['Python', 'TypeScript', 'Node.js', 'MySQL'],
            experienceYears: '5 anos',
            hardScore: 95,
            softScore: 92,
            expScore: 93,
            camadaZeroOk: true,
            summary: 'Sólida experiência no ecossistema Python/TypeScript e construção de APIs RESTful integradas a mensageria.'
          },
          {
            id: 103,
            name: 'Gabriel Siqueira',
            title: 'Backend Developer (Python/Go)',
            location: 'Curitiba, PR (Remoto)',
            match: 89,
            status: 'Promissor',
            statusClass: 'status-promissor',
            avatar: 'GS',
            avatarBg: '#D97706',
            skills: ['Python', 'Golang', 'FastAPI', 'Redis', 'Docker', 'Kubernetes'],
            matchedSkills: ['Python', 'FastAPI', 'Docker'],
            experienceYears: '4 anos',
            hardScore: 90,
            softScore: 86,
            expScore: 88,
            camadaZeroOk: true,
            summary: 'Foco em performance de banco de dados e arquitetura orientada a eventos. Boa proficiência em concorrência.'
          }
        ]
      },
      'vaga-2': {
        id: '#0798D4',
        title: 'Sr. Product Manager',
        department: 'Produto & Estratégia',
        candidatesCount: 88,
        podium: [
          {
            id: 201,
            name: 'Beatriz Vasconcelos',
            title: 'Lead Product Manager - SaaS B2B',
            location: 'Rio de Janeiro, RJ (Remoto)',
            match: 96,
            status: 'Excelente',
            statusClass: 'status-excelente',
            avatar: 'BV',
            avatarBg: '#0284C7',
            skills: ['Product Discovery', 'Scrum', 'Data Analytics', 'OKR', 'Figma', 'Mixpanel'],
            matchedSkills: ['Product Discovery', 'Data Analytics', 'OKR', 'Scrum'],
            experienceYears: '8 anos',
            hardScore: 97,
            softScore: 96,
            expScore: 95,
            camadaZeroOk: true,
            summary: 'Histórico comprovado em aumento de retenção e lançamentos de módulos enterprise para RH e FinTech.'
          },
          {
            id: 202,
            name: 'Felipe Alencar',
            title: 'Senior PM / Agile Coach',
            location: 'São Paulo, SP (Presencial)',
            match: 91,
            status: 'Excelente',
            statusClass: 'status-excelente',
            avatar: 'FA',
            avatarBg: '#059669',
            skills: ['Roadmapping', 'User Research', 'SQL', 'Jira', 'Growth'],
            matchedSkills: ['Roadmapping', 'User Research', 'SQL'],
            experienceYears: '6 anos',
            hardScore: 92,
            softScore: 89,
            expScore: 91,
            camadaZeroOk: true,
            summary: 'Focado em métricas norte-estrela e alinhamento executivo entre squads de engenharia e stakeholders.'
          },
          {
            id: 203,
            name: 'Camila Peixoto',
            title: 'Product Owner & UX Specialist',
            location: 'Florianópolis, SC (Remoto)',
            match: 86,
            status: 'Requer Análise',
            statusClass: 'status-analise',
            avatar: 'CP',
            avatarBg: '#D97706',
            skills: ['Product Design', 'Analytics', 'Agile', 'B2B Workflow'],
            matchedSkills: ['Product Design', 'Agile'],
            experienceYears: '3.5 anos',
            hardScore: 85,
            softScore: 88,
            expScore: 84,
            camadaZeroOk: true,
            summary: 'Transição recente de Product Designer para PM. Grande domínio visual e de fluxos de usuário.'
          }
        ]
      },
      'vaga-3': {
        id: '#0798D5',
        title: 'Marketing Director',
        department: 'Growth & Vendas',
        candidatesCount: 65,
        podium: [
          {
            id: 301,
            name: 'Rodrigo Medeiros',
            title: 'Head of Growth & Demand Gen',
            location: 'São Paulo, SP (Híbrido)',
            match: 95,
            status: 'Excelente',
            statusClass: 'status-excelente',
            avatar: 'RM',
            avatarBg: '#0284C7',
            skills: ['Performance Marketing', 'Inbound', 'Hubspot', 'SEO', 'Leadership', 'CAC/LTV'],
            matchedSkills: ['Performance Marketing', 'Hubspot', 'CAC/LTV', 'SEO'],
            experienceYears: '9 anos',
            hardScore: 96,
            softScore: 93,
            expScore: 96,
            camadaZeroOk: true,
            summary: 'Gestão de orçamentos de R$ 500k/mês com foco em tração B2B de tickets médios e altos.'
          },
          {
            id: 302,
            name: 'Juliana Prado',
            title: 'Marketing Strategist',
            location: 'Campinas, SP (Remoto)',
            match: 88,
            status: 'Promissor',
            statusClass: 'status-promissor',
            avatar: 'JP',
            avatarBg: '#059669',
            skills: ['Content Strategy', 'Branding', 'Analytics', 'Google Ads'],
            matchedSkills: ['Branding', 'Analytics', 'Google Ads'],
            experienceYears: '5 anos',
            hardScore: 89,
            softScore: 90,
            expScore: 86,
            camadaZeroOk: true,
            summary: 'Especialista em campanhas institucionais e posicionamento de autoridade no LinkedIn e mídia paga.'
          },
          {
            id: 303,
            name: 'Thiago Nogueira',
            title: 'Growth Specialist',
            location: 'Porto Alegre, RS (Remoto)',
            match: 83,
            status: 'Requer Análise',
            statusClass: 'status-analise',
            avatar: 'TN',
            avatarBg: '#D97706',
            skills: ['Growth Hacking', 'Paid Media', 'Copywriting', 'Zapier'],
            matchedSkills: ['Growth Hacking', 'Paid Media'],
            experienceYears: '3 anos',
            hardScore: 84,
            softScore: 82,
            expScore: 81,
            camadaZeroOk: true,
            summary: 'Forte background em experimentos rápidos de teste A/B para topo de funil.'
          }
        ]
      }
    },
    metrics: {
      totalReceived: 5000,
      sanitizedWaste: 500,
      heuristicExtraction: 2300,
      aiProcessed: 2200,
      hoursSavedMonth: 120
    }
  };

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
    const jobData = AppState.jobs[jobKey];
    if (!jobData || !podiumGrid) return;

    podiumGrid.innerHTML = '';

    jobData.podium.forEach((candidato, index) => {
      const rank = index + 1;
      const rankClass = `rank-${rank}`;

      const card = document.createElement('div');
      card.className = `candidate-card ${rankClass}`;
      card.setAttribute('data-candidate-id', candidato.id);

      const skillsHtml = candidato.skills.map(s => {
        const isMatched = candidato.matchedSkills.includes(s);
        return `<span class="skill-chip ${isMatched ? 'matched' : ''}">${s}</span>`;
      }).join('');

      card.innerHTML = `
        <div class="candidate-header">
          <div class="candidate-avatar-wrapper">
            <div class="candidate-avatar" style="background-color: ${candidato.avatarBg}; color: #FFFFFF;">
              ${candidato.avatar}
            </div>
            <div class="rank-badge">${rank}</div>
          </div>
          <div class="candidate-info">
            <h3 class="candidate-name">${candidato.name}</h3>
            <p class="candidate-title">${candidato.title}</p>
            <p class="candidate-location">📍 ${candidato.location}</p>
          </div>
        </div>

        <div class="match-score-box">
          <div class="match-percentage">${candidato.match}%</div>
          <span class="match-formula-tag">Aderência Algorítmica</span>
          <span class="status-pill ${candidato.statusClass}">
            ● ${candidato.status}
          </span>
        </div>

        <div class="candidate-skills">
          ${skillsHtml}
        </div>

        <div class="candidate-card-actions">
          <button type="button" class="btn-dossie" data-candidate-detail="${candidato.id}">
            📄 Ver Dossiê
          </button>
          <button type="button" class="btn-move" data-candidate-action="advance" data-candidate-id="${candidato.id}">
            Mover Etapa ➔
          </button>
        </div>
      `;

      podiumGrid.appendChild(card);
    });

    // Re-vincular eventos de clique nos novos botões gerados
    attachCandidateCardEvents();
  }

  function attachCandidateCardEvents() {
    // Abertura de Dossiê
    document.querySelectorAll('[data-candidate-detail]').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const candId = parseInt(btn.getAttribute('data-candidate-detail'), 10);
        openCandidateDossie(candId);
      });
    });

    // Mover de etapa
    document.querySelectorAll('[data-candidate-action="advance"]').forEach(btn => {
      btn.addEventListener('click', (e) => {
        e.preventDefault();
        const candId = btn.getAttribute('data-candidate-id');
        showToast(`Candidato #${candId} movido para etapa de Entrevista Técnica!`, 'success');
      });
    });
  }

  // Listener para troca de vaga no dropdown
  if (jobSelect) {
    jobSelect.addEventListener('change', (e) => {
      const selectedJob = e.target.value;
      AppState.activeJobId = selectedJob;
      renderPodium(selectedJob);
      showToast(`Exibindo ranqueamento da vaga: ${AppState.jobs[selectedJob].title}`, 'info');
    });
  }

  // ------------------------------------------------------------------------
  // 5. DOSSIÊ DETALHADO DO CANDIDATO
  // ------------------------------------------------------------------------
  function openCandidateDossie(candidateId) {
    let candidate = null;
    for (const key in AppState.jobs) {
      const found = AppState.jobs[key].podium.find(c => c.id === candidateId);
      if (found) {
        candidate = found;
        break;
      }
    }

    if (!candidate) {
      showToast('Candidato não localizado.', 'error');
      return;
    }

    const modal = document.getElementById('modal-dossie');
    if (!modal) return;

    document.getElementById('dossie-name').textContent = candidate.name;
    document.getElementById('dossie-title').textContent = candidate.title;
    document.getElementById('dossie-location').textContent = `📍 ${candidate.location} • Experiência: ${candidate.experienceYears}`;
    document.getElementById('dossie-match').textContent = `${candidate.match}%`;
    document.getElementById('dossie-hard').textContent = `${candidate.hardScore}%`;
    document.getElementById('dossie-soft').textContent = `${candidate.softScore}%`;
    document.getElementById('dossie-exp').textContent = `${candidate.expScore}%`;
    document.getElementById('dossie-summary').textContent = candidate.summary;

    const skillsContainer = document.getElementById('dossie-skills');
    if (skillsContainer) {
      skillsContainer.innerHTML = candidate.skills.map(s => 
        `<span class="skill-chip ${candidate.matchedSkills.includes(s) ? 'matched' : ''}">${s}</span>`
      ).join('');
    }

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

          // Recarregar dados se estiver no Cockpit ou Pipeline
          if (typeof renderPodium === 'function') {
            fetchPodium(AppState.selectedVagaId || idVaga);
          }
          if (window.location.pathname.includes('/vagas/') && window.location.pathname.includes('/pipeline')) {
            window.location.reload();
          }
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
  // 9. BOTÕES DE AÇÃO NA TABELA DE VAGAS ATIVAS
  // ------------------------------------------------------------------------
  document.querySelectorAll('[data-analyze-job]').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const jobId = btn.getAttribute('data-analyze-job');
      
      if (jobSelect) {
        jobSelect.value = jobId;
        AppState.activeJobId = jobId;
        renderPodium(jobId);
      }

      // Scroll suave até o Pódio
      const podiumSection = document.getElementById('section-podium');
      if (podiumSection) {
        podiumSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }

      showToast(`Ranqueamento ativado para: ${AppState.jobs[jobId]?.title || 'Vaga Selecionada'}`, 'success');
    });
  });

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
  renderPodium(AppState.activeJobId);
  initROIChart();
  updateTelemetryDOM();

  // Mensagem inicial de boas-vindas do sistema
  setTimeout(() => {
    showToast('Cockpit CK ATS V2 pronto. Telemetria e Pódio sincronizados.', 'info', 2800);
  }, 400);
});
