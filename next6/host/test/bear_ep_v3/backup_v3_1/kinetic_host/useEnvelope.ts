import { useEffect, useState } from "react";
import { continueRender, delayRender, staticFile } from "remotion";

export type Envelope = { fps: number; frames: number; values: number[] };

/** Loads a precomputed per-frame 0..1 RMS envelope (host/tools/envelope.py). Deterministic, no audio decode. */
export function useEnvelope(file?: string | null): (frame: number) => number {
  const [env, setEnv] = useState<Envelope | null>(null);
  const [handle] = useState(() => (file ? delayRender(`envelope ${file}`) : null));
  useEffect(() => {
    if (!file || handle === null) return;
    fetch(staticFile(file))
      .then((r) => {
        if (!r.ok) throw new Error(`envelope ${file}: HTTP ${r.status}`);
        return r.json() as Promise<Envelope>;
      })
      .then((j) => {
        setEnv(j);
        continueRender(handle);
      })
      .catch((e) => {
        console.warn(String(e));
        continueRender(handle); // missing envelope = no bounce, never a failed render
      });
  }, [file, handle]);
  return (frame: number) => {
    if (!env) return 0;
    const i = Math.max(0, Math.min(env.values.length - 1, Math.round(frame)));
    return env.values[i] ?? 0;
  };
}

/** Same pattern for the shared library JSONs. */
export function useJson<T>(file: string): T | null {
  const [data, setData] = useState<T | null>(null);
  const [handle] = useState(() => delayRender(`json ${file}`));
  useEffect(() => {
    fetch(staticFile(file))
      .then((r) => {
        if (!r.ok) throw new Error(`${file}: HTTP ${r.status}`);
        return r.json() as Promise<T>;
      })
      .then((j) => {
        setData(j);
        continueRender(handle);
      })
      .catch((e) => {
        console.error(String(e));
        continueRender(handle);
      });
  }, [file, handle]);
  return data;
}
