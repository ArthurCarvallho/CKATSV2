UPDATE public.audit_logs
SET ip_origem = NULL
WHERE id_empresa = 1
  AND ip_origem IS NOT NULL;

CREATE OR REPLACE FUNCTION public.cleanup_demo_visitor_data()
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    deleted_rows INTEGER := 0;
    affected_rows INTEGER;
BEGIN
    DELETE FROM public.candidato_vaga
    WHERE created_by_demo = TRUE
      AND is_demo_seed = FALSE
      AND data_aplicacao < CURRENT_TIMESTAMP - INTERVAL '5 days';
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    deleted_rows := deleted_rows + affected_rows;

    DELETE FROM public.candidato
    WHERE created_by_demo = TRUE
      AND is_demo_seed = FALSE
      AND data_cadastro < CURRENT_TIMESTAMP - INTERVAL '5 days'
      AND NOT EXISTS (
          SELECT 1
          FROM public.candidato_vaga cv
          WHERE cv.id_candidato = candidato.id_candidato
      );
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    deleted_rows := deleted_rows + affected_rows;

    DELETE FROM public.vagas
    WHERE created_by_demo = TRUE
      AND is_demo_seed = FALSE
      AND data_criacao < CURRENT_TIMESTAMP - INTERVAL '5 days'
      AND NOT EXISTS (
          SELECT 1
          FROM public.candidato_vaga cv
          WHERE cv.id_vaga = vagas.id_vaga
            AND cv.data_aplicacao >= CURRENT_TIMESTAMP - INTERVAL '5 days'
      );
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    deleted_rows := deleted_rows + affected_rows;

    DELETE FROM public.audit_logs
    WHERE created_by_demo = TRUE
      AND data_registro < CURRENT_TIMESTAMP - INTERVAL '5 days';
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    deleted_rows := deleted_rows + affected_rows;

    DELETE FROM public.habilidades h
    WHERE h.created_by_demo = TRUE
      AND h.is_demo_seed = FALSE
      AND h.created_at < CURRENT_TIMESTAMP - INTERVAL '5 days'
      AND NOT EXISTS (
          SELECT 1
          FROM public.vaga_habilidade vh
          WHERE vh.id_habilidade = h.id_habilidade
      );
    GET DIAGNOSTICS affected_rows = ROW_COUNT;
    deleted_rows := deleted_rows + affected_rows;

    RETURN deleted_rows;
END;
$$;
