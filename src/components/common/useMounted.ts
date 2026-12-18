import { useEffect, useState } from "react";

/** True after the first client render; used to hold back browser-measured charts. */
export function useMounted(): boolean {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  return mounted;
}
