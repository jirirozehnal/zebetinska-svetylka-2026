# Žebětínská světýlka 2026 – galerie

Statická webová galerie (koláž + prezentace) z akce 1.–20. 12. 2026 (fotky ze 4., 10., 19. a 20. 12.), publikovaná přes GitHub Pages.

## Ovládání
- Kliknutím na fotku se zvětší; tlačítko **▶ Prezentace** (nebo mezerník) spustí prezentaci od této fotky, 4 s na fotku, s prolínáním.
- `←` `→` listování, `+` / `−` rychlost (2–10 s), `f` celá obrazovka, `Esc` zavřít. Na mobilu se listuje tahem prstu.
- Pořadí fotek v koláži se při každém načtení stránky zamíchá; prezentace jde popořadě podle koláže.

## Struktura
- `index.html` – stránka (vše v jednom souboru, bez závislostí kromě písma z Google Fonts)
- `photos.js` – seznam fotek (generuje skript)
- `img/pozadi.jpg` – pozadí stránky (IMG_9474, rozmazaná světýlka)
- `img/full/`, `img/medium/` – fotky pro prezentaci (delší strana 2000 / 1280 px)
- `img/thumb/` – náhledy do koláže (delší strana 800 px)
- `robots.txt` + `<meta name="robots">` – zákaz indexování vyhledávači
- `tools/process.py` – příprava fotek z originálů (otočení podle EXIF, ořez, zesvětlení, zmírnění žluté, zmenšení; EXIF včetně GPS se do webových verzí nepřenáší)

## Přidání nebo změna fotek
```bash
pip install pillow numpy
python3 tools/process.py /cesta/k/originalum .
```
V hlavičce skriptu jsou nastavení `EXCLUDE` (vyřazené fotky), `CROP` (ořezy 3:2 / 2:3),
`BRIGHTEN` a `WARM_BRIGHTEN` (zesvětlení) a `WARM_*` (zmírnění žluté u fotek ze 4. 12.).
Vlastní ořezané fotky lze také rovnou nahrát do `img/full`, `img/medium` a `img/thumb`
a upravit rozměry v `photos.js`.

## Lokální náhled
Stačí otevřít `index.html` v prohlížeči.

## Barvy
Všechny fotky jsou sjednocené do teplých tónů (výchozí `STYLE=tepla`). Jiné varianty:
`STYLE=puvodni` (původní barvy, žlutá jen zmírněná u 4. 12.) nebo `STYLE=cb` (černobíle), např.
`STYLE=cb python3 tools/process.py /cesta/k/originalum .`
