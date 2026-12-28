# Finovo design

Style reference: [Fey on Refero](https://styles.refero.design/style/a0630421-7b66-48b4-aa14-6194a3b2c2b9). We borrow its colours and rules, not its logo, fonts or pictures.

**Idea:** a calm, near-black trading screen where colour always means something.

**Where the colours live:** `src/App.css` (variables at the top) and `src/Dashboard.css`

| Use | Colour |
|---|---|
| Page | `#0b0b0b` |
| Panels | `#131313` |
| Cards | `#191919` |
| Borders | `#2b2b2b` |
| Main text | `#ffffff` |
| Quiet text | `#a0a6ac` |
| Links and the open page | `#479ffa` |
| Price up | `#4ebe96` |
| Price down | `#ef4444` |

## Rules

- Main buttons are white with dark text. Blue is for links and the page you are on.
- Green and red are only for prices, signals and status.
- Headings are plain white, with no colour gradients.
- Cards have 16px corners.

## What we changed from the reference

Fey uses the paid Calibre font; we keep DM Sans. Fey has no red, but a stock app needs one for falling prices.
