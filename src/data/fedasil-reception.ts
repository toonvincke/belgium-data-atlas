export const FEDASIL_RECEPTION_METADATA = {
  sourcePageUrl: "https://www.fedasil.be/nl/node/30",
  sourcePdfUrl: "https://www.fedasil.be/sites/default/files/content/download/files/opvangnetwerk%20Fedasil%2020261201.pdf",
  referencePeriod: "2022–2026",
  annualReferenceDate: "1 januari",
  currentSnapshotDate: "1 december 2026",
  geography: "België",
  note: "De jaarlijkse evolutie betreft de capaciteit en bezettingsgraad op 1 januari. De meest recente momentopname betreft 1 december 2026 en heeft een andere referentiedatum. De bron publiceert deze cijfers uitsluitend op nationaal niveau.",
};

export const FEDASIL_RECEPTION_ANNUAL = [
  { year: 2022, capacity: 29446, occupancyRate: 94 },
  { year: 2023, capacity: 33484, occupancyRate: 95 },
  { year: 2024, capacity: 35643, occupancyRate: 95 },
  { year: 2025, capacity: 36205, occupancyRate: 94 },
  { year: 2026, capacity: 34764, occupancyRate: 93 },
] as const;

export const FEDASIL_RECEPTION_LATEST = {
  referenceDate: "2026-12-01",
  capacity: 32692,
  occupiedPersons: 30089,
  occupancyRate: 92,
  collectiveCentres: 101,
} as const;

export function getFedasilCapacitySeries() {
  return FEDASIL_RECEPTION_ANNUAL.map(({ year, capacity }) => ({ year, value: capacity }));
}

export function getFedasilOccupancySeries() {
  return FEDASIL_RECEPTION_ANNUAL.map(({ year, occupancyRate }) => ({ year, value: occupancyRate }));
}
