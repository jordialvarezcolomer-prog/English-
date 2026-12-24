# How to press in 7-a-side — versión en inglés, en estadio (1080×1920 · 60 fps · 61 s)

```bash
npm install
npm run studio          # previsualizar
bash scripts/render.sh  # render final por trozos -> out/pressing_7aside.mp4
npm run sfx             # regenerar efectos (python + numpy)
```

- **Voz:** `public/audio/voice.wav`. Si grabas otra toma: `npm run align` (tiempos de cada palabra) y ajusta los pares [vídeo, guion] de `src/lib/sync.json`.
- **Coreografía y cámaras:** en `src/scenes/`, en segundos del guion.
- **Efectos:** `sfx: false` en `src/Root.tsx` los quita.
- Con GPU, `remotion.config.ts` usa `angle`; sin GPU (nube), `swangle`.
