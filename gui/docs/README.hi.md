# <span style="color:#E30A17">Yeni Ufuklar</span> - मीडिया डाउनलोडर

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> 15 भाषाओं के लाइव इंटरफ़ेस, मल्टी-ट्रैक डबिंग ऑडियो, स्मार्ट `.srt` सबटाइटल, प्लेलिस्ट चयनकर्ता और स्वचालित FFmpeg इंस्टॉलर वाला आधुनिक डेस्कटॉप मीडिया डाउनलोडर।

📖 **[उपयोग मार्गदर्शिका (HOWTO)](HOWTO.hi.md)** · 🌍 **[समर्थित साइटें (1,700+)](../../supportedsites.md)** · 📋 **[बदलाव लॉग (CHANGELOG)](../../CHANGELOG.gui.md)**

## मुख्य विशेषताएँ

- **4K / 2K / 1080p वीडियो और ऑडियो:** MP4 (H.264), MKV, WEBM तथा MP3/M4A/OPUS/WAV/FLAC फ़ॉर्मेट।
- **मल्टी-ऑडियो डबिंग:** कई डब की गई भाषाओं को एक ही वीडियो फ़ाइल में अलग ऑडियो ट्रैक के रूप में जोड़ता है।
- **स्मार्ट `.srt` सबटाइटल:** मैन्युअल/ऑटो सबटाइटल डाउनलोड करता है, वीडियो में एम्बेड करता है, और HTTP 429 पर Google Translate से `.srt` बनाने का विकल्प देता है।
- **प्लेलिस्ट और इतिहास:** चेकबॉक्स द्वारा वीडियो चयन, पॉज़/रिज़्यूम, डाउनलोड कतार और अंतिम 20 डाउनलोड का इतिहास।
- **उन्नत उपकरण:** समय-सीमा क्लिपिंग (`MM:SS`), SponsorBlock, कवर/मेटाडेटा, ब्राउज़र कुकीज़ और `curl_cffi`।
- **15-भाषा लाइव UI:** रीस्टार्ट किए बिना तुरंत भाषा बदलें।
- **v2.1.0 में नया:** लाइव **+ कतार में जोड़ें** और **बैच जोड़ें (.txt)**, **JS (Deno/Node)** पहचान व इंस्टॉलर, **सबटाइटल / कवर** मोड, **अध्याय विभाजन**, थंबनेल पूर्वावलोकन, **🌙/☀️ डार्क थीम**, फ़ाइल नाम टेम्पलेट, गति सीमा, प्रॉक्सी व सूचना।

## त्वरित इंस्टॉलेशन

- **Windows:** ज़िप निकालें और `install_windows.bat` चलाएँ (FFmpeg न होने पर `install_ffmpeg.bat` से ऑटो-इंस्टॉल का विकल्प मिलता है)।
- **Linux:** `chmod +x install_linux.sh && ./install_linux.sh` चलाएँ और FFmpeg के लिए `install_ffmpeg.sh` उपयोग करें।
- **सोर्स कोड से:** Python 3.11+ में `python -m gui` चलाएँ।

## ओपन-सोर्स श्रेय और लाइसेंस

यह एप्लिकेशन **yt-dlp** प्रोजेक्ट ([The Unlicense / पब्लिक डोमेन](../../LICENSE)) पर आधारित है। मूल `yt-dlp` दस्तावेज़ सम्मानपूर्वक [`README.yt-dlp.md`](../../README.yt-dlp.md) में सुरक्षित रखे गए हैं।

- **मुख्य इंजन:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **मीडिया प्रोसेसिंग:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **ब्राउज़र इम्युलेशन:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — MIT लाइसेंस
- **GUI फ़ोर्क:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
