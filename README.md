# 007 First Light Deluxe Edition no Nexus Standard

Correção comunitária para o fechamento após apertar **A** na tela inicial da cópia de PC da Xbox Store, testada no Nobara Linux. O patch ajusta o retorno do XGameRuntime para endpoints que dispensam token e assinatura. O teste confirmou a conexão online. O relatório registra os limites da validação. [Relatório técnico](RELATORIO_007_CORRECAO_ONLINE.md) · [Issue do Nexus #666](https://github.com/domsvoboda/nexus-launcher/issues/666).

## Restaurar o backup da correção

Use apenas com a revisão Standard indicada no relatório e com o jogo fechado. Baixe uma cópia do repositório. A DLL corrigida está na raiz. O script local reconhece o perfil e a revisão usados no teste; em outro PC o identificador do perfil pode ser diferente.

A DLL original vem do pacote oficial instalado. Para preparar uma cópia de recuperação na raiz deste repositório, execute ali:

```bash
cp ~/.local/share/xodus-nexus/runtimes/variants/nexus/releases/d15a21a9192ef866c6b3aa6018a35f7d3c72ee4083eb1a8e06a4920d40e74b06/files/lib/wine/x86_64-windows/xgameruntime.dll xgameruntime-original.dll
sha256sum -c SHA256SUMS && python3 aplicar.py
```

Para reverter na mesma versão, use `python3 aplicar.py --restaurar`. Antes de testar um novo runtime oficial, reverta a seleção local. Uma DLC isolada normalmente instala conteúdo fora do perfil Wine. Uma migração ou recriação do perfil pode remover ou tornar incompatível a correção.

## Código e reprodução

A DLL distribuída contém a alteração de `standard-sem-token.patch`. O patch de rastreamento de callbacks está separado para reproduzir o diagnóstico. A compilação final foi feita em Ubuntu 24.04 com MinGW-w64 x64 POSIX, CMake, Ninja, WIDL, Wine 64 e otimização C++ `-O2`. Os arquivos em `source/` contêm a revisão base do componente e os inputs Wine utilizados. A árvore base traz as licenças e instruções do projeto.

```bash
tar xf source/nexus-xgameruntime-b25c05f.tar.gz
mkdir wine-source
tar xf source/wine-build-inputs.tar.gz -C wine-source
cd nexus-xgameruntime
git apply ../standard-sem-token.patch
export PATH="/usr/lib/wine:$PATH"
cmake -S . -B build -G Ninja -DCMAKE_TOOLCHAIN_FILE=win64-target.cmake -DCMAKE_CXX_FLAGS=-O2 -DNEXUS_WINE_SOURCE="$PWD/../wine-source"
cmake --build build --target xgameruntime
```

O teste de callbacks utiliza o GoogleTest fixado em `063de7e9578f82b369302001269680b4b1553359` e a opção `ENABLE_TESTS=ON`. O teste original teve 2.805 verificações, 400 callbacks e zero falhas. A confirmação online foi feita no jogo com a DLL instrumentada. O backup público inclui somente evidências sanitizadas, código e o componente aberto de compatibilidade.
