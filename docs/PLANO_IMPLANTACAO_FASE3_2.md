# Social SLAX — plano de implantação da Fase 3.2

**PLANO NÃO EXECUTADO. Produção permanece 0.3.1 / 005_editorial.** A aprovação de desenvolvimento da Fase 3.2 não autoriza esta implantação, inferência ou gastos.

## Escopo futuro para aprovação

Implantar somente a preparação da Fase 3.2 e a migração aditiva **006_generation** nos componentes próprios Social. Manter oito serviços saudáveis, PostgreSQL/Redis e volumes atuais, Nginx/DNS/portas existentes, Qwen e demais projetos preservados.

A release futura mantém provedores externos bloqueados, Qwen editorial desativado, orçamento pago zero e `local_fixture` bloqueado em produção. O MP4 sintético demonstrado é um teste isolado e não equivale a habilitar geração real no domínio. Transporte real de provedores e ingestão de seus arquivos precisam de autorização e trabalho específico; não são habilitados por este rollout.

## Pré-condições

1. Aprovação explícita após leitura dos relatórios, matriz de provedores e rollback.
2. Baseline fresca de containers/processos/configurações, CPU/RAM/swap/disco e filas; aguardar tarefas próprias sem purgar Redis.
3. Backup fresco de banco, mídias, código, Compose e segredos; restaurar em banco/volume isolados e conferir registros/hashes.
4. Preservar imagens originais 0.3.1 e artefatos de rollback compatíveis com planos 3.2; validar seus IDs e teste de leitura contra 006.
5. Comparar alterações de usuários entre o candidato e o código em produção. Sincronizar apenas fontes revisadas, sem excluir arquivos ou copiar fixtures/segredos do desenvolvimento.
6. Promover metadados do candidato `0.3.2-dev` para a release aprovada, reconstruir e validar o build. Esta promoção ainda não ocorreu.

## Construção controlada

No workspace isolado confirmado `/opt/slax-social/private/development/phase32/workspace`, construir sequencialmente com CPU/RAM limitados e tags exclusivas. Exemplo para o candidato, sem execução implícita:

```sh
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  -t slax-social-api:phase32-candidate backend
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  --build-arg API_BASE_IMAGE=slax-social-api:phase32-candidate \
  -f backend/Dockerfile.studio -t slax-social-studio:phase32-candidate backend
DOCKER_BUILDKIT=0 docker build --memory 768m --cpu-quota 100000 --cpu-period 100000 \
  -t slax-social-web:phase32-candidate frontend
```

O argumento explícito do worker de vídeo evita herdar a API 0.3.1 antiga. A imagem de ferramentas `phase32`, que contém browser/testes, não é imagem runtime. Nenhuma imagem runtime candidata da 3.2 foi implantada nesta fase.

## Migração e troca após autorização

1. Preparar Compose com referências às imagens aprovadas e validar `docker compose config --quiet`, sem imprimir segredos.
2. Manter `AV_QWEN_ENABLED=false`, `AV_QWEN_REAL_AUTHORIZED=false`, `AV_LOCAL_FIXTURE_RENDER=false` e limites financeiros zero. Preservar `ENVIRONMENT=production`; não usar ambiente de teste para contornar bloqueios.
3. Aplicar `alembic upgrade head` somente na tarefa de migração autorizada. A 006 acrescenta três tabelas e a coluna mensal nullable; não apaga registros existentes.
4. Atualizar somente API, worker, scheduler, ponte própria Qwen, video-worker e web, com `up -d --no-deps --no-build`. A ponte não é o processo Qwen compartilhado. PostgreSQL/Redis e host Nginx não entram na troca.
5. Aguardar prontidão e oito health checks saudáveis. Pode existir breve indisponibilidade na troca dos containers próprios; o ambiente atual não tem réplica redundante.

## Validação e critérios de interrupção

- Domínio HTTPS, assets, autenticação/perfis/origem, radar, pautas, estúdio e arquivos antigos.
- Esquema 006 e privilégios da aplicação; nenhum dado anterior removido.
- Catálogo/storyboard, versões e preços desconhecidos claramente indicados; somente simulação em produção, sem vídeo real ou inferência.
- Qwen editorial, APIs pagas e publicação continuam bloqueados; criação de consentimento de teste não aprova conteúdo.
- Filas, heartbeat, leases, cache, reconciliação e observabilidade; sessões técnicas auditadas/expiradas.
- 21 containers de outros projetos e db/redis Social com IDs/horários preservados; Qwen/OpenJarvis/Nginx estáveis; configurações do Nginx iguais.
- Conferência visual autenticada desktop/mobile e observação operacional após a troca.

Interromper se houver falha de migração, readiness persistente, regressão de dados/permissões, fila sem avanço ou pressão de recursos sobre serviços compartilhados. Aplicar o [rollback compatível](PLANO_ROLLBACK_FASE3_2.md) quando necessário; não reiniciar outros projetos para acomodar a release.

## Autorizações separadas

A implantação da preparação não autoriza chamar provedores, contratar assinaturas, criar GPU/EC2, habilitar inferência ou publicar. O piloto real precisa de provedor/conta/tarifa confirmados, direitos dos insumos, orçamento máximo explícito, consentimento humano e validação controlada de ponta a ponta. Etapas futuras não são iniciadas automaticamente.
