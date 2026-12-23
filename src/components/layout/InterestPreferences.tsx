import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { THEMES, THEME_PREFERENCES_STORAGE_KEY, type ThemeId } from "@/data";

function readPreferences(): { themeIds: ThemeId[]; completed: boolean } | undefined {
  try {
    const raw = window.localStorage.getItem(THEME_PREFERENCES_STORAGE_KEY);
    if (!raw) return undefined;
    const parsed = JSON.parse(raw) as { themeIds?: unknown; completed?: unknown };
    const themeIds = Array.isArray(parsed.themeIds)
      ? parsed.themeIds.filter((id): id is ThemeId => THEMES.some((theme) => theme.id === id))
      : [];
    return { themeIds, completed: parsed.completed === true };
  } catch {
    return undefined;
  }
}

export function InterestPreferences() {
  const [open, setOpen] = useState(false);
  const [selected, setSelected] = useState<ThemeId[]>([]);
  const [completed, setCompleted] = useState(false);

  useEffect(() => {
    const saved = readPreferences();
    if (saved) {
      setSelected(saved.themeIds);
      setCompleted(saved.completed);
      if (!saved.completed) setOpen(true);
    } else {
      setOpen(true);
    }
  }, []);

  const persist = (themeIds: ThemeId[]) => {
    window.localStorage.setItem(THEME_PREFERENCES_STORAGE_KEY, JSON.stringify({ themeIds, completed: true }));
    window.dispatchEvent(new CustomEvent("belgium-insight:preferences-updated"));
    setSelected(themeIds);
    setCompleted(true);
    setOpen(false);
  };

  const handleOpenChange = (next: boolean) => {
    if (!next && !completed) {
      persist(selected);
      return;
    }
    setOpen(next);
  };

  return (
    <>
      <Button type="button" variant="ghost" size="sm" onClick={() => setOpen(true)} className="text-sidebar-foreground hover:bg-sidebar-accent hover:text-sidebar-foreground">
        Interesses
      </Button>
      <Dialog open={open} onOpenChange={handleOpenChange}>
        <DialogContent className="max-h-[85vh] overflow-y-auto sm:max-w-xl">
          <DialogHeader>
            <DialogTitle>Waar ben je in geïnteresseerd?</DialogTitle>
            <DialogDescription>Kies de thema's die je wilt volgen. Je eerste gekozen thema bepaalt de startfocus; de andere thema's blijven altijd beschikbaar. Je kunt je keuze later aanpassen.</DialogDescription>
          </DialogHeader>
          <div className="grid gap-2 sm:grid-cols-2">
            {THEMES.map((theme) => (
              <label key={theme.id} htmlFor={`interest-${theme.id}`} className="flex cursor-pointer items-start gap-3 rounded-md border border-border p-3 transition-colors hover:bg-accent/50">
                <Checkbox
                  id={`interest-${theme.id}`}
                  checked={selected.includes(theme.id)}
                  onCheckedChange={(checked) => setSelected((previous) => checked ? [...previous, theme.id] : previous.filter((id) => id !== theme.id))}
                  className="mt-0.5"
                />
                <span className="min-w-0">
                  <span className="block text-sm font-semibold">{theme.label}</span>
                  <span className="mt-0.5 block text-xs leading-relaxed text-muted-foreground">{theme.description}</span>
                </span>
              </label>
            ))}
          </div>
          <DialogFooter className="gap-2 sm:gap-0">
            <Button type="button" variant="ghost" onClick={() => persist([])}>Overslaan</Button>
            <Button type="button" onClick={() => persist(selected)}>Bewaar interesses</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  );
}
