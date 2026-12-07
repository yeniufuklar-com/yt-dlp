# <span style="color:#E30A17">Yeni Ufuklar</span> - دانلودر رسانه

🌐 [Türkçe](README.tr.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [العربية](README.ar.md) · [Русский](README.ru.md) · [فارسی](README.fa.md) · [Ελληνικά](README.el.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Azərbaycan](README.az.md) · [Português](README.pt.md) · [中文](README.zh.md) · [日本語](README.ja.md) · [हिन्दी](README.hi.md)

> دانلودر دسکتاپ متن‌باز با رابط زنده ۱۵ زبانه (پشتیبانی راست‌به‌چپ RTL)، دوبله چندزبانه، زیرنویس هوشمند `.srt`، انتخابگر لیست پخش و نصب خودکار FFmpeg.

📖 **[راهنمای استفاده (HOWTO)](HOWTO.fa.md)** · 🌍 **[سایت‌های پشتیبانی‌شده (+۱۷۰۰)](../../supportedsites.md)** · 📋 **[گزارش تغییرات (CHANGELOG)](../../CHANGELOG.gui.md)**

## ویژگی‌های کلیدی

- **ویدیو و صدا تا 4K:** فرمت‌های MP4 (H.264)، MKV، WEBM و خروجی صوتی MP3/M4A/OPUS/WAV/FLAC.
- **دوبله چندزبانه:** ترکیب چندین زبان دوبله به صورت کانال‌های صوتی مجزا در یک فایل.
- **زیرنویس هوشمند (.srt):** دانلود زیرنویس دستی و خودکار، چسباندن نرم و ترجمه پشتیبان گوگل در صورت خطای HTTP 429.
- **لیست پخش، صف و تاریخچه:** انتخاب تیک‌خور ویدیوها، توقف و ادامه دانلود و ثبت ۲۰ دانلود اخیر.
- **امکانات پیشرفته:** برش بازه زمانی (`MM:SS`)، حذف اسپانسر با SponsorBlock، کاور/متادیتا و کوکی مرورگر.
- **رابط ۱۵ زبانه با RTL:** تغییر آنی زبان بدون نیاز به راه‌اندازی مجدد.
- **تازه در v2.1.0:** **+ افزودن به صف** و **افزودن دسته‌ای (.txt)**، شناسایی/نصب **JS (Deno/Node)**، حالت **زیرنویس / کاور**، **تفکیک بخش‌ها**، پیش‌نمایش کاور، **پوسته تاریک 🌙/☀️**، قالب نام فایل، محدودیت سرعت، پروکسی و اعلان.

## نصب سریع

- **ویندوز:** فایل را استخراج کرده و `install_windows.bat` را اجرا کنید (نصب خودکار FFmpeg از طریق `install_ffmpeg.bat`).
- **لینوکس:** دستور `chmod +x install_linux.sh && ./install_linux.sh` را اجرا کنید و برای FFmpeg از `install_ffmpeg.sh` استفاده نمایید.
- **اجرا از سورس:** با Python 3.11+ دستور `python -m gui` را اجرا کنید.

## قدردانی و مجوزهای متن‌باز

این نرم‌افزار بر پایه پروژه **yt-dlp** ([The Unlicense / مالکیت عمومی](../../LICENSE)) ساخته شده است. مستندات اصلی پروژه مادر در فایل [`README.yt-dlp.md`](../../README.yt-dlp.md) حفظ شده است.

- **موتور اصلی:** [yt-dlp](https://github.com/yt-dlp/yt-dlp) — The Unlicense
- **پردازش رسانه:** [FFmpeg](https://ffmpeg.org/) — LGPL v2.1+ / GPL v2+
- **شبیه‌سازی مرورگر:** [curl_cffi](https://github.com/lexiforest/curl_cffi) — مجوز MIT
- **فورک رابط گرافیکی:** [yeniufuklar-com/yt-dlp](https://github.com/yeniufuklar-com/yt-dlp)
