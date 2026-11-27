# Bandeja do AtaFlow

A bandeja mantém o MCP HTTP funcionando e abre a interface quando você precisa.
Ela não inicia gravação, Whisper ou Gemini ao abrir.

## Iniciar

Depois de atualizar as dependências:

```powershell
uv sync --locked --extra dev
uv run ataflow-tray
```

Para iniciar por script, inclusive com duplo clique no Explorador, use
`scripts/iniciar_ataflow.bat`. Ele chama o Python do ambiente virtual sem abrir
uma janela de console para a bandeja.

O ícone do AtaFlow aparece próximo ao relógio do Windows. Se a interface antiga
ou o HTTP independente estiver usando a mesma porta, feche essa instância antes
de iniciar a bandeja. As entradas `uv run ataflow`, `transcriber` e
`ataflow-mcp` continuam disponíveis.

| Menu | Comportamento |
| --- | --- |
| Abrir AtaFlow | Abre a interface em uma nova janela de terminal. Repetir o clique não duplica a janela que esta bandeja acompanha. |
| MCP HTTP: ativo/desativado/indisponível | Mostra o estado do servidor gerenciado pela bandeja. |
| Abrir log da bandeja | Abre o registro de inicialização e falhas. |
| Sair da bandeja (parar MCP) | Encerra o HTTP e remove o ícone. A interface já aberta permanece funcionando. |

Fechar a interface mantém a bandeja e o MCP ativos. Sair da bandeja não interrompe
uma gravação da interface; conclua a sessão pelo fluxo normal do AtaFlow.
O modo bandeja é uma aplicação do usuário, não um serviço instalado do Windows
nem uma tarefa de inicialização automática.

## Preferências e clientes MCP

A bandeja usa `var/mcp_preferences.json`, na mesma base de dados da interface.
Ela respeita os interruptores de acesso, IP, porta, pasta compartilhada e token
já salvos. Não ativa compartilhamento nem altera preferências automaticamente.

Se o acesso ainda estiver desativado, use **Abrir AtaFlow → Servidor MCP** e
configure **Permitir acesso aos resumos** e **Acesso pela rede (HTTP)**. Salvar
aplica as alterações na bandeja automaticamente; trocar IP/porta também reinicia
a escuta. Uma porta ocupada aparece como indisponível no menu e no log.
A tela da interface mostra **HTTP gerenciado pela bandeja**; o estado efetivo
fica no menu da bandeja.

Os clientes HTTP continuam usando a URL e o token configurados. As conexões
**stdio** continuam iniciadas pelos próprios clientes e não dependem da bandeja.
O MCP continua somente de leitura. Consulte [o guia MCP](mcp.md).

A interface aberta pelo menu usa `--external-mcp`, evitando que duas instâncias
tentem abrir a mesma porta. Para abrir uma interface manualmente enquanto a
bandeja está ativa:

```powershell
uv run ataflow --external-mcp
```

## Dados, logs e instâncias

A bandeja e a interface compartilham `ATAFLOW_HOME`. No checkout, os logs da
bandeja ficam em `var/logs/tray.log`, com rotação em dois arquivos de backup.
Uma instalação por wheel usa a base de dados do usuário, conforme
[o guia de armazenamento](storage.md).

Uma trava de arquivo em `var/.tray.lock` permite apenas uma bandeja por base de
dados. O arquivo pode continuar existindo após a saída: a trava pertence ao
sistema operacional e é liberada ao encerrar o processo. Não é necessário apagar
o arquivo para iniciar novamente.

## Atalho sem janela de console

Para criar ou atualizar o mesmo atalho **AtaFlow** na Área de Trabalho, execute:

```powershell
scripts/criar_atalho.bat
```

O atalho passa a abrir a bandeja usando `pythonw.exe`, preservando o nome e o ícone.
O parâmetro `-Bandeja` continua aceito e usa o mesmo atalho. Não é criado um segundo
atalho. Para voltar à abertura direta da interface, execute
`scripts/criar_atalho.bat -Interface`.

O script de inicialização também pode ser executado diretamente:

```powershell
scripts/iniciar_ataflow.bat
```

Não é preciso manter um terminal aberto. Os scripts pressupõem que as dependências
já foram instaladas com `uv sync --locked --extra dev`. Eles não configuram uma
inicialização automática com o Windows.

## Implementação e validação

A interface nativa fica em `src/ataflow/desktop/tray.py`; o controlador mantém
o MCP em uma thread com seu próprio event loop e abre a TUI em outro processo.
Os caminhos são centralizados em `src/ataflow/paths.py`. O wheel inclui o ícone.

Os testes usam HTTP local, preferências e atas sintéticas, e simulam a abertura
do terminal. Verificam persistência do MCP após fechar a interface, mudanças de
preferências, trava de instância e encerramento. Captura, GPU, Gemini e a
interação visual com o menu nativo exigem validação manual específica.
