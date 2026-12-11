# Homologação da voz contínua no OpenJarvis

A voz está experimentalmente integrada ao serviço local. A primeira homologação física não obteve resposta ao dizer “Jarvis”; a causa permanece em investigação. Os controles aparecem na conversa; o servidor deve informar `Voz contínua: Aguardando “Jarvis”`. O microfone é ativado quando o serviço inicia com a opção de voz habilitada. O botão manual foi corrigido e pode exigir recarregar a página. A execução automática do Codex continua bloqueada.

1. Abra `http://127.0.0.1:8765/` no navegador local e confira o indicador de voz.
2. Diga “Jarvis, que horas são?” e aguarde a resposta. Observe os estados de processamento e resposta.
3. Faça outra pergunta sem repetir “Jarvis”. Depois de um minuto de inatividade, confira se volta a aguardar a palavra.
4. Durante uma resposta, diga “Jarvis, pare” e verifique se a reprodução para. Fones podem reduzir a captação da própria resposta.
5. Use **Silenciar microfone** e confira o indicador; depois use **Reativar microfone** e teste novamente.

Um teste do coordenador completo com entrada sintética passou pelo Faster-Whisper instalado, acionou o Ollama e gerou resposta com Kokoro offline. O dispositivo de saída recebeu silêncio e os estados de processamento, resposta e retorno à espera foram observados. Uma transcrição preservou “Jarvis”, mas alterou parte da pergunta; outra produziu “Jervis”, variação agora aceita. Isso não comprova reconhecimento de voz humana, interrupção, som audível ou consumo. A interface foi compilada e seus seis estados passaram em testes de renderização; a inspeção visual automatizada foi bloqueada pela política de rede do navegador.

O iniciador em `scripts/inicializacao-openjarvis.ps1` está habilitado para o usuário atual. O comando do atalho iniciou o serviço parado e a API voltou a informar espera; o iniciador também não duplicou o serviço já em execução. Ainda falta verificar a inicialização após reiniciar o Windows. Para desligá-la, execute o script com `-Acao Desabilitar` e `-Instalacao` apontando para a instalação do OpenJarvis. O backup anterior à integração fica na instalação local, em uma pasta `backup-voz-*`; não contém credenciais adicionadas pelo projeto.
