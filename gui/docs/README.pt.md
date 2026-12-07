# <span style="color:#E30A17">Yeni Ufuklar</span> - Baixador de Mídia

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Baixador de mídia multiplataforma com interface ao vivo em 15 idiomas, múltiplas faixas de dublagem, legendas `.srt` inteligentes, seletor de playlists e instalador automático do FFmpeg.

📖 **[Guia do Usuário (HOWTO)](HOWTO.pt.md)** · 🌍 **[Sites Suportados (1.700+)](../../supportedsites.md)** · 📋 **[Notas de Versão (CHANGELOG)](../../CHANGELOG.gui.md)**

## Principais Recursos

- **Vídeo 4K / 2K / 1080p e Áudio:** Formatos MP4 (H.264), MKV, WEBM e MP3/M4A/OPUS/WAV/FLAC.
- **Áudio Multi-Dublagem:** Incorpora vários idiomas de dublagem em um único arquivo.
- **Legendas `.srt` Inteligentes:** Baixa legendas manuais/auto, embute soft-subs e oferece tradução automática via Google em `.srt` se ocorrer HTTP 429.
- **Playlists, Fila e Histórico:** Seletor visual de vídeos, pausa/retomada com arquivo e histórico de 20 itens.
- **Recursos Avançados:** Recorte por tempo (`MM:SS`), SponsorBlock, capa/metadados, cookies e `curl_cffi`.
- **Interface em 15 Idiomas:** Troca instantânea sem reiniciar.
- **Novidades na v2.1.0:** **+ Na fila** e **Em lote (.txt)**, detecção/instalação **JS (Deno/Node)**, modo **Legendas / Capa**, **Dividir por capítulos**, miniatura, **🌙/☀️ Tema escuro**, modelos de nome, limite de velocidade, Proxy e notificação.

## Instalação Rápida

- **Windows:** Extraia o ZIP e execute `install_windows.bat` (instala o FFmpeg via `install_ffmpeg.bat` se necessário).
- **Linux:** Execute `chmod +x install_linux.sh && ./install_linux.sh` e use `install_ffmpeg.sh` para o FFmpeg.
- **Pelo Código-Fonte:** Com Python 3.11+ execute `python -m gui`.

## Atribuição Open-Source e Licenças

Aplicativo desenvolvido sobre o **yt-dlp** ([The Unlicense / Domínio Público](../../LICENSE)). A documentação original do `yt-dlp` permanece preservada em [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Motor:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Processamento de Mídia:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Emulação de Navegador:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — Licença MIT
- **Fork GUI:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
