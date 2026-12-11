# Jarvis

## OpenJarvis atual

O OpenJarvis oficial é o serviço local em uso; este repositório mantém sua cópia de referência em `integracoes/OpenJarvis`, a integração MCP restrita em `integracoes/mcp-local` e o Habblaud em `integracoes/Habblaud`. Ollama, Obsidian e Graphify são componentes locais separados. A pasta `jarvis/` contém o núcleo experimental anterior e não é o servidor OpenJarvis em execução.

A voz contínua experimental está integrada ao serviço local e pode ser avaliada seguindo [as instruções de homologação](docs/openjarvis-voz.md). O fluxo passou com entrada sintética, modelos locais reais e saída silenciosa no dispositivo; a ativação falada, os controles visuais e o som físico ainda precisam ser testados. A inicialização automática foi configurada para o usuário atual e ainda precisa ser verificada após reiniciar o Windows.

A delegação ao Codex é manual: o usuário copia o prompt, envia e autoriza no aplicativo oficial. O MCP pode consultar em leitura a sessão associada; a resposta não comprova o resultado. A execução automática continua bloqueada. A disponibilidade pelo protocolo local não substitui a homologação pela interface e por uma sessão real.

O núcleo antigo possui notas Markdown por escopo, índice local e invalidação de grafos. A cópia de referência do OpenJarvis contém uma rota experimental opt-in de recuperação por projeto, testada com dados fictícios e desativada na instalação. Ela aceita o orquestrador com subconjunto restrito de ferramentas; o seletor de conversa também está desativado por padrão. Não presumir que notas criadas no núcleo antigo sejam recuperadas no OpenJarvis instalado. Consulte o backlog antes de ativar integrações ou alterar permissões.

Na rota experimental, comandos explícitos incluem `lembre preferência: ...`, `lembre tarefa: ...`, `busque memória: ...` e `corrija memória ID para ...`. Eles operam no projeto da conversa, sem enviar a gravação ao modelo. Esses comandos ainda não estão ativos na instalação.

## Núcleo experimental anterior

Base experimental independente para um assistente pessoal local no Windows. A V0.2 teve homologação física inicial relatada pelo usuário em 24/11/2026; a voz unificada e a automação V0.8 ainda precisam de teste físico. Ferramentas operam com permissões limitadas e confirmação para ações sensíveis.

Execute `python -m jarvis` para experimentar por texto. Depois de instalar as dependências de voz, use `.venv\Scripts\python.exe -m unittest discover -s tests -v` para testar. A conversação livre requer Ollama local e o modelo `qwen2.5:3b`. O roteamento para Codex apenas informa que falta integração; não executa comandos.

Consulte [ROADMAP.md](ROADMAP.md), [BACKLOG.md](BACKLOG.md), [SECURITY.md](SECURITY.md) e [docs/auditoria.md](docs/auditoria.md). Não coloque dados pessoais ou credenciais no repositório.

Para instalar e iniciar a conversa local por voz, consulte [docs/voz.md](docs/voz.md).

Para a versão experimental em segundo plano, bandeja e inicialização opcional, consulte [docs/assistente.md](docs/assistente.md). Os modos de voz usam o mesmo bloqueio e devem ser testados em sequência.

A memória SQLite nativa está instalada no serviço local; a recuperação automática em conversa e o isolamento entre projetos ainda exigem validação. A substituição de uma mesma fonte foi testada com dados fictícios.

Para a memória local experimental, comandos, privacidade, backup e Graphify, consulte [docs/memoria.md](docs/memoria.md).

O cadastro e a fila para Codex estão disponíveis, mas o executor automático ainda está bloqueado; a investigação da V0.5.3 está em [docs/codex.md](docs/codex.md).

A investigação V0.9.1 e o bloqueio atual do sandbox Windows também estão em [docs/codex.md](docs/codex.md#v091--homologação-bloqueada).

A avaliação de WSL2, Docker e sandbox Windows está em [docs/isolamento-v092.md](docs/isolamento-v092.md); não há executor homologado.

O catálogo experimental de skills e a geração manual de prompts estão descritos em [docs/skills.md](docs/skills.md).

A interface desktop experimental e suas limitações estão em [docs/interface.md](docs/interface.md).

A identidade, o contexto compartilhado e as medições da V0.7.2 estão em [docs/conversacao.md](docs/conversacao.md).

Medições pontuais e limitações da auditoria de recursos estão em [docs/auditoria-desempenho.md](docs/auditoria-desempenho.md).

Comandos, fontes e permissões da automação experimental estão em [docs/automacao.md](docs/automacao.md).

Pesquisa pública, notícias e leitura resumida por Ollama estão em [docs/pesquisa.md](docs/pesquisa.md).

Seleção de modelo, perfis e benchmark local estão em [docs/inteligencia.md](docs/inteligencia.md).

Diagnóstico, medições e limitações da V0.9 estão em [docs/otimizacao-v09.md](docs/otimizacao-v09.md).
