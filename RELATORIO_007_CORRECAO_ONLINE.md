# 007 First Light Deluxe Edition — correção da conexão online

**29 de novembro de 2026 · Nobara Linux, KDE Wayland · Xbox Store PC · Nexus Standard**

## Resultado

O jogador confirmou a conexão aos servidores da IO Interactive com a correção experimental. O jogo foi encerrado normalmente, com código 0. A correção foi então compilada sem o registro experimental de callbacks e instalada apenas no perfil Wine deste jogo. O teste isolado da compilação final passou nas 2.805 verificações de callbacks. A sessão online foi validada com a compilação instrumentada; a instalação final foi conferida pelo hash da DLL e pela seleção persistente no Wine. O jogo ficou fechado a pedido do jogador.

## Diagnóstico e alteração

Ao apertar A, a versão original consultava com sucesso a configuração da IOI e depois caía com uma leitura nula em `007FirstLight.exe+0xA23443`. O fechamento ocorreu tanto no Standard quanto no CachyOS. Na captura instrumentada do Standard, o último callback na thread da falha foi `XUserGetTokenAndSignatureAsync`, com sucesso e resultado de 33 bytes. Na implementação x64 testada, esse resultado contém a estrutura de 32 bytes, um token nulo e uma assinatura vazia de um byte.

Em `src/System/XUser.cpp`, o patch retorna `E_GAMEUSER_NO_TOKEN_REQUIRED` (`0x89245105`) quando o endpoint encontrado não define tipo de token nem política de assinatura. No teste online, a operação devolveu esse código duas vezes e a conexão prosseguiu. As verificações de licença e a obtenção de credenciais para endpoints autenticados seguem pelo fluxo existente.

## Instalação e backup no Nobara

- Perfil do jogo: `~/.local/share/xodus-nexus/compatdata/595acf9e7266090e/pfx/`.
- DLL instalada: `drive_c/windows/system32/xgameruntime.dll` dentro desse perfil. A preferência de carregamento é exclusiva de `007FirstLight.exe`.
- Backup independente do launcher e da pasta temporária: `~/Downloads/007-First-Light-Backup-Standard-b25c05f/`. Contém a DLL corrigida, a original, o patch de código, os hashes e o utilitário de aplicação e reversão.
- XGameRuntime: `b25c05f3d74c4574df93b6fa6c33f06847202ee3`. Nexus Standard: `86b2e62209267900835916ab15536152be518029`.
- SHA-256 da DLL corrigida: `9485e76534614cd6a932e4c0772937f53f961d34bf3d92dc1888dac429c6dbb0`.
- SHA-256 da DLL original: `0736131f2c2aeb33866f3f6d1193fc33acd30dd6b3d544dea9830e00e282b3c9`.

## Atualizações e recuperação

| Evento | Efeito esperado |
| --- | --- |
| Lançamento ou instalação de DLC | O simples lançamento não altera o PC. Conteúdo instalado normalmente fica fora do perfil Wine. Uma atualização de jogo ou runtime distribuída junto pode mudar a compatibilidade. |
| Atualização do jogo | Pode corrigir ou mudar o comportamento do executável. Uma reinstalação que recrie o perfil também pode remover a DLL e a preferência de carregamento. |
| Atualização do Nexus ou Proton, troca de runtime ou recriação do perfil | Pode substituir a DLL, apagar a preferência ou deixar uma cópia local antiga com prioridade sobre a nova. A correção local deve ser reavaliada na versão nova. |

Para reaplicar na mesma versão com o jogo fechado, abra um terminal na pasta de backup e execute `python3 aplicar.py`. Para voltar ao Standard original nessa mesma versão, execute `python3 aplicar.py --restaurar`. O utilitário verifica a versão e os hashes antes da troca. Ao migrar deliberadamente para outro runtime, restaure primeiro a versão original. Se o Nexus já tiver sido atualizado, teste a correção oficial e reavalie a versão antes de reutilizar o backup.

**Acompanhamento público:** [Nexus Launcher #666](https://github.com/domsvoboda/nexus-launcher/issues/666). O código fica no fork Nexus do XGameRuntime; o fork e o repositório de empacotamento não aceitam issues. O relato inclui a reprodução e o trecho de correção, sem logs brutos ou credenciais.
