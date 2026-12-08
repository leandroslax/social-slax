# Social SLAX — rollback da Fase 3.2

**PROCEDIMENTO PREPARADO; NÃO APLICADO EM PRODUÇÃO.** A produção continua na versão 0.3.1 original. A autorização de desenvolvimento permite somente ensaios isolados.

## Problema específico de compatibilidade

A imagem 0.3.1 original rejeita campos extras nos planos e não aceita duração de 15 s. Depois de existirem planos 3.2 no banco, voltar somente para essa imagem pode causar erro ao listar seus históricos. Não é suficiente afirmar que tabelas aditivas garantem compatibilidade de todos os documentos JSON.

Para preservar os dados, foi preparado `backend/Dockerfile.rollback32`: usa o runtime **0.3.1** e substitui somente o contrato **tipado** de planos, permitindo os novos campos e 15 s. Não troca a validação por `extra=ignore` nem acrescenta os endpoints de geração da 3.2.

Artefatos exclusivos previstos para o rollback:

- `slax-social-api:rollback031-compatible32`
- `slax-social-studio:rollback031-compatible32`
- Frontend original `slax-social-web:0.3.1`

As imagens originais 0.3.1 permanecem preservadas. Os resultados do ensaio são registrados nas evidências; o artefato de compatibilidade não foi promovido nem executado como serviço permanente.

## Construção reproduzível dos artefatos

```sh
DOCKER_BUILDKIT=0 docker build --memory 256m --cpu-quota 50000 --cpu-period 100000 \
  -f backend/Dockerfile.rollback32 -t slax-social-api:rollback031-compatible32 backend
DOCKER_BUILDKIT=0 docker build --memory 256m --cpu-quota 50000 --cpu-period 100000 \
  --build-arg ROLLBACK_BASE=slax-social-studio:0.3.1 \
  -f backend/Dockerfile.rollback32 -t slax-social-studio:rollback031-compatible32 backend
```

## Procedimento após uma implantação futura autorizada

1. Identificar a falha e preservar logs. Suspender novas execuções próprias e aguardar ou cancelar de forma auditada os jobs 3.2 em andamento. Se necessário, interromper temporariamente somente a entrada web/API Social na janela de rollback autorizada, mantendo os workers até a drenagem; não alterar Nginx do host. Não purgar filas.
2. Conferir que não restam jobs 3.2 `queued/running` e que as reservas correspondentes estão reconciliadas/liberadas. O worker antigo não deve receber uma nova execução 3.2 pendente.
3. Guardar o Compose da release que falhou. Usar um overlay revisado apontando API, worker, scheduler e ponte própria para `slax-social-api:rollback031-compatible32`, video-worker para o artefato studio compatível e web para 0.3.1.
4. Executar somente `up -d --no-deps --no-build` nesses seis componentes. Não executar migração usando a imagem antiga, que não contém a revisão Alembic 006.
5. **Manter schema 006**, planos, consentimentos, reservas, caches, mídias e auditoria. Não fazer downgrade ou exclusão de novos planos para viabilizar o retorno.
6. Revalidar oito serviços, HTTPS, login, histórico de planos 15/30/45/60 s, radar, pautas, mídia protegida e filas. Confirmar os serviços compartilhados inalterados.
7. Replanejar a correção; não reativar provedores ou inferência para testar recuperação.

## Recuperação de dados

Caso o incidente envolva dados, restaurar primeiro o backup fresco em outro banco/volume. Comparar registros e arquivos antes de qualquer ação no principal. Substituir/restaurar por cima do banco ou remover artefatos requer autorização específica; não é parte automática deste rollback de código.

Não usar `down -v`, prune, exclusão de redes/volumes ou restart de Qwen/Nginx/OpenJarvis. Backups, imagens, resultados do ensaio e volumes isolados permanecem retidos até decisão do usuário.

## Limites

O ensaio cobre leitura/validação dos documentos e histórico pela API 0.3.1 compatível no schema 006 isolado. Não é ensaio de troca de tráfego em produção, nem homologação do frontend antigo para configurar as novas opções. O painel 3.2 deixa de aparecer ao retornar ao frontend 0.3.1; os dados continuam preservados para uma release posterior.
