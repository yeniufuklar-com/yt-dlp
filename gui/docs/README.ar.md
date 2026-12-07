# <span style="color:#E30A17">Yeni Ufuklar</span> - منزّل الوسائط

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> تطبيق سطح مكتب مفتوح المصدر بواجهة تدعم 15 لغة مع محاذاة من اليمين إلى اليسار (RTL)، دبلجة متعددة القنوات، ترجمات `.srt` ذكية، منتقي قوائم التشغيل، وتثبيت تلقائي لـ FFmpeg.

📖 **[دليل الاستخدام (HOWTO)](HOWTO.ar.md)** · 🌍 **[المواقع المدعومة (+1700)](../../supportedsites.md)** · 📋 **[سجل التغييرات (CHANGELOG)](../../CHANGELOG.gui.md)**

## الميزات الرئيسية

- **فيديو 4K / 2K / 1080p وصوت:** تنزيل بصيغ MP4 (H.264) و MKV و WEBM، وصوت MP3/M4A/OPUS/WAV/FLAC.
- **دبلجة متعددة اللغات:** دمج عدة مسارات صوتية مدبلجة في ملف فيديو واحد.
- **ترجمات `.srt` ذكية:** تنزيل الترجمات اليدوية والتلقائية وتضمينها داخل الفيديو، مع ترجمة احتياطية مجانية عبر Google عند حدوث حظر HTTP 429.
- **قوائم التشغيل والطابور والسجل:** اختيار الفيديوهات بمربعات تحديد، إيقاف مؤقت واستئناف، وسجل لآخر 20 عملية.
- **أدوات متقدمة:** قص المقاطع الزمنية (`MM:SS`)، إزالة الإعلانات عبر SponsorBlock، تضمين الغلاف والبيانات، وملفات تعريف ارتباط المتصفح.
- **واجهة بـ 15 لغة (دعم RTL):** تبديل فوري للغة دون إعادة تشغيل مع محاذاة عربية مريحة.
- **جديد في v2.1.0:** **+ إضافة للطابور** و**الإضافة الجماعية (.txt)**، كشف وتثبيت **JS (Deno/Node)**، وضع **ترجمة / غلاف**، **تقسيم حسب الفصول**، معاينة الغلاف، **المظهر الداكن 🌙/☀️**، قوالب الأسماء، حد السرعة والبروكسي والإشعارات.

## التثبيت السريع

- **ويندوز:** فك ضغط الملف وشغّل `install_windows.bat` (يوفر تثبيت FFmpeg تلقائياً أو عبر `install_ffmpeg.bat`).
- **لينكس:** نفّذ `chmod +x install_linux.sh && ./install_linux.sh` واستخدم `install_ffmpeg.sh` لتثبيت FFmpeg.
- **من الشيفرة المصدرية:** عبر Python 3.11+ نفّذ `python -m gui`.

## الإسناد والترخيص مفتوح المصدر

بُني هذا البرنامج بالاعتماد على مشروع **yt-dlp** ([The Unlicense / ملكية عامة](../../LICENSE)). احتراماً للمطورين الأصليين، تم الاحتفاظ بالوثائق الأصلية في [`README.yt-dlp.md`](../../README.yt-dlp.md).

- **المحرك الأساسي:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **معالجة الوسائط والدمج:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **محاكاة المتصفح:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — رخصة MIT
- **واجهة سطح المكتب:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
