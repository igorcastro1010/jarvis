# Histórico

## Não lançado
- Interface de referência: seletor experimental cria uma conversa nova por projeto e mantém o escopo no armazenamento da conversa; o envio identifica o histórico com esse escopo. A opção de compilação vem desligada e não foi implantada.
- O modo experimental aceita histórico com escopo declarado por mensagem e rejeita mensagens de outros escopos e modelos identificados como nuvem. A declaração é fornecida pelo cliente e não constitui autenticação; a interface ainda precisa vincular cada conversa ao projeto.
- A rota experimental reconhece o motor Ollama envolvido pelas proteções nativas, sem removê-las. Um teste com processos separados e dados fictícios verifica recuperação, isolamento e correção após reinicializar o aplicativo de teste; a instalação ativa continua inalterada.
- Preparação da memória no OpenJarvis de referência: rota opt-in com escopo explícito e testes fictícios, sem fatos globais. A rota experimental recusa agente, ferramentas e histórico; não foi ativada na instalação nem substitui a homologação do fluxo completo.
- OpenJarvis: documentação distingue o serviço atual do núcleo antigo. Protocolo MCP local anuncia as duas ferramentas de delegação manual; cópia isolada do servidor gerou prompt, leu resultado fictício associado e manteve a execução bloqueada. Validação de sessão real pela interface permanece pendente.
- Memória do núcleo antigo: contexto limitado e rotulado por origem, bloqueio de correção que duplicaria nota do mesmo escopo e categoria, e invalidação do grafo ao adicionar nota. A integração da recuperação por projeto ao OpenJarvis continua pendente.
- V0.9.2: investigação de isolamento registra ausência de distribuição WSL2 de trabalho, Docker parado e limitações das alternativas; execução Codex continua desativada.
- V0.9.1 parcial: falhas e dados incompletos do CLI tratados de forma conservadora, junções recusadas em worktrees e métricas da fila exibidas; execução Codex segue desativada após recusa do sandbox restrito.
- V0.9 parcial: diagnóstico local sob demanda, registro rotativo de contagem de tokens, limite de recuperação do serviço de voz e bloqueio de junções na memória; comparação STT Vulkan e homologações físicas pendentes.
- V0.8.2 experimental: seleção de modelo e limites de geração na interface, permanência configurável e detecção de truncamento; Qwen 3 permanece experimental.
- V0.8.1 experimental: pesquisa em Wikipédia e Crossref, notícias da Agência Brasil e leitura restrita com Playwright e resumo por Ollama; homologação por voz pendente.
- V0.8 experimental: ferramentas limitadas e auditadas, consulta Open-Meteo/Wikipédia, confirmações para volume e captura e tela de histórico; homologação física pendente.
- Voz importa bibliotecas de inferência sob demanda; modelos são liberados após 120 s silenciado e o timer visual deixa de rodar fora do processamento. Auditoria pontual documentada.
- V0.7.2: identidade e relatório local de capacidades; contexto temporário compartilhado entre texto e voz, vocabulário de transcrição e mensagens identificadas com horário.
- V0.7.1: voz residente conectada à janela, estados e níveis de captura, seleção experimental de áudio, histórico opcional e relações de grafos; teste físico da integração pendente.
- O usuário confirmou homologação física inicial da V0.2 em 24/11/2026.
- Interface desktop experimental PySide6 com chat, consultas locais, catálogo, configurações parciais e atalho; voz integrada e outros controles seguem pendentes.
- Catálogo experimental de sugestões, busca Find Skills sob demanda, preferências persistentes e prompts manuais com memória isolada por projeto; Graphify e execução de skills permanecem pendentes.
- Investigação parcial V0.5.3: comparação de CLI, SDK e App Server; handshake local sem inferência e interpretador experimental testado com eventos simulados. Execução automática ainda bloqueada.
- Adaptador de fila inativo por padrão, limites observados, eventos e preparação de worktree; encerramento real do Codex ainda não homologado.
- Diagnóstico MXC e componentes isolados de perfil, eventos, orçamento observado e cancelamento; executor automático ainda bloqueado.
- Cadastro e fila persistente de pedidos Codex; execução automática bloqueada por limitação de acesso no teste restrito.
- Migração aditiva do cofre para JarvisLocal e invalidação de grafos derivados ao corrigir ou arquivar.
- Memória local em Markdown, índice incremental textual, escopos por projeto, arquivamento, backup e Graphify local sob demanda.
- Assistente experimental em bandeja, estados, inatividade, silenciamento, configuração, bloqueio de instância e inicialização opcional desabilitada por padrão.
- Voz experimental local com Faster-Whisper, Piper, contexto temporário e Ollama; homologação humana pendente.
- Auditoria inicial, esqueleto local, roteador experimental e validação de identidade para entregas em memória.
