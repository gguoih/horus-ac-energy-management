# دسترسی ابری به داشبورد — Cloudflare Tunnel

مسیر پروژه: `C:\AC-ENERGY-MANAGEMENT\ac_energy_management_v0_1`
تاریخ: ۲۰۲۶-۱۲-۱۰

## اصل معماری

- Streamlit همیشه فقط روی `127.0.0.1:8502` اجرا می‌شود؛ روی شبکه محلی/اینترنت مستقیم bind نمی‌شود.
- Cloudflare Tunnel از روی ماشین کاربر تونل امن outbound می‌سازد و داشبورد را پشت یک آدرس منتشر می‌کند.
- نیازی به بازکردن پورت روتر، IPv6 عمومی یا سرور ابری نیست.
- فعال‌سازی Billing هرگز خودکار انجام نمی‌شود؛ برای تونل سریع و تونل نام‌دار رایگانِ معمول، پرداخت لازم نیست — ولی هر تغییر پلن/صورتحساب نیازمند تأیید صریح کاربر است.

## وضعیت فعلی در این محیط

| مورد | وضعیت |
|---|---|
| اسکریپت اجرا | آماده: `scripts/cloudflare_tunnel.ps1` |
| `cloudflared` روی ماشین | باید نصب شود (دستور پایین) |
| لاگین Cloudflare | انجام نشده؛ نیازمند اقدام کاربر در مرورگر |
| دامنه برای تونل نام‌دار | فقط برای آدرس ثابت لازم است؛ تونل سریع بدون دامنه کار می‌کند |

## گام ۱ — نصب cloudflared

```powershell
winget install --id Cloudflare.cloudflared -e
cloudflared --version
```

اگر winget در دسترس نبود، نسخه رسمی را از `https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/` بگیرید.

## گام ۲ الف — اجرای سریع آزمایشی (بدون دامنه، بدون لاگین)

```powershell
powershell -ExecutionPolicy Bypass -File scripts/cloudflare_tunnel.ps1
```

اسکریپت در صورت نیاز Streamlit را روی `127.0.0.1:8502` شروع می‌کند، سپس `cloudflared tunnel --url http://127.0.0.1:8502` را اجرا می‌کند و آدرس موقت `*.trycloudflare.com` را در خروجی نشان می‌دهد. این آدرس هر بار عوض می‌شود و برای دمو مناسب است، نه استفاده دائمی.

## گام ۲ ب — تونل نام‌دار با دامنه ثابت

```powershell
cloudflared tunnel login
cloudflared tunnel create horus-ac
cloudflared tunnel route dns horus-ac ac.example.com
```

سپس فایل کانفیگ تونل را در `%USERPROFILE%\.cloudflared\config.yml` بسازید:

```yaml
tunnel: <TUNNEL_ID>
credentials-file: C:/Users/<your-user>/.cloudflared/<TUNNEL_ID>.json
ingress:
  - hostname: ac.example.com
    service: http://127.0.0.1:8502
  - service: http_status:404
```

و اجرا کنید:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/cloudflare_tunnel.ps1 -Hostname ac.example.com -TunnelName horus-ac
```

`<TUNNEL_ID>` و مسیر واقعی credentials از خروجی `cloudflared tunnel create` می‌آیند؛ آنها را حدس نزنید و در گیت commit نکنید (`.cloudflared` خارج از ریپو است).

## گام ۳ — امنیت (توصیه‌شده قبل از انتشار دائمی)

- داشبورد داده اندازه‌گیری واقعی ندارد؛ با این حال انتشار عمومی بدون احراز هویت توصیه نمی‌شود.
- برای تونل نام‌دار، در Cloudflare Zero Trust یک Application با Access Policy (مثلاً ایمیل مشخص یا حساب شما) روی همان hostname بسازید.
- آدرس تونل سریع را عمومی به اشتراک نگذارید؛ هر کسی که لینک را بداند داشبورد را می‌بیند.
- توکن‌ها/credentials تونل را هرگز در کد، گیت یا چت ثبت نکنید.

## عیب‌یابی

| نشانه | بررسی |
|---|---|
| `cloudflared` پیدا نشد | نصب گام ۱ + بستن و بازکردن ترمینال |
| تونل بالا می‌آید ولی صفحه خطای 502 می‌دهد | مطمئن شوید Streamlit روی `127.0.0.1:8502` پاسخ می‌دهد: `curl.exe http://127.0.0.1:8502` |
| DNS برای hostname ساخته نشد | `cloudflared tunnel route dns horus-ac ac.example.com` را دوباره اجرا کنید |
| لاگین مرورگر ناموفق بود | `cloudflared tunnel login` را در ترمینال معمول کاربر (نه محیط ایجنت) دوباره اجرا کنید |

## دروازه تأیید

این سند و اسکریپت به‌تنهایی هیچ انتشار انجام نمی‌دهند. لاگین، ساخت تونل/رکورد DNS و انتشار، اقدامات کاربرند و در این محیط انجام نشده‌اند.
