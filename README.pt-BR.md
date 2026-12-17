<p align="center"><img src="assets/branding/logo.png" width="92" alt="Fluxer Enhanced"></p>

# Fluxer Enhanced

**[English](README.md) | [Português Brasileiro](README.pt-BR.md)**

![Fluxer Enhanced](assets/branding/banner.png)

[![Release](https://img.shields.io/github/v/release/OLucassBR/ulanzi-fluxer-enhanced)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/OLucassBR/ulanzi-fluxer-enhanced/total)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases)
[![MIT](https://img.shields.io/badge/license-MIT-67E8BA)](LICENSE)
[![Linux](https://img.shields.io/badge/platform-Linux-232628)](docs/installation/README.md)
[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB)](plugin/dependencies.arch.txt)
[![CI](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/actions/workflows/ci.yml/badge.svg)](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/actions/workflows/ci.yml)

Integração personalizável do Fluxer Desktop com a Ulanzi D200 e o Taurilanzi no Linux. Controle a voz em tempo real, acompanhe a chamada e veja os estados nas próprias teclas.

**[Baixar o ZIP instalável](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/download/v1.0.0/Fluxer-Enhanced-1.0.0.zip)** · [Todas as versões](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases) · [Checksums](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/releases/download/v1.0.0/SHA256SUMS.txt)

## Cinco ações

![Square and Wide Key](assets/previews/acoes.png)

| Tecla | Funcionamento |
|---|---|
| Microfone | Alterne, silencie ou reative. Mudanças no Fluxer atualizam a tecla. |
| Ensurdecimento | Alterne, ensurdeça ou desensurdeça. Reativar o microfone também pode reativar o áudio conforme o comportamento do Fluxer. |
| Cronômetro de chamada | MM:SS ou HH:MM:SS centralizado, dígitos estáveis, cor independente, fonte ajustável, ícone opcional e modo Somente tempo. |
| Canal de voz | Veja a conexão e nomes longos com ajuste de fonte, reticências ou rolagem opcional. Inclua indicadores ou duração. |
| Resumo da chamada | Organize canal, duração, microfone e áudio. O formato largo também exibe a conexão. |

## Galeria e personalização

<img src="assets/previews/mic.gif" width="128" alt="Microphone"> <img src="assets/previews/teclas.png" width="510" alt="Key states">

Os exemplos usam dados fictícios no renderizador do plugin. A animação alterna exemplos dos estados do microfone. A captura do WebKitGTK mostra a interface anterior preservada nesta versão. São prévias de software.

![11 themes](assets/themes/gallery.png)

Clean · Clean White · Clean Label · Solid · Outline · Fluxer Original · AMOLED · Minimalista · Neon · Glass · Monocromático

<details>
<summary>Property Inspector · Português brasileiro</summary>
<img src="assets/screenshots/inspector.png" width="360" alt="Property Inspector">
</details>

Em **Básico**, escolha formato e comportamento. Visualize um tema e clique em **Aplicar tema**. Use **Editar estado** para alterar um estado ou todos. **Avançado** controla alinhamento, tipografia, gradientes, transparência, bordas, sombras e posição. Escolha ícones Outline, Filled ou Rounded ou importe PNG estático ou SVG simples. As edições são salvas por tecla. Aguarde a confirmação antes de fechar.

Salve um tema com nome para vinculá-lo a várias teclas. Exporte em JSON e importe com um nome livre. Há padrões globais e ajustes por estado. A prévia local inicia offline. O backend renderiza imagens importadas na resolução da tecla. [Guia de configuração](plugin/README.md)

## Requisitos e compatibilidade

- Base física aprovada pelo usuário na 0.2.1 com Ulanzi D200, CachyOS, KDE Plasma Wayland, Taurilanzi SDK 2 e Fluxer Desktop nativo. Square Key 196 × 196 e Wide Key 452 × 196. A validação física desta versão ainda precisa ser repetida.
- Use o barramento da sessão, StatusNotifierWatcher e DBusMenu compatível. Outras distribuições Linux, ambientes, aplicativos isolados, firmwares e traduções precisam de validação. O Fluxer self-hosted usa a mesma integração local.
- Python do sistema 3.10+, PyGObject, GLib/Gio, Cairo, Pango, libsoup 3, librsvg, Pillow e defusedxml. Inter é opcional. [Dependências](docs/installation/README.md)

No CachyOS ou Arch Linux, instale os pacotes de sistema ausentes pelo pacman. Somente essa etapa de pacotes do sistema requer acesso administrativo.

```bash
sudo pacman -S --needed python python-gobject python-cairo glib2 cairo pango libsoup3 librsvg python-pillow python-defusedxml
```

## Instalação

Baixe **Fluxer-Enhanced-1.0.0.zip** e **SHA256SUMS.txt** da mesma release. O ZIP Source é para desenvolvimento. Abra o Taurilanzi uma vez e feche-o totalmente, inclusive na bandeja. Na pasta dos downloads, execute como usuário comum.

```bash
grep '  Fluxer-Enhanced-1.0.0.zip$' SHA256SUMS.txt | sha256sum -c - &&
unzip Fluxer-Enhanced-1.0.0.zip -d fluxer-release &&
cd fluxer-release/io.github.taurilanzi.fluxerenhanced.sdPlugin
python3 -EsB manage.py dependencias
python3 -EsB manage.py verificar
python3 -EsB manage.py instalar
```

Se as duas árvores existirem, acrescente **--host d200x** ou **--host desktop** a cada comando de gerenciamento. Escolha a edição que você usa. Reabra o Taurilanzi, arraste uma ação da categoria Fluxer Enhanced para uma tecla livre e selecione o tamanho no Inspector.

### Instalação manual

Na primeira instalação, copie a pasta .sdPlugin extraída para **um** dos destinos existentes abaixo, relativos a XDG_DATA_HOME (padrão ~/.local/share). Na pasta copiada, execute `chmod +x run-plugin manage.py`. Evite duplicar o nível da pasta.

- `io.github.taurilanzi.d200x/plugins/` → `--host d200x`
- `com.taurilanzi.desktop/plugins/` → `--host desktop`

### Atualização, remoção ou restauração

Feche o Taurilanzi. Execute apenas a operação desejada na nova cópia extraída. Atualização e remoção guardam automaticamente a cópia anterior em fluxer-enhanced-backups ao lado de plugins/. Substitua ID pelo nome da pasta datada. Perfis e temas ficam separados.

| Operation / Operação | Command / Comando |
|---|---|
| Backup | `python3 -EsB manage.py backup` |
| Update / Atualizar | `python3 -EsB manage.py atualizar` |
| Remove / Remover | `python3 -EsB manage.py remover` |
| Restore / Restaurar | `python3 -EsB manage.py rollback --backup ID` |
| Diagnostics / Diagnóstico | `python3 -EsB manage.py diagnostico` |

## Arquitetura e privacidade

O Taurilanzi envia eventos do SDK por WebSocket local. Um único monitor D-Bus orientado a eventos descobre o menu da bandeja dinamicamente. Os comandos aguardam mudanças reais no menu. A sincronização bidirecional em tempo real acompanha alterações externas sem repetir alternâncias automaticamente. Relógio compartilhado e caches limitados evitam redesenho contínuo. [Arquitetura](docs/development/README.md)

Dispensa tokens pessoais, bots, login OAuth e alterações no servidor ou no microfone do sistema. Nomes de canais podem aparecer nas teclas. Remova dados pessoais de capturas e diagnósticos antes de compartilhá-los.

## Dúvidas e limitações

**Por que o tempo está menor?** Ao iniciar durante uma chamada, o plugin conta somente o período observado desde a inicialização. A troca de canal pode reiniciar o relógio se você escolher essa opção.

**Por que o estado está indisponível?** Confira o executável nativo, o barramento da sessão e o menu da bandeja. O plugin precisa reconhecer os rótulos e o proprietário do menu. Se o Inspector travar, consulte **Avançado → Diagnóstico**, solicite nova prévia e confira as dependências. [Solução de problemas](docs/troubleshooting/README.md)

**Os gestos funcionam em toda tecla?** Dependem de eventos consistentes de pressionamento e soltura no host. Use o teste de gestos sem comandos em uma tecla livre fora de chamada.

## Contribuições, créditos e licença

[Como contribuir](CONTRIBUTING.md) · [Segurança](SECURITY.md) · [Problemas](https://github.com/OLucassBR/ulanzi-fluxer-enhanced/issues) · [Histórico](CHANGELOG.md) · [MIT](LICENSE) · [Créditos](THIRD_PARTY_NOTICES.md)

Por OLucassBR. Agradecimentos às comunidades Fluxer e Taurilanzi e aos projetos MPRIS Now Playing, PodsHub e Discord Enhanced pela inspiração e pelas referências de interface.

Fluxer Enhanced é um projeto independente da comunidade, sem vínculo oficial, endosso ou patrocínio do Fluxer, da Ulanzi ou do Taurilanzi.
