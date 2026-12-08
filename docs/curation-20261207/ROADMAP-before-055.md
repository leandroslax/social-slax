# Roadmap — estado real em 07/12/2026

## Entregue nesta versão 0.5.4

Alibaba editorial com orçamento e ação explícita; estado real dos provedores; importação literal de pauta aprovada para formulário; upload validado; correções FFmpeg/capa; direitos revogados bloqueiam resultado final; download autenticado; polling e erros claros. Implantação limitada a API/web/vídeo, sem migration. Testes e evidências no relatório.

## Próximas prioridades, ainda pendentes

1. Homologar isolamento de ambientes e participação de duas pessoas na mesma operação, antes de adicionar contas que exijam privacidade. Recuperar dados antigos apenas mediante backup/acesso legítimo.
2. Ligar integralmente novos projetos da conversa ao Estúdio e migrar ações legadas do Radar para o provedor selecionado.
3. Integrar conectores oficiais Meta/YouTube com credenciais, permissões e homologação; publicação exige autorização específica.
4. Configurar provedores profissionais de voz/imagem/vídeo e seus tetos, se autorizados. A demonstração FFmpeg/eSpeak não equivale a vídeo generativo profissional.
5. Implementar Calendário/Analytics operacionais, ampliar observabilidade e tratar aviso de depreciação do TestClient.
6. Rotacionar chave exposta no chat e adotar limite adicional no painel do provedor.

Não iniciar publicação automática nem novas despesas com base neste roadmap.

[Relatório atual](RELATORIO_CONCLUSAO_OPERACIONAL_SOCIAL_SLAX_0_5_4.md) · [Roadmap histórico](docs/completion-20261207/history/ROADMAP-before-054.md).

## Preparação de narração natural na EC2

Perfis por solicitação, comparação literal sem áudio e contrato ElevenLabs com timestamps implementados/testados na EC2 (42 testes, 260 hashes); ainda sem implantação na aplicação pública, chave ou áudio real. Mac mantido como cópia de recuperação. [Detalhes e passos de configuração](docs/natural-voice/IMPLEMENTATION.md).
