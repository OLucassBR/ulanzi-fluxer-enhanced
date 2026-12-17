# Fluxer Enhanced

[English installation guide](https://github.com/OLucassBR/ulanzi-fluxer-enhanced#installation) · [Português brasileiro](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/blob/main/README.pt-BR.md)

Controle local do Fluxer Desktop no Linux para Taurilanzi D200X, SDK 2. Cinco ações para teclas de 196 × 196 ou 452 × 196. O plugin acompanha o menu da conta ativa no Desktop, inclusive em instalações self-hosted. Não acessa senhas ou tokens, API de rede, bots, dispositivos de áudio ou USB. Comunicação WebSocket restrita ao host local e D-Bus da sessão.

## Requisitos

Python do sistema 3.10 ou posterior com PyGObject, GLib, Gio, libsoup 3, Python Cairo, Pango, Pillow, librsvg e defusedxml. Pacotes Arch/CachyOS listados em dependencies.arch.txt. Inter é a fonte preferida. Pango escolhe uma alternativa quando necessário. Fluxer nativo do CachyOS em `/usr/lib/fluxer/fluxer` com bandeja funcional, watcher do KDE e Menu via DBusMenu. Também são verificados o executável fluxer no PATH e os diretórios /opt/Fluxer e /opt/fluxer. Outras distribuições ainda precisam de validação.

## Instalação por usuário

Feche totalmente o Taurilanzi, inclusive a bandeja. Extraia o ZIP fora das árvores de plugins e abra o Konsole na pasta extraída que contém este arquivo. Se estiver usando o código-fonte, entre em `plugin/`. Não use sudo. Para verificar o destino e depois instalar pela primeira vez, execute separadamente

```bash
/usr/bin/python3 -EsB manage.py verificar
/usr/bin/python3 -EsB manage.py instalar
```

As árvores aceitas ficam sob `$XDG_DATA_HOME` (padrão `~/.local/share`), em `io.github.taurilanzi.d200x/plugins` ou `com.taurilanzi.desktop/plugins`. Se houver duas, acrescente `--host d200x` ou `--host desktop` a cada comando. Abra o Taurilanzi e arraste uma ação da categoria Fluxer Enhanced para uma tecla livre.

Execute `/usr/bin/python3 -EsB manage.py` seguido de uma operação por vez.

| Operação | Resultado |
|---|---|
| dependencias | Testa o ambiente mesmo sem uma árvore criada |
| diagnostico | Compara arquivos e verifica indícios de sessão e binário locais |
| backup | Copia e verifica o plugin atual |
| atualizar | Instala a versão extraída após backup |
| remover | Guarda uma cópia e remove somente o plugin |
| rollback --backup ID | Restaura o diretório verificado indicado por ID |

Use a cópia extraída e feche o Taurilanzi antes de alterar a instalação. ID é o nome da pasta datada em `fluxer-enhanced-backups`, ao lado de `plugins`. Perfis e temas ficam fora do diretório do plugin. Mantenha cópias próprias se pretender alterar esses dados.

## Compatibilidade e retorno

O plugin conserva os UUIDs das cinco ações, o campo fluxer020, a leitura de fluxer e a biblioteca themes-v020.json. A abertura do Inspector não grava alterações. Ajustes antigos de elementos descontinuados são ignorados durante a leitura. Um gesto sem destino compatível fica sem comando. Antes de editar, guarde uma cópia de seus temas se planeja voltar à versão anterior. A versão 0.2.0 desconhece o campo onlyTime e tamanhos de fonte base superiores a 68.

## Configuração das teclas

- **Cronômetro de chamada** mostra MM:SS ou HH:MM:SS. Oculte os segundos para mostrar apenas minutos totais ou horas e minutos. Escolha se a contagem recomeça ao trocar de canal. Em Básico, selecione Duração. Marque **Somente tempo** para ocultar o ícone e textos auxiliares sem perder suas configurações. Ajuste **Cor do tempo** e **Fonte do tempo · base**. A fonte se ajusta à área disponível. Para esconder apenas o relógio, desmarque **Exibir ícone**. O texto é centralizado por padrão. Os deslocamentos e o alinhamento personalizados continuam ativos.
- **Canal de voz** reduz a fonte e abrevia o nome conforme o limite configurado. A rolagem opcional avança um caractere por segundo. Pode mostrar conexão, microfone, áudio e duração. Sem comando por padrão. Pode alternar microfone ou áudio.
- **Resumo da chamada** mostra canal, tempo e indicadores na tecla quadrada. A larga também inclui o símbolo do Fluxer e a conexão. Em Visualizar estado escolha Resumo da chamada e abra Avançado. Cada elemento tem exibição, cor, tamanho e deslocamentos independentes. Tamanho zero usa o layout automático. Os textos têm fonte e peso. A cor padrão dos indicadores acompanha o estado. Para personalizar o símbolo principal, use também a seção Ícones. Não há alteração automática da Wide Key existente.

## Gestos e teste sem comandos

Use somente uma tecla livre com o plugin como única ação e sem duplo ou longo atribuído no host. A seção Gestos em Avançado é opcional. O simples normal sai imediatamente se não houver concorrência. Com duplo ativo, o primeiro clique aguarda o intervalo de 150 a 600 ms após a soltura. Com longo ativo, a duração entre keyDown e keyUp determina o gesto na soltura, de 400 a 4.000 ms. Selecione apenas os comandos de microfone e ensurdecimento desejados.

Para diagnosticar, prefira **Cronômetro de chamada** sem gestos, fora de chamada. Abra Avançado → Diagnóstico → Testar gestos sem comandos. Aguarde “Teste ativo”. O plugin mostra somente eventos de tecla e tempos relativos no histórico. Verifique os pares após um simples, dois toques rápidos e uma pressão de dois segundos. Encerre o teste. Após fechar o Inspector, trocar a tecla ou reconectar, confira a indicação novamente. Não use o longo se o host comprimir a duração. Não configure duplo local se o host consumir os cliques. A suspensão de comandos afeta somente a tecla do plugin em teste.

## Usar e personalizar

- **Microfone** permite alternar, silenciar ou reativar. Desmutar pode desligar também o ensurdecimento. **Ensurdecimento** permite alternar, ligar ou desligar essa função. O próprio Fluxer decide o mute resultante. Teste numa chamada onde seja seguro transmitir áudio.
- A pressão gera no máximo um comando e depende de uma soltura para armar novamente. Enquanto existe uma solicitação pendente, outras pressões são ignoradas. Há proteção de 100 ms contra duplicação. Para evitar uma piscada, a espera aparece após 120 ms. O limite de confirmação é de 2 s. Em caso de erro, confira o Fluxer. O próximo toque apenas revalida a leitura quando há bloqueio. Nunca há reenvio automático.
- Quando a legenda indica PNG da tecla, o painel usa o mesmo renderizador que envia a imagem ao host. A abertura usa uma prévia local. O Clean sem ajustes já tem o PNG exato. Para outras edições locais o painel aproxima o resultado e omite imagens importadas até receber a renderização do plugin. O seletor **Visualizar estado** muda apenas o exemplo do painel. Os ajustes de aparência valem para o estado real correspondente e são salvos por tecla via Taurilanzi. Aguarde a confirmação de salvamento antes de fechar. O formato largo amplia a fonte base. Texto grande é reduzido para caber.
- Em **Editar estado** escolha todos os estados ou somente o exemplo selecionado. A ordem de prioridade é tema global ou fixo, ajustes comuns da tecla e ajustes específicos do estado. Use ↶ para remover uma substituição. Fundo transparente preserva o alfa do PNG. O resultado físico depende da composição do Taurilanzi.
- Os onze temas de fábrica são protegidos. Escolha um tema para inspecionar e depois use **Aplicar tema** ou **Cancelar prévia**. Aplicar substitui os ajustes visuais locais após confirmação quando há personalizações. **Aplicar Clean** mantém o formato e o comportamento. O tema Global segue a biblioteca do usuário. Para personalizar, digite um nome novo e salve. Selecione o mesmo tema em várias teclas para vinculá-las. Atualizar um tema salvo afeta essas teclas. Aplicar um tema global altera todas as teclas que seguem Global, inclusive em páginas não visíveis, preservando substituições. Copiar e colar usa memória do plugin durante a sessão e não muda comportamento ou tamanho.
- Exportar gera JSON visual autocontido. Importar requer um nome ainda livre. A biblioteca por usuário fica em `$XDG_CONFIG_HOME/fluxer-enhanced/themes-v020.json`, normalmente sob `~/.config`. Para migrar para outro computador exporte também os temas personalizados. Até 32 temas próprios, 390.000 bytes por visual e 7,8 MB de biblioteca.
- Importe PNG estático até 128 KiB, lados de até 2048 px e até 2.097.152 pixels. SVG até 48 KiB, com formas básicas, grupos e caminhos. Use viewBox e atributos de apresentação diretos. Scripts, referências externas, estilos CSS, fontes, filtros, imagens embutidas e elementos não permitidos são rejeitados. A recoloração usa a máscara alfa. Prefira ícones com fundo transparente.

## Diagnóstico

A contagem usa o relógio monotônico. Se o plugin encontrar uma chamada em andamento ao iniciar ou recuperar a conexão, contará somente o período observado a partir daí. O menu não informa a duração anterior.

Em **Avançado → Diagnóstico → Mostrar eventos**, confira a criação dos controles, o registro, getSettings, hello, preview e o tamanho do PNG. Após editar, confira setSettings e a confirmação de leitura. O histórico fica em memória e guarda as 36 entradas mais recentes. Em caso de falha use **Solicitar nova prévia**. O painel não aciona a voz. A demonstração offline não grava ajustes, importa ou salva arquivos.


Se aparecer Indisponível, verifique a bandeja do Fluxer e se existe um único item do Fluxer reconhecível no Plasma. Fora da chamada é uma inferência a partir do menu conhecido. Não há detecção da transmissão física do áudio ou de restrições de moderação. O plugin controla a conta que a bandeja atende, sem distinguir servidores. Mudanças do Electron, traduções e menus podem exigir atualização. Não execute o controlador de diagnóstico ao mesmo tempo que usa as teclas.
