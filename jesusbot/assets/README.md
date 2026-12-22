# Obrázky pro uvítací kartu

Bot dá obrázek nahoru přes celou šířku uvítací karty (`/nastaveni` → 👋 Nováčci).
Bez obrázku jde karta taky, jen bez něj.

| Soubor | Kdy |
|---|---|
| `vitej.jpg` | celý rok |
| `vitej-zima.jpg` | od 1. prosince do 6. ledna (když chybí, použije se `vitej.jpg`) |

- Jde i `.png` nebo `.webp` (`vitej.png`…).
- Doporučený tvar: na šířku, třeba 1200 × 400 px, do 1 MB (posílá se s každým uvítáním).
- Obrázek se načítá při každém uvítání, ale na Pi se dostane jen nasazením (`scripts/deploy.sh`).
- Bot potřebuje v kanálu uvítání oprávnění **Přikládat soubory**, jinak pošle kartu bez obrázku
  (Kontrola v panelu na to upozorní).
