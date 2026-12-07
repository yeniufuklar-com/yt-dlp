# <span style="color:#E30A17">Yeni Ufuklar</span> - Πρόγραμμα Λήψης Πολυμέσων

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> Σύγχρονη εφαρμογή λήψης πολυμέσων με ζωντανό περιβάλλον 15 γλωσσών, πολλαπλές γλώσσες μεταγλώττισης, έξυπνους υπότιτλους `.srt`, επιλογέα λίστας αναπαραγωγής και αυτόματη εγκατάσταση FFmpeg.

📖 **[Οδηγός Χρήσης (HOWTO)](HOWTO.el.md)** · 🌍 **[Υποστηριζόμενοι Ιστότοποι (1.700+)](../../supportedsites.md)** · 📋 **[Σημειώσεις Έκδοσης (CHANGELOG)](../../CHANGELOG.gui.md)**

## Κύρια Χαρακτηριστικά

- **Βίντεο 4K / 2K / 1080p & Ήχος:** Μορφές MP4 (H.264), MKV, WEBM και MP3/M4A/OPUS/WAV/FLAC.
- **Πολλαπλός Ήχος:** Ενσωματώνει επιλεγμένες γλώσσες μεταγλώττισης σε ένα αρχείο.
- **Έξυπνοι Υπότιτλοι (.srt):** Λήψη, ενσωμάτωση soft-sub και αυτόματη μετάφραση Google σε `.srt` αν προκύψει σφάλμα HTTP 429.
- **Λίστες & Ιστορικό:** Επιλογή βίντεο με πλαίσια ελέγχου, παύση/συνέχιση, ουρά και ιστορικό 20 λήψεων.
- **Προηγμένα Εργαλεία:** Αποκοπή χρόνου (`ΛΛ:ΔΔ`), SponsorBlock, εξώφυλλο/μεταδεδομένα, cookies και `curl_cffi`.
- **Περιβάλλον 15 Γλωσσών:** Άμεση εναλλαγή γλώσσας χωρίς επανεκκίνηση.
- **Νέο στην v2.1.0:** **+ Στην ουρά** & **Μαζικά (.txt)**, ανίχνευση/εγκατάσταση **JS (Deno/Node)**, λειτουργία **Υπότιτλοι / Εξώφυλλο**, **Διαχωρισμός κεφαλαίων**, προεπισκόπηση, **🌙/☀️ Σκοτεινό θέμα**, πρότυπα ονόματος, όριο ταχύτητας, Proxy & ειδοποίηση.

## Γρήγορη Εγκατάσταση

- **Windows:** Αποσυμπιέστε και τρέξτε `install_windows.bat` (προσφέρει αυτόματη εγκατάσταση FFmpeg μέσω `install_ffmpeg.bat`).
- **Linux:** Εκτελέστε `chmod +x install_linux.sh && ./install_linux.sh` και `install_ffmpeg.sh` για το FFmpeg.
- **Από Πηγαίο Κώδικα:** Με Python 3.11+ τρέξτε `python -m gui`.

## Αναγνώριση & Άδειες Ανοιχτού Κώδικα

Η εφαρμογή βασίζεται στο **yt-dlp** ([The Unlicense / Δημόσιος Τομέας](../../LICENSE)). Η αρχική τεκμηρίωση του `yt-dlp` διατηρείται αυτούσια στο [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **Κύρια Μηχανή:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **Επεξεργασία Πολυμέσων:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **Προσομοίωση Browser:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — Άδεια MIT
- **GUI Fork:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
