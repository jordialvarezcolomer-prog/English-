# How to press in 7-a-side — versión en inglés, en estadio (1080×1920 · 60 fps · 61 s)

```bash
npm install
npm run studio          # previsualizar
bash scripts/render.sh  # render final por trozos -> out/pressing_7aside.mp4
npm run sfx             # regenerar efectos (python + numpy)
```

- **Tu voz:** copia el audio en `public/audio/` y pon `voice: 'audio/tu_voz.wav'` en `src/Root.tsx`.
- **Sincronía:** tiempos de subtítulos en `src/lib/timeline.ts`; coreografía y cámaras (en segundos) en `src/scenes/`.
- **Efectos:** `sfx: false` en `src/Root.tsx` los quita.
- Con GPU, `remotion.config.ts` usa `angle`; sin GPU (nube), `swangle`.
