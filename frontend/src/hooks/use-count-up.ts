import { useEffect, useRef, useState } from "react";

export function useCountUp(end: number, duration = 800, start = 0) {
  const [value, setValue] = useState(start);
  const raf = useRef<number | undefined>(undefined);

  useEffect(() => {
    const startTime = performance.now();
    const delta = end - start;

    const tick = (now: number) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      setValue(Math.round(start + delta * easeOutCubic(progress)));
      if (progress < 1) raf.current = requestAnimationFrame(tick);
    };

    raf.current = requestAnimationFrame(tick);
    return () => {
      if (raf.current) cancelAnimationFrame(raf.current);
    };
  }, [end, duration, start]);

  return value;
}

function easeOutCubic(t: number): number {
  return 1 - Math.pow(1 - t, 3);
}
