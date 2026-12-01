# Hack TUES 12 – статично копие

Статичен архив на сайта на Hack TUES 12, свален от живия `https://12.hack-tues.com` на 2026-11-29.
Сайтът е Next.js приложение (repo `Hack-TUES-12/Hack-TUES-12-web`). Тук са запазени изрендерираните страници,
така че няма нужда от база, Discord, GitHub App и т.н.

- `site/` е всичко, което се хоства: 13 страници, 80 страници на отбори, 404 и около 2200 файла (~120 MB).
- `vercel.json` (в корена на repo-то) казва на Vercel да сервира `site/` (`outputDirectory`) без build и съдържа:
  - `cleanUrls`, за да се сервира `/teams` от `teams.html`;
  - rewrite от `/_next/image?url=/x.png…` към оригиналния `/x.png`, понеже статичният хостинг няма оптимизатор на изображения;
  - празен `/api/auth/session` (`{}`), за да не дава грешка next-auth.
- `tools/mirror.py` сваля сайта, а `tools/fill_missing.py` добавя файловете, които се зареждат през inline стилове или JS.
- `tools/serve.py` е локален сървър, който се държи като Vercel: `python3 -I tools/serve.py 4312`.

Логин, регистрация, профил и управление на отбори не работят нарочно, защото няма backend.
Server actions, например `getHeaderData`, връщат 405 и сайтът продължава без тях.

## Deploy във Vercel

Импортираш repo-то с настройките по подразбиране (Root Directory остава корена), защото всичко нужно е в `vercel.json`. Всеки push към `main` прави production deploy.
Друг вариант: `npx vercel deploy --prod` от корена на repo-то.

## Ново сваляне

```bash
rm -rf site.new && python3 -I tools/mirror.py site.new && python3 -I tools/fill_missing.py site.new
# после замени site/ със site.new/
```

След това копирай `404.html` (`curl https://12.hack-tues.com/<несъществуващ-път>`) и `api/auth/session.json` в `site.new`. Аватарите (`/avatars/avatar1..14.svg`) се сглобяват в JS и не се намират автоматично, затова ги свали ръчно или ги сравни с `public/` от repo-то.
