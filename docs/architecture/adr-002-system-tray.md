# ADR-002: bandeja como dona do MCP HTTP

Status: aceita em 2026-11-26.

## Contexto

O MCP HTTP embutido era iniciado e encerrado junto da TUI. O fluxo desejado
inicia o AtaFlow pela bandeja, mantém o MCP acessível sem uma janela de terminal
e permite abrir a interface sob demanda.

## Decisão

- Adicionar `ataflow-tray` como entrada gráfica Windows, com pystray e Pillow.
- Reutilizar `MCPHTTPService`, suas preferências, autenticação e acesso de leitura.
- Executar o servidor em uma thread com event loop próprio, sem carregar áudio.
- Abrir `python -m ataflow --external-mcp` em outro processo e console.
- Nesse modo, a TUI não inicia nem encerra HTTP. A tela MCP informa que a bandeja
  o gerencia, e as preferências salvas são reaplicadas pelo controlador.
- Manter as entradas tradicionais e o stdio gerenciado pelos clientes.
- Permitir uma bandeja por base de dados com trava de arquivo liberada pelo SO.
- Sair da bandeja encerra HTTP, deixando a TUI aberta para finalizar sessões.
- Centralizar caminhos em paths.py e incluir o ícone existente no wheel.
- Preservar preferências, tokens, atas, configurações de clientes e atalhos atuais.

## Alternativas e custos

Iniciar um servidor stdio desconectado de um cliente não fornece um endpoint
compartilhado. Manter HTTP dentro da TUI continuaria exigindo uma janela aberta.
Um serviço permanente do Windows exigiria instalação e administração fora deste
escopo. A thread reutiliza o serviço HTTP existente e exige coordenar o
encerramento e isolar falhas visuais do ciclo de vida MCP.

O controle da janela acompanha o processo aberto por aquela bandeja. Não existe
uma API de foco de janelas ou encerramento forçado da TUI. O indicador na tela
MCP informa a propriedade externa; o estado efetivo é consultado no menu.

## Validação e compatibilidade

Testes demonstram que a TUI externa não gerencia HTTP, que o servidor continua
após o processo de interface terminar, que configurações desativadas não são
habilitadas automaticamente e que mudanças salvas são reaplicadas. Os testes
também cobrem falhas do menu, início da interface e saída da bandeja.

Validar lint, formatação, suíte, wheel com ícone e entradas fora da raiz. Os
testes de rede usam loopback e dados sintéticos, sem reuniões ou tokens reais.
O teste do terminal usa subprocessos simulados; gravação e UI nativa não são
demonstradas por essa validação.

Para voltar ao modo tradicional, feche a bandeja e execute `uv run ataflow`.
Não há migração de formato nem reversão de dados para realizar.

Veja [o guia da bandeja](../tray.md).
