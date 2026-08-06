/**
 * ==========================================================================
 * CK ATS V2 - CONTROLADOR DO PIPELINE KANBAN
 * Manipulação do DOM e Requisições Assíncronas (Fetch API)
 * ==========================================================================
 */

document.addEventListener("DOMContentLoaded", () => {
  // Listener para troca de etapa via seletor
  document.querySelectorAll(".stage-select").forEach(select => {
    select.addEventListener("change", async (e) => {
      const idAplicacao = select.getAttribute("data-id-aplicacao");
      const novoStatus = select.value;

      try {
        const response = await fetch("/api/pipeline/mover-status", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            id_aplicacao: idAplicacao,
            novo_status: novoStatus
          })
        });

        const data = await response.json();
        if (data.sucesso) {
          window.showToast?.(`Candidato movido para etapa: ${novoStatus}`);
          // Recarrega suavemente a visão para reposicionar o card na coluna correta
          setTimeout(() => window.location.reload(), 600);
        } else {
          alert(data.mensagem || "Erro ao mover candidato.");
        }
      } catch (err) {
        console.error("Erro na requisição Fetch:", err);
      }
    });
  });

  // Filtro em tempo real no Kanban
  const filterInput = document.getElementById("kanban-filter");
  if (filterInput) {
    filterInput.addEventListener("input", (e) => {
      const query = e.target.value.toLowerCase();
      document.querySelectorAll(".kanban-card").forEach(card => {
        const name = card.querySelector(".candidate-name")?.textContent.toLowerCase() || "";
        const role = card.querySelector(".candidate-role")?.textContent.toLowerCase() || "";
        if (name.includes(query) || role.includes(query)) {
          card.style.display = "block";
        } else {
          card.style.display = "none";
        }
      });
    });
  }
});
