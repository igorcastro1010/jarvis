# Homologação da voz contínua no OpenJarvis

A voz está experimentalmente integrada ao serviço local. Os controles aparecem na conversa; o servidor deve informar `Voz contínua: Aguardando “Jarvis”`. O microfone é ativado quando o serviço inicia com a opção de voz habilitada. A execução automática do Codex continua bloqueada.

1. Abra `http://127.0.0.1:8765/` no navegador local e confira o indicador de voz.
2. Diga “Jarvis, que horas são?” e aguarde a resposta. Observe os estados de processamento e resposta.
3. Faça outra pergunta sem repetir “Jarvis”. Depois de um minuto de inatividade, confira se volta a aguardar a palavra.
4. Durante uma resposta, diga “Jarvis, pare” e verifique se a reprodução para. Fones podem reduzir a captação da própria resposta.
5. Use **Silenciar microfone** e confira o indicador; depois use **Reativar microfone** e teste novamente.

Um teste com fala sintética passou pela segmentação e pelo Faster-Whisper instalado, acionou a conversa no Ollama e gerou a resposta com Kokoro offline; a sessão simulada retornou à espera. Uma transcrição preservou “Jarvis”, mas alterou parte da pergunta; outra produziu “Jervis”, variação agora aceita. Isso não comprova reconhecimento de voz humana, interrupção, reprodução física ou consumo. A interface foi compilada, mas sua inspeção visual automatizada foi bloqueada pela política de rede do navegador.

O iniciador em `scripts/inicializacao-openjarvis.ps1` está preparado, mas a inicialização com o Windows permanece desativada até a confirmação do fluxo completo. O backup anterior à integração fica na instalação local, em uma pasta `backup-voz-*`; não contém credenciais adicionadas pelo projeto.
