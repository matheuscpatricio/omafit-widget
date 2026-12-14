/*
  A etapa 2 é enviada por e-mail. A tabela não deve mais aceitar
  insert ou update anônimo: a política antiga de update alcançava
  todas as linhas em andamento.
*/

DROP POLICY IF EXISTS hiring_etapa2_insert_anon ON public.hiring_etapa2_responses;
DROP POLICY IF EXISTS hiring_etapa2_update_own_in_progress ON public.hiring_etapa2_responses;
