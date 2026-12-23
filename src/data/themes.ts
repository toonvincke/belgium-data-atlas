import type { MetricId } from "./types";

export const THEMES = [
  { id: "demography", label: "Bevolking & demografie", description: "Bevolkingsomvang, leeftijdsopbouw en bevolkingsspreiding." },
  { id: "migration", label: "Migratie & herkomst", description: "Nationaliteit, herkomst en binnenlandse en internationale verhuisbewegingen." },
  { id: "politics", label: "Politiek & verkiezingen", description: "Verkiezingsuitslagen en politieke vertegenwoordiging." },
  { id: "economy", label: "Economie & welvaart", description: "Inkomen, armoede, ondernemingen en economische activiteit." },
  { id: "work", label: "Werk & arbeidsmarkt", description: "Werkgelegenheid, werkloosheid en pendel." },
  { id: "housing", label: "Wonen & vastgoed", description: "Woningvoorraad, woningkwaliteit, vergunningen en vastgoedprijzen." },
  { id: "mobility", label: "Mobiliteit & infrastructuur", description: "Wagenbezit, openbaar vervoer en spoorweginfrastructuur." },
  { id: "education", label: "Onderwijs", description: "Onderwijsdeelname, opleidingsniveau en onderwijsinstellingen." },
  { id: "safety", label: "Veiligheid & samenleving", description: "Verkeersveiligheid, criminaliteit en veiligheidsbeleving." },
  { id: "environment", label: "Milieu & landbouw", description: "Leefomgeving, klimaat, ruimtegebruik en landbouw." },
] as const;

export type ThemeId = (typeof THEMES)[number]["id"];
export const THEME_PREFERENCES_STORAGE_KEY = "belgium-insight:theme-preferences:v1";

const INDICATOR_THEMES = {
  population: "demography", density: "demography", medianAge: "demography",
  nationalityAcquisitions: "migration", nonBelgianResidents: "migration", nonBelgianShare: "migration",
  belgianBackgroundResidents: "migration", belgianBackgroundShare: "migration",
  belgianForeignBackgroundResidents: "migration", belgianForeignBackgroundShare: "migration",
  bornAbroadResidents: "migration", bornAbroadShare: "migration",
  internalMigrationIn: "migration", internalMigrationOut: "migration", internalMigrationBalance: "migration",
  internationalImmigration: "migration", internationalEmigration: "migration", internationalMigrationBalance: "migration",
  leadingListShare: "politics",
  income: "economy", adiMedianIncome: "economy", adiPovertyRisk: "economy", activeVatEnterprises: "economy",
  unemployment: "work", netCommutingBalance: "work", localWorkplaceShare: "work",
  dwellingStock: "housing", apartmentShare: "housing", ownerOccupiedShare: "housing", renterShare: "housing",
  unoccupiedDwellingsShare: "housing", newDwellingsPermitted: "housing", residentialRenovationPermits: "housing",
  medianHousePrice: "housing", medianApartmentPrice: "housing",
  carsPer1000: "mobility", householdsWithoutCarPct: "mobility", carsPerHousehold: "mobility",
} as const satisfies Record<MetricId, ThemeId>;

export function getThemes() { return THEMES; }
export function getTheme(value: string | undefined) { return THEMES.find((theme) => theme.id === value); }
export function getThemeForMetric(id: MetricId): ThemeId { return INDICATOR_THEMES[id]; }

export function getFirstPreferredTheme(raw: string | null): ThemeId | undefined {
  if (!raw) return undefined;
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!parsed || typeof parsed !== "object" || !("themeIds" in parsed) || !Array.isArray(parsed.themeIds)) return undefined;
    return parsed.themeIds.find((id): id is ThemeId => THEMES.some((theme) => theme.id === id));
  } catch {
    return undefined;
  }
}
