# Obrázky pro uvítací kartu

Obrázek se zobrazí v horní části uvítací karty přes celou její šířku (`/nastaveni` → 👋 Nováčci). Pokud obrázek chybí, bot zobrazí uvítací kartu bez něj.

| Soubor | Kdy |
|---|---|
| `vitej.jpg` | celý rok |
| `vitej-zima.jpg` | od 1. prosince do 6. ledna (když chybí, použije se `vitej.jpg`) |

- Podporované jsou také formáty `.png` a `.webp` (`vitej.png`…).
- Doporučený formát: na šířku, například 1200 × 400 px, do 1 MB (posílá se s každým uvítáním).
- Obrázek se načítá při každém uvítání, ale na Pi se dostane jen nasazením (`scripts/deploy.sh`).
- Bot potřebuje v kanálu uvítání oprávnění **Přikládat soubory**, jinak pošle kartu bez obrázku
  (Kontrola v panelu na to upozorní).
